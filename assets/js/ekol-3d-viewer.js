/* ==========================================================================
   İNCİ HOME — 3D SHOWROOM, MODÜLER ODA SAHNESİ & CANLI PBR KONFİGÜRATÖRÜ
   - Mevcut hazır GLB odaları (Ekol Oturma, Ekol Yemek, Velar Oturma)
   - Velar Oturma Odası için tamamlanmış 360° mimari kabuk + aydınlatma
   - public/models/koleksiyonlar/katalog_haritasi.json üzerinden dinamik
     koleksiyon + oda (salon, kose-salon, yemek, yatak) yükleme
   - İç mimar koordinatlarıyla modüler .glb mobilya yerleşimi
   - 3D sahneden tıklayarak mobilya seçimi + canlı PBR (albedo/normal/roughness)
     kumaş dokusu ve renk değiştirme
   ========================================================================== */

import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { buildArchitecturalRoomShell } from './room-architecture.js';

const CATALOG_URL = 'public/models/koleksiyonlar/katalog_haritasi.json';

// ==========================================================================
// 1. YEDEK (FALLBACK) KATALOG VE HIZLI RENK PALETLERİ
// ==========================================================================
const FALLBACK_CATALOG = {
  'mevcut-odalar': [
    {
      id: 'ekol-oturma',
      legacy_param: 'oturma',
      ad: 'Ekol Oturma Odası',
      alt_baslik: '3+3+1+1 Salon Kurgusu · 360° Hazır Mimari Sahne',
      koleksiyon: 'ekol',
      oda_tipi: 'salon',
      glb_url: 'public/models/ekol/ekol_oturma_odasi.glb',
      mimari_hazir: true,
      has_cushions: true,
      materyal_slotlari: {
        ana_kumas: ['Kumas_Ana'],
        kombin_kumas: ['Kumas_Kombin'],
        ahsap_metal: ['Ahsap_Baza', 'Sehpa_Ahsap', 'Sehpa_Tabla', 'Ayak_Materyal']
      },
      secilebilir_mobilyalar: [
        { node: 'Ekol_Uclu_Koltuk_1', ad: "Ekol 3'lü Kanepe (Ana)", tur: 'uclu_kanepe' },
        { node: 'Ekol_Uclu_Koltuk_2', ad: "Ekol 3'lü Kanepe (Yan)", tur: 'uclu_kanepe' },
        { node: 'Ekol_Berjer_1', ad: 'Ekol Berjer 1', tur: 'berjer' },
        { node: 'Ekol_Berjer_2', ad: 'Ekol Berjer 2', tur: 'berjer' },
        { node: 'Ekol_Orta_Sehpa', ad: 'Ekol Orta Sehpa', tur: 'orta_sehpa' },
        { node: 'Ekol_Zigon_Takimi', ad: 'Ekol Zigon Takımı', tur: 'zigon_sehpa' }
      ],
      kamera_sinirlari: { minX: -2.72, maxX: 2.72, minY: 0.38, maxY: 2.72, minZ: -2.50, maxZ: 2.50 },
      kamera_on_ayarlari: [
        { id: 'genel', label: 'Genel Salon', pos: [1.95, 1.48, 2.25], target: [0.0, 0.70, 0.0] },
        { id: 'kanepe', label: "3'lü Kanepe", pos: [0.95, 1.18, 0.85], target: [-0.75, 0.62, -1.25] },
        { id: 'berjer', label: 'Berjer & Sehpa', pos: [-0.90, 1.22, 1.65], target: [0.85, 0.56, -0.10] }
      ]
    },
    {
      id: 'ekol-yemek',
      legacy_param: 'yemek',
      ad: 'Ekol Yemek Odası',
      alt_baslik: 'Masa, 6 Sandalye, Konsol & Ayna · 360° Hazır Mimari Sahne',
      koleksiyon: 'ekol',
      oda_tipi: 'yemek',
      glb_url: 'public/models/ekol/ekol_yemek_odasi.glb',
      mimari_hazir: true,
      has_cushions: false,
      materyal_slotlari: {
        ana_kumas: ['Kumas_Ana'],
        kombin_kumas: [],
        ahsap_metal: ['Ahsap_Baza', 'Masa_Tabla', 'Ayak_Materyal']
      },
      secilebilir_mobilyalar: [
        { node: 'Ekol_Yemek_Masasi', ad: 'Ekol Yemek Masası', tur: 'yemek_masasi' },
        { node: 'Ekol_Yemek_Sandalyesi_1', ad: 'Ekol Yemek Sandalyesi', tur: 'sandalye' },
        { node: 'Ekol_Konsol', ad: 'Ekol Konsol', tur: 'konsol' }
      ],
      kamera_sinirlari: { minX: -2.72, maxX: 2.72, minY: 0.38, maxY: 2.72, minZ: -2.50, maxZ: 2.50 },
      kamera_on_ayarlari: [
        { id: 'genel', label: 'Genel Yemek Odası', pos: [1.95, 1.50, 2.25], target: [0.0, 0.70, 0.0] },
        { id: 'masa', label: 'Masa & Sandalyeler', pos: [-1.72, 1.32, 1.55], target: [0.0, 0.68, 0.15] },
        { id: 'konsol', label: 'Konsol & Ayna', pos: [0.85, 1.32, 0.35], target: [0.0, 1.00, -2.30] }
      ]
    },
    {
      id: 'velar-oturma',
      legacy_param: 'velar',
      ad: 'Velar Oturma Odası',
      alt_baslik: '3+3+1+1 Takım, TV Ünitesi, Konsol & Gümüşlük · Tamamlanmış Mimari Kabuk',
      koleksiyon: 'velar',
      oda_tipi: 'salon',
      glb_url: 'public/models/velar/velar_oturma_odasi.glb',
      mimari_hazir: false,
      has_cushions: true,
      mimari: {
        width: 6.80, depth: 5.70, height: 3.20, center: [0.20, 0, 0.25],
        wallColor: '#F3EFE8', accentWallColor: '#E7E0D5', floorStyle: 'warm-oak',
        rug: { width: 3.90, depth: 3.10, x: 0.05, z: 0.05, color: '#E6DFD3' },
        windowWall: 'back', tvWall: 'front', consoleWall: 'right',
        includeCoffeeTable: true, coffeeTablePos: [-0.05, 0, 0.15]
      },
      materyal_slotlari: {
        ana_kumas: ['Kumas_Ana'],
        kombin_kumas: ['Kumas_Kombin'],
        ahsap_metal: ['Ahsap_Baza', 'Krem_Lake', 'Metal_Koyu']
      },
      secilebilir_mobilyalar: [
        { node: 'Velar_Kanepe', ad: "Velar 3'lü Kanepe (Ana)", tur: 'uclu_kanepe' },
        { node: 'Velar_Kanepe_2', ad: "Velar 3'lü Kanepe (Yan)", tur: 'uclu_kanepe' },
        { node: 'Velar_Berjer', ad: 'Velar Berjer 1', tur: 'berjer' },
        { node: 'Velar_Berjer_2', ad: 'Velar Berjer 2', tur: 'berjer' },
        { node: 'Velar_TV_Sehpasi', ad: 'Velar TV Ünitesi', tur: 'tv_unitesi' },
        { node: 'Velar_Konsol', ad: 'Velar Konsol & Ayna', tur: 'konsol' },
        { node: 'Velar_Gumusluk', ad: 'Velar Gümüşlük Vitrin', tur: 'gumusluk' }
      ],
      kamera_sinirlari: { minX: -2.75, maxX: 3.10, minY: 0.42, maxY: 2.75, minZ: -2.18, maxZ: 2.65 },
      kamera_on_ayarlari: [
        { id: 'genel', label: 'Genel Salon', pos: [2.20, 1.55, 2.25], target: [0.10, 0.65, 0.10] },
        { id: 'kanepe', label: 'Velar Kanepeler', pos: [1.55, 1.25, 1.15], target: [-0.65, 0.55, -0.75] },
        { id: 'berjer', label: 'Berjer Köşesi', pos: [-1.25, 1.22, -0.85], target: [1.20, 0.55, 0.55] },
        { id: 'konsol', label: 'Konsol & Gümüşlük', pos: [0.40, 1.32, 0.45], target: [3.20, 0.95, 0.30] },
        { id: 'tv', label: 'TV Ünitesi', pos: [0.25, 1.25, 0.10], target: [-0.35, 0.55, 2.75] }
      ]
    }
  ],
  oda_tipleri: {},
  ortak_pbr_kumaslar: [],
  koleksiyonlar: {}
};

const COLOR_GROUPS = {
  mainFabric: {
    slots: ['Kumas_Ana'],
    swatches: [
      { id: 'kirik-beyaz', name: 'Kırık Beyaz', hex: '#F2EFE9', roughness: 0.88, metalness: 0.0 },
      { id: 'tas-beji', name: 'Taş Beji', hex: '#D8CFC2', roughness: 0.88, metalness: 0.0 },
      { id: 'vizon', name: 'Vizon', hex: '#A89888', roughness: 0.88, metalness: 0.0 },
      { id: 'antrasit', name: 'Antrasit', hex: '#43464B', roughness: 0.90, metalness: 0.0 },
      { id: 'adacayi', name: 'Adaçayı Yeşili', hex: '#8C9A8E', roughness: 0.88, metalness: 0.0 }
    ]
  },
  cushionFabric: {
    slots: ['Kumas_Kombin'],
    swatches: [
      { id: 'krem', name: 'Krem', hex: '#EAE4D7', roughness: 0.88, metalness: 0.0 },
      { id: 'tarcin', name: 'Tarçın / Kiremit', hex: '#B86B4B', roughness: 0.88, metalness: 0.0 },
      { id: 'koyu-kahve', name: 'Koyu Kahve', hex: '#5C4638', roughness: 0.90, metalness: 0.0 },
      { id: 'acik-gri', name: 'Açık Gri', hex: '#B5B7BA', roughness: 0.88, metalness: 0.0 }
    ]
  },
  woodBronze: {
    slots: ['Ahsap_Baza', 'Masa_Tabla', 'Sehpa_Tabla', 'Sehpa_Ahsap', 'Ayak_Materyal', 'Krem_Lake', 'Metal_Koyu'],
    swatches: [
      { id: 'antik-bronz', name: 'Antik Bronz', hex: '#7A6248', roughness: 0.36, metalness: 0.52 },
      { id: 'ceviz', name: 'Ceviz', hex: '#5A3E2B', roughness: 0.56, metalness: 0.08 },
      { id: 'siyah-metal', name: 'Siyah Metal', hex: '#262626', roughness: 0.34, metalness: 0.60 },
      { id: 'acik-mese', name: 'Açık Meşe', hex: '#C2A37E', roughness: 0.58, metalness: 0.05 }
    ]
  }
};

