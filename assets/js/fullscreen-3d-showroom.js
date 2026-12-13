/* ==========================================================================
   İNCİ HOME — TAM EKRAN (100vw x 100vh) İNTERAKTİF 3D SHOWROOM & HOTSPOTS
   - Ekol Oturma Odası (ekol_oturma_odasi.glb) & Ekol Yemek Odası (ekol_yemek_odasi.glb)
   - Sadece Ana Kumaş (Kumas_Ana) ve Kombin Kırlent (Kumas_Kombin) canlı renk değişimi
   - 4 duvar & tavan içine kilitli kamera sınırları (minDistance/maxDistance/polar/clamp)
   - 3D uzayda kamerayla hareket eden tıklanabilir ürün üstü bilgi noktaları (3D Hotspots)
   - Ürün Detay Kartı ("Bu Parçaya Yakınlaş" & "Teklif Listesine Ekle")
   ========================================================================== */

import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

const LOGO_URL = './public/images/inci-home-logo.png';

// ==========================================================================
// 1. SADECE KUMAŞ PBR PALETLERİ (5 Düz Bukle + 4 Kırçıllı Tüvit; Ahşap/Metal sabit)
// ==========================================================================
const EKOL_TEX_BASE = './textures/ekol';

const FABRIC_PALETTES = {
  main: {
    slot: 'Kumas_Ana',
    defaultId: '01_Krem_Bukle',
    defaultName: 'Krem Bukle (BK01)',
    uvRepeat: [1.85, 1.85], // GLB 3.64/m × 1.85 ≈ 6.73 karo/m (~2-3 mm sık bukle ilmek ölçeği)
    swatches: [
      { id: '01_Krem_Bukle',           name: 'Krem Bukle',     code: 'BK01', hex: '#E3D9C6', sheenHex: '#F5EFE2', texPrefix: `${EKOL_TEX_BASE}/01_Krem_Bukle` },
      { id: '02_Vizon_Bukle',          name: 'Vizon Bukle',    code: 'BK02', hex: '#9E8B76', sheenHex: '#CBBBA7', texPrefix: `${EKOL_TEX_BASE}/02_Vizon_Bukle` },
      { id: '03_Taba_Bukle',           name: 'Taba Bukle',     code: 'BK03', hex: '#8C583A', sheenHex: '#C28C6A', texPrefix: `${EKOL_TEX_BASE}/03_Taba_Bukle` },
      { id: '04_Toprak_Kahve_Bukle',   name: 'Toprak Kahve',   code: 'BK04', hex: '#5E4534', sheenHex: '#91735D', texPrefix: `${EKOL_TEX_BASE}/04_Toprak_Kahve_Bukle` },
      { id: '05_Adacayi_Yesili_Bukle', name: 'Adaçayı Yeşili', code: 'BK05', hex: '#556862', sheenHex: '#869B94', texPrefix: `${EKOL_TEX_BASE}/05_Adacayi_Yesili_Bukle` }
    ]
  },
  cushion: {
    slot: 'Kumas_Kombin',
    defaultId: '07_Krem_Taba_Tuvit',
    defaultName: 'Krem Taba Tüvit (TV07)',
    uvRepeat: [1.45, 1.45], // GLB 3.85/m × 1.45 ≈ 5.58 karo/m (uzaktan net seçilen yatay tüvit örgüsü)
    swatches: [
      { id: '06_Krem_Vizon_Tuvit',     name: 'Krem Vizon Tüvit',      code: 'TV06', hex: '#BAAB97', sheenHex: '#EFE7D6', texPrefix: `${EKOL_TEX_BASE}/06_Krem_Vizon_Tuvit` },
      { id: '07_Krem_Taba_Tuvit',      name: 'Krem Taba Tüvit',       code: 'TV07', hex: '#B78C6E', sheenHex: '#EAD8C4', texPrefix: `${EKOL_TEX_BASE}/07_Krem_Taba_Tuvit` },
      { id: '08_Krem_KoyuKahve_Tuvit', name: 'Krem Koyu Kahve Tüvit', code: 'TV08', hex: '#9B8776', sheenHex: '#DFD5C6', texPrefix: `${EKOL_TEX_BASE}/08_Krem_KoyuKahve_Tuvit` },
      { id: '09_Krem_Yesil_Tuvit',     name: 'Krem Yeşil Tüvit',      code: 'TV09', hex: '#96A398', sheenHex: '#DAE2DC', texPrefix: `${EKOL_TEX_BASE}/09_Krem_Yesil_Tuvit` }
    ]
  }
};

