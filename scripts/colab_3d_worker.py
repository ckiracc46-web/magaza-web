import os, sys, json, glob, shutil, subprocess
from pathlib import Path
import numpy as np
import torch
from PIL import Image
from rembg import remove

REPO_DIR = Path("/content/magaza-web")
SOURCE_DIR = REPO_DIR / "kaynak-fotograflar"
MODELS_DIR = REPO_DIR / "public" / "models"
DATA_FILE = REPO_DIR / "data" / "products.js"

BASLIKLAR = {
    "velar": "Velar Koleksiyonu",
    "ekol": "Ekol Koleksiyonu",
    "okyanus": "Okyanus Koleksiyonu",
    "diva": "Diva Koleksiyonu",
    "zirve": "Zirve Koleksiyonu",
    "bulut": "Bulut Koleksiyonu",
    "pirlanta": "Pırlanta Koleksiyonu",
    "yildiz": "Yıldız Koleksiyonu",
    "alyans": "Alyans Koleksiyonu",
    "uyku-merkezi": "Uyku Merkezi",
    "yasam-odasi": "Yaşam Odası",
    "yemek-odasi": "Yemek Odası",
    "yatak-odasi": "Yatak Odası",
    "kose-takimli-odasi": "Köşe Takımlı Odası",
    "kose-takimi": "Köşe Takımı",
    "yatak-seti-1": "Yatak Seti 1",
    "yatak-seti-2": "Yatak Seti 2",
    "yatak-seti-3": "Yatak Seti 3",
    "yatak-seti-4": "Yatak Seti 4",
    "yatak-seti-5": "Yatak Seti 5",
}

def guzel_isim(slug):
    return BASLIKLAR.get(slug, slug.replace("-", " ").title())

def main():
    sys.path.insert(0, "/content/TripoSR")
    from tsr.system import TSR
    from tsr.utils import remove_background, resize_foreground

    device = "cuda:0" if torch.cuda.is_available() else "cpu"
    print(f"[BAŞLATILIYOR] Cihaz: {device} | Kaynak: {SOURCE_DIR}")

    resim_uzantilari = {".jpg", ".jpeg", ".png", ".webp"}
    islem_listesi = []

    for kol_dir in sorted(SOURCE_DIR.iterdir()):
        if not kol_dir.is_dir():
            continue
        for oda_dir in sorted(kol_dir.iterdir()):
            if not oda_dir.is_dir():
                continue
            # Oda klasörünün doğrudan içindeki veya alt ürün klasörlerindeki tüm resimleri tara
            resimler = [
                p for p in sorted(oda_dir.rglob("*"))
                if p.is_file() and p.suffix.lower() in resim_uzantilari
            ]
            for img_path in resimler:
                urun_adi = img_path.stem if img_path.parent == oda_dir else img_path.parent.name
                islem_listesi.append((kol_dir.name, oda_dir.name, urun_adi, img_path))

    print(f"[TARAMA] Toplam {len(islem_listesi)} adet ürün fotoğrafı bulundu.")
    if not islem_listesi:
        print("[BİLGİ] Henüz kaynak-fotograflar/ altında fotoğraf yok. Fotoğraf yükledikten sonra tekrar çalıştırın.")
        return

    print("[MODEL] TripoSR 3D motoru yükleniyor...")
    model = TSR.from_pretrained("stabilityai/TripoSR", config_name="config.yaml", weight_name="model.ckpt")
    model.renderer.set_chunk_size(8192)
    model.to(device)

    urunler_json = []
    uretilen_sayisi = 0

    for idx, (kol, oda, urun_slug, img_path) in enumerate(islem_listesi, 1):
        hedef_klasor = MODELS_DIR / kol / oda
        hedef_klasor.mkdir(parents=True, exist_ok=True)
        glb_adi = f"{urun_slug}.glb"
        glb_yolu = hedef_klasor / glb_adi
        web_model_yolu = f"/public/models/{kol}/{oda}/{glb_adi}"

        print(f"[{idx}/{len(islem_listesi)}] Üretiliyor -> {kol}/{oda}/{glb_adi}")
        try:
            ham_img = Image.open(img_path).convert("RGBA")
            temiz_img = remove(ham_img)
            hazir_img = resize_foreground(temiz_img, 0.85)
            rgb_img = np.array(hazir_img).astype(np.float32) / 255.0
            rgb_img = rgb_img[:, :, :3] * rgb_img[:, :, 3:4] + (1 - rgb_img[:, :, 3:4]) * 0.5
            pil_hazir = Image.fromarray((rgb_img * 255.0).astype(np.uint8))

            with torch.no_grad():
                scene_codes = model([pil_hazir], device=device)
            meshes = model.extract_mesh(scene_codes, has_vertex_color=True, resolution=256)
            meshes[0].export(str(glb_yolu))
            uretilen_sayisi += 1
            print(f"   [TAMAM] Kaydedildi: {web_model_yolu}")

            urunler_json.append({
                "id": f"{kol}-{oda}-{urun_slug}",
                "collection": kol,
                "collectionName": guzel_isim(kol),
                "room": oda,
                "roomName": guzel_isim(oda),
                "name": guzel_isim(urun_slug),
                "modelUrl": web_model_yolu
            })
        except Exception as e:
            print(f"   [HATA] {img_path.name} işlenemedi: {e}")

    # data/products.js dosyasını yeni koleksiyonlarla güncelle
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    js_icerik = f"// Otomatik uretilen Inci Home 3D urun kataloğu\nwindow.INCI_PRODUCTS = {json.dumps(urunler_json, ensure_ascii=False, indent=2)};\nexport default window.INCI_PRODUCTS;\n"
    DATA_FILE.write_text(js_icerik, encoding="utf-8")

    # Değişiklikleri GitHub'a gönder
    os.chdir(REPO_DIR)
    subprocess.run(["git", "config", "user.email", "bot@incihomemaras.com"], check=True)
    subprocess.run(["git", "config", "user.name", "InciHome Bot"], check=True)
    subprocess.run(["git", "add", "public/models", "data/products.js"], check=True)
    subprocess.run(["git", "commit", "-m", f"3D Katalog Guncellendi ({uretilen_sayisi} model)"], check=False)
    subprocess.run(["git", "push", "origin", "main"], check=True)
    print(f"[BAŞARILI] Toplam {uretilen_sayisi} model GitHub'a yüklendi ve Vercel yayını tetiklendi!")

if __name__ == "__main__":
    main()
