"""Shared look and helpers for the ISIS1225 (Estructuras de Datos y Algoritmos) video series."""
import numpy as np
from manim import *

from common import Explainer

ACCENT = BLUE_C
HL = YELLOW
OK = GREEN_C
BAD = RED_C
MUTED = GRAY_B
MONO = "DejaVu Sans Mono"


def P(x, y):
    return np.array([x, y, 0.0])


class EDABase(Explainer):
    caption_lines = 2

    def say(self, text, color=WHITE, wait=0.6, block=True):
        super().say(text, color=color, wait=wait, block=block)

    def sec(self, text):
        t = Text(text, font_size=34, color=ACCENT, weight=BOLD).move_to(UP * 3.3)
        self.play(FadeIn(t), run_time=0.5)
        return t

    def clear(self):
        if self.time < self.vo_end:  # let the running clip finish before the scene fades
            self.wait(self.vo_end - self.time + 0.3)
        gone = [m for m in self.mobjects if m is not self.caption]
        if gone:
            self.play(*[FadeOut(m) for m in gone], run_time=0.5)

    def title_scene(self, number, text, sub="ISIS1225 · Estructuras de Datos y Algoritmos"):
        n = Text(f"Video {number}", font_size=28, color=MUTED).move_to(UP * 1.4)
        t = Text(text, font_size=56, color=ACCENT, weight=BOLD).move_to(UP * 0.4)
        bar = Line(LEFT * 3.5, RIGHT * 3.5, color=ACCENT, stroke_width=6).next_to(t, DOWN, buff=0.3)
        s = Text(sub, font_size=24, color=MUTED).next_to(bar, DOWN, buff=0.35)
        self.play(FadeIn(n), Write(t), Create(bar), FadeIn(s))

    def code(self, src, pos, fs=22):
        """Left-aligned monospace block; one Text per line so lines can be highlighted by index."""
        rows = src.split("\n")
        ch = Text("MMMMMMMMMM", font=MONO, font_size=fs).width / 10
        out = VGroup(*[Text(r.strip() or ".", font=MONO, font_size=fs) for r in rows])
        for k, (r, t) in enumerate(zip(rows, out)):  # fixed line pitch; Text drops leading spaces, so indent is a shift
            t.move_to(P((len(r) - len(r.lstrip())) * ch, -k * fs * 0.024), aligned_edge=LEFT)
            if not r.strip():
                t.set_opacity(0)
        return out.move_to(pos)

    def cells(self, values, pos, size=0.8, fs=26, color=WHITE):
        sq = VGroup(*[Square(size, color=color) for _ in values]).arrange(RIGHT, buff=0)
        labels = VGroup(*[Text(str(v), font_size=fs).move_to(s) for v, s in zip(values, sq)])
        return VGroup(sq, labels).move_to(pos)
