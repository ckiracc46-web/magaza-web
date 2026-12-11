---
description: İnci Home showroom web sitesi için kurumsal tasarım, renk paleti, mobil uyumluluk, kod koruma ve 3D veri yapısı standartları.
---

# İnci Home Showroom Tasarım ve Geliştirme Standartları

Bu proje kapsamında yapılacak tüm arayüz (UI/UX), veri yapısı ve yeni modül geliştirmelerinde aşağıdaki kurumsal standartlara uyulmalıdır.

## 1. Marka Kimliği
- **Estetik Anlayış:** İnci Home logosuyla uyumlu, modern, ferah, aydınlık ve güven veren bir mobilya showroom estetiği benimsenmelidir.
- **Görsel Hiyerarşi:** Ürün fotoğrafları, kumaş dokuları ve fiyat/ölçü bilgileri ön planda tutulmalı; gereksiz karanlık katmanlar veya okunabilirliği azaltan efektlerden kaçınılmalıdır.
- **Tipografi:** Mevcut `Poppins` yazı tipi ailesi korunarak net başlık-metin hiyerarşisi sağlanmalıdır.

## 2. Kurumsal Renk Paleti
Tüm sayfalarda ve ortak CSS değişkenlerinde (`:root`) aşağıdaki renk token'ları standart olarak kullanılmalıdır:

| Kullanım Alanı | Renk Adı | Hex Kodu | CSS Değişkeni (Önerilen) |
| :--- | :--- | :--- | :--- |
| Ana Arka Plan | Kırık Beyaz | `#FAF9F6` | `--bg-page` |
| Ürün Kartları ve Paneller | Beyaz | `#FFFFFF` | `--bg-card` |
| Ana Metinler ve Başlıklar | Derin Siyah | `#111111` | `--text-primary` |
| Kurumsal Vurgu Butonları ve Fiyat Etiketleri | İnci Home Yeşili | `#76A832` | `--brand-green` |
| Buton Hover / Aktif Durumu | Koyu Kurumsal Yeşil | `#5C8524` | `--brand-green-hover` |

- İkincil metinler, ince kenarlıklar ve yumuşak gölgeler bu paleti destekleyecek nötr açık tonlarda (`#555555`, `#E8E6E1` vb.) seçilmelidir.
- Yeşil vurgu butonlarının (`#76A832` / `#5C8524`) üzerindeki metinler yüksek kontrast için beyaz (`#FFFFFF`) olmalıdır.

## 3. Mobil ve Tablet Uyumluluğu (Responsive)
- Tüm vitrin kartları, koleksiyon ızgaraları, ürün detay galerileri, kumaş seçiciler ve teklif/seçim özet alanları mobil ve tablet ekranlara tam uyumlu (responsive) tasarlanmalıdır.
- Küçük ekranlarda yatay taşma (`overflow-x`) oluşmamalı, dokunmatik hedef alanları (buton, kumaş örneği, adet artır/azalt) rahat tıklanabilir boyutta olmalıdır.
- Mobilde kullanıcı deneyimini zorlaştıran katı tam ekran `scroll-snap` kısıtları esnetilmelidir.

## 4. Kod ve Yönlendirme Koruması
- Mevcut çalışan sayfa yönlendirmeleri ve dosya isimleri korunmalıdır:
  - `anasayfa.html`, `_redirects`
  - Koleksiyon sayfaları: `ekol.html`, `okyanus.html`, `pirlanta.html`, `alyans.html`, `yildiz.html`, `atlas.html`, `uyku-merkezi.html`
  - Ürün detay sayfası: `ekol-oturma-urun.html`
- Mevcut çalışan bağlantılar (WhatsApp teklif bağlantıları, Instagram bağlantısı, sayfa içi anchor geçişleri ve `localStorage` üzerindeki `inciHomeSelections` seçim listesi yapısı) bozulmadan korunmalıdır.

## 5. Gelecek 3D Entegrasyonu Uyumu
- Tüm ürün veri yapısında gelecekteki 3D / AR görüntüleyici entegrasyonu (örn. `<model-viewer>`, `.glb` / `.usdz`) için opsiyonel `model_3d_url` alanı bulundurulmalıdır.
- 3D modeli henüz eklenmemiş ürünlerde bu alan `null` veya boş dize (`""`) olarak tanımlanmalı; arayüz yalnızca geçerli bir `model_3d_url` bulunduğunda 3D görüntüleme bileşenini etkinleştirecek şekilde tasarlanmalıdır.
