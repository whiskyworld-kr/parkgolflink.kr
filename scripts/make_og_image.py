#!/usr/bin/env python3
"""파크골프링크 (ParkGolfLink) — SNS 공유 기본 이미지 `/assets/og-default.png` 생성
(PG-H4-ADDON-20261231, 2026-12-31).

1200×630 PNG 한 장. 흰 배경 + 깊은 포레스트(#0f3d2e) 브랜드, 큰 한글 문구,
외부 의존성(웹폰트·원격 이미지) 없음. 사이트 헤더와 같은 깃발·공 마크를 그대로 그린다.
Pillow + 로컬 Noto Sans CJK KR 글꼴로 2배 크기(2400×1260)에 그린 뒤 LANCZOS 로 줄여
글자 가장자리를 매끄럽게 만든다.

실행:  python3 scripts/make_og_image.py
출력:  assets/og-default.png
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "og-default.png"
FONT_PATH = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf"

W, H = 1200, 630
S = 2  # 슈퍼샘플 배율

INK = "#111827"
SOFT = "#4b5563"
MUTED = "#6b7280"
BRAND = "#0f3d2e"
LINE = "#e5e7eb"
TILE = "#f9fafb"


def font(size: float) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT_PATH, int(round(size * S)))


def px(v: float) -> int:
    return int(round(v * S))


def draw_text(draw: ImageDraw.ImageDraw, xy: tuple[float, float], text: str, size: float,
              fill: str, weight: int = 0, anchor: str = "la") -> float:
    """weight: 0=보통, 1=굵게(1차), 2=더 굵게. 반환: 그린 글자의 폭(1x 기준)."""
    f = font(size)
    sw = px(weight * 0.5) if weight else 0
    draw.text((px(xy[0]), px(xy[1])), text, font=f, fill=fill, anchor=anchor,
              stroke_width=sw, stroke_fill=fill)
    box = draw.textbbox((px(xy[0]), px(xy[1])), text, font=f, anchor=anchor, stroke_width=sw)
    return (box[2] - box[0]) / S


def text_w(draw: ImageDraw.ImageDraw, text: str, size: float, weight: int = 0) -> float:
    f = font(size)
    sw = px(weight * 0.5) if weight else 0
    box = draw.textbbox((0, 0), text, font=f, stroke_width=sw)
    return (box[2] - box[0]) / S


def main() -> int:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGB", (W * S, H * S), "#ffffff")
    d = ImageDraw.Draw(img)

    # 상단 브랜드 바
    d.rectangle([0, 0, W * S, px(16)], fill=BRAND)

    # 로고 (헤더 SVG 마크와 같은 깃발 + 공) — 84px, (72, 60)
    lx, ly, ls = 72.0, 60.0, 84.0
    d.rounded_rectangle([px(lx), px(ly), px(lx + ls), px(ly + ls)], radius=px(24), fill=BRAND)
    k = ls / 32.0
    # 깃대
    pole_x = lx + 20 * k
    d.line([(px(pole_x), px(ly + 7.5 * k)), (px(pole_x), px(ly + 24.5 * k))], fill="#ffffff", width=px(2.2 * k))
    # 깃발
    flag = [(20, 8.5), (26.5, 8.5), (24.3, 11.8), (26.5, 15.1), (20, 15.1)]
    d.polygon([(px(lx + x * k), px(ly + y * k)) for x, y in flag], fill="#ffffff")
    # 공
    cx, cy, r = lx + 11 * k, ly + 21.5 * k, 3.2 * k
    d.ellipse([px(cx - r), px(cy - r), px(cx + r), px(cy + r)], outline="#ffffff", width=px(2.0 * k))

    # 브랜드 이름
    bx = lx + ls + 20
    draw_text(d, (bx, ly + ls / 2), "파크골프링크", 50, INK, weight=2, anchor="lm")
    name_w = text_w(d, "파크골프링크", 50, weight=2)
    draw_text(d, (bx + name_w + 16, ly + ls / 2 + 3), "ParkGolfLink", 25, MUTED, weight=0, anchor="lm")

    # 헤드라인 2줄
    draw_text(d, (72, 178), "전국 파크골프장,", 82, INK, weight=2)
    w1 = draw_text(d, (72, 273), "네 칸", 82, BRAND, weight=2)
    draw_text(d, (72 + w1 + 2, 273), "으로 먼저 봅니다", 82, INK, weight=2)

    # 부제
    draw_text(d, (72, 388), "예약 방법 · 관외 이용 · 이용료 · 홀 수를 공식 출처로 확인", 33, SOFT, weight=0)

    # 4칸 요약 타일
    tile_y, tile_h, gap = 448, 108, 16
    tile_w = (W - 72 * 2 - gap * 3) / 4
    labels = [("예약 방법", "#2563eb"), ("관외 이용", "#12b76a"), ("이용료", "#f79009"), ("홀 수", BRAND)]
    for i, (label, dot) in enumerate(labels):
        tx = 72 + i * (tile_w + gap)
        d.rounded_rectangle([px(tx), px(tile_y), px(tx + tile_w), px(tile_y + tile_h)],
                            radius=px(18), fill=TILE, outline=LINE, width=px(2))
        dcx = tx + 22 + 8
        dcy = tile_y + tile_h / 2
        d.ellipse([px(dcx - 8), px(dcy - 8), px(dcx + 8), px(dcy + 8)], fill=dot)
        draw_text(d, (dcx + 8 + 14, dcy), label, 32, INK, weight=2, anchor="lm")

    # 하단 주소 · 설명
    draw_text(d, (72, 600), "parkgolflink.kr", 31, BRAND, weight=2, anchor="ls")
    draw_text(d, (W - 72, 600), "공식 출처로 확인한 구장 정보", 25, MUTED, weight=0, anchor="rs")

    img = img.resize((W, H), Image.LANCZOS)
    img.save(OUT, format="PNG", optimize=True)
    print(f"wrote {OUT} ({OUT.stat().st_size} bytes, {img.size[0]}x{img.size[1]})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
