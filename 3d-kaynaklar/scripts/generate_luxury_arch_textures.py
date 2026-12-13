#!/usr/bin/env python3
"""
İnci Home — Lüks Katalog Mimarisi PBR Doku Üreticisi
Çıktı Klasörü: yapilacak/textures/ekol/

Üretilen Dokular:
1. arch_marble_bookmatch_{albedo,normal,roughness}.jpg (2048x1024)
   - Ortadan ayna simetrili (Bookmatch) sıcak krem-beyaz / altın-gri damarlı Calacatta mermer
2. arch_walnut_parquet_{albedo,normal,roughness}.jpg (1024x1024 seamless)
   - Koyu ceviz lamine parke (Roughness ~0.28 merkezli, derz & ahşap damar yansımalı)
3. arch_walnut_slat_{albedo,normal,roughness}.jpg (1024x1024 seamless)
   - Dikey Amerikan cevizi duvar çıta ahşabı
4. arch_classic_rug_{albedo,normal,roughness}.jpg (1024x1024)
   - Çok katmanlı kenar bordürlü, açık krem-bej klasik motifli dokuma salon halısı
5. arch_garden_backdrop.jpg (2048x1024)
   - Pencere dışı gün ışıklı yeşil bahçe / villa peyzaj arka planı (gri boşluğu ortadan kaldırır)
"""

import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter
from scipy.ndimage import gaussian_filter


def periodic_fbm(h: int, w: int, octaves: list, seed: int = 42) -> np.ndarray:
    """Periyodik (seamless) çok oktavlı yumuşak gürültü alanı [0..1]."""
    rng = np.random.default_rng(seed)
    acc = np.zeros((h, w), dtype=np.float32)
    w_sum = 0.0
    for sigma_y, sigma_x, weight in octaves:
        noise = rng.standard_normal((h, w)).astype(np.float32)
        layer = gaussian_filter(noise, sigma=(sigma_y, sigma_x), mode="wrap")
        std = float(layer.std()) + 1e-6
        acc += (layer / std) * weight
        w_sum += weight
    acc /= max(w_sum, 1e-6)
    lo, hi = np.percentile(acc, [1.5, 98.5])
    return np.clip((acc - lo) / max(hi - lo, 1e-6), 0.0, 1.0)


def height_to_normal_u8(height: np.ndarray, strength: float = 2.0, wrap: bool = True) -> np.ndarray:
    """OpenGL (+Y yukarı) tangent-space normal map üretir."""
    mode = "wrap" if wrap else "edge"
    p = np.pad(height.astype(np.float32), 1, mode=mode)
    gx = (
        -1.0 * p[:-2, :-2] + 1.0 * p[:-2, 2:]
        - 2.0 * p[1:-1, :-2] + 2.0 * p[1:-1, 2:]
        - 1.0 * p[2:, :-2] + 1.0 * p[2:, 2:]
    ) * strength
    gy = (
        -1.0 * p[:-2, :-2] - 2.0 * p[:-2, 1:-1] - 1.0 * p[:-2, 2:]
        + 1.0 * p[2:, :-2] + 2.0 * p[2:, 1:-1] + 1.0 * p[2:, 2:]
    ) * strength
    nx = -gx
    ny = gy
    nz = np.ones_like(height, dtype=np.float32)
    inv_l = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    rgb = np.stack(
        [(nx * inv_l * 0.5 + 0.5) * 255.0, (ny * inv_l * 0.5 + 0.5) * 255.0, (nz * inv_l * 0.5 + 0.5) * 255.0],
        axis=-1,
    )
    return np.clip(rgb, 0, 255).astype(np.uint8)