// ==========================================================================
// 2. DOM REFERANSLARI VE DURUM
// ==========================================================================
const canvasWrap = document.getElementById('stageCanvasWrap');
const preloaderEl = document.getElementById('viewerPreloader');
const preloaderTitleEl = document.getElementById('preloaderRoomTitle');
const preloaderFillEl = document.getElementById('preloaderFill');
const preloaderPercentEl = document.getElementById('preloaderPercent');
const preloaderSubEl = document.getElementById('preloaderSub');
const stageRoomBadgeEl = document.getElementById('stageRoomBadge');
const stageEmptyNoticeEl = document.getElementById('stageEmptyNotice');
const stageEmptyNoticeTextEl = document.getElementById('stageEmptyNoticeText');
const presetsBarEl = document.getElementById('cameraPresetsBar');
const cushionGroupEl = document.getElementById('cushionConfigGroup');
const resetColorsBtn = document.getElementById('resetColorsBtn');
const collectionSelectorBarEl = document.getElementById('collectionSelectorBar');
const roomTypeSelectorBarEl = document.getElementById('roomTypeSelectorBar');
const furnitureChipsGridEl = document.getElementById('furnitureChipsGrid');
const selectedFurnitureLabelEl = document.getElementById('selectedFurnitureLabel');
const pbrSwatchesGridEl = document.getElementById('pbrSwatchesGrid');
const pbrSlotToggleEl = document.getElementById('pbrSlotToggle');
const viewerMainTitleEl = document.getElementById('viewerMainTitle');
const viewerMainSubtitleEl = document.getElementById('viewerMainSubtitle');
const configProductLinkEl = document.getElementById('configProductLink');
const configWhatsappLinkEl = document.getElementById('configWhatsappLink');

let catalogData = FALLBACK_CATALOG;
const sceneCache = {};
const pbrBundleCache = new Map();

let activeSceneKey = 'mevcut:ekol-oturma';
let activeCollectionSlug = 'ekol';
let activeRoomType = 'salon';
let activeRoomConfig = null;
let activeRoomObject = null;
let activeFurnitureItems = []; // [{ id, ad, tur, object, kumaslar, isModular }]
let selectedFurnitureId = 'all';
let activePbrSlot = 'Kumas_Ana';
let activePbrFabricId = null;
let loadRequestId = 0;

const selectedColors = {
  mainFabric: null,
  cushionFabric: null,
  woodBronze: null
};

let camAnim = null;
let highlightAnim = null;

// ==========================================================================
// 3. THREE.JS SAHNE, AYDINLATMA VE KAMERA KURULUMU
// ==========================================================================
const scene = new THREE.Scene();
scene.background = new THREE.Color('#EFECE5');

const camera = new THREE.PerspectiveCamera(
  46,
  Math.max(1, canvasWrap.clientWidth) / Math.max(1, canvasWrap.clientHeight),
  0.08,
  45
);
camera.position.set(1.95, 1.48, 2.25);

const renderer = new THREE.WebGLRenderer({
  antialias: true,
  powerPreference: 'high-performance'
});
renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
renderer.setSize(canvasWrap.clientWidth, canvasWrap.clientHeight);
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 0.95;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
canvasWrap.appendChild(renderer.domElement);

// Dengeli iç mekan aydınlatması: kumaş kıvrımlarındaki bukle kabartmasını gösteren yan/üst yönlü ışık
const pmremGenerator = new THREE.PMREMGenerator(renderer);
const roomEnv = new RoomEnvironment();
scene.environment = pmremGenerator.fromScene(roomEnv, 0.04).texture;
scene.environmentIntensity = 0.78;
roomEnv.dispose();
pmremGenerator.dispose();

const hemiLight = new THREE.HemisphereLight(0xFFFBF2, 0xC6B7A4, 0.42);
hemiLight.position.set(0, 3.05, 0);
scene.add(hemiLight);

const windowKeyLight = new THREE.DirectionalLight(0xFFF6E8, 1.58);
windowKeyLight.position.set(2.45, 2.48, 1.38);
windowKeyLight.target.position.set(-0.25, 0.60, -0.35);
windowKeyLight.castShadow = true;
windowKeyLight.shadow.mapSize.set(2048, 2048);
windowKeyLight.shadow.camera.near = 0.35;
windowKeyLight.shadow.camera.far = 11;
windowKeyLight.shadow.camera.left = -3.8;
windowKeyLight.shadow.camera.right = 3.8;
windowKeyLight.shadow.camera.top = 3.8;
windowKeyLight.shadow.camera.bottom = -3.8;
windowKeyLight.shadow.bias = -0.0004;
windowKeyLight.shadow.normalBias = 0.025;
windowKeyLight.shadow.radius = 3;
scene.add(windowKeyLight);
scene.add(windowKeyLight.target);

const fillLight = new THREE.DirectionalLight(0xF5F1EA, 0.42);
fillLight.position.set(-2.35, 2.18, 1.15);
fillLight.target.position.set(0.10, 0.62, -0.20);
scene.add(fillLight);
scene.add(fillLight.target);

const ceilingPointLight = new THREE.PointLight(0xFFEED6, 0.46, 8.5, 1.55);
ceilingPointLight.position.set(0, 2.76, -0.15);
scene.add(ceilingPointLight);

// OrbitControls — 4 duvar ve tavan içinde sıkı kilitli kamera kontrolü
const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.dampingFactor = 0.065;
controls.enablePan = false;
controls.rotateSpeed = 0.68;
controls.zoomSpeed = 0.75;
controls.minDistance = 1.25;
controls.maxDistance = 4.1;
controls.minPolarAngle = 0.25;
controls.maxPolarAngle = Math.PI / 2 - 0.04;
controls.target.set(0, 0.70, 0);
controls.update();

controls.addEventListener('start', () => {
  camAnim = null;
});

// DRACOLoader + GLTFLoader + TextureLoader
const dracoLoader = new DRACOLoader();
dracoLoader.setDecoderPath('https://cdn.jsdelivr.net/npm/three@0.160.0/examples/jsm/libs/draco/gltf/');
dracoLoader.setDecoderConfig({ type: 'js' });
dracoLoader.preload();

const gltfLoader = new GLTFLoader();
gltfLoader.setDRACOLoader(dracoLoader);

const textureLoader = new THREE.TextureLoader();
const raycaster = new THREE.Raycaster();
const pointerNdc = new THREE.Vector2();

// ==========================================================================
// 4. PRELOADER VE KAMERA YARDIMCILARI
// ==========================================================================
function setPreloaderProgress(percent, roomTitle, subText) {
  const clamped = Math.max(0, Math.min(100, Math.round(percent)));
  if (preloaderTitleEl && roomTitle) preloaderTitleEl.textContent = roomTitle + ' Yükleniyor';
  if (preloaderFillEl) preloaderFillEl.style.width = clamped + '%';
  if (preloaderPercentEl) preloaderPercentEl.textContent = clamped + '%';
  if (preloaderSubEl && subText) preloaderSubEl.textContent = subText;
}

function showPreloader(roomTitle, subText) {
  setPreloaderProgress(6, roomTitle, subText || '3D oda sahnesi ve PBR dokular hazırlanıyor...');
  if (preloaderEl) preloaderEl.classList.remove('is-hidden');
}

function hidePreloader() {
  setPreloaderProgress(100, null, 'Sahne hazır');
  setTimeout(() => {
    if (preloaderEl) preloaderEl.classList.add('is-hidden');
  }, 220);
}

function clampCameraInsideRoom() {
  if (!activeRoomConfig || !activeRoomConfig.bounds) return;
  const b = activeRoomConfig.bounds;
  camera.position.x = THREE.MathUtils.clamp(camera.position.x, b.minX, b.maxX);
  camera.position.y = THREE.MathUtils.clamp(camera.position.y, b.minY, b.maxY);
  camera.position.z = THREE.MathUtils.clamp(camera.position.z, b.minZ, b.maxZ);
}

function setCameraPreset(presetId, instant = false) {
  if (!activeRoomConfig || !activeRoomConfig.presets || !activeRoomConfig.presets.length) return;
  const preset = activeRoomConfig.presets.find((p) => p.id === presetId) || activeRoomConfig.presets[0];

  presetsBarEl.querySelectorAll('.camera-preset-btn').forEach((btn) => {
    btn.classList.toggle('active', btn.dataset.preset === preset.id);
  });

  const endPos = new THREE.Vector3(...preset.pos);
  const endTarget = new THREE.Vector3(...preset.target);

  if (instant) {
    camAnim = null;
    camera.position.copy(endPos);
    controls.target.copy(endTarget);
    clampCameraInsideRoom();
    controls.update();
    return;
  }

  camAnim = {
    startPos: camera.position.clone(),
    startTarget: controls.target.clone(),
    endPos,
    endTarget,
    startTime: performance.now(),
    duration: 680
  };
}

function renderPresetButtons(presets) {
  if (!presetsBarEl || !presets) return;
  presetsBarEl.innerHTML = presets
    .map(
      (p, idx) =>
        `<button type="button" class="camera-preset-btn ${idx === 0 ? 'active' : ''}" data-preset="${p.id}">${p.label}</button>`
    )
    .join('');

  presetsBarEl.querySelectorAll('.camera-preset-btn').forEach((btn) => {
    btn.addEventListener('click', () => setCameraPreset(btn.dataset.preset, false));
  });
}

// ==========================================================================
// 5. PBR DOKU MOTORU (GERÇEK 1024x1024 HARİTALAR + OTOMATİK SOBEL YEDEK)
// ==========================================================================
function ensureBoxUVs(geometry) {
  if (geometry.attributes.uv) return;
  const pos = geometry.attributes.position;
  if (!pos) return;
  if (!geometry.attributes.normal) geometry.computeVertexNormals();
  const norm = geometry.attributes.normal;
  const uvs = new Float32Array(pos.count * 2);
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i), y = pos.getY(i), z = pos.getZ(i);
    const nx = Math.abs(norm.getX(i)), ny = Math.abs(norm.getY(i)), nz = Math.abs(norm.getZ(i));
    if (ny >= nx && ny >= nz) {
      uvs[i * 2] = x * 1.2;
      uvs[i * 2 + 1] = z * 1.2;
    } else if (nx >= nz) {
      uvs[i * 2] = z * 1.2;
      uvs[i * 2 + 1] = y * 1.2;
    } else {
      uvs[i * 2] = x * 1.2;
      uvs[i * 2 + 1] = y * 1.2;
    }
  }
  geometry.setAttribute('uv', new THREE.BufferAttribute(uvs, 2));
}

