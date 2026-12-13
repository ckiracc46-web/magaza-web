#!/usr/bin/env python3
"""
İnci Home — Ekol Koleksiyonu Seamless 1024x1024 PBR Kumaş Doku Üreticisi
Kaynak: Kumaş kartelası fotoğrafı (9 yatay şerit: 5 Düz Bukle + 4 Kırçıllı Tüvit)
Çıktı : 3d-kaynaklar/textures/ekol/<isim>_{albedo,normal,roughness}.jpg (1024x1024)
"""

import json
import math
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter
from scipy.ndimage import gaussian_filter, rotate as nd_rotate

OUT_SIZE = 1024

# El ile görsel olarak doğrulanmış 9 şerit iç örnekleme kutuları (gölge/kat çizgileri hariç)
# (id, label, series, slot, strip_index, (x0, y0, x1, y1), kind, tilt_deg)
FABRIC_SPECS = [
    ("01_Krem_Bukle",           "Krem Bukle",           "Düz Bukle", "Kumas_Ana",    1, (64,  18, 518,  72), "boucle",  1.2),
    ("02_Vizon_Bukle",          "Vizon Bukle",          "Düz Bukle", "Kumas_Ana",    3, (64, 232, 518, 296), "boucle",  1.0),
    ("03_Taba_Bukle",           "Taba Bukle",           "Düz Bukle", "Kumas_Ana",    5, (64, 470, 518, 530), "boucle",  0.8),
    ("04_Toprak_Kahve_Bukle",   "Toprak Kahve Bukle",   "Düz Bukle", "Kumas_Ana",    7, (64, 698, 518, 760), "boucle",  0.4),
    ("05_Adacayi_Yesili_Bukle", "Adaçayı Yeşili Bukle", "Düz Bukle", "Kumas_Ana",    9, (64, 922, 518, 1004),"boucle", -0.4),
    ("06_Krem_Vizon_Tuvit",     "Krem Vizon Tüvit",     "Kırçıllı Tüvit", "Kumas_Kombin", 2, (64, 118, 518, 170), "tweed",  1.8),
    ("07_Krem_Taba_Tuvit",      "Krem Taba Tüvit",      "Kırçıllı Tüvit", "Kumas_Kombin", 4, (64, 352, 518, 408), "tweed",  1.0),
    ("08_Krem_KoyuKahve_Tuvit", "Krem Koyu Kahve Tüvit","Kırçıllı Tüvit", "Kumas_Kombin", 6, (64, 588, 518, 642), "tweed",  0.9),
    ("09_Krem_Yesil_Tuvit",     "Krem Yeşil Tüvit",     "Kırçıllı Tüvit", "Kumas_Kombin", 8, (64, 810, 518, 864), "tweed", -1.4),
]


def flatten_lighting(patch: np.ndarray, sigma_y: float = 16.0, sigma_x: float = 44.0) -> np.ndarray:
    """Kumaş şeridindeki düşük frekanslı ışık/vinyet eğimini temizler, gerçek ortalama rengi korur."""
    arr = patch.astype(np.float32)
    mean_rgb = arr.mean(axis=(0, 1), keepdims=True)
    smooth = np.empty_like(arr)
    for c in range(3):
        smooth[:, :, c] = gaussian_filter(arr[:, :, c], sigma=(sigma_y, sigma_x), mode="reflect")
    # Sadece düşük frekanslı aydınlatma farkını telafi et
    out = arr + (mean_rgb - smooth) * 0.88
    return np.clip(out, 0.0, 255.0)


