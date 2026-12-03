"""Draw the explainer pictures in README.md that do not depend on the numbers.

Writes, under assets/readme/:
  how-it-works.gif   animation of the five steps of an open-source contribution
  card-*.svg         illustrations for the "Highlights" section
and the same pictures in Japanese with a -ja suffix, for README.ja.md.

Run by hand after changing a picture: `python scripts/make_readme_art.py`.
Needs Pillow, the DejaVu Sans font (fonts-dejavu-core) and, for the Japanese
GIF, IPAGothic (fonts-ipafont-gothic).
"""

from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "readme"
FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")

BG = (255, 255, 255)
INK = (25, 25, 25)
MUTED = (102, 102, 102)
LINE = (208, 215, 222)
BLUE = (37, 125, 224)
GREEN = (0, 138, 23)
PALE = (232, 241, 252)

LANG = "en"


def tr(en: str, ja: str) -> str:
    return ja if LANG == "ja" else en


STEPS_JA = [
    ("見つける", "公開されているソフトに「ここが動かない」「こうしてほしい」\nという報告が出ています。"),
    ("直す", "自分の手元の写しでプログラムを直し、\nきちんと動くか確かめます。"),
    ("提案する", "直した内容をプロジェクトに送ります。\nこれをプルリクエスト（PR）と呼びます。"),
    ("審査", "プロジェクトの管理者が読んで質問し、\n納得してもらえるまで手直しします。"),
    ("採用", "取り入れてもらえました。このソフトを使う\n世界中の人に、改善が届きます。"),
]

STEPS = [
    ("Find", "Someone reports a problem or asks for a feature\nin a public project on GitHub."),
    ("Fix", "I change the code on my own copy\nand test that it works."),
    ("Propose", "I send the change to the project.\nThis is called a pull request (PR)."),
    ("Review", "The project's maintainers read it, ask questions,\nand I adjust it until they are happy."),
    ("Merged", "They accept it. Everyone who uses\nthe software now gets the improvement."),
]


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    if LANG == "ja":
        return ImageFont.truetype("/usr/share/fonts/opentype/ipafont-gothic/ipagp.ttf", size)
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    return ImageFont.truetype(str(FONT_DIR / name), size)


def icon(d: ImageDraw.ImageDraw, i: int, cx: int, cy: int, color) -> None:
    """Small line icons drawn with primitives (no emoji font needed)."""
    w = 5
    if i == 0:  # magnifier
        d.ellipse([cx - 16, cy - 16, cx + 8, cy + 8], outline=color, width=w)
        d.line([cx + 6, cy + 6, cx + 18, cy + 18], fill=color, width=w + 1)
    elif i == 1:  # code brackets
        d.line([cx - 8, cy - 14, cx - 20, cy, cx - 8, cy + 14], fill=color, width=w, joint="curve")
        d.line([cx + 8, cy - 14, cx + 20, cy, cx + 8, cy + 14], fill=color, width=w, joint="curve")
        d.line([cx + 4, cy - 16, cx - 4, cy + 16], fill=color, width=w - 1)
    elif i == 2:  # paper plane / arrow
        d.polygon([(cx - 18, cy - 4), (cx + 18, cy - 16), (cx + 6, cy + 18)], outline=color, width=w)
        d.line([cx + 18, cy - 16, cx - 2, cy + 4], fill=color, width=w - 1)
    elif i == 3:  # speech bubble
        d.rounded_rectangle([cx - 20, cy - 16, cx + 20, cy + 10], radius=8, outline=color, width=w)
        d.polygon([(cx - 8, cy + 8), (cx - 14, cy + 20), (cx + 2, cy + 8)], fill=color)
    else:  # check
        d.line([cx - 16, cy + 1, cx - 4, cy + 13, cx + 18, cy - 13], fill=color, width=w + 2, joint="curve")


