# GEMINI.md — İnci Home Showroom Proje Rehberi

Bu belge, **İnci Home Showroom** web uygulaması, mevcut 3D modellerin korunması, tam otonom Google Colab 3D üretim hattı (`scripts/colab_3d_worker.py`), standart klasör yapısı, kurumsal tasarım standartları ve zorunlu Git senkronizasyon iş akışını kalıcı proje kuralları olarak tanımlar.

---

## 1. Proje Özeti

**İnci Home Showroom**, Kahramanmaraş (Turgut Özal Bulvarı, Onikişubat) merkezli İnci Home mobilya mağazası için geliştirilmiş, derleme adımı gerektirmeyen (build-free) statik web showroom ve tam otonom interaktif 3D oda turu uygulamasıdır.

### Temel Özellikler
- **Koleksiyon Vitrini:** 6 ana mobilya koleksiyonu (**Ekol, Okyanus, Pırlanta, Alyans, Yıldız, Atlas**), **Velar** 3D serisi ve **Uyku Merkezi** (4 uyku seti).
- **Ürün & Kumaş Konfigüratörü:** 9 kumaş seçeneği (`MT11`, `MT07`, `KT02`, `KT04`, `KT05`, `KT08`, `KT09`, `KT11`, `MT14`), parça bazlı adet seçimi, peşin ve 3/6/9/12 taksit hesaplaması.
- **Seçim Listesi:** Tarayıcı `localStorage` (`inciHomeSelections`) üzerinde kalıcı teklif listesi ve WhatsApp aktarımı.
- **Dinamik Çok Sayfalı A4 Satış Teklifi PDF:** `jsPDF 2.5.1` + `html2canvas 1.4.1` ile müşteri satış teklifi PDF üretimi (ölçü bilgisi içermez).
- **Tam Otonom 3D Showroom (`ekol-3d.html`):** Three.js + `GLTFLoader` + `DRACOLoader` + `RoomEnvironment` + `room-architecture.js` ile hem mevcut hazır `.glb` odalarını (Ekol Oturma, Ekol Yemek, mimari kabuğu tamamlanmış Velar Oturma) hem de `public/models/koleksiyonlar/katalog_haritasi.json` üzerinden tüm koleksiyon/oda (`salon`, `kose-salon`, `yemek`, `yatak`) kurgularını iç mimar koordinatlarıyla yükler; seçili mobilya için canlı PBR kumaş haritası (`_albedo.jpg`, `_normal.jpg`, `_roughness.jpg`) ve yüzey rengi değiştirme imkânı sunar.

---

## 2. Standart Klasör ve Dosya Yapısı

Proje dört net sorumluluk alanına ayrılmıştır: **Web Uygulaması**, **Otonom 3D Üretim Hattı (`scripts/`)**, **Web'e Hazır 3D Modeller & Katalog (`public/models/`)** ve **Ham 3D Kaynaklar (`3d-kaynaklar/`)**.

