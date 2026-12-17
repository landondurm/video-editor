"""Manim overlay scenes for the graphics step: rendered TRANSPARENT (tools/overlay.py → ProRes 4444 alpha .mov),
timed to the music's beats (librosa → tools/overlay.py → OVERLAY_PROPS).

Props (JSON in the OVERLAY_PROPS env var, written by tools/overlay.py):
  dur, fps, w, h            the part's length and canvas (the job's base fps and size)
  beats, downbeats          beat times INSIDE this part, seconds from the part's start (may be empty)
  top, bottom               the clear band (canvas pixel rows) the graphic must fit in: it scales down to fit and
                            centres there. Measure it on the job's footage (short-form: inside y 200-880, never over
                            the face). Fallback: y = centre row, natural size.
  + the scene's own props (below)
No LaTeX anywhere: Text() only (Sora from brand/firstgen/fonts). Panels carry their own dark fill so they read over
any footage (an overlay has nothing behind it at render time).
"""
import json, os
from pathlib import Path

import manimpango
from manim import *

REPO = Path(__file__).resolve().parents[2]
manimpango.register_font(str(REPO / "brand/firstgen/fonts/Sora.ttf"))
P = json.loads(os.environ.get("OVERLAY_PROPS", "{}"))
PURPLE, SOFT, INK, PANEL = "#8913EB", "#C9A7F5", "#F4F1F8", "#151024"


def fit(group):
    """scale into the props band (top/bottom rows, 90 % of the width) and centre there"""
    if "top" in P and "bottom" in P:
        hu = (P["bottom"] - P["top"]) * config.frame_height / config.pixel_height
        k = min(1.0, hu / group.height, 0.9 * config.frame_width / group.width); group.scale(k)
        group.move_to([0, px_y((P["top"] + P["bottom"]) / 2), 0])
    else:
        group.move_to([0, px_y(P.get("y", 560)), 0])
    return group


def px_y(y):                                     # canvas pixel row → manim units (frame_height 16 ↔ canvas height)
    return (config.pixel_height / 2 - y) * config.frame_height / config.pixel_height


class BeatScene(Scene):
    """sequential Manim timeline that lands each step ON a beat and always ends exactly at `dur`"""
    def setup(self):
        self.dur = float(P.get("dur", 5)); self.beats = [b for b in P.get("beats", []) if 0.15 <= b < self.dur - 0.4]
        self.down = set(round(b, 3) for b in P.get("downbeats", []))

    def now(self):
        return self.renderer.time

    def until(self, t):
        if t - self.now() > 1 / config.frame_rate: self.wait(t - self.now())

    def slots(self, n, start=0.2, gap=0.45):
        """n hit times: the next n beats (skipping beats closer than 0.3 s), else an even grid"""
        out, last = [], -1
        for b in self.beats:
            if b >= start and b - last >= 0.3: out.append(b); last = b
            if len(out) == n: return out
        t = out[-1] + gap if out else start
        while len(out) < n: out.append(t); t += gap
        return out

    def finish(self):
        self.until(self.dur)


class BeatFlow(BeatScene):
    """a flow (title + steps, last one highlighted): each node pops on a beat, the arrows draw between beats,
    then a pulse runs down the flow and the last node flashes on the next downbeat.
    props: title, steps[], direction "down" (default) | "row" (wide, shallow bands), top/bottom (or y)"""
    def construct(self):
        steps = P.get("steps", ["Ad", "Call", "Booked", "Paid"]); title = P.get("title", "")
        nodes = VGroup()
        row = P.get("direction") == "row"
        for i, s in enumerate(steps):
            last = i == len(steps) - 1
            tw = Text(s, font="Sora", font_size=32, weight=BOLD).width
            box = RoundedRectangle(corner_radius=0.2, width=max(2.0, tw + 0.7) if row else 3.3, height=0.9, stroke_color=PURPLE, stroke_width=4,
                                   fill_color=PURPLE if last else PANEL, fill_opacity=1 if last else 0.94)
            nodes.add(VGroup(box, Text(s, font="Sora", font_size=32, color=INK, weight=BOLD).move_to(box)))
        nodes.arrange(RIGHT if row else DOWN, buff=0.55)
        group = VGroup(nodes)
        if title:
            tt = Text(title, font="Sora", font_size=34, color=INK, weight=BOLD)
            bg = RoundedRectangle(corner_radius=0.18, width=tt.width + 0.6, height=tt.height + 0.4, stroke_width=0,
                                  fill_color=PANEL, fill_opacity=0.94)
            head = VGroup(bg, tt).next_to(nodes, UP, buff=0.45); group.add(head)
        fit(group)
        ends = (lambda i: (nodes[i].get_right(), nodes[i + 1].get_left())) if row else (lambda i: (nodes[i].get_bottom(), nodes[i + 1].get_top()))
        arrows = [Arrow(*ends(i), buff=0.06, color=SOFT, stroke_width=5,
                        max_tip_length_to_length_ratio=0.35) for i in range(len(nodes) - 1)]
        hits = self.slots(len(nodes) + (1 if title else 0) + 1)
        k = 0
        if title:
            self.until(hits[0]); self.play(FadeIn(head, shift=DOWN * 0.2), run_time=0.25); k = 1
        for i, n in enumerate(nodes):
            if i:
                lead = min(0.22, max(0.08, hits[k] - self.now() - 0.02))
                self.until(hits[k] - lead); self.play(GrowArrow(arrows[i - 1]), run_time=lead)
            self.until(hits[k]); self.play(GrowFromCenter(n), run_time=0.2, rate_func=rush_from); k += 1
        dot = Dot(nodes[0].get_center(), radius=0.12, color=INK)
        path = VMobject().set_points_as_corners([n.get_center() for n in nodes])
        run = max(0.3, min(1.0, hits[k] - self.now() - 0.05))
        self.play(MoveAlongPath(dot, path), run_time=run, rate_func=smooth)
        self.until(hits[k]); self.play(Flash(nodes[-1], color=SOFT, line_length=0.3, flash_radius=1.9), FadeOut(dot), run_time=0.35)
        for b in self.beats:                                      # hold, breathing on the beat until the part ends
            if b > self.now() + 0.05 and b < self.dur - 0.3:
                self.until(b); self.play(nodes[-1].animate.scale(1.06), run_time=0.08); self.play(nodes[-1].animate.scale(1 / 1.06), run_time=0.14)
        self.finish()
