# GEMINI.md — İnci Home Showroom Proje Rehberi

Bu belge, **İnci Home Showroom** web uygulaması ve 3D ürün görselleştirme projesinin klasör yapısını, mimarisini, kurumsal tasarım kurallarını ve geliştirme standartlarını açıklar.

---

## 1. Proje Özeti

**İnci Home Showroom**, Kahramanmaraş (Turgut Özal Bulvarı, Onikişubat) merkezli İnci Home mobilya mağazası için geliştirilmiş, derleme adımı gerektirmeyen (build-free) statik bir web showroom ve interaktif 3D oda turu uygulamasıdır.

### Temel Özellikler
- **Koleksiyon Vitrini:** 6 ana mobilya koleksiyonu (**Ekol, Okyanus, Pırlanta, Alyans, Yıldız, Atlas**) ve **Uyku Merkezi** (4 uyku seti).
- **Ürün & Kumaş Konfigüratörü:** 9 farklı kumaş seçeneği (`MT11`, `MT07`, `KT02`, `KT04`, `KT05`, `KT08`, `KT09`, `KT11`, `MT14`), parça bazlı adet seçimi, peşin ve 3/6/9/12 taksit fiyat hesaplaması.
- **Seçim Listesi (Sepet/Teklif Çekmecesi):** Tarayıcı `localStorage` (`inciHomeSelections`) üzerinde kalıcı seçim listesi ve WhatsApp teklif aktarımı.
- **Dinamik Çok Sayfalı A4 Satış Teklifi PDF:** `jsPDF` ve `html2canvas` (CDN üzerinden isteğe bağlı yüklenir) ile müşteri satış teklifi PDF üretimi.
- **İnteraktif 3D Oda Turu (`ekol-3d.html`):** Three.js + `GLTFLoader` + `DRACOLoader` + `RoomEnvironment` ile 360° kapalı oda içi gezinti, hızlı kamera açıları ve canlı renk/malzeme değiştirme (`Kumas_Ana`, `Kumas_Kombin`, `Ahsap_Baza`, `Masa_Tabla`, `Ayak_Materyal`).
- **Blender 3D Üretim Hattı:** Python (`bpy`) script'leri ile modüler 3D mobilya üretimi ve Draco sıkıştırmalı `.glb` dışa aktarımı.

---

## 2. Klasör ve Dosya Yapısı

