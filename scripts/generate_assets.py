#!/usr/bin/env python3
"""Generate Swiss-editorial × minimal UNIX terminal SVGs for 0924haruto12's GitHub profile."""

from __future__ import annotations

import math
import pathlib
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from xml.sax.saxutils import escape

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"

FONT_MONO = "'JetBrains Mono', 'SFMono-Regular', ui-monospace, Menlo, Consolas, monospace"
FONT_SANS = "Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
FONT_JP = "'Hiragino Kaku Gothic ProN', 'Yu Gothic', 'Meiryo', sans-serif"


@dataclass(frozen=True)
class Theme:
    name: str
    canvas_mask: str
    surface: str
    hairline: str
    hairline_sub: str
    ink_primary: str
    ink_secondary: str
    ink_muted: str
    ridge_mid: str
    ridge_hi: str
    accent: str


DARK = Theme(
    name="dark",
    canvas_mask="#0D1117",
    surface="#161B22",
    hairline="#30363D",
    hairline_sub="#21262D",
    ink_primary="#F0F6FC",
    ink_secondary="#8B949E",
    ink_muted="#6E7681",
    ridge_mid="#484F58",
    ridge_hi="#C9D1D9",
    accent="#3B82F6",
)

LIGHT = Theme(
    name="light",
    canvas_mask="#FFFFFF",
    surface="#F6F8FA",
    hairline="#D0D7DE",
    hairline_sub="#E5E9F0",
    ink_primary="#0D1117",
    ink_secondary="#57606A",
    ink_muted="#6E7781",
    ridge_mid="#94A3B8",
    ridge_hi="#1F2328",
    accent="#2563EB",
)


def smooth_ridge_path(pts: list[tuple[float, float]]) -> str:
    """Convert sampled (x, y) coordinates into a C1-smooth quadratic Bezier polyline."""
    if len(pts) < 3:
        return " ".join(f"{'M' if idx == 0 else 'L'}{x:.2f},{y:.2f}" for idx, (x, y) in enumerate(pts))
    cmds = [f"M{pts[0][0]:.2f},{pts[0][1]:.2f}"]
    for idx in range(1, len(pts) - 1):
        xc = (pts[idx][0] + pts[idx + 1][0]) * 0.5
        yc = (pts[idx][1] + pts[idx + 1][1]) * 0.5
        cmds.append(f"Q{pts[idx][0]:.2f},{pts[idx][1]:.2f} {xc:.2f},{yc:.2f}")
    cmds.append(f"L{pts[-1][0]:.2f},{pts[-1][1]:.2f}")
    return " ".join(cmds)


