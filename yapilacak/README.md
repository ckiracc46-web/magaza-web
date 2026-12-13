# İnci Home — Google Colab 3D Üretim Kuyruğu (`yapilacak/`)

Bu klasör, Google Colab GPU işçisinin otomatik olarak çekip işleyeceği (render alma, kumaş varyasyonu üretme ve web `.glb` dışa aktarımı) ham Blender (`.blend`) sahne kuyruğudur.

## Mevcut Kuyruk Dosyaları

| Dosya | Sahne İçeriği | Harici Doku Yolu |
| :--- | :--- | :--- |
| `ekol_oturma_odasi.blend` | Ekol 3'lü kanepeler (oval ön kolçak kıvrımı), berjerler, orta & zigon sehpa, kırlentler, mimari kabuk ve oda ışığı | `//../textures/ekol/` |
| `ekol_yemek_odasi.blend` | Ekol yemek masası, 6 sandalye, konsol & ayna, mimari kabuk ve oda ışığı | `//../textures/ekol/` |

## Kurallar
- **Harici Doku (Unpacked) Standardı:** GitHub'ın `100 MB` tek dosya sınırını aşmamak için `.blend` dosyalarının içine görsel gömülmez (`File -> External Data -> Unpack Resources`). Tüm kumaş PBR haritaları göreli yol (`//../textures/ekol/`) ile okunur.
- **Hedef Boyut:** Kuyruktaki her `.blend` dosyası hafif tutulur (hedef `< 25 MB`).
- **Çıktı Klasörleri:** İşlenen render'lar `renders/ekol/`, web/çıktı 3D modelleri `models/ekol/` ve `public/models/ekol/` klasörlerine kaydedilir.
