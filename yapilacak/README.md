# İnci Home — Google Colab 3D Üretim Kuyruğu (`yapilacak/`)

Bu klasör, Google Colab GPU işçisinin tek paket halinde çekip eksiksiz render, AO pişirme ve web `.glb` üretimi yapabileceği ham Blender (`.blend`) sahne ve PBR kumaş doku kuyruğudur.

## Klasör İçeriği

| Yol | Açıklama | Göreli Doku Yolu |
| :--- | :--- | :--- |
| `yapilacak/ekol_oturma_odasi.blend` | Yumuşatılmış oval ön kolçaklı 2× Ekol 3'lü kanepe, 2× berjer, orta & zigon sehpa, kırlentler, mimari kabuk ve oda ışığı | `//textures/ekol/` |
| `yapilacak/ekol_yemek_odasi.blend` | Ekol yemek masası, 6 sandalye, konsol & ayna, mimari kabuk ve oda ışığı | `//textures/ekol/` |
| `yapilacak/textures/ekol/` | 9 kalibre seamless PBR kumaş seti (`Albedo`, `Normal`, `Roughness` = 27 görsel + `ekol_kumas_manifest.json`) | — |

## Kurallar
- **Harici Doku (Unpacked) & Göreli Yol Standardı:** GitHub'ın `100 MB` tek dosya sınırını korumak için `.blend` dosyalarına görsel gömülmez (`Unpack Resources`); tüm kumaş haritaları doğrudan yanındaki `//textures/ekol/` klasöründen okunur.
- **Kök Doku Senkronu:** Canlı web sitesinin kullandığı kök dizindeki `textures/ekol/` klasörü de aynı 9 kalibre seamless PBR setiyle güncel tutulur.
- **Çıktı Klasörleri:** İşlenen render'lar `renders/ekol/`, 3D modeller `models/ekol/` ve `public/models/ekol/` klasörlerine kaydedilir.
