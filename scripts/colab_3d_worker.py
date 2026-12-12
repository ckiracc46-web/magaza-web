#!/usr/bin/env python3
"""
İnci Home — Tam Otonom 3D Showroom Üretim İşçisi (Google Colab GPU Worker)
==========================================================================

Görev Akışı:
1. Google Drive klasörünü tarar:
   /content/drive/MyDrive/InciHome_3D/koleksiyonlar/<koleksiyon>/<oda>/
   Desteklenen oda tipleri: salon, kose-salon, yemek, yatak
   Ürün yerleşim formatları:
     a) <oda>/<urun_adi>/<urun_foto.jpg>  (+ opsiyonel <oda>/<urun_adi>/kumaslar/*.jpg)
     b) <oda>/<urun_foto.jpg>             (+ opsiyonel <oda>/kumaslar/*.jpg)
2. Henüz .glb dosyası üretilmemiş ürün fotoğraflarını tespit eder (mevcut .glb
   dosyalarına ve public/models/ekol/*, public/models/velar/* dosyalarına DOKUNMAZ).
3. rembg ile arka planı temizler, TripoSR GPU modeliyle (stabilityai/TripoSR)
   3D mesh üretir.
4. trimesh ile:
   - Bozuk/tekrarlı yüzey ve küçük gürültü adacıklarını temizler,
   - Poligon sayısı ve gerçek dünya mobilya boyut kalite kontrolünü yapar,
   - Y-up glTF eksenine çevirir, yatayda (X=0, Z=0) ortalar ve tabanı tam Zemin'e (Y=0) hizalar,
   - PBR kumaş kaplamalarının düzgün döşenmesi için kutu (triplanar) UV haritası
     ve standart 'Kumas_Ana' materyal slotu ekler,
   - public/models/koleksiyonlar/<koleksiyon>/<oda>/<urun_slug>.glb olarak dışa aktarır.
5. Ürünün (veya odanın/koleksiyonun) kumaslar/ alt klasöründeki kumaş fotoğraflarından
   1024x1024 boyutunda PBR doku seti üretir:
   - <kumas_slug>_albedo.jpg
   - <kumas_slug>_normal.jpg
   - <kumas_slug>_roughness.jpg
6. İç mimar yerleşim şablonlarına göre oda içi çarpışmasız [x, y, z] ve rotation_y
   koordinatlarını hesaplayıp public/models/koleksiyonlar/katalog_haritasi.json
   dosyasını mevcut 'mevcut-odalar' kayıtlarını koruyarak günceller.
7. Yeni bir dosya üretildiyse otomatik olarak:
   git add -> git commit -> git push origin main
   işlemini yapar (100 MB ve .blend korumasıyla).
8. İşlem tamamlandığında (veya beklenmedik hata olsa dahi) GPU kotasını korumak
   için google.colab.runtime.unassign() çağırarak Colab oturumunu kapatır.

Google Colab Örnek Kullanım:
    from google.colab import drive
    drive.mount('/content/drive')
    !git clone https://github.com/ckiracc46-web/magaza-web.git /content/magaza-web
    %cd /content/magaza-web
    !GITHUB_TOKEN="ghp_xxx" python scripts/colab_3d_worker.py --auto-install
"""

from __future__ import annotations

import argparse
import datetime
import json
import math
import os
import re
import subprocess
import sys
import traceback
import unicodedata
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter, ImageOps

# ---------------------------------------------------------------------------
# Sabitler ve Varsayılan Yollar
# ---------------------------------------------------------------------------
DEFAULT_DRIVE_ROOT = "/content/drive/MyDrive/InciHome_3D/koleksiyonlar"
REPO_ROOT = Path(__file__).resolve().parent.parent
MODELS_ROOT = REPO_ROOT / "public" / "models" / "koleksiyonlar"
CATALOG_JSON_PATH = MODELS_ROOT / "katalog_haritasi.json"

PRODUCT_IMAGE_EXTS = {".jpg", ".jpeg", ".png"}
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
FABRICS_DIR_SLUGS = {"kumaslar", "kumas", "fabrics", "fabric"}
MAX_GITHUB_FILE_BYTES = 95 * 1024 * 1024  # 100 MB GitHub limitine karşı güvenli eşik
PBR_TEXTURE_SIZE = (1024, 1024)
MIN_QA_FACES = 500
TARGET_MAX_FACES = 45000

ROOM_TYPE_ALIASES = {
    "salon": "salon",
    "salon-takimi": "salon",
    "salontakimi": "salon",
    "oturma": "salon",
    "oturma-odasi": "salon",
    "oturma_odasi": "salon",
    "oturmaodasi": "salon",
    "oturma-grubu": "salon",
    "oturmagrubu": "salon",
    "koltuk-takimi": "salon",
    "koltuktakimi": "salon",
    "koltuk": "salon",
    "living": "salon",
    "kose-salon": "kose-salon",
    "kose_salon": "kose-salon",
    "kosesalon": "kose-salon",
    "kose": "kose-salon",
    "kose-takimi": "kose-salon",
    "kose_takimi": "kose-salon",
    "kosetakimi": "kose-salon",
    "kose-koltuk": "kose-salon",
    "kosekoltuk": "kose-salon",
    "yemek": "yemek",
    "yemek-odasi": "yemek",
    "yemek_odasi": "yemek",
    "yemekodasi": "yemek",
    "yemek-takimi": "yemek",
    "yemektakimi": "yemek",
    "dining": "yemek",
    "yatak": "yatak",
    "yatak-odasi": "yatak",
    "yatak_odasi": "yatak",
    "yatakodasi": "yatak",
    "yatak-takimi": "yatak",
    "yataktakimi": "yatak",
    "bedroom": "yatak",
}

COLLECTION_SUFFIX_WORDS = {
    "koleksiyon",
    "koleksiyonu",
    "kolleksiyon",
    "kolleksiyonu",
    "collection",
    "serisi",
    "seri",
}

# Türkçe ürün anahtar kelimelerine göre standart gerçek dünya hedef genişlikleri (metre)
FURNITURE_ROLE_SPECS: List[Tuple[str, List[str], float, float]] = [
    # (role_key, keywords, target_max_horizontal_m, max_height_m)
    ("kose_koltuk", ["kose", "l-koltuk", "l_koltuk", "corner"], 3.05, 1.05),
    ("uclu_kanepe", ["uclu", "3lu", "3-lu", "kanepe", "kanape", "koltuk", "sofa"], 2.30, 1.00),
    ("ikili_kanepe", ["ikili", "2li", "2-li", "loveseat"], 1.85, 1.00),
    ("berjer", ["berjer", "tekli", "armchair", "chair-lounge"], 0.88, 1.05),
    ("zigon_sehpa", ["zigon", "yan-sehpa", "yan_sehpa", "side-table"], 0.65, 0.62),
    ("tv_unitesi", ["tv", "tv-unitesi", "tv_unitesi", "tv-sehpasi", "unite"], 2.10, 0.72),
    ("orta_sehpa", ["orta-sehpa", "orta_sehpa", "ortasehpa", "coffee", "sehpa"], 1.25, 0.50),
    ("puf", ["puf", "pouf", "ottoman", "bench", "benc"], 0.85, 0.52),
    ("yemek_masasi", ["yemek-masa", "yemek_masa", "masa", "table"], 2.10, 0.82),
    ("sandalye", ["sandalye", "chair"], 0.56, 0.96),
    ("konsol", ["konsol", "sideboard", "bufe"], 2.05, 0.95),
    ("gumusluk", ["gumusluk", "vitrin", "cabinet"], 1.05, 1.95),
    ("ayna", ["ayna", "mirror"], 1.15, 1.10),
    ("karyola", ["karyola", "yatak", "baza", "baslik", "bed"], 2.05, 1.38),
    ("gardirob", ["gardirop", "gardirob", "dolap", "wardrobe"], 2.40, 2.25),
    ("komodin", ["komodin", "nightstand"], 0.62, 0.62),
    ("sifonyer", ["sifonyer", "makyaj", "dresser", "commode"], 1.35, 1.05),
]

