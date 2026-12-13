# İnci Home — Google Colab 3D Üretim Kuyruğu (`yapilacak/`)

Bu klasör, Google Colab GPU işçisinin tek paket halinde çekip eksiksiz render, AO pişirme ve web `.glb` üretimi yapabileceği ham Blender (`.blend`) sahne ve PBR kumaş doku kuyruğudur.

## Klasör İçeriği

| Yol | Açıklama | Göreli Doku Yolu |
| :--- | :--- | :--- |
| `yapilacak/ekol_oturma_odasi.blend` | Lüks katalog mimarili (Bookmatch mermer, ceviz çıta duvar, pirinç şeritler, 2700K kristal aplikler, koyu ceviz parke, bordürlü klasik halı, antrasit pencere, keten/tül perde, bahçe manzarası & dekoratif objeler) Ekol Oturma Odası | `//textures/ekol/` |
| `yapilacak/ekol_yemek_odasi.blend` | Aynı lüks katalog mimarisi ve dekoratif aksesuarlarla Ekol Yemek Odası (masa, 6 sandalye, konsol & ayna) | `//textures/ekol/` |
| `yapilacak/textures/ekol/` | 9 kalibre seamless PBR kumaş seti (27 harita) + 13 lüks mimari PBR harita (`arch_marble_bookmatch_*`, `arch_walnut_parquet_*`, `arch_walnut_slat_*`, `arch_classic_rug_*`, `arch_garden_backdrop.jpg`) | — |

## Kurallar
- **Harici Doku (Unpacked) & Göreli Yol Standardı:** GitHub'ın `100 MB` tek dosya sınırını korumak için `.blend` dosyalarına görsel gömülmez (`Unpack Resources`); tüm kumaş ve mimari haritalar doğrudan yanındaki `//textures/ekol/` klasöründen göreli (`//textures/ekol/...`) olarak okunur.
- **Kök Doku Senkronu:** Canlı web sitesinin kullandığı kök dizindeki `textures/ekol/` klasörü de aynı 9 kalibre seamless PBR setiyle güncel tutulur.
- **Çıktı Klasörleri:** İşlenen render'lar `renders/ekol/`, 3D modeller `models/ekol/` ve `public/models/ekol/` klasörlerine kaydedilir.
