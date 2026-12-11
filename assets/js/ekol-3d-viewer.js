/* ==========================================================================
   İNCİ HOME — EKOL 3D ODA GÖRÜNTÜLEYİCİ & CANLI RENK KONFİGÜRATÖRÜ
   - Draco sıkıştırmalı GLB yükleme (DRACOLoader)
   - Tam kapalı oda içi OrbitControls sınırları (duvar/zemin/tavan koruması)
   - ACESFilmicToneMapping + RoomEnvironment iç mekan aydınlatması
   - Canlı materyal slot renk değiştirme (Kumas_Ana, Kumas_Kombin,
     Ahsap_Baza, Masa_Tabla, Ayak_Materyal)
   ========================================================================== */

import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

// ==========================================================================
// 1. SAHNE VE KAMERA YAPILANDIRMASI
// ==========================================================================
const ROOMS = {
  oturma: {
    id: 'oturma',
    title: 'Ekol Oturma Odası',
    subtitle: '3+3+1+1 Salon Kurgusu · 360° İç Mekan',
    glbUrl: 'public/models/ekol/ekol_oturma_odasi.glb',
    hasCushions: true,
    // 6.20 m x 5.80 m x 3.20 m kapalı oda içi kamera güvenli kutusu
    bounds: { minX: -2.72, maxX: 2.72, minY: 0.38, maxY: 2.72, minZ: -2.50, maxZ: 2.50 },
    presets: [
      { id: 'genel', label: 'Genel Salon', pos: [1.95, 1.48, 2.25], target: [0.0, 0.70, 0.0] },
      { id: 'kanepe', label: "3'lü Kanepe", pos: [0.95, 1.18, 0.85], target: [-0.75, 0.62, -1.25] },
      { id: 'berjer', label: 'Berjer & Sehpa', pos: [-0.90, 1.22, 1.65], target: [0.85, 0.56, -0.10] }
    ]
  },
  yemek: {
    id: 'yemek',
    title: 'Ekol Yemek Odası',
    subtitle: 'Masa, 6 Sandalye, Konsol & Ayna · 360° İç Mekan',
    glbUrl: 'public/models/ekol/ekol_yemek_odasi.glb',
    hasCushions: false,
    bounds: { minX: -2.72, maxX: 2.72, minY: 0.38, maxY: 2.72, minZ: -2.50, maxZ: 2.50 },
    presets: [
      { id: 'genel', label: 'Genel Yemek Odası', pos: [1.95, 1.50, 2.25], target: [0.0, 0.70, 0.0] },
      { id: 'masa', label: 'Masa & Sandalyeler', pos: [-1.72, 1.32, 1.55], target: [0.0, 0.68, 0.15] },
      { id: 'konsol', label: 'Konsol & Ayna', pos: [0.85, 1.32, 0.35], target: [0.0, 1.00, -2.30] }
    ]
  }
};

// ==========================================================================
// 2. CANLI RENK VE YÜZEY PALETLERİ
// ==========================================================================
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
    slots: ['Ahsap_Baza', 'Masa_Tabla', 'Ayak_Materyal'],
    swatches: [
      { id: 'antik-bronz', name: 'Antik Bronz', hex: '#7A6248', roughness: 0.36, metalness: 0.52 },
      { id: 'ceviz', name: 'Ceviz', hex: '#5A3E2B', roughness: 0.56, metalness: 0.08 },
      { id: 'siyah-metal', name: 'Siyah Metal', hex: '#262626', roughness: 0.34, metalness: 0.60 },
      { id: 'acik-mese', name: 'Açık Meşe', hex: '#C2A37E', roughness: 0.58, metalness: 0.05 }
    ]
  }
};

