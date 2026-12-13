/* ==========================================================================
   İNCİ HOME — MERKEZİ ÜRÜN KATALOĞU & GITHUB 3D KOLEKSİYON SENKRONU
   Bu dosya scripts/sync_github_catalog.py tarafından models/ ve renders/
   klasörleriyle birebir senkronize edilerek üretilir.
   ========================================================================== */

(function (global) {
  'use strict';

  const GITHUB_CATALOG = {
  "source": "github-models-renders",
  "collections": [
    {
      "slug": "ekol",
      "name": "Ekol Koleksiyonu",
      "shortName": "Ekol",
      "itemCount": 2,
      "items": [
        "ekol_oturma_odasi",
        "ekol_yemek_odasi"
      ]
    }
  ],
  "items": [
    {
      "id": "ekol_oturma_odasi",
      "roomAlias": "oturma",
      "collectionSlug": "ekol",
      "collectionName": "Ekol Koleksiyonu",
      "collectionShortName": "Ekol",
      "title": "Ekol Oturma Odası",
      "glbUrl": "models/ekol/ekol_oturma_odasi.glb",
      "fallbackGlbUrl": "public/models/ekol/ekol_oturma_odasi.glb",
      "fileSizeMB": 2.66,
      "coverImage": "renders/ekol/ekol_oturma_odasi/04_capraz.png",
      "renderImages": [
        "renders/ekol/ekol_oturma_odasi/04_capraz.png",
        "renders/ekol/ekol_oturma_odasi/03_detay.png"
      ],
      "galleryImages": [
        "renders/ekol/ekol_oturma_odasi/04_capraz.png",
        "renders/ekol/ekol_oturma_odasi/03_detay.png",
        "ekoloturmaodası1.jpg",
        "ekoloturmaodası2.jpg",
        "ekoloturmaodası3.jpg",
        "ekoloturmaodası4.jpg"
      ],
      "hasRenders": true,
      "videoUrl": "renders/ekol/ekol_oturma_odasi/ekol_oturma_odasi_tur.mp4",
      "hasCushions": true,
      "teamLabel": "3 + 3 + 1 + 1 Takım",
      "cashPrice": 89500,
      "description": "Görkem, asalet ve sıcak krem bukle hatların modern-klasik mimariyle buluşması; canlı kumaş konfigüratörü ve 4 parça 3D bilgi noktası.",
      "pieces": [
        {
          "name": "Ekol 3'lü Kanepe (×2)",
          "price": 31500,
          "mat": "Fırınlanmış gürgen iskelet, 35 DNS HR sünger, silinebilir bukle kumaş (Kumas_Ana), kombin kırlentler ve ceviz/bronz baza."
        },
        {
          "name": "Ekol Berjer (×2)",
          "price": 13250,
          "mat": "Kavisli ergonomik sırt kabuğu, silinebilir bukle döşeme (Kumas_Ana), kombin kırlent ve sabit ceviz ayaklar."
        },
        {
          "name": "Ekol Orta Sehpa",
          "price": 11900,
          "mat": "İpek mat krem lake üst tabla, koyu ceviz bordür ve tornalı ceviz ayaklar."
        },
        {
          "name": "Ekol Zigon Sehpa (3'lü)",
          "price": 7450,
          "mat": "İç içe geçmeli 3 kademeli krem lake ve tornalı ceviz ayak seti."
        }
      ],
      "pageUrl": "ekol-oturma-urun.html",
      "viewer3dUrl": "ekol-3d.html?oda=oturma"
    },
    {
      "id": "ekol_yemek_odasi",
      "roomAlias": "yemek",
      "collectionSlug": "ekol",
      "collectionName": "Ekol Koleksiyonu",
      "collectionShortName": "Ekol",
      "title": "Ekol Yemek Odası",
      "glbUrl": "models/ekol/ekol_yemek_odasi.glb",
      "fallbackGlbUrl": "public/models/ekol/ekol_yemek_odasi.glb",
      "fileSizeMB": 1.25,
      "coverImage": "public/images/ekol-yemek-kapak.png",
      "renderImages": [
        "renders/ekol/ekol_yemek_odasi/03_detay.png"
      ],
      "galleryImages": [
        "renders/ekol/ekol_yemek_odasi/03_detay.png",
        "public/images/ekol-yemek-kapak.png"
      ],
      "hasRenders": true,
      "videoUrl": "renders/ekol/ekol_yemek_odasi/ekol_yemek_odasi_tur.mp4",
      "hasCushions": false,
      "teamLabel": "Masa + 6 Sandalye + Konsol",
      "cashPrice": 102500,
      "description": "İpek mat krem lake yüzeyler, füme bronz detaylar ve ceviz ayaklı yemek sandalyeleriyle eksiksiz 3D yemek odası.",
      "pieces": [
        {
          "name": "Ekol Yemek Masası",
          "price": 34500,
          "mat": "Krem lake üst tabla, füme bronz dekoratif orta panel ve sabit bronz-ahşap ayak."
        },
        {
          "name": "Ekol Yemek Sandalyesi (×6)",
          "price": 5850,
          "mat": "Yarım ay kavisli sırt, silinebilir bukle kumaş döşeme (Kumas_Ana) ve masif ceviz ayaklar."
        },
        {
          "name": "Ekol Konsol & Ayna",
          "price": 32900,
          "mat": "Yuvarlatılmış krem lake gövde, füme bronz üst tabla ve madalyonlu duvar aynası."
        }
      ],
      "pageUrl": "ekol.html#yemek",
      "viewer3dUrl": "ekol-3d.html?oda=yemek"
    }
  ]
};

  const FABRICS = {
    mt11: { code: 'MT11', slug: 'mt11', series: 'MT Serisi', name: 'MT11 Kumaş', swatchUrl: 'kumasmt11.jpg', colorHex: '#D8D1C6' },
    mt07: { code: 'MT07', slug: 'mt07', series: 'MT Serisi', name: 'MT07 Kumaş', swatchUrl: 'kumasmt07.jpg', colorHex: '#B6AEA2' },
    kt02: { code: 'KT02', slug: 'kt02', series: 'KT Serisi', name: 'KT02 Kumaş', swatchUrl: 'kumaskt02.jpg', colorHex: '#E5DFD6' },
    kt04: { code: 'KT04', slug: 'kt04', series: 'KT Serisi', name: 'KT04 Kumaş', swatchUrl: 'kumaskt04.jpg', colorHex: '#C7BCAD' },
    kt05: { code: 'KT05', slug: 'kt05', series: 'KT Serisi', name: 'KT05 Kumaş', swatchUrl: 'kumaskt05.jpg', colorHex: '#AAA093' },
    kt08: { code: 'KT08', slug: 'kt08', series: 'KT Serisi', name: 'KT08 Kumaş', swatchUrl: 'kumaskt08.jpg', colorHex: '#7D766D' },
    kt09: { code: 'KT09', slug: 'kt09', series: 'KT Serisi', name: 'KT09 Kumaş', swatchUrl: 'kumaskt09.jpg', colorHex: '#656059' },
    kt11: { code: 'KT11', slug: 'kt11', series: 'KT Serisi', name: 'KT11 Kumaş', swatchUrl: 'kumaskt11.jpg', colorHex: '#484540' },
    mt14: { code: 'MT14', slug: 'mt14', series: 'MT Serisi', name: 'MT14 Kumaş', swatchUrl: 'kumasmt14.jpg', colorHex: '#8C8378' }
  };

  const ALL_FABRIC_SLUGS = ['mt11', 'mt07', 'kt02', 'kt04', 'kt05', 'kt08', 'kt09', 'kt11', 'mt14'];

  const INSTALLMENT_PLANS = [
    { months: 3, multiplier: 1.04, label: '3 Taksit' },
    { months: 6, multiplier: 1.09, label: '6 Taksit' },
    { months: 9, multiplier: 1.14, label: '9 Taksit' },
    { months: 12, multiplier: 1.20, label: '12 Taksit' }
  ];

  const SEATING_GROUPS = [
    {
      id: 'ekol-oturma',
      collectionNumber: 'Koleksiyon I',
      collectionSlug: 'ekol',
      collectionName: 'Ekol Koleksiyonu',
      title: 'Ekol Oturma Grubu',
      detailUrl: 'ekol-oturma-urun.html',
      collectionUrl: 'ekol.html',
      shortDescription: 'Görkem, asalet ve sıcak krem hatların asil mimariyle buluştuğu modern oturma grubu.',
      coverImage: 'renders/ekol/ekol_oturma_odasi/04_capraz.png',
      videoUrl: 'ekol-oturma.mp4',
      galleryImages: [
        'renders/ekol/ekol_oturma_odasi/04_capraz.png',
        'ekoloturmaodası1.jpg',
        'ekoloturmaodası2.jpg',
        'ekoloturmaodası3.jpg',
        'ekoloturmaodası4.jpg'
      ],
      model_3d_url: 'models/ekol/ekol_oturma_odasi.glb',
      viewer3dUrl: 'ekol-3d.html?oda=oturma',
      highlights: [
        'Silinebilir dokuma bukle kumaş seçenekleri',
        'Fırınlanmış gürgen iskelet yapısı',
        'Yüksek konforlu oturum süngeri',
        '2 Yıl İnci Home Garantisi'
      ],
      fabricSlugs: ALL_FABRIC_SLUGS,
      pricing: { currency: 'TRY', teamLabel: '3 + 3 + 1 + 1 Takım', cashPrice: 89500 },
      modules: [
        { id: 'kanepe-1', name: 'Üçlü Kanepe', photoBase: 'ekol-kanape', fallbackImage: 'ekoloturmaodası1.jpg', defaultQty: 1, cashPrice: 31500, model_3d_url: null },
        { id: 'kanepe-2', name: 'Üçlü Kanepe (2. Parça)', photoBase: 'ekol-kanape', fallbackImage: 'ekoloturmaodası2.jpg', defaultQty: 1, cashPrice: 31500, model_3d_url: null },
        { id: 'berjer-1', name: 'Berjer', photoBase: 'ekol-berjer', fallbackImage: 'ekoloturmaodası3.jpg', defaultQty: 1, cashPrice: 13250, model_3d_url: null },
        { id: 'berjer-2', name: 'Berjer (2. Parça)', photoBase: 'ekol-berjer', fallbackImage: 'ekoloturmaodası4.jpg', defaultQty: 1, cashPrice: 13250, model_3d_url: null }
      ]
    },
    {
      id: 'okyanus-oturma',
      collectionNumber: 'Koleksiyon II',
      collectionSlug: 'okyanus',
      collectionName: 'Okyanus Koleksiyonu',
      title: 'Okyanus Oturma Grubu',
      detailUrl: 'urun-detay.html?urun=okyanus-oturma',
      collectionUrl: 'okyanus.html',
      shortDescription: 'Ferahlık, dinginlik ve özgür anların evinizdeki yansıması; açık tonlu zarif hatlar.',
      coverImage: 'okyanus.jpg',
      videoUrl: 'okyanus-oturma.mp4',
      galleryImages: ['okyanus.jpg'],
      model_3d_url: null,
      highlights: ['Ferah ve ergonomik oturum derinliği', 'Silinebilir kaliteli döşeme kumaşları', 'Dayanıklı ahşap iskelet ve ayaklar', '2 Yıl İnci Home Garantisi'],
      fabricSlugs: ALL_FABRIC_SLUGS,
      pricing: { currency: 'TRY', teamLabel: '3 + 3 + 1 Takım', cashPrice: 78900 },
      modules: [
        { id: 'okyanus-kanepe-1', name: 'Üçlü Kanepe', photoBase: 'okyanus-kanape', fallbackImage: 'okyanus.jpg', defaultQty: 2, cashPrice: 32450, model_3d_url: null },
        { id: 'okyanus-berjer-1', name: 'Berjer', photoBase: 'okyanus-berjer', fallbackImage: 'okyanus.jpg', defaultQty: 1, cashPrice: 14000, model_3d_url: null }
      ]
    },
    {
      id: 'pirlanta-oturma',
      collectionNumber: 'Koleksiyon III',
      collectionSlug: 'pirlanta',
      collectionName: 'Pırlanta Koleksiyonu',
      title: 'Pırlanta Oturma Grubu',
      detailUrl: 'urun-detay.html?urun=pirlanta-oturma',
      collectionUrl: 'pirlanta.html',
      shortDescription: 'Işıltı, netlik ve zamansız bir parlaklığın yaşam alanına yansıması.',
      coverImage: 'pirlanta.jpg',
      videoUrl: 'pirlanta-oturma.mp4',
      galleryImages: ['pirlanta.jpg'],
      model_3d_url: null,
      highlights: ['Modern-klasik kapitone ve zarif detaylar', '9 farklı silinebilir kumaş seçeneği', 'Yüksek yoğunluklu oturum konforu', '2 Yıl İnci Home Garantisi'],
      fabricSlugs: ALL_FABRIC_SLUGS,
      pricing: { currency: 'TRY', teamLabel: '3 + 3 + 1 Takım', cashPrice: 84900 },
      modules: [
        { id: 'pirlanta-kanepe-1', name: 'Üçlü Kanepe', photoBase: 'pirlanta-kanape', fallbackImage: 'pirlanta.jpg', defaultQty: 2, cashPrice: 35000, model_3d_url: null },
        { id: 'pirlanta-berjer-1', name: 'Berjer', photoBase: 'pirlanta-berjer', fallbackImage: 'pirlanta.jpg', defaultQty: 1, cashPrice: 14900, model_3d_url: null }
      ]
    },
    {
      id: 'alyans-oturma',
      collectionNumber: 'Koleksiyon IV',
      collectionSlug: 'alyans',
      collectionName: 'Alyans Koleksiyonu',
      title: 'Alyans Oturma Grubu',
      detailUrl: 'urun-detay.html?urun=alyans-oturma',
      collectionUrl: 'alyans.html',
      shortDescription: 'Bağlılığın ve sürekliliğin sade, zarif çizgilerle ifadesi.',
      coverImage: 'alyans.jpg',
      videoUrl: 'alyans-oturma.mp4',
      galleryImages: ['alyans.jpg'],
      model_3d_url: null,
      highlights: ['Sade ve zamansız mimari form', 'Kolay temizlenebilir dokuma kumaş', 'Sağlam gürgen iskelet', '2 Yıl İnci Home Garantisi'],
      fabricSlugs: ALL_FABRIC_SLUGS,
      pricing: { currency: 'TRY', teamLabel: '3 + 3 + 1 Takım', cashPrice: 81500 },
      modules: [
        { id: 'alyans-kanepe-1', name: 'Üçlü Kanepe', photoBase: 'alyans-kanape', fallbackImage: 'alyans.jpg', defaultQty: 2, cashPrice: 33500, model_3d_url: null },
        { id: 'alyans-berjer-1', name: 'Berjer', photoBase: 'alyans-berjer', fallbackImage: 'alyans.jpg', defaultQty: 1, cashPrice: 14500, model_3d_url: null }
      ]
    },
    {
      id: 'yildiz-oturma',
      collectionNumber: 'Koleksiyon V',
      collectionSlug: 'yildiz',
      collectionName: 'Yıldız Koleksiyonu',
      title: 'Yıldız Oturma Grubu',
      detailUrl: 'urun-detay.html?urun=yildiz-oturma',
      collectionUrl: 'yildiz.html',
      shortDescription: 'Parıltılı detayların gece göğünden ilham alan zarafetle buluşması.',
      coverImage: 'yildiz.jpg',
      videoUrl: 'yildiz-oturma.mp4',
      galleryImages: ['yildiz.jpg'],
      model_3d_url: null,
      highlights: ['İnce metal/ahşap ayak vurgusu', 'Leke tutmayan yumuşak dokulu kumaşlar', 'Geniş oturum rahatlığı', '2 Yıl İnci Home Garantisi'],
      fabricSlugs: ALL_FABRIC_SLUGS,
      pricing: { currency: 'TRY', teamLabel: '3 + 3 + 1 Takım', cashPrice: 86500 },
      modules: [
        { id: 'yildiz-kanepe-1', name: 'Üçlü Kanepe', photoBase: 'yildiz-kanape', fallbackImage: 'yildiz.jpg', defaultQty: 2, cashPrice: 35750, model_3d_url: null },
        { id: 'yildiz-berjer-1', name: 'Berjer', photoBase: 'yildiz-berjer', fallbackImage: 'yildiz.jpg', defaultQty: 1, cashPrice: 15000, model_3d_url: null }
      ]
    },
    {
      id: 'atlas-oturma',
      collectionNumber: 'Koleksiyon VI',
      collectionSlug: 'atlas',
      collectionName: 'Atlas Koleksiyonu',
      title: 'Atlas Oturma Grubu',
      detailUrl: 'urun-detay.html?urun=atlas-oturma',
      collectionUrl: 'atlas.html',
      shortDescription: 'Kuşatıcı konfor, güçlü silüet ve zarif işçilik.',
      coverImage: 'atlas.jpg',
      videoUrl: 'atlas-oturma.mp4',
      galleryImages: ['atlas.jpg'],
      model_3d_url: null,
      highlights: ['Geniş ve kuşatıcı koltuk formu', 'Çoklu kumaş kombinasyon seçeneği', 'Uzun ömürlü sünger ve iskelet', '2 Yıl İnci Home Garantisi'],
      fabricSlugs: ALL_FABRIC_SLUGS,
      pricing: { currency: 'TRY', teamLabel: '3 + 3 + 1 Takım', cashPrice: 92500 },
      modules: [
        { id: 'atlas-kanepe-1', name: 'Üçlü Kanepe', photoBase: 'atlas-kanape', fallbackImage: 'atlas.jpg', defaultQty: 2, cashPrice: 38250, model_3d_url: null },
        { id: 'atlas-berjer-1', name: 'Berjer', photoBase: 'atlas-berjer', fallbackImage: 'atlas.jpg', defaultQty: 1, cashPrice: 16000, model_3d_url: null }
      ]
    }
  ];

  global.INCI_GITHUB_CATALOG = GITHUB_CATALOG;
  global.INCI_PRODUCTS = GITHUB_CATALOG.items;

  global.INCI_CATALOG = {
    brand: {
      name: 'İnci Home',
      tagline: 'Evinizin İncisi',
      logoUrl: 'public/images/inci-home-logo.png',
      logoLightUrl: 'public/images/inci-home-logo-light.png',
      faviconUrl: 'public/images/favicon.png',
      phoneDisplay: '0506 527 19 46',
      whatsappNumber: '905065271946',
      instagram: 'https://instagram.com/incihomemaras',
      instagramHandle: '@incihomemaras',
      address: 'Turgut Özal Bulvarı, Onikişubat / Kahramanmaraş'
    },
    fabrics: FABRICS,
    installmentPlans: INSTALLMENT_PLANS,
    seatingGroups: SEATING_GROUPS,
    githubCollections: GITHUB_CATALOG.collections,
    githubItems: GITHUB_CATALOG.items,

    getProductById: function (id) {
      return SEATING_GROUPS.find(function (p) { return p.id === id; }) || null;
    },

    getProductByCollection: function (slug) {
      return SEATING_GROUPS.find(function (p) { return p.collectionSlug === slug; }) || null;
    },

    getGithubCollection: function (slug) {
      return GITHUB_CATALOG.collections.find(function (c) { return c.slug === slug; }) || null;
    },

    getGithubItemById: function (idOrAlias) {
      if (!idOrAlias) return null;
      const needle = String(idOrAlias).toLowerCase();
      return GITHUB_CATALOG.items.find(function (it) {
        return it.id.toLowerCase() === needle || String(it.roomAlias || '').toLowerCase() === needle;
      }) || null;
    },

    getFabric: function (slugOrCode) {
      if (!slugOrCode) return FABRICS.mt11;
      const key = String(slugOrCode).toLowerCase();
      return FABRICS[key] || {
        code: String(slugOrCode).toUpperCase(),
        slug: key,
        series: 'Özel Seri',
        name: String(slugOrCode).toUpperCase(),
        swatchUrl: 'kumas' + key + '.jpg',
        colorHex: '#C7C2B8'
      };
    }
  };
})(window);