def build_ridge_field(t: Theme) -> str:
    """Generate an 11-layer Joy-Division / Braun-style monochrome topographic wave field."""
    x_start, x_end = 518.0, 868.0
    steps = 74
    num_ridges = 11
    elements: list[str] = []

    for row in range(num_ridges):
        y_base = 82.0 + row * 14.2
        # Envelope peaks strongest across middle ridges (row 3..7)
        row_norm = row / (num_ridges - 1)
        row_weight = 0.25 + 0.75 * math.sin(math.pi * row_norm) ** 1.15
        shift = (row - 5) * 0.018

        pts: list[tuple[float, float]] = []
        peak_x, peak_y = x_start, y_base
        for s in range(steps + 1):
            u = s / steps
            x = x_start + u * (x_end - x_start)
            # Smooth raised-cosine edge taper so tails settle flat onto the baseline
            window = math.sin(math.pi * u) ** 2.35
            # Asymmetric dual-peak elevation + subtle secondary contour harmonic
            p_main = math.exp(-((u - (0.54 - shift)) / 0.13) ** 2)
            p_sub = 0.46 * math.exp(-((u - (0.31 + shift * 0.7)) / 0.10) ** 2)
            p_tail = 0.28 * math.exp(-((u - (0.76 - shift * 0.5)) / 0.09) ** 2)
            ripple = 0.055 * math.sin(u * math.pi * 11.0 + row * 0.9)
            elev = max(0.0, (p_main + p_sub + p_tail + ripple) * window) * (46.0 * row_weight)
            y = y_base - elev
            pts.append((x, y))
            if y < peak_y:
                peak_x, peak_y = x, y

        stroke_d = smooth_ridge_path(pts)
        fill_d = f"{stroke_d} L{x_end:.2f},{y_base + 18:.2f} L{x_start:.2f},{y_base + 18:.2f} Z"

        is_focal = row == 5
        if is_focal:
            stroke_col = t.ridge_hi
            stroke_op = "0.92"
            stroke_w = "1.35"
        elif row in (3, 4, 6, 7):
            stroke_col = t.ridge_hi
            stroke_op = "0.52"
            stroke_w = "1.05"
        else:
            stroke_col = t.ridge_mid
            stroke_op = "0.42"
            stroke_w = "0.95"

        animate = 2 <= row <= 8
        delay = (row - 2) * 0.45
        group_open = f'<g class="drift" style="animation-delay:{delay:.2f}s">' if animate else "<g>"

        elements.append(group_open)
        elements.append(f'  <path d="{fill_d}" fill="{t.canvas_mask}"/>')
        elements.append(
            f'  <path d="{stroke_d}" fill="none" stroke="{stroke_col}" '
            f'stroke-width="{stroke_w}" stroke-opacity="{stroke_op}" stroke-linecap="round"/>'
        )
        if is_focal:
            # Surgical pinpoint accent locked inside the same animated group
            elements.append(
                f'  <circle cx="{peak_x:.2f}" cy="{peak_y:.2f}" r="2.4" fill="{t.accent}"/>'
            )
            elements.append(
                f'  <circle cx="{peak_x:.2f}" cy="{peak_y:.2f}" r="2.4" fill="none" '
                f'stroke="{t.accent}" stroke-width="1" class="ping" '
                f'style="transform-origin:{peak_x:.2f}px {peak_y:.2f}px"/>'
            )
        elements.append("</g>")

    return "\n  ".join(elements)


def cross_mark(cx: float, cy: float, size: float, color: str) -> str:
    return (
        f'<path d="M{cx - size},{cy} H{cx + size} M{cx},{cy - size} V{cy + size}" '
        f'stroke="{color}" stroke-width="1" fill="none"/>'
    )