```text
inci-home-showroom/
├── GEMINI.md                              # Kalıcı proje rehberi, otonom 3D mimari ve zorunlu Git push kuralları
├── README.md                              # Depo özeti
├── .gitignore                             # 3d-kaynaklar/*.blend, *.blend* ve 100 MB+ dosyaları hariç tutar
├── _redirects                             # Statik hosting kök yönlendirmesi (/ -> /Anasayfa.html)
├── .agent/
│   └── rules/
│       └── store-design.md                # Kurumsal tasarım, renk paleti, mobil uyumluluk ve kod koruma kuralları
│
├── [Web Sayfaları — Kök Dizin]
│   ├── anasayfa.html                      # Ana showroom vitrin sayfası
│   ├── ekol.html                          # Koleksiyon I — Ekol (+ 3D Oda Turu bağlantıları)
│   ├── okyanus.html                       # Koleksiyon II — Okyanus
│   ├── pirlanta.html                      # Koleksiyon III — Pırlanta
│   ├── alyans.html                        # Koleksiyon IV — Alyans
│   ├── yildiz.html                        # Koleksiyon V — Yıldız
│   ├── atlas.html                         # Koleksiyon VI — Atlas
│   ├── uyku-merkezi.html                  # Koleksiyon VII — Uyku Merkezi (4 set)
│   ├── ekol-oturma-urun.html              # Ekol Oturma Grubu detay & konfigüratör sayfası
│   ├── urun-detay.html                    # Genel dinamik ürün detay sayfası (?urun=... / ?seri=...&oda=...)
│   ├── ekol-3d.html                       # Three.js 3D Showroom, Modüler Oda & Canlı PBR Kumaş Konfigüratörü
│   ├── *.jpg                              # Koleksiyon kapakları, ürün fotoğrafları ve kumaş kartelaları
│   └── *.mp4                              # Koleksiyon oda tanıtım videoları
│
├── data/
│   └── products.js                        # Merkezi ürün kataloğu (window.INCI_CATALOG)
│
├── assets/
│   ├── css/
│   │   ├── showroom.css                   # Ana kurumsal tasarım sistemi ve responsive stiller
│   │   └── viewer-3d.css                  # 3D showroom, koleksiyon/oda seçici ve canlı PBR panel stilleri
│   └── js/
│       ├── showroom-ui.js                 # Ortak UI, logo/görsel yedekleme, seçim çekmecesi, taksit yardımcıları
│       ├── product-page.js                # Ürün detay sayfası ve kumaş/parça konfigüratörü motoru
│       ├── pdf-generator.js               # Çok sayfalı A4 müşteri satış teklifi PDF üreticisi
│       ├── room-architecture.js           # Prosedürel 360° mimari oda kabuğu (Velar + salon/kose-salon/yemek/yatak)
│       └── ekol-3d-viewer.js              # Three.js ES modülü (mevcut GLB + katalog_haritasi.json + Raycaster + canlı PBR)
│
├── scripts/
│   └── colab_3d_worker.py                 # Tam otonom Google Colab GPU 3D & PBR üretim + Git push + unassign işçisi
│
├── public/
│   ├── images/
│   │   ├── inci-home-logo.svg             # Kurumsal marka logosu
│   │   ├── favicon.svg                    # Site ikonu
│   │   └── apple-touch-icon.png           # Mobil ana ekran ikonu
│   └── models/                            # YALNIZCA web'e hazır .glb modelleri, PBR kumaşlar ve katalog haritası
│       ├── ekol/                          # [KORUNUR] Mevcut tam 360° Ekol oda modelleri (asla silinmez)
│       │   ├── ekol_oturma_odasi.glb      # Ekol Oturma Odası web 3D modeli (Draco)
│       │   └── ekol_yemek_odasi.glb       # Ekol Yemek Odası web 3D modeli (Draco)
│       ├── velar/                         # [KORUNUR] Mevcut Velar mobilya modeli (mimari kabuk web'de tamamlanır)
│       │   └── velar_oturma_odasi.glb     # Velar Oturma Odası 3D mobilya sahnesi
│       └── koleksiyonlar/                 # Tam otonom modüler 3D showroom deposu
│           ├── katalog_haritasi.json      # Merkezi 3D harita (mevcut-odalar + oda_tipleri + koleksiyonlar + koordinatlar)
│           └── <koleksiyon>/              # Örn: ekol, okyanus, pirlanta, alyans, yildiz, atlas, velar
│               └── <oda>/                 # Yalnızca: salon | kose-salon | yemek | yatak
│                   ├── <urun_slug>.glb    # TripoSR + trimesh QA + zemin hizalı modüler mobilya .glb
│                   └── kumaslar/          # 1024x1024 PBR kumaş doku setleri
│                       ├── <kumas>_albedo.jpg
│                       ├── <kumas>_normal.jpg
│                       └── <kumas>_roughness.jpg
│
└── 3d-kaynaklar/                          # Ham 3D çalışma dosyaları, dokular, renderlar ve Blender betikleri
    ├── velar-oturma-odasi.blend           # [Git'te hariç] Velar ham Blender dosyası
    ├── models/                            # [Git'te hariç] Ekol ham .blend / .blend1 kaynak dosyaları
    │   ├── ekol/                          # ekol_uclu, ekol_berjer, ekol_orta_sehpa, ekol_zigon, oda sahneleri
    │   └── ekol_yemek/                    # ekol_yemek_masa, ekol_yemek_sandalye, ekol_konsol
    ├── textures/
    │   └── velar/                         # Velar PBR doku haritaları (albedo, normal, roughness)
    ├── renders/                           # Doğrulama ve kontrol render görselleri (*.png)
    └── scripts/                           # Blender (bpy) üretim, sahne birleştirme ve GLB dışa aktarım betikleri
        ├── build_ekol_*.py                # Modüler parça modelleme betikleri
        ├── assemble_ekol_room.py          # Ekol oturma odası sahne birleştiricisi
        ├── assemble_ekol_dining_room.py   # Ekol yemek odası sahne birleştiricisi
        └── export_ekol_rooms_glb.py       # 3d-kaynaklar/models -> public/models Draco GLB dışa aktarım betiği
```

---

## 3. Mevcut 3D Modelleri Koruma ve Mimari Tamamlama Kuralları

