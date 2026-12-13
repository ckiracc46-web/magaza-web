#!/usr/bin/env python3
"""
İnci Home — Ekol Koleksiyonu Kalibre Edilmiş Seamless 1024x1024 PBR Kumaş Doku Üreticisi
Kaynak: Kumaş kartelası fotoğrafı (65720.jpg — 9 yatay şerit: 5 Düz Bukle + 4 Kırçıllı Tüvit)
Çıktı : 3d-kaynaklar/textures/ekol/<isim>_{albedo,normal,roughness}.jpg (1024x1024)

Kalibrasyon İlkeleri:
- Fotoğraf kaynaklı soğuk/pembe renk sapması tamamen giderilir; her kumaş gerçek sıcak
  showroom kartela tonuna (BK01 #E3D9C6, BK02 #9E8B76, BK03 #8C583A, BK04 #5E4534,
  BK05 #556862) ve yüksek kontrastlı kırçıllı tüvit örgü tonlarına sabitlenir.
- Gerçekçi 2-3 mm bukle ilmek sıklığı ve derin çok ölçekli OpenGL Tangent-Space Normal
  + mikro gölgeli Roughness haritası üretilir.
"""

import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageEnhance
from scipy.ndimage import gaussian_filter, rotate as nd_rotate

OUT_SIZE = 1024

# (id, label, code, series, slot, strip_index, box, kind, tilt_deg, color_cfg)
# color_cfg:
#   boucle -> {"base_hex": "#...", "sheen_hex": "#...", "micro_contrast": float}
#   tweed  -> {"cream_hex": "#...", "accent_hex": "#...", "preview_hex": "#...", "sheen_hex": "#..."}
FABRIC_SPECS = [
    (
        "01_Krem_Bukle", "Krem Bukle", "BK01", "Düz Bukle", "Kumas_Ana", 1,
        (64, 18, 518, 72), "boucle", 1.2,
        {"base_hex": "#E3D9C6", "sheen_hex": "#F5EFE2", "micro_contrast": 1.65},
    ),
    (
        "02_Vizon_Bukle", "Vizon Bukle", "BK02", "Düz Bukle", "Kumas_Ana", 3,
        (64, 232, 518, 296), "boucle", 1.0,
        {"base_hex": "#9E8B76", "sheen_hex": "#CBBBA7", "micro_contrast": 1.70},
    ),
    (
        "03_Taba_Bukle", "Taba Bukle", "BK03", "Düz Bukle", "Kumas_Ana", 5,
        (64, 470, 518, 530), "boucle", 0.8,
        {"base_hex": "#8C583A", "sheen_hex": "#C28C6A", "micro_contrast": 1.75},
    ),
    (
        "04_Toprak_Kahve_Bukle", "Toprak Kahve Bukle", "BK04", "Düz Bukle", "Kumas_Ana", 7,
        (64, 698, 518, 760), "boucle", 0.4,
        {"base_hex": "#5E4534", "sheen_hex": "#91735D", "micro_contrast": 1.80},
    ),
    (
        "05_Adacayi_Yesili_Bukle", "Adaçayı Yeşili Bukle", "BK05", "Düz Bukle", "Kumas_Ana", 9,
        (64, 922, 518, 1004), "boucle", -0.4,
        {"base_hex": "#556862", "sheen_hex": "#869B94", "micro_contrast": 1.75},
    ),
    (
        "06_Krem_Vizon_Tuvit", "Krem Vizon Tüvit", "TV06", "Kırçıllı Tüvit", "Kumas_Kombin", 2,
        (64, 118, 518, 170), "tweed", 1.8,
        {"cream_hex": "#E6DEC9", "accent_hex": "#7D6753", "preview_hex": "#BAAB97", "sheen_hex": "#EFE7D6"},
    ),
    (
        "07_Krem_Taba_Tuvit", "Krem Taba Tüvit", "TV07", "Kırçıllı Tüvit", "Kumas_Kombin", 4,
        (64, 352, 518, 408), "tweed", 1.0,
        {"cream_hex": "#E6DEC9", "accent_hex": "#7A4528", "preview_hex": "#B78C6E", "sheen_hex": "#EAD8C4"},
    ),
    (
        "08_Krem_KoyuKahve_Tuvit", "Krem Koyu Kahve Tüvit", "TV08", "Kırçıllı Tüvit", "Kumas_Kombin", 6,
        (64, 588, 518, 642), "tweed", 0.9,
        {"cream_hex": "#E6DEC9", "accent_hex": "#453021", "preview_hex": "#9B8776", "sheen_hex": "#DFD5C6"},
    ),
    (
        "09_Krem_Yesil_Tuvit", "Krem Yeşil Tüvit", "TV09", "Kırçıllı Tüvit", "Kumas_Kombin", 8,
        (64, 810, 518, 864), "tweed", -1.4,
        {"cream_hex": "#E6DEC9", "accent_hex": "#3B524A", "preview_hex": "#96A398", "sheen_hex": "#DAE2DC"},
    ),
]