# Varsayılan iç mimar yerleşim şablonları (katalog_haritasi.json ile birebir uyumlu)
DEFAULT_LAYOUT_SLOTS: Dict[str, Dict[str, Dict[str, Any]]] = {
    "salon": {
        "uclu_kanepe":   {"position": [0.0, 0.0, -1.65], "rotation_y": 0.0},
        "uclu_kanepe_2": {"position": [-1.85, 0.0, 0.15], "rotation_y": 1.5708},
        "ikili_kanepe":  {"position": [-1.85, 0.0, 0.15], "rotation_y": 1.5708},
        "berjer":        {"position": [1.65, 0.0, -0.45], "rotation_y": -1.25},
        "berjer_2":      {"position": [1.45, 0.0, 1.05], "rotation_y": -2.20},
        "orta_sehpa":    {"position": [0.0, 0.0, 0.05], "rotation_y": 0.0},
        "zigon_sehpa":   {"position": [-1.45, 0.0, -1.50], "rotation_y": 0.25},
        "puf":           {"position": [0.70, 0.0, 1.25], "rotation_y": 0.0},
        "tv_unitesi":    {"position": [0.0, 0.0, 2.55], "rotation_y": 3.1416},
        "konsol":        {"position": [-2.75, 0.0, -1.80], "rotation_y": 1.5708},
    },
    "kose-salon": {
        "kose_koltuk":   {"position": [-0.75, 0.0, -0.95], "rotation_y": 0.0},
        "uclu_kanepe":   {"position": [-0.45, 0.0, -1.45], "rotation_y": 0.0},
        "berjer":        {"position": [1.65, 0.0, 0.25], "rotation_y": -1.75},
        "orta_sehpa":    {"position": [0.15, 0.0, 0.20], "rotation_y": 0.0},
        "puf":           {"position": [1.20, 0.0, 1.25], "rotation_y": -0.40},
        "tv_unitesi":    {"position": [0.15, 0.0, 2.45], "rotation_y": 3.1416},
    },
    "yemek": {
        "yemek_masasi":  {"position": [0.0, 0.0, 0.20], "rotation_y": 0.0},
        "sandalye":      {"position": [-0.62, 0.0, -0.55], "rotation_y": 0.0},
        "sandalye_2":    {"position": [0.0, 0.0, -0.55], "rotation_y": 0.0},
        "sandalye_3":    {"position": [0.62, 0.0, -0.55], "rotation_y": 0.0},
        "sandalye_4":    {"position": [-0.62, 0.0, 0.95], "rotation_y": 3.1416},
        "sandalye_5":    {"position": [0.0, 0.0, 0.95], "rotation_y": 3.1416},
        "sandalye_6":    {"position": [0.62, 0.0, 0.95], "rotation_y": 3.1416},
        "konsol":        {"position": [0.0, 0.0, -2.35], "rotation_y": 0.0},
        "gumusluk":      {"position": [-2.45, 0.0, -1.60], "rotation_y": 1.5708},
        "ayna":          {"position": [0.0, 1.15, -2.62], "rotation_y": 0.0},
    },
    "yatak": {
        "karyola":       {"position": [0.0, 0.0, -1.25], "rotation_y": 0.0},
        "komodin":       {"position": [-1.42, 0.0, -2.15], "rotation_y": 0.0},
        "komodin_2":     {"position": [1.42, 0.0, -2.15], "rotation_y": 0.0},
        "gardirob":      {"position": [-2.42, 0.0, 0.35], "rotation_y": 1.5708},
        "sifonyer":      {"position": [0.35, 0.0, 2.28], "rotation_y": 3.1416},
        "puf":           {"position": [0.0, 0.0, 0.35], "rotation_y": 0.0},
    },
}


# ---------------------------------------------------------------------------
# Yardımcı Fonksiyonlar: Slug, Türkçe Adlandırma ve Rol Çıkarımı
# ---------------------------------------------------------------------------
TR_CHAR_MAP = str.maketrans({
    "ç": "c", "Ç": "c", "ğ": "g", "Ğ": "g",
    "ı": "i", "İ": "i", "ö": "o", "Ö": "o",
    "ş": "s", "Ş": "s", "ü": "u", "Ü": "u",
})


def extract_bracket_tag(text: str) -> Optional[str]:
    """Klasör veya dosya adındaki köşeli parantez [...] içindeki etiketi ayıklar."""
    match = re.search(r"\[(.*?)\]", text)
    if not match:
        return None
    tag = match.group(1).strip()
    return tag or None


def strip_bracket_tags(text: str) -> str:
    """Metindeki [...] etiketlerini temizleyerek okunaklı ad bırakır."""
    cleaned = re.sub(r"\[.*?\]", "", text)
    return re.sub(r"\s+", " ", cleaned).strip()


def slugify(text: str) -> str:
    normalized = unicodedata.normalize("NFC", text)
    clean = normalized.translate(TR_CHAR_MAP).lower().strip()
    clean = re.sub(r"[^a-z0-9]+", "-", clean)
    return clean.strip("-") or "urun"


def normalize_collection_slug(raw_name: str) -> str:
    """
    Koleksiyon adındaki 'koleksiyon' / 'koleksiyonu' / 'serisi' eklerini ve [...] etiketlerini
    temizleyerek kök anahtar kelimeyi standart koleksiyon ID'si (slug) olarak döndürür.
    Örn: 'ekol koleksiyon' -> 'ekol', 'diva koleksiyonu' -> 'diva', 'Bulut Koleksiyonu' -> 'bulut'
    """
    base = strip_bracket_tags(raw_name) or raw_name
    tokens = [t for t in slugify(base).split("-") if t]
    filtered = [t for t in tokens if t not in COLLECTION_SUFFIX_WORDS]
    root_tokens = filtered if filtered else tokens
    return "-".join(root_tokens) or "koleksiyon"


def normalize_collection_label(raw_name: str) -> str:
    """Kök koleksiyon adından temiz görünen başlık üretir (örn. 'diva koleksiyonu' -> 'Diva Koleksiyonu')."""
    base = strip_bracket_tags(raw_name) or raw_name
    raw_words = [w for w in re.split(r"[\s\-_]+", base.strip()) if w]
    kept = [w for w in raw_words if slugify(w) not in COLLECTION_SUFFIX_WORDS]
    root_text = " ".join(kept) if kept else normalize_collection_slug(raw_name).replace("-", " ")
    pretty_root = " ".join(w.capitalize() for w in root_text.split())
    return f"{pretty_root} Koleksiyonu"


def prettify_label(raw_name: str) -> str:
    base = strip_bracket_tags(raw_name) or raw_name
    text = re.sub(r"[-_]+", " ", base).strip()
    return " ".join(word.capitalize() for word in text.split()) if text else "Mobilya"


# Anahtar kelime öncelik sırası (kose-salon daima genel salon/koltuk-takimi'ndan önce gelir)
ROOM_KEYWORD_PRIORITY: List[Tuple[str, List[str]]] = [
    ("kose-salon", ["kose-salon", "kosesalon", "kose-takimi", "kosetakimi", "kose-koltuk", "kosekoltuk", "kose"]),
    ("yatak", ["yatak-odasi", "yatakodasi", "yatak-takimi", "yataktakimi", "yatak", "bedroom"]),
    ("yemek", ["yemek-odasi", "yemekodasi", "yemek-takimi", "yemektakimi", "yemek", "dining"]),
    (
        "salon",
        [
            "oturma-odasi",
            "oturmaodasi",
            "oturma-grubu",
            "oturmagrubu",
            "salon-takimi",
            "salontakimi",
            "koltuk-takimi",
            "koltuktakimi",
            "salon",
            "oturma",
            "koltuk",
            "living",
        ],
    ),
]


def normalize_room_type(folder_name: str) -> Optional[str]:
    """
    Oda klasör adından standart oda tipini (salon, kose-salon, yemek, yatak) çözer.
    Öncelik sırası:
      1) Köşeli parantez içi etiket: ör. 'bulut oturma odası [salon]' -> 'salon'
      2) Tüm klasör adının tam eşleşmesi: ör. 'kose-salon' -> 'kose-salon'
      3) Öncelikli anahtar kelime tespiti (kose-salon > yatak > yemek > salon)
    """
    bracket_tag = extract_bracket_tag(folder_name)
    if bracket_tag:
        tag_slug = slugify(bracket_tag)
        if tag_slug in ROOM_TYPE_ALIASES:
            return ROOM_TYPE_ALIASES[tag_slug]
        for room_type, kws in ROOM_KEYWORD_PRIORITY:
            for kw in kws:
                if re.search(rf"(?:^|-){re.escape(kw)}(?:$|-)", tag_slug):
                    return room_type

    full_slug = slugify(strip_bracket_tags(folder_name) or folder_name)
    if full_slug in ROOM_TYPE_ALIASES:
        return ROOM_TYPE_ALIASES[full_slug]

    for room_type, kws in ROOM_KEYWORD_PRIORITY:
        for kw in kws:
            if re.search(rf"(?:^|-){re.escape(kw)}(?:$|-)", full_slug):
                return room_type

    return None


def infer_furniture_role(
    name_or_slug: str,
    bracket_tag: Optional[str] = None,
    fallback_names: Optional[List[str]] = None,
) -> Tuple[str, float, float]:
    """Ürün dosya/klasör isminden ve varsa [...] etiketinden mobilya rolünü ve gerçek dünya metre ölçeğini çıkarır."""
    candidates: List[str] = []

    def _add_candidate(raw: Optional[str]) -> None:
        if not raw:
            return
        s = slugify(raw)
        if s and s not in candidates:
            candidates.append(s)

    img_tag = extract_bracket_tag(name_or_slug)
    _add_candidate(img_tag)
    _add_candidate(strip_bracket_tags(name_or_slug))
    _add_candidate(name_or_slug)
    _add_candidate(bracket_tag)

    for fb in fallback_names or []:
        if not fb:
            continue
        _add_candidate(extract_bracket_tag(fb))
        _add_candidate(strip_bracket_tags(fb))
        _add_candidate(fb)

    for cand in candidates:
        cand_underscore = cand.replace("-", "_")
        # Önce doğrudan rol anahtarı eşleşmesi (örn. [uclu_kanepe], [orta_sehpa], [berjer])
        for role, keywords, target_w, max_h in FURNITURE_ROLE_SPECS:
            if cand_underscore == role or cand == role.replace("_", "-"):
                return role, target_w, max_h
        # Ardından anahtar kelime eşleşmesi
        for role, keywords, target_w, max_h in FURNITURE_ROLE_SPECS:
            for kw in keywords:
                if slugify(kw) in cand:
                    return role, target_w, max_h

    # Bilinmeyen parça için güvenli varsayılan mobilya ölçeği
    return "mobilya", 1.20, 1.00