def generate_bookmatch_marble(out_dir: Path):
    """2048x1024 ortadan simetrik (Bookmatch) Calacatta Gold / Warm Ivory mermer."""
    H, W_half = 1024, 1024
    yy, xx = np.mgrid[0:H, 0:W_half].astype(np.float32)
    yn = yy / H
    xn = xx / W_half

    # Organik akışkan mermer türbülansı (domain warping)
    warp1 = periodic_fbm(H, W_half, [(95, 95, 1.0), (42, 42, 0.55), (16, 16, 0.25)], seed=11)
    warp2 = periodic_fbm(H, W_half, [(75, 75, 1.0), (28, 28, 0.50), (10, 10, 0.22)], seed=23)
    fine = periodic_fbm(H, W_half, [(14, 14, 0.6), (5, 5, 0.4), (2, 2, 0.2)], seed=37)

    # Çapraz doğal damar koordinatı (V şeklinde ortada birleşip kitap gibi açılır!)
    phase_main = (xn * 2.15 + yn * 1.45) * math.pi * 2.0 + (warp1 - 0.5) * 6.8 + (warp2 - 0.5) * 2.4
    vein_primary = np.exp(-((np.sin(phase_main)) ** 2) * 28.0)

    # İkincil ince sıcak altın/taupe kılcal damarlar
    phase_sec = (xn * 3.8 + yn * 2.6 + 0.4) * math.pi * 2.0 + (warp2 - 0.5) * 8.2 + (fine - 0.5) * 1.8
    vein_secondary = np.exp(-((np.sin(phase_sec)) ** 2) * 52.0)

    # Yumuşak mermer bulut/gölge geçişi
    cloud = periodic_fbm(H, W_half, [(140, 140, 1.0), (60, 60, 0.5)], seed=51)

    # Renk paleti: sıcak krem-beyaz mermer, sıcak taupe/gri ana damar, altın-bej kılcal damar
    base_ivory = np.array([239.0, 234.0, 224.0], dtype=np.float32)
    warm_cloud = np.array([225.0, 217.0, 204.0], dtype=np.float32)
    vein_charcoal = np.array([134.0, 126.0, 118.0], dtype=np.float32)
    vein_gold = np.array([182.0, 157.0, 122.0], dtype=np.float32)

    half_rgb = base_ivory[None, None, :] * (1.0 - 0.42 * cloud[:, :, None]) + warm_cloud[None, None, :] * (0.42 * cloud[:, :, None])
    # Ana damarlar (hafif kırıklı doğal yoğunluk maskesiyle)
    v_mask1 = np.clip(vein_primary * (0.45 + 0.85 * warp2), 0.0, 1.0)
    v_mask2 = np.clip(vein_secondary * (0.35 + 0.90 * warp1), 0.0, 1.0)

    half_rgb = half_rgb * (1.0 - 0.68 * v_mask1[:, :, None]) + vein_charcoal[None, None, :] * (0.68 * v_mask1[:, :, None])
    half_rgb = half_rgb * (1.0 - 0.55 * v_mask2[:, :, None]) + vein_gold[None, None, :] * (0.55 * v_mask2[:, :, None])

    # İnce kristal/mineral mikro doku
    half_rgb += (fine[:, :, None] - 0.5) * 7.0
    half_rgb = np.clip(half_rgb, 0.0, 255.0)

    # Bookmatch simetrisi: sol plaka + aynalanmış sağ plaka (2048x1024)
    full_rgb = np.concatenate([half_rgb[:, ::-1, :], half_rgb], axis=1)
    # Merkezde zarif 2px saç kılı birleşim çizgisi
    full_rgb[:, W_half - 1:W_half + 1, :] *= 0.88

    # Roughness: cilalı mermer 0.13, mineral damarlar hafif daha mat 0.25
    half_rough = 0.125 + 0.11 * v_mask1 + 0.06 * v_mask2 + (fine - 0.5) * 0.025
    full_rough = np.concatenate([half_rough[:, ::-1], half_rough], axis=1)
    full_rough[:, W_half - 1:W_half + 1] = 0.42
    rough_u8 = np.clip(full_rough * 255.0, 0, 255).astype(np.uint8)

    # Normal: cilalı düz taş + çok hafif damar mikro çukurluğu + merkez derz
    half_h = 0.5 - 0.18 * v_mask1 - 0.10 * v_mask2 + (fine - 0.5) * 0.04
    full_h = np.concatenate([half_h[:, ::-1], half_h], axis=1)
    full_h[:, W_half - 1:W_half + 1] -= 0.35
    normal_u8 = height_to_normal_u8(full_h, strength=0.65, wrap=False)

    Image.fromarray(full_rgb.astype(np.uint8), mode="RGB").save(out_dir / "arch_marble_bookmatch_albedo.jpg", quality=93, optimize=True)
    Image.fromarray(normal_u8, mode="RGB").save(out_dir / "arch_marble_bookmatch_normal.jpg", quality=90, optimize=True)
    Image.fromarray(rough_u8, mode="L").save(out_dir / "arch_marble_bookmatch_roughness.jpg", quality=90, optimize=True)
    print("[OK] Bookmatch Marble (2048x1024) saved.")