def frame(active: float) -> Image.Image:
    """active: position along the steps, 0..4 (fractions = travelling)."""
    W, H = 880, 330
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    steps = STEPS_JA if LANG == "ja" else STEPS
    d.text((32, 24), tr("How an open-source contribution works", "OSS への貢献は、こう進みます"), font=font(24, True), fill=INK)
    xs = [110 + i * 165 for i in range(5)]
    cy, r = 130, 40
    # track
    d.line([xs[0], cy, xs[-1], cy], fill=LINE, width=6)
    reached = xs[0] + (xs[-1] - xs[0]) * active / 4
    d.line([xs[0], cy, reached, cy], fill=BLUE, width=6)
    step = int(round(active)) if abs(active - round(active)) < 1e-6 else None
    for i, x in enumerate(xs):
        done = i <= active + 1e-6
        is_now = step == i
        final = i == 4 and is_now
        fill = (GREEN if final else BLUE) if done else BG
        ring = (GREEN if final else BLUE) if done else LINE
        rr = r + (6 if is_now else 0)
        d.ellipse([x - rr, cy - rr, x + rr, cy + rr], fill=fill, outline=ring, width=4)
        icon(d, i, x, cy, BG if done else MUTED)
        label = steps[i][0]
        f = font(17, is_now)
        tw = d.textlength(label, font=f)
        d.text((x - tw / 2, cy + 56), f"{i + 1}. {label}" if False else label, font=f,
               fill=INK if done else MUTED)
    # travelling dot
    if step is None:
        d.ellipse([reached - 9, cy - 9, reached + 9, cy + 9], fill=BLUE)
    # caption
    cap_i = step if step is not None else int(active)
    box = [32, 232, W - 32, 310]
    d.rounded_rectangle(box, radius=10, fill=PALE if cap_i < 4 else (230, 245, 233))
    d.text((52, 244), tr(f"Step {cap_i + 1} of 5", f"ステップ {cap_i + 1} / 5"), font=font(14, True),
           fill=GREEN if cap_i == 4 else BLUE)
    d.multiline_text((52, 264), steps[cap_i][1], font=font(16), fill=INK, spacing=4)
    return im


def make_gif() -> None:
    frames, durations = [], []
    for i in range(5):
        frames.append(frame(i))
        durations.append(2600 if i < 4 else 3600)
        if i < 4:
            for k in range(1, 6):
                frames.append(frame(i + k / 6))
                durations.append(60)
    pal = [f.convert("P", palette=Image.Palette.ADAPTIVE, colors=64) for f in frames]
    pal[0].save(OUT / f"how-it-works{SUFFIX[LANG]}.gif", save_all=True, append_images=pal[1:],
                duration=durations, loop=0, optimize=True, disposal=1)


# ---------------------------------------------------------------- cards (SVG)

FONT = (
    "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, "
    "'Hiragino Sans', 'Yu Gothic', Meiryo, 'Noto Sans JP', sans-serif"
)
SUFFIX = {"en": "", "ja": "-ja"}


def card(body: str, caption: str) -> str:
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="440" height="248" viewBox="0 0 440 248" '
        f'role="img"><title>{caption}</title>'
        '<rect x="0.5" y="0.5" width="439" height="247" rx="12" fill="#f6f8fa" stroke="#d0d7de"/>'
        f'<g font-family="{FONT}">{body}'
        f'<text x="220" y="228" font-size="14" text-anchor="middle" fill="#444">{caption}</text>'
        "</g></svg>\n"
    )


def card_mathcat() -> str:
    waves = "".join(
        f'<path d="M {300 + 16 * k} {96 - 14 - 8 * k} q {12 + 4 * k} {22 + 8 * k} 0 {44 + 16 * k}" '
        'fill="none" stroke="#257de0" stroke-width="5" stroke-linecap="round"/>'
        for k in range(3)
    )
    body = (
        '<rect x="28" y="52" width="170" height="92" rx="10" fill="#fff" stroke="#d0d7de"/>'
        '<text x="113" y="112" font-size="38" text-anchor="middle" fill="#191919" '
        'font-family="Cambria Math, STIX Two Math, Times New Roman, serif" font-style="italic">'
        'x<tspan font-size="24" dy="-16">2</tspan><tspan dy="16" font-style="normal"> + 1</tspan></text>'
        '<path d="M 210 98 h 30" stroke="#666" stroke-width="4" marker-end="url(#a)"/>'
        '<defs><marker id="a" markerWidth="8" markerHeight="8" refX="4" refY="4" orient="auto">'
        '<path d="M0,0 L8,4 L0,8 z" fill="#666"/></marker></defs>'
        '<path d="M 262 84 h 14 l 20 -18 v 64 l -20 -18 h -14 z" fill="#257de0"/>'
        + waves
        + '<text x="220" y="186" font-size="15" text-anchor="middle" fill="#191919" '
        'font-weight="600">' + tr("Math on a page → spoken Japanese", "画面の数式 → 日本語の音声") + '</text>'
    )
    return card(body, tr("For blind and low-vision readers using a screen reader",
                         "目の見えない人・見えにくい人の読み上げソフト向け"))


