import os, sys, json, subprocess
from pathlib import Path
import numpy as np
import torch
from PIL import Image
from rembg import remove
REPO_DIR = Path('/content/magaza-web')
SOURCE_DIR = REPO_DIR / 'kaynak-fotograflar'
MODELS_DIR = REPO_DIR / 'public' / 'models'
DATA_FILE = REPO_DIR / 'data' / 'products.js'
BASLIKLAR = {'velar':'Velar Koleksiyonu','ekol':'Ekol Koleksiyonu','okyanus':'Okyanus Koleksiyonu','diva':'Diva Koleksiyonu','zirve':'Zirve Koleksiyonu','bulut':'Bulut Koleksiyonu','pirlanta':'Pırlanta Koleksiyonu','yildiz':'Yıldız Koleksiyonu','alyans':'Alyans Koleksiyonu','uyku-merkezi':'Uyku Merkezi','yasam-odasi':'Yaşam Odası','yemek-odasi':'Yemek Odası','yatak-odasi':'Yatak Odası','kose-takimli-odasi':'Köşe Takımlı Odası','kose-takimi':'Köşe Takımı','berjer':'Berjer','uclu-kanepe':'Üçlü Kanepe','orta-sehpa':'Orta Sehpa','zigon-sehpa':'Zigon Sehpa','tv-unitesi':'TV Ünitesi','konsol':'Konsol','ayna':'Ayna','masa':'Yemek Masası','sandalye':'Sandalye','gumusluk':'Gümüşlük','dresuar':'Dresuar','dolap':'Gardırop','karyola':'Karyola','sifonyer':'Şifonyer','puf':'Puf','komodin':'Komodin','puflu-kose':'Puflu Köşe'}
def isim(s): return BASLIKLAR.get(s, s.replace('-', ' ').title())
def en_iyi_aciyi_sec(resim_listesi):
    en_iyi_tmz, en_iyi_yol, en_yuksek_skor = None, resim_listesi[0], -1.0
    for p in resim_listesi:
        try:
            tmz = remove(Image.open(p).convert('RGBA'))
            alfa = np.array(tmz)[:, :, 3]
            doluluk = float((alfa > 128).mean())
            keskinlik = float(np.abs(np.diff(alfa.astype(np.float32), axis=1)).mean())
            skor = doluluk * 100.0 + keskinlik
            if skor > en_yuksek_skor:
                en_yuksek_skor, en_iyi_tmz, en_iyi_yol = skor, tmz, p
        except Exception:
            continue
    return en_iyi_tmz, en_iyi_yol
def main():
    sys.path.insert(0, '/content/TripoSR')
    from tsr.system import TSR
    from tsr.utils import resize_foreground
    dev = 'cuda:0' if torch.cuda.is_available() else 'cpu'
    print('[BASLATILIYOR] Cihaz:', dev, '| NumPy:', np.__version__, flush=True)
    uz = {'.jpg', '.jpeg', '.png', '.webp'}
    liste = []
    for k in sorted(SOURCE_DIR.iterdir()):
        if not k.is_dir(): continue
        for o in sorted(k.iterdir()):
            if not o.is_dir(): continue
            alt = [d for d in sorted(o.iterdir()) if d.is_dir()]
            if alt:
                for p in alt:
                    r = [x for x in sorted(p.iterdir()) if x.is_file() and x.suffix.lower() in uz]
                    if r: liste.append((k.name, o.name, p.name, r))
            else:
                r = [x for x in sorted(o.iterdir()) if x.is_file() and x.suffix.lower() in uz]
                if r: liste.append((k.name, o.name, o.name, r))
    print('[TARAMA] Dolu urun sayisi:', len(liste), flush=True)
    if not liste: return
    model = TSR.from_pretrained('stabilityai/TripoSR', config_name='config.yaml', weight_name='model.ckpt')
    model.renderer.set_chunk_size(8192)
    model.to(dev)
    urunler, sayac = [], 0
    for idx, (kol, oda, slug, img_list) in enumerate(liste, 1):
        hdf = MODELS_DIR / kol / oda
        hdf.mkdir(parents=True, exist_ok=True)
        glb = hdf / f'{slug}.glb'
        wpath = f'/public/models/{kol}/{oda}/{slug}.glb'
        print(f'[{idx}/{len(liste)}] {kol}/{oda}/{slug} -> {len(img_list)} aci taraniyor...', flush=True)
        try:
            tmz, secilen_p = en_iyi_aciyi_sec(img_list)
            if tmz is None: tmz = remove(Image.open(img_list[0]).convert('RGBA'))
            print(f'   [SECILEN ACI] {secilen_p.name} ({len(img_list)} fotograf icinden)', flush=True)
            hzr = resize_foreground(tmz, 0.85)
            rgb = np.array(hzr).astype(np.float32) / 255.0
            rgb = rgb[:,:,:3] * rgb[:,:,3:4] + (1 - rgb[:,:,3:4]) * 0.5
            pil = Image.fromarray((rgb * 255.0).astype(np.uint8))
            with torch.no_grad(): sc = model([pil], device=dev)
            meshes = model.extract_mesh(sc, has_vertex_color=True, resolution=256)
            meshes[0].export(str(glb))
            sayac += 1
            print('   [TAMAM]', wpath, flush=True)
            tum_gorseller = [f'/kaynak-fotograflar/{kol}/{oda}/{slug}/{x.name}' if x.parent.name == slug else f'/kaynak-fotograflar/{kol}/{oda}/{x.name}' for x in img_list]
            urunler.append({'id':f'{kol}-{oda}-{slug}','collection':kol,'collectionName':isim(kol),'room':oda,'roomName':isim(oda),'part':slug,'name':isim(slug),'modelUrl':wpath,'images':tum_gorseller})
        except Exception as e:
            print('   [HATA]', slug, e, flush=True)
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    DATA_FILE.write_text('window.INCI_PRODUCTS = ' + json.dumps(urunler, ensure_ascii=False, indent=2) + ';\nexport default window.INCI_PRODUCTS;\n', encoding='utf-8')
    os.chdir(REPO_DIR)
    subprocess.run(['git', 'config', 'user.email', 'bot@incihomemaras.com'], check=True)
    subprocess.run(['git', 'config', 'user.name', 'InciHome Bot'], check=True)
    subprocess.run(['git', 'add', 'scripts/colab_3d_worker.py', 'public/models', 'data/products.js'], check=True)
    subprocess.run(['git', 'commit', '-m', f'3D Katalog Guncellendi ({sayac} urun)'], check=False)
    subprocess.run(['git', 'push', 'origin', 'main'], check=True)
    print(f'[BASARILI] {sayac} urun GitHub ve Vercel yayinina gonderildi!', flush=True)
if __name__ == '__main__': main()