def generate_walnut_parquet(out_dir: Path):
    """1024x1024 seamless koyu ceviz lamine parke (Roughness ~0.28 merkezli)."""
    N = 1024
    n_rows = 8  # her şerit 128 px yüksekliğinde (~16 cm genişlik -> 1 karo ≈ 1.28 m)
    row_h = N // n_rows
    rng = np.random.default_rng(77)

    albedo = np.zeros((N, N, 3), dtype=np.float32)
    height = np.full((N, N), 0.72, dtype=np.float32)
    rough = np.full((N, N), 0.27, dtype=np.float32)

    # Sıcak koyu ceviz renk aralığı (lüks Avrupa cevizi)
    walnut_base = np.array([82.0, 54.0, 35.0], dtype=np.float32)
    walnut_dark = np.array([48.0, 30.0, 19.0], dtype=np.float32)
    walnut_warm = np.array([108.0, 74.0, 48.0], dtype=np.float32)

    for r in range(n_rows):
        y0 = r * row_h
        y1 = y0 + row_h
        # Şaşırtmalı (running bond) tahta ek yerleri
        x_joint = int(((r * 373 + 180) % N))
        # Her sırada 2 farklı tahta tonu
        tone_a = rng.uniform(0.88, 1.12)
        tone_b = rng.uniform(0.88, 1.12)

        # Yatay uzun ceviz damarları (x yönünde uzatılmış gürültü)
        grain_long = periodic_fbm(row_h, N, [(4.5, 65.0, 1.0), (1.8, 22.0, 0.55), (0.8, 7.0, 0.25)], seed=200 + r)
        ring_warp = periodic_fbm(row_h, N, [(14.0, 90.0, 1.0), (6.0, 35.0, 0.4)], seed=300 + r)
        yy_loc = np.linspace(0, 1, row_h, dtype=np.float32)[:, None]
        cathedral = 0.5 + 0.5 * np.sin((yy_loc * 5.2 + ring_warp * 3.4) * math.pi * 2.0)
        wood_pat = np.clip(0.55 * grain_long + 0.45 * cathedral, 0.0, 1.0)

        # Tahta ton maskesi (ek yerinden sol/sağ hafif ton farkı)
        xs = np.arange(N)
        plank_mask = (xs < x_joint).astype(np.float32)[None, :]
        tone_map = plank_mask * tone_a + (1.0 - plank_mask) * tone_b

        # Renk sentezi
        row_rgb = (
            walnut_dark[None, None, :] * (1.0 - wood_pat[:, :, None]) * 0.55
            + walnut_base[None, None, :] * 0.55
            + walnut_warm[None, None, :] * (wood_pat[:, :, None] ** 1.3) * 0.45
        ) * tone_map[:, :, None]

        # İnce ahşap gözenekleri
        pores = periodic_fbm(row_h, N, [(0.7, 9.0, 1.0)], seed=400 + r)
        pore_mask = np.clip((0.35 - pores) * 2.4, 0.0, 1.0)
        row_rgb *= (1.0 - 0.22 * pore_mask[:, :, None])

        # Yatay ve dikey V-derz (parke birleşim oluğu)
        row_h_arr = 0.72 + (wood_pat - 0.5) * 0.14 - pore_mask * 0.16
        row_r_arr = 0.255 + (1.0 - wood_pat) * 0.045 + pore_mask * 0.095  # merkez ~0.28!

        # Üst ve alt yatay tahta derzi (3px yumuşak pah)
        for dy, factor in ((0, 0.42), (1, 0.68), (2, 0.88), (row_h - 1, 0.42), (row_h - 2, 0.68), (row_h - 3, 0.88)):
            row_rgb[dy, :, :] *= factor
            row_h_arr[dy, :] -= (1.0 - factor) * 0.55
            row_r_arr[dy, :] = np.maximum(row_r_arr[dy, :], 0.55)

        # Dikey ek yeri derzi
        for dx, factor in ((-2, 0.86), (-1, 0.62), (0, 0.38), (1, 0.62), (2, 0.86)):
            jx = (x_joint + dx) % N
            row_rgb[:, jx, :] *= factor
            row_h_arr[:, jx] -= (1.0 - factor) * 0.52
            row_r_arr[:, jx] = np.maximum(row_r_arr[:, jx], 0.55)

        albedo[y0:y1] = np.clip(row_rgb, 0.0, 255.0)
        height[y0:y1] = row_h_arr
        rough[y0:y1] = row_r_arr

    normal_u8 = height_to_normal_u8(height, strength=1.75, wrap=True)
    rough_u8 = np.clip(rough * 255.0, 0, 255).astype(np.uint8)

    Image.fromarray(albedo.astype(np.uint8), mode="RGB").save(out_dir / "arch_walnut_parquet_albedo.jpg", quality=93, optimize=True)
    Image.fromarray(normal_u8, mode="RGB").save(out_dir / "arch_walnut_parquet_normal.jpg", quality=92, optimize=True)
    Image.fromarray(rough_u8, mode="L").save(out_dir / "arch_walnut_parquet_roughness.jpg", quality=90, optimize=True)
    print(f"[OK] Dark Walnut Parquet (1024x1024, mean rough={rough.mean():.2f}) saved.")