def hex_to_rgb(hex_str: str) -> np.ndarray:
    h = hex_str.lstrip("#")
    return np.array([int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)], dtype=np.float32)


def flatten_lighting(patch: np.ndarray, sigma_y: float = 14.0, sigma_x: float = 40.0) -> np.ndarray:
    """Kumaş şeridindeki düşük frekanslı ışık/vinyet eğimini temizler, iplik dokusunu korur."""
    arr = patch.astype(np.float32)
    mean_rgb = arr.mean(axis=(0, 1), keepdims=True)
    smooth = np.empty_like(arr)
    for c in range(3):
        smooth[:, :, c] = gaussian_filter(arr[:, :, c], sigma=(sigma_y, sigma_x), mode="reflect")
    out = arr + (mean_rgb - smooth) * 0.92
    return np.clip(out, 0.0, 255.0)


def extract_clean_strip(full_arr: np.ndarray, box, tilt_deg: float) -> np.ndarray:
    x0, y0, x1, y1 = box
    pad = 14
    H, W, _ = full_arr.shape
    py0 = max(0, y0 - pad)
    py1 = min(H, y1 + pad)
    px0 = max(0, x0 - pad)
    px1 = min(W, x1 + pad)
    sub = full_arr[py0:py1, px0:px1].astype(np.float32)
    if abs(tilt_deg) > 0.05:
        sub = nd_rotate(sub, angle=-tilt_deg, reshape=False, order=3, mode="reflect")
    iy0 = y0 - py0 + 4
    iy1 = iy0 + max(32, (y1 - y0) - 8)
    ix0 = x0 - px0 + 6
    ix1 = ix0 + max(120, (x1 - x0) - 12)
    crop = sub[iy0:iy1, ix0:ix1]
    return flatten_lighting(crop)