function deriveNormalAndRoughnessFromImage(image, repeat) {
  // Tek albedo fotoğrafı olan katalog kumaşları için gerçek zamanlı Sobel Normal + Roughness üretir
  const size = 256;
  const srcCanvas = document.createElement('canvas');
  srcCanvas.width = size;
  srcCanvas.height = size;
  const sctx = srcCanvas.getContext('2d', { willReadFrequently: true });
  sctx.drawImage(image, 0, 0, size, size);
  const srcData = sctx.getImageData(0, 0, size, size).data;

  const gray = new Float32Array(size * size);
  for (let i = 0; i < size * size; i++) {
    gray[i] = (0.299 * srcData[i * 4] + 0.587 * srcData[i * 4 + 1] + 0.114 * srcData[i * 4 + 2]) / 255;
  }

  const normCanvas = document.createElement('canvas');
  normCanvas.width = size;
  normCanvas.height = size;
  const nctx = normCanvas.getContext('2d');
  const normImg = nctx.createImageData(size, size);

  const roughCanvas = document.createElement('canvas');
  roughCanvas.width = size;
  roughCanvas.height = size;
  const rctx = roughCanvas.getContext('2d');
  const roughImg = rctx.createImageData(size, size);

  const strength = 2.4;
  for (let y = 0; y < size; y++) {
    const ym = (y - 1 + size) % size;
    const yp = (y + 1) % size;
    for (let x = 0; x < size; x++) {
      const xm = (x - 1 + size) % size;
      const xp = (x + 1) % size;

      const tl = gray[ym * size + xm], tc = gray[ym * size + x], tr = gray[ym * size + xp];
      const ml = gray[y * size + xm],  mc = gray[y * size + x],  mr = gray[y * size + xp];
      const bl = gray[yp * size + xm], bc = gray[yp * size + x], br = gray[yp * size + xp];

      const gx = -tl + tr - 2 * ml + 2 * mr - bl + br;
      const gy = -tl - 2 * tc - tr + bl + 2 * bc + br;
      let nx = -gx * strength;
      let ny = gy * strength;
      let nz = 1.0;
      const invLen = 1 / Math.sqrt(nx * nx + ny * ny + nz * nz);
      nx *= invLen; ny *= invLen; nz *= invLen;

      const idx = (y * size + x) * 4;
      normImg.data[idx] = Math.round((nx * 0.5 + 0.5) * 255);
      normImg.data[idx + 1] = Math.round((ny * 0.5 + 0.5) * 255);
      normImg.data[idx + 2] = Math.round((nz * 0.5 + 0.5) * 255);
      normImg.data[idx + 3] = 255;

      // Dokuma matlık aralığı: 0.76 - 0.94
      const localAvg = (tl + tc + tr + ml + mc + mr + bl + bc + br) / 9;
      const weave = THREE.MathUtils.clamp(0.5 + (mc - localAvg) * 3.0, 0, 1);
      const rVal = Math.round((0.76 + (1 - weave) * 0.18) * 255);
      roughImg.data[idx] = rVal;
      roughImg.data[idx + 1] = rVal;
      roughImg.data[idx + 2] = rVal;
      roughImg.data[idx + 3] = 255;
    }
  }

  nctx.putImageData(normImg, 0, 0);
  rctx.putImageData(roughImg, 0, 0);

  const normalTex = new THREE.CanvasTexture(normCanvas);
  normalTex.wrapS = THREE.RepeatWrapping;
  normalTex.wrapT = THREE.RepeatWrapping;
  normalTex.repeat.set(repeat[0], repeat[1]);

  const roughTex = new THREE.CanvasTexture(roughCanvas);
  roughTex.wrapS = THREE.RepeatWrapping;
  roughTex.wrapT = THREE.RepeatWrapping;
  roughTex.repeat.set(repeat[0], repeat[1]);

  return { normalMap: normalTex, roughnessMap: roughTex };
}

function loadTextureAsync(url, isSRGB, repeat) {
  return new Promise((resolve, reject) => {
    textureLoader.load(
      url,
      (tex) => {
        tex.colorSpace = isSRGB ? THREE.SRGBColorSpace : THREE.NoColorSpace;
        tex.wrapS = THREE.RepeatWrapping;
        tex.wrapT = THREE.RepeatWrapping;
        tex.flipY = false;
        tex.repeat.set(repeat[0], repeat[1]);
        tex.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy());
        tex.needsUpdate = true;
        resolve(tex);
      },
      undefined,
      (err) => reject(err)
    );
  });
}

async function loadPbrFabricBundle(fabricDef) {
  const cacheKey = `${fabricDef.albedo}|${fabricDef.normal || ''}|${fabricDef.roughness || ''}`;
  if (pbrBundleCache.has(cacheKey)) {
    return pbrBundleCache.get(cacheKey);
  }

  const repeat = Array.isArray(fabricDef.uv_repeat) ? fabricDef.uv_repeat : [4, 4];
  const map = await loadTextureAsync(fabricDef.albedo, true, repeat);

  let normalMap = null;
  let roughnessMap = null;

  if (fabricDef.normal && fabricDef.roughness) {
    [normalMap, roughnessMap] = await Promise.all([
      loadTextureAsync(fabricDef.normal, false, repeat).catch(() => null),
      loadTextureAsync(fabricDef.roughness, false, repeat).catch(() => null)
    ]);
  }

  if ((!normalMap || !roughnessMap) && map.image) {
    try {
      const derived = deriveNormalAndRoughnessFromImage(map.image, repeat);
      if (!normalMap) normalMap = derived.normalMap;
      if (!roughnessMap) roughnessMap = derived.roughnessMap;
    } catch (e) {
      // Cross-origin veya canvas kısıtı varsa yalnızca albedo ile devam et
    }
  }

  const bundle = { map, normalMap, roughnessMap };
  pbrBundleCache.set(cacheKey, bundle);
  return bundle;
}

// ==========================================================================
// 6. MATERYAL YEDEKLEME, KLONLAMA, SEÇİLİ MOBİLYA & CANLI PBR UYGULAMA
// ==========================================================================
function matchesSlot(matName, targetSlots) {
  if (!matName || !targetSlots || !targetSlots.length) return false;
  return targetSlots.some((slot) => matName === slot || matName.startsWith(slot + '.'));
}

function captureOriginalState(root) {
  const meshOriginals = new Map();
  const matOriginals = new Map();
  const upgradedFabricMats = new Map();

  root.traverse((obj) => {
    if (!obj.isMesh || !obj.material) return;
    obj.castShadow = true;
    obj.receiveShadow = true;
    if (obj.geometry) ensureBoxUVs(obj.geometry);

    const upgradeFabric = (m) => {
      if (!m || !m.name) return m;
      if (m.name === 'Kumas_Ana' || m.name === 'Kumas_Kombin') {
        if (!upgradedFabricMats.has(m)) {
          const rep = m.name === 'Kumas_Kombin' ? [1.45, 1.45] : [1.85, 1.85];
          const cfgTex = (t, isSrgb) => {
            if (!t) return null;
            t.wrapS = THREE.RepeatWrapping;
            t.wrapT = THREE.RepeatWrapping;
            t.colorSpace = isSrgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
            t.repeat.set(rep[0], rep[1]);
            t.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy());
            t.needsUpdate = true;
            return t;
          };
          const phys = new THREE.MeshPhysicalMaterial({
            name: m.name,
            color: new THREE.Color('#FFFFFF'),
            map: cfgTex(m.map || null, true),
            normalMap: cfgTex(m.normalMap || null, false),
            normalScale: new THREE.Vector2(1.4, 1.4),
            roughnessMap: cfgTex(m.roughnessMap || null, false),
            roughness: 0.92,
            metalness: 0.0,
            sheen: 0.85,
            sheenRoughness: 0.75,
            sheenColor: new THREE.Color(m.name === 'Kumas_Kombin' ? '#EAD8C4' : '#F5EFE2'),
            ior: 1.35,
            specularIntensity: 0.22,
            envMapIntensity: 0.45,
            side: m.side
          });
          upgradedFabricMats.set(m, phys);
        }
        return upgradedFabricMats.get(m);
      }
      return m;
    };

    if (Array.isArray(obj.material)) {
      obj.material = obj.material.map(upgradeFabric);
    } else {
      obj.material = upgradeFabric(obj.material);
    }

    const origMatRef = Array.isArray(obj.material) ? [...obj.material] : obj.material;
    meshOriginals.set(obj, origMatRef);

    const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
    mats.forEach((m) => {
      if (m && !matOriginals.has(m)) {
        matOriginals.set(m, {
          color: m.color ? m.color.clone() : null,
          map: m.map || null,
          normalMap: m.normalMap || null,
          roughnessMap: m.roughnessMap || null,
          roughness: typeof m.roughness === 'number' ? m.roughness : null,
          metalness: typeof m.metalness === 'number' ? m.metalness : null,
          normalScale: m.normalScale ? m.normalScale.clone() : null
        });
      }
    });
  });

  root.userData.meshOriginals = meshOriginals;
  root.userData.matOriginals = matOriginals;
}

function getTargetScopeMeshes() {
  if (!activeRoomObject) return [];
  const meshes = [];

  if (selectedFurnitureId && selectedFurnitureId !== 'all') {
    const item = activeFurnitureItems.find((f) => f.id === selectedFurnitureId);
    if (item && item.object) {
      item.object.traverse((o) => {
        if (o.isMesh && o.material) meshes.push(o);
      });
      return meshes;
    }
  }

  activeRoomObject.traverse((o) => {
    if (o.isMesh && o.material && !isInsideArchitecture(o)) {
      meshes.push(o);
    }
  });
  return meshes;
}

function isInsideArchitecture(obj) {
  let cur = obj;
  while (cur) {
    if (cur.userData && cur.userData.isArchitecture) return true;
    cur = cur.parent;
  }
  return false;
}

