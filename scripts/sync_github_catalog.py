#!/usr/bin/env python3
"""
İnci Home — GitHub models/ & renders/ Dinamik Katalog Senkronizasyon Betiği

Taradığı Klasörler:
  - models/<koleksiyon>/*.glb  (gerçek 3D modeller)
  - renders/<koleksiyon>/<urun_slug>/*.(png|jpg|jpeg|webp|mp4)  (render kapakları, galeri & tur videosu)

Ürettiği Dosyalar:
  - data/github-catalog.json   (JSON katalog çıktısı)
  - data/products.js           (window.INCI_CATALOG + window.INCI_GITHUB_CATALOG + window.INCI_PRODUCTS)
"""

import json
import os
import re
import sys
from pathlib import Path

try:
    import numpy as np
    from PIL import Image
    HAS_PIL = True
except Exception:
    HAS_PIL = False

REPO_ROOT = Path(__file__).resolve().parent.parent
MODELS_DIR = REPO_ROOT / "models"
PUBLIC_MODELS_DIR = REPO_ROOT / "public" / "models"
RENDERS_DIR = REPO_ROOT / "renders"
DATA_DIR = REPO_ROOT / "data"

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}
VIDEO_EXTS = {".mp4", ".webm"}

# Türkçe koleksiyon & oda adlandırma sözlüğü (yeni klasörler için otomatik akıllı başlıklandırma)
TR_WORD_MAP = {
    "ekol": "Ekol",
    "okyanus": "Okyanus",
    "pirlanta": "Pırlanta",
    "alyans": "Alyans",
    "yildiz": "Yıldız",
    "atlas": "Atlas",
    "velar": "Velar",
    "bulut": "Bulut",
    "diva": "Diva",
    "zirve": "Zirve",
    "oturma": "Oturma",
    "odasi": "Odası",
    "yemek": "Yemek",
    "yatak": "Yatak",
    "kose": "Köşe",
    "salon": "Salon",
    "grubu": "Grubu",
    "takimi": "Takımı",
    "kanepe": "Kanepe",
    "uclu": "3'lü",
    "berjer": "Berjer",
    "sehpa": "Sehpa",
    "konsol": "Konsol",
    "masa": "Masa",
    "masasi": "Masası",
    "sandalye": "Sandalye",
    "sandalyesi": "Sandalyesi",
    "tv": "TV",
    "unitesi": "Ünitesi",
    "vitrin": "Vitrin",
    "gumusluk": "Gümüşlük",
    "ayna": "Ayna",
}

# Bilinen showroom ürünlerinin zenginleştirilmiş meta verileri (fiyat, takım bilgisi, 3D hotspot/kamera)
CURATED_META = {
    "ekol_oturma_odasi": {
        "roomAlias": "oturma",
        "teamLabel": "3 + 3 + 1 + 1 Takım",
        "cashPrice": 89500,
        "hasCushions": True,
        "pageUrl": "ekol-oturma-urun.html",
        "fallbackCover": "ekoloturmaodası1.jpg",
        "extraGallery": [
            "ekoloturmaodası1.jpg",
            "ekoloturmaodası2.jpg",
            "ekoloturmaodası3.jpg",
            "ekoloturmaodası4.jpg",
        ],
        "description": "Görkem, asalet ve sıcak krem bukle hatların modern-klasik mimariyle buluşması; canlı kumaş konfigüratörü ve 4 parça 3D bilgi noktası.",
        "pieces": [
            {"name": "Ekol 3'lü Kanepe (×2)", "price": 31500, "mat": "Fırınlanmış gürgen iskelet, 35 DNS HR sünger, silinebilir bukle kumaş (Kumas_Ana), kombin kırlentler ve ceviz/bronz baza."},
            {"name": "Ekol Berjer (×2)", "price": 13250, "mat": "Kavisli ergonomik sırt kabuğu, silinebilir bukle döşeme (Kumas_Ana), kombin kırlent ve sabit ceviz ayaklar."},
            {"name": "Ekol Orta Sehpa", "price": 11900, "mat": "İpek mat krem lake üst tabla, koyu ceviz bordür ve tornalı ceviz ayaklar."},
            {"name": "Ekol Zigon Sehpa (3'lü)", "price": 7450, "mat": "İç içe geçmeli 3 kademeli krem lake ve tornalı ceviz ayak seti."},
        ],
    },
    "ekol_yemek_odasi": {
        "roomAlias": "yemek",
        "teamLabel": "Masa + 6 Sandalye + Konsol",
        "cashPrice": 102500,
        "hasCushions": False,
        "pageUrl": "ekol.html#yemek",
        "fallbackCover": "public/images/ekol-yemek-kapak.png",
        "extraGallery": [
            "public/images/ekol-yemek-kapak.png",
        ],
        "description": "İpek mat krem lake yüzeyler, füme bronz detaylar ve ceviz ayaklı yemek sandalyeleriyle eksiksiz 3D yemek odası.",
        "pieces": [
            {"name": "Ekol Yemek Masası", "price": 34500, "mat": "Krem lake üst tabla, füme bronz dekoratif orta panel ve sabit bronz-ahşap ayak."},
            {"name": "Ekol Yemek Sandalyesi (×6)", "price": 5850, "mat": "Yarım ay kavisli sırt, silinebilir bukle kumaş döşeme (Kumas_Ana) ve masif ceviz ayaklar."},
            {"name": "Ekol Konsol & Ayna", "price": 32900, "mat": "Yuvarlatılmış krem lake gövde, füme bronz üst tabla ve madalyonlu duvar aynası."},
        ],
    },
}