def generate_walnut_slat(out_dir: Path):
    """1024x1024 seamless dikey Amerikan cevizi duvar çıta ahşabı."""
    N = 1024
    # Dikey uzun lifli sıcak ceviz (y yönünde uzatılmış)
    grain = periodic_fbm(N, N, [(75.0, 5.5, 1.0), (26.0, 2.0, 0.55), (8.0, 0.8, 0.25)], seed=512)
    warp = periodic_fbm(N, N, [(95.0, 16.0, 1.0), (32.0, 6.0, 0.45)], seed=523)
    xx = np.linspace(0, 1, N, dtype=np.float32)[None, :]
    rings = 0.5 + 0.5 * np.sin((xx * 7.5 + warp * 3.0) * math.pi * 2.0)
    pat = np.clip(0.58 * grain + 0.42 * rings, 0.0, 1.0)

    c_dark = np.array([62.0, 40.0, 25.0], dtype=np.float32)
    c_mid = np.array([96.0, 65.0, 42.0], dtype=np.float32)
    c_light = np.array([128.0, 89.0, 58.0], dtype=np.float32)

    rgb = c_dark[None, None, :] * (1.0 - pat[:, :, None]) * 0.5 + c_mid[None, None, :] * 0.5 + c_light[None, None, :] * (pat[:, :, None] ** 1.4) * 0.45
    rgb = np.clip(rgb, 0.0, 255.0)

    rough = np.clip(0.34 + (1.0 - pat) * 0.14, 0.28, 0.52)
    normal_u8 = height_to_normal_u8(pat, strength=1.35, wrap=True)

    Image.fromarray(rgb.astype(np.uint8), mode="RGB").save(out_dir / "arch_walnut_slat_albedo.jpg", quality=92, optimize=True)
    Image.fromarray(normal_u8, mode="RGB").save(out_dir / "arch_walnut_slat_normal.jpg", quality=90, optimize=True)
    Image.fromarray((rough * 255.0).astype(np.uint8), mode="L").save(out_dir / "arch_walnut_slat_roughness.jpg", quality=90, optimize=True)
    print("[OK] Walnut Slat Wood (1024x1024) saved.")