// ==========================================================================
// 2. ODA SAHNELERİ, KAMERA SINIRLARI VE 3D HOTSPOT VERİLERİ
// ==========================================================================
const ROOMS = {
  oturma: {
    key: 'oturma',
    title: 'Ekol Oturma Odası',
    collectionTitle: 'Ekol Oturma Grubu',
    glbUrls: [
      './models/ekol/ekol_oturma_odasi.glb',
      './public/models/ekol/ekol_oturma_odasi.glb'
    ],
    hasCushions: true,
    coverImage: 'renders/ekol/ekol_oturma_odasi/04_capraz.png',
    // 6.20 m x 5.80 m x 3.20 m iç mekân sınırları (4 duvar + tavan içine sıkı kilit)
    bounds: {
      minX: -2.62,
      maxX: 2.62,
      minY: 0.44,
      maxY: 2.68,
      minZ: -2.42,
      maxZ: 2.42,
      minDistance: 1.15,
      maxDistance: 3.65,
      minPolarAngle: 0.28,
      maxPolarAngle: Math.PI / 2 - 0.05
    },
    defaultCamera: {
      pos: [1.95, 1.48, 2.15],
      target: [-0.05, 0.68, -0.25]
    },
    hotspots: [
      {
        id: 'ekol-uclu-kanepe',
        nodeName: 'Ekol_Uclu_Koltuk_1',
        name: "Ekol 3'lü Kanepe",
        dimensions: 'Genişlik: 235 cm × Derinlik: 98 cm × Yükseklik: 80 cm',
        materials: 'Fırınlanmış gürgen iskelet, 35 DNS yüksek konforlu HR sünger, kolay silinebilir dokuma ana döşeme (Kumas_Ana), yumuşak kombin kırlentler (Kumas_Kombin), sabit ceviz ahşap baza ve tornalı ayaklar.',
        price: 31500,
        image: 'ekoloturmaodası1.jpg',
        fallbackPos: [-0.25, 0.96, -1.78],
        yOffset: 0.14,
        focusCamera: { pos: [0.35, 1.18, 0.05], target: [-0.25, 0.56, -1.78] }
      },
      {
        id: 'ekol-berjer',
        nodeName: 'Ekol_Berjer_1',
        name: 'Ekol Berjer',
        dimensions: 'Genişlik: 92 cm × Derinlik: 88 cm × Yükseklik: 82 cm',
        materials: 'Kavisli ergonomik sırt kabuğu, fırınlanmış kayın iskelet, silinebilir dokuma kumaş döşeme (Kumas_Ana), kombin kırlent (Kumas_Kombin) ve sabit ceviz ahşap ayaklar.',
        price: 13250,
        image: 'ekoloturmaodası3.jpg',
        fallbackPos: [1.65, 0.95, -0.85],
        yOffset: 0.14,
        focusCamera: { pos: [0.15, 1.16, 0.35], target: [1.62, 0.54, -0.84] }
      },
      {
        id: 'ekol-orta-sehpa',
        nodeName: 'Ekol_Orta_Sehpa',
        name: 'Ekol Orta Sehpa',
        dimensions: 'Genişlik: 120 cm × Derinlik: 72 cm × Yükseklik: 42 cm',
        materials: 'İpek mat krem lake üst tabla, yumuşak kavisli etek formu, koyu ceviz konturlu kenar çıtası ve sabit tornalı ceviz ahşap ayaklar.',
        price: 11900,
        image: 'ekoloturmaodası2.jpg',
        fallbackPos: [-0.20, 0.56, -0.15],
        yOffset: 0.18,
        focusCamera: { pos: [0.92, 1.14, 1.05], target: [-0.20, 0.38, -0.15] }
      },
      {
        id: 'ekol-zigon-sehpa',
        nodeName: 'Ekol_Zigon_Takimi',
        name: 'Ekol Zigon Sehpa',
        dimensions: 'Büyük: 58×42×56 cm · Orta: 46×38×49 cm · Küçük: 35×34×42 cm',
        materials: "3'lü iç içe geçmeli modüler sehpa takımı; ipek mat krem lake üst tablalar, koyu ceviz kenar bordürü ve sabit tornalı ceviz ayaklar.",
        price: 7450,
        image: 'ekoloturmaodası4.jpg',
        fallbackPos: [1.95, 0.72, 0.0],
        yOffset: 0.16,
        focusCamera: { pos: [0.58, 1.04, 1.02], target: [1.92, 0.44, 0.0] }
      }
    ]
  },
  yemek: {
    key: 'yemek',
    title: 'Ekol Yemek Odası',
    collectionTitle: 'Ekol Yemek Odası',
    glbUrls: [
      './models/ekol/ekol_yemek_odasi.glb',
      './public/models/ekol/ekol_yemek_odasi.glb'
    ],
    hasCushions: false,
    coverImage: 'public/images/ekol-yemek-kapak.png',
    // 5.80 m x 5.30 m x 3.20 m iç mekân sınırları (4 duvar + tavan içine sıkı kilit)
    bounds: {
      minX: -2.46,
      maxX: 2.46,
      minY: 0.44,
      maxY: 2.68,
      minZ: -2.24,
      maxZ: 2.24,
      minDistance: 1.15,
      maxDistance: 3.55,
      minPolarAngle: 0.28,
      maxPolarAngle: Math.PI / 2 - 0.05
    },
    defaultCamera: {
      pos: [1.85, 1.50, 2.08],
      target: [0.0, 0.72, -0.20]
    },
    hotspots: [
      {
        id: 'ekol-yemek-masasi',
        nodeName: 'Ekol_Yemek_Masasi',
        name: 'Ekol Yemek Masası',
        dimensions: 'Genişlik: 205 cm × Derinlik: 98 cm × Yükseklik: 77 cm',
        materials: 'İpek mat krem lake masa tablası, orta füme bronz dekoratif panel detayı, sağlam sabit ahşap-bronz taşıyıcı ayak yapısı.',
        price: 34500,
        image: 'public/images/ekol-yemek-kapak.png',
        fallbackPos: [0.0, 0.94, 0.15],
        yOffset: 0.18,
        focusCamera: { pos: [-1.45, 1.38, 1.62], target: [0.0, 0.68, 0.15] }
      },
      {
        id: 'ekol-yemek-sandalyesi',
        nodeName: 'Ekol_Yemek_Sandalyesi_4',
        name: 'Ekol Yemek Sandalyesi',
        dimensions: 'Genişlik: 56 cm × Derinlik: 56 cm × Yükseklik: 79 cm (Oturum: 46 cm)',
        materials: 'Kalın konforlu yuvarlatılmış oturum minderi, bele sarılan yarım ay sırt yastığı, silinebilir dokuma döşeme (Kumas_Ana) ve sabit ceviz masif ayaklar.',
        price: 5850,
        image: 'public/images/ekol-yemek-kapak.png',
        fallbackPos: [0.52, 0.92, 0.81],
        yOffset: 0.14,
        focusCamera: { pos: [1.45, 1.14, 1.85], target: [0.52, 0.54, 0.81] }
      },
      {
        id: 'ekol-konsol-ayna',
        nodeName: 'Ekol_Konsol',
        name: 'Ekol Konsol & Ayna',
        dimensions: 'Konsol: 210 × 48 × 82 cm · Ayna: 95 × 4 × 105 cm',
        materials: 'Yuvarlatılmış köşeli krem lake konsol gövdesi, füme bronz parlak üst tabla, gizli açma çentikli kapaklar, bronz madalyon detaylı organik duvar aynası ve sabit bronz ayaklar.',
        price: 32900,
        image: 'public/images/ekol-yemek-kapak.png',
        fallbackPos: [0.0, 1.12, -2.28],
        yOffset: 0.24,
        focusCamera: { pos: [0.78, 1.32, -0.35], target: [0.0, 1.02, -2.25] }
      }
    ]
  }
};

// GitHub models/ klasöründeki tüm .glb dosyalarını ROOMS haritasına otomatik senkronize eder
const ROOM_ALIAS_MAP = {
  ekol_oturma_odasi: 'oturma',
  ekol_yemek_odasi: 'yemek'
};

function syncRoomsFromGithubCatalog() {
  const gh = window.INCI_GITHUB_CATALOG;
  if (!gh || !Array.isArray(gh.items)) return;

  gh.items.forEach((item) => {
    if (!item || !item.id || !item.glbUrl) return;
    const key = ROOM_ALIAS_MAP[item.id] || item.roomAlias || item.id;
    const urls = [`./${item.glbUrl.replace(/^\.?\//, '')}`];
    if (item.fallbackGlbUrl) {
      urls.push(`./${item.fallbackGlbUrl.replace(/^\.?\//, '')}`);
    }

    if (ROOMS[key]) {
      ROOMS[key].glbUrls = urls;
      ROOMS[key].title = item.title || ROOMS[key].title;
      ROOMS[key].collectionTitle = item.collectionName || ROOMS[key].collectionTitle;
      if (item.coverImage) ROOMS[key].coverImage = item.coverImage;
      ROOM_ALIAS_MAP[item.id] = key;
    } else {
      ROOMS[key] = {
        key,
        title: item.title,
        collectionTitle: item.collectionName || item.title,
        glbUrls: urls,
        hasCushions: Boolean(item.hasCushions),
        coverImage: item.coverImage || '',
        autoFrame: true,
        bounds: null,
        defaultCamera: { pos: [2.2, 1.5, 2.4], target: [0, 0.7, 0] },
        hotspots: []
      };
      ROOM_ALIAS_MAP[item.id] = key;
    }
  });
}