def humanize_slug(slug: str) -> str:
    tokens = [t for t in re.split(r"[_\-\s]+", slug.strip()) if t]
    out = []
    for tok in tokens:
        low = tok.lower()
        out.append(TR_WORD_MAP.get(low, tok.capitalize()))
    return " ".join(out)


def is_valid_render_image(img_path: Path) -> bool:
    """Boş tek renk duvar veya bozuk siyah-gri köşe renderlarını kapak seçimi dışında bırakır."""
    if not img_path.exists() or img_path.stat().st_size < 4096:
        return False
    if not HAS_PIL:
        return True
    try:
        im = Image.open(img_path).convert("RGB")
        im.thumbnail((320, 180))
        arr = np.asarray(im, dtype=np.float32)
        std = float(arr.std())
        if std < 5.0:
            return False
        # İki düz renkli duvar köşesi / boş duvar testi
        gx = float(np.abs(np.diff(arr, axis=1)).mean())
        gy = float(np.abs(np.diff(arr, axis=0)).mean())
        if (gx + gy) < 1.1:
            return False
        # Karanlık siyah-gri duvar köşesi (düşük ortalama + çok düşük yatay/dikey detay)
        if float(arr.mean()) < 90.0 and (gx + gy) < 4.5:
            return False
        return True
    except Exception:
        return False