// ==========================================================================
// 3. DOM REFERANSLARI VE DURUM
// ==========================================================================
const canvasWrap = document.getElementById('stageCanvasWrap');
const preloaderEl = document.getElementById('viewerPreloader');
const preloaderTitleEl = document.getElementById('preloaderRoomTitle');
const preloaderFillEl = document.getElementById('preloaderFill');
const preloaderPercentEl = document.getElementById('preloaderPercent');
const preloaderSubEl = document.getElementById('preloaderSub');
const stageRoomBadgeEl = document.getElementById('stageRoomBadge');
const presetsBarEl = document.getElementById('cameraPresetsBar');
const cushionGroupEl = document.getElementById('cushionConfigGroup');
const resetColorsBtn = document.getElementById('resetColorsBtn');

const roomCache = {};
let activeRoomKey = 'oturma';
let activeRoomObject = null;
let loadRequestId = 0;

// Aktif seçili renkler (oda değiştiğinde ortak slotlar korunur)
const selectedColors = {
  mainFabric: null,
  cushionFabric: null,
  woodBronze: null
};

// Kamera yumuşak geçiş animasyonu durumu
let camAnim = null;

// ==========================================================================
// 4. THREE.JS SAHNE, AYDINLATMA VE KAMERA KURULUMU
// ==========================================================================
const scene = new THREE.Scene();
scene.background = new THREE.Color('#EFECE5');