def extract_clean_strip(full_arr: np.ndarray, box, tilt_deg: float) -> np.ndarray:
    x0, y0, x1, y1 = box
    # Döndürme payı ile kes, düzleştir, sonra temiz iç kutuyu al
    pad = 14
    H, W, _ = full_arr.shape
    py0 = max(0, y0 - pad)
    py1 = min(H, y1 + pad)
    px0 = max(0, x0 - pad)
    px1 = min(W, x1 + pad)
    sub = full_arr[py0:py1, px0:px1].astype(np.float32)
    if abs(tilt_deg) > 0.05:
        sub = nd_rotate(sub, angle=-tilt_deg, reshape=False, order=3, mode="reflect")
    # İç bölgeyi al (döndürme kenarlarını kes)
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
    Düz bukle/şönil şeridinden ek yeri belli olmayan (toroidal sarımlı) 1024x1024 doku sentezler.
    İlmek ölçeği: ~2-3 mm gerçek ilmek görünümü (1024px = ~26 cm).
    """
    rng = np.random.default_rng(seed)

    # Doğal ilmek ölçeğine hafif yükseltme (1.55x)
    sh, sw, _ = strip.shape
    scale = 1.55
    pil_s = Image.fromarray(np.clip(strip, 0, 255).astype(np.uint8), mode="RGB")
    up = np.asarray(
        pil_s.resize((int(round(sw * scale)), int(round(sh * scale))), Image.Resampling.LANCZOS),
        dtype=np.float32,
    )
    uh, uw, _ = up.shape

    canvas = np.zeros((out_size, out_size, 3), dtype=np.float32)
    weight = np.zeros((out_size, out_size, 1), dtype=np.float32)

    # Kare/hafif dikdörtgen parçalarla sıkı örtüşmeli toroidal döşeme
    ph = min(uh, 84)
    pw = min(uw // 2, 140)
    step_y = int(ph * 0.56)
    step_x = int(pw * 0.56)
    win = make_cosine_window_2d(ph, pw, feather_y=int(ph * 0.34), feather_x=int(pw * 0.34))[:, :, None]

    # Izgara + organik mikro kaydırma (dikiş ve ızgara tekrarını tamamen yok eder)
    n_rows = int(math.ceil(out_size / step_y)) + 1
    n_cols = int(math.ceil(out_size / step_x)) + 1

    for r in range(n_rows):
        for c in range(n_cols):
            sx = int(rng.integers(0, max(1, uw - pw)))
            sy = int(rng.integers(0, max(1, uh - ph)))
            patch = up[sy:sy + ph, sx:sx + pw].copy()

            # Bukle izotropiktir: rastgele yatay/dikey ayna ile tekrar izini sıfırla
            if rng.random() < 0.5:
                patch = patch[:, ::-1, :]
            if rng.random() < 0.5:
                patch = patch[::-1, :, :]

            # Parça parlaklığını şerit ortalamasına hafifçe sabitle (yamalı görünümü önler)
            p_mean = patch.mean(axis=(0, 1), keepdims=True)
            s_mean = up.mean(axis=(0, 1), keepdims=True)
            patch = np.clip(patch + (s_mean - p_mean) * 0.45, 0, 255)

            ty = (r * step_y + int(rng.integers(-10, 11))) % out_size
            tx = (c * step_x + int(rng.integers(-14, 15))) % out_size

            ys = (np.arange(ph) + ty) % out_size
            xs = (np.arange(pw) + tx) % out_size
            canvas[np.ix_(ys, xs)] += patch * win
            weight[np.ix_(ys, xs)] += win

    result = canvas / np.maximum(weight, 1e-6)

    # Kontrast / mikro iplik keskinliğini orijinal standart sapmayla eşitle
    src_std = up.std(axis=(0, 1), keepdims=True)
    res_std = result.std(axis=(0, 1), keepdims=True) + 1e-6
    res_mean = result.mean(axis=(0, 1), keepdims=True)
    result = res_mean + (result - res_mean) * np.clip(src_std / res_std, 0.92, 1.25)

    return np.clip(result, 0.0, 255.0)


def estimate_vertical_period(strip: np.ndarray, min_p: int = 10, max_p: int = 24) -> int:
    """Tüvit şeridindeki yatay dokuma sırası periyodunu (piksel) otokorelasyonla bulur."""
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
    tam seamless (X ve Y periyot uyumlu) 1024x1024 doku sentezler.
    """
    rng = np.random.default_rng(seed)
    sh, sw, _ = strip.shape
    period = estimate_vertical_period(strip)

    # Şerit içine sığan en büyük tam periyot sayısını (genellikle 3-4 sıra) kullan
    n_periods_in_strip = max(2, (sh - 6) // period)
    tile_h = n_periods_in_strip * period
    y_start = max(0, (sh - tile_h) // 2)
    base_band = strip[y_start:y_start + tile_h, :].copy()

    # Dikey sınır (üst <-> alt) kusursuz geçişi için şerit uçlarını 4px faz-uyumlu harmanla
    blend_v = min(4, period // 3)
    if y_start >= blend_v and (y_start + tile_h + blend_v) <= sh:
        extra_top = strip[y_start - blend_v:y_start, :]
        extra_bot = strip[y_start + tile_h:y_start + tile_h + blend_v, :]
        alpha = np.linspace(0.0, 1.0, blend_v, dtype=np.float32)[:, None, None]
        base_band[:blend_v] = base_band[:blend_v] * (0.5 + 0.5 * alpha) + extra_bot * (0.5 - 0.5 * alpha)
        base_band[-blend_v:] = base_band[-blend_v:] * (1.0 - 0.5 * alpha) + extra_top * (0.5 * alpha)

    # Hedef dikey tekrar: ~1024 px içine 16 tam tüvit bandı (gerçek ~2-3 mm ilmek, ~10 mm şerit aralığı)
    scale = 1.60
    bh_up = max(32, int(round(tile_h * scale)))
    # 1024'ü tam bölen en yakın şerit yüksekliğini seç ki Y=0..1024 tam periyotla kapansın
    n_tiles_y = max(6, int(round(out_size / bh_up)))
    # Dikey ölçeği exact olarak out_size / n_tiles_y yap
    row_h = out_size / n_tiles_y
    bw_up = int(round(sw * (row_h / tile_h)))

    pil_b = Image.fromarray(np.clip(base_band, 0, 255).astype(np.uint8), mode="RGB")
    up_band = np.asarray(
        pil_b.resize((bw_up, int(round(row_h))), Image.Resampling.LANCZOS),
        dtype=np.float32,
    )
    uh, uw, _ = up_band.shape

    # Her yatay sırayı (row) farklı X başlangıcıyla seamless yatay şerit olarak ör
    rows_out = []
    pw = min(uw // 2, 180)
    step_x = int(pw * 0.58)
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
            tx = (x_phase + c * step_x + int(rng.integers(-12, 13))) % out_size
            xs = (np.arange(pw) + tx) % out_size
            row_canvas[:, xs] += patch * wx
            row_weight[:, xs] += wx
        row_img = row_canvas / np.maximum(row_weight, 1e-6)
        rows_out.append(row_img)

    stacked = np.concatenate(rows_out, axis=0)
    # Tam 1024x1024'e yüksek kaliteli hizalama (fark en fazla birkaç pikseldir)
    if stacked.shape[0] != out_size:
        pil_st = Image.fromarray(np.clip(stacked, 0, 255).astype(np.uint8), mode="RGB")
        stacked = np.asarray(pil_st.resize((out_size, out_size), Image.Resampling.LANCZOS), dtype=np.float32)

    # Kontrast eşitleme
    src_std = up_band.std(axis=(0, 1), keepdims=True)
    res_std = stacked.std(axis=(0, 1), keepdims=True) + 1e-6
    res_mean = stacked.mean(axis=(0, 1), keepdims=True)
    stacked = res_mean + (stacked - res_mean) * np.clip(src_std / res_std, 0.94, 1.22)

    return np.clip(stacked, 0.0, 255.0)


def periodic_sobel(gray: np.ndarray):
    """Periyodik (seamless) Sobel türevleri — kenar dikişi oluşmaz."""
    p = np.pad(gray, 1, mode="wrap")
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


def generate_normal_and_roughness(albedo: np.ndarray, kind: str):
    """
    Albedo haritasından periyodik (seamless) çok ölçekli:
      - OpenGL/glTF Tangent-Space Normal Map (R=+X, G=+Y, B=+Z)
      - Fiziksel Bukle/Tüvit Roughness Map (merkez ~0.85, aralık 0.76..0.95)
    üretir.
    """
    gray = (0.299 * albedo[:, :, 0] + 0.587 * albedo[:, :, 1] + 0.114 * albedo[:, :, 2]) / 255.0

    # Çok ölçekli yükseklik alanı: kaba ilmek kabarıklığı + ince iplik lifi
    coarse = gaussian_filter(gray, sigma=2.2, mode="wrap")
    fine = gray - gaussian_filter(gray, sigma=6.0, mode="wrap")
    height = 0.65 * coarse + 0.55 * (fine + 0.5)

    gx_c, gy_c = periodic_sobel(coarse)
    gx_f, gy_f = periodic_sobel(gray)

    strength = 3.8 if kind == "tweed" else 3.2
    nx = -(0.62 * gx_c + 0.38 * gx_f) * strength
    ny = (0.62 * gy_c + 0.38 * gy_f) * strength
    nz = np.ones_like(gray, dtype=np.float32)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    nx *= inv_len
    ny *= inv_len
    nz *= inv_len

    normal_rgb = np.stack(
        [(nx * 0.5 + 0.5) * 255.0, (ny * 0.5 + 0.5) * 255.0, (nz * 0.5 + 0.5) * 255.0],
        axis=-1,
    )
    normal_u8 = np.clip(normal_rgb, 0, 255).astype(np.uint8)

    # Roughness: iplik tepeleri ~0.78, derin oyuklar ~0.94, ortalama ~0.85
    low_bg = gaussian_filter(gray, sigma=9.0, mode="wrap")
    rel = np.clip(0.5 + (gray - low_bg) * 2.6, 0.0, 1.0)
    rough = 0.93 - rel * 0.16  # [0.77 .. 0.93], mean ~0.85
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

    for idx, (fid, label, series, slot, strip_num, box, kind, tilt) in enumerate(FABRIC_SPECS):
        strip = extract_clean_strip(full_arr, box, tilt)
        if kind == "boucle":
            albedo = synthesize_boucle_seamless(strip, seed=100 + idx, out_size=OUT_SIZE)
        else:
            albedo = synthesize_tweed_seamless(strip, seed=200 + idx, out_size=OUT_SIZE)

        # Albedo'ya hafif dokuma netliği
        albedo_img = Image.fromarray(np.clip(albedo, 0, 255).astype(np.uint8), mode="RGB")
        albedo_img = ImageEnhance.Contrast(albedo_img).enhance(1.05)
        albedo_arr = np.asarray(albedo_img, dtype=np.float32)

        normal_u8, rough_u8 = generate_normal_and_roughness(albedo_arr, kind)

        albedo_p = out_dir / f"{fid}_albedo.jpg"
        normal_p = out_dir / f"{fid}_normal.jpg"
        rough_p = out_dir / f"{fid}_roughness.jpg"

        albedo_img.save(albedo_p, format="JPEG", quality=93, optimize=True)
        Image.fromarray(normal_u8, mode="RGB").save(normal_p, format="JPEG", quality=92, optimize=True)
        Image.fromarray(rough_u8, mode="L").save(rough_p, format="JPEG", quality=90, optimize=True)

        mean_rgb = albedo_arr.mean(axis=(0, 1)).astype(int)
        hex_c = "#{:02X}{:02X}{:02X}".format(int(mean_rgb[0]), int(mean_rgb[1]), int(mean_rgb[2]))
        seam_x = float(np.abs(albedo_arr[:, 0] - albedo_arr[:, -1]).mean())
        seam_y = float(np.abs(albedo_arr[0, :] - albedo_arr[-1, :]).mean())

        manifest.append({
            "id": fid,
            "ad": label,
            "seri": series,
            "slot": slot,
            "serit": strip_num,
            "preview_color": hex_c,
            "albedo": f"3d-kaynaklar/textures/ekol/{fid}_albedo.jpg",
            "normal": f"3d-kaynaklar/textures/ekol/{fid}_normal.jpg",
            "roughness": f"3d-kaynaklar/textures/ekol/{fid}_roughness.jpg",
        })
        preview_tiles.append((fid, albedo_img))
        print(f"[OK] {fid:25s} | {slot:12s} | {hex_c} | seamX={seam_x:4.1f} seamY={seam_y:4.1f} | {albedo_p.stat().st_size//1024} KB")

    with open(out_dir / "ekol_kumas_manifest.json", "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
        f.write("\n")

    # 3x3 Contact sheet (her karoda 2x2 döşeli seamless doğrulaması!)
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
    sheet_path = Path("/home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/5d961a9b-6b6e-4e8a-b75e-424c2a504ebd/scratch/ekol_9_fabrics_2x2_seamless.png")
    sheet_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(sheet_path)
    print("Saved 2x2 tiled seamless contact sheet:", sheet_path)


if __name__ == "__main__":
    main()