def make_cosine_window_2d(h: int, w: int, feather_y: int, feather_x: int) -> np.ndarray:
    wy = np.ones(h, dtype=np.float32)
    wx = np.ones(w, dtype=np.float32)
    fy = min(feather_y, h // 2)
    fx = min(feather_x, w // 2)
    if fy > 0:
        ramp = 0.5 * (1.0 - np.cos(np.pi * np.linspace(0.0, 1.0, fy, endpoint=False)))
        wy[:fy] = ramp
        wy[-fy:] = ramp[::-1]
    if fx > 0:
        ramp = 0.5 * (1.0 - np.cos(np.pi * np.linspace(0.0, 1.0, fx, endpoint=False)))
        wx[:fx] = ramp
        wx[-fx:] = ramp[::-1]
    return wy[:, None] * wx[None, :]


def synthesize_boucle_seamless(strip: np.ndarray, seed: int, out_size: int = OUT_SIZE) -> np.ndarray:
    """
    Düz bukle/şönil şeridinden ek yeri belli olmayan (toroidal sarımlı) 1024x1024 ham doku sentezler.
    Sık dokuma için 1.25x doğal ölçek kullanılır (bulanık iri pikseller önlenir).
    """
    rng = np.random.default_rng(seed)

    sh, sw, _ = strip.shape
    scale = 1.25
    pil_s = Image.fromarray(np.clip(strip, 0, 255).astype(np.uint8), mode="RGB")
    up = np.asarray(
        pil_s.resize((int(round(sw * scale)), int(round(sh * scale))), Image.Resampling.LANCZOS),
        dtype=np.float32,
    )
    uh, uw, _ = up.shape

    canvas = np.zeros((out_size, out_size, 3), dtype=np.float32)
    weight = np.zeros((out_size, out_size, 1), dtype=np.float32)

    ph = min(uh, 68)
    pw = min(uw // 2, 124)
    step_y = int(ph * 0.54)
    step_x = int(pw * 0.54)
    win = make_cosine_window_2d(ph, pw, feather_y=int(ph * 0.34), feather_x=int(pw * 0.34))[:, :, None]

    n_rows = int(math.ceil(out_size / step_y)) + 1
    n_cols = int(math.ceil(out_size / step_x)) + 1

    s_mean = up.mean(axis=(0, 1), keepdims=True)
    for r in range(n_rows):
        for c in range(n_cols):
            sx = int(rng.integers(0, max(1, uw - pw)))
            sy = int(rng.integers(0, max(1, uh - ph)))
            patch = up[sy:sy + ph, sx:sx + pw].copy()

            if rng.random() < 0.5:
                patch = patch[:, ::-1, :]
            if rng.random() < 0.5:
                patch = patch[::-1, :, :]

            p_mean = patch.mean(axis=(0, 1), keepdims=True)
            patch = np.clip(patch + (s_mean - p_mean) * 0.55, 0, 255)

            ty = (r * step_y + int(rng.integers(-9, 10))) % out_size
            tx = (c * step_x + int(rng.integers(-12, 13))) % out_size

            ys = (np.arange(ph) + ty) % out_size
            xs = (np.arange(pw) + tx) % out_size
            canvas[np.ix_(ys, xs)] += patch * win
            weight[np.ix_(ys, xs)] += win

    result = canvas / np.maximum(weight, 1e-6)

    # Mikro iplik detay keskinliğini orijinal standart sapmayla koru
    src_std = up.std(axis=(0, 1), keepdims=True)
    res_std = result.std(axis=(0, 1), keepdims=True) + 1e-6
    res_mean = result.mean(axis=(0, 1), keepdims=True)
    result = res_mean + (result - res_mean) * np.clip(src_std / res_std, 0.96, 1.32)

    return np.clip(result, 0.0, 255.0)


def calibrate_boucle_albedo(raw_rgb: np.ndarray, cfg: dict) -> tuple[np.ndarray, np.ndarray]:
    """
    Fotoğrafın pembe/pudra renk sapmasını tamamen kaldırıp gerçek bukle iplik dokusunu
    hedef sıcak showroom rengine (target_rgb) kalibre eder.
    Dönüş: (kalibre albedo float32 [0..255], normalize mikro-yükseklik [0..1])
    """
    target = hex_to_rgb(cfg["base_hex"])  # (3,)
    contrast = float(cfg.get("micro_contrast", 1.70))

    # 1) Saf ilmek parlaklık ve mikro gölge haritası (fotoğraftaki gerçek bukle düğümleri)
    lum = 0.299 * raw_rgb[:, :, 0] + 0.587 * raw_rgb[:, :, 1] + 0.114 * raw_rgb[:, :, 2]
    # Düşük frekanslı yamalanmayı tamamen düzleştir
    low = gaussian_filter(lum, sigma=18.0, mode="wrap")
    detail = lum - low
    std = float(detail.std()) + 1e-6
    # Normalize z-skoru -> bukle tepeleri (+), derin oyuklar (-)
    z = np.clip(detail / std, -2.6, 2.6)

    # Çok ölçekli keskinleştirme: orta bukle taneleri + ince lif dokusu
    z_fine = detail - gaussian_filter(detail, sigma=2.0, mode="wrap")
    z_fine_norm = np.clip(z_fine / (float(z_fine.std()) + 1e-6), -2.4, 2.4)
    weave_sig = 0.72 * z + 0.36 * z_fine_norm  # ortalama ~0, std ~1

    # 2) İlmek içi fiziksel gölgelenme (oyuklar sıcak-koyu, tepeler hafif sıcak-açık)
    #    Modülasyon aralığı: koyu kumaşlarda da ilmek seçilebilsin, asla çamurlaşmasın
    amp = 0.135 * contrast  # ~0.22..0.24 kontrast derinliği
    shade = np.clip(1.0 + weave_sig * amp, 0.52, 1.32)

    # Oyuklarda hafif sıcak doygunluk artışı (gerçek yün/bukle self-shadow etkisi -> pudralaşmayı önler)
    crevice = np.clip(-weave_sig, 0.0, 2.2) / 2.2  # 0..1
    crest = np.clip(weave_sig, 0.0, 2.2) / 2.2     # 0..1

    # Hedef rengi baz al; oyuklarda hafifçe derinleştir, tepelerde sıcak lif vurgusu ver
    rgb = np.empty_like(raw_rgb, dtype=np.float32)
    deep_tint = np.array([0.82, 0.74, 0.68], dtype=np.float32)   # sıcak oyuk gölgesi
    crest_tint = np.array([1.07, 1.05, 1.02], dtype=np.float32)  # yumuşak lif üstü
    for c in range(3):
        ch = target[c] * shade
        ch = ch * (1.0 - 0.16 * crevice * (1.0 - deep_tint[c]))
        ch = ch * (1.0 + 0.08 * crest * (crest_tint[c] - 1.0))
        rgb[:, :, c] = ch

    # Ortalama rengi tam hedef sRGB'ye kilitle (±1 RGB hassasiyet)
    cur_mean = rgb.mean(axis=(0, 1)) + 1e-6
    rgb *= (target / cur_mean)[None, None, :]
    rgb = np.clip(rgb, 0.0, 255.0)

    # Yüksek kaliteli bukle yükseklik alanı [0..1]
    height = np.clip(0.5 + weave_sig * 0.22, 0.0, 1.0)
    return rgb, height


def estimate_vertical_period(strip: np.ndarray, min_p: int = 10, max_p: int = 24) -> int:
    """Tüvit şeridindeki yatay dokuma sırası periyodunu otokorelasyonla bulur."""
    gray = 0.299 * strip[:, :, 0] + 0.587 * strip[:, :, 1] + 0.114 * strip[:, :, 2]
    row_sig = gray.mean(axis=1)
    row_sig = row_sig - row_sig.mean()
    best_p = 14
    best_score = -1e9
    for p in range(min_p, min(max_p, len(row_sig) // 2)):
        a = row_sig[:-p]
        b = row_sig[p:]
        denom = (np.linalg.norm(a) * np.linalg.norm(b)) + 1e-8
        score = float(np.dot(a, b) / denom)
        if score > best_score:
            best_score = score
            best_p = p
    return best_p


def synthesize_tweed_seamless(strip: np.ndarray, seed: int, out_size: int = OUT_SIZE) -> np.ndarray:
    """
    İki renkli kırçıllı tüvit şeridinden yatay dokuma sıralarını koruyarak
    tam seamless 1024x1024 ham tüvit dokusu sentezler.
    """
    rng = np.random.default_rng(seed)
    sh, sw, _ = strip.shape
    period = estimate_vertical_period(strip)

    n_periods_in_strip = max(2, (sh - 6) // period)
    tile_h = n_periods_in_strip * period
    y_start = max(0, (sh - tile_h) // 2)
    base_band = strip[y_start:y_start + tile_h, :].copy()

    blend_v = min(4, period // 3)
    if y_start >= blend_v and (y_start + tile_h + blend_v) <= sh:
        extra_top = strip[y_start - blend_v:y_start, :]
        extra_bot = strip[y_start + tile_h:y_start + tile_h + blend_v, :]
        alpha = np.linspace(0.0, 1.0, blend_v, dtype=np.float32)[:, None, None]
        base_band[:blend_v] = base_band[:blend_v] * (0.5 + 0.5 * alpha) + extra_bot * (0.5 - 0.5 * alpha)
        base_band[-blend_v:] = base_band[-blend_v:] * (1.0 - 0.5 * alpha) + extra_top * (0.5 * alpha)

    # Daha sıkı, net yatay tüvit örgü ritmi (1.35x ölçek -> uzaktan bile belirgin yatay benekler)
    scale = 1.35
    bh_up = max(32, int(round(tile_h * scale)))
    n_tiles_y = max(8, int(round(out_size / bh_up)))
    row_h = out_size / n_tiles_y
    bw_up = int(round(sw * (row_h / tile_h)))

    pil_b = Image.fromarray(np.clip(base_band, 0, 255).astype(np.uint8), mode="RGB")
    up_band = np.asarray(
        pil_b.resize((bw_up, int(round(row_h))), Image.Resampling.LANCZOS),
        dtype=np.float32,
    )
    uh, uw, _ = up_band.shape

    rows_out = []
    pw = min(uw // 2, 168)
    step_x = int(pw * 0.56)
    wx = make_cosine_window_2d(uh, pw, feather_y=0, feather_x=int(pw * 0.34))[:, :, None]

    for r in range(n_tiles_y):
        row_canvas = np.zeros((uh, out_size, 3), dtype=np.float32)
        row_weight = np.zeros((uh, out_size, 1), dtype=np.float32)
        n_cols = int(math.ceil(out_size / step_x)) + 1
        x_phase = int(rng.integers(0, out_size))
        for c in range(n_cols):
            sx = int(rng.integers(0, max(1, uw - pw)))
            patch = up_band[:, sx:sx + pw].copy()
            if rng.random() < 0.5:
                patch = patch[:, ::-1, :]
            tx = (x_phase + c * step_x + int(rng.integers(-11, 12))) % out_size
            xs = (np.arange(pw) + tx) % out_size
            row_canvas[:, xs] += patch * wx
            row_weight[:, xs] += wx
        row_img = row_canvas / np.maximum(row_weight, 1e-6)
        rows_out.append(row_img)

    stacked = np.concatenate(rows_out, axis=0)
    if stacked.shape[0] != out_size:
        pil_st = Image.fromarray(np.clip(stacked, 0, 255).astype(np.uint8), mode="RGB")
        stacked = np.asarray(pil_st.resize((out_size, out_size), Image.Resampling.LANCZOS), dtype=np.float32)

    src_std = up_band.std(axis=(0, 1), keepdims=True)
    res_std = stacked.std(axis=(0, 1), keepdims=True) + 1e-6
    res_mean = stacked.mean(axis=(0, 1), keepdims=True)
    stacked = res_mean + (stacked - res_mean) * np.clip(src_std / res_std, 0.96, 1.30)

    return np.clip(stacked, 0.0, 255.0)


def calibrate_tweed_albedo(raw_rgb: np.ndarray, cfg: dict) -> tuple[np.ndarray, np.ndarray]:
    """
    Kırçıllı tüvit dokusunu krem ana zemin (#E6DEC9) + yüksek kontrastlı yatay koyu
    dokuma beneklerine kalibre eder; uzaktan bakıldığında bile örgü net seçilir.
    """
    cream_rgb = hex_to_rgb(cfg["cream_hex"])
    accent_rgb = hex_to_rgb(cfg["accent_hex"])

    lum = 0.299 * raw_rgb[:, :, 0] + 0.587 * raw_rgb[:, :, 1] + 0.114 * raw_rgb[:, :, 2]
    # Yerel ortalama farkı ile koyu benek vs krem zemin maskesi çıkar
    low = gaussian_filter(lum, sigma=24.0, mode="wrap")
    rel = lum - low
    std = float(rel.std()) + 1e-6
    z = rel / std  # negatif = koyu tüvit ilmeği, pozitif = krem zemin ipliği

    # Keskin S-eğrisi ile koyu yatay beneklerin kontrastını belirginleştir
    # (uzaktan mipmap altında bile silikleşmeden okunması için)
    fleck = 1.0 / (1.0 + np.exp((z + 0.12) * 1.95))  # 0 = saf krem, 1 = saf koyu benek

    # İplik içi mikro dokuma kabartması (hem krem hem koyu ilmek üzerinde gerçek lif derinliği)
    fine = lum - gaussian_filter(lum, sigma=2.8, mode="wrap")
    fine_z = np.clip(fine / (float(fine.std()) + 1e-6), -2.4, 2.4)
    micro_shade = np.clip(1.0 + fine_z * 0.16, 0.68, 1.24)

    # Koyu benekler etrafında hafif örgü oyuk gölgesi
    rgb = (
        cream_rgb[None, None, :] * (1.0 - fleck[:, :, None])
        + accent_rgb[None, None, :] * fleck[:, :, None]
    ) * micro_shade[:, :, None]

    # Yatay ilmek keskinliğini destekleyen hafif kontrast vurgusu
    rgb = np.clip(rgb, 0.0, 255.0)

    # Yükseklik haritası: kalın krem kabartma iplikleri + koyu çukur/atkı geçişleri + ince lif
    height = np.clip(0.52 + (0.5 - fleck) * 0.34 + fine_z * 0.18, 0.0, 1.0)
    return rgb, height


def periodic_sobel(field: np.ndarray):
    """Periyodik (seamless) Sobel türevleri — kenar dikişi oluşmaz."""
    p = np.pad(field, 1, mode="wrap")
    gx = (
        -1.0 * p[:-2, :-2] + 1.0 * p[:-2, 2:]
        - 2.0 * p[1:-1, :-2] + 2.0 * p[1:-1, 2:]
        - 1.0 * p[2:, :-2] + 1.0 * p[2:, 2:]
    )
    gy = (
        -1.0 * p[:-2, :-2] - 2.0 * p[:-2, 1:-1] - 1.0 * p[:-2, 2:]
        + 1.0 * p[2:, :-2] + 2.0 * p[2:, 1:-1] + 1.0 * p[2:, 2:]
    )
    return gx, gy


def generate_normal_and_roughness(height: np.ndarray, kind: str):
    """
    Yüksek kontrastlı, standart sapma normalize çok ölçekli:
      - OpenGL/glTF Tangent-Space Normal Map (R=+X, G=+Y, B=+Z)
      - Mikro gölgeli Fiziksel Roughness Map (Three.js roughness=0.92 ile çarpılarak
        iplik tepeleri ~0.78, derin oyuklar ~0.95+ olacak şekilde [0.82 .. 1.00])
    üretir.
    """
    h = height.astype(np.float32)
    h = (h - h.mean()) / (float(h.std()) + 1e-6)

    # 3 ölçekli bukle/tüvit kabartması: kaba düğüm + orta ilmek + ince iplik lifi
    h_macro = gaussian_filter(h, sigma=2.8, mode="wrap")
    h_mid = gaussian_filter(h, sigma=1.3, mode="wrap")
    h_fine = gaussian_filter(h, sigma=0.55, mode="wrap")

    gx_m, gy_m = periodic_sobel(h_macro)
    gx_d, gy_d = periodic_sobel(h_mid)
    gx_f, gy_f = periodic_sobel(h_fine)

    # Güçlü, dokunulabilir bukle/tüvit kabartması (Three.js normalScale 1.4 ile net derinlik)
    strength = 1.65 if kind == "tweed" else 1.50
    gx = (0.34 * gx_m + 0.44 * gx_d + 0.22 * gx_f) * strength
    gy = (0.34 * gy_m + 0.44 * gy_d + 0.22 * gy_f) * strength

    nx = -gx
    ny = gy  # OpenGL +Y yukarı
    nz = np.ones_like(h, dtype=np.float32) * 1.15
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    nx *= inv_len
    ny *= inv_len
    nz *= inv_len

    normal_rgb = np.stack(
        [(nx * 0.5 + 0.5) * 255.0, (ny * 0.5 + 0.5) * 255.0, (nz * 0.5 + 0.5) * 255.0],
        axis=-1,
    )
    normal_u8 = np.clip(normal_rgb, 0, 255).astype(np.uint8)

    # Mikro gölgeli Roughness haritası:
    # İplik tepeleri ~0.82 (yumuşak tüy/sheen yakalar), derin ilmek oyukları ~1.00 (tam mat)
    h_norm = np.clip(0.5 + h_mid * 0.30 + (h_fine - h_mid) * 0.22, 0.0, 1.0)
    rough = 1.00 - h_norm * 0.20  # [0.80 .. 1.00], mean ~0.90 (mat.roughness=0.92 ile ~0.83..0.92)
    rough_u8 = np.clip(rough * 255.0, 0, 255).astype(np.uint8)

    return normal_u8, rough_u8


def main():
    src_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/home/antigravity/upload/10f86cd2-db87-479e-afca-5c47443821b6/IMG-20261212-WA0016.jpg")
    repo_root = Path(__file__).resolve().parent.parent.parent
    out_dir = repo_root / "3d-kaynaklar" / "textures" / "ekol"
    out_dir.mkdir(parents=True, exist_ok=True)

    full_img = Image.open(src_path).convert("RGB")
    full_arr = np.asarray(full_img, dtype=np.float32)

    manifest = []
    preview_tiles = []

    for idx, (fid, label, code, series, slot, strip_num, box, kind, tilt, cfg) in enumerate(FABRIC_SPECS):
        strip = extract_clean_strip(full_arr, box, tilt)
        if kind == "boucle":
            raw_albedo = synthesize_boucle_seamless(strip, seed=100 + idx, out_size=OUT_SIZE)
            albedo_arr, height = calibrate_boucle_albedo(raw_albedo, cfg)
            preview_hex = cfg["base_hex"]
        else:
            raw_albedo = synthesize_tweed_seamless(strip, seed=200 + idx, out_size=OUT_SIZE)
            albedo_arr, height = calibrate_tweed_albedo(raw_albedo, cfg)
            preview_hex = cfg["preview_hex"]

        albedo_img = Image.fromarray(np.clip(albedo_arr, 0, 255).astype(np.uint8), mode="RGB")
        # Hafif dokuma keskinliği (renk tonunu bozmadan)
        albedo_img = ImageEnhance.Sharpness(albedo_img).enhance(1.18)
        albedo_final = np.asarray(albedo_img, dtype=np.float32)

        normal_u8, rough_u8 = generate_normal_and_roughness(height, kind)

        albedo_p = out_dir / f"{fid}_albedo.jpg"
        normal_p = out_dir / f"{fid}_normal.jpg"
        rough_p = out_dir / f"{fid}_roughness.jpg"

        albedo_img.save(albedo_p, format="JPEG", quality=94, optimize=True)
        Image.fromarray(normal_u8, mode="RGB").save(normal_p, format="JPEG", quality=94, optimize=True)
        Image.fromarray(rough_u8, mode="L").save(rough_p, format="JPEG", quality=92, optimize=True)

        mean_rgb = albedo_final.mean(axis=(0, 1)).astype(int)
        meas_hex = "#{:02X}{:02X}{:02X}".format(int(mean_rgb[0]), int(mean_rgb[1]), int(mean_rgb[2]))
        seam_x = float(np.abs(albedo_final[:, 0] - albedo_final[:, -1]).mean())
        seam_y = float(np.abs(albedo_final[0, :] - albedo_final[-1, :]).mean())
        norm_std = float(normal_u8[:, :, 0].std())

        manifest.append({
            "id": fid,
            "ad": label,
            "kod": code,
            "seri": series,
            "slot": slot,
            "serit": strip_num,
            "preview_color": preview_hex,
            "measured_hex": meas_hex,
            "sheen_color": cfg["sheen_hex"],
            "albedo": f"3d-kaynaklar/textures/ekol/{fid}_albedo.jpg",
            "normal": f"3d-kaynaklar/textures/ekol/{fid}_normal.jpg",
            "roughness": f"3d-kaynaklar/textures/ekol/{fid}_roughness.jpg",
        })
        preview_tiles.append((fid, albedo_img))
        print(
            f"[OK] {fid:25s} | {code} | {slot:12s} | target={preview_hex} meas={meas_hex} "
            f"| normStd={norm_std:4.1f} | seamX={seam_x:4.1f} seamY={seam_y:4.1f}"
        )

    with open(out_dir / "ekol_kumas_manifest.json", "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
        f.write("\n")

    # 3x3 Contact sheet (her karoda 2x2 döşeli seamless doğrulaması)
    cell = 340
    sheet = Image.new("RGB", (cell * 3, cell * 3), (245, 243, 238))
    for i, (fid, im) in enumerate(preview_tiles):
        r, c = divmod(i, 3)
        half = im.resize((cell // 2, cell // 2), Image.Resampling.LANCZOS)
        tile2x2 = Image.new("RGB", (cell, cell))
        for ty in (0, cell // 2):
            for tx in (0, cell // 2):
                tile2x2.paste(half, (tx, ty))
        sheet.paste(tile2x2, (c * cell, r * cell))

    art_dir = Path("/home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/5d961a9b-6b6e-4e8a-b75e-424c2a504ebd")
    sheet_path = art_dir / "ekol_9_fabrics_2x2_seamless.png"
    sheet.save(sheet_path)
    print("Saved calibrated 2x2 tiled seamless contact sheet:", sheet_path)


if __name__ == "__main__":
    main()