def card_gyroflow() -> str:
    shaky = "".join(
        f'<rect x="{34 + 46 * i}" y="70" width="40" height="56" rx="4" fill="#fff" stroke="#ec4647" '
        f'stroke-width="3" transform="rotate({a} {54 + 46 * i} 98)"/>'
        for i, a in enumerate([-12, 9, -6])
    )
    steady = "".join(
        f'<rect x="{262 + 46 * i}" y="70" width="40" height="56" rx="4" fill="#fff" '
        'stroke="#008a17" stroke-width="3"/>'
        for i in range(3)
    )
    body = (
        shaky
        + '<path d="M 194 98 h 38" stroke="#666" stroke-width="4" marker-end="url(#b)"/>'
        '<defs><marker id="b" markerWidth="8" markerHeight="8" refX="4" refY="4" orient="auto">'
        '<path d="M0,0 L8,4 L0,8 z" fill="#666"/></marker></defs>'
        + steady
        + '<text x="100" y="168" font-size="14" text-anchor="middle" fill="#666">' + tr("shaky video", "ぶれた映像") + '</text>'
        '<text x="330" y="168" font-size="14" text-anchor="middle" fill="#666">' + tr("steady video", "なめらかな映像") + '</text>'
        '<text x="220" y="198" font-size="15" text-anchor="middle" fill="#191919" font-weight="600">'
        + tr("AI measures how each frame moved", "AI がコマごとの動きを測る") + "</text>"
    )
    return card(body, tr("Video stabilization for action cams and drones",
                         "アクションカメラやドローンの手ぶれ補正"))


def card_quake() -> str:
    tsu_x = 304 if LANG == "ja" else 290
    body = (
        '<path d="M 70 30 C 120 50 110 100 160 120 S 230 160 300 150 S 380 110 372 50 '
        'C 330 30 250 60 200 42 S 110 20 70 30 z" fill="#e6efe3" stroke="#9bb59a" stroke-width="2"/>'
        # volcano
        '<path d="M 130 100 l 18 -30 l 18 30 z" fill="#f47230"/>'
        # river
        '<path d="M 222 56 c 10 20 -6 30 8 46 s 4 26 14 36" fill="none" stroke="#257de0" '
        'stroke-width="5" stroke-linecap="round"/>'
        # tsunami points
        + "".join(
            f'<circle cx="{x}" cy="{y}" r="6" fill="#6a4ce2"/>'
            for x, y in [(330, 62), (350, 84), (344, 118), (316, 136)]
        )
        + '<path d="M 60 176 l 7 -12 l 7 12 z" fill="#f47230"/>'
        '<text x="80" y="176" font-size="13" fill="#191919">' + tr("volcanoes", "火山") + '</text>'
        '<path d="M 166 170 h 18" stroke="#257de0" stroke-width="5" stroke-linecap="round"/>'
        '<text x="192" y="176" font-size="13" fill="#191919">' + tr("flood rivers", "洪水予報の河川") + '</text>'
        + (f'<circle cx="{tsu_x}" cy="171" r="6" fill="#6a4ce2"/>'
           f'<text x="{tsu_x + 12}" y="176" font-size="13" fill="#191919">') + tr("tsunami points", "津波予報の地点") + '</text>'
        '<text x="220" y="204" font-size="15" text-anchor="middle" fill="#191919" font-weight="600">'
        + tr("New layers on a live disaster map", "防災マップに新しい情報を表示") + "</text>"
    )
    return card(body, tr("Earthquake early-warning viewer for Japan", "日本の緊急地震速報ビューアー"))


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    global LANG
    for LANG in ("en", "ja"):
        sx = SUFFIX[LANG]
        make_gif()
        (OUT / f"card-mathcat{sx}.svg").write_text(card_mathcat(), encoding="utf-8")
        (OUT / f"card-gyroflow{sx}.svg").write_text(card_gyroflow(), encoding="utf-8")
        (OUT / f"card-quake{sx}.svg").write_text(card_quake(), encoding="utf-8")
    LANG = "en"
    print("wrote", sorted(p.name for p in OUT.iterdir()))


if __name__ == "__main__":
    main()
