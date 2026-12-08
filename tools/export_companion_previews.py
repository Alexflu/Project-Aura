"""Render public previews from shipped artwork and a disposable studio profile."""
from pathlib import Path
import sys
import tempfile
import tkinter as tk
from PIL import Image, ImageDraw, ImageFont, ImageGrab
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from aura.core import Store
from aura.sprite_model import load_original, load_catgirl
from aura.ui import prepare_display
from aura.workspace_showcase import StudioRoom

OUTPUT = Path(__file__).resolve().parents[1] / 'docs/images'


def preview(model, filename, title):
    frames = []
    try:
        font = ImageFont.truetype('segoeui.ttf', 17)
    except OSError:
        font = ImageFont.load_default(size=17)
    segments = ((1.6,'running-right'),(1.0,'waving'),(.9,'jumping'),
                (1.6,'look'),(1.0,'running'),(1.6,'running-left'))
    for duration, state in segments:
        for index in range(round(duration*10)):
            elapsed = index/10
            frame = Image.new('RGBA',(384,280),'#141526')
            draw = ImageDraw.Draw(frame)
            draw.text((18,14),title,font=font,fill='#e9def9')
            label = {'running-right':'Walk','running-left':'Walk','running':'Think'}.get(state,state.title())
            draw.text((18,43),label,font=font,fill='#b49be3')
            draw.line((16,259,368,259),fill='#554a71',width=2)
            _, sprite = model.frame(state,elapsed,gaze=elapsed/duration*360)
            x = 72+int(elapsed/duration*80) if state=='running-right' else 152-int(elapsed/duration*80) if state=='running-left' else 152
            frame.alpha_composite(sprite,(x,50))
            frames.append(frame.convert('RGB').quantize(colors=128))
    frames[0].save(OUTPUT/filename,save_all=True,append_images=frames[1:],duration=100,loop=0,optimize=False,disposal=2)


def studio():
    import ctypes
    from ctypes import wintypes
    prepare_display()
    with tempfile.TemporaryDirectory(prefix='aura-public-demo-') as temporary:
        owner = Store(Path(temporary)/'demo.db')
        root=tk.Tk()
        root.title('Project Aura public studio demonstration')
        root.resizable(False, False)
        root.attributes('-toolwindow', True)
        root.geometry('960x300')
        room=StudioRoom(root,owner.path)
        room.pack(fill='both',expand=True)
        room.update_state(room.room, False)
        try:
            root.after(400,root.quit)
            root.mainloop()
            api=ctypes.windll.user32
            api.GetAncestor.argtypes=[wintypes.HWND,wintypes.UINT]
            api.GetAncestor.restype=wintypes.HWND
            hwnd=api.GetAncestor(root.winfo_id(),2)
            ImageGrab.grab(window=hwnd).save(OUTPUT/'private-studio.png')
        finally:
            root.destroy()


def main():
    OUTPUT.mkdir(parents=True,exist_ok=True)
    preview(load_original(),'original-aura-motion.gif','Original Aura')
    preview(load_catgirl(),'anthropomorphic-aura-motion.gif','Anthropomorphic Aura')
    studio()
    print('Rendered both model GIFs and an actual studio canvas with disposable data.')


if __name__=='__main__':
    main()