function resolveRoomKey(rawKey) {
  syncRoomsFromGithubCatalog();
  if (!rawKey) return Object.keys(ROOMS)[0] || 'oturma';
  const k = String(rawKey).trim();
  if (ROOMS[k]) return k;
  const low = k.toLowerCase();
  if (ROOM_ALIAS_MAP[low] && ROOMS[ROOM_ALIAS_MAP[low]]) return ROOM_ALIAS_MAP[low];
  const found = Object.keys(ROOMS).find((rk) => rk.toLowerCase() === low);
  return found || Object.keys(ROOMS)[0] || 'oturma';
}

function computeAutoCameraForModel(root) {
  const box = new THREE.Box3().setFromObject(root);
  if (box.isEmpty()) {
    return {
      pos: [2.2, 1.5, 2.4],
      target: [0, 0.7, 0],
      minDistance: 0.9,
      maxDistance: 6.5
    };
  }
  const size = new THREE.Vector3();
  const center = new THREE.Vector3();
  box.getSize(size);
  box.getCenter(center);
  const maxDim = Math.max(size.x, size.y, size.z, 1.2);
  const isFullRoom = maxDim > 4.2;
  const dist = isFullRoom ? maxDim * 0.42 : maxDim * 1.45;
  return {
    pos: [center.x + dist * 0.68, center.y + dist * 0.42, center.z + dist * 0.78],
    target: [center.x, center.y, center.z],
    minDistance: Math.max(0.65, dist * 0.35),
    maxDistance: Math.max(3.2, dist * 1.9)
  };
}

// ==========================================================================
// 3. DOM KURULUMU & MODÜL DURUMU
// ==========================================================================
let overlayEl = null;
let canvasHostEl = null;
let hotspotsLayerEl = null;
let preloaderEl = null;
let preloaderTitleEl = null;
let preloaderFillEl = null;
let preloaderPercentEl = null;
let preloaderSubEl = null;
let noticePillEl = null;
let detailCardEl = null;
let cushionGroupEl = null;
let fabricDividerEl = null;

let scene = null;
let camera = null;
let renderer = null;
let controls = null;
let gltfLoader = null;
let isThreeReady = false;
let isOpen = false;
let rafId = null;

const roomCache = new Map();
let activeRoomKey = 'oturma';
let activeRoomObj = null;
let activeHotspots = []; // [{ data, worldPos: THREE.Vector3, el: HTMLButtonElement }]
let selectedHotspotId = null;
let camAnim = null;
let loadSeq = 0;

const selectedFabric = {
  main: null,
  cushion: null
};

const _projVec = new THREE.Vector3();

function formatTRY(amount) {
  if (window.InciUI && typeof window.InciUI.formatTRY === 'function') {
    return window.InciUI.formatTRY(amount);
  }
  return new Intl.NumberFormat('tr-TR', { maximumFractionDigits: 0 }).format(Math.round(Number(amount) || 0)) + ' ₺';
}

function showToast(msg) {
  if (window.InciUI && typeof window.InciUI.showToast === 'function') {
    window.InciUI.showToast(msg);
  }
}

