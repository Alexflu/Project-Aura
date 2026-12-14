from pathlib import Path
import json
import tempfile
import time
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from aura.chat import ChatError
from aura.phone_handoff import SharedConversation, DesktopConversation
from aura.phone_voice import PhoneCall, HandoffWaiting
from aura.call_lease import CallLease
from aura.core import Store
import sqlite3
from contextlib import closing
from aura.chat import RpcClient


class SharedTests(unittest.TestCase):
    def setUp(self):
        self.source = Mock()
        self.state = {'thread_id': 'desktop-aura', 'revision': 1, 'ready': True, 'status': 'Ready'}
        self.source.inspect.side_effect = lambda: dict(self.state)
        self.client = SimpleNamespace(closed=False)
        self.panel = SimpleNamespace(client=self.client, thread_id='desktop-aura', closed=False,
                                     connecting=False, busy=False, pending_inputs=[], sending_input=None,
                                     voice_service=None, voice_active=lambda: False)
        self.shared = SharedConversation(self.source)
        self.shared.publish(self.panel)

    def test_same_connection_no_resume_or_new_chat(self):
        self.assertTrue(self.shared.prepare('phone', 'request')['ready'])
        self.assertEqual(self.shared.take('phone', 'request'), (self.client, 'desktop-aura'))

    def test_active_reply_and_unsaved_completion_wait(self):
        self.panel.busy = True; self.shared.publish(self.panel)
        self.assertFalse(self.shared.prepare('phone', 'request')['ready'])
        self.panel.busy = False; self.shared.publish(self.panel)
        self.state['ready'] = False
        self.assertFalse(self.shared.prepare('phone', 'request')['ready'])
        self.state['ready'] = True
        self.assertTrue(self.shared.prepare('phone', 'request')['ready'])

    def test_new_reply_after_prepare_requires_fresh_timeline(self):
        self.shared.prepare('phone', 'request')
        self.state['revision'] = 2
        self.assertIsNone(self.shared.take('phone', 'request'))
        self.shared.prepare('phone', 'request')
        self.assertEqual(self.shared.take('phone', 'request'), (self.client, 'desktop-aura'))

    def test_selection_mismatch_never_uses_another_thread(self):
        self.state['thread_id'] = 'other'
        self.assertFalse(self.shared.prepare('phone', 'request')['ready'])
        self.assertIsNone(self.shared.take('phone', 'request'))

    def test_queued_message_and_desktop_voice_wait(self):
        self.panel.pending_inputs = ['new user input']; self.shared.publish(self.panel)
        self.assertFalse(self.shared.prepare('phone', 'request')['ready'])
        self.panel.pending_inputs = []
        self.panel.voice_service = SimpleNamespace(active=True, starting=False)
        self.shared.publish(self.panel)
        self.assertFalse(self.shared.prepare('phone', 'request')['ready'])

    def test_phone_connecting_does_not_block_its_own_final_start_guard(self):
        self.shared.prepare('phone', 'request')
        self.panel.voice_active = lambda: True  # Includes the pending phone call in the real UI.
        self.shared.publish(self.panel)
        self.assertEqual(self.shared.take('phone', 'request'), (self.client, 'desktop-aura'))

    def test_cancel_prevents_late_start(self):
        self.shared.prepare('phone', 'request'); self.shared.cancel('phone', 'request')
        with self.assertRaises(ChatError): self.shared.take('phone', 'request')

    def test_reply_during_timeline_load_does_not_start_voice(self):
        with tempfile.TemporaryDirectory() as folder:
            profile = Path(folder)/'profile.db'; Store(profile)
            client = Mock()
            client.read_timeline.return_value = []
            call = PhoneCall(client, 'desktop-aura', profile, 'phone', 'request', CallLease())
            call.ready_to_start = lambda: False
            with self.assertRaises(HandoffWaiting): call.connect('v=0\r\n')
            client.call.assert_not_called()

    def test_gateway_attaches_to_current_public_chat_panel(self):
        from aura.chat_ui import ChatPanel
        with tempfile.TemporaryDirectory() as folder:
            panel = self.panel
            panel.profile = Path(folder) / 'profile.db'
            panel.history = SimpleNamespace(path=Path(folder) / 'profile.chat.json')
            panel.phone_gateway = None
            panel.call_lease = CallLease()
            with patch('aura.phone_handoff.DesktopConversation', return_value=self.source), \
                 patch('aura.phone_voice.PhoneGateway') as gateway:
                ChatPanel.ensure_phone_gateway(panel)
                binding = gateway.call_args.kwargs['handoff']
                self.assertTrue(binding.prepare('phone', 'request')['ready'])
                self.assertEqual(binding.take('phone', 'request'), (panel.client, panel.thread_id))


class SavedTurnTests(unittest.TestCase):
    def test_partial_record_and_active_turn_wait_for_persisted_completion(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            selected = '00000000-0000-4000-8000-000000000001'
            history, index, rollout = root/'chat.json', root/'index.db', root/'rollout.jsonl'
            history.write_text(json.dumps({'selected': selected}))
            with closing(sqlite3.connect(index)) as db:
                db.execute('CREATE TABLE threads(id TEXT, rollout_path TEXT, archived INTEGER)')
                db.execute('INSERT INTO threads VALUES(?,?,0)', (selected, str(rollout)))
                db.commit()
            now = [0.0]
            source = DesktopConversation(history, index, clock=lambda: now[0])
            def event(kind):
                return json.dumps({'type':'event_msg','payload':{'type':kind,'turn_id':'turn'}})
            rollout.write_text(event('task_started')+'\n')
            self.assertFalse(source.inspect()['ready'])
            now[0] = 5.0
            self.assertFalse(source.inspect()['ready'])
            with rollout.open('a') as f: f.write(event('task_complete'))
            self.assertFalse(source.inspect()['ready'])
            with rollout.open('a') as f: f.write('\n')
            self.assertFalse(source.inspect()['ready'])
            now[0] = 6.0
            self.assertTrue(source.inspect()['ready'])

    def test_newest_first_pages_return_chronological_context(self):
        client = object.__new__(RpcClient)
        client.call = Mock(side_effect=[
            {'data':[{'position':3,'text':'latest'}], 'nextCursor':'older'},
            {'data':[{'position':1,'text':'first'}, {'position':2,'text':'second'}]},
        ])
        self.assertEqual([r['text'] for r in client.read_timeline('current')], ['first','second','latest'])

    def test_repeated_history_cursor_stops_without_looping(self):
        client = object.__new__(RpcClient)
        client.call = Mock(return_value={'data':[], 'nextCursor':'repeat'})
        with self.assertRaises(ChatError): client.read_timeline('current')
        self.assertEqual(client.call.call_count, 2)
