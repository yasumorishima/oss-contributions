"""Draw the "at a glance" card at the top of README.md from its Summary table.

Writes assets/readme/stats-{light,dark}.svg (English, for README.md) and
stats-{light,dark}-ja.svg (Japanese, for README.ja.md). The weekly
refresh-contributions workflow runs this right after record_pr.py, so the
numbers in the picture always match the table below it.
"""

from __future__ import annotations

import re
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
README = ROOT / "README.md"
OUT = ROOT / "assets" / "readme"

THEMES = {
    "light": {
        "surface": "#ffffff",
        "border": "#d0d7de",
        "text": "#191919",
        "muted": "#666666",
        "grid": "#e6e6e6",
        "bar": "#257de0",
        "accent": "#008a17",
    },
    "dark": {
        "surface": "#0d1117",
        "border": "#30363d",
        "text": "#efefef",
        "muted": "#9c9c9c",
        "grid": "#2a2f36",
        "bar": "#338ced",
        "accent": "#0aac23",
    },
}

FONT = (
    "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, "
    "'Hiragino Sans', 'Yu Gothic', Meiryo, 'Noto Sans JP', sans-serif"
)

TEXT = {
    "en": {
        "tiles": [
            ("changes proposed", "pull requests"),
            ("accepted by the projects", "merged"),
            ("of proposals accepted", "merge rate"),
            ("public projects", "repositories"),
        ],
        "chart": "Merged pull requests by project (top {n})",
        "title": "OSS contributions at a glance",
    },
    "ja": {
        "tiles": [
            ("出した改善の提案", "プルリクエスト"),
            ("プロジェクトに採用", "マージ"),
            ("提案が採用された割合", "採用率"),
            ("公開プロジェクト", "リポジトリ"),
        ],
        "chart": "プロジェクトごとの採用数（上位 {n}）",
        "title": "OSS 貢献のまとめ",
    },
}
TOP_N = 8


def read_summary(text: str) -> tuple[list[tuple[str, int]], dict[str, int], int]:
    """Return (merged per project, totals, project count)."""
    merged: dict[str, int] = {}
    totals: dict[str, int] = {}
    rows = 0
    in_table = False
    for line in text.splitlines():
        if line.startswith("| Project |"):
            in_table = True
            continue
        if not in_table:
            continue
        if not line.startswith("|"):
            break
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < 6 or set(cells[0]) <= {"-"}:
            continue
        nums = [int(re.sub(r"\D", "", c) or 0) for c in cells[2:6]]
        if "**Total**" in cells[0]:
            totals = dict(zip(["prs", "merged", "open", "closed"], nums))
            break
        rows += 1
        m = re.match(r"\[([^\]]+)\]", cells[0])
        name = m.group(1) if m else cells[0]
        merged[name] = merged.get(name, 0) + nums[1]
    if not totals:
        raise SystemExit("Summary table or its Total row not found in README.md")
    top = sorted(merged.items(), key=lambda kv: (-kv[1], kv[0]))[:TOP_N]
    return top, totals, rows


def svg(theme: dict[str, str], top, totals, projects: int, lang: str = "en") -> str:
    t = TEXT[lang]
    w, h = 880, 400
    rate = round(100 * totals["merged"] / totals["prs"]) if totals["prs"] else 0
    bigs = [str(totals["prs"]), str(totals["merged"]), f"{rate}%", str(projects)]
    tiles = [(b, l1, l2) for b, (l1, l2) in zip(bigs, t["tiles"])]
    p = []
    p.append(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}" role="img" aria-labelledby="t d">'
    )
    p.append(
        f'<title id="t">{t["title"]}</title>'
        f'<desc id="d">{totals["prs"]} pull requests, {totals["merged"]} merged, '
        f'across {projects} repositories. Top project by merged pull requests: '
        f'{escape(top[0][0])} with {top[0][1]}.</desc>'
    )
    p.append(
        f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="12" '
        f'fill="{theme["surface"]}" stroke="{theme["border"]}"/>'
    )
    p.append(f'<g font-family="{FONT}">')
    # stat tiles
    tw = (w - 48 - 3 * 16) / 4
    for i, (big, line1, line2) in enumerate(tiles):
        x = 24 + i * (tw + 16)
        color = theme["accent"] if i == 1 else theme["text"]
        p.append(
            f'<text x="{x:.0f}" y="66" font-size="40" font-weight="700" '
            f'fill="{color}">{big}</text>'
            f'<text x="{x:.0f}" y="92" font-size="14" fill="{theme["text"]}">{line1}</text>'
            f'<text x="{x:.0f}" y="110" font-size="12" fill="{theme["muted"]}">{line2}</text>'
        )
    # bar chart
    p.append(
        f'<line x1="24" y1="134" x2="{w - 24}" y2="134" stroke="{theme["grid"]}"/>'
        f'<text x="24" y="164" font-size="15" font-weight="600" fill="{theme["text"]}">'
        f'{t["chart"].format(n=len(top))}</text>'
    )
    label_w, x0, x1 = 210, 24 + 210, w - 70
    vmax = max(v for _, v in top) or 1
    row_h, y = 26, 182
    for name, v in top:
        bw = max(4, (x1 - x0) * v / vmax)
        p.append(
            f'<text x="{x0 - 10}" y="{y + 15}" font-size="13" text-anchor="end" '
            f'fill="{theme["text"]}">{escape(name)}</text>'
            f'<rect x="{x0}" y="{y + 3}" width="{bw:.1f}" height="16" rx="4" '
            f'fill="{theme["bar"]}"/>'
            f'<text x="{x0 + bw + 8:.1f}" y="{y + 15}" font-size="13" '
            f'fill="{theme["muted"]}">{v}</text>'
        )
        y += row_h
    p.append("</g></svg>")
    return "\n".join(p) + "\n"


def main() -> None:
    top, totals, projects = read_summary(README.read_text(encoding="utf-8"))
    OUT.mkdir(parents=True, exist_ok=True)
    for lang, suffix in (("en", ""), ("ja", "-ja")):
        for mode, theme in THEMES.items():
            (OUT / f"stats-{mode}{suffix}.svg").write_text(
                svg(theme, top, totals, projects, lang), encoding="utf-8"
            )
    print(f"stats: {totals}, {projects} repositories, top={top[0]}")


if __name__ == "__main__":
    main()
