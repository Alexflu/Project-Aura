"""Real Tk sprite/roaming checks with disposable data and optional screenshots."""
import argparse
import ctypes
import faulthandler
import json
from pathlib import Path
import sys
import tempfile
import threading
import time
import tkinter as tk
from types import SimpleNamespace
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from aura.core import Store
from aura.ui import App, prepare_display


def pump(root, seconds=.25):
    # update() can wait forever for an idle queue with two expensive legacy
    # renderers. Use the production event loop with a bounded timer instead.
    root.after(round(seconds * 1000), root.quit)
    root.mainloop()


def position(app):
    return app.floating.winfo_x(), app.floating.winfo_y()


def capture(window, path):
    from PIL import ImageGrab
    window.lift()
    window.update_idletasks()
    hwnd = ctypes.windll.user32.GetAncestor(window.winfo_id(), 2)
    ImageGrab.grab(window=hwnd).save(path)


def cancel_native_menu(thread_id):
    from ctypes import wintypes as w
    class Info(ctypes.Structure):
        _fields_ = [('cbSize',w.DWORD),('flags',w.DWORD),('active',w.HWND),
                    ('focus',w.HWND),('capture',w.HWND),('menu',w.HWND),
                    ('move',w.HWND),('caret',w.HWND),('rect',w.RECT)]
    api = ctypes.windll.user32
    api.GetGUIThreadInfo.argtypes = [w.DWORD,ctypes.POINTER(Info)]
    api.PostMessageW.argtypes = [w.HWND,w.UINT,w.WPARAM,w.LPARAM]
    info = Info()
    info.cbSize = ctypes.sizeof(info)
    if api.GetGUIThreadInfo(thread_id,ctypes.byref(info)) and info.menu:
        api.PostMessageW(info.menu,0x001F,0,0)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--screenshots', type=Path)
    parser.add_argument('--model', choices=('@catgirl', '@original'), default='@catgirl')
    args = parser.parse_args()
    if args.screenshots:
        args.screenshots.mkdir(parents=True, exist_ok=True)
    prepare_display()
    faulthandler.dump_traceback_later(30)
    errors = []
    with tempfile.TemporaryDirectory() as temp:
        profile = Path(temp) / 'state.db'
        root = tk.Tk()
        app = App(root, Store(profile))
        app.chat.started = True  # Never open a provider connection in this smoke.
        root.report_callback_exception = lambda *error: errors.append(str(error[1]))
        try:
            index = next(i for i, (key, _) in enumerate(app.model_entries) if key == args.model)
            app.model_list.selection_clear(0, tk.END)
            app.model_list.selection_set(index)
            app.choose_library_model()
            app.tabs.select(app.model_page)
            app.toggle_float()
            pump(root, .15)
            start = position(app)
            pump(root, 2)
            walked = position(app)
            assert abs(walked[0] - start[0]) > 25, (start, walked, app.float_avatar.sprite_state)
            assert app.float_avatar.sprite_state in ('running-left', 'running-right')
            print('Live roaming passed', flush=True)
            if args.screenshots:
                capture(app.floating, args.screenshots / (args.model[1:]+'-walking.png'))
                capture(root, args.screenshots / 'models.png')

            app.pause()
            pump(root, .15)
            stopped = position(app)
            frame = app.float_avatar.sprite_photo_key
            pump(root, .35)
            assert position(app) == stopped and app.float_avatar.sprite_photo_key == frame
            app.pause()
            app.reduced.set(True)
            app.save_preferences()
            pump(root, .3)
            assert app.float_avatar.sprite_state == 'idle'
            stopped = position(app)
            pump(root, .3)
            assert position(app) == stopped
            app.reduced.set(False)
            app.save_preferences()
            print('Pause and reduced motion passed', flush=True)

            app.open_controls()
            pump(root, .1)
            stopped = position(app)
            pump(root, .3)
            assert position(app) == stopped
            app.control_wheel.dismiss()
            popup = tk.Menu(root, tearoff=False)
            popup.add_command(label='Smoke menu')
            observed = []
            # A Windows native menu blocks Tk timers. Cancel only this test
            # window's menu through its own message queue, without keyboard input.
            hwnd = ctypes.windll.user32.GetAncestor(root.winfo_id(), 2)
            thread_id = ctypes.windll.user32.GetWindowThreadProcessId(hwnd,None)
            timers = [threading.Timer(delay, lambda: observed.append(
                (app.float_avatar.sprite_menu_open, app.float_avatar.sprite_position))) for delay in (.1,.25)]
            timers.append(threading.Timer(.35, lambda: cancel_native_menu(thread_id)))
            for timer in timers:
                timer.start()
            app.popup_menu(popup, 200, 200)
            for timer in timers:
                timer.join(timeout=1)
            pump(root, .4)
            assert len(observed) == 2 and all(item[0] for item in observed), observed
            assert observed[0][1] == observed[1][1], observed
            popup.unpost()
            pump(root, .1)
            assert not app.float_avatar.sprite_menu_open
            popup.destroy()
            print('Wheel and popup controls passed', flush=True)

            x, y = position(app)
            app.begin_float_drag(SimpleNamespace(x_root=x+50, y_root=y+50))
            app.move_float_drag(SimpleNamespace(x_root=x+30, y_root=y+30))
            pump(root, .2)
            dragged = position(app)
            pump(root, .3)
            assert position(app) == dragged
            app.end_float_drag()

            app.chat.busy = True
            pump(root, .2)
            assert app.float_avatar.sprite_state == 'running'
            stopped = position(app)
            pump(root, .3)
            assert position(app) == stopped
            app.chat.dialogs = {'smoke-approval': object()}
            pump(root, .2)
            assert app.float_avatar.sprite_state == 'waiting'
            app.chat.dialogs = {}
            app.chat.record_chat = Mock()
            app.chat.handle({'method':'turn/completed', 'params':{'turn':{'id':'smoke-turn','status':'completed'}}})
            pump(root, .2)
            assert app.float_avatar.sprite_state == 'review'
            app.chat.fail('Smoke failure')
            pump(root, .2)
            assert app.float_avatar.sprite_state == 'failed'

            app.catgirl_roaming.set(False)
            app.set_catgirl_roaming()
            pump(root, 1.4)
            app.play_model_motion('jump')
            pump(root, .2)
            assert app.float_avatar.sprite_state == 'jumping'
            pump(root, 1)
            assert app.float_avatar.sprite_state == 'idle'
            original_width = app.float_avatar.model_photo.width()
            app.resize_float(1.15)
            pump(root, .2)
            assert app.float_avatar.model_photo.width() > original_width
            app.resize_float(1 / 1.15)
            pump(root, .2)
            assert abs(app.float_avatar.model_photo.width() - original_width) <= 1

            if args.screenshots:
                for page, name in ((app.chat_page,'chat'),(app.look_page,'appearance'),
                    (app.presence_page,'presence'),(app.gear_page,'equipment'),
                    (app.prefs_page,'interests'),(app.connect_page,'connection'),(app.data_page,'data')):
                    app.tabs.select(page)
                    pump(root, .1)
                    capture(root, args.screenshots / (name+'.png'))
            app.clear_model()
            pump(root, .1)
            assert app.avatar.model is None
            app.set_model(app.model_library.choose('@illustrated'))
            pump(root, .1)
            assert app.float_avatar.stage_key[0] == 'model'
            app.set_model(app.model_library.choose('@catgirl'))
            pump(root, .1)
            assert app.float_avatar.stage_key[0] == 'sprite'
            app.set_model(app.model_library.choose('@original'))
            pump(root, .1)
            assert app.float_avatar.stage_key[0] == 'sprite'
            app.set_model(app.model_library.choose(args.model))
            assert not errors, errors
        finally:
            app.chat.dialogs = {}
            app.close()

        root = tk.Tk()
        app = App(root, Store(profile))
        app.chat.started = True
        try:
            pump(root, .2)
            assert app.model_library.selected == args.model
            assert app.model.sprite and not app.catgirl_roaming.get()
        finally:
            app.close()
    print(json.dumps({'ok':True,'model':args.model,'desktop_start':start,'desktop_after_walk':walked,
        'checks':['selection','live timer and desktop movement','pause','reduced motion',
                  'control wheel','popup menu','dragging','work','approval','completion','failure',
                  'manual jump','larger/smaller','existing models','restart and roaming preference'],
        'callback_errors':errors}))
    faulthandler.cancel_dump_traceback_later()


if __name__ == '__main__':
    main()