def render_hero(t: Theme) -> str:
    w, h = 900, 256
    ridges = build_ridge_field(t)

    marks = "\n  ".join([
        cross_mark(514, 52, 4, t.hairline),
        cross_mark(892, 52, 4, t.hairline),
        cross_mark(514, 240, 4, t.hairline),
        cross_mark(892, 240, 4, t.hairline),
    ])

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="0924h — Tokyo">
  <style>
    @keyframes blink {{ 0%, 49% {{ opacity: 1; }} 50%, 100% {{ opacity: 0.08; }} }}
    @keyframes drift {{ 0%, 100% {{ transform: translateY(0px); }} 50% {{ transform: translateY(-2.2px); }} }}
    @keyframes ping {{ 0% {{ transform: scale(1); opacity: 0.65; }} 85%, 100% {{ transform: scale(4.2); opacity: 0; }} }}
    @keyframes pulseDot {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.35; }} }}
    .blink {{ animation: blink 1.15s step-end infinite; }}
    .drift {{ animation: drift 7.5s ease-in-out infinite; }}
    .ping {{ animation: ping 3.8s cubic-bezier(0.2, 0.8, 0.4, 1) infinite; }}
    .pulse-dot {{ animation: pulseDot 2.8s ease-in-out infinite; }}
  </style>

  <!-- Swiss Top & Bottom Hairlines -->
  <line x1="0" y1="1" x2="{w}" y2="1" stroke="{t.hairline}" stroke-width="1"/>
  <line x1="0" y1="{h - 1}" x2="{w}" y2="{h - 1}" stroke="{t.hairline}" stroke-width="1"/>

  <!-- Micro Header -->
  <text x="0" y="21" font-family="{FONT_MONO}" font-size="10" font-weight="600" letter-spacing="1.6" fill="{t.ink_secondary}">0924h  /  TOKYO, JP</text>
  <text x="886" y="21" text-anchor="end" font-family="{FONT_MONO}" font-size="10" font-weight="500" letter-spacing="1.1" fill="{t.ink_muted}">35.6762°N  139.6503°E</text>
  <circle cx="896" cy="17.5" r="2.5" fill="{t.accent}" class="pulse-dot"/>
  <line x1="0" y1="34" x2="{w}" y2="34" stroke="{t.hairline_sub}" stroke-width="1"/>

  <!-- Left Editorial Typography -->
  <text x="-3" y="132" font-family="{FONT_SANS}" font-size="76" font-weight="700" letter-spacing="-3.6" fill="{t.ink_primary}">0924h<tspan class="blink" dx="4" font-weight="400" fill="{t.accent}">_</tspan></text>

  <text x="0" y="174" font-family="{FONT_MONO}" font-size="13.5" font-weight="500" fill="{t.ink_primary}">AI agents, systems engineering, and indie games.</text>
  <text x="0" y="200" font-family="{FONT_SANS}, {FONT_JP}" font-size="12" font-weight="400" fill="{t.ink_secondary}">東京 — エージェント開発・システム・インディーゲーム</text>
  <text x="0" y="238" font-family="{FONT_MONO}" font-size="10" font-weight="500" letter-spacing="1.5" fill="{t.ink_muted}">PYTHON · TYPESCRIPT · RUST · C++</text>

  <!-- Right Kinetic Topographic Field -->
  {marks}
  <text x="894" y="96" text-anchor="end" font-family="{FONT_MONO}" font-size="8" fill="{t.ink_muted}">01</text>
  <text x="894" y="154" text-anchor="end" font-family="{FONT_MONO}" font-size="8" fill="{t.ink_muted}">02</text>
  <text x="894" y="212" text-anchor="end" font-family="{FONT_MONO}" font-size="8" fill="{t.ink_muted}">03</text>
  {ridges}
