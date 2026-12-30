#!/usr/bin/env python3
"""Generate the synthetic NoticeNest sample notices.

Every notice in this folder is fictional and generated locally with Pillow.
No real person, school, library, apartment complex or utility bill is depicted.
The script is deterministic (fixed seeds) so the images can be rebuilt byte for
byte on the same Pillow version.

Usage:
    python data/generate_samples.py            # writes data/samples/*.png
    python data/generate_samples.py --out DIR  # writes to another folder
"""
from __future__ import annotations

import argparse
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent
DEFAULT_OUT = ROOT / "samples"

FONT_CANDIDATES = {
    "sans": [
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJKkr-Regular.otf",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/nanum/NanumGothic.ttf",
        "/System/Library/Fonts/AppleSDGothicNeo.ttc",
        "C:/Windows/Fonts/malgun.ttf",
    ],
    "serif": [
        "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc",
        "/usr/share/fonts/opentype/noto/NotoSerifCJKkr-Regular.otf",
        "/usr/share/fonts/truetype/noto/NotoSerifCJK-Regular.ttc",
        "/usr/share/fonts/truetype/nanum/NanumMyeongjo.ttf",
        "/System/Library/Fonts/Supplemental/AppleMyungjo.ttf",
        "C:/Windows/Fonts/batang.ttf",
    ],
    "mono": [
        "/usr/share/fonts/opentype/noto/NotoSansMonoCJK-Regular.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansMonoCJK-Regular.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        "/System/Library/Fonts/Menlo.ttc",
        "C:/Windows/Fonts/consola.ttf",
    ],
}

# Fallback: search these directories recursively for a matching face when none of
# the exact paths above exist on this machine.
FONT_SEARCH_DIRS = [
    "/usr/share/fonts",
    "/usr/local/share/fonts",
    str(Path.home() / ".local" / "share" / "fonts"),
    str(Path.home() / ".fonts"),
    "/Library/Fonts",
    "/System/Library/Fonts",
]
FONT_SEARCH_GLOBS = {
    "sans": ["NotoSansCJK*Regular*", "NotoSansCJKkr*", "NanumGothic*"],
    "serif": ["NotoSerifCJK*Regular*", "NotoSerifCJKkr*", "NanumMyeongjo*"],
    "mono": ["NotoSansMonoCJK*", "NotoSansCJK*Mono*", "DejaVuSansMono.ttf"],
}

PAPER = (248, 246, 240)
INK = (28, 30, 38)
MUTED = (95, 99, 112)
ACCENT = (28, 74, 140)


def pick_font(kind: str):
    for path in FONT_CANDIDATES[kind]:
        if Path(path).exists():
            return path
    for directory in FONT_SEARCH_DIRS:
        base = Path(directory)
        if not base.is_dir():
            continue
        for pattern in FONT_SEARCH_GLOBS[kind]:
            for hit in sorted(base.rglob(pattern)):
                if hit.is_file():
                    return str(hit)
    raise FileNotFoundError(
        f"No {kind} font found. Install Noto Sans CJK KR / Nanum fonts or edit FONT_CANDIDATES."
    )


FONT_PATHS = {k: pick_font(k) for k in FONT_CANDIDATES}


def font(size: int, kind: str = "sans") -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT_PATHS[kind], size)


def wrap_text(draw: ImageDraw.ImageDraw, text: str, fnt, max_w: int) -> list[str]:
    """Wrap text by measuring characters; break Latin runs on spaces."""
    lines: list[str] = []
    for para in text.split("\n"):
        if not para.strip():
            lines.append("")
            continue
        cur = ""
        for ch in para:
            trial = cur + ch
            if draw.textlength(trial, font=fnt) <= max_w or not cur:
                cur = trial
            elif ch.isascii() and ch.isalnum() and " " in cur:
                head, _, tail = cur.rpartition(" ")
                lines.append(head)
                cur = tail + ch
            else:
                lines.append(cur.rstrip())
                cur = ch.lstrip()
        if cur:
            lines.append(cur.rstrip())
    return lines