function ensureIsolatedMaterialsForSelection(meshes) {
  // Tekil bir mobilya seçiliyse ortak paylaşımlı materyali klonla ki yalnızca o parça değişsin
  if (selectedFurnitureId === 'all') return;
  meshes.forEach((mesh) => {
    if (mesh.userData._isolatedMat) return;
    if (Array.isArray(mesh.material)) {
      mesh.material = mesh.material.map((m) => m.clone());
    } else {
      mesh.material = mesh.material.clone();
    }
    mesh.userData._isolatedMat = true;
  });
}

function getSelectedItemObject() {
  if (selectedFurnitureId === 'all') return null;
  return activeFurnitureItems.find((f) => f.id === selectedFurnitureId) || null;
}

function getAvailablePbrFabrics() {
  const item = getSelectedItemObject();
  const list = [];
  const seen = new Set();

  const pushUnique = (arr, sourceTag) => {
    if (!Array.isArray(arr)) return;
    arr.forEach((f) => {
      if (!f || !f.id || !f.albedo || seen.has(f.id)) return;
      seen.add(f.id);
      list.push({ ...f, _tag: sourceTag || (f.normal ? 'PBR 1024' : 'Kartela') });
    });
  };

  // 1) Seçili modüler mobilyanın kendi Colab 1024x1024 PBR kumaşları (en üstte)
  if (item && item.kumaslar && item.kumaslar.length) {
    pushUnique(item.kumaslar, 'Ürün PBR');
  }

  // 2) Aktif koleksiyon/oda düzeyindeki özel kumaşlar
  const col = catalogData.koleksiyonlar && catalogData.koleksiyonlar[activeCollectionSlug];
  const roomDef = col && col.odalar && col.odalar[activeRoomType];
  if (roomDef && roomDef.kumaslar && roomDef.kumaslar.length) {
    pushUnique(roomDef.kumaslar, 'Oda PBR');
  }

  // 3) Ortak İnci Home PBR & showroom kumaş kartelası
  pushUnique(catalogData.ortak_pbr_kumaslar, null);
  return list;
}

function renderPbrSwatchesUI() {
  if (!pbrSwatchesGridEl) return;
  const fabrics = getAvailablePbrFabrics();

  pbrSwatchesGridEl.innerHTML = fabrics
    .map((f) => {
      const isActive = activePbrFabricId === f.id;
      const bgStyle = `background-color:${f.preview_color || '#D8D1C6'}; background-image:url('${f.albedo}');`;
      return (
        `<button type="button" class="pbr-swatch-card ${isActive ? 'active' : ''}" data-pbr-id="${f.id}" title="${f.ad}">` +
          `<span class="pbr-swatch-thumb" style="${bgStyle}"></span>` +
          `<span class="pbr-swatch-meta">` +
            `<span class="pbr-swatch-code">${f.kod || f.ad}</span>` +
            `<span class="pbr-swatch-tag">${f._tag || (f.normal ? 'PBR' : 'Kumaş')}</span>` +
          `</span>` +
        `</button>`
      );
    })
    .join('');

  pbrSwatchesGridEl.querySelectorAll('.pbr-swatch-card').forEach((btn) => {
    btn.addEventListener('click', () => {
      applyPbrFabric(btn.dataset.pbrId);
    });
  });
}

async function applyPbrFabric(fabricId) {
  const fabrics = getAvailablePbrFabrics();
  const fabric = fabrics.find((f) => f.id === fabricId);
  if (!fabric || !activeRoomObject) return 0;

  activePbrFabricId = fabric.id;
  const labelEl = document.querySelector('[data-selected-label="pbrFabric"]');
  if (labelEl) labelEl.textContent = fabric.ad + ' yükleniyor...';

  pbrSwatchesGridEl.querySelectorAll('.pbr-swatch-card').forEach((b) => {
    b.classList.toggle('active', b.dataset.pbrId === fabric.id);
  });

  try {
    const bundle = await loadPbrFabricBundle(fabric);
    const meshes = getTargetScopeMeshes();
    ensureIsolatedMaterialsForSelection(meshes);

    const selectedItem = getSelectedItemObject();
    const isModularSingle = !!(selectedItem && selectedItem.isModular);
    const targetSlots = [activePbrSlot];

    let updated = 0;
    meshes.forEach((mesh) => {
      const mats = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
      mats.forEach((mat) => {
        // Modüler tek parça GLB'de tüm ana mesh'e uygula; hazır sahnede ilgili kumaş slotuna uygula
        const slotMatch = matchesSlot(mat.name, targetSlots) || (isModularSingle && (!mat.name || matchesSlot(mat.name, ['Kumas_Ana', 'Kumas_Kombin', 'material_0', 'default'])));
        const fallbackModular = isModularSingle && meshes.length <= 3;

        if (slotMatch || fallbackModular) {
          mat.map = bundle.map;
          if (bundle.normalMap) {
            mat.normalMap = bundle.normalMap;
            if (mat.normalScale) mat.normalScale.set(1.4, 1.4);
          }
          if (bundle.roughnessMap) {
            mat.roughnessMap = bundle.roughnessMap;
          }
          if (mat.color) mat.color.set('#FFFFFF');
          if (typeof mat.roughness === 'number') mat.roughness = 0.92;
          if (typeof mat.metalness === 'number') mat.metalness = 0.0;
          mat.envMapIntensity = 0.45;
          if ('sheen' in mat) mat.sheen = 0.85;
          if ('sheenRoughness' in mat) mat.sheenRoughness = 0.75;
          if ('sheenColor' in mat && mat.sheenColor && fabric.sheen_color) {
            mat.sheenColor.set(fabric.sheen_color);
          }
          mat.needsUpdate = true;
          updated++;
        }
      });
    });

    if (labelEl) labelEl.textContent = fabric.ad;
    if (window.InciUI && updated > 0) {
      const targetName = selectedItem ? selectedItem.ad : 'Tüm Oda';
      window.InciUI.showToast(`${targetName}: ${fabric.ad} uygulandı`);
    }
    return updated;
  } catch (err) {
    console.error('PBR kumaş yükleme hatası:', err);
    if (labelEl) labelEl.textContent = 'Yüklenemedi';
    return 0;
  }
}

function applyColorGroup(groupKey, swatchId) {
  const groupCfg = COLOR_GROUPS[groupKey];
  if (!groupCfg) return 0;
  const swatch = groupCfg.swatches.find((s) => s.id === swatchId);
  if (!swatch) return 0;

  selectedColors[groupKey] = swatch;

  const container = document.querySelector(`[data-color-group="${groupKey}"]`);
  if (container) {
    container.querySelectorAll('.color-swatch-btn').forEach((btn) => {
      btn.classList.toggle('active', btn.dataset.swatch === swatch.id);
    });
  }
  const labelEl = document.querySelector(`[data-selected-label="${groupKey}"]`);
  if (labelEl) labelEl.textContent = swatch.name;

  if (!activeRoomObject) return 0;

  const meshes = getTargetScopeMeshes();
  ensureIsolatedMaterialsForSelection(meshes);

  const selectedItem = getSelectedItemObject();
  const isModularSingle = !!(selectedItem && selectedItem.isModular);

  let updatedCount = 0;
  const visited = new Set();

  meshes.forEach((mesh) => {
    const mats = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
    mats.forEach((mat) => {
      if (!mat || visited.has(mat)) return;
      const isMatch = matchesSlot(mat.name, groupCfg.slots) || (groupKey === 'mainFabric' && isModularSingle);
      if (!isMatch) return;
      visited.add(mat);

      if (mat.color) mat.color.set(swatch.hex);
      if (typeof mat.roughness === 'number') {
        if (mat.name && mat.name.startsWith('Ayak_Materyal')) {
          mat.roughness = swatch.roughness;
        } else if (groupKey === 'woodBronze') {
          mat.roughness = Math.min(0.68, swatch.roughness + 0.12);
        } else {
          mat.roughness = swatch.roughness;
        }
      }
      if (typeof mat.metalness === 'number') {
        if (mat.name && mat.name.startsWith('Ayak_Materyal')) {
          mat.metalness = swatch.metalness;
        } else if (groupKey === 'woodBronze') {
          mat.metalness = Math.min(0.32, swatch.metalness * 0.55);
        } else {
          mat.metalness = swatch.metalness;
        }
      }
      mat.needsUpdate = true;
      updatedCount++;
    });
  });

  return updatedCount;
}

function resetAllColors() {
  clearHighlightPulse();
  selectedColors.mainFabric = null;
  selectedColors.cushionFabric = null;
  selectedColors.woodBronze = null;
  activePbrFabricId = null;

  document.querySelectorAll('.color-swatch-btn.active, .pbr-swatch-card.active').forEach((b) => b.classList.remove('active'));
  document.querySelectorAll('[data-selected-label]').forEach((el) => {
    el.textContent = 'Varsayılan';
  });

  if (activeRoomObject && activeRoomObject.userData.meshOriginals) {
    activeRoomObject.userData.meshOriginals.forEach((origMat, mesh) => {
      mesh.material = Array.isArray(origMat) ? [...origMat] : origMat;
      mesh.userData._isolatedMat = false;
    });
  }
  if (activeRoomObject && activeRoomObject.userData.matOriginals) {
    activeRoomObject.userData.matOriginals.forEach((orig, mat) => {
      if (orig.color && mat.color) mat.color.copy(orig.color);
      mat.map = orig.map;
      mat.normalMap = orig.normalMap;
      mat.roughnessMap = orig.roughnessMap;
      if (orig.roughness !== null && typeof mat.roughness === 'number') mat.roughness = orig.roughness;
      if (orig.metalness !== null && typeof mat.metalness === 'number') mat.metalness = orig.metalness;
      if (orig.normalScale && mat.normalScale) mat.normalScale.copy(orig.normalScale);
      mat.needsUpdate = true;
    });
  }

  if (window.InciUI) {
    window.InciUI.showToast('Oda kumaş ve yüzeyleri varsayılan haline sıfırlandı');
  }
}

// ==========================================================================
// 7. MOBİLYA SEÇİCİ VE 3D SAHNE RAYCASTER TIKLAMA
// ==========================================================================
function clearHighlightPulse() {
  if (!highlightAnim) return;
  highlightAnim.items.forEach(({ mat, origEmissive, origInt }) => {
    if (mat && mat.emissive) {
      mat.emissive.copy(origEmissive);
      mat.emissiveIntensity = origInt;
    }
  });
  highlightAnim = null;
}