function buildOverlayDOM() {
  if (overlayEl) return;
  syncRoomsFromGithubCatalog();

  overlayEl = document.createElement('div');
  overlayEl.id = 'fs3dOverlay';
  overlayEl.className = 'fs3d-overlay';
  overlayEl.setAttribute('role', 'dialog');
  overlayEl.setAttribute('aria-modal', 'true');
  overlayEl.setAttribute('aria-label', 'İnci Home Tam Ekran 3D Showroom');

  const roomTabsHTML = Object.values(ROOMS)
    .map(
      (r, idx) =>
        `<button type="button" class="fs3d-room-tab${idx === 0 ? ' active' : ''}" role="tab" aria-selected="${idx === 0 ? 'true' : 'false'}" data-fs-room="${r.key}">` +
          `<span class="fs3d-room-tab-dot"></span>` +
          `<span>${r.title}</span>` +
        `</button>`
    )
    .join('');

  const mainSwatchesHTML = FABRIC_PALETTES.main.swatches
    .map(
      (sw) =>
        `<button type="button" class="fs3d-swatch-btn" data-fabric-group="main" data-swatch-id="${sw.id}" title="${sw.name} (${sw.code})">` +
          `<span class="fs3d-swatch-circle" style="background:${sw.hex};"></span>` +
          `<span>${sw.name}</span>` +
        `</button>`
    )
    .join('');

  const cushionSwatchesHTML = FABRIC_PALETTES.cushion.swatches
    .map(
      (sw) =>
        `<button type="button" class="fs3d-swatch-btn" data-fabric-group="cushion" data-swatch-id="${sw.id}" title="${sw.name} (${sw.code})">` +
          `<span class="fs3d-swatch-circle" style="background:${sw.hex};"></span>` +
          `<span>${sw.name}</span>` +
        `</button>`
    )
    .join('');

  overlayEl.innerHTML = `
    <div class="fs3d-canvas-host" id="fs3dCanvasHost"></div>
    <div class="fs3d-hotspots-layer" id="fs3dHotspotsLayer" aria-label="3D Ürün Bilgi Noktaları"></div>

    <div class="fs3d-topbar">
      <div class="fs3d-topbar-left">
        <div class="fs3d-logo-chip">
          <img src="${LOGO_URL}" alt="İnci Home" class="fs3d-logo-img" width="633" height="245">
        </div>
        <div class="fs3d-room-tabs" role="tablist" aria-label="3D Oda Seçimi">${roomTabsHTML}</div>
      </div>

      <button type="button" class="fs3d-exit-btn" id="fs3dExitBtn" aria-label="Tam Ekrandan Çık">
        ✕ Tam Ekrandan Çık
      </button>
    </div>

    <div class="fs3d-notice-pill" id="fs3dNoticePill" role="status"></div>

    <aside class="fs3d-detail-card" id="fs3dDetailCard" aria-label="Seçili Ürün Detayı">
      <div class="fs3d-detail-head">
        <div>
          <span class="eyebrow" id="fs3dDetailEyebrow">Ekol Oturma Odası</span>
          <h3 id="fs3dDetailName">Ürün Adı</h3>
        </div>
        <button type="button" class="fs3d-detail-close" id="fs3dDetailClose" aria-label="Kartı Kapat">×</button>
      </div>
      <div class="fs3d-detail-dims-box">
        <div class="fs3d-detail-box-label">Ölçü Bilgisi (G × D × Y)</div>
        <div class="fs3d-detail-dims-val" id="fs3dDetailDims">—</div>
      </div>
      <div>
        <div class="fs3d-detail-box-label">Malzeme &amp; Döşeme Özellikleri</div>
        <p class="fs3d-detail-specs" id="fs3dDetailSpecs">—</p>
      </div>
      <div class="fs3d-detail-meta-row">
        <span>Aktif Kumaş: <strong id="fs3dDetailFabric">Orijinal Krem</strong></span>
        <span class="fs3d-detail-price" id="fs3dDetailPrice">—</span>
      </div>
      <div class="fs3d-detail-actions">
        <button type="button" class="btn btn-secondary" id="fs3dFocusPieceBtn">Bu Parçaya Yakınlaş</button>
        <button type="button" class="btn btn-primary" id="fs3dAddQuoteBtn">Teklif Listesine Ekle</button>
      </div>
    </aside>

    <div class="fs3d-bottom-bar" aria-label="Canlı Kumaş Seçenekleri">
      <div class="fs3d-fabric-groups">
        <div class="fs3d-fabric-group" id="fs3dMainFabricGroup">
          <div class="fs3d-fabric-title">
            <strong>Ana Kumaş</strong>
            <span id="fs3dMainFabricLabel">Orijinal Krem</span>
          </div>
          <div class="fs3d-swatches">${mainSwatchesHTML}</div>
        </div>

        <div class="fs3d-fabric-divider" id="fs3dFabricDivider"></div>

        <div class="fs3d-fabric-group" id="fs3dCushionFabricGroup">
          <div class="fs3d-fabric-title">
            <strong>Kombin Kırlent</strong>
            <span id="fs3dCushionFabricLabel">Orijinal Kombin</span>
          </div>
          <div class="fs3d-swatches">${cushionSwatchesHTML}</div>
        </div>
      </div>

      <div class="fs3d-bottom-utils">
        <button type="button" class="fs3d-util-btn" id="fs3dResetCamBtn">Genel Açı</button>
        <button type="button" class="fs3d-util-btn" id="fs3dResetFabricBtn">Sıfırla</button>
      </div>
    </div>

    <div class="fs3d-preloader" id="fs3dPreloader" role="status" aria-live="polite">
      <img src="${LOGO_URL}" alt="İnci Home" class="fs3d-preloader-logo">
      <div class="preloader-room-title" id="fs3dPreloaderTitle">3D Oda Yükleniyor</div>
      <div class="preloader-progress-track">
        <div class="preloader-progress-fill" id="fs3dPreloaderFill"></div>
      </div>
      <div class="preloader-percent" id="fs3dPreloaderPercent">0%</div>
      <div class="preloader-sub" id="fs3dPreloaderSub">3D sahne ve bilgi noktaları hazırlanıyor...</div>
    </div>
  `;

  document.body.appendChild(overlayEl);

  canvasHostEl = overlayEl.querySelector('#fs3dCanvasHost');
  hotspotsLayerEl = overlayEl.querySelector('#fs3dHotspotsLayer');
  preloaderEl = overlayEl.querySelector('#fs3dPreloader');
  preloaderTitleEl = overlayEl.querySelector('#fs3dPreloaderTitle');
  preloaderFillEl = overlayEl.querySelector('#fs3dPreloaderFill');
  preloaderPercentEl = overlayEl.querySelector('#fs3dPreloaderPercent');
  preloaderSubEl = overlayEl.querySelector('#fs3dPreloaderSub');
  noticePillEl = overlayEl.querySelector('#fs3dNoticePill');
  detailCardEl = overlayEl.querySelector('#fs3dDetailCard');
  cushionGroupEl = overlayEl.querySelector('#fs3dCushionFabricGroup');
  fabricDividerEl = overlayEl.querySelector('#fs3dFabricDivider');

  // Event bindings
  overlayEl.querySelector('#fs3dExitBtn').addEventListener('click', close);
  overlayEl.querySelector('#fs3dDetailClose').addEventListener('click', closeDetailCard);

  overlayEl.querySelectorAll('[data-fs-room]').forEach((tab) => {
    tab.addEventListener('click', () => {
      const targetKey = tab.getAttribute('data-fs-room');
      if (targetKey && ROOMS[targetKey]) {
        hideNotice();
        loadRoom(targetKey);
      }
    });
  });

  overlayEl.querySelectorAll('[data-fabric-group]').forEach((btn) => {
    btn.addEventListener('click', () => {
      applyFabricColor(btn.getAttribute('data-fabric-group'), btn.getAttribute('data-swatch-id'));
    });
  });

  overlayEl.querySelector('#fs3dResetCamBtn').addEventListener('click', () => {
    const room = ROOMS[activeRoomKey];
    if (room) animateCameraTo(room.defaultCamera.pos, room.defaultCamera.target, 620);
  });

  overlayEl.querySelector('#fs3dResetFabricBtn').addEventListener('click', resetFabricColors);

  overlayEl.querySelector('#fs3dFocusPieceBtn').addEventListener('click', () => {
    if (selectedHotspotId) focusHotspot(selectedHotspotId);
  });

  overlayEl.querySelector('#fs3dAddQuoteBtn').addEventListener('click', addSelectedHotspotToQuote);

  document.addEventListener('keydown', (e) => {
    if (!isOpen) return;
    if (e.key === 'Escape') {
      if (selectedHotspotId) {
        closeDetailCard();
      } else {
        close();
      }
    }
  });
}

// ==========================================================================
// 4. THREE.JS SAHNE, AYDINLATMA VE KİLİTLİ ODA İÇİ KAMERA
// ==========================================================================
function ensureThreeEngine() {
  if (isThreeReady) return;
  isThreeReady = true;

  scene = new THREE.Scene();
  scene.background = new THREE.Color('#EFECE5');

  const w = Math.max(1, canvasHostEl.clientWidth || window.innerWidth);
  const h = Math.max(1, canvasHostEl.clientHeight || window.innerHeight);

  camera = new THREE.PerspectiveCamera(46, w / h, 0.08, 45);
  camera.position.set(1.95, 1.48, 2.15);

  renderer = new THREE.WebGLRenderer({
    antialias: true,
    powerPreference: 'high-performance'
  });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.5));
  renderer.setSize(w, h);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 0.95;
  renderer.shadowMap.enabled = false;
  canvasHostEl.appendChild(renderer.domElement);

  // Mobil 60 FPS için hafif ve hızlı aydınlatma: RoomEnvironment + tek yönlü hafif ışık
  const pmrem = new THREE.PMREMGenerator(renderer);
  const envScene = new RoomEnvironment();
  scene.environment = pmrem.fromScene(envScene, 0.04).texture;
  scene.environmentIntensity = 0.85;
  envScene.dispose();
  pmrem.dispose();

  const keyLight = new THREE.DirectionalLight(0xFFF6E8, 1.55);
  keyLight.position.set(2.45, 2.52, 1.42);
  keyLight.target.position.set(-0.25, 0.58, -0.35);
  keyLight.castShadow = false;
  scene.add(keyLight);
  scene.add(keyLight.target);

  controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  controls.dampingFactor = 0.085;
  controls.enablePan = false;
  controls.rotateSpeed = 0.66;
  controls.zoomSpeed = 0.72;
  controls.minDistance = 1.15;
  controls.maxDistance = 3.65;
  controls.minPolarAngle = 0.28;
  controls.maxPolarAngle = Math.PI / 2 - 0.05;
  controls.target.set(0, 0.68, -0.20);
  controls.update();

  controls.addEventListener('start', () => {
    isOrbitDragging = true;
    camAnim = null;
    requestRenderFrames(4);
  });
  controls.addEventListener('change', () => {
    if (isOrbitDragging) requestRenderFrames(4);
  });
  controls.addEventListener('end', () => {
    isOrbitDragging = false;
    requestRenderFrames(14);
  });
  renderer.domElement.addEventListener(
    'wheel',
    () => {
      requestRenderFrames(14);
    },
    { passive: true }
  );

  const dracoLoader = new DRACOLoader();
  dracoLoader.setDecoderPath('https://cdn.jsdelivr.net/npm/three@0.160.0/examples/jsm/libs/draco/gltf/');
  dracoLoader.setDecoderConfig({ type: 'js' });
  dracoLoader.preload();

  gltfLoader = new GLTFLoader();
  gltfLoader.setDRACOLoader(dracoLoader);

  window.addEventListener('resize', handleResize);
}

