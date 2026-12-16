#!/usr/bin/env python3
"""Compile KTM 赛道 · 大数字 (ktm_track_big, V1 + C1) into a MiOS v1.4.0 NTM1 package.

Strict 1:1 translation of themes/ktm_track_big/index.html & reference/KTM-TrackBig/TrackBig.html:
  - Pixel-aligned TrackBig V3 homepage (pure OLED black right negative space, no top-left menu box,
    clean static top/bottom hairlines & km/h speed underline with zero sliding scan beads)
  - Mechanical watch date-wheel vertical gear ladder (y=64..198 strictly matching giant gear height,
    stationary center bezel box, 7 gears scrolling smoothly with distance fade & edge clip)
  - Exact 6-page horizontal left/right switcher (±180px + eo4 0.50s fade) matching TrackBig.html:
      0 消息 | 1 导航 | 2 仪表 (HOME) | 3 音乐 | 4 行程 · 功率 (合页) | 5 设置
  - Restrained KTM Full-Power / Nitro: ONLY the long power tape, power reading (and curve on
    行程·功率 page) pulse red at 4 beats/sec + steady top-center「MAX」badge
  - Integrated top-chrome turn & hazard pods flanking center badge (zero full-screen overlay)
  - Complete MiOS v1.4.0 support: 7 gears + Hill Hold H, regen bar, power-on charging (horizontal
    menu operable) & standalone PROG_CHARGE pit-lane charging screen
"""
from __future__ import annotations

from pathlib import Path
import sys
from PIL import Image, ImageDraw, ImageFont

THEME_DIR = Path(__file__).resolve().parent
TOOLS_DIR = THEME_DIR.parent.parent / "tools"
sys.path.insert(0, str(TOOLS_DIR))

import ntm_sdk as sdk
from ntm_sdk import (
    NtmBuilder,
    PROG_BOOT, PROG_COCKPIT, PROG_LEFT_MENU,
    PROG_MODAL_PWR, PROG_MODAL_MUSIC, PROG_MODAL_TRIP, PROG_MODAL_MSG, PROG_MODAL_NAVI,
    PROG_CHARGE, PROG_MODAL_SET,
    NR_DT, NR_TIME_S, NR_SPEED, NR_POWER_W, NR_PEAK_PWR_W, NR_BAT_PCT, NR_RANGE_KM,
    NR_GEAR_ID, NR_READY, NR_NITRO_ACT, NR_F_TP_BAR, NR_R_TP_BAR, NR_F_TP_TEMP,
    NR_AMB_TEMP, NR_ODO_KM, NR_TRIP_KM, NR_TRIP_SEC, NR_AVG_KMH, NR_MAX_KMH, NR_HOUR,
    NR_BT_CONN, NR_MUSIC_PLAY, NR_MUSIC_PROG, NR_MUSIC_DUR, NR_MUSIC_RATIO,
    NR_DOCK_CURSOR, NR_CARD_ANIM, NR_SHUTTER_CY,
    NR_TURN_L, NR_TURN_R, NR_BOOT_TIME,
    NR_HAZARD, NR_CHARGING, NR_CHARGE_FULL, NR_CHARGE_TIME, NR_CHARGE_REM_MIN, NR_BAT1_PCT, NR_BAT2_PCT,
    EXT_MSG_COUNT, EXT_MSG_SEL, EXT_MSG_KIND_BASE, EXT_MSG_LEVEL_BASE,
    EXT_NAVI_ACTIVE, EXT_NAVI_VIDEO_BG, EXT_NAVI_STEP_M, EXT_NAVI_LIGHTS,
    EXT_MUSIC_HAS_LYRIC,
    EXT_SET_CAT, EXT_SET_ROW, EXT_SET_ROW_IN_CAT, EXT_SET_FOCUS, EXT_SET_EDIT,
    EXT_SET_CAT_FIRST, EXT_SET_CAT_COUNT, EXT_SET_SCROLL_RATIO,
    EXT_SET_FOCUS_ANIM, EXT_SET_NAV_ANIM, EXT_SET_ROW_ANIM,
    EXT_SET_ROW_KIND_BASE, EXT_SET_ROW_VAL_BASE, EXT_SET_ROW_NOPT_BASE, EXT_SET_ROW_ANIM_BASE,
    EXT_SYS_ZERO_RAM, EXT_CAST_PHASE, EXT_CAST_ERR,
    DYN_MUSIC_TITLE, DYN_MUSIC_ARTIST, DYN_MUSIC_LYRIC_CUR,
    DYN_NAVI_ROAD, DYN_NAVI_ACTION, DYN_NAVI_STEP_DIST, DYN_NAVI_REM_DIST, DYN_NAVI_REM_TIME,
    DYN_MSG_TITLE, DYN_MSG_BODY,
    DYN_SET_CAT_TITLE, DYN_SET_ROW_TITLE, DYN_SET_ROW_DESC, DYN_SET_ROW_VAL,
    DYN_SYS_SN, DYN_SYS_FW_VER, DYN_CAST_STATUS, DYN_CAST_DETAIL, DYN_SYS_SUMMARY,
    R0, R1, R2, R3, R4, R5, R6, R7, R8, R9, R10, R11, R12, R13, R14, R15,
    CMP_LT, CMP_GT, CMP_EQ, CMP_NE, CMP_LE, CMP_GE,
    FMT_INT, FMT_1DEC, FMT_PCT_INT, FMT_TIME_HM, FMT_TIME_MS, FMT_KM, FMT_KW, FMT_BAR,
    FMT_DEGC, FMT_1DEC_KM, FMT_KMH_INT, FMT_PEAK_KW, FMT_KW_NUM,
    CAP_BUTT, CAP_ROUND,
    NOP_CMP_SKIP, NOP_JMP, NOP_RECT_FILL, NOP_RECT_STROKE,
    NTM_FLAGS_ALL,
)

FONT_CHAKRA_600 = str(THEME_DIR / "fonts" / "8.woff2")
FONT_CHAKRA_700 = str(THEME_DIR / "fonts" / "12.woff2")
FONT_CJK = sdk.FONT_NOTO_SANS

OUT_NTM = THEME_DIR / "ktm_track_big.ntm"
REPORT_DIR = THEME_DIR / "report"

F0, F1, F2, F3, F4, F5, F6, F7 = 0, 1, 2, 3, 4, 5, 6, 7

# ============================================================================
# Persistent State Slot Allocation Table (32 / 32 cockpit; 2 / 32 charge)
# ============================================================================
ST_INIT = 0           # 0 on frame 1 -> init prev values; 1 thereafter
ST_PREV_GEAR = 1      # previous NR_GEAR_ID (0..6)
ST_G_FROM = 2         # gear roller origin (0..6)
ST_G_TO = 3           # gear roller target (0..6)
ST_SHIFT_EL = 4       # ONESHOT 0.60s gear roller & watch-wheel timer
ST_PREV_READY = 5     # previous ready boolean (return to HOME on unlock)
ST_PARK_FROM = 6      # TOGGLE 0.60s park mix (from)
ST_PARK_EL = 7        # TOGGLE 0.60s park mix (el)
ST_PARK_TGT = 8       # TOGGLE 0.60s park mix (tgt)
ST_PREV_CHG = 9       # previous charging boolean (return to HOME on plug-in)
ST_CHG_LIN = 10       # FOLLOW 0.24/0.21s power-on charge mix
ST_REGEN_LIN = 11     # FOLLOW 0.13/0.18s regen braking mix
ST_PREV_FULL = 12     # previous full-power/nitro boolean (reset 4Hz beat)
ST_FULL_FROM = 13     # TOGGLE 0.20/0.45s full-power/nitro mix (from)
ST_FULL_EL = 14       # TOGGLE 0.20/0.45s full-power/nitro mix (el)
ST_FULL_TGT = 15      # TOGGLE 0.20/0.45s full-power/nitro mix (tgt)
ST_PREV_CUR = 16      # previous NR_DOCK_CURSOR (detect wheel page turn)
ST_PAGE = 17          # active page: 0 消息, 1 导航, 2 仪表(HOME), 3 音乐, 4 行程·功率, 5 设置
ST_PAGE_FROM = 18     # outgoing page (0..5)
ST_PAGE_EL = 19       # ONESHOT 0.50s horizontal slide timer
ST_PAGE_DIR = 20      # slide direction (+1 right->left, -1 left->right)
ST_PREV_MODAL = 21    # previous modalOpen boolean (return to HOME on modal close)
ST_PCLK = 22          # LOOP wrap=900 4Hz full-power pulse clock
ST_PREV_TURN = 23     # previous turnV = TL + 2*TR + 4*HZ
ST_TURN_CLK = 24      # LOOP wrap=0.84s turn/hazard flash clock
ST_TL_LIN = 25        # FOLLOW 0.15/0.30s left turn visibility
ST_TR_LIN = 26        # FOLLOW 0.15/0.30s right turn visibility
ST_HZ_LIN = 27        # FOLLOW 0.15/0.30s hazard visibility
ST_CACHE_FLP = 28     # cached 4Hz pulse intensity for leftMenu & modals
ST_CACHE_PARK = 29    # cached eased park mix for leftMenu & modals
ST_CACHE_FULL = 30    # cached eased fullEnv for leftMenu & modals
ST_PWR_CEIL = 31      # adaptive monotonic power ruler ceiling in Watts (>= 2000 W)

# Independent PROG_CHARGE state slots (2 / 32)
CST_FLOW = 0
CST_BREATH = 1

PAGE_HOME = 2.0
SLIDE_PX = 180.0
DEFAULT_PWR_W = 2000.0
MAX_SPD_KMH = 75.0
LADDER_ORDER = [6, 5, 4, 3, 2, 1, 0]
GEARS_STR = ["P", "A", "E", "D", "S", "X1", "X2"]
PAGES = ["消息", "导航", "仪表", "音乐", "行程 · 功率", "设置"]


# ============================================================================
# Sprite Bakers (lossless A8 RLE)
# ============================================================================
def bake_gear_sprite(label: str) -> Image.Image:
    ss = 2
    is_two = len(label) > 1
    px = 164 if is_two else 190
    cond = 0.78 if is_two else 1.0
    ft = ImageFont.truetype(FONT_CHAKRA_700, px * ss)
    bbox = ft.getbbox(label)
    pad_x, pad_y = 6 * ss, 4 * ss
    gw = (bbox[2] - bbox[0]) + pad_x * 2
    gh = (bbox[3] - bbox[1]) + pad_y * 2
    im = Image.new("L", (gw, gh), 0)
    ImageDraw.Draw(im).text((pad_x - bbox[0], pad_y - bbox[1]), label, fill=255, font=ft)
    nw = max(4, min(148, int(round((gw / ss) * cond))))
    nh = max(4, min(176, int(round(gh / ss))))
    return im.resize((nw, nh), Image.Resampling.LANCZOS)


def bake_tape_ticks(w: int, h: int, n: int, major_every: int) -> Image.Image:
    im = Image.new("L", (w, h), 0)
    dr = ImageDraw.Draw(im)
    for i in range(n + 1):
        f = i / n
        major = (i % major_every) == 0
        th = h if major else int(round(h * 0.66))
        x = int(round(f * (w - 2)))
        dr.rectangle([x, h - th, x + 1, h - 1], fill=255)
    return im


def bake_charge_labels(w: int, h: int) -> Image.Image:
    ss = 2
    im = Image.new("L", (w * ss, h * ss), 0)
    dr = ImageDraw.Draw(im)
    ft = ImageFont.truetype(FONT_CHAKRA_600, 18 * ss)
    for v in (0, 20, 40, 60, 80, 100):
        txt = str(v)
        bb = ft.getbbox(txt)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        if v == 0:
            x = 6 * ss - bb[0]
        elif v == 100:
            x = (w - 6) * ss - tw - bb[0]
        else:
            x = int(round((v / 100.0) * w * ss - tw / 2 - bb[0]))
        y = int(round((h * ss - th) / 2 - bb[1]))
        dr.text((x, y), txt, fill=255, font=ft)
    return im.resize((w, h), Image.Resampling.LANCZOS)