function pulseFurnitureSelection(targetObj) {
  clearHighlightPulse();
  if (!targetObj) return;
  const seenMats = new Set();
  const meshes = [];
  targetObj.traverse((o) => {
    if (!o.isMesh || !o.material) return;
    const mats = Array.isArray(o.material) ? o.material : [o.material];
    mats.forEach((m) => {
      if (m && m.emissive && !seenMats.has(m)) {
        seenMats.add(m);
        meshes.push({ mat: m, origEmissive: m.emissive.clone(), origInt: m.emissiveIntensity ?? 1 });
      }
    });
  });
  highlightAnim = {
    items: meshes,
    startTime: performance.now(),
    duration: 520
  };
}

function selectFurniture(furnitureId, shouldPulse = false) {
  selectedFurnitureId = furnitureId || 'all';
  const item = getSelectedItemObject();

  if (selectedFurnitureLabelEl) {
    selectedFurnitureLabelEl.textContent = item ? item.ad : 'Tüm Oda (Ortak)';
  }

  if (furnitureChipsGridEl) {
    furnitureChipsGridEl.querySelectorAll('.furniture-chip').forEach((chip) => {
      chip.classList.toggle('active', chip.dataset.furnitureId === selectedFurnitureId);
    });
  }

  renderPbrSwatchesUI();

  if (shouldPulse && item && item.object) {
    pulseFurnitureSelection(item.object);
  }
}

function renderFurnitureChips() {
  if (!furnitureChipsGridEl) return;
  const chips = [
    `<button type="button" class="furniture-chip ${selectedFurnitureId === 'all' ? 'active' : ''}" data-furniture-id="all">Tüm Oda (Ortak)</button>`
  ];
  activeFurnitureItems.forEach((item) => {
    chips.push(
      `<button type="button" class="furniture-chip ${selectedFurnitureId === item.id ? 'active' : ''}" data-furniture-id="${item.id}">${item.ad}</button>`
    );
  });
  furnitureChipsGridEl.innerHTML = chips.join('');

  furnitureChipsGridEl.querySelectorAll('.furniture-chip').forEach((btn) => {
    btn.addEventListener('click', () => {
      selectFurniture(btn.dataset.furnitureId, true);
    });
  });
}

// 3D sahnede mobilyaya tıklayarak seçme (sürükleme ile çakışmaz)
let pointerDownPos = null;
renderer.domElement.addEventListener('pointerdown', (e) => {
  pointerDownPos = { x: e.clientX, y: e.clientY };
});
renderer.domElement.addEventListener('pointerup', (e) => {
  if (!pointerDownPos || !activeFurnitureItems.length) return;
  const dist = Math.hypot(e.clientX - pointerDownPos.x, e.clientY - pointerDownPos.y);
  pointerDownPos = null;
  if (dist > 6) return; // Kamera döndürme hareketiydi, tıklama değil

  const rect = renderer.domElement.getBoundingClientRect();
  pointerNdc.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
  pointerNdc.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
  raycaster.setFromCamera(pointerNdc, camera);

  const pickableRoots = activeFurnitureItems.map((f) => f.object).filter(Boolean);
  const hits = raycaster.intersectObjects(pickableRoots, true);
  if (hits.length > 0) {
    let hitObj = hits[0].object;
    while (hitObj) {
      const matched = activeFurnitureItems.find((f) => f.object === hitObj);
      if (matched) {
        selectFurniture(matched.id, true);
        if (window.InciUI) {
          window.InciUI.showToast(`Seçili mobilya: ${matched.ad}`);
        }
        break;
      }
      hitObj = hitObj.parent;
    }
  }
});

// ==========================================================================
// 8. KATALOG NORMALİZASYONU, KOLEKSİYON BİRLEŞTİRME & 4 ODA TİPİ ARAYÜZÜ
// ==========================================================================
const TR_MAP_JS = {
  'ç': 'c', 'Ç': 'c', 'ğ': 'g', 'Ğ': 'g',
  'ı': 'i', 'İ': 'i', 'ö': 'o', 'Ö': 'o',
  'ş': 's', 'Ş': 's', 'ü': 'u', 'Ü': 'u'
};

const COLLECTION_SUFFIX_WORDS_JS = new Set([
  'koleksiyon', 'koleksiyonu', 'kolleksiyon', 'kolleksiyonu', 'collection', 'serisi', 'seri'
]);

const ROOM_TYPE_ALIASES_JS = {
  salon: 'salon',
  'salon-takimi': 'salon',
  oturma: 'salon',
  'oturma-odasi': 'salon',
  'oturma-grubu': 'salon',
  'koltuk-takimi': 'salon',
  living: 'salon',
  'kose-salon': 'kose-salon',
  kose: 'kose-salon',
  'kose-takimi': 'kose-salon',
  'kose-koltuk': 'kose-salon',
  yemek: 'yemek',
  'yemek-odasi': 'yemek',
  'yemek-takimi': 'yemek',
  dining: 'yemek',
  yatak: 'yatak',
  'yatak-odasi': 'yatak',
  'yatak-takimi': 'yatak',
  bedroom: 'yatak'
};

function slugifyTR(text) {
  return String(text || '')
    .replace(/[çÇğĞıİöÖşŞüÜ]/g, (ch) => TR_MAP_JS[ch] || ch)
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '');
}

function extractBracketTagJS(text) {
  const m = String(text || '').match(/\[(.*?)\]/);
  return m && m[1] ? m[1].trim() : null;
}

function stripBracketTagsJS(text) {
  return String(text || '').replace(/\[.*?\]/g, '').replace(/\s+/g, ' ').trim();
}

function normalizeCollectionSlug(rawName) {
  const base = stripBracketTagsJS(rawName) || String(rawName || '');
  const tokens = slugifyTR(base).split('-').filter(Boolean);
  const filtered = tokens.filter((t) => !COLLECTION_SUFFIX_WORDS_JS.has(t));
  const root = filtered.length ? filtered : tokens;
  return root.join('-') || 'koleksiyon';
}

function normalizeCollectionLabel(rawName, fallbackSlug) {
  const base = stripBracketTagsJS(rawName || fallbackSlug || '');
  const words = base.split(/[\s\-_]+/).filter(Boolean);
  const kept = words.filter((w) => !COLLECTION_SUFFIX_WORDS_JS.has(slugifyTR(w)));
  const rootWords = kept.length ? kept : String(fallbackSlug || 'koleksiyon').split('-');
  const title = rootWords
    .map((w) => w.charAt(0).toLocaleUpperCase('tr-TR') + w.slice(1))
    .join(' ');
  return `${title} Koleksiyonu`;
}

const ROOM_KEYWORD_PRIORITY_JS = [
  ['kose-salon', ['kose-salon', 'kose-takimi', 'kose-koltuk', 'kose']],
  ['yatak', ['yatak-odasi', 'yatak-takimi', 'yatak', 'bedroom']],
  ['yemek', ['yemek-odasi', 'yemek-takimi', 'yemek', 'dining']],
  ['salon', ['oturma-odasi', 'oturma-grubu', 'salon-takimi', 'koltuk-takimi', 'salon', 'oturma', 'living']]
];

function normalizeRoomTypeKey(rawRoom) {
  if (!rawRoom) return null;
  const tag = extractBracketTagJS(rawRoom);
  if (tag) {
    const tagSlug = slugifyTR(tag);
    if (ROOM_TYPE_ALIASES_JS[tagSlug]) return ROOM_TYPE_ALIASES_JS[tagSlug];
    for (const [roomType, kws] of ROOM_KEYWORD_PRIORITY_JS) {
      if (kws.some((kw) => new RegExp(`(?:^|-)${kw}(?:$|-)`).test(tagSlug))) return roomType;
    }
  }
  const fullSlug = slugifyTR(stripBracketTagsJS(rawRoom) || rawRoom);
  if (ROOM_TYPE_ALIASES_JS[fullSlug]) return ROOM_TYPE_ALIASES_JS[fullSlug];

  for (const [roomType, kws] of ROOM_KEYWORD_PRIORITY_JS) {
    if (kws.some((kw) => new RegExp(`(?:^|-)${kw}(?:$|-)`).test(fullSlug))) return roomType;
  }
  return null;
}