def scan_github_catalog() -> dict:
    collections = []
    all_items = []

    if MODELS_DIR.exists():
        col_dirs = sorted(
            [d for d in MODELS_DIR.iterdir() if d.is_dir() and not d.name.startswith(".")],
            key=lambda p: (0 if p.name.lower() == "ekol" else 1, p.name.lower()),
        )
    else:
        col_dirs = []

    for col_dir in col_dirs:
        col_slug = col_dir.name
        col_short = humanize_slug(col_slug)
        col_name = f"{col_short} Koleksiyonu"
        glb_files = sorted(col_dir.glob("*.glb"), key=lambda p: p.name.lower())
        if not glb_files:
            continue

        col_items = []
        for glb_path in glb_files:
            item_slug = glb_path.stem
            item_title = humanize_slug(item_slug)
            glb_rel = glb_path.relative_to(REPO_ROOT).as_posix()
            size_mb = round(glb_path.stat().st_size / (1024 * 1024), 2)

            # Fallback public/models yolu varsa ekle (case-sensitive doğrulama ile)
            pub_candidate = PUBLIC_MODELS_DIR / col_slug / glb_path.name
            fallback_glb = pub_candidate.relative_to(REPO_ROOT).as_posix() if pub_candidate.exists() else None

            # renders/<koleksiyon>/<urun_slug>/ taraması
            render_dir = RENDERS_DIR / col_slug / item_slug
            render_images = []
            render_video = None
            if render_dir.exists() and render_dir.is_dir():
                for f in sorted(render_dir.iterdir(), key=lambda p: p.name.lower()):
                    if not f.is_file():
                        continue
                    ext = f.suffix.lower()
                    rel_f = f.relative_to(REPO_ROOT).as_posix()
                    if ext in IMAGE_EXTS and is_valid_render_image(f):
                        render_images.append(rel_f)
                    elif ext in VIDEO_EXTS and f.stat().st_size > 10240 and render_video is None:
                        render_video = rel_f

            meta = CURATED_META.get(item_slug, {})

            # Görsel seçimi: önce renders/ içindeki geçerli görseller, sonra curated fallback, yoksa null (404 yok!)
            gallery = []
            # 04_capraz veya 01_genel gibi geniş açılı render'ı kapak önceliğine al
            render_images_sorted = sorted(
                render_images,
                key=lambda p: (
                    0 if any(k in p.lower() for k in ("genel", "capraz", "kapak", "hero", "on_cephe")) else 1,
                    p.lower(),
                ),
            )
            for p in render_images_sorted:
                if p not in gallery:
                    gallery.append(p)
            for p in meta.get("extraGallery", []):
                if (REPO_ROOT / p).exists() and p not in gallery:
                    gallery.append(p)

            cover_image = None
            # Eğer renders/ içinde geçerli geniş açılı bir görsel varsa onu kullan; yoksa curated fallback'e düş
            wide_renders = [p for p in render_images_sorted if "detay" not in p.lower()]
            if wide_renders:
                cover_image = wide_renders[0]
            elif meta.get("fallbackCover") and (REPO_ROOT / meta["fallbackCover"]).exists():
                cover_image = meta["fallbackCover"]
                if cover_image not in gallery:
                    gallery.insert(0, cover_image)
            elif render_images_sorted:
                cover_image = render_images_sorted[0]

            # Koleksiyon sayfası varsa bağla
            col_page = f"{col_slug}.html" if (REPO_ROOT / f"{col_slug}.html").exists() else None
            page_url = meta.get("pageUrl") or col_page or f"ekol-3d.html?model={item_slug}"

            item_obj = {
                "id": item_slug,
                "roomAlias": meta.get("roomAlias", item_slug),
                "collectionSlug": col_slug,
                "collectionName": col_name,
                "collectionShortName": col_short,
                "title": item_title,
                "glbUrl": glb_rel,
                "fallbackGlbUrl": fallback_glb,
                "fileSizeMB": size_mb,
                "coverImage": cover_image,
                "renderImages": render_images_sorted,
                "galleryImages": gallery,
                "hasRenders": len(render_images_sorted) > 0,
                "videoUrl": render_video,
                "hasCushions": meta.get("hasCushions", "oturma" in item_slug.lower() or "salon" in item_slug.lower()),
                "teamLabel": meta.get("teamLabel", f"3D Model · {size_mb:.1f} MB"),
                "cashPrice": meta.get("cashPrice", None),
                "description": meta.get(
                    "description",
                    f"{col_name} bünyesindeki {item_title} 3D showroom modeli; canlı 360° inceleme ve kumaş görselleştirme.",
                ),
                "pieces": meta.get("pieces", []),
                "pageUrl": page_url,
                "viewer3dUrl": f"ekol-3d.html?oda={meta.get('roomAlias', item_slug)}",
            }
            col_items.append(item_obj)
            all_items.append(item_obj)

        collections.append({
            "slug": col_slug,
            "name": col_name,
            "shortName": col_short,
            "itemCount": len(col_items),
            "items": [it["id"] for it in col_items],
        })

    return {
        "source": "github-models-renders",
        "collections": collections,
        "items": all_items,
    }