def bake_chevron(w: int, h: int, flip: bool) -> Image.Image:
    ss = 4
    W, H = w * ss, h * ss
    t = int(round(W * 0.36))
    pts = [(0, 0), (t, 0), (W, H // 2), (t, H), (0, H), (W - t, H // 2)]
    if flip:
        pts = [(W - px, py) for px, py in pts]
    im = Image.new("L", (W, H), 0)
    ImageDraw.Draw(im).polygon(pts, fill=255)
    return im.resize((w, h), Image.Resampling.LANCZOS)


def bake_bolt(w: int = 16, h: int = 20) -> Image.Image:
    ss = 4
    pts = [(10 * ss, 0), (2 * ss, 11 * ss), (8 * ss, 11 * ss), (6 * ss, 20 * ss), (14 * ss, 9 * ss), (8 * ss, 9 * ss)]
    im = Image.new("L", (w * ss, h * ss), 0)
    ImageDraw.Draw(im).polygon(pts, fill=255)
    return im.resize((w, h), Image.Resampling.LANCZOS)


def bake_note_sprite() -> Image.Image:
    ss = 4
    w, h = 76, 96
    im = Image.new("L", (w * ss, h * ss), 0)
    dr = ImageDraw.Draw(im)
    dr.ellipse([8 * ss, 62 * ss, 36 * ss, 86 * ss], fill=255)
    dr.rectangle([30 * ss, 12 * ss, 38 * ss, 74 * ss], fill=255)
    dr.polygon([(36 * ss, 12 * ss), (68 * ss, 24 * ss), (68 * ss, 42 * ss), (36 * ss, 28 * ss)], fill=255)
    return im.resize((w, h), Image.Resampling.LANCZOS)


def bake_tight_digit_font(
    b: NtmBuilder,
    font_id: int,
    px: int,
    chars: str,
    ttf_path: str,
    tab_adv: int,
    rle: bool = False,
    auto_rle: bool = False,
):
    """Bake crisp tabular Chakra Petch digits with tight motorsport tracking (no bloated +0.08*px gap)."""
    ss = 2
    ft = ImageFont.truetype(ttf_path, px * ss)
    fa, _ = ft.getmetrics()
    ascent = max(1, (fa + ss - 1) // ss)
    line_h = px
    pad_gap = max(3, int(round(px * 0.08)))
    raw_glyphs = []
    for cp in sorted(set(ord(ch) for ch in chars)):
        ch = chr(cp)
        bbox = ft.getbbox(ch)
        if not bbox:
            adv = tab_adv if ch.isdigit() else max(4, int(round(px * 0.25)))
            raw_glyphs.append((cp, adv, 0, 0, 0, 0, b""))
            continue
        x0, y0, x1, y1 = bbox
        gw = max(2, x1 - x0 + 6)
        gh = max(2, y1 - y0 + 6)
        tmp = Image.new("L", (gw, gh), 0)
        ImageDraw.Draw(tmp).text((3 - x0, 3 - y0), ch, fill=255, font=ft)
        bb2 = tmp.getbbox()
        if not bb2:
            adv = tab_adv if ch.isdigit() else max(4, int(round(px * 0.25)))
            raw_glyphs.append((cp, adv, 0, 0, 0, 0, b""))
            continue
        tmp = tmp.crop(bb2)
        nw = max(1, min(256, int(round(tmp.width / ss))))
        nh = max(1, min(256, int(round(tmp.height / ss))))
        tmp = tmp.resize((nw, nh), Image.Resampling.LANCZOS)
        if ch.isdigit():
            adv = tab_adv
            ox = (adv - nw) // 2
        elif ch in ".:":
            adv = nw + max(4, int(round(px * 0.08)))
            ox = (adv - nw) // 2
        else:
            adv = nw + pad_gap
            ox = (adv - nw) // 2
        oy = int(round((y0 - 3 - fa) / ss))
        raw_glyphs.append((cp, adv, ox, oy, nw, nh, tmp.tobytes()))
    b._commit_font_glyphs(font_id, line_h, ascent, raw_glyphs, scanline=False, rle=rle, auto_rle=auto_rle)


# ============================================================================
# VM Macro Helpers
# ============================================================================
def emit_rect_dyn(b: NtmBuilder, x, y, w, h, col: int, alpha=1.0):
    b._load_args([x, y, w, h])
    if b._is_reg(alpha):
        b.emit(NOP_RECT_FILL, col, int(alpha[1]), 0, -1.0)
    else:
        b.emit(NOP_RECT_FILL, col, 0, 0, float(alpha))


def emit_stroke_dyn(b: NtmBuilder, x, y, w, h, col: int, lw: float = 1.5, alpha: float = 1.0, radius: int = 0):
    b._load_args([x, y, w, h])
    b.emit(NOP_RECT_STROKE, col, 0, 0, float(lw), float(alpha), max(0, min(240, int(radius))))


def emit_while(b: NtmBuilder, lhs_reg: int, cmp_op: int, rhs, body_fn):
    """Emit a deterministic bounded while-loop using NOP_CMP_SKIP + backward NOP_JMP."""
    loop_rel = len(b.ops) - b._cur_prog_start
    if isinstance(rhs, tuple) and rhs[0] == "reg":
        b_arg, f0_arg = rhs[1], 0.0
    else:
        b_arg, f0_arg = 64, float(rhs)
    skip_idx = len(b.ops)
    b.emit(NOP_CMP_SKIP, lhs_reg, b_arg, cmp_op, f0_arg, 0.0, 0)
    body_fn()
    b.emit(NOP_JMP, 0, 0, 0, 0.0, 0.0, loop_rel)
    skip = len(b.ops) - skip_idx - 1
    op, a, bb, c, f0, f1, _ = b.ops[skip_idx]
    b.ops[skip_idx] = (op, a, bb, c, f0, f1, skip)


def emit_oneshot(b: NtmBuilder, slot: int, dur: float, trig_reg: int, out_el: int, out_k: int, tmp: int):
    b.state_load(out_el, slot)
    b.if_block(trig_reg, CMP_GT, 0.5, lambda: b.set_imm(out_el, 0.0001))
    def _advance():
        b.if_block(out_el, CMP_LT, dur, lambda: (
            b.add(out_el, out_el, NR_DT),
            b.min_(out_el, out_el, dur),
        ))
    b.if_block(out_el, CMP_GT, 0.0, _advance)
    b.state_store(slot, out_el)
    b.set_imm(tmp, 1.0 / dur)
    b.mul(out_k, out_el, tmp)
    b.clamp(out_k, out_k, 0.0, 1.0)
    b.eo4(out_k, out_k)


def emit_toggle(b: NtmBuilder, s_from: int, s_el: int, s_tgt: int, tgt_reg: int, dur_up: float, dur_dn: float, out_val: int, t0: int, t1: int, t2: int, t3: int):
    b.state_load(t0, s_from)
    b.state_load(t1, s_el)
    b.state_load(t2, s_tgt)
    b.set_imm(t3, dur_up)
    if abs(dur_up - dur_dn) > 1e-4:
        b.if_block(tgt_reg, CMP_LT, 0.5, lambda: b.set_imm(t3, dur_dn))
    b.sub(out_val, tgt_reg, t2)
    b.abs_(out_val, out_val)
    def _on_change():
        b.set_imm(out_val, dur_up)
        if abs(dur_up - dur_dn) > 1e-4:
            b.if_block(t2, CMP_LT, 0.5, lambda: b.set_imm(out_val, dur_dn))
        b.div_safe(out_val, t1, out_val, 1.0)
        b.clamp(out_val, out_val, 0.0, 1.0)
        b.eo4(out_val, out_val)
        b.sub(t1, t2, t0)
        b.mul(t1, t1, out_val)
        b.add(t0, t0, t1)
        b.set_imm(t1, 0.0)
        b.mov(t2, tgt_reg)
    b.if_block(out_val, CMP_GT, 0.001, _on_change)
    b.add(t1, t1, NR_DT)
    b.min_(t1, t1, ("reg", t3))
    b.state_store(s_from, t0)
    b.state_store(s_el, t1)
    b.state_store(s_tgt, t2)
    b.div_safe(out_val, t1, t3, 1.0)
    b.clamp(out_val, out_val, 0.0, 1.0)
    b.eo4(out_val, out_val)
    b.sub(t3, t2, t0)
    b.mul(t3, t3, out_val)
    b.add(out_val, t0, t3)


def emit_pulse(b: NtmBuilder, ph_reg: int, out_reg: int, tmp: int):
    """Exact TrackBig 20% eo4 rise / 80% eo4 fall pulse."""
    b.mod(tmp, ph_reg, 1.0)
    b.set_imm(out_reg, 0.0)
    def _rise():
        b.set_imm(out_reg, 5.0)
        b.mul(out_reg, tmp, out_reg)
        b.eo4(out_reg, out_reg)
    def _fall():
        b.set_imm(out_reg, 0.2)
        b.sub(out_reg, tmp, out_reg)
        b.set_imm(tmp, 1.25)
        b.mul(out_reg, out_reg, tmp)
        b.eo4(out_reg, out_reg)
        b.set_imm(tmp, 1.0)
        b.sub(out_reg, tmp, out_reg)
    b.if_block(tmp, CMP_LT, 0.2, _rise)
    b.mod(tmp, ph_reg, 1.0)
    b.if_block(tmp, CMP_GE, 0.2, _fall)


def emit_bo(b: NtmBuilder, t_reg: int, start: float, dur: float, out_reg: int, tmp: int):
    b.set_imm(tmp, start)
    b.sub(out_reg, t_reg, tmp)
    b.set_imm(tmp, 1.0 / dur)
    b.mul(out_reg, out_reg, tmp)
    b.clamp(out_reg, out_reg, 0.0, 1.0)
    b.eo4(out_reg, out_reg)


# ============================================================================
# Main Builder
# ============================================================================
def build() -> bytes:
    b = NtmBuilder("ktm_track_big", "KTM 赛道 · 大数字", flags=NTM_FLAGS_ALL)

    # ---- Palette (C1 KTM 厂队橙, 35 / 128 colors) ----
    C_BG       = b.pal_hex("#000000")
    C_SURF     = b.pal_hex("#0B0B0B")
    C_CARD     = b.pal_hex("#090909")
    C_LINE     = b.pal_hex("#2A2A2A")
    C_CLINE    = b.pal_hex("#2E2E2E")
    C_DIV      = b.pal_hex("#1C1C1C")
    C_TRACK    = b.pal_hex("#222222")
    C_OFF      = b.pal_hex("#1E1E1E")
    C_INK      = b.pal_hex("#F4F4F2")
    C_PURE     = b.pal_hex("#FFFFFF")
    C_SUB      = b.pal_hex("#CFCFCF")
    C_DIM      = b.pal_hex("#8C8C8C")
    C_DIM2     = b.pal_hex("#5A5A5A")
    C_TICK     = b.pal_hex("#454545")
    C_LBL      = b.pal_hex("#7A7A7A")
    C_GHOST    = b.pal_hex("#2C2C2C")
    C_DARK_T   = b.pal_hex("#1A1A1A")
    C_DARK_L   = b.pal_hex("#141414")
    C_BORDER_P = b.pal_hex("#BDBDBD")
    C_BORDER_M = b.pal_hex("#444444")
    C_ACC      = b.pal_hex("#FF5F1F")
    C_ACC2     = b.pal_hex("#FF8A4C")
    C_ACC_FILL = b.pal_hex("#FF5F1F", 41)
    C_RED_T    = b.pal_hex("#4A1206")
    C_RED_BG   = b.pal_hex("#140804")
    C_HOT      = b.pal_hex("#FF2A1A")
    C_HOT_BG   = b.pal_hex("#5A0E08")
    C_HOT_FILL = b.pal_hex("#FF2A1A", 85)
    C_REGEN    = b.pal_hex("#45E67A")
    C_REGEN_BG = b.pal_hex("#0D2A18")
    C_TURN     = b.pal_hex("#42E36E")
    C_NOTE_DIM = b.pal_hex("#5A4638")
    C_ALBUM_T  = b.pal_hex("#3A2418")
    C_ALBUM_B  = b.pal_hex("#121212")
    C_CLEAR    = b.pal_hex("#000000", 0)

    # ---- Sprites (14 / 64, lossless A8 RLE; power ruler is now 100% dynamic-density!) ----
    spr_size: dict[int, tuple[int, int]] = {}

    def add_spr(im: Image.Image) -> int:
        sid = b.add_alpha_sprite(im, auto_rle=True)
        spr_size[sid] = im.size
        return sid

    SPR_GEARS = [add_spr(bake_gear_sprite(lbl)) for lbl in GEARS_STR]
    SPR_GEAR_H = add_spr(bake_gear_sprite("H"))
    SPR_CHG_TICKS = add_spr(bake_tape_ticks(814, 30, 40, 4))
    SPR_CHG_LBLS = add_spr(bake_charge_labels(814, 24))
    SPR_NOTE = add_spr(bake_note_sprite())
    SPR_CHEV_L = add_spr(bake_chevron(13, 12, True))
    SPR_CHEV_R = add_spr(bake_chevron(13, 12, False))
    SPR_BOLT = add_spr(bake_bolt(16, 20))

    # Exact Pillow glyph metrics for F6 (200px Chakra Petch 600, tight tab_adv=118 matching TrackBig 120px cell)
    F6_PX = 200
    F6_ADV = 118.0
    _ft6 = ImageFont.truetype(FONT_CHAKRA_600, F6_PX * 2)
    _fa6, _ = _ft6.getmetrics()
    _b0 = _ft6.getbbox("0")
    _asc6 = max(1, (_fa6 + 1) // 2)
    _oy6 = int(round((_b0[1] - 3 - _fa6) / 2.0))
    _nh6 = int(round((_b0[3] - _b0[1] + 6) / 2.0))
    SPEED_CY = 57.0 - (-F6_PX * 0.5 + _asc6 + _oy6)
    SPEED_YMID = 57.0 + _nh6 * 0.5

    # ========================================================================
    # Shared Drawing Emitters (all support dynamic horizontal slide ox_reg + opa_reg)
    # ========================================================================
    def emit_slashed_speed(cx: float, cy: float, spd_reg: int, scale_reg: int, ox_reg: int | None = None, oy_reg: int | None = None, alpha_reg: int = 64):
        b.transform(ox=("reg", ox_reg) if ox_reg is not None else 0.0,
                    oy=("reg", oy_reg) if oy_reg is not None else 0.0,
                    alpha_reg=alpha_reg)
        b.slant_speed(cx, cy, F6, spd_reg, C_GHOST, C_INK, scale_reg)
        y_mid = SPEED_YMID
        dx, dy = 45.0, 74.0
        b.if_block(spd_reg, CMP_LT, 99.5, lambda: b.line(cx - F6_ADV - dx, y_mid + dy, cx - F6_ADV + dx, y_mid - dy, C_GHOST, lw=13.0, cap=CAP_BUTT))
        b.if_block(spd_reg, CMP_LT, 9.5, lambda: b.line(cx - dx, y_mid + dy, cx + dx, y_mid - dy, C_GHOST, lw=13.0, cap=CAP_BUTT))
        b.reset_transform()

    def emit_update_pwr_ceil(out_reg: int, t0: int, t1: int, t2: int):
        """Update adaptive monotonic power ruler ceiling ST_PWR_CEIL (>= 2000 W, smooth upward ratchet)."""
        b.set_imm(t0, DEFAULT_PWR_W)
        b.max_(t0, t0, ("reg", NR_PEAK_PWR_W))
        b.if_block(NR_READY, CMP_GE, 0.5, lambda: b.max_(t0, t0, ("reg", NR_POWER_W)))
        b.clamp(t0, t0, DEFAULT_PWR_W, 100000.0)
        b.state_load(out_reg, ST_PWR_CEIL)
        b.if_block(out_reg, CMP_LT, DEFAULT_PWR_W - 1.0, lambda: b.mov(out_reg, t0))
        def _ratchet():
            b.sub(t1, t0, out_reg)
            def _glide():
                b.set_imm(t2, 10.0)
                b.mul(t2, NR_DT, t2)
                b.clamp(t2, t2, 0.05, 1.0)
                b.mul(t1, t1, t2)
                b.add(out_reg, out_reg, t1)
            b.if_block(t1, CMP_LE, 4.0, lambda: b.mov(out_reg, t0))
            b.if_block(t1, CMP_GT, 4.0, _glide)
        b.if_block(t0, CMP_GT, ("reg", out_reg), _ratchet)
        b.state_store(ST_PWR_CEIL, out_reg)

    def emit_pick_scale(ceil_kw_reg: int, maj_reg: int, sub_reg: int):
        """7-tier dynamic-density ruler selector maintaining ~22..43 minor ticks (ideal ~32) across any ceiling."""
        b.set_imm(maj_reg, 10.0)
        b.set_imm(sub_reg, 4.0)
        b.if_block(ceil_kw_reg, CMP_LE, 43.0, lambda: (b.set_imm(maj_reg, 5.0), b.set_imm(sub_reg, 5.0)))
        b.if_block(ceil_kw_reg, CMP_LE, 20.8, lambda: (b.set_imm(maj_reg, 2.0), b.set_imm(sub_reg, 4.0)))
        b.if_block(ceil_kw_reg, CMP_LE, 10.4, lambda: (b.set_imm(maj_reg, 1.0), b.set_imm(sub_reg, 4.0)))
        b.if_block(ceil_kw_reg, CMP_LE, 6.4,  lambda: (b.set_imm(maj_reg, 1.0), b.set_imm(sub_reg, 5.0)))
        b.if_block(ceil_kw_reg, CMP_LE, 4.3,  lambda: (b.set_imm(maj_reg, 0.5), b.set_imm(sub_reg, 5.0)))
        b.if_block(ceil_kw_reg, CMP_LE, 2.15, lambda: (b.set_imm(maj_reg, 0.2), b.set_imm(sub_reg, 4.0)))

    def emit_power_tape(x: float, y: float, w: float, h: float, pwv_reg: int, regv_reg: int, flp_reg: int, rev_reg: int, ox_reg: int, opa_reg: int, small: bool = False):
        """Render the TrackBig inverted-contrast dynamic-density power ruler tape with optional slide ox_reg.
        Scratch registers used: R8..R13 ONLY (preserves R0..R7, R14..R15)."""
        red = 7.0 / 8.0
        red_x = x + w * red
        tick_h = 26.0 if small else 32.0
        minor_h = float(round(tick_h * 0.66))
        y_maj = y + h - tick_h - 1.0
        y_min = y + h - minor_h - 1.0
        lbl_font = F1 if small else F2
        lbl_y = y + (14.0 if small else 17.0)
        right_margin = 22.0 if small else 28.0

        def _load_ceil_kw(dst: int, tmp: int):
            b.state_load(dst, ST_PWR_CEIL)
            b.set_imm(tmp, 0.001)
            b.mul(dst, dst, tmp)
            b.max_(dst, dst, 2.0)

        def _draw_dyn_ticks(col_base: int, split_red: bool, hot_on: bool, x_min: float | None, x_max):
            """Draw dynamic-density ticks using R8..R13. Expects transform(ox=ox_reg, alpha=opa_reg).
            When x_max is ('reg', R12), R12 MUST be preserved; when hot_on is True, x_max is float."""
            _load_ceil_kw(R8, R10)
            emit_pick_scale(R8, R9, R13)
            b.div_safe(R11, R9, R13, 0.25)
            b.div_safe(R11, R11, R8, 0.03125)
            b.set_imm(R10, w - 2.0)
            b.mul(R11, R11, R10)
            b.max_(R11, R11, 8.0)              # R11 = minor tick pitch in px
            b.set_imm(R10, 0.5)
            b.sub(R13, R13, R10)               # R13 = sub_cnt - 0.5 (3.5 or 4.5)
            b.set_imm(R9, 0.0)                 # R9 = i_sub (0..sub-1)
            b.set_imm(R10, x)                  # R10 = local tx
            if hot_on:
                b.set_imm(R8, 0.65)
                b.mul(R8, flp_reg, R8)         # R8 = flp * 0.65
                inc_reg = R12
                b.set_imm(inc_reg, 1.0)
            else:
                inc_reg = R8
                b.set_imm(inc_reg, 1.0)

            def _tick_step():
                def _paint():
                    if split_red:
                        def _t_norm():
                            b.if_block(R9, CMP_LT, 0.5, lambda: (
                                emit_rect_dyn(b, ("reg", R10), y_maj, 2.0, tick_h, col_base, 1.0),
                                b.if_block(flp_reg, CMP_GT, 0.02, lambda: emit_rect_dyn(b, ("reg", R10), y_maj, 2.0, tick_h, C_HOT, ("reg", R8))),
                            ))
                            b.if_block(R9, CMP_GE, 0.5, lambda: (
                                emit_rect_dyn(b, ("reg", R10), y_min, 2.0, minor_h, col_base, 1.0),
                                b.if_block(flp_reg, CMP_GT, 0.02, lambda: emit_rect_dyn(b, ("reg", R10), y_min, 2.0, minor_h, C_HOT, ("reg", R8))),
                            ))
                        def _t_red():
                            b.if_block(R9, CMP_LT, 0.5, lambda: (
                                emit_rect_dyn(b, ("reg", R10), y_maj, 2.0, tick_h, C_ACC, 1.0),
                                b.if_block(flp_reg, CMP_GT, 0.02, lambda: emit_rect_dyn(b, ("reg", R10), y_maj, 2.0, tick_h, C_HOT, ("reg", flp_reg))),
                            ))
                            b.if_block(R9, CMP_GE, 0.5, lambda: (
                                emit_rect_dyn(b, ("reg", R10), y_min, 2.0, minor_h, C_ACC, 1.0),
                                b.if_block(flp_reg, CMP_GT, 0.02, lambda: emit_rect_dyn(b, ("reg", R10), y_min, 2.0, minor_h, C_HOT, ("reg", flp_reg))),
                            ))
                        b.if_block(R10, CMP_LT, red_x - 0.5, _t_norm)
                        b.if_block(R10, CMP_GE, red_x - 0.5, _t_red)
                    else:
                        b.if_block(R9, CMP_LT, 0.5, lambda: emit_rect_dyn(b, ("reg", R10), y_maj, 2.0, tick_h, col_base, 1.0))
                        b.if_block(R9, CMP_GE, 0.5, lambda: emit_rect_dyn(b, ("reg", R10), y_min, 2.0, minor_h, col_base, 1.0))
                if x_min is not None:
                    b.if_block(R10, CMP_GE, x_min, _paint)
                else:
                    _paint()
                b.add(R10, R10, R11)
                b.add(R9, R9, inc_reg)
                b.if_block(R9, CMP_GE, ("reg", R13), lambda: b.set_imm(R9, 0.0))

            emit_while(b, R10, CMP_LE, x_max, _tick_step)

        def _draw_dyn_labels(col_base: int, split_red: bool, hot_on: bool, skip_zero: bool, x_min: float | None, x_max):
            """Draw dynamic-density major labels using R8..R13. Restores transform(ox=ox_reg, alpha=opa_reg)."""
            _load_ceil_kw(R8, R10)
            emit_pick_scale(R8, R9, R13)
            b.div_safe(R11, R9, R8, 0.125)
            b.set_imm(R10, w)
            b.mul(R11, R11, R10)
            b.max_(R11, R11, 24.0)             # R11 = major label pitch in px

            if not skip_zero:
                b.set_imm(R10, x + 6.0)
                b.add(R13, ox_reg, R10)
                b.transform(ox=("reg", R13), alpha_reg=opa_reg)
                b.text(lbl_font, col_base, 0, 0.0, lbl_y, "0")
                if hot_on:
                    def _z_hot():
                        b.set_imm(R12, 0.65)
                        b.mul(R12, flp_reg, R12)
                        b.mul(R12, R12, opa_reg)
                        b.transform(ox=("reg", R13), alpha_reg=R12)
                        b.text(lbl_font, C_HOT, 0, 0.0, lbl_y, "0")
                    b.if_block(flp_reg, CMP_GT, 0.02, _z_hot)

            b.mov(R8, R9)                      # R8 = v_kw = major_kw
            b.set_imm(R10, x)
            b.add(R10, R10, R11)               # R10 = local lx = x + lbl_step_x

            def _emit_num(col_id: int):
                b.if_block(R9, CMP_LT, 0.9, lambda: b.fmt_text(lbl_font, col_id, FMT_1DEC, 1, 0.0, lbl_y, R8))
                b.if_block(R9, CMP_GE, 0.9, lambda: b.fmt_text(lbl_font, col_id, FMT_INT, 1, 0.0, lbl_y, R8))

            def _lbl_step():
                def _paint_lbl():
                    b.add(R13, ox_reg, R10)
                    if split_red:
                        def _l_norm():
                            b.transform(ox=("reg", R13), alpha_reg=opa_reg)
                            _emit_num(col_base)
                            def _lh():
                                b.set_imm(R12, 0.65)
                                b.mul(R12, flp_reg, R12)
                                b.mul(R12, R12, opa_reg)
                                b.transform(ox=("reg", R13), alpha_reg=R12)
                                _emit_num(C_HOT)
                            b.if_block(flp_reg, CMP_GT, 0.02, _lh)
                        def _l_red():
                            b.transform(ox=("reg", R13), alpha_reg=opa_reg)
                            _emit_num(C_ACC)
                            def _lrh():
                                b.mul(R12, flp_reg, opa_reg)
                                b.transform(ox=("reg", R13), alpha_reg=R12)
                                _emit_num(C_HOT)
                            b.if_block(flp_reg, CMP_GT, 0.02, _lrh)
                        b.if_block(R10, CMP_LT, red_x - 4.0, _l_norm)
                        b.if_block(R10, CMP_GE, red_x - 4.0, _l_red)
                    else:
                        b.transform(ox=("reg", R13), alpha_reg=opa_reg)
                        _emit_num(col_base)
                if x_min is not None:
                    b.if_block(R10, CMP_GE, x_min, _paint_lbl)
                else:
                    _paint_lbl()
                b.add(R8, R8, R9)
                b.add(R10, R10, R11)

            emit_while(b, R10, CMP_LE, x_max, _lbl_step)
            b.transform(ox=("reg", ox_reg), alpha_reg=opa_reg)

        b.set_imm(R8, w)
        b.mul(R8, R8, rev_reg)
        b.transform(ox=("reg", ox_reg), alpha_reg=opa_reg)

        # 1. Background + border (+ 4Hz red pulse)
        emit_rect_dyn(b, x, y, ("reg", R8), h, C_SURF, 1.0)
        def _bg_hot():
            b.set_imm(R9, 0.22)
            b.mul(R9, flp_reg, R9)
            emit_rect_dyn(b, x, y, ("reg", R8), h, C_HOT, ("reg", R9))
        b.if_block(flp_reg, CMP_GT, 0.02, _bg_hot)
        emit_stroke_dyn(b, x, y, ("reg", R8), h, C_LINE, lw=1.0, alpha=1.0)
        def _bd_hot():
            b.mul(R9, opa_reg, flp_reg)
            b.transform(ox=("reg", ox_reg), alpha_reg=R9)
            emit_stroke_dyn(b, x, y, ("reg", R8), h, C_HOT, lw=1.0, alpha=1.0)
            b.transform(ox=("reg", ox_reg), alpha_reg=opa_reg)
        b.if_block(flp_reg, CMP_GT, 0.02, _bd_hot)

        def _red_box():
            b.set_imm(R9, w * red)
            b.sub(R9, R8, R9)
            b.max_(R9, R9, 0.0)
            def _red_bg_hot():
                b.set_imm(R10, 0.48)
                b.mul(R10, flp_reg, R10)
                emit_rect_dyn(b, red_x, y, ("reg", R9), h, C_HOT, ("reg", R10))
            b.if_block(flp_reg, CMP_GT, 0.02, _red_bg_hot)
            emit_stroke_dyn(b, red_x, y, ("reg", R9), h, C_ACC, lw=1.5, alpha=1.0)
            def _red_bd_hot():
                b.mul(R10, opa_reg, flp_reg)
                b.transform(ox=("reg", ox_reg), alpha_reg=R10)
                emit_stroke_dyn(b, red_x, y, ("reg", R9), h, C_HOT, lw=1.5, alpha=1.0)
                b.transform(ox=("reg", ox_reg), alpha_reg=opa_reg)
            b.if_block(flp_reg, CMP_GT, 0.02, _red_bd_hot)
        b.if_block(rev_reg, CMP_GT, red, _red_box)

        # 2. Unfilled dynamic-density ticks & labels (normal + orange redline in one clean pass)
        b.clip_rect(x, y, ("reg", R8), h)
        _draw_dyn_ticks(C_TICK, True, True, None, x + w - 1.5)
        _draw_dyn_labels(C_LBL, True, True, False, None, x + w - right_margin)
        b.unclip_rect()

        # 3. White fill [0..min(fv, 7/8)] with inverted dark ticks & dark labels
        b.min_(R9, pwv_reg, red)
        b.set_imm(R10, w)
        b.mul(R9, R9, R10)
        def _white_fill():
            b.clip_rect(x, y, ("reg", R9), h)
            emit_rect_dyn(b, x, y, ("reg", R9), h, C_INK, 1.0)
            b.if_block(flp_reg, CMP_GT, 0.02, lambda: emit_rect_dyn(b, x, y, ("reg", R9), h, C_HOT, ("reg", flp_reg)))
            b.set_imm(R12, x + 2.0)
            b.add(R12, R12, R9)
            b.min_(R12, R12, x + w - 1.5)
            _draw_dyn_ticks(C_DARK_T, False, False, None, ("reg", R12))
            b.set_imm(R12, x + 24.0)
            b.min_(R9, pwv_reg, red)
            b.set_imm(R10, w)
            b.mul(R9, R9, R10)
            b.add(R12, R12, R9)
            b.min_(R12, R12, x + w - right_margin)
            _draw_dyn_labels(C_DARK_L, False, False, False, None, ("reg", R12))
            b.unclip_rect()
        b.if_block(R9, CMP_GT, 1.0, _white_fill)

        # 4. Redzone fill [7/8..fv] with orange fill, dark red ticks & pure white labels
        def _hot_fill():
            b.set_imm(R10, red)
            b.sub(R9, pwv_reg, R10)
            b.set_imm(R10, w)
            b.mul(R9, R9, R10)
            b.clip_rect(red_x, y, ("reg", R9), h)
            emit_rect_dyn(b, red_x, y, ("reg", R9), h, C_ACC, 1.0)
            b.if_block(flp_reg, CMP_GT, 0.02, lambda: emit_rect_dyn(b, red_x, y, ("reg", R9), h, C_HOT, ("reg", flp_reg)))
            _draw_dyn_ticks(C_RED_T, False, False, red_x - 2.0, x + w - 1.5)
            _draw_dyn_labels(C_PURE, False, False, True, red_x - 20.0, x + w - right_margin)
            b.unclip_rect()
        b.if_block(pwv_reg, CMP_GT, red, _hot_fill)

        # 5. Regen green bottom strip
        def _regen_bar():
            b.set_imm(R10, w)
            b.mul(R9, regv_reg, R10)
            emit_rect_dyn(b, x, y + h - 8.0, ("reg", R9), 8.0, C_REGEN, 0.92)
            emit_rect_dyn(b, x, y, ("reg", R9), h, C_REGEN, 0.14)
        b.if_block(regv_reg, CMP_GT, 0.01, _regen_bar)

        # 6. Protruding 3px cursor needle
        def _needle():
            b.set_imm(R10, w)
            b.mul(R9, pwv_reg, R10)
            b.set_imm(R10, x - 3.0)
            b.add(R9, R9, R10)
            emit_rect_dyn(b, ("reg", R9), y - 4.0, 3.0, h + 8.0, C_ACC, 1.0)
            b.if_block(flp_reg, CMP_GT, 0.02, lambda: emit_rect_dyn(b, ("reg", R9), y - 4.0, 3.0, h + 8.0, C_HOT, ("reg", flp_reg)))
        b.if_block(pwv_reg, CMP_GT, 0.004, _needle)

        b.reset_transform()

    def emit_top_chrome(park_reg: int, chg_reg: int, full_reg: int, ck_reg: int, badge_boot_reg: int):
        """Top chrome without top-left menu box; preserves firmware safe zones 148..312 & 558..772."""
        b.transform(alpha_reg=ck_reg)
        b.fmt_text(F1, C_INK, FMT_TIME_HM, 0, 16, 19, NR_HOUR)
        b.fmt_text(F1, C_DIM, FMT_DEGC, 0, 72, 19, NR_AMB_TEMP)
        b.if_block(NR_BT_CONN, CMP_GE, 0.5, lambda: b.text(F0, C_DIM, 2, 840, 19, "GPS  4G"))
        b.if_block(NR_BT_CONN, CMP_LT, 0.5, lambda: b.text(F0, C_DIM, 2, 840, 19, "GPS"))
        b.reset_transform()

        # 1. P 驻车 / H 坡驻 badge
        b.set_imm(R10, 1.0)
        b.sub(R8, R10, chg_reg)
        b.mul(R8, R8, park_reg)
        b.mul(R8, R8, badge_boot_reg)
        def _p_badge():
            b.set_imm(R10, 1.0)
            b.sub(R9, R10, park_reg)
            b.set_imm(R10, 10.0)
            b.mul(R9, R9, R10)
            b.transform(oy=("reg", R9), alpha_reg=R8)
            b.if_block(NR_SHUTTER_CY, CMP_EQ, 1.0, lambda: (
                b.rect_stroke(377, 7, 100, 23, C_ACC, lw=1.5, alpha=1.0),
                b.text(F0, C_ACC, 1, 427, 17, "H  坡驻"),
            ))
            b.if_block(NR_SHUTTER_CY, CMP_NE, 1.0, lambda: (
                b.rect_stroke(377, 7, 100, 23, C_BORDER_P, lw=1.5, alpha=1.0),
                b.text(F0, C_INK, 1, 427, 17, "P  驻车"),
            ))
            b.reset_transform()
        b.if_block(R8, CMP_GT, 0.01, _p_badge)

        # 2. Power-on charging badge
        def _chg_badge():
            b.transform(alpha_reg=chg_reg)
            b.rect_fill(377, 7, 100, 23, C_REGEN_BG, 1.0)
            b.rect_stroke(377, 7, 100, 23, C_REGEN, lw=1.5, alpha=1.0)
            b.if_block(NR_CHARGE_FULL, CMP_GE, 0.5, lambda: b.text(F0, C_REGEN, 1, 427, 17, "已充满"))
            b.if_block(NR_CHARGE_FULL, CMP_LT, 0.5, lambda: b.text(F0, C_REGEN, 1, 427, 17, "充电中"))
            b.reset_transform()
        b.if_block(chg_reg, CMP_GT, 0.01, _chg_badge)

        # 3. READY badge (fades cleanly out as full_reg fades in -> zero bleed-through!)
        b.set_imm(R10, 1.0)
        b.sub(R8, R10, park_reg)
        b.sub(R9, R10, full_reg)
        b.mul(R8, R8, R9)
        b.mul(R8, R8, badge_boot_reg)
        def _r_badge():
            b.set_imm(R10, -10.0)
            b.mul(R9, park_reg, R10)
            b.transform(oy=("reg", R9), alpha_reg=R8)
            b.rect_fill(377, 7, 100, 23, C_ACC, 1.0)
            b.text(F0, C_BG, 1, 427, 17, "R E A D Y")
            b.reset_transform()
        b.if_block(R8, CMP_GT, 0.01, _r_badge)

        # 4. Steady Full-Power (MAX) badge
        def _full_badge():
            b.transform(alpha_reg=full_reg)
            b.rect_fill(377, 7, 100, 23, C_HOT_BG, 1.0)
            b.rect_stroke(377, 7, 100, 23, C_HOT, lw=1.5, alpha=1.0)
            b.text(F0, C_INK, 1, 427, 17, "MAX")
            b.reset_transform()
        b.if_block(full_reg, CMP_GT, 0.01, _full_badge)

    def emit_page_name(page_reg: int, alpha_reg: int):
        b.transform(alpha_reg=alpha_reg)
        for i, name in enumerate(PAGES):
            b.if_block(page_reg, CMP_EQ, float(i), lambda nm=name: b.text(F0, C_INK, 2, 368, 457, nm))
        b.reset_transform()

    def emit_bottom_chrome(bk_reg: int, fixed_page_idx: int = -1):
        """Bottom chrome with 6 morphing pill dots (0..5) & crossfading page label."""
        b.transform(alpha_reg=bk_reg)
        b.text(F0, C_DIM, 0, 16, 457, "前")
        b.fmt_text(F2, C_INK, FMT_1DEC, 0, 35, 456, NR_F_TP_BAR)
        b.text(F0, C_DIM, 0, 65, 457, "bar")
        b.text(F0, C_DIM, 0, 110, 457, "后")
        b.fmt_text(F2, C_INK, FMT_1DEC, 0, 129, 456, NR_R_TP_BAR)
        b.text(F0, C_DIM, 0, 159, 457, "bar")
        b.text(F0, C_DIM, 0, 520, 457, "续航")
        b.fmt_text(F2, C_INK, FMT_INT, 0, 550, 456, NR_RANGE_KM)
        b.text(F0, C_DIM, 0, 576, 457, "km")
        b.text(F0, C_DIM, 0, 650, 457, "总里程")
        b.fmt_text(F2, C_INK, FMT_INT, 2, 754, 456, NR_ODO_KM)
        b.text(F0, C_DIM, 0, 760, 457, "km")

        if fixed_page_idx >= 0:
            b.text(F0, C_INK, 2, 368, 457, PAGES[fixed_page_idx])
            dx = 380.0
            for i in range(6):
                pw = 24.0 if i == fixed_page_idx else 6.0
                b.fill_rrect(dx, 454, pw, 6, 3.0, C_INK if i == fixed_page_idx else C_DIM2, 1.0)
                dx += pw + 8.0
            b.reset_transform()
            return

        # Dynamic pill morphing based on ST_PAGE (0..5), ST_PAGE_FROM (0..5), ST_PAGE_EL
        b.state_load(R8, ST_PAGE)
        b.state_load(R9, ST_PAGE_FROM)
        b.state_load(R10, ST_PAGE_EL)
        b.set_imm(R11, 1.0)
        def _calc_pk():
            b.if_block(R10, CMP_LT, 0.499, lambda: (
                b.set_imm(R12, 2.0),
                b.mul(R11, R10, R12),
                b.clamp(R11, R11, 0.0, 1.0),
                b.eo4(R11, R11),
            ))
        b.if_block(R10, CMP_GT, 0.0, _calc_pk)

        b.set_imm(R14, 380.0)
        for i in range(6):
            b.set_imm(R15, 0.0)
            b.if_block(R8, CMP_EQ, float(i), lambda: b.add(R15, R15, R11))
            def _add_from():
                b.set_imm(R10, 1.0)
                b.sub(R10, R10, R11)
                b.add(R15, R15, R10)
            b.if_block(R11, CMP_LT, 0.999, lambda: b.if_block(R9, CMP_EQ, float(i), _add_from))
            # pw = 6 + 18 * wt via 9*wt + 9*wt + 6
            b.set_imm(R10, 9.0)
            b.mul(R10, R15, R10)
            b.add(R10, R10, R10, 6.0)
            b.fill_rrect(("reg", R14), 454.0, ("reg", R10), 6.0, 3.0, C_DIM2, 1.0)
            b.if_block(R15, CMP_GT, 0.02, lambda: b.fill_rrect(("reg", R14), 454.0, ("reg", R10), 6.0, 3.0, C_INK, alpha_reg=R15))
            b.add(R14, R14, R10, 8.0)
        b.reset_transform()

        # Crossfading page label left of dots (x=368, right-aligned)
        b.mul(R14, bk_reg, R11)
        emit_page_name(R8, R14)
        def _lbl_out():
            b.set_imm(R15, 1.0)
            b.sub(R15, R15, R11)
            b.mul(R15, R15, bk_reg)
            b.if_block(R9, CMP_NE, ("reg", R8), lambda: emit_page_name(R9, R15))
        b.if_block(R11, CMP_LT, 0.999, _lbl_out)

    def emit_turn_hazard(turnph_reg: int, tl_reg: int, tr_reg: int, hz_reg: int):
        """Integrated top-chrome turn & hazard pods flanking center badge (zero full-screen overlay)."""
        b.set_imm(R9, 1.0 / 0.84)
        b.mul(R9, turnph_reg, R9)
        emit_pulse(b, R9, R8, R10)
        b.set_imm(R10, 0.78)
        b.mul(R8, R8, R10)
        b.set_imm(R10, 0.22)
        b.add(R8, R8, R10)  # R8 = glow = 0.22 + 0.78 * blinkSoft

        b.set_imm(R10, 1.0 / 0.42)
        b.mul(R9, turnph_reg, R10)  # R9 = cyc

        def _chev_alpha(idx: int, vis_reg: int, out_reg: int):
            b.set_imm(out_reg, 0.0)
            def _on():
                b.set_imm(R14, 3.0)
                b.mul(out_reg, R9, R14)
                b.set_imm(R14, float(idx))
                b.sub(out_reg, out_reg, R14)
                b.clamp(out_reg, out_reg, 0.0, 1.0)
                b.eo4(out_reg, out_reg)
            def _off():
                b.set_imm(R14, 1.0)
                b.sub(out_reg, R9, R14)
                b.clamp(out_reg, out_reg, 0.0, 1.0)
                b.eo4(out_reg, out_reg)
                b.sub(out_reg, R14, out_reg)
            b.if_block(R9, CMP_LT, 1.0, _on)
            b.if_block(R9, CMP_GE, 1.0, _off)
            b.set_imm(R14, 0.82)
            b.mul(out_reg, out_reg, R14)
            b.set_imm(R14, 0.18)
            b.add(out_reg, out_reg, R14)
            b.mul(out_reg, out_reg, vis_reg)

        def _tl():
            b.mul(R12, tl_reg, R8)
            b.set_imm(R13, 0.90)
            b.mul(R13, R12, R13)
            b.rect_fill_reg(314, 7, 55, 23, C_REGEN_BG, R13)
            b.transform(alpha_reg=R12)
            b.rect_stroke(314, 7, 55, 23, C_TURN, lw=1.5, alpha=1.0)
            b.reset_transform()
            for i in range(3):
                _chev_alpha(i, tl_reg, R13)
                b.sprite(SPR_CHEV_L, C_TURN, 350.0 - i * 15.0, 12.0, alpha_reg=R13)
            b.set_imm(R13, 0.95)
            b.mul(R13, R12, R13)
            b.rect_fill_reg(0, 36, 369, 2, C_TURN, R13)
        b.if_block(tl_reg, CMP_GT, 0.01, _tl)

        def _tr():
            b.mul(R12, tr_reg, R8)
            b.set_imm(R13, 0.90)
            b.mul(R13, R12, R13)
            b.rect_fill_reg(485, 7, 55, 23, C_REGEN_BG, R13)
            b.transform(alpha_reg=R12)
            b.rect_stroke(485, 7, 55, 23, C_TURN, lw=1.5, alpha=1.0)
            b.reset_transform()
            for i in range(3):
                _chev_alpha(i, tr_reg, R13)
                b.sprite(SPR_CHEV_R, C_TURN, 491.0 + i * 15.0, 12.0, alpha_reg=R13)
            b.set_imm(R13, 0.95)
            b.mul(R13, R12, R13)
            b.rect_fill_reg(485, 36, 369, 2, C_TURN, R13)
        b.if_block(tr_reg, CMP_GT, 0.01, _tr)

        def _hz():
            b.mul(R12, hz_reg, R8)
            b.set_imm(R13, 0.92)
            b.mul(R13, R12, R13)
            b.rect_fill_reg(314, 7, 55, 23, C_HOT_BG, R13)
            b.rect_fill_reg(485, 7, 55, 23, C_HOT_BG, R13)
            b.transform(alpha_reg=R12)
            b.rect_stroke(314, 7, 55, 23, C_HOT, lw=1.5, alpha=1.0)
            b.rect_stroke(485, 7, 55, 23, C_HOT, lw=1.5, alpha=1.0)
            b.reset_transform()
            for i in range(3):
                _chev_alpha(i, hz_reg, R13)
                b.sprite(SPR_CHEV_L, C_HOT, 350.0 - i * 15.0, 12.0, alpha_reg=R13)
                b.sprite(SPR_CHEV_R, C_HOT, 491.0 + i * 15.0, 12.0, alpha_reg=R13)
            b.set_imm(R13, 0.95)
            b.mul(R13, R12, R13)
            b.rect_fill_reg(0, 36, 369, 2, C_HOT, R13)
            b.rect_fill_reg(485, 36, 369, 2, C_HOT, R13)
            b.set_imm(R13, 0.80)
            b.mul(R13, R12, R13)
            b.rect_fill_reg(0, 443, 854, 1, C_HOT, R13)
        b.if_block(hz_reg, CMP_GT, 0.01, _hz)

    def emit_chrome_and_indicators(fixed_page_idx: int = -1):
        """Clean static top/bottom hairlines + badges + pills + integrated turn/hazard pods."""
        b.rect_fill(0, 36, 854, 2, C_CLINE, 1.0)
        b.rect_fill(0, 443, 854, 1, C_CLINE, 1.0)

        b.state_load(R1, ST_CACHE_PARK)
        b.state_load(R2, ST_CHG_LIN)
        b.smoothstep(R2, R2)
        b.state_load(R3, ST_CACHE_FULL)
        b.set_imm(R7, 1.0)
        emit_top_chrome(R1, R2, R3, R7, R7)
        emit_bottom_chrome(R7, fixed_page_idx=fixed_page_idx)

        b.state_load(R0, ST_TURN_CLK)
        b.state_load(R1, ST_TL_LIN)
        b.smoothstep(R1, R1)
        b.state_load(R2, ST_TR_LIN)
        b.smoothstep(R2, R2)
        b.state_load(R3, ST_HZ_LIN)
        b.smoothstep(R3, R3)
        emit_turn_hazard(R0, R1, R2, R3)

    def emit_gear_ladder(x: float, y: float, gfrom_reg: int, gto_reg: int, sk_reg: int, park_reg: int, ox_reg: int, opa_reg: int):
        """Mechanical watch date-wheel gear ladder: height 134px (y=64..198) matching giant gear,
        stationary center box at cy=131, 7 gears scrolling smoothly behind with distance fade & clip.
        Uses scratch registers R8..R11 only (preserves R0..R7, R12..R15)."""
        bw, bh, win_h, gap = 28.0, 24.0, 134.0, 28.0
        cy = y + win_h / 2.0  # 131.0

        # R8 = curIdx = lerp(6 - gfrom, 6 - gto, sk)
        b.set_imm(R9, 6.0)
        b.sub(R8, R9, gfrom_reg)
        b.sub(R10, R9, gto_reg)
        b.sub(R10, R10, R8)
        b.mul(R10, R10, sk_reg)
        b.add(R8, R8, R10)

        # Clip to watch-wheel window [x - 2 + ox, y, bw + 4, win_h]
        b.transform(ox=("reg", ox_reg))
        b.clip_rect(x - 2.0, y, bw + 4.0, win_h)
        b.reset_transform()

        for j, m in enumerate(LADDER_ORDER):
            # R9 = dy = (j - curIdx) * gap; R10 = dist = abs(dy)
            b.set_imm(R9, float(j))
            b.sub(R9, R9, R8)
            b.set_imm(R10, gap)
            b.mul(R9, R9, R10)
            b.abs_(R10, R9)
            def _draw_item(mm=m):
                def _active_item():
                    # alpha = opa * (0.68 + 0.32 * (1 - dist/14))
                    b.set_imm(R11, -0.32 / 14.0)
                    b.mul(R11, R10, R11)
                    b.set_imm(R10, 1.0)
                    b.add(R11, R10, R11)
                    b.mul(R11, R11, opa_reg)
                    b.transform(ox=("reg", ox_reg), oy=("reg", R9), alpha_reg=R11)
                    if mm == 0:
                        b.if_block(NR_SHUTTER_CY, CMP_EQ, 1.0, lambda: b.text(F1, C_INK, 1, x + bw / 2.0, cy, "H"))
                        b.if_block(NR_SHUTTER_CY, CMP_NE, 1.0, lambda: b.text(F1, C_INK, 1, x + bw / 2.0, cy, "P"))
                    else:
                        b.text(F1, C_INK, 1, x + bw / 2.0, cy, GEARS_STR[mm])
                def _dim_item():
                    # alpha = opa * clamp(1 - (dist - 14)/58, 0.22, 0.78)
                    b.set_imm(R11, 14.0)
                    b.sub(R11, R10, R11)
                    b.set_imm(R10, -1.0 / 58.0)
                    b.mul(R11, R11, R10)
                    b.set_imm(R10, 1.0)
                    b.add(R11, R10, R11)
                    b.clamp(R11, R11, 0.22, 0.78)
                    b.mul(R11, R11, opa_reg)
                    b.transform(ox=("reg", ox_reg), oy=("reg", R9), alpha_reg=R11)
                    if mm == 0:
                        b.if_block(NR_SHUTTER_CY, CMP_EQ, 1.0, lambda: b.text(F1, C_DIM, 1, x + bw / 2.0, cy, "H"))
                        b.if_block(NR_SHUTTER_CY, CMP_NE, 1.0, lambda: b.text(F1, C_DIM, 1, x + bw / 2.0, cy, "P"))
                    else:
                        b.text(F1, C_DIM, 1, x + bw / 2.0, cy, GEARS_STR[mm])
                b.if_block(R10, CMP_LT, 14.0, _active_item)
                b.abs_(R10, R9)
                b.if_block(R10, CMP_GE, 14.0, _dim_item)
            b.if_block(R10, CMP_LE, 70.0, _draw_item)

        b.reset_transform()
        b.unclip_rect()

        # Stationary center bezel box at (x, cy - bh/2 = 119, bw=28, bh=24)
        fy = cy - bh / 2.0
        def _hh_box():
            b.transform(ox=("reg", ox_reg), alpha_reg=opa_reg)
            b.rect_stroke(x, fy, bw, bh, C_ACC, lw=1.5, alpha=1.0)
        def _norm_box():
            b.set_imm(R10, 1.0)
            b.sub(R10, R10, park_reg)
            b.mul(R10, R10, opa_reg)
            b.if_block(R10, CMP_GT, 0.01, lambda: (
                b.transform(ox=("reg", ox_reg), alpha_reg=R10),
                b.rect_stroke(x, fy, bw, bh, C_ACC, lw=1.5, alpha=1.0),
            ))
            b.mul(R11, park_reg, opa_reg)
            b.if_block(R11, CMP_GT, 0.01, lambda: (
                b.transform(ox=("reg", ox_reg), alpha_reg=R11),
                b.rect_stroke(x, fy, bw, bh, C_INK, lw=1.5, alpha=1.0),
            ))
        b.if_block(NR_SHUTTER_CY, CMP_EQ, 1.0, _hh_box)
        b.if_block(NR_SHUTTER_CY, CMP_NE, 1.0, _norm_box)
        b.reset_transform()

    def emit_draw_gear_sprite(gid_reg: int, ox_reg: int, dy_reg: int, park_reg: int, opa_reg: int):
        b.set_imm(R12, 1.0)
        b.sub(R12, R12, park_reg)
        b.mul(R12, R12, opa_reg)
        b.mul(R11, park_reg, opa_reg)

        def _draw_p_or_h():
            def _is_h():
                sw, sh = spr_size[SPR_GEAR_H]
                b.transform(ox=("reg", ox_reg), oy=("reg", dy_reg), alpha_reg=opa_reg)
                b.sprite(SPR_GEAR_H, C_ACC, 24.0 + (150.0 - sw) / 2.0, 41.0 + (180.0 - sh) / 2.0)
                b.reset_transform()
            def _is_p():
                sw, sh = spr_size[SPR_GEARS[0]]
                px, py = 24.0 + (150.0 - sw) / 2.0, 41.0 + (180.0 - sh) / 2.0
                b.transform(ox=("reg", ox_reg), oy=("reg", dy_reg))
                b.if_block(R12, CMP_GT, 0.01, lambda: b.sprite(SPR_GEARS[0], C_ACC, px, py, alpha_reg=R12))
                b.if_block(R11, CMP_GT, 0.01, lambda: b.sprite(SPR_GEARS[0], C_INK, px, py, alpha_reg=R11))
                b.reset_transform()
            b.if_block(NR_SHUTTER_CY, CMP_EQ, 1.0, _is_h)
            b.if_block(NR_SHUTTER_CY, CMP_NE, 1.0, _is_p)
        b.if_block(gid_reg, CMP_EQ, 0.0, _draw_p_or_h)

        for gid in range(1, 7):
            sw, sh = spr_size[SPR_GEARS[gid]]
            px, py = 24.0 + (150.0 - sw) / 2.0, 41.0 + (180.0 - sh) / 2.0
            def _draw_g(sid=SPR_GEARS[gid], gx=px, gy=py):
                b.transform(ox=("reg", ox_reg), oy=("reg", dy_reg))
                b.if_block(R12, CMP_GT, 0.01, lambda: b.sprite(sid, C_ACC, gx, gy, alpha_reg=R12))
                b.if_block(R11, CMP_GT, 0.01, lambda: b.sprite(sid, C_INK, gx, gy, alpha_reg=R11))
                b.reset_transform()
            b.if_block(gid_reg, CMP_EQ, float(gid), _draw_g)

    def emit_bat_reading(x: float, y: float, col: int, ox_reg: int | None = None, dy_reg: int | None = None, opa_reg: int | None = None):
        b.transform(ox=("reg", ox_reg) if ox_reg is not None else 0.0,
                    oy=("reg", dy_reg) if dy_reg is not None else 0.0,
                    alpha_reg=opa_reg if opa_reg is not None else 64)
        b.text(F0, C_DIM, 0, x, y + 6.0, "电量")
        b.fmt_text(F5, col, FMT_INT, 0, x, y + 45.0, NR_BAT_PCT)
        b.if_block(NR_BAT_PCT, CMP_GE, 99.5, lambda: b.text(F1, C_DIM, 0, x + 124.0, y + 70.0, "%"))
        def _lt100():
            b.if_block(NR_BAT_PCT, CMP_GE, 9.5, lambda: b.text(F1, C_DIM, 0, x + 86.0, y + 70.0, "%"))
            b.if_block(NR_BAT_PCT, CMP_LT, 9.5, lambda: b.text(F1, C_DIM, 0, x + 48.0, y + 70.0, "%"))
        b.if_block(NR_BAT_PCT, CMP_LT, 99.5, _lt100)
        b.reset_transform()

    def emit_corner(ox_reg: int, al_reg: int):
        """1:1 TrackBig corner() bottom-left mini speed + gear."""
        b.transform(ox=("reg", ox_reg), alpha_reg=al_reg)
        b.fmt_text(F5, C_INK, FMT_INT, 0, 24, 396, NR_SPEED)
        b.if_block(NR_SPEED, CMP_GE, 99.5, lambda: b.text(F0, C_DIM, 0, 144, 412, "km/h"))
        def _lt100():
            b.if_block(NR_SPEED, CMP_GE, 9.5, lambda: b.text(F0, C_DIM, 0, 108, 412, "km/h"))
            b.if_block(NR_SPEED, CMP_LT, 9.5, lambda: b.text(F0, C_DIM, 0, 70, 412, "km/h"))
        b.if_block(NR_SPEED, CMP_LT, 99.5, _lt100)
        def _g0():
            b.if_block(NR_SHUTTER_CY, CMP_EQ, 1.0, lambda: b.text(F5, C_ACC, 1, 186, 394, "H"))
            b.if_block(NR_SHUTTER_CY, CMP_NE, 1.0, lambda: b.text(F5, C_INK, 1, 186, 394, "P"))
        b.if_block(NR_GEAR_ID, CMP_EQ, 0.0, _g0)
        for gid in range(1, 7):
            b.if_block(NR_GEAR_ID, CMP_EQ, float(gid), lambda gl=GEARS_STR[gid]: b.text(F5, C_ACC, 1, 186, 394, gl))
        b.reset_transform()

    # Sub-page body emitters: take R0=ox, R1=alpha, R2=settled(0/1)
    MSG_KIND_TAGS = ("消息", "通知", "低电", "故障", "胎压", "驻车")
    SET_CAT_NUMS = ("01", "02", "03", "04")

    def emit_msg_row_sub_body(is_modal: bool):
        """Subroutine body: draw one KTM full-width message card.
        Preserves R0(ox), R1(alpha), R3(cnt), R4(sel), R5(rowH), R6(pitch), R10(i).
        Uses R7, R8, R9, R11, R12, R13, R14, R15."""
        # R11 = y = 78.0 + R10 * R6
        b.mul(R11, R10, R6)
        b.set_imm(R7, 78.0)
        b.add(R11, R11, R7)

        b.ext_reg(R12, EXT_MSG_KIND_BASE, R10)
        b.clamp(R12, R12, 0.0, 5.0)
        b.ext_reg(R13, EXT_MSG_LEVEL_BASE, R10)
        b.set_imm(R14, 0.0)
        b.if_block(R10, CMP_EQ, ("reg", R4), lambda: b.set_imm(R14, 1.0))  # isSel

        # Transform origin to (ox, y) for top-aligned card fill/stroke/left bar
        b.transform(ox=("reg", R0), oy=("reg", R11), alpha_reg=R1)

        def _sel_box():
            b.if_block(R13, CMP_GE, 1.5, lambda: (
                emit_rect_dyn(b, 24.0, 0.0, 810.0, ("reg", R5), C_RED_BG, 1.0),
                emit_stroke_dyn(b, 24.0, 0.0, 810.0, ("reg", R5), C_HOT, lw=1.5, alpha=1.0),
                emit_rect_dyn(b, 24.0, 0.0, 4.0, ("reg", R5), C_HOT, 1.0),
            ))
            b.if_block(R13, CMP_LT, 1.5, lambda: (
                emit_rect_dyn(b, 24.0, 0.0, 810.0, ("reg", R5), C_SURF, 1.0),
                emit_stroke_dyn(b, 24.0, 0.0, 810.0, ("reg", R5), C_ACC, lw=1.5, alpha=1.0),
                emit_rect_dyn(b, 24.0, 0.0, 4.0, ("reg", R5), C_ACC, 1.0),
            ))

        def _unsel_box():
            emit_rect_dyn(b, 24.0, 0.0, 810.0, ("reg", R5), C_CARD, 1.0)
            emit_stroke_dyn(b, 24.0, 0.0, 810.0, ("reg", R5), C_LINE, lw=1.0, alpha=1.0)
            b.if_block(R13, CMP_GE, 1.5, lambda: emit_rect_dyn(b, 24.0, 0.0, 4.0, ("reg", R5), C_HOT, 0.45))
            def _lv_lt2():
                b.if_block(R13, CMP_GE, 0.5, lambda: emit_rect_dyn(b, 24.0, 0.0, 4.0, ("reg", R5), C_ACC, 0.45))
                def _lv0():
                    b.if_block(R12, CMP_EQ, 5.0, lambda: emit_rect_dyn(b, 24.0, 0.0, 4.0, ("reg", R5), C_REGEN, 0.45))
                    b.if_block(R12, CMP_NE, 5.0, lambda: emit_rect_dyn(b, 24.0, 0.0, 4.0, ("reg", R5), C_ACC2, 0.45))
                b.if_block(R13, CMP_LT, 0.5, _lv0)
            b.if_block(R13, CMP_LT, 1.5, _lv_lt2)

        b.if_block(R14, CMP_GT, 0.5, _sel_box)
        b.if_block(R14, CMP_LE, 0.5, _unsel_box)

        # Shift transform origin to row vertical center (ox, y + rowH * 0.5)
        b.set_imm(R7, 0.5)
        b.mul(R7, R5, R7)
        b.add(R7, R11, R7)
        b.transform(ox=("reg", R0), oy=("reg", R7), alpha_reg=R1)

        # Left 54x24 tag pill + tag label + right status dot (colored by severity & kind)
        def _draw_tag_and_dot(col: int):
            b.if_block(R14, CMP_GT, 0.5, lambda: (
                b.rect_stroke(42, -12, 54, 24, col, lw=1.0, alpha=1.0),
                b.fill_circle(816, 0, 4, col, alpha=1.0),
            ))
            b.if_block(R14, CMP_LE, 0.5, lambda: (
                b.rect_stroke(42, -12, 54, 24, col, lw=1.0, alpha=0.72),
                b.fill_circle(816, 0, 4, col, alpha=0.65),
            ))
            for k_i, tg in enumerate(MSG_KIND_TAGS):
                b.if_block(R12, CMP_EQ, float(k_i), lambda t=tg, cc=col: b.text(F0, cc, 1, 69, 0, t))

        b.if_block(R13, CMP_GE, 1.5, lambda: _draw_tag_and_dot(C_HOT))
        def _tag_lt2():
            b.if_block(R13, CMP_GE, 0.5, lambda: _draw_tag_and_dot(C_ACC))
            def _tag_lv0():
                b.if_block(R12, CMP_EQ, 5.0, lambda: _draw_tag_and_dot(C_REGEN))
                b.if_block(R12, CMP_NE, 5.0, lambda: _draw_tag_and_dot(C_ACC2))
            b.if_block(R13, CMP_LT, 0.5, _tag_lv0)
        b.if_block(R13, CMP_LT, 1.5, _tag_lt2)

        # Title & live body text (centered around row midpoint: -9 / +12)
        b.if_block(R14, CMP_GT, 0.5, lambda: (
            b.host_dyn_text(DYN_MSG_TITLE, C_INK, 0, 114, -9.0, 540, 16, idx=("reg", R10), heavy=True),
            b.host_dyn_text(DYN_MSG_BODY, C_SUB, 0, 114, 12.0, 604, 13, idx=("reg", R10)),
        ))
        b.if_block(R14, CMP_LE, 0.5, lambda: (
            b.host_dyn_text(DYN_MSG_TITLE, C_SUB, 0, 114, -9.0, 540, 16, idx=("reg", R10)),
            b.host_dyn_text(DYN_MSG_BODY, C_DIM, 0, 114, 12.0, 604, 13, idx=("reg", R10)),
        ))

        # Right side: clear action badge (when selected in modal) or severity label
        def _draw_lvl_lbl():
            b.if_block(R13, CMP_GE, 1.5, lambda: b.text(F0, C_HOT, 2, 796, 0, "高危"))
            def _lbl_lt2():
                b.if_block(R13, CMP_GE, 0.5, lambda: b.text(F0, C_ACC, 2, 796, 0, "注意"))
                def _lbl_lv0():
                    b.if_block(R12, CMP_EQ, 5.0, lambda: b.text(F0, C_REGEN, 2, 796, 0, "提示"))
                    b.if_block(R12, CMP_NE, 5.0, lambda: b.text(F0, C_ACC2, 2, 796, 0, "提示"))
                b.if_block(R13, CMP_LT, 0.5, _lbl_lv0)
            b.if_block(R13, CMP_LT, 1.5, _lbl_lt2)

        if is_modal:
            def _clear_btn():
                b.if_block(R13, CMP_GE, 1.5, lambda: (
                    b.rect_fill(724, -11, 74, 22, C_HOT, 0.22),
                    b.rect_stroke(724, -11, 74, 22, C_HOT, lw=1.0, alpha=1.0),
                ))
                b.if_block(R13, CMP_LT, 1.5, lambda: (
                    b.rect_fill(724, -11, 74, 22, C_ACC, 0.22),
                    b.rect_stroke(724, -11, 74, 22, C_ACC, lw=1.0, alpha=1.0),
                ))
                b.text(F0, C_INK, 1, 761, 0, "确认清除")
            b.if_block(R14, CMP_GT, 0.5, _clear_btn)
            b.if_block(R14, CMP_LE, 0.5, _draw_lvl_lbl)
        else:
            _draw_lvl_lbl()

        b.reset_transform()

    def emit_subpage_msg(is_modal: bool, row_sub_name: str):
        """00 消息中心：100% 原生 KTM 赛道全宽卡片 + 实时 EXT_MSG_* / DYN_MSG_*。"""
        b.ext_reg(R3, EXT_MSG_COUNT)
        b.clamp(R3, R3, 0.0, 5.0)
        b.ext_reg(R4, EXT_MSG_SEL)
        b.clamp(R4, R4, 0.0, 4.0)

        b.transform(ox=("reg", R0), alpha_reg=R1)
        b.text(F0, C_DIM, 0, 24, 54, "消息中心")
        b.if_block(R3, CMP_GT, 0.5, lambda: (
            b.fmt_text(F0, C_ACC, FMT_INT, 2, 790, 54, R3),
            b.text(F0, C_ACC, 2, 834, 54, "条通知"),
        ))
        b.if_block(R3, CMP_LE, 0.5, lambda: b.text(F0, C_REGEN, 2, 834, 54, "全部正常"))
        b.rect_fill(24, 68, 810, 1, C_DIV, 1.0)

        def _empty_msg():
            b.rect_fill(24, 80, 810, 260, C_CARD, 1.0)
            b.rect_stroke(24, 80, 810, 260, C_LINE, lw=1.0, alpha=1.0)
            b.rect_fill(24, 80, 810, 2, C_REGEN, 0.9)
            b.arc(427, 168, 28, 0, 360, C_REGEN, lw=2.2, alpha=0.95)
            b.line(415, 169, 424, 178, C_REGEN, lw=3.0, cap=CAP_ROUND, alpha=1.0)
            b.line(424, 178, 441, 159, C_REGEN, lw=3.0, cap=CAP_ROUND, alpha=1.0)
            b.text(F2, C_INK, 1, 427, 226, "系统状态正常")
            b.text(F0, C_DIM, 1, 427, 256, "当前没有车辆告警或手机转发消息")
            b.text(F0, C_REGEN, 1, 427, 284, "SYSTEM ALL CLEAR")

        def _list_msg():
            b.set_imm(R5, 58.0)
            b.set_imm(R6, 66.0)
            b.if_block(R3, CMP_GE, 4.5, lambda: (b.set_imm(R5, 50.0), b.set_imm(R6, 56.0)))
            for i in range(5):
                b.if_block(R3, CMP_GT, float(i) + 0.5, lambda ii=i: (
                    b.set_imm(R10, float(ii)),
                    b.call(row_sub_name),
                ))

        b.if_block(R3, CMP_LE, 0.5, _empty_msg)
        b.if_block(R3, CMP_GT, 0.5, _list_msg)

        b.transform(ox=("reg", R0), alpha_reg=R1)
        if is_modal:
            b.if_block(R3, CMP_GT, 0.5, lambda: b.text(F0, C_DIM, 2, 834, 412, "上下选择  ·  确认 / 右键清除  ·  < 返回"))
            b.if_block(R3, CMP_LE, 0.5, lambda: b.text(F0, C_DIM, 2, 834, 412, "< 返回仪表"))
        else:
            b.text(F0, C_DIM, 2, 834, 412, "按确认键进入消息中心操作")
        b.reset_transform()
        emit_corner(R0, R1)

    def emit_navi_cast_hud():
        """投屏导航视频背景激活时（PROG_MODAL_NAVI & EXT_NAVI_VIDEO_BG >= 0.5）：
        中央 y=38..366 完全透明不遮挡实时地图，只在底部叠放 70px KTM 半透明 HUD 条。"""
        b.eo4(R1, NR_CARD_ANIM)
        b.set_imm(R2, 0.82)
        b.mul(R2, R1, R2)
        b.rect_fill_reg(0, 0, 854, 38, C_BG, R2)
        b.set_imm(R2, 0.84)
        b.mul(R2, R1, R2)
        b.rect_fill_reg(0, 443, 854, 37, C_BG, R2)
        emit_chrome_and_indicators(fixed_page_idx=1)

        # Reload anim after chrome
        b.eo4(R1, NR_CARD_ANIM)
        b.set_imm(R2, 1.0)
        b.sub(R2, R2, R1)
        b.set_imm(R3, 24.0)
        b.mul(R2, R2, R3)  # oy = 24 * (1 - anim)

        b.transform(oy=("reg", R2), alpha_reg=R1)
        b.rect_fill(24, 366, 806, 70, C_BG, 0.88)
        b.rect_stroke(24, 366, 806, 70, C_LINE, lw=1.0, alpha=0.95)
        b.rect_fill(24, 366, 4, 70, C_REGEN, 1.0)
        b.navi_icon(66, 401, 42.0, C_ACC)

        b.ext_reg(R3, EXT_NAVI_ACTIVE)
        b.if_block(R3, CMP_GE, 0.5, lambda: (
            b.host_dyn_text(DYN_NAVI_STEP_DIST, C_INK, 0, 106, 389, 132, 24, heavy=True),
            b.host_dyn_text(DYN_NAVI_ACTION, C_ACC, 0, 244, 389, 112, 18, heavy=True),
            b.host_dyn_text(DYN_NAVI_ROAD, C_SUB, 0, 106, 417, 368, 15),
            b.host_dyn_text(DYN_NAVI_REM_DIST, C_INK, 2, 650, 389, 140, 15, heavy=True),
            b.host_dyn_text(DYN_NAVI_REM_TIME, C_DIM, 2, 650, 417, 140, 13),
        ))
        b.if_block(R3, CMP_LT, 0.5, lambda: (
            b.text(F2, C_INK, 0, 106, 390, "投屏导航全屏运行中"),
            b.text(F0, C_DIM, 0, 106, 417, "地图视频直出  ·  确认退出投屏  ·  < 返回"),
        ))

        b.rect_fill(658, 376, 1, 50, C_DIV, 1.0)
        b.fmt_text(F4, C_INK, FMT_INT, 2, 738, 401, NR_SPEED)
        b.text(F0, C_DIM, 0, 742, 415, "km/h")
        def _cast_g0():
            b.if_block(NR_SHUTTER_CY, CMP_EQ, 1.0, lambda: b.text(F3, C_ACC, 2, 818, 399, "H"))
            b.if_block(NR_SHUTTER_CY, CMP_NE, 1.0, lambda: b.text(F3, C_INK, 2, 818, 399, "P"))
        b.if_block(NR_GEAR_ID, CMP_EQ, 0.0, _cast_g0)
        for gid in range(1, 7):
            b.if_block(NR_GEAR_ID, CMP_EQ, float(gid), lambda gl=GEARS_STR[gid]: b.text(F3, C_ACC, 2, 818, 399, gl))
        b.reset_transform()

    def emit_subpage_navi(is_modal: bool):
        """01 路线导航：100% 原生 KTM 巨型距离大数字 + 矢量转向图标 + 24 段逼近进度条。"""
        b.ext_reg(R3, EXT_NAVI_ACTIVE)
        b.ext_reg(R4, EXT_NAVI_VIDEO_BG)

        b.transform(ox=("reg", R0), alpha_reg=R1)
        b.text(F0, C_DIM, 0, 24, 54, "路线导航")
        b.if_block(R4, CMP_GE, 0.5, lambda: b.text(F0, C_REGEN, 2, 834, 54, "投屏后台运行中"))
        b.if_block(R4, CMP_LT, 0.5, lambda: (
            b.if_block(R3, CMP_GE, 0.5, lambda: b.text(F0, C_ACC, 2, 834, 54, "实时路口指引")),
            b.if_block(R3, CMP_LT, 0.5, lambda: b.text(F0, C_DIM, 2, 834, 54, "等待手机同步")),
        ))
        b.rect_fill(24, 68, 810, 1, C_DIV, 1.0)

        def _cast_browse_card():
            b.rect_fill(24, 80, 246, 256, C_CARD, 1.0)
            b.rect_stroke(24, 80, 246, 256, C_REGEN, lw=1.5, alpha=0.85)
            b.rect_fill(24, 80, 4, 256, C_REGEN, 1.0)
            b.navi_icon(147, 178, 120.0, C_REGEN)
            b.rect_fill(48, 266, 198, 1, C_DIV, 1.0)
            b.text(F1, C_REGEN, 1, 147, 300, "投屏就绪")

            b.text(F0, C_REGEN, 0, 300, 92, "SCREENCAST NAVIGATION")
            b.text(F3, C_INK, 0, 300, 134, "投屏导航后台运行中")
            b.if_block(R3, CMP_GE, 0.5, lambda: (
                b.host_dyn_text(DYN_NAVI_STEP_DIST, C_ACC, 0, 300, 186, 160, 30, heavy=True),
                b.host_dyn_text(DYN_NAVI_ACTION, C_INK, 0, 466, 186, 120, 22, heavy=True),
                b.host_dyn_text(DYN_NAVI_ROAD, C_SUB, 0, 300, 226, 520, 18),
            ))
            b.if_block(R3, CMP_LT, 0.5, lambda: b.text(F1, C_SUB, 0, 300, 190, "全屏投屏地图已在后台保持同步"))
            b.rect_fill(300, 272, 232, 42, C_ACC, 1.0)
            b.text(F2, C_BG, 1, 416, 293, "确认进入全屏投屏")
            b.text(F0, C_DIM, 2, 834, 412, "按确认键切换全屏投屏导航")

        def _navi_idle():
            b.rect_fill(24, 80, 810, 260, C_CARD, 1.0)
            b.rect_stroke(24, 80, 810, 260, C_LINE, lw=1.0, alpha=1.0)
            b.rect_fill(24, 80, 810, 2, C_ACC, 0.85)
            b.rect_stroke(389, 118, 76, 76, C_LINE, lw=1.0, alpha=1.0)
            b.set_imm(R8, 7.0)
            b.navi_icon(427, 156, 52.0, C_DIM, icon_reg=R8)
            b.text(F2, C_INK, 1, 427, 226, "当前未发起导航")
            b.text(F0, C_DIM, 1, 427, 258, "请在手机九号出行 App 发起路线或投屏，自动同步路口指引")
            b.text(F0, C_DIM, 2, 834, 412, "< 返回仪表" if is_modal else "待机监听导航数据")

        def _navi_active():
            # Left maneuver hero card
            b.rect_fill(24, 80, 246, 256, C_CARD, 1.0)
            b.rect_stroke(24, 80, 246, 256, C_LINE, lw=1.0, alpha=1.0)
            b.rect_fill(24, 80, 4, 256, C_ACC, 1.0)
            b.navi_icon(147, 178, 128.0, C_ACC)
            b.rect_fill(48, 266, 198, 1, C_DIV, 1.0)
            b.host_dyn_text(DYN_NAVI_ACTION, C_ACC, 1, 147, 300, 214, 24, heavy=True)

            # Right giant distance (F7 140px Chakra Petch)
            b.text(F0, C_DIM, 0, 300, 82, "前方距离")
            b.ext_reg(R5, EXT_NAVI_STEP_M)
            b.max_(R5, R5, 0.0)

            def _step_km():
                b.set_imm(R6, 0.001)
                b.mul(R6, R5, R6)
                b.fmt_text(F7, C_INK, FMT_1DEC, 0, 300, 134, R6)
                b.if_block(R6, CMP_GE, 99.95, lambda: b.text(F3, C_DIM, 0, 634, 174, "km"))
                b.if_block(R6, CMP_LT, 99.95, lambda: (
                    b.if_block(R6, CMP_GE, 9.95, lambda: b.text(F3, C_DIM, 0, 552, 174, "km")),
                    b.if_block(R6, CMP_LT, 9.95, lambda: b.text(F3, C_DIM, 0, 508, 174, "km")),
                ))

            def _step_m():
                b.fmt_text(F7, C_INK, FMT_INT, 0, 300, 134, R5)
                b.if_block(R5, CMP_GE, 99.5, lambda: b.text(F3, C_DIM, 0, 564, 174, "m"))
                b.if_block(R5, CMP_LT, 99.5, lambda: (
                    b.if_block(R5, CMP_GE, 9.5, lambda: b.text(F3, C_DIM, 0, 480, 174, "m")),
                    b.if_block(R5, CMP_LT, 9.5, lambda: b.text(F3, C_DIM, 0, 396, 174, "m")),
                ))

            b.if_block(R5, CMP_GE, 999.5, _step_km)
            b.if_block(R5, CMP_LT, 999.5, _step_m)

            # Road name
            b.text(F0, C_ACC, 0, 300, 232, "进入")
            b.host_dyn_text(DYN_NAVI_ROAD, C_INK, 0, 338, 230, 496, 28, heavy=True)

            # 24-segment approach progress bar (1 - stepM / 1000)
            b.set_imm(R6, -0.001)
            b.mul(R6, R5, R6)
            b.set_imm(R7, 1.0)
            b.add(R6, R7, R6)
            b.clamp(R6, R6, 0.05, 1.0)
            b.seg_bar(300, 264, 534, 12, R6, C_INK, nsegs=24, off_alpha=0.14, grad_col=C_ACC)

            # Route summary 3 columns
            b.rect_fill(300, 294, 534, 1, C_DIV, 1.0)
            b.text(F0, C_DIM, 0, 300, 312, "剩余里程")
            b.host_dyn_text(DYN_NAVI_REM_DIST, C_INK, 0, 300, 344, 168, 22, heavy=True)

            b.text(F0, C_DIM, 0, 488, 312, "预计用时")
            b.host_dyn_text(DYN_NAVI_REM_TIME, C_INK, 0, 488, 344, 168, 22, heavy=True)

            b.text(F0, C_DIM, 0, 676, 312, "沿途红绿灯")
            b.ext_reg(R7, EXT_NAVI_LIGHTS)
            b.if_block(R7, CMP_GT, 0.5, lambda: (
                b.fmt_text(F3, C_ACC, FMT_INT, 0, 676, 344, R7),
                b.if_block(R7, CMP_GE, 9.5, lambda: b.text(F0, C_DIM, 0, 714, 346, "个")),
                b.if_block(R7, CMP_LT, 9.5, lambda: b.text(F0, C_DIM, 0, 698, 346, "个")),
            ))
            b.if_block(R7, CMP_LE, 0.5, lambda: b.text(F3, C_DIM, 0, 676, 344, "--"))

            b.text(F0, C_DIM, 2, 834, 412, "确认结束路线导航  ·  < 返回" if is_modal else "按确认键控制路线导航")

        if not is_modal:
            b.if_block(R4, CMP_GE, 0.5, _cast_browse_card)
            b.if_block(R4, CMP_LT, 0.5, lambda: (
                b.if_block(R3, CMP_LT, 0.5, _navi_idle),
                b.if_block(R3, CMP_GE, 0.5, _navi_active),
            ))
        else:
            b.if_block(R3, CMP_LT, 0.5, _navi_idle)
            b.if_block(R3, CMP_GE, 0.5, _navi_active)

        b.reset_transform()
        emit_corner(R0, R1)

    def emit_subpage_music():
        b.transform(ox=("reg", R0), alpha_reg=R1)
        b.chamfer_panel(38, 58, 214, 214, C_ACC, C_ACC, chamfer=22.0, fill_alpha=1.0, lw=0, mode=0)
        b.chamfer_panel(40, 60, 210, 210, C_ALBUM_B, C_ALBUM_B, chamfer=21.0, fill_alpha=1.0, lw=0, mode=0)
        b.linear_grad(42, 62, 206, 130, C_ALBUM_T, C_CLEAR, vertical=True, alpha=0.75)

        b.set_imm(R3, 0.35)
        def _dot_play():
            b.sin(R4, NR_TIME_S, 3.0, 0.0)
            b.set_imm(R5, 0.275)
            b.mul(R4, R4, R5)
            b.set_imm(R5, 0.725)
            b.add(R3, R4, R5)
        b.if_block(NR_MUSIC_PLAY, CMP_GE, 0.5, _dot_play)
        b.fill_circle(288, 72, 4, C_ACC, alpha_reg=R3)
        b.if_block(NR_MUSIC_PLAY, CMP_GE, 0.5, lambda: b.text(F0, C_DIM, 0, 302, 72, "正在播放"))
        b.if_block(NR_MUSIC_PLAY, CMP_LT, 0.5, lambda: b.text(F0, C_DIM, 0, 302, 72, "已暂停"))

        # v1.4.0+: HOST_DYN_TEXT honors TRANSFORM + max_w truncation (slides cleanly!)
        b.host_dyn_text(DYN_MUSIC_TITLE, C_INK, 0, 284, 124, 546, 42, heavy=True)
        b.host_dyn_text(DYN_MUSIC_ARTIST, C_SUB, 0, 284, 178, 546, 22)
        b.if_block(NR_BT_CONN, CMP_GE, 0.5, lambda: b.text(F1, C_DIM, 0, 284, 216, "蓝牙音频 · 已连接"))
        b.if_block(NR_BT_CONN, CMP_LT, 0.5, lambda: b.text(F1, C_DIM, 0, 284, 216, "蓝牙未连接"))

        b.ext_reg(R3, EXT_MUSIC_HAS_LYRIC)
        b.if_block(R3, CMP_GE, 0.5, lambda: (
            b.rect_fill(284, 238, 546, 1, C_DIV, 1.0),
            b.host_dyn_text(DYN_MUSIC_LYRIC_CUR, C_ACC2, 0, 284, 260, 546, 15),
        ))

        b.seg_bar(40, 294, 794, 14, NR_MUSIC_RATIO, C_INK, nsegs=40, off_alpha=0.14)
        b.clamp(R3, NR_MUSIC_RATIO, 0.0, 0.999)
        b.set_imm(R4, 40.0)
        b.mul(R3, R3, R4)
        b.floor(R3, R3)
        step = (794.0 - 2.0 * 39.0) / 40.0
        b.set_imm(R4, step + 2.0)
        b.mul(R3, R3, R4)
        b.set_imm(R4, 40.0)
        b.add(R3, R3, R4)
        emit_rect_dyn(b, ("reg", R3), 294.0, step, 14.0, C_ACC, 1.0)
        b.fmt_text(F2, C_INK, FMT_TIME_MS, 0, 40, 326, NR_MUSIC_PROG)
        b.fmt_text(F2, C_DIM, FMT_TIME_MS, 2, 834, 326, NR_MUSIC_DUR)

        nw, nh = spr_size[SPR_NOTE]
        b.if_block(R2, CMP_LE, 0.5, lambda: (
            b.sprite(SPR_NOTE, C_NOTE_DIM, 44.0 + (202.0 - nw) / 2.0, 64.0 + (202.0 - nh) / 2.0),
        ))
        b.reset_transform()
        b.if_block(R2, CMP_GT, 0.5, lambda: (
            b.album_or_stamp(44, 64, 202, 202, SPR_NOTE, C_CLEAR, C_NOTE_DIM),
        ))
        emit_corner(R0, R1)

    def emit_subpage_trip_pwr():
        """Combined 4 行程 · 功率 page (1:1 TrackBig.html tripPage() & index.html)."""
        emit_update_pwr_ceil(R8, R9, R10, R11)
        b.div_safe(R3, NR_POWER_W, R8, 0.0)
        b.clamp(R3, R3, 0.0, 1.0)       # pwV (adaptive!)
        b.set_imm(R9, 0.35)
        b.mul(R9, R8, R9)
        b.max_(R9, R9, 700.0)           # adaptive regen ceiling
        b.set_imm(R10, -1.0)
        b.mul(R4, NR_POWER_W, R10)
        b.div_safe(R4, R4, R9, 0.0)
        b.clamp(R4, R4, 0.0, 1.0)       # regV (adaptive!)
        b.state_load(R5, ST_CACHE_FLP)  # flP
        b.state_load(R6, ST_REGEN_LIN)
        b.smoothstep(R6, R6)            # regen
        b.set_imm(R7, 1.0)              # reveal = 1.0

        # Top row: live power reading + 572px power ruler tape
        b.transform(ox=("reg", R0), alpha_reg=R1)
        b.text(F0, C_DIM, 0, 24, 52, "实时功率")
        b.if_block(R6, CMP_GT, 0.35, lambda: b.fmt_text(F5, C_REGEN, FMT_KW_NUM, 0, 24, 91, NR_POWER_W))
        b.if_block(R6, CMP_LE, 0.35, lambda: b.fmt_text(F5, C_INK, FMT_KW_NUM, 0, 24, 91, NR_POWER_W))
        b.if_block(NR_POWER_W, CMP_LT, -50.0, lambda: b.text(F1, C_DIM, 0, 148, 116, "kW"))
        b.if_block(NR_POWER_W, CMP_GE, 9950.0, lambda: b.text(F1, C_DIM, 0, 164, 116, "kW"))
        b.if_block(NR_POWER_W, CMP_GE, -50.0, lambda: b.if_block(NR_POWER_W, CMP_LT, 9950.0, lambda: b.text(F1, C_DIM, 0, 124, 116, "kW")))
        def _pw_hot():
            b.if_block(R6, CMP_LT, 0.2, lambda: (
                b.mul(R8, R1, R5),
                b.transform(ox=("reg", R0), alpha_reg=R8),
                b.fmt_text(F5, C_HOT, FMT_KW_NUM, 0, 24, 91, NR_POWER_W),
            ))
        b.if_block(R5, CMP_GT, 0.02, _pw_hot)
        b.reset_transform()

        emit_power_tape(262.0, 54.0, 572.0, 60.0, R3, R4, R5, R7, R0, R1, small=True)

        # Middle row: 8s power curve box (24, 144, 810, 118)
        gx, gy, gw, gh = 24.0, 144.0, 810.0, 118.0
        rh = round(gh / 8.0)
        b.transform(ox=("reg", R0), alpha_reg=R1)
        b.rect_fill(gx, gy, gw, gh, C_CARD, 1.0)
        b.rect_stroke(gx, gy, gw, gh, C_LINE, lw=1.0, alpha=1.0)
        b.rect_fill(gx + 1, gy + 1, gw - 2, rh, C_RED_BG, 1.0)
        b.if_block(R5, CMP_GT, 0.02, lambda: b.rect_fill_reg(gx + 1, gy + 1, gw - 2, rh, C_HOT_BG, R5))
        b.if_block(R5, CMP_GT, 0.3, lambda: b.rect_stroke(gx + 1, gy + 1, gw - 2, rh, C_HOT, lw=1.5, alpha=1.0))
        b.if_block(R5, CMP_LE, 0.3, lambda: b.rect_stroke(gx + 1, gy + 1, gw - 2, rh, C_ACC, lw=1.5, alpha=1.0))
        for k in (2, 4, 6):
            b.rect_fill(gx + 2, gy + gh - round(gh * k / 8.0), gw - 4, 1, C_DIV, 1.0)
        b.if_block(R5, CMP_GT, 0.3, lambda: b.text(F0, C_HOT, 0, gx + 10, gy + 9, "满功率区"))
        b.if_block(R5, CMP_LE, 0.3, lambda: b.text(F0, C_ACC, 0, gx + 10, gy + 9, "满功率区"))
        b.text(F0, C_DIM2, 0, gx + 10, gy + gh - 11, "近 8 秒")
        b.fmt_text(F0, C_DIM, FMT_PEAK_KW, 2, gx + gw - 8, gy - 11, NR_PEAK_PWR_W)

        # Bottom row 1: 4 big trip metrics (y=276)
        b.text(F0, C_DIM, 0, 24, 285, "单次里程")
        b.fmt_text(F4, C_INK, FMT_1DEC_KM, 0, 24, 320, NR_TRIP_KM)
        b.text(F0, C_DIM, 0, 230, 285, "骑行时间")
        b.set_imm(R8, 1.0 / 60.0)
        b.mul(R8, NR_TRIP_SEC, R8)
        b.fmt_text(F4, C_INK, FMT_TIME_MS, 0, 230, 320, R8)
        b.text(F0, C_DIM, 0, 436, 285, "平均速度")
        b.fmt_text(F4, C_INK, FMT_KMH_INT, 0, 436, 320, NR_AVG_KMH)
        b.text(F0, C_DIM, 0, 642, 285, "最高速度")
        b.fmt_text(F4, C_INK, FMT_KMH_INT, 0, 642, 320, NR_MAX_KMH)

        # Bottom row 2: 3 secondary metrics (x=300/480/660, y=360, avoiding corner())
        b.text(F0, C_DIM, 0, 300, 369, "电池电量")
        b.fmt_text(F3, C_INK, FMT_PCT_INT, 0, 300, 396, NR_BAT_PCT)
        b.text(F0, C_DIM, 0, 480, 369, "轮胎温度")
        b.fmt_text(F3, C_INK, FMT_DEGC, 0, 480, 396, NR_F_TP_TEMP)
        b.text(F0, C_DIM, 0, 660, 369, "峰值功率")
        b.fmt_text(F3, C_INK, FMT_KW, 0, 660, 396, NR_PEAK_PWR_W)
        b.reset_transform()

        def _curve():
            b.if_block(R5, CMP_GT, 0.3, lambda: b.pwr_curve(gx + 2, gy + 2, gw - 4, gh - 4, C_HOT, C_HOT_FILL, C_DIV))
            b.if_block(R5, CMP_LE, 0.3, lambda: b.pwr_curve(gx + 2, gy + 2, gw - 4, gh - 4, C_ACC, C_ACC_FILL, C_DIV))
        b.if_block(R2, CMP_GT, 0.5, _curve)
        emit_corner(R0, R1)

    def emit_set_row_sub_body():
        """Subroutine body: draw one KTM settings list row (rx=234, rw=586, rowH=62).
        Preserves R0(ox), R1(alpha), R4(focus), R5(edit), R6(curRow), R7(rIdx), R8(ry), R9(baseRow), R10(visN).
        Uses scratch R2, R3, R11, R12, R13, R14, R15."""
        b.transform(ox=("reg", R0), oy=("reg", R8), alpha_reg=R1)

        # R11 = isSel = (focus >= 0.5 && rIdx == curRow)
        b.set_imm(R11, 0.0)
        b.if_block(R4, CMP_GE, 0.5, lambda: b.if_block(R7, CMP_EQ, ("reg", R6), lambda: b.set_imm(R11, 1.0)))
        # R12 = isEdit = isSel * edit
        b.mul(R12, R11, R5)

        b.ext_reg(R13, EXT_SET_ROW_KIND_BASE, R7)
        b.ext_reg(R14, EXT_SET_ROW_VAL_BASE, R7)
        b.ext_reg(R15, EXT_SET_ROW_ANIM_BASE, R7)
        b.clamp(R15, R15, 0.0, 1.0)

        # Row background + edit subtle wash + bottom hairline
        b.if_block(R11, CMP_GT, 0.5, lambda: b.rect_fill(234, 0, 586, 62, C_SURF, 1.0))
        b.if_block(R11, CMP_LE, 0.5, lambda: (
            b.rect_fill(234, 0, 586, 62, C_CARD, 0.72),
            b.rect_fill(234, 64, 586, 1, C_DIV, 0.85),
        ))
        b.if_block(R12, CMP_GT, 0.5, lambda: b.rect_fill(238, 1, 581, 60, C_ACC, 0.14))

        # Left title & description
        b.if_block(R11, CMP_GT, 0.5, lambda: (
            b.host_dyn_text(DYN_SET_ROW_TITLE, C_INK, 0, 252, 22, 356, 17, idx=("reg", R7), heavy=True),
            b.host_dyn_text(DYN_SET_ROW_DESC, C_SUB, 0, 252, 45, 372, 12, idx=("reg", R7)),
        ))
        b.if_block(R11, CMP_LE, 0.5, lambda: (
            b.host_dyn_text(DYN_SET_ROW_TITLE, C_SUB, 0, 252, 22, 356, 17, idx=("reg", R7)),
            b.host_dyn_text(DYN_SET_ROW_DESC, C_DIM, 0, 252, 45, 372, 12, idx=("reg", R7)),
        ))

        # Right control (ctlR = 804, cy = 31)
        def _ctl_toggle():
            b.if_block(R14, CMP_GE, 0.5, lambda: b.text(F0, C_ACC, 2, 726, 31, "开启"))
            b.if_block(R14, CMP_LT, 0.5, lambda: b.text(F0, C_DIM, 2, 726, 31, "关闭"))
            b.rect_fill(738, 19, 66, 24, C_OFF, 1.0)
            def _tog_fill():
                b.set_imm(R2, 66.0)
                b.mul(R2, R15, R2)
                emit_rect_dyn(b, 738.0, 19.0, ("reg", R2), 24.0, C_ACC, 0.28)
            b.if_block(R15, CMP_GT, 0.02, _tog_fill)
            b.if_block(R14, CMP_GE, 0.5, lambda: b.rect_stroke(738, 19, 66, 24, C_ACC, lw=1.0, alpha=1.0))
            b.if_block(R14, CMP_LT, 0.5, lambda: b.rect_stroke(738, 19, 66, 24, C_LINE, lw=1.0, alpha=1.0))
            b.set_imm(R2, 32.0)
            b.mul(R2, R15, R2)
            b.set_imm(R3, 741.0)
            b.add(R2, R2, R3)
            b.if_block(R14, CMP_GE, 0.5, lambda: emit_rect_dyn(b, ("reg", R2), 22.0, 28.0, 18.0, C_ACC, 1.0))
            b.if_block(R14, CMP_LT, 0.5, lambda: emit_rect_dyn(b, ("reg", R2), 22.0, 28.0, 18.0, C_DIM2, 1.0))

        def _ctl_seg_clean():
            b.if_block(R12, CMP_GT, 0.5, lambda: (
                b.rect_fill(636, 12, 168, 28, C_ACC, 1.0),
                b.rect_stroke(636, 12, 168, 28, C_ACC2, lw=1.0, alpha=1.0),
                b.text(F1, C_BG, 0, 646, 26, "‹"),
                b.text(F1, C_BG, 2, 794, 26, "›"),
                b.host_dyn_text(DYN_SET_ROW_VAL, C_BG, 1, 720, 26, 132, 15, idx=("reg", R7), heavy=True),
            ))
            def _seg_ne():
                b.if_block(R11, CMP_GT, 0.5, lambda: (
                    b.rect_fill(636, 12, 168, 28, C_CARD, 1.0),
                    b.rect_stroke(636, 12, 168, 28, C_ACC, lw=1.0, alpha=1.0),
                    b.host_dyn_text(DYN_SET_ROW_VAL, C_INK, 1, 720, 26, 132, 15, idx=("reg", R7), heavy=True),
                ))
                b.if_block(R11, CMP_LE, 0.5, lambda: (
                    b.rect_fill(636, 12, 168, 28, C_BG, 1.0),
                    b.rect_stroke(636, 12, 168, 28, C_LINE, lw=1.0, alpha=1.0),
                    b.host_dyn_text(DYN_SET_ROW_VAL, C_INK, 1, 720, 26, 132, 15, idx=("reg", R7)),
                ))
            b.if_block(R12, CMP_LE, 0.5, _seg_ne)

            b.ext_reg(R2, EXT_SET_ROW_NOPT_BASE, R7)
            b.clamp(R2, R2, 1.0, 5.0)
            b.set_imm(R3, -4.0)
            b.mul(R3, R2, R3)
            b.set_imm(R15, 172.0)
            b.add(R3, R3, R15)
            b.div_safe(R3, R3, R2, 32.0)  # R3 = segW
            for si in range(5):
                def _tick(idx_s=si):
                    # R15 = 636.0 + idx_s * R3 + idx_s * 4.0
                    b.set_imm(R15, float(idx_s))
                    b.mul(R15, R3, R15)
                    b.set_imm(R13, 636.0 + idx_s * 4.0)
                    b.add(R15, R15, R13)
                    b.if_block(R14, CMP_EQ, float(idx_s), lambda: (
                        b.if_block(R12, CMP_GT, 0.5, lambda: emit_rect_dyn(b, ("reg", R15), 48.0, ("reg", R3), 4.0, C_ACC2, 1.0)),
                        b.if_block(R12, CMP_LE, 0.5, lambda: emit_rect_dyn(b, ("reg", R15), 48.0, ("reg", R3), 4.0, C_ACC, 1.0)),
                    ))
                    b.if_block(R14, CMP_NE, float(idx_s), lambda: emit_rect_dyn(b, ("reg", R15), 48.0, ("reg", R3), 4.0, C_TRACK, 1.0))
                b.if_block(R2, CMP_GT, float(si) + 0.5, _tick)
            b.set_imm(R13, 1.0)  # restore R13=kind=1 so subsequent kind checks stay accurate!

        def _ctl_stepper():
            b.if_block(R12, CMP_GT, 0.5, lambda: (
                b.rect_fill(628, 16, 176, 30, C_ACC, 1.0),
                b.rect_stroke(628, 16, 176, 30, C_ACC2, lw=1.0, alpha=1.0),
                b.text(F1, C_BG, 0, 638, 31, "‹"),
                b.text(F1, C_BG, 2, 794, 31, "›"),
                b.host_dyn_text(DYN_SET_ROW_VAL, C_BG, 1, 716, 31, 132, 15, idx=("reg", R7), heavy=True),
            ))
            def _stp_ne():
                b.if_block(R11, CMP_GT, 0.5, lambda: (
                    b.rect_fill(628, 16, 176, 30, C_CARD, 1.0),
                    b.rect_stroke(628, 16, 176, 30, C_ACC, lw=1.0, alpha=1.0),
                    b.text(F1, C_ACC, 0, 638, 31, "‹"),
                    b.text(F1, C_ACC, 2, 794, 31, "›"),
                    b.host_dyn_text(DYN_SET_ROW_VAL, C_INK, 1, 716, 31, 132, 15, idx=("reg", R7), heavy=True),
                ))
                b.if_block(R11, CMP_LE, 0.5, lambda: (
                    b.rect_fill(628, 16, 176, 30, C_BG, 1.0),
                    b.rect_stroke(628, 16, 176, 30, C_LINE, lw=1.0, alpha=1.0),
                    b.text(F1, C_DIM2, 0, 638, 31, "‹"),
                    b.text(F1, C_DIM2, 2, 794, 31, "›"),
                    b.host_dyn_text(DYN_SET_ROW_VAL, C_INK, 1, 716, 31, 132, 15, idx=("reg", R7)),
                ))
            b.if_block(R12, CMP_LE, 0.5, _stp_ne)

        def _ctl_action():
            b.if_block(R11, CMP_GT, 0.5, lambda: (
                b.host_dyn_text(DYN_SET_ROW_VAL, C_ACC, 2, 788, 31, 164, 15, idx=("reg", R7), heavy=True),
                b.text(F2, C_ACC, 2, 804, 30, "›"),
            ))
            b.if_block(R11, CMP_LE, 0.5, lambda: (
                b.host_dyn_text(DYN_SET_ROW_VAL, C_INK, 2, 788, 31, 164, 15, idx=("reg", R7)),
                b.text(F2, C_DIM, 2, 804, 30, "›"),
            ))

        b.if_block(R13, CMP_EQ, 0.0, _ctl_toggle)
        b.if_block(R13, CMP_EQ, 1.0, _ctl_seg_clean)
        b.if_block(R13, CMP_EQ, 2.0, _ctl_stepper)
        b.if_block(R13, CMP_GE, 2.5, _ctl_action)

        b.reset_transform()

    def emit_subpage_set(is_modal: bool, row_sub_name: str):
        """05 系统设置：100% 原生 KTM 赛道 4 分类 + 设备/投屏诊断 + 5 行滑动设置列表。"""
        b.ext_reg(R3, EXT_SET_CAT)
        b.clamp(R3, R3, 0.0, 3.0)
        b.ext_reg(R4, EXT_SET_FOCUS)
        b.ext_reg(R5, EXT_SET_EDIT)

        b.transform(ox=("reg", R0), alpha_reg=R1)

        # Header + contextual key hint
        b.text(F0, C_DIM, 0, 24, 54, "系统设置")
        b.text(F0, C_DIM2, 0, 86, 54, "/")
        b.host_dyn_text(DYN_SET_CAT_TITLE, C_INK, 0, 98, 54, 120, 13, idx=("reg", R3), heavy=True)
        if not is_modal:
            b.text(F0, C_ACC, 2, 834, 54, "按确认键进入设置操作")
        else:
            b.if_block(R3, CMP_EQ, 2.0, lambda: b.text(F0, C_DIM, 2, 834, 54, "上下切换分类  ·  < 返回仪表"))
            def _hint_not_info():
                b.if_block(R4, CMP_LT, 0.5, lambda: b.text(F0, C_DIM, 2, 834, 54, "上下切换分类  ·  右键 / 确认进入  ·  < 返回"))
                b.if_block(R4, CMP_GE, 0.5, lambda: (
                    b.if_block(R5, CMP_GE, 0.5, lambda: b.text(F0, C_ACC, 2, 834, 54, "左右 / 上下更改选项  ·  确认保存")),
                    b.if_block(R5, CMP_LT, 0.5, lambda: b.text(F0, C_DIM, 2, 834, 54, "上下选择设置项  ·  确认更改  ·  < 返回分类")),
                ))
            b.if_block(R3, CMP_NE, 2.0, _hint_not_info)
        b.rect_fill(24, 68, 810, 1, C_DIV, 1.0)

        # Left 4-category rail (y=78..330, cleanly above corner() y=362)
        for c_idx in range(4):
            cy = 78.0 + c_idx * 64.0
            def _cat_act(ci=c_idx, y=cy):
                b.rect_fill(24, y, 182, 54, C_SURF, 1.0)
                b.if_block(R4, CMP_GE, 0.5, lambda: b.text(F0, C_DIM, 0, 38, y + 17, SET_CAT_NUMS[ci]))
                b.if_block(R4, CMP_LT, 0.5, lambda: b.text(F0, C_ACC, 0, 38, y + 17, SET_CAT_NUMS[ci]))
                b.host_dyn_text(DYN_SET_CAT_TITLE, C_INK, 0, 38, y + 37, 142, 16, idx=ci, heavy=True)
                if is_modal and ci != 2:
                    b.if_block(R4, CMP_LT, 0.5, lambda: b.text(F2, C_ACC, 2, 194, y + 27, "›"))
            def _cat_inact(ci=c_idx, y=cy):
                b.rect_fill(24, y, 182, 54, C_BG, 1.0)
                b.rect_fill(34, y + 58, 162, 1, C_DIV, 0.85)
                b.text(F0, C_DIM2, 0, 38, y + 17, SET_CAT_NUMS[ci])
                b.host_dyn_text(DYN_SET_CAT_TITLE, C_DIM, 0, 38, y + 37, 142, 16, idx=ci)
            b.if_block(R3, CMP_EQ, float(c_idx), _cat_act)
            b.if_block(R3, CMP_NE, float(c_idx), _cat_inact)

        # Left category smooth sliding focus box (EXT_SET_NAV_ANIM)
        b.ext_reg(R6, EXT_SET_NAV_ANIM)
        b.clamp(R6, R6, 0.0, 3.0)
        b.set_imm(R7, 64.0)
        b.mul(R6, R6, R7)
        b.set_imm(R7, 78.0)
        b.add(R6, R6, R7)
        b.transform(ox=("reg", R0), oy=("reg", R6), alpha_reg=R1)
        b.if_block(R4, CMP_GE, 0.5, lambda: (
            b.rect_stroke(24, 0, 182, 54, C_LINE, lw=1.0, alpha=1.0),
            b.rect_fill(24, 0, 4, 54, C_DIM, 1.0),
        ))
        b.if_block(R4, CMP_LT, 0.5, lambda: (
            b.rect_stroke(24, 0, 182, 54, C_ACC, lw=1.5, alpha=1.0),
            b.rect_fill(24, 0, 4, 54, C_ACC, 1.0),
        ))

        b.transform(ox=("reg", R0), alpha_reg=R1)
        b.rect_fill(220, 78, 1, 256, C_DIV, 1.0)

        # Right pane: cat == 2 (Device & Cast Diagnostics) vs cat == 0/1/3 (5-row sliding list)
        def _cat_info():
            # Card 1: FW Version + SN
            b.rect_fill(234, 78, 292, 154, C_CARD, 1.0)
            b.rect_stroke(234, 78, 292, 154, C_LINE, lw=1.0, alpha=1.0)
            b.rect_fill(234, 78, 3, 154, C_ACC, 1.0)
            b.text(F0, C_DIM, 0, 250, 98, "固件版本")
            b.host_dyn_text(DYN_SYS_FW_VER, C_INK, 0, 250, 128, 262, 17, heavy=True)
            b.rect_fill(250, 152, 260, 1, C_DIV, 1.0)
            b.text(F0, C_DIM, 0, 250, 170, "车架号 SN")
            b.host_dyn_text(DYN_SYS_SN, C_ACC, 0, 250, 200, 262, 18, heavy=True)

            # Card 2: Render Perf + TCS/ABS
            b.rect_fill(540, 78, 294, 154, C_CARD, 1.0)
            b.rect_stroke(540, 78, 294, 154, C_LINE, lw=1.0, alpha=1.0)
            b.rect_fill(540, 78, 3, 154, C_REGEN, 1.0)
            b.text(F0, C_DIM, 0, 556, 98, "渲染性能")
            b.host_dyn_text(DYN_SYS_SUMMARY, C_INK, 0, 556, 126, 264, 18, sub_idx=2, heavy=True)
            b.ext_reg(R6, EXT_SYS_ZERO_RAM)
            b.if_block(R6, CMP_GE, 0.5, lambda: b.host_dyn_text(DYN_SYS_SUMMARY, C_REGEN, 0, 556, 150, 264, 13, sub_idx=0))
            b.if_block(R6, CMP_LT, 0.5, lambda: b.host_dyn_text(DYN_SYS_SUMMARY, C_DIM, 0, 556, 150, 264, 13, sub_idx=0))
            b.rect_fill(556, 168, 262, 1, C_DIV, 1.0)
            b.text(F0, C_DIM, 0, 556, 184, "实车电控")
            b.host_dyn_text(DYN_SYS_SUMMARY, C_SUB, 0, 556, 210, 264, 15, sub_idx=1, heavy=True)

            # Card 3: Wireless Cast Diagnostics
            b.rect_fill(234, 246, 600, 174, C_CARD, 1.0)
            b.rect_stroke(234, 246, 600, 174, C_LINE, lw=1.0, alpha=1.0)
            b.ext_reg(R6, EXT_CAST_ERR)
            b.ext_reg(R7, EXT_CAST_PHASE)
            b.if_block(R6, CMP_GT, 0.5, lambda: (
                b.rect_fill(234, 246, 3, 174, C_HOT, 1.0),
                b.host_dyn_text(DYN_CAST_STATUS, C_HOT, 2, 818, 268, 360, 16, heavy=True),
            ))
            b.if_block(R6, CMP_LE, 0.5, lambda: (
                b.if_block(R7, CMP_GE, 3.5, lambda: (
                    b.rect_fill(234, 246, 3, 174, C_REGEN, 1.0),
                    b.host_dyn_text(DYN_CAST_STATUS, C_REGEN, 2, 818, 268, 360, 16, heavy=True),
                )),
                b.if_block(R7, CMP_LT, 3.5, lambda: (
                    b.rect_fill(234, 246, 3, 174, C_ACC, 1.0),
                    b.host_dyn_text(DYN_CAST_STATUS, C_ACC, 2, 818, 268, 360, 16, heavy=True),
                )),
            ))
            b.text(F0, C_DIM, 0, 252, 268, "无线投屏诊断")
            b.rect_fill(252, 288, 566, 1, C_DIV, 1.0)
            b.host_dyn_text(DYN_CAST_DETAIL, C_INK, 0, 252, 318, 566, 15, sub_idx=0)
            b.if_block(R7, CMP_GE, 0.5, lambda: (
                b.host_dyn_text(DYN_CAST_DETAIL, C_SUB, 0, 252, 348, 566, 14, sub_idx=1),
                b.host_dyn_text(DYN_CAST_DETAIL, C_ACC, 0, 252, 378, 566, 14, sub_idx=2, heavy=True),
            ))
            b.text(F0, C_DIM2, 2, 818, 402, "只读实时遥测")

        def _cat_list():
            b.ext_reg(R6, EXT_SET_ROW)
            b.ext_reg(R9, EXT_SET_CAT_FIRST)
            b.ext_reg(R10, EXT_SET_CAT_COUNT)
            b.ext_reg(R7, EXT_SET_ROW_IN_CAT)

            # winStart = clamp(rowInCat - 2, 0, max(0, cnt - 5)) -> R8
            b.set_imm(R11, 5.0)
            b.sub(R11, R10, R11)
            b.max_(R11, R11, 0.0)          # maxWin = max(0, cnt - 5)
            b.set_imm(R12, 2.0)
            b.sub(R8, R7, R12)             # rowInCat - 2
            b.max_(R8, R8, 0.0)
            b.min_(R8, R8, ("reg", R11))   # winStart

            # visN = min(5, max(0, cnt - winStart)) -> R10
            b.sub(R10, R10, R8)
            b.clamp(R10, R10, 0.0, 5.0)
            # baseRow = first + winStart -> R9
            b.add(R9, R9, R8)

            # Draw up to 5 visible rows via subroutine (preserving R0,R1,R4,R5,R6,R9,R10)
            for vi in range(5):
                b.if_block(R10, CMP_GT, float(vi) + 0.5, lambda v=vi: (
                    b.set_imm(R7, float(v)),
                    b.add(R7, R9, R7),
                    b.set_imm(R8, 78.0 + v * 68.0),
                    b.call(row_sub_name),
                ))

            # Smooth sliding focus frame on right pane (EXT_SET_FOCUS_ANIM + EXT_SET_ROW_ANIM)
            b.ext_reg(R11, EXT_SET_FOCUS_ANIM)
            def _right_focus_box():
                b.ext_reg(R12, EXT_SET_ROW_ANIM)
                b.ext_reg(R13, EXT_SET_CAT_FIRST)
                b.sub(R13, R9, R13)        # winStart = baseRow - first
                b.sub(R12, R12, R13)       # visRowF = rowAnim - winStart
                b.set_imm(R13, 1.0)
                b.sub(R13, R10, R13)
                b.max_(R13, R13, 0.0)      # visN - 1
                b.max_(R12, R12, 0.0)
                b.min_(R12, R12, ("reg", R13))
                b.set_imm(R13, 68.0)
                b.mul(R12, R12, R13)
                b.set_imm(R13, 78.0)
                b.add(R12, R12, R13)       # fy = 78 + visRowF * 68
                b.mul(R13, R1, R11)        # combined alpha
                b.transform(ox=("reg", R0), oy=("reg", R12), alpha_reg=R13)
                b.if_block(R5, CMP_GE, 0.5, lambda: (
                    b.rect_stroke(234, 0, 586, 62, C_ACC2, lw=1.5, alpha=1.0),
                    b.rect_fill(234, 0, 4, 62, C_ACC2, 1.0),
                ))
                b.if_block(R5, CMP_LT, 0.5, lambda: (
                    b.rect_stroke(234, 0, 586, 62, C_ACC, lw=1.5, alpha=1.0),
                    b.rect_fill(234, 0, 4, 62, C_ACC, 1.0),
                ))
            b.if_block(R10, CMP_GT, 0.5, lambda: b.if_block(R11, CMP_GT, 0.01, _right_focus_box))

            # Right thin scrollbar when cnt > 5
            b.ext_reg(R7, EXT_SET_CAT_COUNT)
            def _scrollbar():
                b.transform(ox=("reg", R0), alpha_reg=R1)
                sbh = 334.0
                b.rect_fill(829, 78, 3, sbh, C_LINE, 0.65)
                b.set_imm(R11, sbh * 5.0)
                b.div_safe(R11, R11, R7, 160.0)
                b.max_(R11, R11, 42.0)     # th
                b.set_imm(R12, sbh)
                b.sub(R12, R12, R11)       # sbh - th
                b.ext_reg(R13, EXT_SET_SCROLL_RATIO)
                b.clamp(R13, R13, 0.0, 1.0)
                b.mul(R12, R12, R13)
                b.set_imm(R13, 78.0)
                b.add(R12, R12, R13)       # ty
                emit_rect_dyn(b, 829.0, ("reg", R12), 3.0, ("reg", R11), C_ACC, 1.0)
            b.if_block(R7, CMP_GT, 5.5, _scrollbar)

        b.if_block(R3, CMP_EQ, 2.0, _cat_info)
        b.ext_reg(R3, EXT_SET_CAT)
        b.clamp(R3, R3, 0.0, 3.0)
        b.if_block(R3, CMP_NE, 2.0, _cat_list)

        b.reset_transform()
        emit_corner(R0, R1)

    # ========================================================================
    # PROGRAM 0: PROG_BOOT (<= 2.80s, exact 3-act TrackBig sweep -> pure black park)
    # ========================================================================
    b.begin_prog(PROG_BOOT)
    b.clear(C_BG)

    emit_bo(b, NR_BOOT_TIME, 0.0, 0.60, R0, R15)
    b.set_imm(R1, 427.0)
    b.mul(R2, R1, R0)
    b.sub(R3, R1, R2)
    b.add(R4, R2, R2)
    emit_rect_dyn(b, ("reg", R3), 36.0, ("reg", R4), 2.0, C_CLINE, 1.0)
    emit_rect_dyn(b, ("reg", R3), 443.0, ("reg", R4), 1.0, C_CLINE, 1.0)

    emit_bo(b, NR_BOOT_TIME, 0.08, 0.52, R0, R15)
    emit_bo(b, NR_BOOT_TIME, 1.95, 0.55, R1, R15)
    b.set_imm(R3, 1.0)
    b.set_imm(R4, 0.0)
    emit_top_chrome(R3, R4, R4, R0, R1)
    emit_bo(b, NR_BOOT_TIME, 0.50, 0.55, R0, R15)
    emit_bottom_chrome(R0, fixed_page_idx=2)

    # Sweep 0 -> 1 -> 0
    b.set_imm(R0, 0.0)
    b.if_block(NR_BOOT_TIME, CMP_GE, 0.85, lambda: b.if_block(NR_BOOT_TIME, CMP_LT, 1.50, lambda: emit_bo(b, NR_BOOT_TIME, 0.85, 0.65, R0, R15)))
    b.if_block(NR_BOOT_TIME, CMP_GE, 1.50, lambda: b.if_block(NR_BOOT_TIME, CMP_LT, 1.65, lambda: b.set_imm(R0, 1.0)))
    def _sw_dn():
        emit_bo(b, NR_BOOT_TIME, 1.65, 0.72, R0, R15)
        b.set_imm(R15, 1.0)
        b.sub(R0, R15, R0)
    b.if_block(NR_BOOT_TIME, CMP_GE, 1.65, _sw_dn)

    emit_bo(b, NR_BOOT_TIME, 1.70, 0.65, R1, R15)
    b.set_imm(R15, 1.0)
    b.sub(R1, R15, R1)
    b.set_imm(R15, 180.0)
    b.mul(R1, R1, R15)
    b.clip_rect(24, 41, 150, 180)
    sw_p, sh_p = spr_size[SPR_GEARS[0]]
    b.transform(oy=("reg", R1))
    b.sprite(SPR_GEARS[0], C_INK, 24.0 + (150.0 - sw_p) / 2.0, 41.0 + (180.0 - sh_p) / 2.0)
    b.reset_transform()
    b.unclip_rect()

    emit_bo(b, NR_BOOT_TIME, 1.35, 0.55, R1, R15)
    b.set_imm(R2, 0.0)
    b.set_imm(R3, 1.0)
    emit_gear_ladder(184.0, 64.0, R2, R2, R3, R3, R2, R1)

    emit_bo(b, NR_BOOT_TIME, 1.05, 0.52, R1, R15)
    b.set_imm(R15, 1.0)
    b.sub(R1, R15, R1)
    b.set_imm(R15, 184.0)
    b.mul(R1, R1, R15)
    b.set_imm(R2, MAX_SPD_KMH)
    b.mul(R2, R0, R2)
    b.set_imm(R3, 1.0)
    b.clip_rect(460, 40, 384, 186)
    emit_slashed_speed(654.0, SPEED_CY, R2, R3, oy_reg=R1)
    b.unclip_rect()

    emit_bo(b, NR_BOOT_TIME, 1.35, 0.52, R1, R15)
    b.set_imm(R15, 360.0)
    b.mul(R2, R1, R15)
    emit_rect_dyn(b, 474.0, 232.0, ("reg", R2), 3.0, C_TRACK, 1.0)
    b.min_(R3, R1, ("reg", R0))
    b.mul(R3, R3, R15)
    emit_rect_dyn(b, 474.0, 232.0, ("reg", R3), 3.0, C_INK, 1.0)
    b.transform(alpha_reg=R1)
    b.text(F0, C_DIM, 2, 450, 219, "km/h")
    b.reset_transform()

    b.set_imm(R8, DEFAULT_PWR_W)
    b.max_(R8, R8, ("reg", NR_PEAK_PWR_W))
    b.clamp(R8, R8, DEFAULT_PWR_W, 100000.0)
    b.state_store(ST_PWR_CEIL, R8)
    emit_bo(b, NR_BOOT_TIME, 0.18, 0.70, R1, R15)
    emit_bo(b, NR_BOOT_TIME, 0.18, 0.44, R2, R15)
    b.set_imm(R3, 0.0)
    emit_power_tape(20.0, 252.0, 814.0, 76.0, R0, R3, R3, R1, R3, R2, small=False)

    emit_bo(b, NR_BOOT_TIME, 0.30, 0.52, R1, R15)
    b.set_imm(R15, 1.0)
    b.sub(R2, R15, R1)
    b.set_imm(R15, 8.0)
    b.mul(R2, R2, R15)
    b.state_load(R3, ST_PWR_CEIL)
    b.mul(R3, R0, R3)
    b.transform(oy=("reg", R2), alpha_reg=R1)
    b.text(F0, C_DIM, 0, 24, 350, "实时功率")
    b.fmt_text(F5, C_INK, FMT_KW_NUM, 0, 24, 389, R3)
    b.if_block(R3, CMP_GE, 9950.0, lambda: b.text(F1, C_DIM, 0, 164, 414, "kW"))
    b.if_block(R3, CMP_LT, 9950.0, lambda: b.text(F1, C_DIM, 0, 124, 414, "kW"))
    b.reset_transform()

    emit_bo(b, NR_BOOT_TIME, 0.38, 0.52, R1, R15)
    b.set_imm(R15, 1.0)
    b.sub(R2, R15, R1)
    b.set_imm(R15, 8.0)
    b.mul(R2, R2, R15)
    emit_bat_reading(330.0, 344.0, C_INK, dy_reg=R2, opa_reg=R1)
    b.end_prog()

    # ========================================================================
    # PROGRAM 1: PROG_COCKPIT (State Engine + Pure TrackBig Home + Chrome)
    # ========================================================================
    b.begin_prog(PROG_COCKPIT)

    # ---- Step 1: First-frame init ----
    b.state_load(R0, ST_INIT)
    def _first_init():
        b.state_store(ST_PREV_GEAR, NR_GEAR_ID)
        b.state_store(ST_G_FROM, NR_GEAR_ID)
        b.state_store(ST_G_TO, NR_GEAR_ID)
        b.set_imm(R1, 0.0)
        b.state_store(ST_SHIFT_EL, R1)
        b.state_store(ST_PREV_READY, NR_READY)
        b.set_imm(R1, 1.0)
        b.if_block(NR_READY, CMP_GE, 0.5, lambda: b.set_imm(R1, 0.0))
        b.state_store(ST_PARK_FROM, R1)
        b.state_store(ST_PARK_TGT, R1)
        b.set_imm(R2, 0.60)
        b.state_store(ST_PARK_EL, R2)
        b.state_store(ST_PREV_CHG, NR_CHARGING)
        b.set_imm(R1, 0.0)
        b.state_store(ST_PREV_FULL, R1)
        b.state_store(ST_FULL_FROM, R1)
        b.state_store(ST_FULL_TGT, R1)
        b.set_imm(R2, 0.45)
        b.state_store(ST_FULL_EL, R2)
        b.state_store(ST_PREV_CUR, NR_DOCK_CURSOR)
        b.set_imm(R1, PAGE_HOME)
        b.state_store(ST_PAGE, R1)
        b.state_store(ST_PAGE_FROM, R1)
        b.set_imm(R1, 0.0)
        b.state_store(ST_PAGE_EL, R1)
        b.state_store(ST_PREV_MODAL, R1)
        b.set_imm(R1, 1.0)
        b.state_store(ST_PAGE_DIR, R1)
        b.set_imm(R1, 0.0)
        b.state_store(ST_PREV_TURN, R1)
        b.set_imm(R1, 1.0)
        b.state_store(ST_INIT, R1)
    b.if_block(R0, CMP_LT, 0.5, _first_init)

    # ---- Step 2: Update State Engine ----
    # 2a. Gear edge + 0.60s ONESHOT
    b.clamp(R0, NR_GEAR_ID, 0.0, 6.0)
    b.state_load(R1, ST_PREV_GEAR)
    b.set_imm(R2, 0.0)
    def _on_gear():
        b.state_store(ST_G_FROM, R1)
        b.state_store(ST_G_TO, R0)
        b.state_store(ST_PREV_GEAR, R0)
        b.set_imm(R2, 1.0)
    b.if_block(R0, CMP_NE, ("reg", R1), _on_gear)
    emit_oneshot(b, ST_SHIFT_EL, 0.60, R2, R3, R4, R5)

    # 2b. Ready edge + Park TOGGLE (0.60s)
    b.set_imm(R0, 0.0)
    b.if_block(NR_READY, CMP_GE, 0.5, lambda: b.set_imm(R0, 1.0))  # readyBool
    b.state_load(R1, ST_PREV_READY)
    b.set_imm(R2, 0.0)  # readyRise
    def _r_chg():
        b.state_store(ST_PREV_READY, R0)
        b.if_block(R0, CMP_GT, 0.5, lambda: b.set_imm(R2, 1.0))
    b.if_block(R0, CMP_NE, ("reg", R1), _r_chg)
    b.set_imm(R3, 1.0)
    b.sub(R3, R3, R0)   # parkTgt
    emit_toggle(b, ST_PARK_FROM, ST_PARK_EL, ST_PARK_TGT, R3, 0.60, 0.60, R1, R8, R9, R10, R11)
    b.state_store(ST_CACHE_PARK, R1)

    # 2c. Charging edge + FOLLOW, Regen FOLLOW
    b.set_imm(R3, 0.0)
    b.if_block(NR_CHARGING, CMP_GE, 0.5, lambda: b.set_imm(R3, 1.0))
    b.state_load(R4, ST_PREV_CHG)
    b.set_imm(R5, 0.0)  # chgRise
    def _c_chg():
        b.state_store(ST_PREV_CHG, R3)
        b.if_block(R3, CMP_GT, 0.5, lambda: b.set_imm(R5, 1.0))
    b.if_block(R3, CMP_NE, ("reg", R4), _c_chg)
    b.approach(ST_CHG_LIN, R3, R4, 1.0 / 0.24, 1.0 / 0.21)

    b.set_imm(R3, 0.0)
    b.if_block(NR_READY, CMP_GE, 0.5, lambda: b.if_block(NR_POWER_W, CMP_LT, -60.0, lambda: b.set_imm(R3, 1.0)))
    b.approach(ST_REGEN_LIN, R3, R6, 1.0 / 0.13, 1.0 / 0.18)

    # 2d. 6-Page horizontal state machine (exact TrackBig.html order: 2 = HOME)
    # Detect modalFall (NR_CARD_ANIM 1->0) in R1
    b.set_imm(R0, 0.0)
    b.if_block(NR_CARD_ANIM, CMP_GT, 0.01, lambda: b.set_imm(R0, 1.0))  # modalOpen
    b.state_load(R4, ST_PREV_MODAL)
    b.set_imm(R1, 0.0)  # modalFall
    def _m_chg():
        b.state_store(ST_PREV_MODAL, R0)
        b.if_block(R0, CMP_LT, 0.5, lambda: b.set_imm(R1, 1.0))
    b.if_block(R0, CMP_NE, ("reg", R4), _m_chg)

    b.clamp(R7, NR_DOCK_CURSOR, 0.0, 5.0)
    b.state_load(R8, ST_PREV_CUR)
    b.set_imm(R9, 0.0)  # curEdge
    def _cur_chg():
        b.state_store(ST_PREV_CUR, R7)
        b.set_imm(R9, 1.0)
    b.if_block(R7, CMP_NE, ("reg", R8), _cur_chg)

    b.state_load(R10, ST_PAGE)
    b.mov(R11, R10)     # R11 = desired target page
    # Normal wheel scroll switches across all 6 pages (0..5, 2 = HOME);
    # unlock (ready 0->1), charger plug-in (chg 0->1), and modal close return to HOME (2)
    b.if_block(R9, CMP_GT, 0.5, lambda: b.mov(R11, R7))
    b.if_block(R1, CMP_GT, 0.5, lambda: b.set_imm(R11, PAGE_HOME))
    b.if_block(R2, CMP_GT, 0.5, lambda: b.set_imm(R11, PAGE_HOME))
    b.if_block(R5, CMP_GT, 0.5, lambda: b.set_imm(R11, PAGE_HOME))

    b.set_imm(R12, 0.0)  # pageTrig
    def _go_page():
        # fw = mod(target - page + 6, 6); dir = 1 if fw <= 3 else -1
        b.sub(R15, R11, R10)
        b.set_imm(R8, 6.0)
        b.add(R15, R15, R8)
        b.mod(R15, R15, 6.0)
        b.set_imm(R8, -1.0)
        b.if_block(R15, CMP_LE, 3.0, lambda: b.set_imm(R8, 1.0))
        b.state_store(ST_PAGE_FROM, R10)
        b.state_store(ST_PAGE, R11)
        b.state_store(ST_PAGE_DIR, R8)
        b.set_imm(R12, 1.0)
    b.if_block(R11, CMP_NE, ("reg", R10), _go_page)
    emit_oneshot(b, ST_PAGE_EL, 0.50, R12, R13, R14, R15)

    # 2e. Adaptive power ceiling (default 2000 W, ratchets monotonically to ride peak) + Nitro TOGGLE
    emit_update_pwr_ceil(R8, R9, R10, R11)
    b.set_imm(R0, 0.0)
    def _chk_full():
        b.if_block(NR_NITRO_ACT, CMP_GE, 0.5, lambda: b.set_imm(R0, 1.0))
    b.if_block(NR_READY, CMP_GE, 0.5, _chk_full)
    b.state_load(R1, ST_PREV_FULL)
    b.set_imm(R2, 0.0)  # fullRise
    def _f_edge():
        b.state_store(ST_PREV_FULL, R0)
        b.if_block(R0, CMP_GT, 0.5, lambda: b.set_imm(R2, 1.0))
    b.if_block(R0, CMP_NE, ("reg", R1), _f_edge)
    emit_toggle(b, ST_FULL_FROM, ST_FULL_EL, ST_FULL_TGT, R0, 0.20, 0.45, R3, R8, R9, R10, R11)
    b.state_store(ST_CACHE_FULL, R3)

    # 2f. 4Hz full-power pulse clock
    b.state_load(R8, ST_PCLK)
    b.if_block(R2, CMP_GT, 0.5, lambda: b.set_imm(R8, 0.0))
    def _adv_pclk():
        b.add(R8, R8, NR_DT)
        b.mod(R8, R8, 900.0)
    b.if_block(R3, CMP_GT, 0.01, _adv_pclk)
    b.state_store(ST_PCLK, R8)

    # 4Hz pulse flP = fullEnv * (0.22 + 0.78 * pulse(pclk * 4))
    b.set_imm(R14, 4.0)
    b.mul(R14, R8, R14)
    emit_pulse(b, R14, R15, R10)
    b.set_imm(R10, 0.78)
    b.mul(R15, R15, R10)
    b.set_imm(R10, 0.22)
    b.add(R15, R15, R10)
    b.mul(R15, R3, R15)
    b.state_store(ST_CACHE_FLP, R15)

    # 2g. Turn / Hazard edge + 0.84s clock + FOLLOWs
    b.set_imm(R10, 2.0)
    b.mul(R10, NR_TURN_R, R10)
    b.add(R10, NR_TURN_L, R10)
    b.set_imm(R11, 4.0)
    b.mul(R11, NR_HAZARD, R11)
    b.add(R10, R10, R11)
    b.state_load(R11, ST_PREV_TURN)
    b.set_imm(R12, 0.0)
    def _t_edge():
        b.state_store(ST_PREV_TURN, R10)
        b.if_block(R10, CMP_GT, 0.5, lambda: b.set_imm(R12, 1.0))
    b.if_block(R10, CMP_NE, ("reg", R11), _t_edge)
    b.state_load(R11, ST_TURN_CLK)
    b.add(R11, R11, NR_DT)
    b.if_block(R12, CMP_GT, 0.5, lambda: b.set_imm(R11, 0.0))
    b.mod(R11, R11, 0.84)
    b.state_store(ST_TURN_CLK, R11)
    b.approach(ST_TL_LIN, NR_TURN_L, R12, 1.0 / 0.15, 1.0 / 0.30)
    b.approach(ST_TR_LIN, NR_TURN_R, R12, 1.0 / 0.15, 1.0 / 0.30)
    b.approach(ST_HZ_LIN, NR_HAZARD, R12, 1.0 / 0.15, 1.0 / 0.30)

    # ---- Step 3: Draw Home Main (index 2, active or sliding out) ----
    b.clear(C_BG)

    b.state_load(R8, ST_PAGE)
    b.state_load(R9, ST_PAGE_FROM)
    b.state_load(R10, ST_PAGE_EL)
    b.state_load(R11, ST_PAGE_DIR)

    b.set_imm(R14, 0.0)
    b.set_imm(R15, 0.0)
    b.set_imm(R12, 0.0)
    b.set_imm(R13, 1.0)
    def _is_paging():
        b.if_block(R10, CMP_LT, 0.499, lambda: (
            b.set_imm(R12, 1.0),
            b.set_imm(R13, 2.0),
            b.mul(R13, R10, R13),
            b.clamp(R13, R13, 0.0, 1.0),
            b.eo4(R13, R13),
        ))
    b.if_block(R10, CMP_GT, 0.0, _is_paging)

    def _home_in():
        b.mov(R15, R13)
        b.set_imm(R14, 1.0)
        b.sub(R14, R14, R13)
        b.mul(R14, R14, R11)
        b.set_imm(R7, SLIDE_PX)
        b.mul(R14, R14, R7)
    def _home_out():
        b.set_imm(R15, 1.0)
        b.sub(R15, R15, R13)
        b.set_imm(R14, -SLIDE_PX)
        b.mul(R14, R14, R11)
        b.mul(R14, R14, R13)
    b.if_block(R8, CMP_EQ, PAGE_HOME, lambda: (
        b.set_imm(R15, 1.0),
        b.if_block(R12, CMP_GT, 0.5, _home_in),
    ))
    b.if_block(R8, CMP_NE, PAGE_HOME, lambda: (
        b.if_block(R12, CMP_GT, 0.5, lambda: b.if_block(R9, CMP_EQ, PAGE_HOME, _home_out)),
    ))

    def _draw_home():
        b.clip_rect(0, 38, 854, 405)

        b.state_load(R8, ST_PWR_CEIL)
        b.max_(R8, R8, DEFAULT_PWR_W)
        b.div_safe(R0, NR_POWER_W, R8, 0.0)
        b.clamp(R0, R0, 0.0, 1.0)        # R0 = pwV (adaptive!)
        b.state_load(R1, ST_CACHE_PARK)  # R1 = park
        b.state_load(R2, ST_CHG_LIN)
        b.smoothstep(R2, R2)             # R2 = chg
        b.set_imm(R9, 0.35)
        b.mul(R9, R8, R9)
        b.max_(R9, R9, 700.0)            # adaptive regen ceiling
        b.set_imm(R10, -1.0)
        b.mul(R3, NR_POWER_W, R10)
        b.div_safe(R3, R3, R9, 0.0)
        b.clamp(R3, R3, 0.0, 1.0)        # R3 = regV (adaptive!)
        b.state_load(R4, ST_CACHE_FLP)   # R4 = flP
        b.state_load(R5, ST_REGEN_LIN)
        b.smoothstep(R5, R5)             # R5 = regen
        b.set_imm(R6, 1.0 / MAX_SPD_KMH)
        b.mul(R6, NR_SPEED, R6)
        b.clamp(R6, R6, 0.0, 1.0)        # R6 = spV

        # 1. Giant Mechanical Gear Roller (24 + hOx, 41, 150, 180)
        b.state_load(R7, ST_SHIFT_EL)
        b.set_imm(R8, 1.0 / 0.60)
        b.mul(R8, R7, R8)
        b.clamp(R8, R8, 0.0, 1.0)
        b.eo4(R8, R8)
        b.state_load(R9, ST_G_FROM)
        b.state_load(R10, ST_G_TO)
        b.set_imm(R13, 0.0)
        b.if_block(R7, CMP_GT, 0.0, lambda: b.if_block(R7, CMP_LT, 0.599, lambda: b.if_block(R9, CMP_NE, ("reg", R10), lambda: b.set_imm(R13, 1.0))))

        b.transform(ox=("reg", R14))
        b.clip_rect(24, 41, 150, 180)
        b.reset_transform()
        def _g_shift():
            b.set_imm(R7, -1.0)
            b.if_block(R10, CMP_GT, ("reg", R9), lambda: b.set_imm(R7, 1.0))
            b.set_imm(R11, -180.0)
            b.mul(R11, R7, R11)
            b.mul(R13, R11, R8)
            emit_draw_gear_sprite(R9, R14, R13, R1, R15)
            b.set_imm(R13, 1.0)
            b.sub(R13, R13, R8)
            b.mul(R13, R13, R7)
            b.set_imm(R11, 180.0)
            b.mul(R13, R13, R11)
            emit_draw_gear_sprite(R10, R14, R13, R1, R15)
            b.set_imm(R13, 1.0)  # preserve shiftRunning=1 so _g_steady NEVER double-draws!
        def _g_steady():
            b.set_imm(R13, 0.0)
            emit_draw_gear_sprite(NR_GEAR_ID, R14, R13, R1, R15)
        b.if_block(R13, CMP_GT, 0.5, _g_shift)
        b.if_block(R13, CMP_LE, 0.5, _g_steady)
        b.unclip_rect()

        # 2. Mechanical Watch Date-Wheel Gear Ladder (184 + hOx, 64..198)
        b.state_load(R7, ST_SHIFT_EL)
        b.set_imm(R13, 1.0)
        b.mov(R12, NR_GEAR_ID)
        b.mov(R8, NR_GEAR_ID)
        def _lad_shift():
            b.if_block(R7, CMP_LT, 0.599, lambda: (
                b.set_imm(R13, 1.0 / 0.60),
                b.mul(R13, R7, R13),
                b.clamp(R13, R13, 0.0, 1.0),
                b.eo4(R13, R13),
                b.state_load(R8, ST_G_FROM),
                b.state_load(R12, ST_G_TO),
            ))
        b.if_block(R7, CMP_GT, 0.0, _lad_shift)
        b.mov(R7, R8)
        emit_gear_ladder(184.0, 64.0, R7, R12, R13, R1, R14, R15)

        # 3. Giant Slashed-Zero Speed + Clean Speed Underline (zero sliding ticks!)
        b.set_imm(R7, 1.0)
        emit_slashed_speed(654.0, SPEED_CY, NR_SPEED, R7, ox_reg=R14, alpha_reg=R15)
        b.transform(ox=("reg", R14), alpha_reg=R15)
        b.text(F0, C_DIM, 2, 450, 219, "km/h")
        b.rect_fill(474, 232, 360, 3, C_TRACK, 1.0)
        b.set_imm(R8, 360.0)
        b.mul(R8, R6, R8)
        b.if_block(R8, CMP_GT, 0.5, lambda: emit_rect_dyn(b, 474.0, 232.0, ("reg", R8), 3.0, C_INK, 1.0))
        b.reset_transform()

        # 4. Full-Width Long Power Tape (ONLY this bar & power reading pulse 4Hz red!)
        def _chg_tape():
            b.transform(ox=("reg", R14), alpha_reg=R15)
            b.rect_fill(20, 252, 814, 76, C_SURF, 1.0)
            b.rect_stroke(20, 252, 814, 76, C_REGEN, lw=1.5, alpha=0.85)
            b.sprite(SPR_CHG_TICKS, C_TICK, 20, 298)
            b.sprite(SPR_CHG_LBLS, C_LBL, 20, 257)
            b.set_imm(R8, 8.14)
            b.mul(R8, NR_BAT_PCT, R8)
            b.clamp(R8, R8, 0.0, 814.0)
            def _cf():
                b.clip_rect(20.0, 252.0, ("reg", R8), 76.0)
                emit_rect_dyn(b, 20.0, 252.0, ("reg", R8), 76.0, C_REGEN, 1.0)
                def _cflow():
                    b.set_imm(R9, 0.45)
                    b.mul(R9, NR_CHARGE_TIME, R9)
                    b.mod(R9, R9, 1.0)
                    b.set_imm(R10, 110.0)
                    b.add(R10, R8, R10)
                    b.mul(R9, R9, R10)
                    b.set_imm(R10, -70.0)
                    b.add(R9, R9, R10)
                    b.linear_grad(("reg", R9), 252.0, 90.0, 76.0, C_CLEAR, C_PURE, vertical=False, alpha=0.28)
                b.if_block(NR_CHARGE_FULL, CMP_LT, 0.5, _cflow)
                b.sprite(SPR_CHG_TICKS, C_DARK_T, 20, 298)
                b.sprite(SPR_CHG_LBLS, C_DARK_L, 20, 257)
                b.unclip_rect()
                b.set_imm(R9, 17.0)
                b.add(R9, R8, R9)
                emit_rect_dyn(b, ("reg", R9), 248.0, 3.0, 84.0, C_PURE, 1.0)
            b.if_block(R8, CMP_GT, 1.0, _cf)
            b.reset_transform()

        def _pwr_tape():
            b.set_imm(R7, 1.0)
            emit_power_tape(20.0, 252.0, 814.0, 76.0, R0, R3, R4, R7, R14, R15, small=False)

        b.if_block(R2, CMP_GT, 0.5, _chg_tape)
        b.if_block(R2, CMP_LE, 0.5, _pwr_tape)

        # 5. Bottom Two Big Readings ONLY (x=24 Power, x=330 Battery; pure clean black on right!)
        def _bot_chg():
            b.transform(ox=("reg", R14), alpha_reg=R15)
            b.if_block(NR_CHARGE_FULL, CMP_GE, 0.5, lambda: (
                b.text(F0, C_REGEN, 0, 24, 350, "充电状态"),
                b.text(F4, C_REGEN, 0, 24, 390, "已充满"),
            ))
            def _not_full():
                b.text(F0, C_REGEN, 0, 24, 350, "预计剩余时间")
                b.if_block(NR_CHARGE_REM_MIN, CMP_GE, 0.0, lambda: b.fmt_text(F5, C_REGEN, FMT_TIME_MS, 0, 24, 389, NR_CHARGE_REM_MIN))
                b.if_block(NR_CHARGE_REM_MIN, CMP_LT, 0.0, lambda: b.text(F4, C_REGEN, 0, 24, 390, "充电中"))
            b.if_block(NR_CHARGE_FULL, CMP_LT, 0.5, _not_full)
            b.reset_transform()
            emit_bat_reading(330.0, 344.0, C_REGEN, ox_reg=R14, opa_reg=R15)

        def _bot_norm():
            b.transform(ox=("reg", R14), alpha_reg=R15)
            b.if_block(R5, CMP_GT, 0.35, lambda: (
                b.text(F0, C_DIM, 0, 24, 350, "能量回收"),
                b.fmt_text(F5, C_REGEN, FMT_KW_NUM, 0, 24, 389, NR_POWER_W),
            ))
            b.if_block(R5, CMP_LE, 0.35, lambda: (
                b.text(F0, C_DIM, 0, 24, 350, "实时功率"),
                b.fmt_text(F5, C_INK, FMT_KW_NUM, 0, 24, 389, NR_POWER_W),
            ))
            b.if_block(NR_POWER_W, CMP_LT, -50.0, lambda: b.text(F1, C_DIM, 0, 148, 414, "kW"))
            b.if_block(NR_POWER_W, CMP_GE, 9950.0, lambda: b.text(F1, C_DIM, 0, 164, 414, "kW"))
            b.if_block(NR_POWER_W, CMP_GE, -50.0, lambda: b.if_block(NR_POWER_W, CMP_LT, 9950.0, lambda: b.text(F1, C_DIM, 0, 124, 414, "kW")))
            def _pw_hot():
                b.if_block(R5, CMP_LT, 0.2, lambda: (
                    b.mul(R8, R15, R4),
                    b.transform(ox=("reg", R14), alpha_reg=R8),
                    b.fmt_text(F5, C_HOT, FMT_KW_NUM, 0, 24, 389, NR_POWER_W),
                ))
            b.if_block(R4, CMP_GT, 0.02, _pw_hot)
            b.reset_transform()
            emit_bat_reading(330.0, 344.0, C_INK, ox_reg=R14, opa_reg=R15)

        b.if_block(R2, CMP_GT, 0.5, _bot_chg)
        b.if_block(R2, CMP_LE, 0.5, _bot_norm)
        b.unclip_rect()

    b.if_block(R15, CMP_GT, 0.01, _draw_home)

    emit_chrome_and_indicators(fixed_page_idx=-1)
    b.end_prog()

    # ========================================================================
    # PROGRAM 2: PROG_LEFT_MENU (Full-Screen Horizontal Page Switcher: 0,1,3,4,5)
    # ========================================================================
    b.begin_prog(PROG_LEFT_MENU)

    b.define_sub("msg_row_m", lambda: emit_msg_row_sub_body(False))
    b.define_sub("set_row_m", lambda: emit_set_row_sub_body())
    b.define_sub("pg0", lambda: emit_subpage_msg(False, "msg_row_m"))
    b.define_sub("pg1", lambda: emit_subpage_navi(False))
    b.define_sub("pg3", lambda: emit_subpage_music())
    b.define_sub("pg4", lambda: emit_subpage_trip_pwr())
    b.define_sub("pg5", lambda: emit_subpage_set(False, "set_row_m"))

    def _dispatch_pg_body():
        for idx in (0, 1, 3, 4, 5):
            def _m(ii=idx):
                b.call(f"pg{ii}")
                b.emit(sdk.NOP_RET)
            b.if_block(R3, CMP_EQ, float(idx), _m)

    b.define_sub("dispatch_pg", _dispatch_pg_body)

    def call_subpage(pg_reg: int):
        b.mov(R3, pg_reg)
        b.call("dispatch_pg")

    b.state_load(R12, ST_PAGE)
    b.state_load(R13, ST_PAGE_FROM)
    b.state_load(R14, ST_PAGE_EL)
    b.set_imm(R15, 0.0)
    b.set_imm(R11, 1.0)
    b.if_block(R14, CMP_GT, 0.0, lambda: b.if_block(R14, CMP_LT, 0.499, lambda: (
        b.set_imm(R15, 1.0),
        b.set_imm(R11, 2.0),
        b.mul(R11, R14, R11),
        b.clamp(R11, R11, 0.0, 1.0),
        b.eo4(R11, R11),
    )))

    b.set_imm(R10, 0.0)
    b.if_block(R12, CMP_NE, PAGE_HOME, lambda: b.set_imm(R10, 1.0))
    b.if_block(R15, CMP_GT, 0.5, lambda: b.if_block(R13, CMP_NE, PAGE_HOME, lambda: b.set_imm(R10, 1.0)))

    def _run_menu_pages():
        b.clip_rect(0, 38, 854, 405)
        b.if_block(R15, CMP_LE, 0.5, lambda: b.if_block(R12, CMP_NE, PAGE_HOME, lambda: b.rect_fill(0, 38, 854, 405, C_BG, 1.0)))

        def _draw_out():
            b.state_load(R13, ST_PAGE_FROM)
            b.if_block(R13, CMP_NE, PAGE_HOME, lambda: (
                b.state_load(R14, ST_PAGE_EL),
                b.set_imm(R11, 2.0),
                b.mul(R11, R14, R11),
                b.clamp(R11, R11, 0.0, 1.0),
                b.eo4(R11, R11),
                b.state_load(R0, ST_PAGE_DIR),
                b.set_imm(R1, -SLIDE_PX),
                b.mul(R0, R0, R1),
                b.mul(R0, R0, R11),
                b.set_imm(R1, 1.0),
                b.sub(R1, R1, R11),
                b.set_imm(R2, 0.0),
                b.if_block(R1, CMP_GT, 0.01, lambda: call_subpage(R13)),
            ))
        b.if_block(R15, CMP_GT, 0.5, _draw_out)

        b.state_load(R12, ST_PAGE)
        def _draw_in():
            b.state_load(R14, ST_PAGE_EL)
            b.set_imm(R0, 0.0)
            b.set_imm(R1, 1.0)
            b.set_imm(R2, 1.0)
            def _in_paging():
                b.if_block(R14, CMP_LT, 0.499, lambda: (
                    b.set_imm(R11, 2.0),
                    b.mul(R11, R14, R11),
                    b.clamp(R11, R11, 0.0, 1.0),
                    b.eo4(R11, R11),
                    b.set_imm(R0, 1.0),
                    b.sub(R0, R0, R11),
                    b.state_load(R1, ST_PAGE_DIR),
                    b.mul(R0, R0, R1),
                    b.set_imm(R1, SLIDE_PX),
                    b.mul(R0, R0, R1),
                    b.mov(R1, R11),
                    b.set_imm(R2, 0.0),
                ))
            b.if_block(R14, CMP_GT, 0.0, _in_paging)
            b.if_block(R1, CMP_GT, 0.01, lambda: call_subpage(R12))
        b.if_block(R12, CMP_NE, PAGE_HOME, _draw_in)

        b.unclip_rect()
        emit_chrome_and_indicators(fixed_page_idx=-1)

    b.if_block(R10, CMP_GT, 0.5, _run_menu_pages)
    b.end_prog()

    # ========================================================================
    # PROGRAMS 3..7 & 9: MODALS (All 6 modals 100% native KTM, zero EVA fallback)
    # ========================================================================
    def emit_modal_prog(prog_id: int, page_idx: int, draw_fn, sub_setup=None):
        b.begin_prog(prog_id)
        if sub_setup is not None:
            sub_setup()
        b.eo4(R1, NR_CARD_ANIM)
        b.set_imm(R0, 1.0)
        b.sub(R0, R0, R1)
        b.set_imm(R2, SLIDE_PX)
        b.mul(R0, R0, R2)
        b.set_imm(R2, 0.0)
        b.if_block(R1, CMP_GE, 0.96, lambda: b.set_imm(R2, 1.0))
        b.state_load(R3, ST_PAGE)
        b.if_block(R3, CMP_EQ, float(page_idx), lambda: (b.set_imm(R0, 0.0), b.set_imm(R1, 1.0)))

        b.rect_fill_reg(0, 0, 854, 480, C_BG, R1)
        b.clip_rect(0, 38, 854, 405)
        draw_fn()
        if page_idx in (3, 4):
            b.transform(ox=("reg", R0), alpha_reg=R1)
            b.text(F0, C_DIM, 2, 834, 424, "< 返回")
            b.reset_transform()
        b.unclip_rect()
        emit_chrome_and_indicators(fixed_page_idx=page_idx)
        b.end_prog()

    emit_modal_prog(PROG_MODAL_PWR, 4, lambda: emit_subpage_trip_pwr())
    emit_modal_prog(PROG_MODAL_MUSIC, 3, lambda: emit_subpage_music())
    emit_modal_prog(PROG_MODAL_TRIP, 4, lambda: emit_subpage_trip_pwr())
    emit_modal_prog(
        PROG_MODAL_MSG,
        0,
        lambda: emit_subpage_msg(True, "msg_row_d"),
        sub_setup=lambda: b.define_sub("msg_row_d", lambda: emit_msg_row_sub_body(True)),
    )

    # PROG_MODAL_NAVI: unobtrusive edge-only HUD when NAVI_VIDEO_BG >= 0.5; full KTM nav otherwise
    b.begin_prog(PROG_MODAL_NAVI)
    b.ext_reg(R15, EXT_NAVI_VIDEO_BG)
    b.if_block(R15, CMP_GE, 0.5, emit_navi_cast_hud)
    def _navi_modal_normal():
        b.eo4(R1, NR_CARD_ANIM)
        b.set_imm(R0, 1.0)
        b.sub(R0, R0, R1)
        b.set_imm(R2, SLIDE_PX)
        b.mul(R0, R0, R2)
        b.set_imm(R2, 0.0)
        b.if_block(R1, CMP_GE, 0.96, lambda: b.set_imm(R2, 1.0))
        b.state_load(R3, ST_PAGE)
        b.if_block(R3, CMP_EQ, 1.0, lambda: (b.set_imm(R0, 0.0), b.set_imm(R1, 1.0)))
        b.rect_fill_reg(0, 0, 854, 480, C_BG, R1)
        b.clip_rect(0, 38, 854, 405)
        emit_subpage_navi(True)
        b.unclip_rect()
        emit_chrome_and_indicators(fixed_page_idx=1)
    b.ext_reg(R15, EXT_NAVI_VIDEO_BG)
    b.if_block(R15, CMP_LT, 0.5, _navi_modal_normal)
    b.end_prog()

    emit_modal_prog(
        PROG_MODAL_SET,
        5,
        lambda: emit_subpage_set(True, "set_row_d"),
        sub_setup=lambda: b.define_sub("set_row_d", lambda: emit_set_row_sub_body()),
    )

    # ========================================================================
    # PROGRAM 8: PROG_CHARGE (Standalone Standby Pit-Lane Charging Screen)
    # ========================================================================
    b.begin_prog(PROG_CHARGE)
    b.clear(C_BG)

    b.state_load(R0, CST_FLOW)
    b.set_imm(R1, 0.55)
    b.mul(R1, NR_DT, R1)
    b.add(R0, R0, R1)
    b.mod(R0, R0, 600.0)
    b.state_store(CST_FLOW, R0)

    b.state_load(R1, CST_BREATH)
    b.add(R1, R1, NR_DT)
    b.mod(R1, R1, 600.0)
    b.state_store(CST_BREATH, R1)

    b.set_imm(R2, 1.0 / 0.55)
    b.mul(R2, NR_CHARGE_TIME, R2)
    b.clamp(R2, R2, 0.0, 1.0)
    b.eo4(R2, R2)

    b.set_imm(R3, 1.0)
    def _calc_breath():
        b.sin(R4, R1, 2.2, 0.0)
        b.set_imm(R5, 0.225)
        b.mul(R4, R4, R5)
        b.set_imm(R5, 0.775)
        b.add(R3, R4, R5)
    b.if_block(NR_CHARGE_FULL, CMP_LT, 0.5, _calc_breath)

    b.set_imm(R4, 427.0)
    b.mul(R5, R4, R2)
    b.sub(R6, R4, R5)
    b.add(R7, R5, R5)
    emit_rect_dyn(b, ("reg", R6), 36.0, ("reg", R7), 2.0, C_CLINE, 1.0)
    emit_rect_dyn(b, ("reg", R6), 443.0, ("reg", R7), 1.0, C_CLINE, 1.0)
    b.mod(R4, R0, 1.0)

    b.transform(alpha_reg=R2)
    b.fmt_text(F1, C_INK, FMT_TIME_HM, 0, 16, 19, NR_HOUR)
    b.fmt_text(F1, C_DIM, FMT_DEGC, 0, 72, 19, NR_AMB_TEMP)
    b.rect_fill(367, 7, 120, 23, C_REGEN_BG, 1.0)
    b.mul(R5, R2, R3)
    b.transform(alpha_reg=R5)
    b.rect_stroke(367, 7, 120, 23, C_REGEN, lw=1.5, alpha=1.0)
    b.sprite(SPR_BOLT, C_REGEN, 376, 8)
    b.transform(alpha_reg=R2)
    b.if_block(NR_CHARGE_FULL, CMP_GE, 0.5, lambda: b.text(F0, C_REGEN, 1, 435, 17, "已充满"))
    b.if_block(NR_CHARGE_FULL, CMP_LT, 0.5, lambda: b.text(F0, C_REGEN, 1, 435, 17, "待机充电"))
    b.text(F0, C_DIM, 2, 840, 19, "PIT CHARGE")
    b.reset_transform()

    b.set_imm(R5, 1.0)
    b.sub(R5, R5, R2)
    b.set_imm(R6, 14.0)
    b.mul(R5, R5, R6)
    b.transform(oy=("reg", R5), alpha_reg=R2)
    b.if_block(NR_CHARGE_FULL, CMP_GE, 0.5, lambda: b.text(F0, C_REGEN, 1, 427, 68, "CHARGE COMPLETE · 补能完成"))
    b.if_block(NR_CHARGE_FULL, CMP_LT, 0.5, lambda: b.text(F0, C_REGEN, 1, 427, 68, "ENERGY INTAKE · 补能中"))
    b.fmt_text(F7, C_INK, FMT_INT, 1, 404, 152, NR_BAT_PCT)
    b.if_block(NR_BAT_PCT, CMP_GE, 99.5, lambda: b.text(F4, C_REGEN, 0, 536, 194, "%"))
    def _chg_pct_lt100():
        b.if_block(NR_BAT_PCT, CMP_GE, 9.5, lambda: b.text(F4, C_REGEN, 0, 496, 194, "%"))
        b.if_block(NR_BAT_PCT, CMP_LT, 9.5, lambda: b.text(F4, C_REGEN, 0, 458, 194, "%"))
    b.if_block(NR_BAT_PCT, CMP_LT, 99.5, _chg_pct_lt100)
    b.reset_transform()

    b.set_imm(R5, 814.0)
    b.mul(R6, R5, R2)
    emit_rect_dyn(b, 20.0, 248.0, ("reg", R6), 72.0, C_SURF, 1.0)
    emit_stroke_dyn(b, 20.0, 248.0, ("reg", R6), 72.0, C_LINE, lw=1.0, alpha=1.0)
    b.clip_rect(20.0, 248.0, ("reg", R6), 72.0)
    b.sprite(SPR_CHG_TICKS, C_TICK, 20, 290)
    b.sprite(SPR_CHG_LBLS, C_LBL, 20, 253)
    b.unclip_rect()

    b.set_imm(R7, 0.01)
    b.mul(R7, NR_BAT_PCT, R7)
    b.clamp(R7, R7, 0.0, 1.0)
    b.mul(R7, R7, R6)
    def _chg_fill():
        b.clip_rect(20.0, 248.0, ("reg", R7), 72.0)
        emit_rect_dyn(b, 20.0, 248.0, ("reg", R7), 72.0, C_REGEN, 1.0)
        def _shimmer():
            b.set_imm(R8, 110.0)
            b.add(R8, R7, R8)
            b.mul(R8, R4, R8)
            b.set_imm(R9, -70.0)
            b.add(R8, R8, R9)
            b.linear_grad(("reg", R8), 248.0, 90.0, 72.0, C_CLEAR, C_PURE, vertical=False, alpha=0.28)
        b.if_block(NR_CHARGE_FULL, CMP_LT, 0.5, _shimmer)
        b.sprite(SPR_CHG_TICKS, C_DARK_T, 20, 290)
        b.sprite(SPR_CHG_LBLS, C_DARK_L, 20, 253)
        b.unclip_rect()
        b.set_imm(R8, 17.0)
        b.add(R8, R7, R8)
        emit_rect_dyn(b, ("reg", R8), 244.0, 3.0, 80.0, C_PURE, 1.0)
    b.if_block(R7, CMP_GT, 1.0, _chg_fill)

    b.set_imm(R5, 1.0)
    b.sub(R5, R5, R2)
    b.set_imm(R6, 10.0)
    b.mul(R5, R5, R6)
    b.transform(oy=("reg", R5), alpha_reg=R2)
    b.if_block(NR_CHARGE_FULL, CMP_GE, 0.5, lambda: (
        b.text(F0, C_DIM, 0, 24, 344, "充电状态"),
        b.text(F4, C_REGEN, 0, 24, 388, "已充满 · 请拔枪"),
    ))
    def _chg_rem():
        b.text(F0, C_DIM, 0, 24, 344, "预计剩余时间")
        b.if_block(NR_CHARGE_REM_MIN, CMP_GE, 0.0, lambda: b.fmt_text(F4, C_INK, FMT_TIME_MS, 0, 24, 388, NR_CHARGE_REM_MIN))
        b.if_block(NR_CHARGE_REM_MIN, CMP_LT, 0.0, lambda: b.text(F4, C_SUB, 0, 24, 388, "计算中..."))
    b.if_block(NR_CHARGE_FULL, CMP_LT, 0.5, _chg_rem)

    b.text(F0, C_DIM, 0, 360, 344, "当前预估续航")
    b.fmt_text(F4, C_INK, FMT_KM, 0, 360, 388, NR_RANGE_KM)

    def _dual_bat():
        b.text(F0, C_DIM, 0, 620, 344, "BAT A / B 双电")
        b.fmt_text(F3, C_REGEN, FMT_PCT_INT, 0, 620, 378, NR_BAT1_PCT)
        b.fmt_text(F3, C_REGEN, FMT_PCT_INT, 0, 736, 378, NR_BAT2_PCT)
        b.set_imm(R8, 0.01)
        b.mul(R9, NR_BAT1_PCT, R8)
        b.seg_bar(620, 404, 96, 8, R9, C_REGEN, nsegs=8, off_alpha=0.16)
        b.mul(R9, NR_BAT2_PCT, R8)
        b.seg_bar(736, 404, 96, 8, R9, C_REGEN, nsegs=8, off_alpha=0.16)
    def _single_bat():
        b.text(F0, C_DIM, 0, 640, 344, "已充时长")
        b.fmt_text(F4, C_SUB, FMT_TIME_MS, 0, 640, 388, NR_CHARGE_TIME)
    b.if_block(NR_BAT2_PCT, CMP_GE, 0.0, _dual_bat)
    b.if_block(NR_BAT2_PCT, CMP_LT, 0.0, _single_bat)

    b.text(F0, C_DIM, 0, 16, 457, "前")
    b.fmt_text(F2, C_INK, FMT_1DEC, 0, 35, 456, NR_F_TP_BAR)
    b.text(F0, C_DIM, 0, 65, 457, "bar")
    b.text(F0, C_DIM, 0, 110, 457, "后")
    b.fmt_text(F2, C_INK, FMT_1DEC, 0, 129, 456, NR_R_TP_BAR)
    b.text(F0, C_DIM, 0, 159, 457, "bar")
    b.text(F0, C_DIM, 0, 650, 457, "总里程")
    b.fmt_text(F2, C_INK, FMT_INT, 2, 754, 456, NR_ODO_KM)
    b.text(F0, C_DIM, 0, 760, 457, "km")
    b.reset_transform()
    b.end_prog()

    # ========================================================================
    # Bake Fonts F0..F7
    # ========================================================================
    def chars_for(fid: int, extra: str) -> str:
        s = set(b.used_font_chars.get(fid, set()))
        s.update(extra)
        return "".join(sorted(s))

    b.add_mixed_font(F0, 13, chars_for(F0, "0123456789.-:kW峰值 %km/h°C"),
                     cjk_ttf=FONT_CJK, asc_ttf=FONT_CHAKRA_600, cjk_var="SemiBold", asc_var=None,
                     cjk_condense=1.0, asc_condense=1.0, auto_rle=True)
    b.add_mixed_font(F1, 16, chars_for(F1, "0123456789.-:°C%kWPAEDSXH "),
                     cjk_ttf=FONT_CJK, asc_ttf=FONT_CHAKRA_600, cjk_var="SemiBold", asc_var=None,
                     cjk_condense=1.0, asc_condense=1.0, auto_rle=True)
    b.add_mixed_font(F2, 18, chars_for(F2, "0123456789.-:›bar°Ckm "),
                     cjk_ttf=FONT_CJK, asc_ttf=FONT_CHAKRA_600, cjk_var="SemiBold", asc_var=None,
                     cjk_condense=1.0, asc_condense=1.0, auto_rle=True)
    b.add_mixed_font(F3, 26, chars_for(F3, "0123456789.-:kWbar°C%km "),
                     cjk_ttf=FONT_CJK, asc_ttf=FONT_CHAKRA_600, cjk_var="SemiBold", asc_var=None,
                     cjk_condense=1.0, asc_condense=1.0, auto_rle=True)
    b.add_mixed_font(F4, 40, chars_for(F4, "0123456789.-:km/h% "),
                     cjk_ttf=FONT_CJK, asc_ttf=FONT_CHAKRA_600, cjk_var="Bold", asc_var=None,
                     cjk_condense=1.0, asc_condense=1.0, auto_rle=True)
    bake_tight_digit_font(b, F5, 64, chars_for(F5, "0123456789.-:PAEDSXH"),
                          ttf_path=FONT_CHAKRA_600, tab_adv=38, auto_rle=True)
    bake_tight_digit_font(b, F6, F6_PX, "0123456789",
                          ttf_path=FONT_CHAKRA_600, tab_adv=int(F6_ADV), rle=False, auto_rle=False)
    bake_tight_digit_font(b, F7, 140, "0123456789.%",
                          ttf_path=FONT_CHAKRA_600, tab_adv=82, auto_rle=True)

    blob = b.pack()
    info = sdk.validate_ntm(blob)
    OUT_NTM.write_bytes(blob)

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    lines = [
        f"NTM1 Theme Budget Report — {info['title']} ({info['slug']})",
        "=" * 64,
        f"File size     : {info['total_bytes']:,} B / {sdk.NTM_MAX_FILE_BYTES:,} B ({info['total_bytes'] / sdk.NTM_MAX_FILE_BYTES * 100:.1f}%)",
        f"Free margin   : {sdk.NTM_MAX_FILE_BYTES - info['total_bytes']:,} B",
        f"Fonts         : {info['font_count']} / {sdk.NTM_MAX_FONTS}",
        f"Sprites       : {info['sprite_count']} / {sdk.NTM_MAX_SPRITES}",
        f"Palette       : {info['palette_count']} / {sdk.NTM_MAX_PALETTE}",
        f"Programs      : {info['prog_count']} / {sdk.NTM_MAX_PROGS}",
        f"Code words    : {info['code_words']} ({info['code_words'] * 16:,} B)",
        f"State slots   : 32 / 32 (cockpit), 2 / 32 (charge)",
        "",
        "Programs (op_count vs 16384 fuel limit):",
    ]
    for pid, st_op, cnt in b.progs:
        lines.append(f"  PROG_{sdk.PROG_NAMES.get(pid, str(pid)):<12} start={st_op:<5} ops={cnt:<5} ({cnt*16:,} B)")
    lines.append("")
    lines.append("Fonts breakdown:")
    for fid, lh, asc, glyphs, fflags in sorted(b.fonts, key=lambda x: x[0]):
        is_rle = bool(fflags & sdk.NTM_FONT_FLAG_RLE)
        gbytes = sum((g[6] if is_rle else g[4] * g[5]) for g in glyphs)
        lines.append(f"  F{fid}  line_h={lh:<4} glyphs={len(glyphs):<3} rle={str(is_rle):<5} alpha={gbytes:,} B")
    lines.append("")
    lines.append(f"Sprites total alpha: {sum(s[5] for s in b.sprites):,} B across {len(b.sprites)} sprites")
    lines.append(f"String pool        : {len(b.str_pool):,} B ({len(b.str_map)} strings)")
    lines.append(f"L0 validate_ntm    : PASS")

    budget_txt = "\n".join(lines) + "\n"
    (REPORT_DIR / "budget.txt").write_text(budget_txt, encoding="utf-8")
    print(budget_txt)
    return blob


if __name__ == "__main__":
    build()