function normalizeCatalogData(raw) {
  const data = raw ? { ...raw } : { ...FALLBACK_CATALOG };
  const rawCols = data.koleksiyonlar || {};
  const mergedCols = {};

  const createEmptyRooms = () => ({
    salon: { mevcut_oda_id: null, mobilyalar: [], kumaslar: [] },
    'kose-salon': { mevcut_oda_id: null, mobilyalar: [], kumaslar: [] },
    yemek: { mevcut_oda_id: null, mobilyalar: [], kumaslar: [] },
    yatak: { mevcut_oda_id: null, mobilyalar: [], kumaslar: [] }
  });

  Object.entries(rawCols).forEach(([rawKey, colVal]) => {
    if (!colVal || typeof colVal !== 'object') return;
    const rootSlug = normalizeCollectionSlug(rawKey);
    if (!mergedCols[rootSlug]) {
      mergedCols[rootSlug] = {
        ad: normalizeCollectionLabel(colVal.ad || rawKey, rootSlug),
        aciklama: colVal.aciklama || `${normalizeCollectionLabel(rootSlug, rootSlug)} 3D showroom kurgusu.`,
        urun_sayfasi: colVal.urun_sayfasi || 'anasayfa.html',
        odalar: createEmptyRooms()
      };
    } else if (mergedCols[rootSlug].urun_sayfasi === 'anasayfa.html' && colVal.urun_sayfasi) {
      mergedCols[rootSlug].urun_sayfasi = colVal.urun_sayfasi;
    }

    const dest = mergedCols[rootSlug];
    Object.entries(colVal.odalar || {}).forEach(([rKey, rVal]) => {
      if (!rVal || typeof rVal !== 'object') return;
      const rt = normalizeRoomTypeKey(rKey) || rKey;
      if (!dest.odalar[rt]) {
        dest.odalar[rt] = { mevcut_oda_id: null, mobilyalar: [], kumaslar: [] };
      }
      const destRoom = dest.odalar[rt];
      if (rVal.mevcut_oda_id && !destRoom.mevcut_oda_id) {
        destRoom.mevcut_oda_id = rVal.mevcut_oda_id;
      }

      const seenIds = new Set(destRoom.mobilyalar.map((m) => m.id).filter(Boolean));
      const seenUrls = new Set(destRoom.mobilyalar.map((m) => m.glb_url).filter(Boolean));
      (rVal.mobilyalar || []).forEach((item) => {
        if (!item) return;
        if ((item.id && seenIds.has(item.id)) || (item.glb_url && seenUrls.has(item.glb_url))) return;
        destRoom.mobilyalar.push({
          ...item,
          ad: stripBracketTagsJS(item.ad || item.id) || item.id
        });
        if (item.id) seenIds.add(item.id);
        if (item.glb_url) seenUrls.add(item.glb_url);
      });

      const kMap = new Map(destRoom.kumaslar.map((k) => [k.id, k]));
      (rVal.kumaslar || []).forEach((kf) => {
        if (kf && kf.id) kMap.set(kf.id, kf);
      });
      destRoom.kumaslar = Array.from(kMap.values());
    });
  });

  // Drive-First kuralı: katalogda aktif koleksiyonlar tanımlıysa mevcut-odalar yalnızca
  // aktif Drive koleksiyonları için görünür ve bağlanır; Drive'da olmayan eski koleksiyonlar
  // (yedek .glb'leri korunarak) web sitesinde yeniden listelenmez.
  const hasExplicitCols = Object.keys(mergedCols).length > 0;
  const activeMevcutList = [];

  (data['mevcut-odalar'] || []).forEach((mevcut) => {
    if (!mevcut || !mevcut.koleksiyon) return;
    const rootSlug = normalizeCollectionSlug(mevcut.koleksiyon);
    const rt = normalizeRoomTypeKey(mevcut.oda_tipi) || 'salon';
    const normalizedMevcut = { ...mevcut, koleksiyon: rootSlug, oda_tipi: rt };

    if (normalizedMevcut.aktif === false) return;
    if (hasExplicitCols && !mergedCols[rootSlug]) return;

    activeMevcutList.push(normalizedMevcut);

    if (!mergedCols[rootSlug]) {
      mergedCols[rootSlug] = {
        ad: normalizeCollectionLabel(rootSlug, rootSlug),
        aciklama: `${normalizeCollectionLabel(rootSlug, rootSlug)} 3D showroom kurgusu.`,
        urun_sayfasi: 'anasayfa.html',
        odalar: createEmptyRooms()
      };
    }
    if (!mergedCols[rootSlug].odalar[rt]) {
      mergedCols[rootSlug].odalar[rt] = { mevcut_oda_id: null, mobilyalar: [], kumaslar: [] };
    }
    if (!mergedCols[rootSlug].odalar[rt].mevcut_oda_id) {
      mergedCols[rootSlug].odalar[rt].mevcut_oda_id = normalizedMevcut.id;
    }
  });

  data['mevcut-odalar'] = activeMevcutList;
  data.koleksiyonlar = mergedCols;
  return data;
}

function hasRoomModels(colSlug, roomType) {
  const col = catalogData.koleksiyonlar && catalogData.koleksiyonlar[colSlug];
  if (!col || !col.odalar || !col.odalar[roomType]) return false;
  const r = col.odalar[roomType];
  return Boolean(r.mevcut_oda_id || (Array.isArray(r.mobilyalar) && r.mobilyalar.length > 0));
}

function hasAnyCollectionModels(colSlug) {
  return ['salon', 'kose-salon', 'yemek', 'yatak'].some((rt) => hasRoomModels(colSlug, rt));
}

function renderFeaturedRoomsBar() {
  const bar = document.getElementById('featuredRoomsBar');
  if (!bar) return;

  const activeMevcut = catalogData['mevcut-odalar'] || [];
  const quickItems = [];
  const seenKeys = new Set();

  activeMevcut.forEach((m) => {
    const key = m.legacy_param || m.id;
    seenKeys.add(`${m.koleksiyon}:${m.oda_tipi}`);
    const shortLabel = (m.ad || key).replace(/\s*Odası$/i, '');
    quickItems.push({ kind: 'mevcut', key, label: shortLabel, col: m.koleksiyon, rt: m.oda_tipi });
  });

  // Aktif Drive koleksiyonlarından hazır modüler odaları da (en fazla 4 hızlı sekme) ekle
  const shortRoomNames = { salon: 'Salon', 'kose-salon': 'Köşe Salon', yemek: 'Yemek', yatak: 'Yatak' };
  Object.entries(catalogData.koleksiyonlar || {}).forEach(([slug, col]) => {
    ['salon', 'kose-salon', 'yemek', 'yatak'].forEach((rt) => {
      if (quickItems.length >= 4) return;
      const room = col.odalar && col.odalar[rt];
      if (!room || !Array.isArray(room.mobilyalar) || room.mobilyalar.length === 0) return;
      const pairKey = `${slug}:${rt}`;
      if (seenKeys.has(pairKey)) return;
      seenKeys.add(pairKey);
      const shortCol = (col.ad || slug).replace(/\s*Koleksiyonu$/i, '');
      quickItems.push({ kind: 'moduler', key: pairKey, label: `${shortCol} ${shortRoomNames[rt] || rt}`, col: slug, rt });
    });
  });

  if (!quickItems.length) {
    bar.style.display = 'none';
    return;
  }

  bar.style.display = '';
  bar.innerHTML = quickItems
    .map((item) => {
      const isActive = item.col === activeCollectionSlug && item.rt === activeRoomType;
      return (
        `<button type="button" class="room-tab ${isActive ? 'active' : ''}" role="tab" aria-selected="${isActive ? 'true' : 'false'}" ` +
          `data-room="${item.kind === 'mevcut' ? item.key : ''}" data-col="${item.col}" data-rt="${item.rt}">` +
          `<span class="tab-dot"></span>` +
          `<span>${item.label}</span>` +
        `</button>`
      );
    })
    .join('');

  bar.querySelectorAll('.room-tab').forEach((tab) => {
    tab.addEventListener('click', () => {
      if (tab.dataset.room) {
        loadRoom(tab.dataset.room);
      } else if (tab.dataset.col && tab.dataset.rt) {
        loadCollectionRoom(tab.dataset.col, tab.dataset.rt);
      }
    });
  });
}

function renderCatalogSelectorUI() {
  renderFeaturedRoomsBar();
  if (!collectionSelectorBarEl) return;
  const cols = catalogData.koleksiyonlar || {};
  const colKeys = Object.keys(cols);

  collectionSelectorBarEl.innerHTML = colKeys
    .map((slug) => {
      const col = cols[slug];
      const ready = hasAnyCollectionModels(slug);
      const shortName = (col.ad || slug).replace(/\s*Koleksiyonu$/i, '');
      return (
        `<button type="button" class="collection-pill ${slug === activeCollectionSlug ? 'active' : ''}" data-col="${slug}">` +
          `<span class="${ready ? 'pill-ready-dot' : 'pill-pending-dot'}"></span>` +
          `<span>${shortName}</span>` +
        `</button>`
      );
    })
    .join('');

  collectionSelectorBarEl.querySelectorAll('.collection-pill').forEach((btn) => {
    btn.addEventListener('click', () => {
      const slug = btn.dataset.col;
      if (!slug) return;
      // Yeni koleksiyonda mevcut oda tipi boşsa ilk hazır odaya geç
      let targetRoom = activeRoomType;
      if (!hasRoomModels(slug, targetRoom)) {
        const firstReady = ['salon', 'kose-salon', 'yemek', 'yatak'].find((rt) => hasRoomModels(slug, rt));
        if (firstReady) targetRoom = firstReady;
      }
      loadCollectionRoom(slug, targetRoom);
    });
  });

  updateRoomTypePillsState();
}

function updateRoomTypePillsState() {
  if (!roomTypeSelectorBarEl) return;
  const roomLabels = {
    salon: 'Salon',
    'kose-salon': 'Köşe Salon',
    yemek: 'Yemek Odası',
    yatak: 'Yatak Odası'
  };

  roomTypeSelectorBarEl.innerHTML = ['salon', 'kose-salon', 'yemek', 'yatak']
    .map((rt) => {
      const ready = hasRoomModels(activeCollectionSlug, rt);
      return (
        `<button type="button" class="room-type-pill ${rt === activeRoomType ? 'active' : ''}" data-room-type="${rt}">` +
          `<span class="${ready ? 'pill-ready-dot' : 'pill-pending-dot'}"></span>` +
          `<span>${roomLabels[rt]}</span>` +
        `</button>`
      );
    })
    .join('');

  roomTypeSelectorBarEl.querySelectorAll('.room-type-pill').forEach((btn) => {
    btn.addEventListener('click', () => {
      const rt = btn.dataset.roomType;
      if (rt) loadCollectionRoom(activeCollectionSlug, rt);
    });
  });
}

function syncHeaderAndTabs(title, subtitle, legacyRoomParam) {
  if (stageRoomBadgeEl) stageRoomBadgeEl.textContent = title;
  if (viewerMainTitleEl) viewerMainTitleEl.textContent = title;
  if (viewerMainSubtitleEl && subtitle) viewerMainSubtitleEl.textContent = subtitle;

  document.querySelectorAll('.room-tab').forEach((tab) => {
    const matchLegacy = Boolean(legacyRoomParam && tab.dataset.room === legacyRoomParam);
    const matchPair = Boolean(tab.dataset.col === activeCollectionSlug && tab.dataset.rt === activeRoomType);
    const isActive = matchLegacy || matchPair;
    tab.classList.toggle('active', isActive);
    tab.setAttribute('aria-selected', isActive ? 'true' : 'false');
  });

  if (collectionSelectorBarEl) {
    collectionSelectorBarEl.querySelectorAll('.collection-pill').forEach((p) => {
      p.classList.toggle('active', p.dataset.col === activeCollectionSlug);
    });
  }
  updateRoomTypePillsState();

  // Sağ alt ürün & WhatsApp bağlantılarını aktif koleksiyona göre güncelle
  const colObj = catalogData.koleksiyonlar && catalogData.koleksiyonlar[activeCollectionSlug];
  if (configProductLinkEl && colObj && colObj.urun_sayfasi) {
    configProductLinkEl.setAttribute('href', colObj.urun_sayfasi);
  }
  if (configWhatsappLinkEl) {
    const msg = encodeURIComponent(`Merhaba, İnci Home ${title} 3D Showroom modeli hakkında bilgi almak istiyorum.`);
    configWhatsappLinkEl.setAttribute('href', `https://wa.me/905065271946?text=${msg}`);
  }
}