let renderFramesLeft = 0;
let isOrbitDragging = false;

function requestRenderFrames(count = 2) {
  renderFramesLeft = Math.max(renderFramesLeft, count);
  if (isOpen && !rafId) {
    rafId = requestAnimationFrame(renderLoop);
  }
}

function handleResize() {
  if (!isThreeReady || !isOpen) return;
  const w = Math.max(1, canvasHostEl.clientWidth || window.innerWidth);
  const h = Math.max(1, canvasHostEl.clientHeight || window.innerHeight);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
  renderer.setSize(w, h);
  requestRenderFrames(2);
  updateHotspotPositions();
}

function applyRoomCameraLimits(room) {
  if (!controls || !room || !room.bounds) return;
  const b = room.bounds;
  controls.minDistance = b.minDistance;
  controls.maxDistance = b.maxDistance;
  controls.minPolarAngle = b.minPolarAngle;
  controls.maxPolarAngle = b.maxPolarAngle;
}

function clampCameraInsideRoom() {
  const room = ROOMS[activeRoomKey];
  if (!room || !room.bounds || !camera || !controls) return;
  const b = room.bounds;

  // Hedefi de oda içi güvenli kutuda tut (kamera asla duvar arkasına sarkmasın)
  controls.target.x = THREE.MathUtils.clamp(controls.target.x, b.minX + 0.35, b.maxX - 0.35);
  controls.target.y = THREE.MathUtils.clamp(controls.target.y, 0.28, 1.60);
  controls.target.z = THREE.MathUtils.clamp(controls.target.z, b.minZ + 0.35, b.maxZ - 0.35);

  camera.position.x = THREE.MathUtils.clamp(camera.position.x, b.minX, b.maxX);
  camera.position.y = THREE.MathUtils.clamp(camera.position.y, b.minY, b.maxY);
  camera.position.z = THREE.MathUtils.clamp(camera.position.z, b.minZ, b.maxZ);
}

function animateCameraTo(posArr, targetArr, duration = 680) {
  if (!camera || !controls) return;
  const endPos = new THREE.Vector3(...posArr);
  const endTarget = new THREE.Vector3(...targetArr);
  if (duration <= 0) {
    camAnim = null;
    camera.position.copy(endPos);
    controls.target.copy(endTarget);
    clampCameraInsideRoom();
    controls.update();
    requestRenderFrames(2);
    return;
  }
  camAnim = {
    startPos: camera.position.clone(),
    startTarget: controls.target.clone(),
    endPos,
    endTarget,
    startTime: performance.now(),
    duration
  };
  requestRenderFrames(4);
}

// ==========================================================================
// 5. PRELOADER VE BİLDİRİM YARDIMCILARI
// ==========================================================================
function setPreloader(percent, title, sub) {
  const clamped = Math.max(0, Math.min(100, Math.round(percent)));
  if (preloaderTitleEl && title) preloaderTitleEl.textContent = title;
  if (preloaderFillEl) preloaderFillEl.style.width = clamped + '%';
  if (preloaderPercentEl) preloaderPercentEl.textContent = clamped + '%';
  if (preloaderSubEl && sub) preloaderSubEl.textContent = sub;
}

function showPreloader(title, sub) {
  setPreloader(8, title, sub || '3D sahne ve bilgi noktaları hazırlanıyor...');
  if (preloaderEl) preloaderEl.classList.remove('is-hidden');
}

function hidePreloader() {
  setPreloader(100, null, 'Sahne hazır');
  setTimeout(() => {
    if (preloaderEl) preloaderEl.classList.add('is-hidden');
  }, 180);
}

function showNotice(text) {
  if (!noticePillEl) return;
  noticePillEl.textContent = text;
  noticePillEl.classList.add('is-visible');
}

function hideNotice() {
  if (!noticePillEl) return;
  noticePillEl.classList.remove('is-visible');
}

// ==========================================================================
// 6. CANLI PBR KUMAŞ DEĞİŞTİRİCİ (MeshPhysicalMaterial — Kumas_Ana & Kumas_Kombin)
// ==========================================================================
const pbrTextureLoader = new THREE.TextureLoader();
const pbrBundleCache = new Map();

function getMaxAnisotropy() {
  if (renderer && renderer.capabilities && typeof renderer.capabilities.getMaxAnisotropy === 'function') {
    return Math.min(renderer.capabilities.getMaxAnisotropy(), 4);
  }
  return 4;
}

function configureFabricTexture(tex, isColor, repeatArr) {
  if (!tex) return tex;
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.colorSpace = isColor ? THREE.SRGBColorSpace : THREE.NoColorSpace;
  tex.anisotropy = getMaxAnisotropy();
  if (Array.isArray(repeatArr) && repeatArr.length === 2) {
    tex.repeat.set(repeatArr[0], repeatArr[1]);
  }
  tex.needsUpdate = true;
  return tex;
}

function loadPbrFabricBundle(texPrefix, repeatArr) {
  const repKey = Array.isArray(repeatArr) ? repeatArr.join('x') : '1x1';
  const cacheKey = `${texPrefix}|${repKey}`;
  if (pbrBundleCache.has(cacheKey)) return pbrBundleCache.get(cacheKey);

  const loadTex = (url, isColor) =>
    new Promise((resolve) => {
      pbrTextureLoader.load(
        url,
        (tex) => {
          tex.flipY = false;
          configureFabricTexture(tex, isColor, repeatArr);
          resolve(tex);
        },
        undefined,
        () => resolve(null)
      );
    });

  const promise = Promise.all([
    loadTex(`${texPrefix}_albedo.jpg`, true),
    loadTex(`${texPrefix}_normal.jpg`, false),
    loadTex(`${texPrefix}_roughness.jpg`, false)
  ]).then(([map, normalMap, roughnessMap]) => ({ map, normalMap, roughnessMap }));

  pbrBundleCache.set(cacheKey, promise);
  return promise;
}

