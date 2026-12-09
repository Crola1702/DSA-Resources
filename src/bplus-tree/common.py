import json
import os
import sys
from pathlib import Path

from manim import *

from narrate import translate, wav_path, wav_seconds

LANG = os.environ.get("VO_LANG", "en")  # "es" speaks and shows translations/<video>.es.json captions
CAPTIONS = os.environ.get("VO_CAPTIONS", "1") != "0"  # VO_CAPTIONS=0 keeps the voice-over timing but draws no subtitles


class Explainer(Scene):
    """Shared helpers for explainer videos: boxes, captions, headings, scene resets."""

    caption = None
    caption_lines = 1  # 2 wraps captions longer than 60 characters (keep ~1 unit of free space at the bottom)

    def setup(self):
        self.vo = []
        self.vo_end = 0

    def tear_down(self):
        suffix = "" if LANG == "en" else f".{LANG}"
        timeline = Path(__file__).parent / "narration" / f"{type(self).__name__}{suffix}.json"
        timeline.write_text(json.dumps(self.vo))

    def box(self, text, color, pos, w=3.0, h=0.9, fs=20):
        rect = RoundedRectangle(width=w, height=h, corner_radius=0.15, color=color)
        # one Text per line so multi-line labels stay centered
        label = VGroup(*[Text(l, font_size=fs, color=color) for l in text.split("\n")]).arrange(DOWN, buff=0.1)
        return VGroup(rect, label.move_to(rect)).move_to(pos)

    def link(self, a, b, color=WHITE):
        return Arrow(a.get_right(), b.get_left(), buff=0.05, color=color)

    def lit(self, b, color):
        return b[0].animate.set_fill(color, 0.35)

    def say(self, text, color=YELLOW, wait=1.2, block=True):
        """Caption + voice-over. block=False returns right after the caption appears so the next
        animations play over the speech; the next say() waits for this clip to finish first."""
        text = translate(text, sys.modules[type(self).__module__].__file__, LANG)
        clip = wav_path(text)
        if clip.exists():
            if self.time < self.vo_end:
                self.wait(self.vo_end - self.time + 0.2)
            # add_sound drops late clips in long scenes, so start times go to a timeline for `narrate.py --mux`
            self.vo.append((round(self.time, 2), str(clip)))
            self.vo_end = self.time + wav_seconds(clip)
            wait = max(wait, wav_seconds(clip) - 0.6 + 0.3) if block else 0
        if not CAPTIONS:
            self.wait(0.6 + wait)  # same timing as the caption fade + hold, nothing drawn
            return
        shown = text
        if self.caption_lines == 2 and len(shown) > 60:
            gaps = [i for i, c in enumerate(shown) if c == " "]
            cut = min(gaps, key=lambda i: abs(i - len(shown) / 2))
            shown = shown[:cut] + "\n" + shown[cut + 1:]
        new = Text(shown, font_size=26, color=color)
        new.scale_to_fit_width(min(new.width, config.frame_width - 1))  # long captions shrink instead of clipping
        new.to_edge(DOWN, buff=0.5)
        if self.caption is not None and self.caption in self.mobjects:
            self.play(Transform(self.caption, new), run_time=0.6)
        else:
            self.caption = new
            self.play(FadeIn(new), run_time=0.6)
        if wait > 0:
            self.wait(wait)

    def head(self, text, color=WHITE):
        new = Text(text, font_size=30, color=color).move_to(UP * 2.4)
        self.play(FadeIn(new), run_time=0.5)

    def reset(self, title):
        self.play(*[FadeOut(m) for m in self.mobjects if m is not title], run_time=0.6)
        self.caption = None

    def title_card(self, title_text, subs, intro=None):
        title = Text(title_text, font_size=46)
        lines = VGroup(*[Text(t, font_size=26, color=c) for t, c in subs]).arrange(DOWN, buff=0.35)
        lines.next_to(title, DOWN, buff=0.5)
        self.play(Write(title))
        self.play(FadeIn(lines))
        if intro:
            # spoken while the card is still up; the caption is replaced by the first say() of the next section
            self.say(intro)
        else:
            self.wait(1.5)
        self.play(FadeOut(lines), title.animate.scale(0.65).to_edge(UP))
        return title
