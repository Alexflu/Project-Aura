"""Tray lifecycle and per-profile relaunch recovery. Tk runs only on its own thread."""
import ctypes
import hashlib
import json
import os
from pathlib import Path
import queue
from PIL import Image, ImageDraw


class Instance:
    """A second launch signals the existing profile instead of creating a duplicate."""
    def __init__(self, path, command="studio"):
        self.primary=True;self.mutex=None;self.event=None;self.workspace_event=None
        self.mode_events = {}
        if os.name!='nt':return
        from ctypes import wintypes
        self.api=ctypes.WinDLL('kernel32',use_last_error=True)
        self.api.CreateMutexW.argtypes=[ctypes.c_void_p,wintypes.BOOL,wintypes.LPCWSTR]
        self.api.CreateMutexW.restype=wintypes.HANDLE
        self.api.CreateEventW.argtypes=[ctypes.c_void_p,wintypes.BOOL,wintypes.BOOL,wintypes.LPCWSTR]
        self.api.CreateEventW.restype=wintypes.HANDLE
        self.api.SetEvent.argtypes=[wintypes.HANDLE]
        self.api.WaitForSingleObject.argtypes=[wintypes.HANDLE,wintypes.DWORD]
        self.api.CloseHandle.argtypes=[wintypes.HANDLE]
        key=hashlib.sha256(str(Path(path).resolve()).lower().encode()).hexdigest()[:24]
        self.mutex=self.api.CreateMutexW(None,False,'Local\\ProjectAura-'+key)
        if not self.mutex:raise OSError('Aura instance guard could not start.')
        self.primary=ctypes.get_last_error()!=183
        self.event=self.api.CreateEventW(None,False,False,'Local\\ProjectAura-recover-'+key)
        self.workspace_event=self.api.CreateEventW(None,False,False,'Local\\ProjectAura-workspace-'+key)
        self.mode_events = {mode: self.api.CreateEventW(None,False,False,'Local\\ProjectAura-mode-'+mode+'-'+key) for mode in ('avatar','voice')}
        if not self.event or not self.workspace_event:
            self.close();raise OSError('Aura recovery event could not start.')
        if not all(self.mode_events.values()):
            self.close();raise OSError('Aura mode event could not start.')
        if not self.primary:self.api.SetEvent(self.mode_events.get(command) or (self.workspace_event if command=="workspace" else self.event))

    def requested(self):
        return bool(self.event and self.api.WaitForSingleObject(self.event,0)==0)

    def workspace_requested(self):
        return bool(self.workspace_event and self.api.WaitForSingleObject(self.workspace_event,0)==0)

    def mode_requested(self):
        return next((mode for mode, handle in self.mode_events.items() if self.api.WaitForSingleObject(handle,0)==0), None)

    def close(self):
        for handle in (*self.mode_events.values(),self.workspace_event,self.event,self.mutex):
            if handle:self.api.CloseHandle(handle)
        self.workspace_event=self.event=self.mutex=None
        self.mode_events = {}


def icon_image():
    im=Image.new('RGBA',(64,64))
    d=ImageDraw.Draw(im)
    d.rounded_rectangle((2,2,62,62),radius=17,fill='#191E35',outline='#B6A0FF',width=3)
    d.polygon([(32,10),(53,50),(42,50),(32,28),(22,50),(11,50)],fill='#B6A0FF')
    d.ellipse((27,39,37,49),fill='#85E9F1')
    return im


class Tray:
    def __init__(self, visible=True, mode="avatar"):
        import pystray
        self.commands=queue.SimpleQueue()
        self.desired=bool(visible)
        def send(name):return lambda icon,item:self.commands.put(name)
        self.icon=pystray.Icon('ProjectAura',icon_image(),'Project Aura · ' + ('Voice only' if mode == 'voice' else 'Avatar companion'),pystray.Menu(
            pystray.MenuItem('Open conversation' if mode == 'voice' else 'Open Studio',send('studio'),default=True),
            pystray.MenuItem('Start / end voice call',send('call')),
            pystray.MenuItem('Mute / unmute microphone',send('mute')),
            pystray.MenuItem('Private workspace',send('workspace')),
            pystray.MenuItem('Show / hide Aura',send('float'),visible=mode == 'avatar'),
            pystray.MenuItem('Switch to Avatar companion' if mode == 'voice' else 'Switch to Voice only',send('mode')),
            pystray.MenuItem('Pause / resume',send('pause')),
            pystray.MenuItem('Restart Aura',send('restart')),
            pystray.MenuItem('Quit Aura',send('quit'))))
        self.icon.run_detached(setup=lambda icon:setattr(icon,"visible",self.desired))

    @property
    def visible(self):return self.icon.visible

    @visible.setter
    def visible(self,value):
        self.desired=bool(value)
        self.icon.visible=self.desired

    def close(self):self.icon.stop()


class Preferences:
    def __init__(self,path):
        self.path=Path(path);self.tray_visible=True;self.catgirl_roaming=True
        if self.path.exists():
            try:
                if self.path.stat().st_size>1024:raise ValueError()
                data=json.loads(self.path.read_text(encoding='utf-8'))
                if not isinstance(data,dict) or not {'tray_visible'} <= set(data) <= {'tray_visible','catgirl_roaming'}:raise ValueError()
                if type(data['tray_visible']) is not bool or type(data.get('catgirl_roaming',True)) is not bool:raise ValueError()
                self.tray_visible=data['tray_visible']
                self.catgirl_roaming=data.get('catgirl_roaming',True)
            except (ValueError,TypeError):
                # Keep an invalid file for recovery; fall back to visible controls.
                self.tray_visible=True

    def save(self,visible,*,catgirl_roaming=None):
        roaming=self.catgirl_roaming if catgirl_roaming is None else bool(catgirl_roaming)
        temp=self.path.with_suffix('.tmp')
        temp.write_text(json.dumps({'tray_visible':bool(visible),'catgirl_roaming':roaming}),encoding='utf-8')
        temp.replace(self.path);self.tray_visible=bool(visible);self.catgirl_roaming=roaming