</svg>
'''


def render_index(t: Theme) -> str:
    w, h = 900, 220

    rows = [
        ("01", "AGENTS", "Autonomous AI agents, MCP tooling & CLI workflows"),
        ("02", "SYSTEMS", "Async APIs & low-latency tools in Python, TS, Rust, C++"),
        ("03", "GAMES", "Indie RPG prototypes & technical Minecraft modding"),
        ("04", "STACK", "Python · TypeScript · Rust · C++ · Java · C# · GDScript"),
    ]

    row_svg: list[str] = []
    for idx, (num, key, desc) in enumerate(rows):
        ry = 58 + idx * 45
        line_y = 74 + idx * 45
        assert len(desc) <= 58, f"Row description too long: {desc}"
        row_svg.append(
            f'<text x="0" y="{ry}" font-family="{FONT_MONO}" font-size="10" font-weight="500" fill="{t.ink_muted}">{num}</text>'
        )
        row_svg.append(
            f'<text x="32" y="{ry}" font-family="{FONT_MONO}" font-size="11" font-weight="700" letter-spacing="0.9" fill="{t.ink_primary}">{escape(key)}</text>'
        )
        row_svg.append(
            f'<text x="122" y="{ry}" font-family="{FONT_SANS}" font-size="12.5" font-weight="400" fill="{t.ink_secondary}">{escape(desc)}</text>'
        )
        row_svg.append(
            f'<line x1="0" y1="{line_y}" x2="566" y2="{line_y}" stroke="{t.hairline_sub}" stroke-width="1"/>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="0924h Engineering Index and Shell">
  <style>
    @keyframes blink {{ 0%, 49% {{ opacity: 1; }} 50%, 100% {{ opacity: 0.08; }} }}
    .blink {{ animation: blink 1.15s step-end infinite; }}
  </style>

  <!-- Left Column: Swiss Index -->
  <text x="0" y="15" font-family="{FONT_MONO}" font-size="9.5" font-weight="600" letter-spacing="1.8" fill="{t.ink_muted}">INDEX</text>
  <line x1="0" y1="28" x2="566" y2="28" stroke="{t.hairline}" stroke-width="1"/>
  {''.join(row_svg)}

  <!-- Center Vertical Hairline -->
  <line x1="592" y1="4" x2="592" y2="210" stroke="{t.hairline_sub}" stroke-width="1"/>

  <!-- Right Column: Minimal UNIX Shell -->
  <text x="618" y="15" font-family="{FONT_MONO}" font-size="9.5" font-weight="600" letter-spacing="1.8" fill="{t.ink_muted}">SHELL</text>
  <rect x="618" y="28" width="281" height="181" rx="6" fill="{t.surface}" stroke="{t.hairline}" stroke-width="1"/>

  <text x="636" y="55" font-family="{FONT_MONO}" font-size="11.5"><tspan fill="{t.ink_muted}">$</tspan><tspan fill="{t.ink_primary}" font-weight="600"> whoami</tspan></text>
  <text x="649" y="73" font-family="{FONT_MONO}" font-size="11.5" fill="{t.ink_secondary}">0924h (@0924haruto12)</text>

  <text x="636" y="99" font-family="{FONT_MONO}" font-size="11.5"><tspan fill="{t.ink_muted}">$</tspan><tspan fill="{t.ink_primary}" font-weight="600"> locale</tspan></text>
  <text x="649" y="117" font-family="{FONT_MONO}" font-size="11.5" fill="{t.ink_secondary}">Tokyo, Japan (UTC+9)</text>

  <text x="636" y="143" font-family="{FONT_MONO}" font-size="11.5"><tspan fill="{t.ink_muted}">$</tspan><tspan fill="{t.ink_primary}" font-weight="600"> links</tspan></text>
  <text x="649" y="161" font-family="{FONT_MONO}" font-size="11.5" fill="{t.ink_secondary}">0924h.com · @0924h_ai</text>

  <text x="636" y="192" font-family="{FONT_MONO}" font-size="11.5"><tspan fill="{t.ink_muted}">$</tspan><tspan class="blink" dx="4" font-weight="700" fill="{t.accent}">_</tspan></text>
</svg>
'''


def render_link_pill(t: Theme, kind: str) -> str:
    w, h = 186, 34
    labels = {
        "web": "0924h.com",
        "x": "x / @0924h_ai",
        "github": "@0924haruto12",
    }
    label = labels[kind]
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{escape(label)}">
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="6" fill="{t.surface}" stroke="{t.hairline}" stroke-width="1"/>
  <text x="14" y="21" font-family="{FONT_MONO}" font-size="11.5" font-weight="500" fill="{t.ink_primary}">{escape(label)}</text>
  <text x="{w - 14}" y="21" text-anchor="end" font-family="{FONT_MONO}" font-size="11.5" fill="{t.ink_muted}">↗</text>
</svg>
'''


def validate_and_write(path: pathlib.Path, content: str) -> None:
    ET.fromstring(content)
    path.write_text(content, encoding="utf-8")


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    outputs: dict[str, str] = {}
    for theme in (DARK, LIGHT):
        outputs[f"hero-{theme.name}.svg"] = render_hero(theme)
        outputs[f"index-{theme.name}.svg"] = render_index(theme)
        for kind in ("web", "x", "github"):
            outputs[f"link-{kind}-{theme.name}.svg"] = render_link_pill(theme, kind)

    for filename, svg in outputs.items():
        validate_and_write(ASSETS_DIR / filename, svg)

    print(f"Generated and verified {len(outputs)} SVG assets in {ASSETS_DIR}")


if __name__ == "__main__":
    main()