function getDefaultSwatchForSlot(slotName) {
  const palette = slotName === 'Kumas_Kombin' ? FABRIC_PALETTES.cushion : FABRIC_PALETTES.main;
  return palette.swatches.find((s) => s.id === palette.defaultId) || palette.swatches[0];
}

function buildPhysicalFabricMaterial(srcMat) {
  const isCushion = srcMat.name === 'Kumas_Kombin';
  const palette = isCushion ? FABRIC_PALETTES.cushion : FABRIC_PALETTES.main;
  const defSw = getDefaultSwatchForSlot(srcMat.name);
  const repeatArr = palette.uvRepeat;

  const map = configureFabricTexture(srcMat.map || null, true, repeatArr);
  const normalMap = configureFabricTexture(srcMat.normalMap || null, false, repeatArr);
  const roughnessMap = configureFabricTexture(srcMat.roughnessMap || null, false, repeatArr);

  const phys = new THREE.MeshPhysicalMaterial({
    name: srcMat.name,
    color: new THREE.Color('#FFFFFF'),
    map,
    normalMap,
    normalScale: new THREE.Vector2(1.4, 1.4),
    roughnessMap,
    roughness: 0.92,
    metalness: 0.0,
    sheen: 0.85,
    sheenRoughness: 0.75,
    sheenColor: new THREE.Color(defSw.sheenHex),
    ior: 1.35,
    specularIntensity: 0.22,
    envMapIntensity: 0.42,
    side: srcMat.side
  });

  phys.userData._origSaved = true;
  phys.userData._origColor = phys.color.clone();
  phys.userData._origMap = map;
  phys.userData._origNormalMap = normalMap;
  phys.userData._origRoughnessMap = roughnessMap;
  phys.userData._origRoughness = 0.92;
  phys.userData._origSheenColor = phys.sheenColor.clone();
  phys.userData._origNormalScale = phys.normalScale.clone();
  return phys;
}

function snapshotRoomFabricDefaults(root) {
  const upgradedMats = new Map();

  root.traverse((obj) => {
    if (!obj.isMesh || !obj.material) return;
    obj.castShadow = false;
    obj.receiveShadow = false;

    const upgradeOne = (mat) => {
      if (!mat || !mat.name) return mat;
      if (mat.name === 'Kumas_Ana' || mat.name === 'Kumas_Kombin') {
        if (!upgradedMats.has(mat)) {
          upgradedMats.set(mat, buildPhysicalFabricMaterial(mat));
        }
        return upgradedMats.get(mat);
      }
      return mat;
    };

    if (Array.isArray(obj.material)) {
      obj.material = obj.material.map(upgradeOne);
    } else {
      obj.material = upgradeOne(obj.material);
    }
  });
}

async function applyFabricColor(groupKey, swatchId) {
  const palette = FABRIC_PALETTES[groupKey];
  if (!palette) return;
  const sw = palette.swatches.find((s) => s.id === swatchId);
  if (!sw) return;

  selectedFabric[groupKey] = sw;
  updateFabricUIState();

  const bundle = sw.texPrefix ? await loadPbrFabricBundle(sw.texPrefix, palette.uvRepeat) : null;
  if (!activeRoomObj || selectedFabric[groupKey] !== sw) return;

  activeRoomObj.traverse((obj) => {
    if (!obj.isMesh || !obj.material) return;
    const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
    mats.forEach((mat) => {
      if (mat && mat.name === palette.slot) {
        if (bundle && bundle.map) {
          mat.map = bundle.map;
          if (bundle.normalMap) {
            mat.normalMap = bundle.normalMap;
            if (mat.normalScale) mat.normalScale.set(1.4, 1.4);
          }
          if (bundle.roughnessMap) {
            mat.roughnessMap = bundle.roughnessMap;
          }
          if (mat.color) mat.color.set('#FFFFFF');
        } else if (mat.color) {
          mat.color.set(sw.hex);
        }
        mat.roughness = 0.92;
        mat.metalness = 0.0;
        mat.envMapIntensity = 0.42;
        if ('sheen' in mat) mat.sheen = 0.85;
        if ('sheenRoughness' in mat) mat.sheenRoughness = 0.75;
        if ('sheenColor' in mat && mat.sheenColor && sw.sheenHex) {
          mat.sheenColor.set(sw.sheenHex);
        }
        mat.needsUpdate = true;
      }
    });
  });
  requestRenderFrames(4);
}

function resetFabricColors() {
  selectedFabric.main = null;
  selectedFabric.cushion = null;

  if (activeRoomObj) {
    activeRoomObj.traverse((obj) => {
      if (!obj.isMesh || !obj.material) return;
      const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
      mats.forEach((mat) => {
        if (mat && mat.userData && mat.userData._origSaved) {
          if (mat.color && mat.userData._origColor) mat.color.copy(mat.userData._origColor);
          mat.map = mat.userData._origMap;
          mat.normalMap = mat.userData._origNormalMap;
          mat.roughnessMap = mat.userData._origRoughnessMap;
          mat.roughness = mat.userData._origRoughness;
          mat.metalness = 0.0;
          if (mat.normalScale && mat.userData._origNormalScale) {
            mat.normalScale.copy(mat.userData._origNormalScale);
          }
          if ('sheen' in mat) mat.sheen = 0.85;
          if ('sheenRoughness' in mat) mat.sheenRoughness = 0.75;
          if (mat.sheenColor && mat.userData._origSheenColor) {
            mat.sheenColor.copy(mat.userData._origSheenColor);
          }
          mat.needsUpdate = true;
        }
      });
    });
  }

  requestRenderFrames(4);
  updateFabricUIState();
}

function updateFabricUIState() {
  if (!overlayEl) return;
  const mainLabel = overlayEl.querySelector('#fs3dMainFabricLabel');
  const cushionLabel = overlayEl.querySelector('#fs3dCushionFabricLabel');
  const detailFabricEl = overlayEl.querySelector('#fs3dDetailFabric');

  const activeMainText = selectedFabric.main
    ? `${selectedFabric.main.name} (${selectedFabric.main.code})`
    : FABRIC_PALETTES.main.defaultName;
  const activeCushionText = selectedFabric.cushion
    ? `${selectedFabric.cushion.name} (${selectedFabric.cushion.code})`
    : FABRIC_PALETTES.cushion.defaultName;

  if (mainLabel) mainLabel.textContent = activeMainText;
  if (cushionLabel) cushionLabel.textContent = activeCushionText;
  if (detailFabricEl) detailFabricEl.textContent = activeMainText;

  overlayEl.querySelectorAll('[data-fabric-group]').forEach((btn) => {
    const gk = btn.getAttribute('data-fabric-group');
    const sid = btn.getAttribute('data-swatch-id');
    const chosen = selectedFabric[gk];
    const defaultId = FABRIC_PALETTES[gk] ? FABRIC_PALETTES[gk].defaultId : null;
    const isActive = chosen ? chosen.id === sid : sid === defaultId;
    btn.classList.toggle('active', Boolean(isActive));
  });
}

