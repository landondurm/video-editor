"""Manim test: a flow diagram that builds, then a bar chart that grows. 10 s, 1080x1920, 30 fps.

Run:  uv run manim render test_scene.py FirstGenFlow   (from tools/manim/)
Text only (no LaTeX): Text() with the Sora font registered from brand/firstgen/fonts.
"""
from pathlib import Path

import manimpango
from manim import *

REPO = Path(__file__).resolve().parents[2]
manimpango.register_font(str(REPO / "brand/firstgen/fonts/Sora.ttf"))

BG = "#0B0912"
PURPLE = "#8913EB"
SOFT = "#C9A7F5"
WHITE_ = "#F4F1F8"
MUTED = "#8C8497"
FONT = "Sora"


def label(s, size=34, color=WHITE_, weight=NORMAL):
    return Text(s, font=FONT, font_size=size, color=color, weight=weight)


class FirstGenFlow(Scene):
    def construct(self):
        self.camera.background_color = BG

        title = label("How a lead becomes a job", 40, WHITE_, BOLD).move_to(UP * 6.3)
        self.play(FadeIn(title, shift=DOWN * 0.3), run_time=0.6)

        # --- 1. flow diagram (0.6 s -> ~4.6 s) -------------------------------------------
        steps = ["Ad", "Call", "Booked", "Paid"]
        nodes = VGroup()
        for i, s in enumerate(steps):
            box = RoundedRectangle(corner_radius=0.22, width=3.2, height=0.95,
                                   stroke_color=PURPLE, stroke_width=4,
                                   fill_color=PURPLE if i == len(steps) - 1 else BG, fill_opacity=1)
            t = label(s, 34, WHITE_, BOLD).move_to(box)
            nodes.add(VGroup(box, t))
        nodes.arrange(DOWN, buff=0.75).move_to(UP * 2.1)
        arrows = VGroup(*[
            Arrow(nodes[i].get_bottom(), nodes[i + 1].get_top(), buff=0.08,
                  color=SOFT, stroke_width=5, max_tip_length_to_length_ratio=0.35)
            for i in range(len(nodes) - 1)
        ])
        self.play(GrowFromCenter(nodes[0]), run_time=0.45)
        for i in range(len(arrows)):
            self.play(GrowArrow(arrows[i]), run_time=0.35)
            self.play(GrowFromCenter(nodes[i + 1]), run_time=0.4)
        # a pulse travels down the flow
        dot = Dot(nodes[0].get_center(), radius=0.13, color=WHITE_)
        path = VMobject().set_points_as_corners([n.get_center() for n in nodes])
        self.play(MoveAlongPath(dot, path), run_time=1.0, rate_func=smooth)
        self.play(Flash(nodes[-1], color=SOFT, line_length=0.35, flash_radius=1.9), FadeOut(dot), run_time=0.5)

        # --- 2. bar chart grows (~4.6 s -> 10 s) ------------------------------------------
        # hand-built chart: BarChart/DecimalNumber use MathTex (LaTeX), so bars + Text only
        values, names = [12, 19, 27, 41], ["Q1", "Q2", "Q3", "Q4"]
        colors = [SOFT, "#B074F0", "#9C45EE", PURPLE]
        base_y, unit, x0, gap = -6.4, 0.085, -2.7, 1.8
        axis = Line([-3.6, base_y, 0], [3.6, base_y, 0], color=MUTED, stroke_width=3)
        grid = VGroup(*[DashedLine([-3.6, base_y + v * unit, 0], [3.6, base_y + v * unit, 0],
                                   color=MUTED, stroke_width=1.5, stroke_opacity=0.35, dash_length=0.12)
                        for v in (10, 20, 30, 40)])
        bars = VGroup(*[
            Rectangle(width=1.05, height=v * unit, fill_color=c, fill_opacity=1, stroke_width=0)
            .move_to([x0 + i * gap, base_y + v * unit / 2, 0])
            for i, (v, c) in enumerate(zip(values, colors))
        ])
        xl = VGroup(*[label(n, 26, MUTED).next_to([x0 + i * gap, base_y, 0], DOWN, buff=0.25)
                      for i, n in enumerate(names)])
        chart_title = label("Booked jobs / quarter", 30, MUTED).move_to([0, -2.05, 0])
        self.play(Create(axis), Create(grid), FadeIn(xl), FadeIn(chart_title), run_time=0.8)
        self.play(LaggedStart(*[GrowFromEdge(b, DOWN) for b in bars], lag_ratio=0.25), run_time=1.6)
        tracker = ValueTracker(0)
        counter = always_redraw(lambda: label(f"{tracker.get_value():.0f}", 54, WHITE_, BOLD)
                                .next_to(bars[-1], UP, buff=0.22))
        self.add(counter)
        self.play(tracker.animate.set_value(41), Indicate(bars[-1], color=WHITE_, scale_factor=1.06),
                  run_time=1.0)
        # hold to exactly 10.0 s
        self.wait(max(0.0, 10.0 - self.time))