// ==========================================================================
// 9. SAHNE YÜKLEYİCİLER (HAZIR GLB + VELAR MİMARİ KABUK + MODÜLER KATALOG)
// ==========================================================================
function loadGlbPromise(url, onProgress) {
  return new Promise((resolve, reject) => {
    gltfLoader.load(url, resolve, onProgress, reject);
  });
}

function activateRoomScene(sceneGroup, roomCfg, furnitureItems, isEmptyPreview = false, emptyMsg = '') {
  clearHighlightPulse();
  if (activeRoomObject) scene.remove(activeRoomObject);
  activeRoomObject = sceneGroup;
  activeRoomConfig = roomCfg;
  activeFurnitureItems = furnitureItems;
  selectedFurnitureId = 'all';
  activePbrFabricId = null;

  if (selectedFurnitureLabelEl) {
    selectedFurnitureLabelEl.textContent = 'Tüm Oda (Ortak)';
  }
  const pbrLabelEl = document.querySelector('[data-selected-label="pbrFabric"]');
  if (pbrLabelEl) {
    pbrLabelEl.textContent = 'Varsayılan';
  }

  scene.add(activeRoomObject);

  if (cushionGroupEl) {
    cushionGroupEl.classList.toggle('is-hidden', !roomCfg.hasCushions);
  }
  if (pbrSlotToggleEl) {
    const kBtn = pbrSlotToggleEl.querySelector('[data-pbr-slot="Kumas_Kombin"]');
    if (kBtn) kBtn.style.display = roomCfg.hasCushions ? '' : 'none';
    if (!roomCfg.hasCushions) {
      activePbrSlot = 'Kumas_Ana';
      pbrSlotToggleEl.querySelectorAll('.pbr-slot-btn').forEach((b) => {
        b.classList.toggle('active', b.dataset.pbrSlot === 'Kumas_Ana');
      });
    }
  }

  if (stageEmptyNoticeEl) {
    stageEmptyNoticeEl.classList.toggle('is-hidden', !isEmptyPreview);
    if (isEmptyPreview && stageEmptyNoticeTextEl && emptyMsg) {
      stageEmptyNoticeTextEl.textContent = emptyMsg;
    }
  }

  renderPresetButtons(roomCfg.presets);
  renderFurnitureChips();
  renderPbrSwatchesUI();
  setCameraPreset(roomCfg.presets[0].id, true);
  renderer.render(scene, camera);
  hidePreloader();
}

function extractPrebuiltFurnitureItems(root, metaList) {
  const items = [];
  if (Array.isArray(metaList) && metaList.length) {
    metaList.forEach((m) => {
      const node = root.getObjectByName(m.node);
      if (node) {
        items.push({
          id: m.node,
          ad: m.ad,
          tur: m.tur || 'mobilya',
          object: node,
          kumaslar: [],
          isModular: false
        });
      }
    });
  }
  return items;
}

async function loadPrebuiltRoom(mevcutOdaMeta) {
  const reqId = ++loadRequestId;
  const cacheKey = 'mevcut:' + mevcutOdaMeta.id;
  activeSceneKey = cacheKey;
  activeCollectionSlug = mevcutOdaMeta.koleksiyon || 'ekol';
  activeRoomType = mevcutOdaMeta.oda_tipi || 'salon';

  syncHeaderAndTabs(mevcutOdaMeta.ad, mevcutOdaMeta.alt_baslik, mevcutOdaMeta.legacy_param);

  const roomCfg = {
    id: mevcutOdaMeta.id,
    title: mevcutOdaMeta.ad,
    hasCushions: Boolean(mevcutOdaMeta.has_cushions),
    bounds: mevcutOdaMeta.kamera_sinirlari,
    presets: mevcutOdaMeta.kamera_on_ayarlari
  };

  if (sceneCache[cacheKey]) {
    const cached = sceneCache[cacheKey];
    activateRoomScene(cached.group, roomCfg, cached.furnitureItems, false);
    return;
  }

  showPreloader(
    mevcutOdaMeta.ad,
    mevcutOdaMeta.mimari_hazir
      ? 'Draco sıkıştırmalı 3D oda sahnesi hazırlanıyor...'
      : '3D mobilya modelleri ve 360° mimari oda kabuğu kuruluyor...'
  );

  let visualProgress = 10;
  const fallbackTimer = setInterval(() => {
    if (reqId !== loadRequestId) {
      clearInterval(fallbackTimer);
      return;
    }
    if (visualProgress < 88) {
      visualProgress += 4;
      setPreloaderProgress(visualProgress, mevcutOdaMeta.ad);
    }
  }, 140);

  try {
    const gltf = await loadGlbPromise(mevcutOdaMeta.glb_url, (xhr) => {
      if (reqId !== loadRequestId) return;
      if (xhr && xhr.lengthComputable && xhr.total > 0) {
        const pct = Math.min(95, Math.round((xhr.loaded / xhr.total) * 95));
        visualProgress = Math.max(visualProgress, pct);
        setPreloaderProgress(visualProgress, mevcutOdaMeta.ad, '3D geometri ve PBR materyaller çözülüyor...');
      }
    });

    clearInterval(fallbackTimer);
    if (reqId !== loadRequestId) return;

    const container = new THREE.Group();
    container.name = 'RoomRoot_' + mevcutOdaMeta.id;

    // Yarım kalan sahne (örn. Velar Oturma Odası) için eksik duvar, zemin, tavan, halı, pencere ve aydınlatmayı tamamla!
    if (!mevcutOdaMeta.mimari_hazir && mevcutOdaMeta.mimari) {
      const shell = buildArchitecturalRoomShell(mevcutOdaMeta.mimari, mevcutOdaMeta.oda_tipi || 'salon');
      container.add(shell);
    }

    container.add(gltf.scene);
    captureOriginalState(container);

    const furnitureItems = extractPrebuiltFurnitureItems(container, mevcutOdaMeta.secilebilir_mobilyalar);
    // Velar için eklenen tamamlayıcı orta sehpa da seçilebilir olsun
    const extraTable = container.getObjectByName('Velar_Orta_Sehpa');
    if (extraTable) {
      furnitureItems.push({
        id: 'Velar_Orta_Sehpa',
        ad: 'Velar Orta Sehpa',
        tur: 'orta_sehpa',
        object: extraTable,
        kumaslar: [],
        isModular: false
      });
    }

    sceneCache[cacheKey] = { group: container, furnitureItems };
    activateRoomScene(container, roomCfg, furnitureItems, false);
  } catch (err) {
    clearInterval(fallbackTimer);
    if (reqId !== loadRequestId) return;
    console.error('3D hazır oda yükleme hatası:', err);
    setPreloaderProgress(0, mevcutOdaMeta.ad, 'Model yüklenemedi. Lütfen yerel sunucu veya bağlantınızı kontrol edin.');
  }
}

async function loadCollectionRoom(colSlugRaw, roomTypeRaw = 'salon') {
  const colSlug = normalizeCollectionSlug(colSlugRaw);
  const roomType = normalizeRoomTypeKey(roomTypeRaw) || 'salon';
  const cols = catalogData.koleksiyonlar || {};
  const col = cols[colSlug];
  const odaTipleri = catalogData.oda_tipleri || {};
  const roomTypeMeta = odaTipleri[roomType] || odaTipleri.salon || {
    ad: 'Salon',
    mimari: { width: 6.4, depth: 5.8, height: 3.2, center: [0, 0, 0] },
    kamera_sinirlari: { minX: -2.7, maxX: 2.7, minY: 0.4, maxY: 2.7, minZ: -2.4, maxZ: 2.4 },
    kamera_on_ayarlari: [{ id: 'genel', label: 'Genel Görünüm', pos: [2.0, 1.5, 2.2], target: [0, 0.68, 0] }]
  };

  // Önce bu koleksiyon+oda bir hazır mevcut-oda'ya bağlıysa doğrudan onu aç (ekol-oturma, ekol-yemek, velar-oturma)
  const roomEntry = col && col.odalar && col.odalar[roomType];
  if (roomEntry && roomEntry.mevcut_oda_id) {
    const mevcutList = catalogData['mevcut-odalar'] || [];
    const found = mevcutList.find((m) => m.id === roomEntry.mevcut_oda_id);
    if (found) {
      await loadPrebuiltRoom(found);
      updateBrowserUrl({ koleksiyon: colSlug, oda: roomType });
      return;
    }
  }

  // Modüler oda sahnesi (katalog_haritasi.json içindeki mobilyalar[] dizisinden iç mimar yerleşimi)
  const reqId = ++loadRequestId;
  activeCollectionSlug = colSlug;
  activeRoomType = roomType;
  const cacheKey = `moduler:${colSlug}:${roomType}`;
  activeSceneKey = cacheKey;

  const colName = col ? col.ad : colSlug;
  const title = `${colName.replace(/\s*Koleksiyonu$/i, '')} — ${roomTypeMeta.ad}`;
  const subtitle = `${roomTypeMeta.aciklama || 'Modüler 3D oda sahnesi'} · İç Mimar Yerleşimi`;
  syncHeaderAndTabs(title, subtitle, null);
  updateBrowserUrl({ koleksiyon: colSlug, oda: roomType });

  const roomCfg = {
    id: cacheKey,
    title,
    hasCushions: roomType === 'salon' || roomType === 'kose-salon',
    bounds: roomTypeMeta.kamera_sinirlari,
    presets: roomTypeMeta.kamera_on_ayarlari
  };

  const mobilyalar = (roomEntry && Array.isArray(roomEntry.mobilyalar)) ? roomEntry.mobilyalar : [];

  if (sceneCache[cacheKey]) {
    const cached = sceneCache[cacheKey];
    activateRoomScene(cached.group, roomCfg, cached.furnitureItems, mobilyalar.length === 0,
      `${colName} / ${roomTypeMeta.ad} için henüz modüler .glb eklenmedi. Google Drive koleksiyon klasörüne ürün fotoğrafı eklendiğinde Colab 3D işçisi modelleri otomatik olarak bu odaya yerleştirecektir.`);
    return;
  }

  showPreloader(title, mobilyalar.length > 0
    ? `${mobilyalar.length} modüler 3D mobilya iç mimar koordinatlarına yerleştiriliyor...`
    : '360° mimari oda kabuğu hazırlanıyor...');

  const container = new THREE.Group();
  container.name = `ModularRoom_${colSlug}_${roomType}`;

  const archConfig = (roomEntry && roomEntry.mimari) ? { ...roomTypeMeta.mimari, ...roomEntry.mimari } : roomTypeMeta.mimari;
  const shell = buildArchitecturalRoomShell(archConfig, roomType);
  container.add(shell);

  const furnitureItems = [];
  let loadedCount = 0;

  for (const itemDef of mobilyalar) {
    if (reqId !== loadRequestId) return;
    try {
      const gltf = await loadGlbPromise(itemDef.glb_url);
      if (reqId !== loadRequestId) return;

      const pieceRoot = new THREE.Group();
      pieceRoot.name = itemDef.id;
      pieceRoot.add(gltf.scene);

      // Ölçek ve kesin zemin (Y=0) hizalama güvenlik katmanı
      if (Array.isArray(itemDef.scale) && itemDef.scale.length === 3) {
        gltf.scene.scale.set(itemDef.scale[0], itemDef.scale[1], itemDef.scale[2]);
      }
      const box = new THREE.Box3().setFromObject(gltf.scene);
      if (!box.isEmpty()) {
        gltf.scene.position.y -= box.min.y;
      }

      // İç mimar koordinatları
      const pos = Array.isArray(itemDef.position) ? itemDef.position : [0, 0, 0];
      pieceRoot.position.set(pos[0], pos[1], pos[2]);
      pieceRoot.rotation.y = typeof itemDef.rotation_y === 'number' ? itemDef.rotation_y : 0;

      container.add(pieceRoot);
      furnitureItems.push({
        id: itemDef.id,
        ad: itemDef.ad || itemDef.id,
        tur: itemDef.tur || 'mobilya',
        object: pieceRoot,
        kumaslar: Array.isArray(itemDef.kumaslar) ? itemDef.kumaslar : [],
        isModular: true
      });
    } catch (err) {
      console.warn(`Modüler mobilya yüklenemedi (${itemDef.glb_url}):`, err);
    }

    loadedCount++;
    const pct = Math.round(15 + (loadedCount / Math.max(1, mobilyalar.length)) * 80);
    setPreloaderProgress(pct, title, `${loadedCount} / ${mobilyalar.length} mobilya yerleştirildi`);
  }

  captureOriginalState(container);
  sceneCache[cacheKey] = { group: container, furnitureItems };

  activateRoomScene(
    container,
    roomCfg,
    furnitureItems,
    furnitureItems.length === 0,
    `${colName} / ${roomTypeMeta.ad} için 3D mimari kabuk hazır. Drive'daki InciHome_3D/koleksiyonlar/${colSlug}/${roomType}/ klasörüne fotoğraf eklendiğinde Colab 3D işçisi mobilyaları otomatik yerleştirecektir.`
  );
}