def write_products_js(github_catalog: dict):
    """Browser-safe (IIFE) data/products.js üretir; window.INCI_CATALOG, INCI_GITHUB_CATALOG ve INCI_PRODUCTS tanımlar."""
    gh_json = json.dumps(github_catalog, ensure_ascii=False, indent=2)

    ekol_oturma_glb = "models/ekol/ekol_oturma_odasi.glb"
    for it in github_catalog["items"]:
        if it["id"] == "ekol_oturma_odasi":
            ekol_oturma_glb = it["glbUrl"]

    js_content = f"""/* ==========================================================================
   İNCİ HOME — MERKEZİ ÜRÜN KATALOĞU & GITHUB 3D KOLEKSİYON SENKRONU
   Bu dosya scripts/sync_github_catalog.py tarafından models/ ve renders/
   klasörleriyle birebir senkronize edilerek üretilir.
   ========================================================================== */

(function (global) {{
  'use strict';

  const GITHUB_CATALOG = {gh_json};

  const FABRICS = {{
    mt11: {{ code: 'MT11', slug: 'mt11', series: 'MT Serisi', name: 'MT11 Kumaş', swatchUrl: 'kumasmt11.jpg', colorHex: '#D8D1C6' }},
    mt07: {{ code: 'MT07', slug: 'mt07', series: 'MT Serisi', name: 'MT07 Kumaş', swatchUrl: 'kumasmt07.jpg', colorHex: '#B6AEA2' }},
    kt02: {{ code: 'KT02', slug: 'kt02', series: 'KT Serisi', name: 'KT02 Kumaş', swatchUrl: 'kumaskt02.jpg', colorHex: '#E5DFD6' }},
    kt04: {{ code: 'KT04', slug: 'kt04', series: 'KT Serisi', name: 'KT04 Kumaş', swatchUrl: 'kumaskt04.jpg', colorHex: '#C7BCAD' }},
    kt05: {{ code: 'KT05', slug: 'kt05', series: 'KT Serisi', name: 'KT05 Kumaş', swatchUrl: 'kumaskt05.jpg', colorHex: '#AAA093' }},
    kt08: {{ code: 'KT08', slug: 'kt08', series: 'KT Serisi', name: 'KT08 Kumaş', swatchUrl: 'kumaskt08.jpg', colorHex: '#7D766D' }},
    kt09: {{ code: 'KT09', slug: 'kt09', series: 'KT Serisi', name: 'KT09 Kumaş', swatchUrl: 'kumaskt09.jpg', colorHex: '#656059' }},
    kt11: {{ code: 'KT11', slug: 'kt11', series: 'KT Serisi', name: 'KT11 Kumaş', swatchUrl: 'kumaskt11.jpg', colorHex: '#484540' }},
    mt14: {{ code: 'MT14', slug: 'mt14', series: 'MT Serisi', name: 'MT14 Kumaş', swatchUrl: 'kumasmt14.jpg', colorHex: '#8C8378' }}
  }};

  const ALL_FABRIC_SLUGS = ['mt11', 'mt07', 'kt02', 'kt04', 'kt05', 'kt08', 'kt09', 'kt11', 'mt14'];

  const INSTALLMENT_PLANS = [
    {{ months: 3, multiplier: 1.04, label: '3 Taksit' }},
    {{ months: 6, multiplier: 1.09, label: '6 Taksit' }},
    {{ months: 9, multiplier: 1.14, label: '9 Taksit' }},
    {{ months: 12, multiplier: 1.20, label: '12 Taksit' }}
  ];

  const SEATING_GROUPS = [
    {{
      id: 'ekol-oturma',
      collectionNumber: 'Koleksiyon I',
      collectionSlug: 'ekol',
      collectionName: 'Ekol Koleksiyonu',
      title: 'Ekol Oturma Grubu',
      detailUrl: 'ekol-oturma-urun.html',
      collectionUrl: 'ekol.html',
      shortDescription: 'Görkem, asalet ve sıcak krem hatların asil mimariyle buluştuğu modern oturma grubu.',
      coverImage: 'renders/ekol/ekol_oturma_odasi/04_capraz.png',
      videoUrl: 'ekol-oturma.mp4',
      galleryImages: [
        'renders/ekol/ekol_oturma_odasi/04_capraz.png',
        'ekoloturmaodası1.jpg',
        'ekoloturmaodası2.jpg',
        'ekoloturmaodası3.jpg',
        'ekoloturmaodası4.jpg'
      ],
      model_3d_url: '{ekol_oturma_glb}',
      viewer3dUrl: 'ekol-3d.html?oda=oturma',
      highlights: [
        'Silinebilir dokuma bukle kumaş seçenekleri',
        'Fırınlanmış gürgen iskelet yapısı',
        'Yüksek konforlu oturum süngeri',
        '2 Yıl İnci Home Garantisi'
      ],
      fabricSlugs: ALL_FABRIC_SLUGS,
      pricing: {{ currency: 'TRY', teamLabel: '3 + 3 + 1 + 1 Takım', cashPrice: 89500 }},
      modules: [
        {{ id: 'kanepe-1', name: 'Üçlü Kanepe', photoBase: 'ekol-kanape', fallbackImage: 'ekoloturmaodası1.jpg', defaultQty: 1, cashPrice: 31500, model_3d_url: null }},
        {{ id: 'kanepe-2', name: 'Üçlü Kanepe (2. Parça)', photoBase: 'ekol-kanape', fallbackImage: 'ekoloturmaodası2.jpg', defaultQty: 1, cashPrice: 31500, model_3d_url: null }},
        {{ id: 'berjer-1', name: 'Berjer', photoBase: 'ekol-berjer', fallbackImage: 'ekoloturmaodası3.jpg', defaultQty: 1, cashPrice: 13250, model_3d_url: null }},
        {{ id: 'berjer-2', name: 'Berjer (2. Parça)', photoBase: 'ekol-berjer', fallbackImage: 'ekoloturmaodası4.jpg', defaultQty: 1, cashPrice: 13250, model_3d_url: null }}
      ]
    }},
    {{
      id: 'okyanus-oturma',
      collectionNumber: 'Koleksiyon II',
      collectionSlug: 'okyanus',
      collectionName: 'Okyanus Koleksiyonu',
      title: 'Okyanus Oturma Grubu',
      detailUrl: 'urun-detay.html?urun=okyanus-oturma',
      collectionUrl: 'okyanus.html',
      shortDescription: 'Ferahlık, dinginlik ve özgür anların evinizdeki yansıması; açık tonlu zarif hatlar.',
      coverImage: 'okyanus.jpg',
      videoUrl: 'okyanus-oturma.mp4',
      galleryImages: ['okyanus.jpg'],
      model_3d_url: null,
      highlights: ['Ferah ve ergonomik oturum derinliği', 'Silinebilir kaliteli döşeme kumaşları', 'Dayanıklı ahşap iskelet ve ayaklar', '2 Yıl İnci Home Garantisi'],
      fabricSlugs: ALL_FABRIC_SLUGS,
      pricing: {{ currency: 'TRY', teamLabel: '3 + 3 + 1 Takım', cashPrice: 78900 }},
      modules: [
        {{ id: 'okyanus-kanepe-1', name: 'Üçlü Kanepe', photoBase: 'okyanus-kanape', fallbackImage: 'okyanus.jpg', defaultQty: 2, cashPrice: 32450, model_3d_url: null }},
        {{ id: 'okyanus-berjer-1', name: 'Berjer', photoBase: 'okyanus-berjer', fallbackImage: 'okyanus.jpg', defaultQty: 1, cashPrice: 14000, model_3d_url: null }}
      ]
    }},
    {{
      id: 'pirlanta-oturma',
      collectionNumber: 'Koleksiyon III',
      collectionSlug: 'pirlanta',
      collectionName: 'Pırlanta Koleksiyonu',
      title: 'Pırlanta Oturma Grubu',
      detailUrl: 'urun-detay.html?urun=pirlanta-oturma',
      collectionUrl: 'pirlanta.html',
      shortDescription: 'Işıltı, netlik ve zamansız bir parlaklığın yaşam alanına yansıması.',
      coverImage: 'pirlanta.jpg',
      videoUrl: 'pirlanta-oturma.mp4',
      galleryImages: ['pirlanta.jpg'],
      model_3d_url: null,
      highlights: ['Modern-klasik kapitone ve zarif detaylar', '9 farklı silinebilir kumaş seçeneği', 'Yüksek yoğunluklu oturum konforu', '2 Yıl İnci Home Garantisi'],
      fabricSlugs: ALL_FABRIC_SLUGS,
      pricing: {{ currency: 'TRY', teamLabel: '3 + 3 + 1 Takım', cashPrice: 84900 }},
      modules: [
        {{ id: 'pirlanta-kanepe-1', name: 'Üçlü Kanepe', photoBase: 'pirlanta-kanape', fallbackImage: 'pirlanta.jpg', defaultQty: 2, cashPrice: 35000, model_3d_url: null }},
        {{ id: 'pirlanta-berjer-1', name: 'Berjer', photoBase: 'pirlanta-berjer', fallbackImage: 'pirlanta.jpg', defaultQty: 1, cashPrice: 14900, model_3d_url: null }}
      ]
    }},
    {{
      id: 'alyans-oturma',
      collectionNumber: 'Koleksiyon IV',
      collectionSlug: 'alyans',
      collectionName: 'Alyans Koleksiyonu',
      title: 'Alyans Oturma Grubu',
      detailUrl: 'urun-detay.html?urun=alyans-oturma',
      collectionUrl: 'alyans.html',
      shortDescription: 'Bağlılığın ve sürekliliğin sade, zarif çizgilerle ifadesi.',
      coverImage: 'alyans.jpg',
      videoUrl: 'alyans-oturma.mp4',
      galleryImages: ['alyans.jpg'],
      model_3d_url: null,
      highlights: ['Sade ve zamansız mimari form', 'Kolay temizlenebilir dokuma kumaş', 'Sağlam gürgen iskelet', '2 Yıl İnci Home Garantisi'],
      fabricSlugs: ALL_FABRIC_SLUGS,
      pricing: {{ currency: 'TRY', teamLabel: '3 + 3 + 1 Takım', cashPrice: 81500 }},
      modules: [
        {{ id: 'alyans-kanepe-1', name: 'Üçlü Kanepe', photoBase: 'alyans-kanape', fallbackImage: 'alyans.jpg', defaultQty: 2, cashPrice: 33500, model_3d_url: null }},
        {{ id: 'alyans-berjer-1', name: 'Berjer', photoBase: 'alyans-berjer', fallbackImage: 'alyans.jpg', defaultQty: 1, cashPrice: 14500, model_3d_url: null }}
      ]
    }},
    {{
      id: 'yildiz-oturma',
      collectionNumber: 'Koleksiyon V',
      collectionSlug: 'yildiz',
      collectionName: 'Yıldız Koleksiyonu',
      title: 'Yıldız Oturma Grubu',
      detailUrl: 'urun-detay.html?urun=yildiz-oturma',
      collectionUrl: 'yildiz.html',
      shortDescription: 'Parıltılı detayların gece göğünden ilham alan zarafetle buluşması.',
      coverImage: 'yildiz.jpg',
      videoUrl: 'yildiz-oturma.mp4',
      galleryImages: ['yildiz.jpg'],
      model_3d_url: null,
      highlights: ['İnce metal/ahşap ayak vurgusu', 'Leke tutmayan yumuşak dokulu kumaşlar', 'Geniş oturum rahatlığı', '2 Yıl İnci Home Garantisi'],
      fabricSlugs: ALL_FABRIC_SLUGS,
      pricing: {{ currency: 'TRY', teamLabel: '3 + 3 + 1 Takım', cashPrice: 86500 }},
      modules: [
        {{ id: 'yildiz-kanepe-1', name: 'Üçlü Kanepe', photoBase: 'yildiz-kanape', fallbackImage: 'yildiz.jpg', defaultQty: 2, cashPrice: 35750, model_3d_url: null }},
        {{ id: 'yildiz-berjer-1', name: 'Berjer', photoBase: 'yildiz-berjer', fallbackImage: 'yildiz.jpg', defaultQty: 1, cashPrice: 15000, model_3d_url: null }}
      ]
    }},
    {{
      id: 'atlas-oturma',
      collectionNumber: 'Koleksiyon VI',
      collectionSlug: 'atlas',
      collectionName: 'Atlas Koleksiyonu',
      title: 'Atlas Oturma Grubu',
      detailUrl: 'urun-detay.html?urun=atlas-oturma',
      collectionUrl: 'atlas.html',
      shortDescription: 'Kuşatıcı konfor, güçlü silüet ve zarif işçilik.',
      coverImage: 'atlas.jpg',
      videoUrl: 'atlas-oturma.mp4',
      galleryImages: ['atlas.jpg'],
      model_3d_url: null,
      highlights: ['Geniş ve kuşatıcı koltuk formu', 'Çoklu kumaş kombinasyon seçeneği', 'Uzun ömürlü sünger ve iskelet', '2 Yıl İnci Home Garantisi'],
      fabricSlugs: ALL_FABRIC_SLUGS,
      pricing: {{ currency: 'TRY', teamLabel: '3 + 3 + 1 Takım', cashPrice: 92500 }},
      modules: [
        {{ id: 'atlas-kanepe-1', name: 'Üçlü Kanepe', photoBase: 'atlas-kanape', fallbackImage: 'atlas.jpg', defaultQty: 2, cashPrice: 38250, model_3d_url: null }},
        {{ id: 'atlas-berjer-1', name: 'Berjer', photoBase: 'atlas-berjer', fallbackImage: 'atlas.jpg', defaultQty: 1, cashPrice: 16000, model_3d_url: null }}
      ]
    }}
  ];

  global.INCI_GITHUB_CATALOG = GITHUB_CATALOG;
  global.INCI_PRODUCTS = GITHUB_CATALOG.items;

  global.INCI_CATALOG = {{
    brand: {{
      name: 'İnci Home',
      tagline: 'Evinizin İncisi',
      logoUrl: 'public/images/inci-home-logo.png',
      logoLightUrl: 'public/images/inci-home-logo-light.png',
      faviconUrl: 'public/images/favicon.png',
      phoneDisplay: '0506 527 19 46',
      whatsappNumber: '905065271946',
      instagram: 'https://instagram.com/incihomemaras',
      instagramHandle: '@incihomemaras',
      address: 'Turgut Özal Bulvarı, Onikişubat / Kahramanmaraş'
    }},
    fabrics: FABRICS,
    installmentPlans: INSTALLMENT_PLANS,
    seatingGroups: SEATING_GROUPS,
    githubCollections: GITHUB_CATALOG.collections,
    githubItems: GITHUB_CATALOG.items,

    getProductById: function (id) {{
      return SEATING_GROUPS.find(function (p) {{ return p.id === id; }}) || null;
    }},

    getProductByCollection: function (slug) {{
      return SEATING_GROUPS.find(function (p) {{ return p.collectionSlug === slug; }}) || null;
    }},

    getGithubCollection: function (slug) {{
      return GITHUB_CATALOG.collections.find(function (c) {{ return c.slug === slug; }}) || null;
    }},

    getGithubItemById: function (idOrAlias) {{
      if (!idOrAlias) return null;
      const needle = String(idOrAlias).toLowerCase();
      return GITHUB_CATALOG.items.find(function (it) {{
        return it.id.toLowerCase() === needle || String(it.roomAlias || '').toLowerCase() === needle;
      }}) || null;
    }},

    getFabric: function (slugOrCode) {{
      if (!slugOrCode) return FABRICS.mt11;
      const key = String(slugOrCode).toLowerCase();
      return FABRICS[key] || {{
        code: String(slugOrCode).toUpperCase(),
        slug: key,
        series: 'Özel Seri',
        name: String(slugOrCode).toUpperCase(),
        swatchUrl: 'kumas' + key + '.jpg',
        colorHex: '#C7C2B8'
      }};
    }}
  }};
}})(window);
"""
    (DATA_DIR / "products.js").write_text(js_content, encoding="utf-8")


def main():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    catalog = scan_github_catalog()
    (DATA_DIR / "github-catalog.json").write_text(
        json.dumps(catalog, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    write_products_js(catalog)

    print(f"[OK] Synced {len(catalog['collections'])} collection(s), {len(catalog['items'])} GLB item(s) from models/ & renders/:")
    for col in catalog["collections"]:
        print(f"  - {col['name']} ({col['slug']}): {col['itemCount']} model")
    for it in catalog["items"]:
        print(f"    * {it['title']} -> {it['glbUrl']} ({it['fileSizeMB']} MB) | cover={it['coverImage']} | renders={len(it['renderImages'])}")


if __name__ == "__main__":
    main()