1. **Mevcut `.glb` Dosyaları Asla Silinmez:**
   - `public/models/ekol/ekol_oturma_odasi.glb`, `public/models/ekol/ekol_yemek_odasi.glb` ve `public/models/velar/velar_oturma_odasi.glb` dosyaları yerlerinde korunur; mevcut `data/products.js` ve `ekol-3d.html?oda=...` bağlantıları bozulmaz.
   - Tüm mevcut hazır modeller `public/models/koleksiyonlar/katalog_haritasi.json` içindeki **`mevcut-odalar`** dizisinde kayıtlıdır.
2. **Yarım Kalan Sahne Tamamlama (`velar_oturma_odasi.glb`):**
   - `velar_oturma_odasi.glb` yalnızca 7 mobilya grubunu (2 kanepe, 2 berjer, TV sehpası, konsol, gümüşlük) içerdiği için `katalog_haritasi.json` içinde `mimari_hazir: false` olarak işaretlidir.
   - `assets/js/room-architecture.js` bu sahne açıldığında eksik parke zemin, 4 kapalı boiserie/pencere/TV duvarı, keten tül/fon perdeler, halı, gizli ışıklı tavan, modern avize, köşe lambaderi ve orta sehpayı çarpışmasız ölçülerde otomatik oluşturur.
3. **Standart 4 Oda Tipi:**
   - Tüm yeni koleksiyonlar yalnızca şu 4 standart oda anahtarını kullanır: **`salon`**, **`kose-salon`**, **`yemek`**, **`yatak`**.

---

## 4. Tam Otonom Google Colab 3D Üretim Hattı (`scripts/colab_3d_worker.py`) ve Drive-First Kuralı

Fotoğraftan otomatik 3D mobilya ve 1024×1024 PBR kumaş üretimi ile katalog yayını için aşağıdaki mimari ve kurallar kalıcıdır:

1. **Google Drive Tek Yetkili Kaynak (Drive-First) Kuralı:**
   - Web sitesinde yayınlanacak aktif koleksiyon ve odaların tek belirleyicisi Google Drive'daki `/content/drive/MyDrive/InciHome_3D/koleksiyonlar/` klasörüdür (`kaynak_modu: "drive-first"`).
   - **Yeni Koleksiyonları Sıfırdan Oluşturma:** Drive'da yeni açılan bir koleksiyon (örn. `zirve koleksiyon`, `bulut koleksiyonu`, `diva koleksiyonu`) GitHub'da daha önce hiç bulunmasa bile `colab_3d_worker.py` tarafından sıfırdan oluşturulup `katalog_haritasi.json` içine ve web sitesine otomatik eklenir.
   - **Drive'da Olmayan Eski Koleksiyonlar (Yedek Korumalı Gizleme):** GitHub'da önceden kalmış ama Drive'da bulunmayan koleksiyonların (örn. `yildiz`) mevcut `.glb` dosyaları **asla silinmez** (yedek olarak depoda korunur). Ancak `katalog_haritasi.json` içindeki `koleksiyonlar` haritası ve aktif `mevcut-odalar` (`aktif: true/false`) listesi yalnızca Drive'daki aktif koleksiyonlardan sıfırdan derlenir; web katalog okuyucusu (`assets/js/ekol-3d-viewer.js`) sitede yalnızca Drive'da karşılığı olan güncel koleksiyonları gösterir.
2. **İsim Normalizasyonu ve Etiket Okuma Esnekliği:**
   - **Koleksiyon Kök ID Normalizasyonu:** Klasör adlarının sonundaki `koleksiyon` / `koleksiyonu` / `serisi` ekleri temizlenerek kök anahtar kelime (`bulut`, `diva`, `ekol`, `okyanus`, `velar`, `zirve` vb.) standart ID (`slug`) olarak kullanılır; hem `colab_3d_worker.py` hem de web katalog okuyucusu (`ekol-3d-viewer.js`) önceden var olan modellerle bu kök ID altında otomatik birleştirme yapar (asla çift koleksiyon oluşmaz).
   - **Oda ve Ürün Etiket Okuma:** Oda ve ürün klasör/dosya adlarında öncelikle köşeli parantez içindeki `[etiket]` (`re.search(r'\[(.*?)\]', ad)`) okunur (örn. `bulut oturma odası [salon]`, `bulut koltuk [uclu_kanepe]`); parantez yoksa klasör/dosya adındaki anahtar kelimelerden (`kose-salon` > `yatak` > `yemek` > `salon` önceliğiyle ve `kanepe`, `berjer`, `sehpa`, `masa`, `sandalye` vb.) tip otomatik tespit edilir.
   - Ürün görselleri `<oda>/<urun_foto.jpg>` veya `<oda>/<urun_adi>/<urun_foto.jpg>` biçiminde konulabilir; kumaş görselleri ürün/oda/koleksiyon içindeki `kumaslar/` (`Kumaşlar`) klasöründen otomatik keşfedilir.