```text
inci-home-showroom/
├── GEMINI.md                          # Bu proje rehberi
├── .gitignore                         # .blend dosyaları, 100 MB+ arşiv/medya ve geçici dosyalar hariç tutulur
├── _redirects                         # Hosting (Netlify/Cloudflare Pages) kök yönlendirmesi (/ -> /Anasayfa.html)
├── .agent/
│   └── rules/
│       └── store-design.md            # Kurumsal tasarım, renk paleti, mobil uyumluluk ve kod koruma kuralları
│
├── anasayfa.html                      # Ana showroom vitrin sayfası (hero, 6 koleksiyon, uyku merkezi, sipariş süreci, iletişim)
├── ekol.html                          # Koleksiyon I — Ekol (Oturma, Yemek, Yatak Odası + 3D linkler)
├── okyanus.html                       # Koleksiyon II — Okyanus
├── pirlanta.html                      # Koleksiyon III — Pırlanta
├── alyans.html                        # Koleksiyon IV — Alyans
├── yildiz.html                        # Koleksiyon V — Yıldız
├── atlas.html                         # Koleksiyon VI — Atlas
├── uyku-merkezi.html                  # Koleksiyon VII — Uyku Merkezi (4 set)
├── ekol-oturma-urun.html              # Ekol Oturma Grubu özel detay & konfigüratör sayfası
├── urun-detay.html                    # Genel dinamik ürün detay sayfası (?urun=... veya ?seri=...&oda=...)
├── ekol-3d.html                       # Three.js tabanlı Ekol Oturma & Yemek Odası 3D Oda Turu
│
├── data/
│   └── products.js                    # Merkezi ürün kataloğu (window.INCI_CATALOG): marka bilgisi, kumaşlar, taksitler, oturma grupları
│
├── assets/
│   ├── css/
│   │   ├── showroom.css               # Ana kurumsal tasarım sistemi ve responsive stiller
│   │   └── viewer-3d.css              # 3D oda görüntüleyici sayfa ve panel stilleri
│   └── js/
│       ├── showroom-ui.js             # Ortak UI bileşenleri, logo/görsel yedekleme, seçim listesi çekmecesi, fiyat/taksit yardımcıları
│       ├── product-page.js            # Ürün detay sayfası, galeri, kumaş/parça konfigüratörü ve 3D buton kontrol motoru
│       ├── pdf-generator.js           # Çok sayfalı A4 müşteri teklif PDF oluşturucu (jsPDF + html2canvas)
│       └── ekol-3d-viewer.js          # Three.js ES modülü: Draco GLB yükleme, oda içi kamera sınırları, canlı materyal renk değişimi
│
├── public/
│   ├── images/
│   │   ├── inci-home-logo.svg         # Kurumsal marka logosu
│   │   ├── favicon.svg                # Site ikonu
│   │   └── apple-touch-icon.png       # iOS/mobil ana ekran ikonu
│   └── models/
│       └── ekol/
│           ├── ekol_oturma_odasi.glb  # Web'de kullanılan Draco sıkıştırmalı 3D oturma odası modeli
│           └── ekol_yemek_odasi.glb   # Web'de kullanılan Draco sıkıştırmalı 3D yemek odası modeli
│
├── scripts/                           # Blender (bpy) 3D modelleme, sahne birleştirme ve GLB dışa aktarım script'leri
│   ├── build_ekol_uclu.py             # Ekol 3'lü kanepe modelleme script'i
│   ├── build_ekol_berjer.py           # Ekol berjer modelleme script'i
│   ├── build_ekol_orta_sehpa.py       # Ekol orta sehpa modelleme script'i
│   ├── build_ekol_zigon.py            # Ekol zigon sehpa modelleme script'i
│   ├── build_ekol_yemek_masa.py       # Ekol yemek masası modelleme script'i
│   ├── build_ekol_yemek_sandalye.py   # Ekol yemek sandalyesi modelleme script'i
│   ├── build_ekol_konsol.py           # Ekol konsol & ayna modelleme script'i
│   ├── assemble_ekol_room.py          # Ekol oturma odası sahne birleştirici
│   ├── assemble_ekol_dining_room.py   # Ekol yemek odası sahne birleştirici
│   └── export_ekol_rooms_glb.py       # Blender sahnelerini Draco GLB olarak dışa aktaran ve doğrulayan script
│
├── exports/                           # Blender script'lerinin ham GLB dışa aktarım çıktıları
├── renders/                           # 3D modellerin doğrulama/kontrol render görselleri (*.png)
├── textures/
│   └── velar/                         # Velar oturma odası PBR doku haritaları (albedo, normal, roughness)
├── models/                            # [Git'te hariç] Yerel Blender (.blend / .blend1) kaynak dosyaları
│
└── Kök Dizindeki Medya Dosyaları:
    ├── *.jpg                          # Koleksiyon kapakları, Ekol kanepe/berjer kumaş varyasyonları, oda fotoğrafları ve kumaş kartelaları (kumaskt*.jpg, kumasmt*.jpg)
    ├── *.mp4                          # Her koleksiyonun oturma/yemek/yatak odası tanıtım videoları
    └── *.glb                          # Web 3D modelleri (ekol_oturma_odasi.glb, ekol_yemek_odasi.glb, velaroturrmaodası.glb)
```

---

## 3. Mimari ve Teknik Yığın

