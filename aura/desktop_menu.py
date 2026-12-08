"""Short-lived dismissal tracking for a native Tk avatar context menu.

The withdrawn controls window does not reliably receive outside-click/focus
events. Windows tracking exists only while this popup is open; no hook, worker
thread or permanent input listener is installed.
"""
from dataclasses import dataclass
import os
import sys
import time
import tkinter as tk


@dataclass(frozen=True)
class PopupState:
    buttons: int = 0
    pressed: int = 0
    escape: bool = False
    inside: bool = False
    foreground: object = None
    owned_foreground: bool = False
    visible: bool = True


class _WindowsMenuState:
    native=True
    def __init__(self):
        import ctypes as c
        from ctypes import wintypes as w
        self.c,self.w=c,w
        self.user=c.WinDLL('user32',use_last_error=True)
        kernel=c.WinDLL('kernel32',use_last_error=True)
        kernel.GetCurrentThreadId.restype=w.DWORD
        self.thread=kernel.GetCurrentThreadId();self.pid=os.getpid()
        self.callback=c.WINFUNCTYPE(w.BOOL,w.HWND,w.LPARAM)
        specs={
            'GetAsyncKeyState':([c.c_int],c.c_short),
            'GetCursorPos':([c.POINTER(w.POINT)],w.BOOL),
            'WindowFromPoint':([w.POINT],w.HWND),
            'GetWindowThreadProcessId':([w.HWND,c.POINTER(w.DWORD)],w.DWORD),
            'GetClassNameW':([w.HWND,w.LPWSTR,c.c_int],c.c_int),
            'GetForegroundWindow':([],w.HWND),
            'IsWindowVisible':([w.HWND],w.BOOL),
            'EnumThreadWindows':([w.DWORD,self.callback,w.LPARAM],w.BOOL),
            'EndMenu':([],w.BOOL),
        }
        for name,(args,result) in specs.items():
            api=getattr(self.user,name);api.argtypes=args;api.restype=result

    def _owned(self,handle):
        pid=self.w.DWORD()
        thread=self.user.GetWindowThreadProcessId(handle,self.c.byref(pid)) if handle else 0
        return pid.value==self.pid and thread==self.thread

    def _native_menu(self,handle):
        if not self._owned(handle):return False
        name=self.c.create_unicode_buffer(64)
        return bool(self.user.GetClassNameW(handle,name,len(name))) and name.value=='#32768'

    def read(self,menu):
        buttons=pressed=0
        for index,key in enumerate((0x01,0x02,0x04,0x05,0x06)):
            value=self.user.GetAsyncKeyState(key)
            if value & 0x8000:buttons|=1<<index
            # Capture a complete fast click between samples too. The high-bit
            # transition remains the fallback if another app consumes this bit.
            if value & 1:pressed|=1<<index
        point=self.w.POINT()
        inside=bool(self.user.GetCursorPos(self.c.byref(point))) and self._native_menu(self.user.WindowFromPoint(point))
        visible=[]
        @self.callback
        def visit(handle,_):
            if self.user.IsWindowVisible(handle) and self._native_menu(handle):visible.append(handle)
            return True
        self.user.EnumThreadWindows(self.thread,visit,0)
        foreground=self.user.GetForegroundWindow()
        return PopupState(buttons,pressed,bool(self.user.GetAsyncKeyState(0x1B)&0x8000),
                          inside,foreground,self._owned(foreground),bool(visible))

    def end_menu(self):
        self.user.EndMenu()


class _TkMenuState:
    def read(self,menu):
        try:
            x,y=menu.winfo_pointerxy();widget=menu.winfo_containing(x,y)
            inside=widget is not None and (str(widget)==str(menu) or str(widget).startswith(str(menu)+'.'))
            focused=menu.focus_displayof() is not None
            return PopupState(inside=inside,foreground='tk' if focused else 'outside-tk',owned_foreground=focused,
                              visible=bool(menu.winfo_ismapped()))
        except tk.TclError:
            return PopupState(visible=False)

    def end_menu(self):
        pass


