# GEMINI.md — İnci Home Showroom Proje Rehberi

Bu belge, **İnci Home Showroom** web uygulaması ve 3D ürün görselleştirme projesinin standart klasör yapısını, 3D model dışa aktarma kurallarını, kurumsal tasarım standartlarını ve zorunlu Git senkronizasyon iş akışını tanımlar.

---

## 1. Proje Özeti

**İnci Home Showroom**, Kahramanmaraş (Turgut Özal Bulvarı, Onikişubat) merkezli İnci Home mobilya mağazası için geliştirilmiş, derleme adımı gerektirmeyen (build-free) statik web showroom ve interaktif 3D oda turu uygulamasıdır.

### Temel Özellikler
- **Koleksiyon Vitrini:** 6 ana mobilya koleksiyonu (**Ekol, Okyanus, Pırlanta, Alyans, Yıldız, Atlas**) ve **Uyku Merkezi** (4 uyku seti).
- **Ürün & Kumaş Konfigüratörü:** 9 kumaş seçeneği (`MT11`, `MT07`, `KT02`, `KT04`, `KT05`, `KT08`, `KT09`, `KT11`, `MT14`), parça bazlı adet seçimi, peşin ve 3/6/9/12 taksit hesaplaması.
- **Seçim Listesi:** Tarayıcı `localStorage` (`inciHomeSelections`) üzerinde kalıcı teklif listesi ve WhatsApp aktarımı.
- **Dinamik Çok Sayfalı A4 Satış Teklifi PDF:** `jsPDF 2.5.1` + `html2canvas 1.4.1` ile müşteri satış teklifi PDF üretimi (ölçü bilgisi içermez).
- **İnteraktif 3D Oda Turu (`ekol-3d.html`):** Three.js + `GLTFLoader` + `DRACOLoader` + `RoomEnvironment` ile 360° kapalı oda içi gezinti, kamera ön ayarları ve canlı renk/materyal değiştirme.

---

## 2. Standart Klasör ve Dosya Yapısı

Proje üç net sorumluluk alanına ayrılmıştır: **Web Uygulaması**, **Web'e Hazır 3D Modeller (`public/models/`)** ve **Ham 3D Kaynaklar (`3d-kaynaklar/`)**.

```text
inci-home-showroom/
├── GEMINI.md                              # Proje rehberi, 3D kuralları ve otomatik Git push talimatı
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
│   ├── ekol-3d.html                       # Three.js Ekol 3D Oda Turu & Renk Konfigüratörü
│   ├── *.jpg                              # Koleksiyon kapakları, ürün fotoğrafları ve kumaş kartelaları
│   └── *.mp4                              # Koleksiyon oda tanıtım videoları
│
├── data/
│   └── products.js                        # Merkezi ürün kataloğu (window.INCI_CATALOG)
│
├── assets/
│   ├── css/
│   │   ├── showroom.css                   # Ana kurumsal tasarım sistemi ve responsive stiller
│   │   └── viewer-3d.css                  # 3D oda görüntüleyici stilleri
│   └── js/
│       ├── showroom-ui.js                 # Ortak UI, logo/görsel yedekleme, seçim çekmecesi, taksit yardımcıları
│       ├── product-page.js                # Ürün detay sayfası ve kumaş/parça konfigüratörü motoru
│       ├── pdf-generator.js               # Çok sayfalı A4 müşteri satış teklifi PDF üreticisi
│       └── ekol-3d-viewer.js              # Three.js ES modülü (Draco GLB yükleme, kamera sınırları, canlı renk)
│
├── public/
│   ├── images/
│   │   ├── inci-home-logo.svg             # Kurumsal marka logosu
│   │   ├── favicon.svg                    # Site ikonu
│   │   └── apple-touch-icon.png           # Mobil ana ekran ikonu
│   └── models/                            # YALNIZCA web'e hazır, Draco sıkıştırılmış .glb dosyaları
│       ├── ekol/
│       │   ├── ekol_oturma_odasi.glb      # Ekol Oturma Odası web 3D modeli
│       │   └── ekol_yemek_odasi.glb       # Ekol Yemek Odası web 3D modeli
│       └── velar/
│           └── velar_oturma_odasi.glb     # Velar Oturma Odası web 3D modeli
│
└── 3d-kaynaklar/                          # Ham 3D çalışma dosyaları, dokular, renderlar ve Blender betikleri
    ├── velar-oturma-odasi.blend           # [Git'te hariç] Velar ham Blender dosyası
    ├── models/                            # [Git'te hariç] Ekol ham .blend / .blend1 kaynak dosyaları
    │   ├── ekol/                          # ekol_uclu, ekol_berjer, ekol_orta_sehpa, ekol_zigon, oda sahneleri
    │   └── ekol_yemek/                    # ekol_yemek_masa, ekol_yemek_sandalye, ekol_konsol
    ├── textures/
    │   └── velar/                         # PBR doku haritaları (albedo, normal, roughness)
    ├── renders/                           # Doğrulama ve kontrol render görselleri (*.png)
    └── scripts/                           # Blender (bpy) üretim, sahne birleştirme ve GLB dışa aktarım betikleri
        ├── build_ekol_*.py                # Modüler parça modelleme betikleri
        ├── assemble_ekol_room.py          # Ekol oturma odası sahne birleştiricisi
        ├── assemble_ekol_dining_room.py   # Ekol yemek odası sahne birleştiricisi
        └── export_ekol_rooms_glb.py       # 3d-kaynaklar/models -> public/models Draco GLB dışa aktarım betiği
```