3. **İdempotent Üretim ve Kalite Kontrol (QA) Hattı:**
   - Çıktı `.glb` dosyası `public/models/koleksiyonlar/<koleksiyon>/<oda>/<urun_slug>.glb` konumunda zaten varsa yeniden üretilmez (`--force` verilmedikçe).
   - **Arka Plan Temizleme:** `rembg` ile ürün ayrıştırılır ve TripoSR standardında 512×512 nötr kare tuvale ortalanır.
   - **3D Mesh Üretimi:** `stabilityai/TripoSR` GPU modeli ile 3D mesh çıkarılır.
   - **Trimesh QA & Zemin Hizalama:** Bozuk/tekrarlı yüzey ve küçük gürültü parçaları temizlenir, poligon sayısı kontrol edilir (min `500`, hedef üst sınır `45.000`), glTF Y-up eksenine çevrilir, mobilya rolüne göre gerçek dünya metre ölçeğine getirilir, yatayda `(X=0, Z=0)` ortalanır ve taban kesin olarak `Y = 0.0` zemin düzlemine hizalanır. PBR kumaş kaplaması için triplanar/box UV ve `Kumas_Ana` materyal slotu atanır.
4. **1024×1024 PBR Kumaş Haritası Standardı:**
   - `kumaslar/` içindeki her kumaş fotoğrafından `public/models/koleksiyonlar/<koleksiyon>/<oda>/kumaslar/` altına `1024x1024` boyutunda üç harita üretilir:
     - `<kumas_slug>_albedo.jpg`
     - `<kumas_slug>_normal.jpg`
     - `<kumas_slug>_roughness.jpg`
5. **Katalog Haritası, İç Mimar Koordinatları, Otomatik Push ve GPU Kapatma:**
   - Üretilen her yeni mobilya, oda tipine (`salon`, `kose-salon`, `yemek`, `yatak`) ve mobilya rolüne göre çarpışmasız `[x, y, z]` + `rotation_y` iç mimar koordinatlarıyla `public/models/koleksiyonlar/katalog_haritasi.json` dosyasına yazılır.
   - Yeni dosya üretildiyse veya Drive aktif koleksiyon listesi değiştiyse `.blend` ve `95 MB` güvenlik kontrollerinin ardından otomatik `git add`, `git commit` ve `git push origin main` çalıştırılır (`GITHUB_TOKEN` ortam değişkeni desteklenir).
   - Betik `finally` bloğunda **`google.colab.runtime.unassign()`** çağırarak GPU oturumunu kendiliğinden kapatır (kota israfını önler).

---

## 5. 3D Model Dışa Aktarma Kuralları (Blender -> `public/models/`)

Blender üzerinden manuel üretilen 3D sahnelerde aşağıdaki kurallar geçerlidir:

1. **Kaynak ve Çıktı Ayrımı:**
   - Tüm ham `.blend` / `.blend1` çalışma dosyaları, PBR dokular, kontrol render'ları ve Blender Python (`bpy`) betikleri **`3d-kaynaklar/`** altında tutulur.
   - Web'de kullanılacak son sıkıştırılmış `.glb` dosyaları doğrudan **`public/models/<koleksiyon>/`** veya **`public/models/koleksiyonlar/<koleksiyon>/<oda>/`** klasörüne dışa aktarılır.
   - Dosya isimleri web uyumlu küçük harf ASCII karakterlerle adlandırılır.
2. **Temiz Sahne ve Geometri:**
   - Yalnızca `MESH` nesneleri dışa aktarılır; `CAMERA`, `LIGHT`, `EMPTY` ve yardımcı nesneler export öncesinde sahneden temizlenir.
   - Parent altındaki mesh'ler dünya dönüşümü korunarak (`Keep Transform`) parent'tan ayrılır; tüm modifier'lar uygulanır (`Apply Modifiers`) ve ölçek `(1.0, 1.0, 1.0)` doğrulanır.
3. **Draco Sıkıştırma ve Boyut Limiti:**
   - Blender `.glb` çıktılarında **Draco mesh sıkıştırma** (`export_draco_mesh_compression_enable=True`, seviye `6`) zorunludur.
   - Web deneyimi için `.glb` dosyaları hafif tutulur (hedef `< 10 MB`; GitHub sınırı gereği **hiçbir dosya `100 MB` üzerinde olamaz**).
