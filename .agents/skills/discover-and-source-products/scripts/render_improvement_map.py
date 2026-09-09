#!/usr/bin/env python3
"""Render a Chinese product-improvement decision map as a PNG."""

from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


FONT_CANDIDATES = (
    "/System/Library/Fonts/PingFang.ttc",
    "/System/Library/Fonts/STHeiti Medium.ttc",
    "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
)


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = list(FONT_CANDIDATES)
    if bold:
        candidates = [
            "/System/Library/Fonts/PingFang.ttc",
            "/System/Library/Fonts/STHeiti Medium.ttc",
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        ] + candidates
    for candidate in candidates:
        if Path(candidate).exists():
            try:
                return ImageFont.truetype(candidate, size=size, index=0)
            except OSError:
                continue
    return ImageFont.load_default()


def text_width(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont) -> float:
    left, _, right, _ = draw.textbbox((0, 0), text, font=font)
    return right - left


def wrap_text(
    draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, max_width: int
) -> list[str]:
    lines: list[str] = []
    for paragraph in str(text).splitlines() or [""]:
        current = ""
        for char in paragraph:
            trial = current + char
            if current and text_width(draw, trial, font) > max_width:
                lines.append(current)
                current = char
            else:
                current = trial
        lines.append(current)
    return lines or [""]


def draw_wrapped(
    draw: ImageDraw.ImageDraw,
    xy: tuple[int, int],
    text: str,
    font: ImageFont.ImageFont,
    fill: str,
    max_width: int,
    line_gap: int = 8,
) -> int:
    x, y = xy
    line_height = font.getbbox("国Ag")[3] - font.getbbox("国Ag")[1]
    for line in wrap_text(draw, text, font, max_width):
        draw.text((x, y), line, font=font, fill=fill)
        y += line_height + line_gap
    return y


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="生成产品痛点—改良—验证图解 PNG。")
    parser.add_argument("--product", required=True)
    parser.add_argument("--pain", required=True)
    parser.add_argument("--root-cause", required=True)
    parser.add_argument("--change", action="append", required=True)
    parser.add_argument("--value", required=True)
    parser.add_argument("--risk", required=True)
    parser.add_argument("--validation", required=True)
    parser.add_argument("--source-note", default="CONCEPT / 非量产实拍 / 待工程验证")
    parser.add_argument("--output", required=True, type=Path)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    canvas = Image.new("RGB", (1800, 980), "#F5F7FA")
    draw = ImageDraw.Draw(canvas)
    title_font = load_font(50, bold=True)
    subtitle_font = load_font(25)
    box_title_font = load_font(30, bold=True)
    body_font = load_font(25)
    note_font = load_font(21)

    draw.rectangle((0, 0, 1800, 132), fill="#173B57")
    draw.text((70, 30), f"{args.product}｜产品改良决策图", font=title_font, fill="white")
    draw.text((72, 94), "从证据化痛点到可验证设计，不代表最终量产方案", font=subtitle_font, fill="#D7E6F1")

    boxes = [
        ("01 现状与痛点", args.pain, "#FFF1E8", "#B84A20"),
        ("02 推定根因", args.root_cause, "#FFF8DF", "#997000"),
        ("03 设计改良", "\n".join(f"• {item}" for item in args.change), "#E8F6F2", "#087B6A"),
        ("04 用户价值与验证", f"价值：{args.value}\n\n验证：{args.validation}", "#EAF2FB", "#185D96"),
    ]
    left = 65
    top = 185
    width = 382
    height = 575
    gap = 60
    for index, (heading, body, background, accent) in enumerate(boxes):
        x0 = left + index * (width + gap)
        x1 = x0 + width
        draw.rounded_rectangle((x0, top, x1, top + height), radius=24, fill=background, outline="#C9D3DD", width=2)
        draw.rounded_rectangle((x0, top, x1, top + 76), radius=24, fill=accent)
        draw.rectangle((x0, top + 50, x1, top + 76), fill=accent)
        draw.text((x0 + 24, top + 20), heading, font=box_title_font, fill="white")
        draw_wrapped(draw, (x0 + 28, top + 112), body, body_font, "#25384A", width - 56, 11)
        if index < len(boxes) - 1:
            start_x = x1 + 12
            mid_y = top + height // 2
            end_x = x1 + gap - 12
            draw.line((start_x, mid_y, end_x, mid_y), fill="#7D91A3", width=8)
            draw.polygon(
                [(end_x, mid_y), (end_x - 24, mid_y - 18), (end_x - 24, mid_y + 18)],
                fill="#7D91A3",
            )

    draw.rounded_rectangle((65, 805, 1735, 938), radius=22, fill="white", outline="#CBD5DF", width=2)
    draw.text((90, 828), "新增风险", font=box_title_font, fill="#B33A3A")
    draw_wrapped(draw, (260, 830), args.risk, body_font, "#25384A", 630, 7)
    draw.line((930, 825, 930, 915), fill="#D5DDE5", width=2)
    draw.text((965, 828), "证据与图片身份", font=box_title_font, fill="#566879")
    draw_wrapped(draw, (1230, 832), args.source_note, note_font, "#566879", 470, 6)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(args.output, format="PNG", optimize=True)
    print(f"wrote {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