def is_fabrics_dir_name(name: str) -> bool:
    """Büyük/küçük harf, Türkçe karakter ve [...] etiketinden bağımsız kumaslar klasörünü tanır."""
    return slugify(strip_bracket_tags(name) or name) in FABRICS_DIR_SLUGS


def find_fabrics_dir(parent_dir: Path) -> Optional[Path]:
    """Büyük/küçük harf, Türkçe karakter ve [...] etiketinden bağımsız kumaslar/ klasörünü bulur."""
    if not parent_dir.is_dir():
        return None
    for child in sorted(parent_dir.iterdir(), key=lambda p: p.name.lower()):
        if child.is_dir() and not child.name.startswith("."):
            if is_fabrics_dir_name(child.name):
                return child
    return None


def to_posix_relpath(path: Path) -> str:
    return path.resolve().relative_to(REPO_ROOT.resolve()).as_posix()


# ---------------------------------------------------------------------------
# Opsiyonel Colab Paket Otomatik Kurulumu
# ---------------------------------------------------------------------------
def ensure_colab_dependencies(auto_install: bool = False) -> None:
    """TripoSR, rembg ve trimesh bağımlılıklarını kontrol eder; istenirse kurar."""
    if not auto_install:
        return

    print("[KURULUM] Colab 3D bağımlılıkları kontrol ediliyor...")
    cmds = [
        [sys.executable, "-m", "pip", "install", "-q",
         "rembg[gpu]", "onnxruntime-gpu", "trimesh[easy]", "fast-simplification",
         "omegaconf", "einops", "huggingface_hub", "xatlas"],
    ]
    for cmd in cmds:
        subprocess.run(cmd, check=False)

    # TripoSR repo'su kurulu değilse /content/TripoSR içine klonlayıp sys.path'e ekle
    try:
        import tsr  # noqa: F401
    except ImportError:
        triposr_dir = Path("/content/TripoSR")
        if not triposr_dir.exists():
            subprocess.run(
                ["git", "clone", "--depth", "1", "https://github.com/VAST-AI-Research/TripoSR.git", str(triposr_dir)],
                check=True,
            )
            req_file = triposr_dir / "requirements.txt"
            if req_file.exists():
                subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-r", str(req_file)], check=False)
        if str(triposr_dir) not in sys.path:
            sys.path.insert(0, str(triposr_dir))


