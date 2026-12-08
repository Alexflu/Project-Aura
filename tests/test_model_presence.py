"""Regression coverage for arrival animation on the persistent model canvas."""
from pathlib import Path
from types import SimpleNamespace
import tkinter as tk
import unittest

from aura.models import draw, load_pack
from aura.presence import decorate


class ModelPresenceTests(unittest.TestCase):
    def test_arrival_stays_bounded_and_returns_to_center(self):
        try:
            root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(f'Tk display unavailable: {exc}')
        root.withdraw()
        self.addCleanup(root.destroy)
        canvas = tk.Canvas(root, width=280, height=540)
        # Exercise real Canvas coordinates without mapping a test window.
        canvas.winfo_width = lambda: 280
        canvas.winfo_height = lambda: 540
        source = Path(__file__).resolve().parents[1] / 'aura/assets/rig-reference/model.json'
        canvas.model, _ = load_pack(source)
        canvas.motion = SimpleNamespace(time=0, mouth=0, gaze=0)
        canvas.paused = canvas.reduced = False
        canvas.mood = 'neutral'
        canvas.effect = 'solid'
        canvas.arrival = 0
        for frame in range(45):
            canvas.motion.time = frame / 30
            canvas.tick = int(canvas.motion.time * 20)
            draw(canvas)
            decorate(canvas)
            x, y = canvas.coords(canvas.body_id)
            self.assertEqual(x, 140)
            self.assertGreaterEqual(y, 240, f'Accumulated arrival offset at frame {frame}')
            self.assertLessEqual(y, 270)
        self.assertEqual(canvas.coords(canvas.body_id), [140, 270])


if __name__ == '__main__':
    unittest.main()