def generate_classic_bordered_rug(out_dir: Path):
    """1024x1024 kenar bordürlü, açık krem-bej klasik motifli dokuma salon halısı."""
    N = 1024
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    u = xx / (N - 1)  # 0..1
    v = yy / (N - 1)  # 0..1

    # Kenardan uzaklık (bordür çerçevesi için)
    du = np.minimum(u, 1.0 - u)
    dv = np.minimum(v, 1.0 - v)
    edge = np.minimum(du, dv)  # 0 kenar, 0.5 merkez

    # İnce dokuma ilmek dokusu + yumuşak vintage silikleşme (distressed luxury rug)
    weave_x = 0.5 + 0.5 * np.sin(xx * math.pi * 0.65)
    weave_y = 0.5 + 0.5 * np.sin(yy * math.pi * 0.90)
    pile = periodic_fbm(N, N, [(2.4, 2.4, 0.6), (0.9, 0.9, 0.4)], seed=601)
    vintage = periodic_fbm(N, N, [(48.0, 48.0, 1.0), (18.0, 18.0, 0.5)], seed=612)

    # Sıcak krem-bej halı renk paleti
    cream_field = np.array([224.0, 215.0, 198.0], dtype=np.float32)  # ana krem-bej zemin
    sand_border = np.array([197.0, 184.0, 162.0], dtype=np.float32)  # dış bordür bant rengi
    taupe_motif = np.array([162.0, 146.0, 124.0], dtype=np.float32)  # klasik kabartma motif
    warm_line = np.array([138.0, 122.0, 102.0], dtype=np.float32)    # zarif çift çerçeve çizgisi

    rgb = np.broadcast_to(cream_field, (N, N, 3)).copy()
    motif_h = np.zeros((N, N), dtype=np.float32)

    # 1) Dış bordür kuşağı (edge in [0.015, 0.105])
    outer_band = (edge >= 0.014) & (edge <= 0.105)
    rgb[outer_band] = rgb[outer_band] * 0.42 + sand_border * 0.58

    # Çift mimari çerçeve çizgileri (dış & iç kenar bordür hatları)
    frame_lines = (
        ((edge >= 0.012) & (edge <= 0.022))
        | ((edge >= 0.098) & (edge <= 0.108))
        | ((edge >= 0.122) & (edge <= 0.129))
    )
    rgb[frame_lines] = rgb[frame_lines] * 0.25 + warm_line * 0.75
    motif_h[frame_lines] += 0.35

    # Bordür içi klasik geometrik/baklava tekrar motifi (edge in [0.032, 0.088])
    in_border_motif = (edge >= 0.032) & (edge <= 0.088)
    b_pat = (
        np.cos(u * math.pi * 44.0) * np.cos(v * math.pi * 44.0)
        + 0.45 * np.cos((u + v) * math.pi * 44.0)
    )
    b_mask = np.clip((b_pat - 0.15) * 1.4, 0.0, 1.0) * in_border_motif.astype(np.float32)
    rgb = rgb * (1.0 - 0.58 * b_mask[:, :, None]) + taupe_motif[None, None, :] * (0.58 * b_mask[:, :, None])
    motif_h += b_mask * 0.25

    # 2) İç alan (edge > 0.138): Zarif klasik madalyon + damask kafes motifi (vintage yumuşak kontrast)
    cx = (u - 0.5) * 2.0
    cy = (v - 0.5) * 2.0
    r_ell = np.sqrt((cx * 1.05) ** 2 + (cy * 1.25) ** 2)
    theta = np.arctan2(cy, cx)

    # Klasik merkez madalyon (8 yapraklı zarif rozet)
    petal = 0.28 + 0.055 * np.cos(8.0 * theta) + 0.025 * np.cos(16.0 * theta)
    medallion_ring = np.exp(-((r_ell - petal) ** 2) * 320.0) + 0.7 * np.exp(-((r_ell - petal * 0.55) ** 2) * 420.0)
    medallion_core = np.exp(-((r_ell) ** 2) * 38.0) * (0.5 + 0.5 * np.cos(8.0 * theta))

    # İnce klasik damask dolgu deseni (iç alanda çok zarif)
    damask = (
        np.sin(u * math.pi * 22.0) * np.sin(v * math.pi * 22.0)
        * np.cos((u - v) * math.pi * 11.0)
    )
    inner_zone = (edge > 0.142).astype(np.float32)
    damask_mask = np.clip(damask * 1.6, 0.0, 1.0) * inner_zone * (0.35 + 0.55 * vintage)
    med_mask = np.clip((medallion_ring * 0.85 + medallion_core * 0.55) * inner_zone, 0.0, 1.0)

    total_inner = np.clip(med_mask * 0.65 + damask_mask * 0.38, 0.0, 0.72)
    rgb = rgb * (1.0 - total_inner[:, :, None]) + taupe_motif[None, None, :] * (total_inner[:, :, None])
    motif_h += total_inner * 0.30

    # Dokuma hav (pile) ve ince iplik kabartması
    woven_tex = 0.55 * pile + 0.25 * weave_x + 0.20 * weave_y
    rgb *= (0.90 + 0.18 * woven_tex[:, :, None]) * (0.94 + 0.10 * vintage[:, :, None])
    rgb = np.clip(rgb, 0.0, 255.0)

    height = 0.5 * woven_tex + 0.5 * motif_h
    normal_u8 = height_to_normal_u8(height, strength=2.6, wrap=False)
    rough = np.clip(0.84 + (1.0 - woven_tex) * 0.12 - motif_h * 0.04, 0.78, 0.96)
    rough_u8 = (rough * 255.0).astype(np.uint8)

    Image.fromarray(rgb.astype(np.uint8), mode="RGB").save(out_dir / "arch_classic_rug_albedo.jpg", quality=93, optimize=True)
    Image.fromarray(normal_u8, mode="RGB").save(out_dir / "arch_classic_rug_normal.jpg", quality=91, optimize=True)
    Image.fromarray(rough_u8, mode="L").save(out_dir / "arch_classic_rug_roughness.jpg", quality=90, optimize=True)
    print("[OK] Classic Bordered Cream-Beige Rug (1024x1024) saved.")