# ---------------------------------------------------------------------------
# 1. Arka Plan Temizleme (rembg) + TripoSR GPU 3D Mesh Üretimi
# ---------------------------------------------------------------------------
class TripoSRPipeline:
    """TripoSR GPU modelini tek seferde belleğe yükler ve ürün fotoğraflarını 3D'ye çevirir."""

    def __init__(self, chunk_size: int = 8192, mc_resolution: int = 256, foreground_ratio: float = 0.85):
        self.chunk_size = chunk_size
        self.mc_resolution = mc_resolution
        self.foreground_ratio = foreground_ratio
        self.model = None
        self.device = None
        self.rembg_session = None

    def _lazy_init(self) -> None:
        if self.model is not None:
            return

        import torch
        import rembg

        # /content/TripoSR varsa Python arama yoluna ekle
        triposr_dir = Path("/content/TripoSR")
        if triposr_dir.exists() and str(triposr_dir) not in sys.path:
            sys.path.insert(0, str(triposr_dir))

        from tsr.system import TSR

        self.device = "cuda:0" if torch.cuda.is_available() else "cpu"
        print(f"[TripoSR] Model yükleniyor (cihaz: {self.device})...")
        self.model = TSR.from_pretrained(
            "stabilityai/TripoSR",
            config_name="config.yaml",
            weight_name="model.ckpt",
        )
        self.model.renderer.set_chunk_size(self.chunk_size)
        self.model.to(self.device)
        self.rembg_session = rembg.new_session()
        print("[TripoSR] GPU modeli ve rembg oturumu hazır.")

    def preprocess_image(self, image_path: Path) -> Image.Image:
        """rembg ile arka planı kaldırır, ürünü ortalar ve TripoSR için 512x512 kare hazırlar."""
        import rembg

        self._lazy_init()
        raw_img = ImageOps.exif_transpose(Image.open(image_path)).convert("RGBA")
        cutout = rembg.remove(raw_img, session=self.rembg_session)

        # Şeffaf olmayan piksel sınır kutusunu kırp
        alpha = np.array(cutout.split()[-1])
        ys, xs = np.where(alpha > 20)
        if len(xs) == 0 or len(ys) == 0:
            raise ValueError(f"rembg sonrası ürün pikseli tespit edilemedi: {image_path}")

        x0, x1 = int(xs.min()), int(xs.max()) + 1
        y0, y1 = int(ys.min()), int(ys.max()) + 1
        cropped = cutout.crop((x0, y0, x1, y1))

        # Kare tuval üzerine foreground_ratio oranında ortala (nötr gri arka plan TripoSR standardı)
        cw, ch = cropped.size
        side = int(max(cw, ch) / self.foreground_ratio)
        canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
        canvas.paste(cropped, ((side - cw) // 2, (side - ch) // 2), cropped)

        # TripoSR'ın beklediği nötr %50 gri arka plan kompozisyonu
        arr = np.asarray(canvas, dtype=np.float32) / 255.0
        rgb = arr[:, :, :3]
        a = arr[:, :, 3:4]
        comp = rgb * a + (1.0 - a) * 0.5
        rgb_img = Image.fromarray(np.clip(comp * 255.0, 0, 255).astype(np.uint8), mode="RGB")
        return rgb_img.resize((512, 512), Image.Resampling.LANCZOS)

    def generate_trimesh(self, image_path: Path):
        """Fotoğraftan TripoSR GPU ile ham trimesh.Trimesh üretir."""
        import torch

        self._lazy_init()
        prep_img = self.preprocess_image(image_path)

        with torch.no_grad():
            scene_codes = self.model([prep_img], device=self.device)
            meshes = self.model.extract_mesh(
                scene_codes,
                has_vertex_color=True,
                resolution=self.mc_resolution,
            )

        if torch.cuda.is_available():
            torch.cuda.empty_cache()

        return meshes[0]


# ---------------------------------------------------------------------------
# 2. Trimesh Kalite Kontrol, Ölçekleme, UV ve Zemin Hizalama
# ---------------------------------------------------------------------------
def compute_box_uvs(vertices: np.ndarray, normals: np.ndarray, uv_scale: float = 1.2) -> np.ndarray:
    """PBR kumaş haritalarının bozulmadan döşenmesi için kübik/triplanar UV koordinatı üretir."""
    abs_n = np.abs(normals)
    dominant = np.argmax(abs_n, axis=1)
    uv = np.zeros((len(vertices), 2), dtype=np.float32)

    # X-dominant yüzeyler -> (Z, Y)
    mask_x = dominant == 0
    uv[mask_x, 0] = vertices[mask_x, 2] * uv_scale
    uv[mask_x, 1] = vertices[mask_x, 1] * uv_scale

    # Y-dominant yüzeyler -> (X, Z)
    mask_y = dominant == 1
    uv[mask_y, 0] = vertices[mask_y, 0] * uv_scale
    uv[mask_y, 1] = vertices[mask_y, 2] * uv_scale

    # Z-dominant yüzeyler -> (X, Y)
    mask_z = dominant == 2
    uv[mask_z, 0] = vertices[mask_z, 0] * uv_scale
    uv[mask_z, 1] = vertices[mask_z, 1] * uv_scale

    return uv


def simplify_mesh_safe(mesh, target_faces: int):
    """Farklı trimesh sürümleriyle uyumlu güvenli poligon azaltma."""
    if len(mesh.faces) <= target_faces:
        return mesh
    try:
        # Yeni trimesh (>= 4.x) API: face_count veya percent
        return mesh.simplify_quadric_decimation(face_count=target_faces)
    except TypeError:
        try:
            return mesh.simplify_quadric_decimation(target_faces)
        except Exception:
            return mesh
    except Exception:
        return mesh


def qa_and_export_glb(
    raw_mesh,
    out_glb_path: Path,
    role: str,
    target_width_m: float,
    max_height_m: float,
    default_pbr_albedo: Optional[Path] = None,
) -> Dict[str, Any]:
    """
    trimesh üzerinde poligon/boyut kalite kontrolü, eksen düzeltme,
    zemin (Y=0) hizalaması ve standart 'Kumas_Ana' PBR materyal ataması yapar.
    """
    import trimesh

    mesh = raw_mesh.copy()
    if isinstance(mesh, trimesh.Scene):
        mesh = trimesh.util.concatenate(tuple(mesh.dump()))

    # 1) Temel geometri temizliği
    mesh.remove_infinite_values()
    if hasattr(mesh, "update_faces"):
        mesh.update_faces(mesh.nondegenerate_faces())
        mesh.update_faces(mesh.unique_faces())
    else:
        mesh.remove_degenerate_faces()
        mesh.remove_duplicate_faces()
    mesh.remove_unreferenced_vertices()

    # Küçük kopuk gürültü parçalarını temizle (ana kütlenin %1.5'inden küçük adacıklar)
    parts = mesh.split(only_watertight=False)
    if len(parts) > 1:
        parts.sort(key=lambda p: len(p.faces), reverse=True)
        largest_faces = len(parts[0].faces)
        kept = [p for p in parts if len(p.faces) >= max(50, int(largest_faces * 0.015))]
        mesh = trimesh.util.concatenate(kept)

    if len(mesh.faces) < MIN_QA_FACES:
        raise RuntimeError(
            f"Kalite kontrol başarısız: Poligon sayısı çok düşük ({len(mesh.faces)} < {MIN_QA_FACES})."
        )

    # 2) Poligon bütçesi optimizasyonu
    if len(mesh.faces) > TARGET_MAX_FACES:
        print(f"  [QA] Poligon azaltılıyor: {len(mesh.faces):,} -> {TARGET_MAX_FACES:,}")
        mesh = simplify_mesh_safe(mesh, TARGET_MAX_FACES)

    # 3) TripoSR Z-up -> glTF Y-up dönüşümü (-90° X ekseni)
    rot_x = trimesh.transformations.rotation_matrix(-math.pi / 2.0, [1, 0, 0])
    mesh.apply_transform(rot_x)

    # 4) Gerçek dünya mobilya boyut ölçeklemesi (metre)
    extents = mesh.extents  # [dx, dy, dz]
    horiz_span = float(max(extents[0], extents[2], 1e-6))
    scale_factor = target_width_m / horiz_span

    # Yüksekliği aşırı taşan parçalarda orantılı üst sınır koruma
    if extents[1] * scale_factor > max_height_m * 1.35:
        scale_factor = (max_height_m * 1.35) / max(float(extents[1]), 1e-6)

    mesh.apply_scale(scale_factor)

    # 5) Yatay ortalama (X=0, Z=0) ve kesin zemin hizalaması (minY = 0.0)
    bounds = mesh.bounds
    center_x = 0.5 * (bounds[0][0] + bounds[1][0])
    center_z = 0.5 * (bounds[0][2] + bounds[1][2])
    min_y = bounds[0][1]
    mesh.apply_translation([-center_x, -min_y, -center_z])

    # Normalleri tazele
    mesh.fix_normals()
    v_normals = mesh.vertex_normals

    # 6) Triplanar UV haritası + Canlı Konfigüratör uyumlu 'Kumas_Ana' PBR materyali
    uv = compute_box_uvs(mesh.vertices, v_normals, uv_scale=1.25)
    base_img = None
    if default_pbr_albedo and default_pbr_albedo.exists():
        base_img = Image.open(default_pbr_albedo).convert("RGB")

    pbr_mat = trimesh.visual.material.PBRMaterial(
        name="Kumas_Ana",
        baseColorFactor=[235, 230, 222, 255] if base_img is None else [255, 255, 255, 255],
        baseColorTexture=base_img,
        metallicFactor=0.0,
        roughnessFactor=0.88,
    )
    mesh.visual = trimesh.visual.TextureVisuals(uv=uv, material=pbr_mat)

    # 7) GLB dışa aktarım
    out_glb_path.parent.mkdir(parents=True, exist_ok=True)
    scene = trimesh.Scene()
    scene.add_geometry(mesh, node_name=out_glb_path.stem, geom_name=out_glb_path.stem)
    scene.export(str(out_glb_path), file_type="glb")

    file_size = out_glb_path.stat().st_size
    if file_size > MAX_GITHUB_FILE_BYTES:
        out_glb_path.unlink(missing_ok=True)
        raise RuntimeError(
            f"GLB dosya boyutu GitHub sınırını aşıyor ({file_size / (1024*1024):.1f} MB > 95 MB)."
        )

    final_bounds = mesh.bounds
    final_extents = mesh.extents
    qa_report = {
        "vertex_count": int(len(mesh.vertices)),
        "face_count": int(len(mesh.faces)),
        "dimensions_m": [round(float(x), 3) for x in final_extents],
        "min_y": round(float(final_bounds[0][1]), 5),
        "floor_aligned": abs(float(final_bounds[0][1])) < 1e-3,
        "file_size_kb": round(file_size / 1024.0, 1),
        "role": role,
    }
    print(
        f"  [QA OK] {out_glb_path.name} | {qa_report['face_count']:,} yüzey | "
        f"Boyut: {qa_report['dimensions_m']} m | {qa_report['file_size_kb']} KB"
    )
    return qa_report


# ---------------------------------------------------------------------------
# 3. 1024x1024 PBR Kumaş Haritası Üreticisi (Albedo + Normal + Roughness)
# ---------------------------------------------------------------------------
def _sobel_gradients(gray: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """Harici OpenCV/SciPy gerektirmeyen saf NumPy Sobel türev filtresi."""
    padded = np.pad(gray, 1, mode="wrap")
    gx = (
        -1.0 * padded[:-2, :-2] + 1.0 * padded[:-2, 2:]
        - 2.0 * padded[1:-1, :-2] + 2.0 * padded[1:-1, 2:]
        - 1.0 * padded[2:, :-2] + 1.0 * padded[2:, 2:]
    )
    gy = (
        -1.0 * padded[:-2, :-2] - 2.0 * padded[:-2, 1:-1] - 1.0 * padded[:-2, 2:]
        + 1.0 * padded[2:, :-2] + 2.0 * padded[2:, 1:-1] + 1.0 * padded[2:, 2:]
    )
    return gx, gy


def generate_pbr_fabric_maps(
    src_image: Path,
    out_dir: Path,
    fabric_slug: str,
    force: bool = False,
) -> Tuple[Dict[str, Any], bool]:
    """
    Kumaş fotoğrafından 1024x1024 boyutunda:
      - <slug>_albedo.jpg
      - <slug>_normal.jpg
      - <slug>_roughness.jpg
    PBR doku haritalarını üretir.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    albedo_path = out_dir / f"{fabric_slug}_albedo.jpg"
    normal_path = out_dir / f"{fabric_slug}_normal.jpg"
    rough_path = out_dir / f"{fabric_slug}_roughness.jpg"

    generated_any = False

    if not force and albedo_path.exists() and normal_path.exists() and rough_path.exists():
        # Mevcut albedo'dan ortalama önizleme rengini oku
        with Image.open(albedo_path) as im:
            small = np.asarray(im.resize((32, 32)).convert("RGB"), dtype=np.float32)
            mean_rgb = small.mean(axis=(0, 1)).astype(int)
    else:
        raw = ImageOps.exif_transpose(Image.open(src_image)).convert("RGB")

        # Merkezden kare kırp (döşemelik doku odağı) ve 1024x1024 Lanczos ölçekle
        w, h = raw.size
        side = min(w, h)
        left = (w - side) // 2
        top = (h - side) // 2
        cropped = raw.crop((left, top, left + side, top + side))
        albedo_img = cropped.resize(PBR_TEXTURE_SIZE, Image.Resampling.LANCZOS)

        # Hafif aydınlatma eşitleme (kenar gölgesi / vinyet azaltma)
        blur_bg = albedo_img.filter(ImageFilter.GaussianBlur(radius=96))
        arr = np.asarray(albedo_img, dtype=np.float32)
        bg = np.asarray(blur_bg, dtype=np.float32)
        mean_per_ch = arr.mean(axis=(0, 1), keepdims=True)
        flattened = np.clip(arr + (mean_per_ch - bg) * 0.45, 0, 255).astype(np.uint8)
        albedo_clean = Image.fromarray(flattened, mode="RGB")
        albedo_clean = ImageEnhance.Contrast(albedo_clean).enhance(1.04)
        albedo_clean.save(albedo_path, format="JPEG", quality=92, optimize=True)

        mean_rgb = flattened.reshape(-1, 3).mean(axis=0).astype(int)

        # Yükseklik haritası (luminance) -> Tangent-Space Normal Map (OpenGL / glTF standardı)
        gray = (
            0.299 * flattened[:, :, 0]
            + 0.587 * flattened[:, :, 1]
            + 0.114 * flattened[:, :, 2]
        ).astype(np.float32) / 255.0

        # Mikro dokuma kabartması için yerel ortalama farkı
        gx, gy = _sobel_gradients(gray)
        strength = 2.6
        nx = -gx * strength
        ny = gy * strength
        nz = np.ones_like(gray, dtype=np.float32)
        norm = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-8
        nx /= norm
        ny /= norm
        nz /= norm

        normal_rgb = np.stack(
            [(nx * 0.5 + 0.5) * 255.0, (ny * 0.5 + 0.5) * 255.0, (nz * 0.5 + 0.5) * 255.0],
            axis=-1,
        )
        Image.fromarray(np.clip(normal_rgb, 0, 255).astype(np.uint8), mode="RGB").save(
            normal_path, format="JPEG", quality=92, optimize=True
        )

        # Roughness Map (mat dokuma kumaş fiziksel aralığı: 0.74 - 0.95)
        low_freq = np.asarray(
            Image.fromarray((gray * 255.0).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius=6)),
            dtype=np.float32,
        ) / 255.0
        weave_detail = np.clip(0.5 + (gray - low_freq) * 2.4, 0.0, 1.0)
        rough_val = 0.74 + (1.0 - weave_detail) * 0.21
        rough_u8 = np.clip(rough_val * 255.0, 0, 255).astype(np.uint8)
        Image.fromarray(rough_u8, mode="L").save(
            rough_path, format="JPEG", quality=90, optimize=True
        )

        generated_any = True
        print(f"  [PBR OK] {fabric_slug}: 1024x1024 albedo / normal / roughness üretildi.")

    preview_hex = "#{:02X}{:02X}{:02X}".format(int(mean_rgb[0]), int(mean_rgb[1]), int(mean_rgb[2]))
    fabric_entry = {
        "id": fabric_slug,
        "ad": prettify_label(fabric_slug),
        "kod": fabric_slug.upper(),
        "preview_color": preview_hex,
        "albedo": to_posix_relpath(albedo_path),
        "normal": to_posix_relpath(normal_path),
        "roughness": to_posix_relpath(rough_path),
        "uv_repeat": [4, 4],
    }
    return fabric_entry, generated_any


# ---------------------------------------------------------------------------
# 4. İç Mimar Koordinat Atama ve katalog_haritasi.json Güncelleme
# ---------------------------------------------------------------------------
def _empty_rooms_map() -> Dict[str, Dict[str, Any]]:
    return {
        "salon": {"mevcut_oda_id": None, "mobilyalar": [], "kumaslar": []},
        "kose-salon": {"mevcut_oda_id": None, "mobilyalar": [], "kumaslar": []},
        "yemek": {"mevcut_oda_id": None, "mobilyalar": [], "kumaslar": []},
        "yatak": {"mevcut_oda_id": None, "mobilyalar": [], "kumaslar": []},
    }


def deduplicate_catalog_collections(
    catalog: Dict[str, Any],
    allowed_collection_slugs: Optional[set] = None,
) -> Dict[str, Any]:
    """
    Katalogdaki koleksiyonları kök ID (normalize_collection_slug) altında birleştirir;
    çift kayıtları tekilleştirir.

    Drive-First modu (allowed_collection_slugs verildiğinde):
      - Yalnızca Google Drive'da aktif olarak bulunan koleksiyonları koleksiyonlar
        haritasında tutar; Drive'da bulunmayan eski koleksiyonları sitede gizler
        (ancak GitHub'daki yedek .glb dosyalarına asla dokunmaz).
      - mevcut-odalar içindeki her kayda aktif: True/False bayrağı işler.
    """
    raw_cols = catalog.get("koleksiyonlar") or {}
    merged_cols: Dict[str, Dict[str, Any]] = {}

    for raw_key, col_val in raw_cols.items():
        if not isinstance(col_val, dict):
            continue
        root_slug = normalize_collection_slug(raw_key)
        if allowed_collection_slugs is not None and root_slug not in allowed_collection_slugs:
            continue

        target = merged_cols.get(root_slug)
        if target is None:
            target = {
                "ad": normalize_collection_label(col_val.get("ad") or root_slug),
                "aciklama": col_val.get("aciklama") or f"{normalize_collection_label(root_slug)} 3D showroom kurgusu.",
                "urun_sayfasi": col_val.get("urun_sayfasi") or "anasayfa.html",
                "odalar": _empty_rooms_map(),
            }
            merged_cols[root_slug] = target
        else:
            if target.get("urun_sayfasi") == "anasayfa.html" and col_val.get("urun_sayfasi"):
                target["urun_sayfasi"] = col_val["urun_sayfasi"]

        raw_rooms = col_val.get("odalar") or {}
        for r_key, r_val in raw_rooms.items():
            if not isinstance(r_val, dict):
                continue
            rt = normalize_room_type(r_key) or r_key
            if rt not in target["odalar"]:
                target["odalar"][rt] = {"mevcut_oda_id": None, "mobilyalar": [], "kumaslar": []}
            dest_room = target["odalar"][rt]

            if r_val.get("mevcut_oda_id") and not dest_room.get("mevcut_oda_id"):
                dest_room["mevcut_oda_id"] = r_val["mevcut_oda_id"]

            # Mobilyaları id / glb_url bazında tekilleştirerek birleştir
            existing_by_id = {m.get("id"): m for m in dest_room["mobilyalar"] if m.get("id")}
            existing_urls = {m.get("glb_url") for m in dest_room["mobilyalar"] if m.get("glb_url")}
            for item in r_val.get("mobilyalar") or []:
                iid = item.get("id")
                iurl = item.get("glb_url")
                if iid and iid in existing_by_id:
                    existing_by_id[iid].update(item)
                elif iurl and iurl in existing_urls:
                    continue
                else:
                    dest_room["mobilyalar"].append(item)
                    if iid:
                        existing_by_id[iid] = item
                    if iurl:
                        existing_urls.add(iurl)

            # Kumaşları id bazında tekilleştirerek birleştir
            kmap = {k.get("id"): k for k in dest_room["kumaslar"] if k.get("id")}
            for kf in r_val.get("kumaslar") or []:
                if kf.get("id"):
                    kmap[kf["id"]] = kf
            dest_room["kumaslar"] = list(kmap.values())

    # mevcut-odalar kayıtlarını Drive-First kuralına göre işaretle ve yalnızca aktif olanları bağla
    for mevcut in catalog.get("mevcut-odalar") or []:
        m_col_raw = mevcut.get("koleksiyon")
        m_rt_raw = mevcut.get("oda_tipi")
        if not m_col_raw or not m_rt_raw:
            continue
        root_slug = normalize_collection_slug(m_col_raw)
        rt = normalize_room_type(m_rt_raw) or "salon"
        mevcut["koleksiyon"] = root_slug
        mevcut["oda_tipi"] = rt

        if allowed_collection_slugs is not None:
            is_active = root_slug in allowed_collection_slugs
            mevcut["aktif"] = is_active
            if not is_active:
                continue
        else:
            mevcut.setdefault("aktif", True)
            if not mevcut["aktif"]:
                continue

        col_entry = merged_cols.setdefault(root_slug, {
            "ad": normalize_collection_label(root_slug),
            "aciklama": f"{normalize_collection_label(root_slug)} 3D showroom kurgusu.",
            "urun_sayfasi": "anasayfa.html",
            "odalar": _empty_rooms_map(),
        })
        room_entry = col_entry["odalar"].setdefault(rt, {"mevcut_oda_id": None, "mobilyalar": [], "kumaslar": []})
        if not room_entry.get("mevcut_oda_id"):
            room_entry["mevcut_oda_id"] = mevcut.get("id")

    catalog["koleksiyonlar"] = merged_cols
    catalog["aktif_koleksiyonlar"] = list(merged_cols.keys())
    if allowed_collection_slugs is not None:
        catalog["kaynak_modu"] = "drive-first"
    return catalog


def load_catalog() -> Dict[str, Any]:
    if CATALOG_JSON_PATH.exists():
        with open(CATALOG_JSON_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        return deduplicate_catalog_collections(data)
    return {
        "sema_surumu": "2.0",
        "kaynak_modu": "drive-first",
        "son_guncelleme": "",
        "aktif_koleksiyonlar": [],
        "mevcut-odalar": [],
        "oda_tipleri": {},
        "ortak_pbr_kumaslar": [],
        "koleksiyonlar": {},
    }


def save_catalog(catalog: Dict[str, Any], allowed_collection_slugs: Optional[set] = None) -> None:
    deduplicate_catalog_collections(catalog, allowed_collection_slugs=allowed_collection_slugs)
    catalog["son_guncelleme"] = datetime.datetime.now(datetime.timezone.utc).astimezone().isoformat(timespec="seconds")
    CATALOG_JSON_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(CATALOG_JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(catalog, f, ensure_ascii=False, indent=2)
        f.write("\n")


def assign_interior_architect_slot(
    room_type: str,
    role: str,
    used_slots: set,
    catalog: Dict[str, Any],
    fallback_index: int,
) -> Tuple[List[float], float]:
    """Mobilya rolüne göre oda içindeki çarpışmasız iç mimar koordinatını seçer."""
    room_cfg = catalog.get("oda_tipleri", {}).get(room_type, {})
    templates = room_cfg.get("yerlesim_sablonlari") or DEFAULT_LAYOUT_SLOTS.get(room_type, DEFAULT_LAYOUT_SLOTS["salon"])

    # Önce tam rol adını, sonra _2, _3 ... varyasyonlarını dene
    candidates = [role] + [f"{role}_{i}" for i in range(2, 8)]
    for cand in candidates:
        if cand in templates and cand not in used_slots:
            used_slots.add(cand)
            slot = templates[cand]
            return list(slot["position"]), float(slot.get("rotation_y", 0.0))

    # Boşta kalan şablon yuvası yoksa güvenli çember etrafında yedek koordinat üret
    angle = (fallback_index * 1.15) % (2.0 * math.pi)
    radius = 1.65
    pos = [round(math.cos(angle) * radius, 2), 0.0, round(math.sin(angle) * radius, 2)]
    rot_y = round(math.atan2(-pos[0], -pos[2]), 4)
    return pos, rot_y


# ---------------------------------------------------------------------------
# 5. Drive Tarama Motoru (Tek Yetkili Kaynak — Drive-First)
# ---------------------------------------------------------------------------
def _unique_slug(base_slug: str, used_slugs: set) -> str:
    """Aynı koleksiyon/oda içinde benzersiz ürün slug'ı üretir."""
    slug = base_slug or "urun"
    if slug not in used_slugs:
        used_slugs.add(slug)
        return slug
    idx = 2
    while f"{slug}-{idx}" in used_slugs:
        idx += 1
    unique = f"{slug}-{idx}"
    used_slugs.add(unique)
    return unique


def _dedupe_paths(paths: List[Optional[Path]]) -> List[Path]:
    seen = set()
    result: List[Path] = []
    for p in paths:
        if not p or not p.is_dir():
            continue
        key = str(p.resolve())
        if key not in seen:
            seen.add(key)
            result.append(p)
    return result


def collect_product_images_and_fabrics(prod_dir: Path) -> Tuple[List[Path], List[Path]]:
    """
    <koleksiyon>/<oda>/<urun>/ klasörü altındaki tüm .jpg, .jpeg, .png dosyalarını
    (dosya adı veya ürün klasöründe parantez etiketi şartı aramadan, kumaslar klasörü hariç)
    ana ürün fotoğrafı olarak toplar.

    Tarama sırasında gördüğü ve atladığı tüm alt klasörleri [DEBUG] olarak ekrana yazdırır.
    """
    product_images: List[Path] = []
    fabric_dirs: List[Path] = []

    def _walk(current_dir: Path) -> None:
        entries = sorted(current_dir.iterdir(), key=lambda p: (not p.is_file(), p.name.lower()))
        for entry in entries:
            if entry.is_dir():
                if entry.name.startswith("."):
                    print(f"[DEBUG] Atlandı (gizli alt klasör): {entry}")
                    continue
                if is_fabrics_dir_name(entry.name):
                    print(f"[DEBUG] Atlandı (kumaslar klasörü — kumaş dokusu olarak ayrıldı): {entry}")
                    fabric_dirs.append(entry)
                    continue
                print(f"[DEBUG] Görülen ürün alt klasörü: {entry}")
                _walk(entry)
            elif entry.is_file():
                if entry.name.startswith("."):
                    print(f"[DEBUG] Atlandı (gizli dosya): {entry}")
                    continue
                if entry.suffix.lower() in PRODUCT_IMAGE_EXTS:
                    product_images.append(entry)
                else:
                    print(f"[DEBUG] Atlandı (desteklenmeyen dosya uzantısı '{entry.suffix}'): {entry}")

    _walk(prod_dir)
    return product_images, fabric_dirs


def discover_drive_catalog(drive_root: Path) -> Tuple[Dict[str, Dict[str, Any]], List[Dict[str, Any]]]:
    """
    Google Drive'daki /content/drive/MyDrive/InciHome_3D/koleksiyonlar/<koleksiyon>/<oda>/<urun>/
    yapısını Tek Yetkili Kaynak (Drive-First) olarak tarar.

    Kurallar:
      - <koleksiyon>/<oda>/<urun>/ altındaki tüm .jpg, .jpeg, .png dosyaları (parantez etiketi
        şartı aranmadan, kumaslar klasörü hariç) ana ürün fotoğrafı olarak kabul edilir.
      - Tarama sırasında görülen ve atlanan tüm klasörler [DEBUG] önekiyle ekrana yazdırılır.

    Döndürür:
      - active_collections: Drive'da aktif olarak bulunan her koleksiyonun kök ID + görünen ad + oda haritası
      - tasks: Her ürün fotoğrafı ve ilişkili kumaslar/ klasörü için üretim görevi listesi
    """
    active_collections: Dict[str, Dict[str, Any]] = {}
    tasks: List[Dict[str, Any]] = []

    print(f"[DEBUG] Drive taraması başlatılıyor: {drive_root}")
    if not drive_root.exists():
        print(f"[UYARI] Drive kök klasörü bulunamadı: {drive_root}")
        return active_collections, tasks

    seen_slugs_by_room: Dict[Tuple[str, str], set] = {}

    for col_entry in sorted(drive_root.iterdir(), key=lambda p: p.name.lower()):
        if not col_entry.is_dir():
            print(f"[DEBUG] Atlandı (kök düzeyinde klasör değil): {col_entry}")
            continue
        if col_entry.name.startswith("."):
            print(f"[DEBUG] Atlandı (gizli klasör): {col_entry}")
            continue
        if is_fabrics_dir_name(col_entry.name):
            print(f"[DEBUG] Atlandı (kök düzeyinde kumaslar klasörü): {col_entry}")
            continue

        col_dir = col_entry
        col_slug = normalize_collection_slug(col_dir.name)
        col_label = normalize_collection_label(col_dir.name)
        col_fabrics_dir = find_fabrics_dir(col_dir)
        print(f"[DEBUG] Görülen koleksiyon klasörü: {col_dir} -> slug='{col_slug}', ad='{col_label}'")

        col_meta = active_collections.setdefault(col_slug, {
            "slug": col_slug,
            "ad": col_label,
            "source_dirs": [],
            "rooms": set(),
        })
        col_meta["source_dirs"].append(col_dir.name)

        for room_entry in sorted(col_dir.iterdir(), key=lambda p: p.name.lower()):
            if not room_entry.is_dir():
                print(f"[DEBUG] Atlandı (koleksiyon düzeyinde klasör değil): {room_entry}")
                continue
            if room_entry.name.startswith("."):
                print(f"[DEBUG] Atlandı (gizli klasör): {room_entry}")
                continue
            if is_fabrics_dir_name(room_entry.name):
                print(f"[DEBUG] Atlandı (koleksiyon kumaslar klasörü — kumaş dokusu olarak ayrıldı): {room_entry}")
                continue

            room_dir = room_entry
            room_type = normalize_room_type(room_dir.name)
            if room_type is None:
                print(
                    f"[DEBUG] Atlandı (tanınmayan oda klasörü): {room_dir} | "
                    "desteklenen oda tipleri: salon, kose-salon, yemek, yatak"
                )
                continue

            print(f"[DEBUG] Görülen oda klasörü: {room_dir} -> oda_tipi='{room_type}'")
            col_meta["rooms"].add(room_type)
            room_fabrics_dir = find_fabrics_dir(room_dir)
            room_seen_slugs = seen_slugs_by_room.setdefault((col_slug, room_type), set())

            # A) Doğrudan oda klasörü içindeki ana ürün fotoğrafları (.jpg, .jpeg, .png)
            for file_entry in sorted(p for p in room_dir.iterdir() if p.is_file()):
                if file_entry.name.startswith("."):
                    print(f"[DEBUG] Atlandı (gizli dosya): {file_entry}")
                    continue
                if file_entry.suffix.lower() not in PRODUCT_IMAGE_EXTS:
                    print(f"[DEBUG] Atlandı (desteklenmeyen dosya uzantısı '{file_entry.suffix}'): {file_entry}")
                    continue
                prod_tag = extract_bracket_tag(file_entry.stem)
                prod_clean = strip_bracket_tags(file_entry.stem) or prod_tag or file_entry.stem
                prod_slug = _unique_slug(slugify(prod_clean), room_seen_slugs)
                prod_label = prettify_label(prod_clean)
                fabric_dirs = _dedupe_paths([room_fabrics_dir, col_fabrics_dir])
                print(f"[DEBUG] Ana ürün fotoğrafı kabul edildi (oda içi): {file_entry} -> slug='{prod_slug}'")
                tasks.append({
                    "collection_slug": col_slug,
                    "collection_label": col_label,
                    "room_type": room_type,
                    "product_slug": prod_slug,
                    "product_label": prod_label,
                    "product_tag": prod_tag,
                    "product_dir_name": "",
                    "image_path": file_entry,
                    "fabric_dirs": fabric_dirs,
                })

            # B) Ürün klasörleri: <koleksiyon>/<oda>/<urun>/ altındaki TÜM .jpg/.jpeg/.png dosyaları
            #    (parantez etiketi şartı aranmaz; kumaslar klasörü hariç tutulur)
            for prod_entry in sorted(p for p in room_dir.iterdir() if p.is_dir()):
                if prod_entry.name.startswith("."):
                    print(f"[DEBUG] Atlandı (gizli klasör): {prod_entry}")
                    continue
                if is_fabrics_dir_name(prod_entry.name):
                    print(f"[DEBUG] Atlandı (oda kumaslar klasörü — kumaş dokusu olarak ayrıldı): {prod_entry}")
                    continue

                prod_dir = prod_entry
                print(f"[DEBUG] Görülen ürün klasörü: {prod_dir}")
                prod_imgs, prod_fabric_dirs = collect_product_images_and_fabrics(prod_dir)

                if not prod_imgs:
                    print(f"[DEBUG] Atlandı (ürün klasöründe .jpg/.jpeg/.png fotoğraf bulunamadı): {prod_dir}")
                    continue

                prod_dir_tag = extract_bracket_tag(prod_dir.name)
                prod_dir_clean = strip_bracket_tags(prod_dir.name) or prod_dir_tag or prod_dir.name
                prod_dir_slug = slugify(prod_dir_clean)
                fabric_dirs = _dedupe_paths([*prod_fabric_dirs, room_fabrics_dir, col_fabrics_dir])

                for img_path in prod_imgs:
                    img_tag = extract_bracket_tag(img_path.stem)
                    img_clean = strip_bracket_tags(img_path.stem) or img_tag or img_path.stem
                    img_slug = slugify(img_clean)
                    rel_parent_parts = [
                        slugify(strip_bracket_tags(part) or part)
                        for part in img_path.relative_to(prod_dir).parent.parts
                    ]

                    if len(prod_imgs) == 1 and not rel_parent_parts:
                        base_slug = prod_dir_slug
                        prod_label = prettify_label(prod_dir_clean)
                    elif not rel_parent_parts and (
                        img_slug == prod_dir_slug or img_slug.startswith(f"{prod_dir_slug}-")
                    ):
                        base_slug = img_slug
                        prod_label = prettify_label(img_clean)
                    else:
                        raw_parts = [prod_dir_slug, *rel_parent_parts, img_slug]
                        deduped_parts: List[str] = []
                        for part in raw_parts:
                            if part and (not deduped_parts or deduped_parts[-1] != part):
                                deduped_parts.append(part)
                        base_slug = "-".join(deduped_parts) or prod_dir_slug
                        prod_label = f"{prettify_label(prod_dir_clean)} - {prettify_label(img_clean)}"

                    prod_slug = _unique_slug(base_slug, room_seen_slugs)
                    print(
                        f"[DEBUG] Ana ürün fotoğrafı kabul edildi: {img_path} -> "
                        f"slug='{prod_slug}', ad='{prod_label}'"
                    )
                    tasks.append({
                        "collection_slug": col_slug,
                        "collection_label": col_label,
                        "room_type": room_type,
                        "product_slug": prod_slug,
                        "product_label": prod_label,
                        "product_tag": img_tag or prod_dir_tag,
                        "product_dir_name": prod_dir.name,
                        "image_path": img_path,
                        "fabric_dirs": fabric_dirs,
                    })

    return active_collections, tasks


def discover_room_tasks(drive_root: Path) -> List[Dict[str, Any]]:
    """Geriye dönük uyumluluk sarmalayıcısı."""
    _, tasks = discover_drive_catalog(drive_root)
    return tasks


# ---------------------------------------------------------------------------
# 6. GitHub Otomatik Senkronizasyon (git add / commit / push origin main)
# ---------------------------------------------------------------------------
def run_git(args: List[str], check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git"] + args,
        cwd=str(REPO_ROOT),
        text=True,
        capture_output=True,
        check=check,
    )


def git_sync_to_origin_main(summary_items: List[str]) -> bool:
    """Yeni dosya üretildiyse .blend/100MB korumasıyla origin main'e pushlar."""
    status = run_git(["status", "--porcelain"], check=True)
    if not status.stdout.strip():
        print("[GIT] Değişiklik yok, commit/push atlandı.")
        return False

    # Git kimlik bilgileri Colab'da ayarlı değilse güvenli varsayılan ata
    name_chk = run_git(["config", "user.name"], check=False)
    if not name_chk.stdout.strip():
        run_git(["config", "user.name", "Inci Home Colab 3D Worker"])
    email_chk = run_git(["config", "user.email"], check=False)
    if not email_chk.stdout.strip():
        run_git(["config", "user.email", "colab-worker@incihome.local"])

    # Büyük medya gönderimlerinde bağlantı kopmasını önlemek için HTTP/1.1
    run_git(["config", "http.version", "HTTP/1.1"], check=False)

    # Sadece izinli web çıktılarını stage et (asla .blend ekleme)
    run_git(["add", "public/models/koleksiyonlar"])

    # Stage edilen dosya boyut & .blend güvenlik kontrolü
    staged = run_git(["diff", "--cached", "--name-only"], check=True).stdout.splitlines()
    for rel in staged:
        if rel.endswith(".blend") or ".blend" in Path(rel).name:
            raise RuntimeError(f"Güvenlik ihlali: .blend dosyası stage edildi: {rel}")
        fp = REPO_ROOT / rel
        if fp.exists() and fp.stat().st_size > MAX_GITHUB_FILE_BYTES:
            raise RuntimeError(f"Güvenlik ihlali: 95 MB üzeri dosya stage edildi: {rel}")

    if not staged:
        print("[GIT] Stage edilecek yeni 3D çıktı bulunamadı.")
        return False

    short_summary = ", ".join(summary_items[:4])
    if len(summary_items) > 4:
        short_summary += f" (+{len(summary_items) - 4} ürün)"
    commit_msg = f"Auto-generate 3D showroom models & PBR maps: {short_summary}"

    run_git(["commit", "-m", commit_msg], check=True)
    print(f"[GIT] Commit oluşturuldu: {commit_msg}")

    # Colab'da GITHUB_TOKEN tanımlıysa kimlik doğrulamalı push URL kullan (token'ı loglama!)
    gh_token = os.environ.get("GITHUB_TOKEN", "").strip()
    if gh_token:
        orig_url = run_git(["remote", "get-url", "origin"], check=True).stdout.strip()
        if orig_url.startswith("https://") and "@" not in orig_url:
            auth_url = orig_url.replace("https://", f"https://x-access-token:{gh_token}@", 1)
            push_proc = subprocess.run(
                ["git", "push", auth_url, "HEAD:main"],
                cwd=str(REPO_ROOT),
                text=True,
                capture_output=True,
                check=False,
            )
            if push_proc.returncode != 0:
                safe_err = push_proc.stderr.replace(gh_token, "***")
                raise RuntimeError(f"GitHub push hatası: {safe_err}")
            print("[GIT] origin main başarıyla güncellendi (GITHUB_TOKEN).")
            return True

    push_proc = run_git(["push", "origin", "main"], check=False)
    if push_proc.returncode != 0:
        raise RuntimeError(f"GitHub push hatası: {push_proc.stderr}")
    print("[GIT] origin main başarıyla güncellendi.")
    return True


# ---------------------------------------------------------------------------
# 7. Otonom Colab GPU Kapatma
# ---------------------------------------------------------------------------
def unassign_colab_runtime(enabled: bool = True) -> None:
    if not enabled:
        print("[COLAB] --no-unassign aktif, GPU oturumu açık bırakıldı.")
        return
    try:
        from google.colab import runtime  # type: ignore

        print("[COLAB] İşlem tamamlandı. GPU oturumu otomatik kapatılıyor (runtime.unassign)...")
        runtime.unassign()
    except ImportError:
        print("[COLAB] Google Colab ortamı dışında çalışılıyor; runtime.unassign() atlandı.")
    except Exception as exc:
        print(f"[COLAB] runtime.unassign() uyarısı: {exc}")


# ---------------------------------------------------------------------------
# 8. Ana Çalışma Hattı (Tek Yetkili Kaynak: Google Drive — Drive-First)
# ---------------------------------------------------------------------------
def _catalog_fingerprint(cat: Dict[str, Any]) -> str:
    clone = {k: v for k, v in cat.items() if k != "son_guncelleme"}
    return json.dumps(clone, ensure_ascii=False, sort_keys=True)


def process_all(drive_root: Path, force: bool = False, dry_run: bool = False) -> Tuple[bool, List[str]]:
    prev_catalog = load_catalog()
    prev_fingerprint = _catalog_fingerprint(prev_catalog)
    prev_cols = prev_catalog.get("koleksiyonlar") or {}

    active_collections, tasks = discover_drive_catalog(drive_root)
    active_slugs = set(active_collections.keys())

    print(
        f"[TARAMA] Drive-First tarama tamamlandı ({drive_root}): "
        f"{len(active_slugs)} aktif koleksiyon ({', '.join(sorted(active_slugs)) or 'yok'}), "
        f"{len(tasks)} ürün kaynağı."
    )

    if not active_slugs:
        print("[UYARI] Drive klasöründe aktif koleksiyon bulunamadı; katalog değiştirilmedi (güvenlik koruması).")
        return False, []

    # Eski katalogdaki drive-dışı koleksiyonların .glb dosyaları DİSKTE KORUNUR (asla silinmez),
    # ancak katalog_haritasi.json'daki 'koleksiyonlar' haritası YALNIZCA Drive'daki aktif
    # koleksiyonlardan sıfırdan derlenir.
    catalog = {
        "sema_surumu": prev_catalog.get("sema_surumu", "2.0"),
        "kaynak_modu": "drive-first",
        "son_guncelleme": prev_catalog.get("son_guncelleme", ""),
        "aciklama": prev_catalog.get(
            "aciklama",
            "İnci Home 3D Showroom merkezi katalog haritası (Google Drive Tek Yetkili Kaynak — Drive-First).",
        ),
        "aktif_koleksiyonlar": list(active_collections.keys()),
        "mevcut-odalar": prev_catalog.get("mevcut-odalar", []),
        "oda_tipleri": prev_catalog.get("oda_tipleri", {}),
        "ortak_pbr_kumaslar": prev_catalog.get("ortak_pbr_kumaslar", []),
        "koleksiyonlar": {},
    }

    # Drive'daki her aktif koleksiyonu sıfırdan (önceden GitHub'da hiç olmasa bile) oluştur
    for col_slug, col_meta in active_collections.items():
        prev_col = prev_cols.get(col_slug) or {}
        catalog["koleksiyonlar"][col_slug] = {
            "ad": col_meta["ad"],
            "aciklama": prev_col.get("aciklama") or f"{col_meta['ad']} 3D showroom kurgusu.",
            "urun_sayfasi": prev_col.get("urun_sayfasi") or "anasayfa.html",
            "odalar": _empty_rooms_map(),
        }

    # Önceden GitHub'da bulunan mevcut-odalar kayıtlarını Drive-First filtresiyle işaretle ve bağla
    for mevcut in catalog["mevcut-odalar"]:
        m_col = normalize_collection_slug(mevcut.get("koleksiyon", ""))
        m_rt = normalize_room_type(mevcut.get("oda_tipi", "")) or "salon"
        mevcut["koleksiyon"] = m_col
        mevcut["oda_tipi"] = m_rt
        is_active = m_col in active_slugs
        mevcut["aktif"] = is_active
        if is_active:
            catalog["koleksiyonlar"][m_col]["odalar"][m_rt]["mevcut_oda_id"] = mevcut.get("id")

    archived_cols = sorted(set(prev_cols.keys()) - active_slugs)
    if archived_cols:
        print(
            f"[DRIVE-FIRST] Drive'da bulunmayan eski koleksiyonlar katalogdan gizlendi "
            f"(mevcut .glb yedekleri korundu): {', '.join(archived_cols)}"
        )

    pipeline = TripoSRPipeline()
    any_new_files = False
    produced_labels: List[str] = []

    # Oda bazlı kullanılmış yerleşim slotlarını izle
    room_used_slots: Dict[Tuple[str, str], set] = {}
    room_fallback_idx: Dict[Tuple[str, str], int] = {}

    for task in tasks:
        col_slug = task["collection_slug"]
        room_type = task["room_type"]
        prod_slug = task["product_slug"]
        prod_label = task["product_label"]
        img_path: Path = task["image_path"]
        fabric_dirs: List[Path] = task["fabric_dirs"]

        out_room_dir = MODELS_ROOT / col_slug / room_type
        out_glb_path = out_room_dir / f"{prod_slug}.glb"
        out_fabrics_dir = out_room_dir / "kumaslar"

        room_entry = catalog["koleksiyonlar"][col_slug]["odalar"][room_type]
        mobilyalar: List[Dict[str, Any]] = room_entry["mobilyalar"]

        # Önceki katalogda bu ürünün atanmış koordinat/QA bilgisi varsa referans al
        prev_room_items = (
            prev_cols.get(col_slug, {})
            .get("odalar", {})
            .get(room_type, {})
            .get("mobilyalar", [])
        )
        prev_item = next((m for m in prev_room_items if m.get("id") == prod_slug), None)

        # 1) PBR Kumaş Haritalarını (1024x1024) üret
        product_fabrics: List[Dict[str, Any]] = []
        seen_fabric_slugs = set()
        for fdir in fabric_dirs:
            for fimg in sorted(p for p in fdir.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTS):
                fslug = slugify(fimg.stem)
                if fslug in seen_fabric_slugs:
                    continue
                seen_fabric_slugs.add(fslug)
                if dry_run:
                    print(f"  [DRY-RUN] PBR kumaş üretilecek: {fimg.name} -> {out_fabrics_dir}/{fslug}_*.jpg")
                    continue
                fentry, fcreated = generate_pbr_fabric_maps(fimg, out_fabrics_dir, fslug, force=force)
                product_fabrics.append(fentry)
                if fcreated:
                    any_new_files = True

        # 2) GLB zaten varsa yeniden üretme (mevcut .glb korunur), yoksa TripoSR + trimesh QA üret
        role, target_w, max_h = infer_furniture_role(
            img_path.stem,
            bracket_tag=task.get("product_tag"),
            fallback_names=[task.get("product_dir_name") or "", prod_slug],
        )
        qa_report = None
        if out_glb_path.exists() and not force:
            print(f"[MEVCUT] {to_posix_relpath(out_glb_path)} zaten mevcut, TripoSR atlandı.")
        else:
            if dry_run:
                print(f"[DRY-RUN] TripoSR çalıştırılacak: {img_path} -> {out_glb_path}")
                continue
            print(f"\n[ÜRETİM] {col_slug}/{room_type}/{prod_slug} ({img_path.name})")
            raw_mesh = pipeline.generate_trimesh(img_path)
            first_albedo = Path(REPO_ROOT / product_fabrics[0]["albedo"]) if product_fabrics else None
            qa_report = qa_and_export_glb(
                raw_mesh=raw_mesh,
                out_glb_path=out_glb_path,
                role=role,
                target_width_m=target_w,
                max_height_m=max_h,
                default_pbr_albedo=first_albedo,
            )
            any_new_files = True
            produced_labels.append(f"{col_slug}/{room_type}/{prod_slug}")

        if dry_run:
            continue

        # 3) Katalog haritasına iç mimar koordinatlarıyla işle
        key = (col_slug, room_type)
        used = room_used_slots.setdefault(key, set())
        fb_idx = room_fallback_idx.get(key, 0)

        if prev_item and isinstance(prev_item.get("position"), list):
            pos = list(prev_item["position"])
            rot_y = float(prev_item.get("rotation_y", 0.0))
        else:
            pos, rot_y = assign_interior_architect_slot(room_type, role, used, catalog, fb_idx)
            room_fallback_idx[key] = fb_idx + 1

        item_record: Dict[str, Any] = {
            "id": prod_slug,
            "ad": prod_label,
            "tur": role,
            "glb_url": to_posix_relpath(out_glb_path),
            "position": pos,
            "rotation_y": rot_y,
            "scale": list(prev_item.get("scale", [1.0, 1.0, 1.0])) if prev_item else [1.0, 1.0, 1.0],
            "kumaslar": product_fabrics,
        }
        if qa_report:
            item_record["qa"] = qa_report
        elif prev_item and prev_item.get("qa"):
            item_record["qa"] = prev_item["qa"]

        # Aynı oda içinde çift kayıt önle
        existing_idx = next((i for i, m in enumerate(mobilyalar) if m.get("id") == prod_slug), None)
        if existing_idx is None:
            mobilyalar.append(item_record)
        else:
            mobilyalar[existing_idx] = item_record

        # Oda düzeyinde benzersiz kumaş havuzunu güncelle
        if product_fabrics:
            room_kumas_map = {k["id"]: k for k in room_entry.get("kumaslar", [])}
            for pf in product_fabrics:
                room_kumas_map[pf["id"]] = pf
            room_entry["kumaslar"] = list(room_kumas_map.values())

    if dry_run:
        return False, []

    deduplicate_catalog_collections(catalog, allowed_collection_slugs=active_slugs)
    catalog_changed = _catalog_fingerprint(catalog) != prev_fingerprint

    if any_new_files or catalog_changed:
        save_catalog(catalog, allowed_collection_slugs=active_slugs)
        print(
            f"[KATALOG] Drive-First harita güncellendi ({len(active_slugs)} aktif koleksiyon): "
            f"{to_posix_relpath(CATALOG_JSON_PATH)}"
        )
        if not produced_labels:
            produced_labels = [f"drive-sync({','.join(sorted(active_slugs))})"]
        return True, produced_labels

    return False, []


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="İnci Home Tam Otonom Google Colab 3D Showroom Üretim İşçisi"
    )
    parser.add_argument(
        "--drive-root",
        type=str,
        default=os.environ.get("INCI_DRIVE_ROOT", DEFAULT_DRIVE_ROOT),
        help=f"Google Drive koleksiyon kök klasörü (varsayılan: {DEFAULT_DRIVE_ROOT})",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Mevcut üretilmiş .glb ve PBR haritalarını yeniden üret",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Model üretmeden ve git push yapmadan yalnızca taranacak ürünleri listele",
    )
    parser.add_argument(
        "--auto-install",
        action="store_true",
        help="Colab ortamında rembg, trimesh ve TripoSR bağımlılıklarını otomatik kur",
    )
    parser.add_argument(
        "--no-git-push",
        action="store_true",
        help="Otomatik git commit / push origin main adımını atla",
    )
    parser.add_argument(
        "--no-unassign",
        action="store_true",
        help="İşlem bitiminde google.colab.runtime.unassign() çağrısını devre dışı bırak",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    exit_code = 0

    try:
        ensure_colab_dependencies(auto_install=args.auto_install)
        changed, produced = process_all(
            drive_root=Path(args.drive_root),
            force=args.force,
            dry_run=args.dry_run,
        )

        if changed and not args.dry_run and not args.no_git_push:
            git_sync_to_origin_main(produced or ["katalog-guncelleme"])
        elif not changed:
            print("[SONUÇ] Yeni üretilecek ürün veya kumaş bulunamadı.")
    except Exception as exc:
        exit_code = 1
        print(f"\n[HATA] Otonom 3D üretim hattında hata oluştu: {exc}", file=sys.stderr)
        traceback.print_exc()
    finally:
        # Yeni dosya üretilsin ya da hata alınsın Colab GPU oturumunu güvenli kapat
        unassign_colab_runtime(enabled=not args.no_unassign)

    return exit_code


if __name__ == "__main__":
    sys.exit(main())