class NoticeCanvas:
    """Simple top-to-bottom text layout on a paper background."""

    def __init__(self, w: int = 1000, h: int = 1400, seed: int = 0,
                 tone: tuple[int, int, int] = PAPER):
        self.w, self.h = w, h
        self.rng = random.Random(seed)
        self.img = Image.new("RGB", (w, h), tone)
        self.draw = ImageDraw.Draw(self.img)
        self.y = 100

    # -- primitives -------------------------------------------------------
    def centered(self, text: str, fnt, fill=INK, gap: int = 10):
        tw = self.draw.textlength(text, font=fnt)
        self.draw.text(((self.w - tw) / 2, self.y), text, font=fnt, fill=fill)
        self.y += fnt.size + gap

    def rule(self, margin: int = 70, width: int = 3, fill=INK, gap: int = 18):
        self.draw.line((margin, self.y, self.w - margin, self.y), fill=fill, width=width)
        self.y += gap

    def para(self, text: str, fnt, fill=INK, margin: int = 70, line_gap: int = 8,
             gap: int = 18):
        max_w = self.w - 2 * margin
        for line in wrap_text(self.draw, text, fnt, max_w):
            if line:
                self.draw.text((margin, self.y), line, font=fnt, fill=fill)
                self.y += fnt.size + line_gap
            else:
                self.y += fnt.size // 2
        self.y += gap

    def column(self, x0: int, width: int, paras: list[str], fnt, fill=INK,
               fill_color=None, line_gap: int = 8, gap: int = 16, start_y=None):
        y = self.y if start_y is None else start_y
        if fill_color is not None:
            self.draw.rectangle((x0, y - 16, x0 + width, self.h - 90), fill=fill_color)
            self.draw.rectangle((x0, y - 16, x0 + width, self.h - 90), outline=(190, 194, 204), width=2)
        for p in paras:
            for line in wrap_text(self.draw, p, fnt, width - 36):
                self.draw.text((x0 + 18, y), line, font=fnt, fill=fill)
                y += fnt.size + line_gap
            y += gap
        return y

    # -- finishing --------------------------------------------------------
    def add_paper_noise(self, strength: float = 5.0, seed: int = 1):
        arr = np.asarray(self.img).astype(np.float32)
        rs = np.random.default_rng(seed)
        noise = rs.normal(0.0, strength, size=arr.shape[:2])[..., None]
        arr = np.clip(arr + noise, 0, 255).astype(np.uint8)
        self.img = Image.fromarray(arr)
        self.draw = ImageDraw.Draw(self.img)

    def vignette(self, amount: float = 0.25):
        arr = np.asarray(self.img).astype(np.float32)
        yy, xx = np.mgrid[0:self.h, 0:self.w].astype(np.float32)
        cx, cy = self.w / 2.0, self.h / 2.0
        dist = np.sqrt(((xx - cx) / cx) ** 2 + ((yy - cy) / cy) ** 2) / math.sqrt(2)
        mask = 1.0 - amount * np.clip(dist, 0, 1) ** 2.2
        arr = np.clip(arr * mask[..., None], 0, 255).astype(np.uint8)
        self.img = Image.fromarray(arr)


def rotate(img: Image.Image, degrees: float, fill=(244, 242, 236)) -> Image.Image:
    """Rotate about the center, keep the whole page, then crop back to w x h."""
    w, h = img.size
    rot = img.rotate(degrees, resample=Image.BICUBIC, expand=True, fillcolor=fill)
    scale = max(w / rot.width, h / rot.height)
    nw, nh = round(rot.width * scale), round(rot.height * scale)
    rot = rot.resize((nw, nh), Image.LANCZOS)
    left, top = (nw - w) // 2, (nh - h) // 2
    return rot.crop((left, top, left + w, top + h))


def add_gaussian_noise(img: Image.Image, sigma: float, seed: int) -> Image.Image:
    arr = np.asarray(img).astype(np.float32)
    rs = np.random.default_rng(seed)
    arr = np.clip(arr + rs.normal(0, sigma, arr.shape), 0, 255).astype(np.uint8)
    return Image.fromarray(arr)