def generate_garden_backdrop(out_dir: Path):
    """2048x1024 pencere dışı gün ışıklı, yumuşak bokeh derinlikli Akdeniz bahçesi peyzajı."""
    H, W = 1024, 2048
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    yn = yy / H  # 0 = üst (gökyüzü), 1 = alt (çim/bahçe)
    xn = xx / W

    # 1) Aydınlık sıcak-mavi/gün ışığı gökyüzü gradyanı + yumuşak bulutlar
    sky_top = np.array([156.0, 198.0, 232.0], dtype=np.float32)
    sky_hor = np.array([235.0, 240.0, 236.0], dtype=np.float32)
    t_sky = np.clip(yn / 0.58, 0.0, 1.0) ** 0.75
    img = sky_top[None, None, :] * (1.0 - t_sky[:, :, None]) + sky_hor[None, None, :] * t_sky[:, :, None]

    clouds = periodic_fbm(H, W, [(45, 110, 1.0), (18, 45, 0.5)], seed=701)
    cloud_mask = np.clip((clouds - 0.45) * 2.2, 0.0, 1.0) * (1.0 - np.clip(yn / 0.52, 0.0, 1.0))
    img = img * (1.0 - 0.55 * cloud_mask[:, :, None]) + np.array([252.0, 250.0, 244.0])[None, None, :] * (0.55 * cloud_mask[:, :, None])

    # Sıcak gün ışığı parıltısı (sağ-üstten hafif güneş halesi)
    sun_d = np.sqrt(((xn - 0.68) * 1.4) ** 2 + ((yn - 0.22) * 1.8) ** 2)
    sun_glow = np.exp(-(sun_d ** 2) * 5.5)
    img += np.array([45.0, 40.0, 26.0])[None, None, :] * sun_glow[:, :, None]

    # 2) Uzak bahçe ağaç siluetleri (yumuşak atmosferik yeşil)
    tree_noise_far = periodic_fbm(H, W, [(28, 38, 1.0), (12, 16, 0.5)], seed=712)
    horizon_far = 0.44 + 0.09 * np.sin(xn * math.pi * 6.0) + 0.07 * np.cos(xn * math.pi * 13.0 + 0.8) + (tree_noise_far - 0.5) * 0.14
    far_mask = np.clip((yn - horizon_far) * 32.0, 0.0, 1.0)
    far_green = np.array([96.0, 128.0, 88.0], dtype=np.float32) * (0.82 + 0.35 * tree_noise_far[:, :, None])
    img = img * (1.0 - far_mask[:, :, None]) + far_green * far_mask[:, :, None]

    # 3) Orta plan zengin villa bahçesi ağaçları / zeytin & selvi yaprakları
    foliage_mid = periodic_fbm(H, W, [(16, 18, 1.0), (7, 7, 0.65), (3, 3, 0.35)], seed=725)
    # Birkaç doğal selvi & geniş taçlı bahçe ağacı
    canopy = 0.56 - 0.18 * np.exp(-((xn - 0.18) / 0.11) ** 2) \
                  - 0.26 * np.exp(-((xn - 0.36) / 0.055) ** 2) \
                  - 0.20 * np.exp(-((xn - 0.56) / 0.12) ** 2) \
                  - 0.28 * np.exp(-((xn - 0.78) / 0.065) ** 2) \
                  - 0.18 * np.exp(-((xn - 0.92) / 0.10) ** 2) \
                  + (foliage_mid - 0.5) * 0.15
    mid_mask = np.clip((yn - canopy) * 28.0, 0.0, 1.0)

    leaf_dark = np.array([48.0, 82.0, 44.0], dtype=np.float32)
    leaf_sun = np.array([134.0, 168.0, 88.0], dtype=np.float32)
    sun_dapple = np.clip(foliage_mid ** 1.15, 0.0, 1.0)
    mid_rgb = leaf_dark[None, None, :] * (1.0 - sun_dapple[:, :, None]) + leaf_sun[None, None, :] * sun_dapple[:, :, None]
    img = img * (1.0 - mid_mask[:, :, None]) + mid_rgb * mid_mask[:, :, None]

    # 4) Alt ön plan gün ışıklı çim ve bahçe çalıları
    lawn_line = 0.76 + 0.03 * np.sin(xn * math.pi * 5.0)
    lawn_mask = np.clip((yn - lawn_line) * 18.0, 0.0, 1.0)
    grass_tex = periodic_fbm(H, W, [(10, 28, 1.0), (4, 12, 0.5)], seed=739)
    lawn_rgb = np.array([108.0, 144.0, 72.0], dtype=np.float32) * (0.82 + 0.36 * grass_tex[:, :, None])
    img = img * (1.0 - lawn_mask[:, :, None]) + lawn_rgb * lawn_mask[:, :, None]

    # Fotoğrafik alan derinliği (yumuşak dış manzara bokeh'i — pencereden gerçekçi görünüm)
    pil_im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), mode="RGB")
    pil_im = pil_im.filter(ImageFilter.GaussianBlur(radius=3.5))
    pil_im.save(out_dir / "arch_garden_backdrop.jpg", quality=90, optimize=True)
    print("[OK] Sunlit Green Garden Backdrop (2048x1024) saved.")


def main():
    repo_root = Path(__file__).resolve().parent.parent.parent
    out_dir = repo_root / "yapilacak" / "textures" / "ekol"
    out_dir.mkdir(parents=True, exist_ok=True)

    generate_bookmatch_marble(out_dir)
    generate_walnut_parquet(out_dir)
    generate_walnut_slat(out_dir)
    generate_classic_bordered_rug(out_dir)
    generate_garden_backdrop(out_dir)
    print(f"\nAll luxury architectural textures generated in: {out_dir}")


if __name__ == "__main__":
    main()