// Eski API uyumluluğu: loadRoom('oturma' | 'yemek' | 'velar')
async function loadRoom(legacyKey) {
  const mevcutList = catalogData['mevcut-odalar'] || [];
  const found = mevcutList.find((m) => m.legacy_param === legacyKey || m.id === legacyKey) || mevcutList[0];
  if (found) {
    await loadPrebuiltRoom(found);
    updateBrowserUrl({ oda: found.legacy_param || found.id });
  }
}

function updateBrowserUrl(params) {
  try {
    const url = new URL(window.location.href);
    url.searchParams.delete('koleksiyon');
    url.searchParams.delete('oda');
    Object.entries(params).forEach(([k, v]) => {
      if (v) url.searchParams.set(k, v);
    });
    window.history.replaceState({}, '', url.toString());
  } catch (e) {}
}

// ==========================================================================
// 10. KONFİGÜRATÖR UI KURULUMU
// ==========================================================================
function buildConfiguratorUI() {
  Object.keys(COLOR_GROUPS).forEach((groupKey) => {
    const container = document.querySelector(`[data-color-group="${groupKey}"]`);
    if (!container) return;
    container.innerHTML = COLOR_GROUPS[groupKey].swatches
      .map(
        (sw) =>
          `<button type="button" class="color-swatch-btn" data-group="${groupKey}" data-swatch="${sw.id}" title="${sw.name} (${sw.hex})">` +
            `<span class="color-swatch-dot" style="background:${sw.hex};"></span>` +
            `<span>${sw.name}</span>` +
          `</button>`
      )
      .join('');

    container.addEventListener('click', (e) => {
      const btn = e.target.closest('.color-swatch-btn');
      if (!btn) return;
      applyColorGroup(btn.dataset.group, btn.dataset.swatch);
    });
  });

  if (pbrSlotToggleEl) {
    pbrSlotToggleEl.addEventListener('click', (e) => {
      const btn = e.target.closest('.pbr-slot-btn');
      if (!btn) return;
      activePbrSlot = btn.dataset.pbrSlot || 'Kumas_Ana';
      pbrSlotToggleEl.querySelectorAll('.pbr-slot-btn').forEach((b) => {
        b.classList.toggle('active', b === btn);
      });
    });
  }

  if (resetColorsBtn) {
    resetColorsBtn.addEventListener('click', resetAllColors);
  }

  document.querySelectorAll('.room-tab').forEach((tab) => {
    tab.addEventListener('click', () => {
      const key = tab.dataset.room;
      if (key) loadRoom(key);
    });
  });
}

// ==========================================================================
// 11. BOYUTLANDIRMA VE RENDER DÖNGÜSÜ
// ==========================================================================
function handleResize() {
  const w = Math.max(1, canvasWrap.clientWidth);
  const h = Math.max(1, canvasWrap.clientHeight);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
  renderer.setSize(w, h);
}

window.addEventListener('resize', handleResize);
if (typeof ResizeObserver !== 'undefined') {
  new ResizeObserver(handleResize).observe(canvasWrap);
}

function animate(now) {
  requestAnimationFrame(animate);

  if (camAnim) {
    const t = Math.min(1, (now - camAnim.startTime) / camAnim.duration);
    const ease = 1 - Math.pow(1 - t, 3);
    camera.position.lerpVectors(camAnim.startPos, camAnim.endPos, ease);
    controls.target.lerpVectors(camAnim.startTarget, camAnim.endTarget, ease);
    if (t >= 1) camAnim = null;
  }

  if (highlightAnim) {
    const t = Math.min(1, (now - highlightAnim.startTime) / highlightAnim.duration);
    const pulse = Math.sin(t * Math.PI) * 0.22;
    highlightAnim.items.forEach(({ mat, origEmissive, origInt }) => {
      if (t >= 1) {
        mat.emissive.copy(origEmissive);
        mat.emissiveIntensity = origInt;
      } else {
        mat.emissive.set('#76A832');
        mat.emissiveIntensity = pulse;
      }
    });
    if (t >= 1) highlightAnim = null;
  }

  controls.update();
  clampCameraInsideRoom();
  renderer.render(scene, camera);
}

// ==========================================================================
// 12. BAŞLATMA VE QA ERİŞİM ARAYÜZÜ
// ==========================================================================
async function initShowroom() {
  buildConfiguratorUI();

  try {
    const resp = await fetch(CATALOG_URL, { cache: 'no-cache' });
    if (resp.ok) {
      catalogData = normalizeCatalogData(await resp.json());
    } else {
      catalogData = normalizeCatalogData(FALLBACK_CATALOG);
    }
  } catch (err) {
    console.warn('katalog_haritasi.json okunamadı, yerleşik katalog kullanılıyor:', err);
    catalogData = normalizeCatalogData(FALLBACK_CATALOG);
  }

  renderCatalogSelectorUI();

  const params = new URLSearchParams(window.location.search);
  const paramColRaw = params.get('koleksiyon');
  const paramCol = paramColRaw ? normalizeCollectionSlug(paramColRaw) : null;
  const paramOda = params.get('oda');

  const activeMevcut = catalogData['mevcut-odalar'] || [];
  const activeColKeys = Object.keys(catalogData.koleksiyonlar || {});

  if (paramCol && catalogData.koleksiyonlar && catalogData.koleksiyonlar[paramCol]) {
    const rt = normalizeRoomTypeKey(paramOda) || 'salon';
    await loadCollectionRoom(paramCol, rt);
  } else if (paramOda && activeMevcut.some((m) => m.legacy_param === paramOda || m.id === paramOda)) {
    await loadRoom(paramOda);
  } else if (activeMevcut.length > 0) {
    await loadRoom(activeMevcut[0].legacy_param || activeMevcut[0].id);
  } else if (activeColKeys.length > 0) {
    // Drive-First: hazır mevcut-oda yoksa Drive'daki ilk aktif koleksiyonun ilk hazır odasını aç
    let chosenCol = activeColKeys[0];
    let chosenRt = 'salon';
    for (const slug of activeColKeys) {
      const readyRt = ['salon', 'kose-salon', 'yemek', 'yatak'].find((rt) => hasRoomModels(slug, rt));
      if (readyRt) {
        chosenCol = slug;
        chosenRt = readyRt;
        break;
      }
    }
    await loadCollectionRoom(chosenCol, chosenRt);
  }
}

initShowroom();
requestAnimationFrame(animate);

window.Inci3D = {
  getState: () => ({
    activeScene: activeSceneKey,
    activeCollection: activeCollectionSlug,
    activeRoomType,
    selectedFurniture: selectedFurnitureId,
    furnitureList: activeFurnitureItems.map((f) => ({ id: f.id, ad: f.ad, tur: f.tur, isModular: f.isModular })),
    cameraPos: camera.position.toArray().map((n) => Number(n.toFixed(2))),
    targetPos: controls.target.toArray().map((n) => Number(n.toFixed(2))),
    distance: Number(camera.position.distanceTo(controls.target).toFixed(2)),
    activePbrSlot,
    activePbrFabricId,
    selectedColors: {
      mainFabric: selectedColors.mainFabric ? selectedColors.mainFabric.name : null,
      cushionFabric: selectedColors.cushionFabric ? selectedColors.cushionFabric.name : null,
      woodBronze: selectedColors.woodBronze ? selectedColors.woodBronze.name : null
    }
  }),
  getCatalog: () => catalogData,
  loadRoom,
  loadCollectionRoom,
  selectFurniture,
  applyPbrFabric,
  setCameraPreset,
  applyColorGroup,
  resetAllColors
};