// ==========================================================================
// 7. 3D HOTSPOTS & ÜRÜN DETAY KARTI
// ==========================================================================
function clearHotspots() {
  activeHotspots = [];
  if (hotspotsLayerEl) hotspotsLayerEl.innerHTML = '';
  closeDetailCard();
}

function computeHotspotWorldPos(root, hsData) {
  const node = hsData.nodeName ? root.getObjectByName(hsData.nodeName) : null;
  if (node) {
    root.updateMatrixWorld(true);
    const box = new THREE.Box3().setFromObject(node);
    if (!box.isEmpty()) {
      const center = new THREE.Vector3();
      box.getCenter(center);
      return new THREE.Vector3(center.x, box.max.y + (hsData.yOffset || 0.14), center.z);
    }
  }
  return new THREE.Vector3(...hsData.fallbackPos);
}

function buildHotspotsForRoom(room, root) {
  clearHotspots();
  if (!hotspotsLayerEl || !room.hotspots) return;

  room.hotspots.forEach((hsData) => {
    const worldPos = computeHotspotWorldPos(root, hsData);
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'fs3d-hotspot';
    btn.setAttribute('data-hotspot-id', hsData.id);
    btn.setAttribute('aria-label', `${hsData.name} detaylarını gör`);
    btn.innerHTML = `
      <span class="fs3d-hotspot-dot" aria-hidden="true">+</span>
      <span class="fs3d-hotspot-label">${hsData.name}</span>
    `;
    btn.addEventListener('click', (e) => {
      e.stopPropagation();
      selectHotspot(hsData.id);
    });
    hotspotsLayerEl.appendChild(btn);
    activeHotspots.push({ data: hsData, worldPos, el: btn });
  });

  updateHotspotPositions();
}

function updateHotspotPositions() {
  if (!camera || !canvasHostEl || !activeHotspots.length) return;
  const w = canvasHostEl.clientWidth || window.innerWidth;
  const h = canvasHostEl.clientHeight || window.innerHeight;

  activeHotspots.forEach((hs) => {
    _projVec.copy(hs.worldPos).project(camera);
    const behind = _projVec.z > 1 || _projVec.z < -1;
    const x = (_projVec.x * 0.5 + 0.5) * w;
    const y = (-_projVec.y * 0.5 + 0.5) * h;
    const offscreen = x < -24 || x > w + 24 || y < 56 || y > h - 60;

    if (behind || offscreen) {
      hs.el.classList.add('is-hidden');
    } else {
      hs.el.classList.remove('is-hidden');
      hs.el.style.left = `${x.toFixed(1)}px`;
      hs.el.style.top = `${y.toFixed(1)}px`;
    }
  });
}

function selectHotspot(hotspotId) {
  const entry = activeHotspots.find((h) => h.data.id === hotspotId);
  if (!entry || !detailCardEl) return;

  selectedHotspotId = hotspotId;
  activeHotspots.forEach((h) => {
    h.el.classList.toggle('is-active', h.data.id === hotspotId);
  });

  const room = ROOMS[activeRoomKey];
  const d = entry.data;

  detailCardEl.querySelector('#fs3dDetailEyebrow').textContent = room ? room.title : 'İnci Home 3D';
  detailCardEl.querySelector('#fs3dDetailName').textContent = d.name;
  detailCardEl.querySelector('#fs3dDetailDims').textContent = d.dimensions;
  detailCardEl.querySelector('#fs3dDetailSpecs').textContent = d.materials;
  detailCardEl.querySelector('#fs3dDetailPrice').textContent = formatTRY(d.price);
  updateFabricUIState();

  detailCardEl.classList.add('is-open');
}

function closeDetailCard() {
  selectedHotspotId = null;
  if (detailCardEl) detailCardEl.classList.remove('is-open');
  activeHotspots.forEach((h) => h.el.classList.remove('is-active'));
}

function focusHotspot(hotspotId) {
  const entry = activeHotspots.find((h) => h.data.id === hotspotId);
  if (!entry) return;
  const fc = entry.data.focusCamera;
  if (fc) {
    animateCameraTo(fc.pos, fc.target, 700);
  }
}

function addSelectedHotspotToQuote() {
  const entry = activeHotspots.find((h) => h.data.id === selectedHotspotId);
  if (!entry) return;
  const room = ROOMS[activeRoomKey];
  const d = entry.data;
  const chosenMain = selectedFabric.main;
  const fabricCode = chosenMain ? chosenMain.code : 'BK01';
  const fabricHex = chosenMain ? chosenMain.hex : '#E3D9C6';

  if (window.InciUI && typeof window.InciUI.addSelections === 'function') {
    window.InciUI.addSelections([
      {
        product: room ? room.collectionTitle : 'Ekol Koleksiyonu',
        item: d.name,
        fabric: fabricCode,
        fabricHex,
        qty: 1,
        unitPrice: d.price,
        image: d.image
      }
    ]);
    showToast(`${d.name} (${fabricCode}) teklif listenize eklendi.`);
  } else {
    showToast(`${d.name} seçildi.`);
  }
}

// ==========================================================================
// 8. GLB YÜKLEME VE ODA GEÇİŞİ
// ==========================================================================
function loadGlbWithFallback(urls, onProgress) {
  return new Promise((resolve, reject) => {
    let idx = 0;
    const tryNext = () => {
      if (idx >= urls.length) {
        reject(new Error('GLB modeli hiçbir yoldan yüklenemedi: ' + urls.join(', ')));
        return;
      }
      const url = urls[idx++];
      gltfLoader.load(
        url,
        (gltf) => resolve(gltf.scene),
        (evt) => {
          if (evt && evt.lengthComputable && evt.total > 0) {
            onProgress(12 + (evt.loaded / evt.total) * 82);
          }
        },
        () => tryNext()
      );
    };
    tryNext();
  });
}