| Katman | Teknoloji / Yaklaşım |
| :--- | :--- |
| **Frontend** | Saf HTML5, CSS3 (CSS Custom Properties), Vanilla JavaScript (ES5/IIFE ortak modüller + ES Module 3D viewer) |
| **Tipografi** | Google Fonts — `Poppins` (300, 400, 500, 600, 700) |
| **3D Görüntüleyici** | Three.js `0.160.0` (jsDelivr CDN `importmap`), `OrbitControls`, `GLTFLoader`, `DRACOLoader`, `RoomEnvironment` |
| **PDF Üretimi** | `jsPDF 2.5.1` + `html2canvas 1.4.1` (cdnjs üzerinden dinamik yükleme) |
| **Veri Yönetimi** | Statik katalog (`data/products.js` -> `window.INCI_CATALOG`) + Tarayıcı `localStorage` (`inciHomeSelections`) |
| **3D Üretim Hattı** | Blender 3.6+ Python API (`bpy`) script'leri (`scripts/*.py`) -> Draco GLB dışa aktarımı |
| **Yayınlama (Hosting)** | Statik site hosting uyumlu (Netlify / Cloudflare Pages / GitHub Pages; `_redirects` dosyası mevcut) |

---

## 4. Kurumsal Tasarım ve Geliştirme Kuralları

Bu projede yapılacak tüm geliştirmelerde [.agent/rules/store-design.md](.agent/rules/store-design.md) kurallarına uyulmalıdır:

### Renk Paleti (`assets/css/showroom.css` `:root`)
- **Sayfa Arka Planı (`--bg-page`):** `#FAF9F6` (Kırık Beyaz)
- **Kart & Panel Arka Planı (`--bg-card`):** `#FFFFFF` (Beyaz)
- **Ana Metin & Başlıklar (`--text-primary`):** `#111111` (Derin Siyah)
- **Kurumsal Vurgu (`--brand-green`):** `#76A832` (İnci Home Yeşili — üzerinde `#FFFFFF` metin)
- **Vurgu Hover (`--brand-green-hover`):** `#5C8524` (Koyu Kurumsal Yeşil)

### Kritik İş ve Kod Kuralları
1. **Ölçü Bilgisi Eklenmez:** Üretici olunmadığı için ürün sayfalarında ve A4 teklif PDF'lerinde ölçü bilgisi yer almaz.
2. **Mevcut Dosya Adları ve Yönlendirmeler Korunur:** `anasayfa.html`, `_redirects`, koleksiyon HTML sayfaları, `ekol-oturma-urun.html`, `urun-detay.html`, `ekol-3d.html`, mevcut görsel/video dosya adları ve `localStorage` anahtarı (`inciHomeSelections`) bozulmamalıdır.
3. **3D Entegrasyon Alanı:** `data/products.js` içindeki tüm ürün ve modül nesnelerinde `model_3d_url` alanı yer alır. 3D modeli bulunmayan ürünlerde `null` bırakılır; arayüz yalnızca geçerli bir URL varsa 3D düğmesini etkinleştirir.
4. **3D Materyal Slot Sözleşmesi:** Canlı renk değiştirmenin çalışması için GLB dışa aktarımlarında `Kumas_Ana`, `Kumas_Kombin`, `Ahsap_Baza`, `Masa_Tabla` ve `Ayak_Materyal` materyal slot isimleri korunmalıdır.
5. **Büyük Dosya & Git Hijyeni:** `.blend` / `.blend1` kaynak dosyaları ve 100 MB üzerindeki arşiv/medya dosyaları `.gitignore` ile hariç tutulur; yalnızca web için optimize edilmiş `.glb` çıktıları ve web medya dosyaları depoya gönderilir.

---

## 5. Yerel Çalıştırma ve 3D Model Güncelleme

### Web Sitesini Yerel Olarak Önizleme
`ekol-3d.html` sayfası ES modülleri ve `.glb` dosyaları yüklediği için `file://` yerine yerel bir HTTP sunucusu ile açılmalıdır:

```powershell
python -m http.server 8000
```

Ardından tarayıcıdan `http://localhost:8000/anasayfa.html` veya `http://localhost:8000/ekol-3d.html` adresine gidin.

### 3D GLB Modellerini Yeniden Dışa Aktarma (Blender)
1. Yerel `.blend` dosyaları `models/ekol/` altında tutulur (Git'e gönderilmez).
2. `scripts/export_ekol_rooms_glb.py` script'i Blender ile çalıştırılarak `exports/` klasörüne Draco sıkıştırmalı `.glb` dosyaları üretilir.
3. Web uygulaması tarafından kullanılan güncel dosyalar `public/models/ekol/` altına kopyalanır.