const camera = new THREE.PerspectiveCamera(
  46,
  Math.max(1, canvasWrap.clientWidth) / Math.max(1, canvasWrap.clientHeight),
  0.08,
  40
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
renderer.toneMappingExposure = 1.05;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
canvasWrap.appendChild(renderer.domElement);

// Dengeli iç mekan aydınlatması: RoomEnvironment + yumuşak yönlü iç ışıklar
const pmremGenerator = new THREE.PMREMGenerator(renderer);
const roomEnv = new RoomEnvironment();
scene.environment = pmremGenerator.fromScene(roomEnv, 0.04).texture;
scene.environmentIntensity = 0.72;
roomEnv.dispose();
pmremGenerator.dispose();

const hemiLight = new THREE.HemisphereLight(0xFFFDF7, 0xD9D0C3, 0.68);
hemiLight.position.set(0, 3.1, 0);
scene.add(hemiLight);

const windowKeyLight = new THREE.DirectionalLight(0xFFF8EE, 1.12);
windowKeyLight.position.set(2.5, 2.65, 0.9);
windowKeyLight.castShadow = true;
windowKeyLight.shadow.mapSize.set(1024, 1024);
windowKeyLight.shadow.camera.near = 0.5;
windowKeyLight.shadow.camera.far = 10;
windowKeyLight.shadow.camera.left = -3.4;
windowKeyLight.shadow.camera.right = 3.4;
windowKeyLight.shadow.camera.top = 3.4;
windowKeyLight.shadow.camera.bottom = -3.4;
windowKeyLight.shadow.bias = -0.0005;
scene.add(windowKeyLight);

const fillLight = new THREE.DirectionalLight(0xF6F4EF, 0.45);
fillLight.position.set(-2.2, 2.3, 1.9);
scene.add(fillLight);

const ceilingPointLight = new THREE.PointLight(0xFFF3E2, 0.85, 8.5, 1.4);
ceilingPointLight.position.set(0, 2.82, 0);
scene.add(ceilingPointLight);

// OrbitControls — 4 duvar ve 3.20 m tavan içinde sıkı kilitli kamera kontrolü
const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.dampingFactor = 0.065;
controls.enablePan = false;
controls.rotateSpeed = 0.68;
controls.zoomSpeed = 0.75;
controls.minDistance = 1.4;
controls.maxDistance = 3.4;
controls.minPolarAngle = 0.25;
controls.maxPolarAngle = Math.PI / 2 - 0.04;
controls.target.set(0, 0.70, 0);
controls.update();

// Kullanıcı elle sürüklemeye/yakınlaştırmaya başladığında otomatik preset geçişini durdur
controls.addEventListener('start', () => {
  camAnim = null;
});

// DRACOLoader + GLTFLoader
const dracoLoader = new DRACOLoader();
dracoLoader.setDecoderPath('https://cdn.jsdelivr.net/npm/three@0.160.0/examples/jsm/libs/draco/gltf/');
dracoLoader.setDecoderConfig({ type: 'js' });
dracoLoader.preload();

const gltfLoader = new GLTFLoader();
gltfLoader.setDRACOLoader(dracoLoader);

// ==========================================================================
// 5. PRELOADER VE KAMERA YARDIMCILARI
// ==========================================================================
function setPreloaderProgress(percent, roomTitle, subText) {
  const clamped = Math.max(0, Math.min(100, Math.round(percent)));
  if (preloaderTitleEl && roomTitle) preloaderTitleEl.textContent = roomTitle + ' Yükleniyor';
  if (preloaderFillEl) preloaderFillEl.style.width = clamped + '%';
  if (preloaderPercentEl) preloaderPercentEl.textContent = clamped + '%';
  if (preloaderSubEl && subText) preloaderSubEl.textContent = subText;
}

function showPreloader(roomTitle) {
  setPreloaderProgress(5, roomTitle, 'Draco sıkıştırmalı 3D oda sahnesi hazırlanıyor...');
  if (preloaderEl) preloaderEl.classList.remove('is-hidden');
}

function hidePreloader() {
  setPreloaderProgress(100, null, 'Sahne hazır');
  setTimeout(() => {
    if (preloaderEl) preloaderEl.classList.add('is-hidden');
  }, 220);
}

function clampCameraInsideRoom() {
  const room = ROOMS[activeRoomKey];
  if (!room) return;
  const b = room.bounds;
  camera.position.x = THREE.MathUtils.clamp(camera.position.x, b.minX, b.maxX);
  camera.position.y = THREE.MathUtils.clamp(camera.position.y, b.minY, b.maxY);
  camera.position.z = THREE.MathUtils.clamp(camera.position.z, b.minZ, b.maxZ);
}

function setCameraPreset(presetId, instant = false) {
  const room = ROOMS[activeRoomKey];
  if (!room) return;
  const preset = room.presets.find((p) => p.id === presetId) || room.presets[0];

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

function renderPresetButtons(roomKey) {
  const room = ROOMS[roomKey];
  if (!room || !presetsBarEl) return;
  presetsBarEl.innerHTML = room.presets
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
// 6. MATERYAL SLOT EŞLEŞTİRME VE CANLI RENK UYGULAMA
// ==========================================================================
function matchesSlot(matName, targetSlots) {
  if (!matName) return false;
  return targetSlots.some((slot) => matName === slot || matName.startsWith(slot + '.'));
}

function collectRoomMaterials(root) {
  const map = new Map();
  root.traverse((obj) => {
    if (!obj.isMesh || !obj.material) return;
    obj.castShadow = true;
    obj.receiveShadow = true;
    const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
    mats.forEach((m) => {
      if (m && m.name && !map.has(m)) {
        map.set(m, {
          color: m.color ? m.color.clone() : null,
          roughness: typeof m.roughness === 'number' ? m.roughness : null,
          metalness: typeof m.metalness === 'number' ? m.metalness : null
        });
      }
    });
  });
  return map;
}

function applyColorGroup(groupKey, swatchId) {
  const groupCfg = COLOR_GROUPS[groupKey];
  if (!groupCfg) return 0;
  const swatch = groupCfg.swatches.find((s) => s.id === swatchId);
  if (!swatch) return 0;

  selectedColors[groupKey] = swatch;

  // Arayüz seçili durumunu güncelle
  const container = document.querySelector(`[data-color-group="${groupKey}"]`);
  if (container) {
    container.querySelectorAll('.color-swatch-btn').forEach((btn) => {
      btn.classList.toggle('active', btn.dataset.swatch === swatch.id);
    });
  }
  const labelEl = document.querySelector(`[data-selected-label="${groupKey}"]`);
  if (labelEl) labelEl.textContent = swatch.name;

  if (!activeRoomObject || !activeRoomObject.userData.materialsMap) return 0;

  let updatedCount = 0;
  activeRoomObject.userData.materialsMap.forEach((orig, mat) => {
    if (matchesSlot(mat.name, groupCfg.slots)) {
      if (mat.color) {
        mat.color.set(swatch.hex);
      }
      // Ayak_Materyal metal/bronz dokusunu korurken ahşap bazalarda dengeli pürüzlülük uygula
      if (typeof mat.roughness === 'number') {
        if (mat.name.startsWith('Ayak_Materyal')) {
          mat.roughness = swatch.roughness;
        } else if (groupKey === 'woodBronze') {
          mat.roughness = Math.min(0.68, swatch.roughness + 0.12);
        } else {
          mat.roughness = swatch.roughness;
        }
      }
      if (typeof mat.metalness === 'number') {
        if (mat.name.startsWith('Ayak_Materyal')) {
          mat.metalness = swatch.metalness;
        } else if (groupKey === 'woodBronze') {
          mat.metalness = Math.min(0.32, swatch.metalness * 0.55);
        } else {
          mat.metalness = swatch.metalness;
        }
      }
      mat.needsUpdate = true;
      updatedCount++;
    }
  });

  return updatedCount;
}

function resetAllColors() {
  selectedColors.mainFabric = null;
  selectedColors.cushionFabric = null;
  selectedColors.woodBronze = null;

  document.querySelectorAll('.color-swatch-btn.active').forEach((b) => b.classList.remove('active'));
  document.querySelectorAll('[data-selected-label]').forEach((el) => {
    el.textContent = 'Varsayılan';
  });

  if (activeRoomObject && activeRoomObject.userData.materialsMap) {
    activeRoomObject.userData.materialsMap.forEach((orig, mat) => {
      if (orig.color && mat.color) mat.color.copy(orig.color);
      if (orig.roughness !== null && typeof mat.roughness === 'number') mat.roughness = orig.roughness;
      if (orig.metalness !== null && typeof mat.metalness === 'number') mat.metalness = orig.metalness;
      mat.needsUpdate = true;
    });
  }

  if (window.InciUI) {
    window.InciUI.showToast('Oda renkleri varsayılan haline sıfırlandı');
  }
}

function reapplySelectedColors() {
  Object.keys(selectedColors).forEach((groupKey) => {
    const sw = selectedColors[groupKey];
    if (sw) applyColorGroup(groupKey, sw.id);
  });
}

// Konfigüratör renk butonlarını oluştur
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

  if (resetColorsBtn) {
    resetColorsBtn.addEventListener('click', resetAllColors);
  }
}

// ==========================================================================
// 7. ODA YÜKLEME VE ODA SEÇİCİ
// ==========================================================================
function loadRoom(roomKey) {
  const room = ROOMS[roomKey] || ROOMS.oturma;
  activeRoomKey = room.id;
  const reqId = ++loadRequestId;

  // Sekme ve bilgi rozetlerini güncelle
  document.querySelectorAll('.room-tab').forEach((tab) => {
    const isActive = tab.dataset.room === room.id;
    tab.classList.toggle('active', isActive);
    tab.setAttribute('aria-selected', isActive ? 'true' : 'false');
  });

  if (stageRoomBadgeEl) stageRoomBadgeEl.textContent = room.title;
  if (cushionGroupEl) cushionGroupEl.classList.toggle('is-hidden', !room.hasCushions);

  renderPresetButtons(room.id);

  // Önbellekte varsa anında geçiş yap
  if (roomCache[room.id]) {
    if (activeRoomObject) scene.remove(activeRoomObject);
    activeRoomObject = roomCache[room.id];
    scene.add(activeRoomObject);
    reapplySelectedColors();
    setCameraPreset('genel', true);
    hidePreloader();
    return;
  }

  showPreloader(room.title);

  // İndirme ilerlemesini akıcı göstermek için yedek kademeli animasyon
  let visualProgress = 8;
  const fallbackTimer = setInterval(() => {
    if (reqId !== loadRequestId) {
      clearInterval(fallbackTimer);
      return;
    }
    if (visualProgress < 88) {
      visualProgress += 4;
      setPreloaderProgress(visualProgress, room.title);
    }
  }, 120);

  gltfLoader.load(
    room.glbUrl,
    (gltf) => {
      clearInterval(fallbackTimer);
      if (reqId !== loadRequestId) return;

      const root = gltf.scene;
      root.userData.materialsMap = collectRoomMaterials(root);
      roomCache[room.id] = root;

      if (activeRoomObject) scene.remove(activeRoomObject);
      activeRoomObject = root;
      scene.add(activeRoomObject);

      reapplySelectedColors();
      setCameraPreset('genel', true);
      renderer.render(scene, camera);
      hidePreloader();
    },
    (xhr) => {
      if (reqId !== loadRequestId) return;
      if (xhr && xhr.lengthComputable && xhr.total > 0) {
        const pct = Math.min(96, Math.round((xhr.loaded / xhr.total) * 95));
        visualProgress = Math.max(visualProgress, pct);
        setPreloaderProgress(visualProgress, room.title, '3D geometri ve materyaller çözülüyor...');
      }
    },
    (err) => {
      clearInterval(fallbackTimer);
      if (reqId !== loadRequestId) return;
      console.error('3D oda yükleme hatası:', err);
      setPreloaderProgress(0, room.title, 'Model yüklenemedi. Lütfen sayfayı yenileyin.');
    }
  );
}

// Sekme butonları
document.querySelectorAll('.room-tab').forEach((tab) => {
  tab.addEventListener('click', () => {
    const key = tab.dataset.room;
    if (key && key !== activeRoomKey) {
      loadRoom(key);
      try {
        const url = new URL(window.location.href);
        url.searchParams.set('oda', key);
        window.history.replaceState({}, '', url.toString());
      } catch (e) {}
    }
  });
});

// ==========================================================================
// 8. BOYUTLANDIRMA VE RENDER DÖNGÜSÜ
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

  controls.update();
  clampCameraInsideRoom();
  renderer.render(scene, camera);
}

// ==========================================================================
// 9. BAŞLATMA VE QA ERİŞİM ARAYÜZÜ
// ==========================================================================
buildConfiguratorUI();

const initialParam = new URLSearchParams(window.location.search).get('oda');
const initialRoom = initialParam === 'yemek' ? 'yemek' : 'oturma';
loadRoom(initialRoom);
requestAnimationFrame(animate);

window.Inci3D = {
  getState: () => ({
    activeRoom: activeRoomKey,
    cameraPos: camera.position.toArray().map((n) => Number(n.toFixed(2))),
    targetPos: controls.target.toArray().map((n) => Number(n.toFixed(2))),
    distance: Number(camera.position.distanceTo(controls.target).toFixed(2)),
    minDistance: controls.minDistance,
    maxDistance: controls.maxDistance,
    minPolarAngle: controls.minPolarAngle,
    maxPolarAngle: Number(controls.maxPolarAngle.toFixed(3)),
    selectedColors: {
      mainFabric: selectedColors.mainFabric ? selectedColors.mainFabric.name : null,
      cushionFabric: selectedColors.cushionFabric ? selectedColors.cushionFabric.name : null,
      woodBronze: selectedColors.woodBronze ? selectedColors.woodBronze.name : null
    },
    loadedMaterials: activeRoomObject && activeRoomObject.userData.materialsMap
      ? Array.from(activeRoomObject.userData.materialsMap.keys()).map((m) => ({
          name: m.name,
          color: m.color ? '#' + m.color.getHexString().toUpperCase() : null
        }))
      : []
  }),
  loadRoom,
  setCameraPreset,
  applyColorGroup,
  resetAllColors
};