---

## 3. 3D Model Dışa Aktarma Kuralları (Blender -> `public/models/`)

Web performansını ve canlı renk konfigüratörünü korumak için tüm 3D model üretim ve dışa aktarım süreçlerinde aşağıdaki kurallar zorunludur:

1. **Kaynak ve Çıktı Ayrımı:**
   - Tüm ham `.blend` / `.blend1` çalışma dosyaları, PBR dokular, kontrol render'ları ve Blender Python (`bpy`) betikleri **`3d-kaynaklar/`** altında tutulur.
   - Web'de kullanılacak son sıkıştırılmış `.glb` dosyaları doğrudan **`public/models/<koleksiyon>/`** klasörüne dışa aktarılır (kök dizine veya ayrı `exports/` klasörüne kopyalanmaz).
   - Dosya isimleri web uyumlu küçük harf ASCII karakterlerle adlandırılır (`ekol_oturma_odasi.glb`, `velar_oturma_odasi.glb` vb.).
2. **Temiz Sahne ve Geometri:**
   - Yalnızca `MESH` nesneleri dışa aktarılır; `CAMERA`, `LIGHT`, `EMPTY` ve yardımcı nesneler export öncesinde sahneden temizlenir.
   - Parent altındaki mesh'ler dünya dönüşümü korunarak (`Keep Transform`) parent'tan ayrılır.
   - Tüm modifier'lar uygulanır (`Apply Modifiers`) ve tüm mesh ölçeklerinin `(1.0, 1.0, 1.0)` olduğu doğrulanır.
3. **Draco Sıkıştırma ve Boyut Limiti:**
   - Tüm web `.glb` çıktılarında **Draco mesh sıkıştırma** (`export_draco_mesh_compression_enable=True`, seviye `6`) zorunludur.
   - Web deneyimi için oda sahnesi `.glb` dosyaları mümkün olduğunca hafif tutulur (hedef `< 10 MB`; GitHub sınırı gereği **hiçbir dosya `100 MB` üzerinde olamaz**).
4. **Canlı Renk Konfigüratörü Materyal Slot Sözleşmesi:**
   - `assets/js/ekol-3d-viewer.js` ile canlı materyal değişiminin çalışması için şu slot isimleri korunmalıdır:
     - `Kumas_Ana` (ana döşeme kumaşı)
     - `Kumas_Kombin` (kırlent / kombin kumaşı)
     - `Ahsap_Baza` (ahşap baza / gövde)
     - `Masa_Tabla` (masa ve sehpa tablası)
     - `Ayak_Materyal` (ayak ve metal/bronz detaylar)
5. **Doğrulama ve Katalog Bağlantısı:**
   - `3d-kaynaklar/scripts/export_ekol_rooms_glb.py` çalıştırıldığında çıktı `.glb` dosyasının JSON başlığı okunarak boyut, üçgen sayısı, Draco uzantısı (`KHR_draco_mesh_compression`) ve materyal slotları doğrulanır.
   - `data/products.js` içindeki ürün nesnelerinde `model_3d_url` alanı yeni `public/models/...` yolunu göstermelidir; 3D modeli hazır olmayan ürünlerde `null` bırakılır.

---

## 4. Kurumsal Tasarım ve Kod Kuralları

Tüm arayüz ve veri geliştirmelerinde [.agent/rules/store-design.md](.agent/rules/store-design.md) kuralları geçerlidir:

- **Renk Paleti (`assets/css/showroom.css`):** `--bg-page: #FAF9F6`, `--bg-card: #FFFFFF`, `--text-primary: #111111`, `--brand-green: #76A832`, `--brand-green-hover: #5C8524`.
- **Tipografi:** `Poppins` (300–700).
- **Ölçü Bilgisi Eklenmez:** Üretici olunmadığı için ürün sayfalarında ve A4 teklif PDF'lerinde ölçü bilgisi yer almaz.
- **Bağlantı ve Dosya Adı Koruması:** `anasayfa.html`, `_redirects`, koleksiyon HTML sayfaları, `ekol-oturma-urun.html`, `urun-detay.html`, `ekol-3d.html` ve `localStorage` anahtarı (`inciHomeSelections`) bozulmamalıdır.

---

## 5. Zorunlu Git ve Otomatik GitHub Senkronizasyon Talimatı

> **ÖNEMLİ KURAL:** Bu projede yapılan **her anlamlı değişiklikten sonra** (kod düzenlemesi, yeni görsel/video ekleme, yeni web `.glb` modeli dışa aktarma, dokümantasyon veya yapılandırma güncellemesi) çalışma alanı mutlaka doğrulanmalı ve aşağıdaki komutlarla otomatik olarak GitHub'a (`origin main`) gönderilmelidir:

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

## 6. Yerel Önizleme

`ekol-3d.html` sayfası ES modülleri ve `.glb` dosyaları yüklediği için yerel bir HTTP sunucusu üzerinden açılmalıdır:

```powershell
python -m http.server 8000
```

Ardından tarayıcıda `http://localhost:8000/anasayfa.html` veya `http://localhost:8000/ekol-3d.html` adresine gidin.