def add_glare(img: Image.Image, cx: float, cy: float, radius: float, strength: float = 0.85) -> Image.Image:
    arr = np.asarray(img).astype(np.float32)
    h, w = arr.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / radius
    glow = np.clip(1.0 - d, 0, 1) ** 1.8 * strength
    arr = arr + (255.0 - arr) * glow[..., None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


# ---------------------------------------------------------------------------
# Individual notices
# ---------------------------------------------------------------------------

def notice_a_school_ko() -> Image.Image:
    """A. Clean Korean school letter — the main demo notice."""
    c = NoticeCanvas(seed=101)
    c.centered("새봄초등학교 가정통신문", font(46), INK, gap=6)
    c.centered("제 2026-128호  |  2026년 12월 29일", font(24), MUTED, gap=14)
    c.rule()
    c.para("학부모님께, 안녕하십니까.", font(30), INK, gap=6)
    c.para("다가오는 겨울방학 동안 운영하는 체육 캠프 안내를 아래와 같이 드리오니, "
           "참여를 원하시는 가정에서는 기한 내에 신청하여 주시기 바랍니다.", font(28), gap=10)
    c.rule(margin=70, width=1, fill=(180, 184, 194), gap=22)
    items = [
        "1. 행사명: 겨울방학 체육 캠프 (3일간)",
        "2. 대상: 3~6학년 희망 학생",
        "3. 참가 신청서 제출: 2027년 1월 8일(금)까지 담임 선생님께 제출",
        "4. 참가비: 35,000원 (간식비와 교재비 포함)",
        "5. 준비물: 체육복, 실내 운동화, 개인 물병",
        "6. 참가 취소: 행사 시작 3일 전까지 담임 선생님께 알리기",
        "7. 문의: 각 반 담임 선생님",
    ]
    for it in items:
        c.para(it, font(29), INK, gap=6)
    c.rule(margin=70, width=1, fill=(180, 184, 194), gap=28)
    c.centered("새봄초등학교장", font(32), INK, gap=8)
    return c.img


def notice_b_tilted_blurry_ko() -> Image.Image:
    """B. Tricky demo case: tilted, blurred, low-contrast apartment notice; fee unreadable."""
    c = NoticeCanvas(seed=202)
    c.centered("푸른아파트 관리사무소 안내문", font(44), INK, gap=8)
    c.centered("겨울철 관리비 납부 및 주차 등록 안내", font(28), MUTED, gap=16)
    c.rule()
    c.para("입주민 여러분께 안내 말씀드립니다. 아래 일정을 확인하여 주시기 바랍니다.",
           font(28), gap=10)
    rows = [
        "1. 관리비 납부 기한: 2027년 1월 15일(금)까지",
        "2. 관리비 금액: 2■■,■■■원 (개별 고지서 참조)",
        "3. 주차 등록 기간: 2027년 1월 5일부터 1월 16일까지",
        "4. 주차 등록 장소: 관리사무소 1층",
        "5. 주차 등록 지참물: 차량등록증 사본, 신분증",
        "6. 야간 주차 문의: 관리사무소 당직실",
    ]
    for r in rows:
        c.para(r, font(29), INK, gap=7)
    c.rule(margin=70, width=1, fill=(180, 184, 194), gap=26)
    c.centered("푸른아파트 관리사무소", font(30), INK, gap=6)
    img = c.img
    img = rotate(img, 7.0)
    img = ImageEnhance.Contrast(img).enhance(0.72)
    img = ImageEnhance.Brightness(img).enhance(0.78)
    img = img.filter(ImageFilter.GaussianBlur(2.4))
    img = add_gaussian_noise(img, 7.0, seed=212)
    return img


def notice_c_library_en() -> Image.Image:
    """C. Clean English notice with a different layout."""
    c = NoticeCanvas(seed=303)
    c.centered("RIVERSIDE COMMUNITY LIBRARY", font(44), ACCENT, gap=4)
    c.centered("Winter Workshop Series — Registration Notice", font(30), INK, gap=14)
    c.rule(fill=ACCENT, gap=24)
    c.para("Dear Neighbors,", font(31), gap=8)
    c.para("Our library is opening a four-week winter workshop for beginners. "
           "Please read the details below and register at the front desk before the deadline.",
           font(28), gap=12)
    rows = [
        "1. Workshop: Creative Storytelling for Beginners",
        "2. Session dates: Saturdays, January 16 to February 6, 2027",
        "3. Registration deadline: January 9, 2027",
        "4. Fee: $12 (includes workbook and materials)",
        "5. What to bring: a notebook, a pencil, and a water bottle",
        "6. Where: Front desk, first floor",
    ]
    for r in rows:
        c.para(r, font(29), INK, gap=8)
    c.rule(fill=ACCENT, gap=26)
    c.centered("Riverside Community Library · Front Desk", font(24), MUTED, gap=6)
    return c.img


def notice_d_lowlight_ko() -> Image.Image:
    """D. Low-light, noisy Korean notice."""
    c = NoticeCanvas(seed=404)
    c.centered("한빛문화센터 겨울 방학 특강 안내", font(44), INK, gap=8)
    c.centered("2027년 1월 프로그램 수강생 모집", font(28), MUTED, gap=16)
    c.rule()
    c.para("지역 주민을 위한 겨울 방학 특강을 아래와 같이 운영합니다. "
           "관심 있는 분들의 많은 참여 바랍니다.", font(28), gap=10)
    rows = [
        "1. 강좌명: 어린이 종이접기 교실",
        "2. 접수 마감: 2027년 1월 12일(화) 18:00까지",
        "3. 수강료: 20,000원 (재료비 포함)",
        "4. 준비물: 가위, 풀, 색종이",
        "5. 접수 방법: 1층 안내데스크 방문 접수",
        "6. 강의실: 2층 제2강의실",
    ]
    for r in rows:
        c.para(r, font(30), INK, gap=8)
    c.rule(margin=70, width=1, fill=(180, 184, 194), gap=24)
    c.centered("한빛문화센터", font(30), INK, gap=6)
    c.add_paper_noise(4.0, seed=414)
    c.vignette(0.45)
    img = ImageEnhance.Brightness(c.img).enhance(0.52)
    img = ImageEnhance.Contrast(img).enhance(0.9)
    img = img.filter(ImageFilter.GaussianBlur(0.9))
    img = add_gaussian_noise(img, 9.0, seed=424)
    return img


def notice_e_multicolumn_ko() -> Image.Image:
    """E. Two-column Korean notice with a nested-date trap (event day vs. deadline)."""
    c = NoticeCanvas(seed=505)
    c.centered("마을 도서관 겨울 특강 안내", font(46), INK, gap=6)
    c.centered("2026년 12월 29일 · 마을 도서관", font(24), MUTED, gap=16)
    c.rule(gap=30)
    left = [
        "1. 특강일: 2027년 1월 20일(수) 14:00",
        "2. 장소: 도서관 2층 강의실",
        "3. 대상: 초등학생 30명 (선착순)",
        "4. 강의 내용: 겨울 그림책 읽기와 만들기",
    ]
    right = [
        "5. 참가 신청 마감: 2027년 1월 8일(금)까지",
        "6. 참가비: 15,000원 (재료비 포함)",
        "7. 준비물: 필기도구, 색연필",
        "8. 신청 방법: 1층 안내데스크 방문 접수",
    ]
    col_w = 400
    c.column(70, col_w, left, font(26), start_y=c.y + 26)
    c.column(530, col_w, right, font(26), start_y=c.y + 26)
    c.y += 520
    c.rule(margin=70, width=1, fill=(180, 184, 194), gap=24)
    c.centered("마을 도서관장", font(28), INK, gap=6)
    img = c.img
    img = rotate(img, 2.6)
    img = img.filter(ImageFilter.GaussianBlur(0.7))
    img = add_gaussian_noise(img, 4.0, seed=515)
    return img


def notice_f_handwritten_ko() -> Image.Image:
    """F. Handwritten-style memo without a year and without a fee."""
    w, h = 1000, 1400
    img = Image.new("RGB", (w, h), (250, 248, 240))
    draw = ImageDraw.Draw(img)
    # ruled lines
    for y in range(150, h - 80, 62):
        draw.line((50, y, w - 50, y), fill=(196, 208, 226), width=2)
    draw.line((110, 60, 110, h - 60), fill=(224, 170, 170), width=2)

    rng = random.Random(606)
    fnt = font(40, "serif")
    lines = [
        "안내 메모",
        "",
        "1월 10일까지 등교 전에",
        "독감 예방접종 동의서를",
        "꼭 가져오기",
        "",
        "준비물: 동의서, 개인 물통",
        "장소: 보건실",
        "문의: 담임 선생님",
    ]
    y = 140
    ink = (28, 42, 110)
    for line in lines:
        if not line:
            y += 62
            continue
        layer = Image.new("RGBA", (w, 120), (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        x = 150
        for ch in line:
            jitter_y = rng.randint(-5, 5)
            ld.text((x, 20 + jitter_y), ch, font=fnt, fill=ink + (235,))
            x += int(draw.textlength(ch, font=fnt)) + rng.randint(-2, 4)
        layer = layer.rotate(rng.uniform(-1.8, 1.8), resample=Image.BICUBIC)
        img.paste(layer, (30, y - 20), layer)
        y += 62
    img = img.filter(ImageFilter.GaussianBlur(0.5))
    img = add_gaussian_noise(img, 5.0, seed=616)
    return img


def notice_g_glare_ko() -> Image.Image:
    """G. Utility bill with glare over the amount (misread demo)."""
    c = NoticeCanvas(seed=707)
    c.centered("한결전기 요금 납부 안내", font(46), INK, gap=8)
    c.centered("2026년 12월분 고지서", font(28), MUTED, gap=18)
    c.rule()
    c.para("고객님께 안내드립니다. 아래 납부 기한 내에 요금을 납부하여 주시기 바랍니다.",
           font(28), gap=12)
    rows = [
        "1. 납부 기한: 2027년 1월 20일(수)까지",
        "2. 납부 금액: 42,800원",
        "3. 사용 기간: 2026년 12월 1일 ~ 12월 31일",
        "4. 납부 방법: 가상계좌 입금 또는 관리사무소 방문",
        "5. 문의: 한결전기 고객센터",
    ]
    for r in rows:
        c.para(r, font(31), INK, gap=10)
    c.rule(margin=70, width=1, fill=(180, 184, 194), gap=26)
    c.centered("한결전기", font(30), INK, gap=6)
    c.add_paper_noise(3.0, seed=717)
    img = add_glare(c.img, cx=310, cy=340, radius=300, strength=0.86)
    img = add_glare(img, cx=930, cy=180, radius=420, strength=0.35)
    img = ImageEnhance.Brightness(img).enhance(1.12)
    img = img.filter(ImageFilter.GaussianBlur(0.9))
    img = add_gaussian_noise(img, 5.0, seed=727)
    return img


def notice_h_twocolumn_en() -> Image.Image:
    """H. English two-column notice with session date vs. payment due trap."""
    c = NoticeCanvas(seed=808)
    c.centered("OAKWOOD COMMUNITY CENTER", font(44), ACCENT, gap=4)
    c.centered("Winter Programs 2027 — Family Cooking Class", font(28), INK, gap=14)
    c.rule(fill=ACCENT, gap=28)
    left = [
        "Program: Family Cooking Class",
        "Session dates: January 14 to January 28, 2027",
        "Time: Thursdays, 5:30 PM",
        "Location: Kitchen Room B",
        "Class size: 12 families",
    ]
    right = [
        "Payment due: January 8, 2027",
        "Fee: $25 per family (ingredients included)",
        "Bring: an apron and a container",
        "Register: front desk, open 9:00 to 18:00",
        "Please pay at the desk when you register.",
    ]
    c.column(70, 400, left, font(26), start_y=c.y + 26)
    c.column(530, 400, right, font(26), start_y=c.y + 26)
    c.y += 520
    c.rule(fill=ACCENT, gap=26)
    c.centered("Oakwood Community Center · Front Desk", font(24), MUTED, gap=6)
    img = c.img
    img = rotate(img, -3.2)
    img = ImageEnhance.Brightness(img).enhance(0.86)
    img = img.filter(ImageFilter.GaussianBlur(0.8))
    img = add_gaussian_noise(img, 5.0, seed=818)
    return img


GENERATORS = {
    "notice_a_school_ko.png": notice_a_school_ko,
    "notice_b_tilted_blurry_ko.png": notice_b_tilted_blurry_ko,
    "notice_c_library_en.png": notice_c_library_en,
    "notice_d_lowlight_ko.png": notice_d_lowlight_ko,
    "notice_e_multicolumn_ko.png": notice_e_multicolumn_ko,
    "notice_f_handwritten_ko.png": notice_f_handwritten_ko,
    "notice_g_glare_ko.png": notice_g_glare_ko,
    "notice_h_twocolumn_en.png": notice_h_twocolumn_en,
}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for name, fn in GENERATORS.items():
        img = fn()
        path = out / name
        img.save(path, format="PNG", optimize=True)
        print(f"wrote {path.name} {img.size[0]}x{img.size[1]} {path.stat().st_size} bytes")


if __name__ == "__main__":
    main()
