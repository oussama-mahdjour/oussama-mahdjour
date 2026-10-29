"""Generate dark_mode.svg and light_mode.svg: a fastfetch-style profile card with an ASCII portrait.

Usage: python scripts/make_card.py [image_path]
Writes assets/card/dark_mode.svg and assets/card/light_mode.svg.
Requires Pillow. Re-run to refresh the "Uptime" line.
"""

import sys
from datetime import date
from pathlib import Path
from xml.sax.saxutils import escape

from PIL import Image, ImageDraw, ImageOps

CARD_DIR = Path(__file__).parent.parent / "assets" / "card"
DEFAULT_IMAGE = CARD_DIR / "portrait.png"
CAREER_START = date(2021, 6, 1)  # first software internship (YouInnovate)

ASCII_RAMP = " .:-=+*#%@"  # light ink to dense ink
ASCII_COLUMNS = 62
ART_FONT_PX = 10  # small font so the portrait gets enough resolution to be recognisable
ART_LINE_HEIGHT_PX = 12
ART_CHAR_WIDTH_PX = 6.02  # DejaVu Sans Mono at 10px
LINE_HEIGHT_PX = 20
CHAR_WIDTH_PX = 9.63  # DejaVu Sans Mono at 16px, the usual fallback on GitHub
PANEL_X_PX = 400
PANEL_COLUMNS = 60

THEMES = {
    "dark_mode": {"bg": "#161b22", "text": "#c9d1d9", "key": "#ffa657", "value": "#a5d6ff", "dots": "#616e7f"},
    "light_mode": {"bg": "#f6f8fa", "text": "#24292f", "key": "#953800", "value": "#0a3069", "dots": "#b1bac4"},
}


def years_in_tech_text(today: date) -> str:
    total_months = (today.year - CAREER_START.year) * 12 + today.month - CAREER_START.month
    return f"{total_months // 12} years, {total_months % 12} months"


def image_to_ascii(image_path: Path) -> list[str]:
    grayscale = Image.open(image_path).convert("L")
    grayscale = grayscale.crop(ImageOps.invert(grayscale).point(lambda value: 255 if value > 40 else 0).getbbox())
    grayscale = ImageOps.autocontrast(grayscale, cutoff=2)
    # Glyphs are about twice as tall as wide, so fewer rows than columns.
    char_aspect = ART_LINE_HEIGHT_PX / ART_CHAR_WIDTH_PX
    rows = round(ASCII_COLUMNS * grayscale.height / grayscale.width / char_aspect)
    small = grayscale.resize((ASCII_COLUMNS, rows), Image.LANCZOS)
    pixels = small.load()
    lines = []
    for row in range(rows):
        line = ""
        for column in range(ASCII_COLUMNS):
            ink = 1 - pixels[column, row] / 255  # dark source pixel -> dense character
            line += ASCII_RAMP[round(ink * (len(ASCII_RAMP) - 1))]
        lines.append(line.rstrip())
    return lines


def field(key: str, value: str) -> str:
    """One 'key: ..... value' line with dotted leader, as a tspan string."""
    dots = max(2, PANEL_COLUMNS - len(key) - len(value) - 3)
    return (
        f'<tspan class="dots">. </tspan><tspan class="key">{escape(key)}</tspan>:'
        f'<tspan class="dots"> {"." * dots} </tspan><tspan class="value">{escape(value)}</tspan>'
    )


def section(title: str) -> str:
    return f"- {escape(title)} {'-' * (PANEL_COLUMNS - len(title) - 3)}"


def panel_lines(today: date) -> list[str]:
    return [
        section("oussama@mahdjour"),
        field("OS", "Arch Linux, Hyprland"),
        field("Uptime", years_in_tech_text(today)),
        field("Host", "INSA Strasbourg (PhD, Artificial Intelligence)"),
        field("Kernel", "Explainable & neuro-symbolic AI"),
        field("Research", "Battery safety, anomaly detection"),
        field("Shell", "zsh + VS Code"),
        "",
        field("Languages.Programming", "Python, Java, TypeScript, SQL"),
        field("Languages.Spoken", "Arabic, English (C1), French (B2)"),
        "",
        section("Skills"),
        field("AI", "PyTorch, TensorFlow, scikit-learn, LangChain"),
        field("LLM", "Transformers, RAG, knowledge graphs"),
        field("Data", "PostgreSQL, Neo4j, Kafka, Spark, Elasticsearch"),
        field("Web", "FastAPI, React, Next.js, Node.js"),
        field("Tools", "Docker, Kubernetes, AWS, Git, LaTeX"),
        "",
        section("Contact"),
        field("Email", "dev.mahdjour.oussama@gmail.com"),
        field("LinkedIn", "oussamamahdjour"),
        field("GitHub", "oussama-mahdjour"),
    ]


def render_svg(theme: dict[str, str], ascii_lines: list[str], panel: list[str]) -> str:
    art_height_px = ART_LINE_HEIGHT_PX * len(ascii_lines)
    height_px = max(art_height_px, LINE_HEIGHT_PX * len(panel)) + 30
    art_top_px = 15 + (height_px - 30 - art_height_px) // 2  # centre the portrait vertically
    width_px = round(PANEL_X_PX + PANEL_COLUMNS * CHAR_WIDTH_PX + 20)
    art = "\n".join(
        f'<tspan x="15" y="{art_top_px + ART_LINE_HEIGHT_PX * (index + 1)}">{escape(line)}</tspan>'
        for index, line in enumerate(ascii_lines)
    )
    info = "\n".join(
        f'<tspan x="{PANEL_X_PX}" y="{30 + LINE_HEIGHT_PX * index}">{line}</tspan>'
        for index, line in enumerate(panel)
        if line
    )
    return f"""<?xml version='1.0' encoding='UTF-8'?>
<svg xmlns="http://www.w3.org/2000/svg" font-family="Consolas,'DejaVu Sans Mono',monospace" width="{width_px}px" height="{height_px}px" font-size="16px">
<style>
.key {{fill: {theme['key']};}}
.value {{fill: {theme['value']};}}
.dots {{fill: {theme['dots']};}}
text, tspan {{white-space: pre;}}
</style>
<rect width="{width_px}px" height="{height_px}px" fill="{theme['bg']}" rx="15"/>
<text fill="{theme['text']}" font-size="{ART_FONT_PX}px">
{art}
</text>
<text fill="{theme['text']}">
{info}
</text>
</svg>
"""


def main() -> None:
    image_path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_IMAGE
    ascii_lines = image_to_ascii(image_path)
    panel = panel_lines(date.today())
    longest_line = max(len(line) for line in ascii_lines)
    assert longest_line <= ASCII_COLUMNS
    for name, theme in THEMES.items():
        (CARD_DIR / f"{name}.svg").write_text(render_svg(theme, ascii_lines, panel), encoding="utf-8")
    print(f"wrote {CARD_DIR}/dark_mode.svg and light_mode.svg ({len(ascii_lines)} art rows, {len(panel)} panel rows)")


if __name__ == "__main__":
    main()