async function loadRoom(roomKey) {
  const key = resolveRoomKey(roomKey);
  const room = ROOMS[key];
  const mySeq = ++loadSeq;
  activeRoomKey = key;

  overlayEl.querySelectorAll('[data-fs-room]').forEach((tab) => {
    const active = tab.getAttribute('data-fs-room') === key;
    tab.classList.toggle('active', active);
    tab.setAttribute('aria-selected', active ? 'true' : 'false');
  });

  if (cushionGroupEl) cushionGroupEl.classList.toggle('is-hidden', !room.hasCushions);
  if (fabricDividerEl) fabricDividerEl.classList.toggle('is-hidden', !room.hasCushions);

  clearHotspots();
  showPreloader(`${room.title} Yükleniyor`, '3D oda modeli ve bilgi noktaları hazırlanıyor...');

  try {
    let root = roomCache.get(key);
    if (!root) {
      root = await loadGlbWithFallback(room.glbUrls, (pct) => {
        if (mySeq === loadSeq) setPreloader(pct, `${room.title} Yükleniyor`, '3D geometri ve kumaş yüzeyleri yükleniyor...');
      });
      snapshotRoomFabricDefaults(root);
      if (room.autoFrame) {
        const autoCam = computeAutoCameraForModel(root);
        room.defaultCamera = { pos: autoCam.pos, target: autoCam.target };
        room.bounds = {
          minX: -12, maxX: 12, minY: 0.25, maxY: 12, minZ: -12, maxZ: 12,
          minDistance: autoCam.minDistance,
          maxDistance: autoCam.maxDistance,
          minPolarAngle: 0.18,
          maxPolarAngle: Math.PI / 2 - 0.03
        };
      }
      roomCache.set(key, root);
    }

    if (mySeq !== loadSeq) return;

    if (activeRoomObj && activeRoomObj.parent === scene) {
      scene.remove(activeRoomObj);
    }

    activeRoomObj = root;
    scene.add(activeRoomObj);

    // Kumaş seçimlerini yeni odaya uygula veya temizle
    if (selectedFabric.main) {
      applyFabricColor('main', selectedFabric.main.id);
    }
    if (room.hasCushions && selectedFabric.cushion) {
      applyFabricColor('cushion', selectedFabric.cushion.id);
    }
    updateFabricUIState();

    applyRoomCameraLimits(room);
    animateCameraTo(room.defaultCamera.pos, room.defaultCamera.target, 0);
    buildHotspotsForRoom(room, activeRoomObj);
    handleResize();
    requestRenderFrames(4);
    hidePreloader();
  } catch (err) {
    console.error('[İnci Home 3D] Model yükleme hatası:', err);
    setPreloader(0, `${room.title} Yüklenemedi`, 'Model dosyası bulunamadı veya bağlantı kesildi.');
  }
}

// ==========================================================================
// 9. RENDER DÖNGÜSÜ VE AÇ / KAPAT YAŞAM DÖNGÜSÜ (İhtiyaç Anında Çizim)
// ==========================================================================
function renderLoop(now) {
  rafId = null;
  if (!isOpen) return;

  if (camAnim) {
    const t = Math.min(1, (now - camAnim.startTime) / camAnim.duration);
    const ease = 1 - Math.pow(1 - t, 3);
    camera.position.lerpVectors(camAnim.startPos, camAnim.endPos, ease);
    controls.target.lerpVectors(camAnim.startTarget, camAnim.endTarget, ease);
    if (t >= 1) camAnim = null;
  }

  if (isOrbitDragging || renderFramesLeft > 0 || camAnim) {
    if (isOrbitDragging || renderFramesLeft > 0) {
      controls.update();
    }
    clampCameraInsideRoom();
    renderer.render(scene, camera);
    updateHotspotPositions();
    if (renderFramesLeft > 0) renderFramesLeft--;
  }

  if (isOpen && (isOrbitDragging || camAnim || renderFramesLeft > 0)) {
    rafId = requestAnimationFrame(renderLoop);
  }
}

function open(roomKey = 'oturma', options = {}) {
  buildOverlayDOM();
  ensureThreeEngine();

  isOpen = true;
  document.body.classList.add('fs3d-open');
  overlayEl.classList.add('is-open');

  if (options && options.notice) {
    showNotice(options.notice);
  } else {
    hideNotice();
  }

  handleResize();
  requestRenderFrames(2);

  return loadRoom(roomKey);
}

function close() {
  if (!isOpen) return;
  const exitHref = overlayEl && overlayEl.dataset.exitHref;
  if (exitHref) {
    window.location.href = exitHref;
    return;
  }
  isOpen = false;
  closeDetailCard();
  document.body.classList.remove('fs3d-open');
  if (overlayEl) overlayEl.classList.remove('is-open');
  if (rafId) {
    cancelAnimationFrame(rafId);
    rafId = null;
  }
}

// ==========================================================================
// 10. OTOMATİK BUTON BAĞLAMA (data-open-3d) & SAYFA AÇILIŞ MODU
// ==========================================================================
function bindTriggers() {
  document.addEventListener('click', (e) => {
    const trigger = e.target.closest('[data-open-3d]');
    if (!trigger) return;
    e.preventDefault();
    const roomKey = trigger.getAttribute('data-open-3d') || 'oturma';
    const notice = trigger.getAttribute('data-open-3d-notice') || '';
    open(roomKey, notice ? { notice } : {});
  });

  // Standalone ekol-3d.html otomatik tam ekran modu
  if (document.body.getAttribute('data-auto-fullscreen-3d') === 'true') {
    const params = new URLSearchParams(window.location.search);
    const paramRoom = params.get('model') || params.get('oda') || 'oturma';
    const initialRoom = resolveRoomKey(paramRoom);
    buildOverlayDOM();
    overlayEl.dataset.exitHref = document.body.getAttribute('data-exit-href') || 'anasayfa.html';
    open(initialRoom);
  }
}

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', bindTriggers);
} else {
  bindTriggers();
}

window.InciFullscreen3D = {
  open,
  close,
  loadRoom,
  selectHotspot,
  closeDetailCard,
  focusHotspot,
  applyFabricColor,
  resetFabricColors,
  getState: () => ({
    isOpen,
    activeRoomKey,
    selectedHotspotId,
    exposure: renderer ? renderer.toneMappingExposure : null,
    hotspotIds: activeHotspots.map((h) => h.data.id),
    hotspotNames: activeHotspots.map((h) => h.data.name),
    cameraPos: camera ? camera.position.toArray().map((n) => Number(n.toFixed(2))) : null,
    targetPos: controls ? controls.target.toArray().map((n) => Number(n.toFixed(2))) : null,
    bounds: ROOMS[activeRoomKey] ? ROOMS[activeRoomKey].bounds : null,
    selectedFabric: {
      main: selectedFabric.main ? selectedFabric.main.name : FABRIC_PALETTES.main.defaultName,
      cushion: selectedFabric.cushion ? selectedFabric.cushion.name : FABRIC_PALETTES.cushion.defaultName
    }
  }),
  inspectMaterials: () => {
    const out = {};
    if (!activeRoomObj) return out;
    activeRoomObj.traverse((obj) => {
      if (!obj.isMesh || !obj.material) return;
      const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
      mats.forEach((m) => {
        if (!m || (m.name !== 'Kumas_Ana' && m.name !== 'Kumas_Kombin') || out[m.name]) return;
        out[m.name] = {
          type: m.type,
          roughness: m.roughness,
          metalness: m.metalness,
          sheen: m.sheen,
          sheenRoughness: m.sheenRoughness,
          sheenColor: m.sheenColor ? '#' + m.sheenColor.getHexString() : null,
          normalScale: m.normalScale ? [m.normalScale.x, m.normalScale.y] : null,
          mapColorSpace: m.map ? m.map.colorSpace : null,
          mapRepeat: m.map ? [m.map.repeat.x, m.map.repeat.y] : null,
          normalColorSpace: m.normalMap ? m.normalMap.colorSpace : null,
          roughnessColorSpace: m.roughnessMap ? m.roughnessMap.colorSpace : null
        };
      });
    });
    return out;
  }
};
