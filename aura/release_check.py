"""Explicit packaged-release check. Always uses disposable data and no provider."""
from pathlib import Path
import json
import tempfile
import traceback


def run_check(report_path):
    from . import __version__
    report_path = Path(report_path).resolve()
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report = dict(version=__version__, ok=False, checks=[], callback_errors=[])
    app = None
    try:
        import tkinter as tk
        from .core import Store
        from .model_library import ModelLibrary
        from .ui import App, prepare_display
        from .workspace import WorkspaceStore, set_workspace_location
        from .tray import Tray

        def pump(seconds):
            root.after(round(seconds * 1000), root.quit)
            root.mainloop()

        with tempfile.TemporaryDirectory(prefix='aura-release-') as temp:
            profile = Path(temp) / 'profile.db'
            set_workspace_location(profile, Path(temp) / 'private-studio')
            workspace = WorkspaceStore(profile)
            workspace.configure(True, False, True)
            workspace.save_project('release-demo', 'A little moon garden', 'creative',
                                   'Disposable release fixture', 'Imagine a garden', expected_revision=0)
            workspace.add_entry('release-draft', 'release-demo', 'draft', 'A quiet idea',
                                'A small garden where the flowers collect moonlight.')
            prepare_display()
            root = tk.Tk()
            root.report_callback_exception = lambda *error: report['callback_errors'].append(str(error[1]))
            app = App(root, Store(profile))
            app.chat.started = True
            try:
                assert app.model_library.selected == '@original'
                app.tray = Tray(True)
                app.toggle_float()
                for key in ('@original', '@catgirl'):
                    app.set_model(app.model_library.choose(key))
                    pump(.2)
                    start = app.float_avatar.sprite_photo_key
                    position = (app.floating.winfo_x(), app.floating.winfo_y())
                    pump(1.8)
                    assert app.float_avatar.sprite_photo_key != start, key
                    assert (app.floating.winfo_x(), app.floating.winfo_y()) != position, key
                    app.play_model_motion('wave')
                    pump(.15)
                    assert app.float_avatar.sprite_state == 'waving', key
                    report['checks'].append(key + ': bundled frames, roaming and wave')
                app.set_model(app.model_library.choose('@original'))
                app.chat.open_workspace()
                panel = app.chat.workspace_panel
                pump(.5)
                room = panel.showcase.room
                assert panel.window.winfo_viewable() and room.winfo_viewable()
                assert room.model.sprite and room.key == '@original'
                before = room.position
                pump(1.2)
                assert room.position != before, (before, room.position)
                # Keep diagnostic captures separate from public release media.
                from PIL import ImageGrab
                screenshot = report_path.parent / 'verification' / 'packaged-studio.png'
                screenshot.parent.mkdir(parents=True, exist_ok=True)
                root.update_idletasks()
                x, y = room.winfo_rootx(), room.winfo_rooty()
                ImageGrab.grab(bbox=(x, y, x + room.winfo_width(), y + room.winfo_height()),
                               all_screens=True).save(screenshot)
                assert WorkspaceStore(profile).read_project('release-demo')['entries'][0]['title'] == 'A quiet idea'
                report['checks'].append('private studio: saved draft, selected model and movement')
                app.pause()
                panel.showcase.refresh()
                pump(.2)
                before = room.position
                pump(.3)
                assert room.position == before
                report['checks'].append('pause stops studio movement')
                assert not report['callback_errors'], report['callback_errors']
            finally:
                app.close()
                app = None
            assert ModelLibrary(profile).restore().data['id'] == 'aura.original.v1'
            report['checks'].append('selection persists; tray and windows close cleanly')
        report['ok'] = True
    except Exception:
        report['error'] = traceback.format_exc()
    finally:
        if app is not None:
            app.close()
        report_path.write_text(json.dumps(report, indent=2), encoding='utf-8')
    return 0 if report['ok'] else 1