class AvatarPopup:
    """Keep existing menu commands; call show(x,y), then close() on shutdown.

    show() queues posting after_idle, so the caller's voice/animation tick can
    finish and schedule its successor before Tk enters its native nested loop.
    A monitor with read(menu)/end_menu() can be injected for focused tests.
    """
    def __init__(self,root,menu,*,monitor=None,interval_ms=35,clock=time.monotonic):
        self.root,self.menu=root,menu
        self.monitor=monitor if monitor is not None else (_WindowsMenuState() if sys.platform=='win32' else _TkMenuState())
        self.interval=max(15,min(100,int(interval_ms)));self.clock=clock
        self._generation=0;self._active=False;self._post_job=self._poll_job=None
        self._posting_token=None;self._buttons=0;self._foreground=None
        self._owned_focus_seen=self._seen_menu=False;self._opened_at=0.
        menu.bind('<Escape>',self._escape,add='+')
        menu.bind('<Unmap>',self._unmap,add='+')
        root.bind('<FocusOut>',self._focus_out,add='+')
        menu.bind('<FocusOut>',self._focus_out,add='+')
        root.bind('<Destroy>',self._destroy,add='+')
        root.bind('<ButtonPress>',self._tk_press,add='+')
        menu.bind('<ButtonPress>',self._tk_press,add='+')

    @property
    def is_open(self):
        return self._active

    def show(self,x,y):
        self.close()
        self._generation+=1;token=self._generation;self._active=True
        self._post_job=self.root.after_idle(self._post,token,int(x),int(y))

    def _post(self,token,x,y):
        if token!=self._generation or not self._active:return
        self._post_job=None;self._posting_token=token
        try:
            initial=self.monitor.read(self.menu)
            self._buttons=initial.buttons;self._foreground=initial.foreground
            self._owned_focus_seen=initial.owned_foreground;self._seen_menu=False
            self._opened_at=self.clock()
            # Must be registered before tk_popup, whose Windows call is nested.
            self._poll_job=self.root.after(self.interval,self._poll,token)
            self.menu.tk_popup(x,y)
        except tk.TclError:
            pass  # The host or menu may have been destroyed by its own command.
        finally:
            if self._posting_token==token:self._posting_token=None
            if self._generation==token:self.close()

    def _poll(self,token):
        if token!=self._generation or not self._active:return
        self._poll_job=None
        try:
            state=self.monitor.read(self.menu)
            presses=state.pressed | (state.buttons & ~self._buttons)
            self._buttons=state.buttons
            # GetForegroundWindow may briefly return NULL while Windows hands
            # activation to the popup. Unknown focus is not another application.
            known_foreign=bool(state.foreground) and not state.owned_foreground
            lost_focus=known_foreign and (self._owned_focus_seen or state.foreground!=self._foreground)
            vanished=not state.visible and (self._seen_menu or self.clock()-self._opened_at>.8)
            if state.escape or (presses and not state.inside) or lost_focus or vanished:
                self.close();return
            self._owned_focus_seen|=state.owned_foreground;self._seen_menu|=state.visible
            self._poll_job=self.root.after(self.interval,self._poll,token)
        except tk.TclError:
            self.close()

    def close(self):
        was_active=self._active;self._active=False;self._generation+=1
        for name in ('_post_job','_poll_job'):
            job=getattr(self,name);setattr(self,name,None)
            if job is not None:
                try:self.root.after_cancel(job)
                except tk.TclError:pass
        if not was_active:return
        if self._posting_token is not None:self.monitor.end_menu()
        try:self.menu.unpost()
        except tk.TclError:pass
        try:
            grab=self.menu.grab_current()
            if grab is not None and (str(grab)==str(self.menu) or str(grab).startswith(str(self.menu)+'.')):
                grab.grab_release()
        except (tk.TclError,KeyError):pass

    def _escape(self,event=None):
        if self._active:self.close();return 'break'

    def _unmap(self,event):
        if event.widget==self.menu:self.close()

    def _destroy(self,event):
        if event.widget==self.root:self.close()

    def _focus_out(self,event=None):
        # Opening a native menu also blurs its Tk owner. The monitor distinguishes
        # that handoff from changing applications; never close on blur alone.
        if self._active and self._posting_token is not None:
            if self._poll_job is not None:
                try:self.root.after_cancel(self._poll_job)
                except tk.TclError:pass
            self._poll_job=self.root.after(0,self._poll,self._generation)

    def _tk_press(self,event):
        if not self._active:return
        if getattr(self.monitor,'native',False):
            # A Windows HMENU is not a Tk widget returned by winfo_containing.
            # Its real native hit test must decide whether this click is inside.
            self._focus_out();return
        try:
            widget=self.menu.winfo_containing(event.x_root,event.y_root)
            inside=widget is not None and (str(widget)==str(self.menu) or str(widget).startswith(str(self.menu)+'.'))
            if not inside:self.close()
        except tk.TclError:self.close()