4. **Canlı Renk & PBR Konfigüratörü Materyal Slot Sözleşmesi:**
   - `assets/js/ekol-3d-viewer.js` ile canlı PBR doku ve renk değişiminin çalışması için şu slot isimleri korunmalıdır:
     - `Kumas_Ana` (ana döşeme kumaşı — modüler mobilyalarda varsayılan slot)
     - `Kumas_Kombin` (kırlent / kombin kumaşı)
     - `Ahsap_Baza` (ahşap baza / gövde)
     - `Masa_Tabla` (masa ve sehpa tablası)
     - `Ayak_Materyal` (ayak ve metal/bronz detaylar)
5. **Doğrulama ve Katalog Bağlantısı:**
   - `3d-kaynaklar/scripts/export_ekol_rooms_glb.py` çalıştırıldığında çıktı `.glb` dosyasının JSON başlığı okunarak boyut, üçgen sayısı, Draco uzantısı (`KHR_draco_mesh_compression`) ve materyal slotları doğrulanır.
   - `data/products.js` içindeki ürün nesnelerinde `model_3d_url` alanı ilgili `public/models/...` yolunu göstermelidir; 3D modeli hazır olmayan ürünlerde `null` bırakılır.

---

## 6. Kurumsal Tasarım ve Kod Kuralları

Tüm arayüz ve veri geliştirmelerinde [.agent/rules/store-design.md](.agent/rules/store-design.md) kuralları geçerlidir:

- **Renk Paleti (`assets/css/showroom.css`):** `--bg-page: #FAF9F6`, `--bg-card: #FFFFFF`, `--text-primary: #111111`, `--brand-green: #76A832`, `--brand-green-hover: #5C8524`.
- **Tipografi:** `Poppins` (300–700).
- **Ölçü Bilgisi Eklenmez:** Üretici olunmadığı için ürün sayfalarında ve A4 teklif PDF'lerinde ölçü bilgisi yer almaz.
- **Bağlantı ve Dosya Adı Koruması:** `anasayfa.html`, `_redirects`, koleksiyon HTML sayfaları, `ekol-oturma-urun.html`, `urun-detay.html`, `ekol-3d.html` ve `localStorage` anahtarı (`inciHomeSelections`) bozulmamalıdır.

---

## 7. Zorunlu Git ve Otomatik GitHub Senkronizasyon Talimatı

> **ÖNEMLİ KURAL:** Bu projede yapılan **her anlamlı değişiklikten sonra** (kod düzenlemesi, yeni görsel/video ekleme, yeni web `.glb` modeli dışa aktarma, `katalog_haritasi.json` güncellemesi, dokümantasyon veya yapılandırma değişikliği) çalışma alanı mutlaka doğrulanmalı ve aşağıdaki komutlarla otomatik olarak GitHub'a (`origin main`) gönderilmelidir:

```powershell
git status
git add -A
git commit -m "<yapılan değişikliği özetleyen açık commit mesajı>"
git push origin main
```

### Push Öncesi Kontrol Listesi
1. **`.blend` Koruması:** `3d-kaynaklar/*.blend`, `3d-kaynaklar/**/*.blend` ve `*.blend*` dosyalarının `.gitignore` tarafından hariç tutulduğunu ve stage edilmediğini doğrulayın.
2. **100 MB Dosya Sınırı:** Stage edilen hiçbir dosyanın `100 MB` üzerinde olmadığını kontrol edin; 100 MB üzeri ham medya/arşiv dosyalarını `.gitignore` ile hariç tutun.
3. **Büyük Medya Gönderimleri:** Tek seferde çok sayıda yüksek boyutlu fotoğraf/video ekleniyorsa bağlantı kopmalarını önlemek için `git config http.version HTTP/1.1` kullanın ve dosyaları mantıklı küçük paketler halinde commit/push edin.

---

## 8. Yerel Önizleme

`ekol-3d.html` sayfası ES modülleri, `katalog_haritasi.json` ve `.glb` dosyaları yüklediği için yerel bir HTTP sunucusu üzerinden açılmalıdır:

```powershell
python -m http.server 8000
```

Ardından tarayıcıda:
- `http://localhost:8000/anasayfa.html`
- `http://localhost:8000/ekol-3d.html` (Ekol Oturma, Ekol Yemek, Velar Oturma ve tüm koleksiyon/oda seçici)
- `http://localhost:8000/ekol-3d.html?oda=velar` (Mimari kabuğu tamamlanmış Velar Oturma Odası)
adreslerinden birine gidin.
