/* ==========================================================================
   İNCİ HOME — PROSEDÜREL 360° MİMARİ ODA KABUĞU VE AYDINLATMA MOTORU
   - Yarım kalan Velar Oturma Odası sahnesinin eksik duvar, zemin, tavan,
     pencere/perde, halı, boiserie duvar çıtası, avize, lambader, TV duvarı
     ve aydınlatma elemanlarını tamamlar.
   - Modüler koleksiyon odaları (salon, kose-salon, yemek, yatak) için
     iç mimar ölçülerinde tam kapalı 360° lüks showroom mimarisi üretir.
   ========================================================================== */

import * as THREE from 'three';

// ==========================================================================
// 1. PROSEDÜREL PBR DOKU ÜRETİCİLERİ (PARKE, DUVAR SIVASI, DOKUMA HALI)
// ==========================================================================
const textureCache = {};

function createWoodParquetTextures(style = 'warm-oak') {
  const key = 'parquet_' + style;
  if (textureCache[key]) return textureCache[key];

  const size = 512;
  const colorCanvas = document.createElement('canvas');
  colorCanvas.width = size;
  colorCanvas.height = size;
  const ctx = colorCanvas.getContext('2d');

  const roughCanvas = document.createElement('canvas');
  roughCanvas.width = size;
  roughCanvas.height = size;
  const rctx = roughCanvas.getContext('2d');

  const palette = style === 'soft-oak'
    ? ['#D9C5A8', '#D1BC9D', '#DFCCB2', '#CBB596']
    : ['#C8AE8A', '#BE9F79', '#D0B795', '#B5956F'];

  const planksY = 8;
  const plankH = size / planksY;
  const planksX = 2;
  const plankW = size / planksX;

  ctx.fillStyle = palette[0];
  ctx.fillRect(0, 0, size, size);
  rctx.fillStyle = '#B8B8B8';
  rctx.fillRect(0, 0, size, size);

  for (let row = 0; row < planksY; row++) {
    const offsetX = (row % 2) * (plankW * 0.5);
    for (let col = -1; col <= planksX; col++) {
      const x = col * plankW + offsetX;
      const y = row * plankH;
      const baseColor = palette[(row * 3 + col + 8) % palette.length];
      ctx.fillStyle = baseColor;
      ctx.fillRect(x, y, plankW, plankH);

      // İnce ahşap damarları
      ctx.strokeStyle = 'rgba(92, 66, 40, 0.08)';
      ctx.lineWidth = 1;
      for (let g = 0; g < 9; g++) {
        const gy = y + (g + 0.5) * (plankH / 9);
        ctx.beginPath();
        ctx.moveTo(x, gy);
        ctx.bezierCurveTo(
          x + plankW * 0.33, gy + Math.sin(row + g) * 2.5,
          x + plankW * 0.66, gy - Math.cos(col + g) * 2.5,
          x + plankW, gy
        );
        ctx.stroke();
      }

      // Parke derz çizgisi
      ctx.strokeStyle = 'rgba(72, 52, 32, 0.22)';
      ctx.lineWidth = 1.5;
      ctx.strokeRect(x + 0.5, y + 0.5, plankW - 1, plankH - 1);

      // Roughness varyasyonu
      const rv = 155 + ((row * 17 + col * 31) % 32);
      rctx.fillStyle = `rgb(${rv},${rv},${rv})`;
      rctx.fillRect(x + 1, y + 1, plankW - 2, plankH - 2);
      rctx.strokeStyle = 'rgb(235,235,235)';
      rctx.strokeRect(x + 0.5, y + 0.5, plankW - 1, plankH - 1);
    }
  }

  const map = new THREE.CanvasTexture(colorCanvas);
  map.colorSpace = THREE.SRGBColorSpace;
  map.wrapS = THREE.RepeatWrapping;
  map.wrapT = THREE.RepeatWrapping;
  map.repeat.set(4, 4);
  map.anisotropy = 8;

  const roughnessMap = new THREE.CanvasTexture(roughCanvas);
  roughnessMap.wrapS = THREE.RepeatWrapping;
  roughnessMap.wrapT = THREE.RepeatWrapping;
  roughnessMap.repeat.set(4, 4);

  textureCache[key] = { map, roughnessMap };
  return textureCache[key];
}

function createRugTexture(baseHex = '#E6DFD3') {
  const key = 'rug_' + baseHex;
  if (textureCache[key]) return textureCache[key];

  const size = 256;
  const canvas = document.createElement('canvas');
  canvas.width = size;
  canvas.height = size;
  const ctx = canvas.getContext('2d');

  ctx.fillStyle = baseHex;
  ctx.fillRect(0, 0, size, size);

  // Yumuşak dokuma bukle/halı deseni
  for (let y = 0; y < size; y += 3) {
    for (let x = 0; x < size; x += 3) {
      const n = ((x * 37 + y * 73) % 19) - 9;
      ctx.fillStyle = n > 0 ? `rgba(255,255,255,${n * 0.008})` : `rgba(80,68,54,${-n * 0.008})`;
      ctx.fillRect(x, y, 2, 2);
    }
  }

  // İnce geometrik kenar bordürü
  ctx.strokeStyle = 'rgba(130, 114, 94, 0.25)';
  ctx.lineWidth = 4;
  ctx.strokeRect(10, 10, size - 20, size - 20);

  const map = new THREE.CanvasTexture(canvas);
  map.colorSpace = THREE.SRGBColorSpace;
  map.wrapS = THREE.RepeatWrapping;
  map.wrapT = THREE.RepeatWrapping;
  map.repeat.set(3, 3);

  textureCache[key] = map;
  return map;
}

// ==========================================================================
// 2. YARDIMCI MİMARİ BİLEŞENLER
// ==========================================================================
function addBoiserieWall(group, wallWidth, wallHeight, material, trimMaterial, position, rotationY) {
  const wallGroup = new THREE.Group();
  wallGroup.name = 'Boiserie_Duvar';
  wallGroup.position.set(position[0], position[1], position[2]);
  wallGroup.rotation.y = rotationY;

  // Ana duvar yüzeyi (iç yüze bakar, +Z yönüne bakan düzlem)
  const wallGeo = new THREE.PlaneGeometry(wallWidth, wallHeight);
  const wallMesh = new THREE.Mesh(wallGeo, material);
  wallMesh.position.set(0, wallHeight / 2, 0);
  wallMesh.receiveShadow = true;
  wallGroup.add(wallMesh);

  // Süpürgelik (skirting board)
  const skirt = new THREE.Mesh(
    new THREE.BoxGeometry(wallWidth, 0.11, 0.025),
    trimMaterial
  );
  skirt.position.set(0, 0.055, 0.012);
  skirt.receiveShadow = true;
  wallGroup.add(skirt);

  // Tavan kartonpiyer bandı
  const crown = new THREE.Mesh(
    new THREE.BoxGeometry(wallWidth, 0.09, 0.04),
    trimMaterial
  );
  crown.position.set(0, wallHeight - 0.045, 0.02);
  wallGroup.add(crown);

  // Klasik-modern boiserie çıta çerçeveleri
  const panelCount = Math.max(3, Math.round(wallWidth / 1.45));
  const marginX = 0.28;
  const gap = 0.20;
  const usableW = wallWidth - marginX * 2 - gap * (panelCount - 1);
  const panelW = usableW / panelCount;
  const frameBottom = 0.88;
  const frameTop = wallHeight - 0.38;
  const frameH = frameTop - frameBottom;
  const barT = 0.032;
  const barD = 0.018;

  for (let i = 0; i < panelCount; i++) {
    const cx = -wallWidth / 2 + marginX + panelW / 2 + i * (panelW + gap);
    const cy = frameBottom + frameH / 2;

    const topBar = new THREE.Mesh(new THREE.BoxGeometry(panelW, barT, barD), trimMaterial);
    topBar.position.set(cx, frameTop, barD / 2);
    wallGroup.add(topBar);

    const botBar = new THREE.Mesh(new THREE.BoxGeometry(panelW, barT, barD), trimMaterial);
    botBar.position.set(cx, frameBottom, barD / 2);
    wallGroup.add(botBar);

    const leftBar = new THREE.Mesh(new THREE.BoxGeometry(barT, frameH, barD), trimMaterial);
    leftBar.position.set(cx - panelW / 2 + barT / 2, cy, barD / 2);
    wallGroup.add(leftBar);

    const rightBar = new THREE.Mesh(new THREE.BoxGeometry(barT, frameH, barD), trimMaterial);
    rightBar.position.set(cx + panelW / 2 - barT / 2, cy, barD / 2);
    wallGroup.add(rightBar);
  }

  group.add(wallGroup);
  return wallGroup;
}

function addWindowWall(group, wallWidth, wallHeight, wallMat, trimMat, position, rotationY) {
  const winGroup = new THREE.Group();
  winGroup.name = 'Pencere_Cephe';
  winGroup.position.set(position[0], position[1], position[2]);
  winGroup.rotation.y = rotationY;

  const winW = Math.min(wallWidth * 0.62, 3.6);
  const winH = wallHeight - 0.55;
  const sideW = (wallWidth - winW) / 2;

  // Sol & sağ duvar kolonları
  const leftCol = new THREE.Mesh(new THREE.PlaneGeometry(sideW, wallHeight), wallMat);
  leftCol.position.set(-wallWidth / 2 + sideW / 2, wallHeight / 2, 0);
  leftCol.receiveShadow = true;
  winGroup.add(leftCol);

  const rightCol = new THREE.Mesh(new THREE.PlaneGeometry(sideW, wallHeight), wallMat);
  rightCol.position.set(wallWidth / 2 - sideW / 2, wallHeight / 2, 0);
  rightCol.receiveShadow = true;
  winGroup.add(rightCol);

  // Üst kiriş & alt parapet
  const topBeamH = 0.35;
  const topBeam = new THREE.Mesh(new THREE.PlaneGeometry(winW, topBeamH), wallMat);
  topBeam.position.set(0, wallHeight - topBeamH / 2, 0);
  winGroup.add(topBeam);

  const sillH = 0.20;
  const sill = new THREE.Mesh(new THREE.PlaneGeometry(winW, sillH), wallMat);
  sill.position.set(0, sillH / 2, 0);
  winGroup.add(sill);

  // Aydınlık gün ışığı pencere camı (dış cephe parlaklığı)
  const glassMat = new THREE.MeshStandardMaterial({
    color: '#FFFDF8',
    emissive: '#FFF9EE',
    emissiveIntensity: 0.72,
    roughness: 0.15,
    metalness: 0.05
  });
  const glass = new THREE.Mesh(new THREE.PlaneGeometry(winW, winH), glassMat);
  glass.position.set(0, sillH + winH / 2, -0.04);
  winGroup.add(glass);

  // Antrasit/bronz doğrama çerçeveleri
  const frameMat = new THREE.MeshStandardMaterial({
    color: '#3A3530',
    roughness: 0.42,
    metalness: 0.55
  });
  const frameDepth = 0.07;
  const mullions = [-winW / 2, -winW / 6, winW / 6, winW / 2];
  mullions.forEach((mx) => {
    const bar = new THREE.Mesh(new THREE.BoxGeometry(0.055, winH, frameDepth), frameMat);
    bar.position.set(mx, sillH + winH / 2, 0.01);
    winGroup.add(bar);
  });
  [sillH, sillH + winH].forEach((my) => {
    const hbar = new THREE.Mesh(new THREE.BoxGeometry(winW + 0.06, 0.06, frameDepth), frameMat);
    hbar.position.set(0, my, 0.01);
    winGroup.add(hbar);
  });

  // Keten tül & fon perdeler (sol ve sağ kenarlarda yumuşak kıvrımlı şeritler)
  const sheerMat = new THREE.MeshStandardMaterial({
    color: '#FBF9F5',
    roughness: 0.92,
    metalness: 0.0,
    transparent: true,
    opacity: 0.42,
    side: THREE.DoubleSide
  });
  const sheer = new THREE.Mesh(new THREE.PlaneGeometry(winW + 0.25, wallHeight - 0.18), sheerMat);
  sheer.position.set(0, (wallHeight - 0.18) / 2 + 0.04, 0.09);
  winGroup.add(sheer);

  const drapeMat = new THREE.MeshStandardMaterial({
    color: '#D5CBBF',
    roughness: 0.88,
    metalness: 0.0
  });
  const drapeW = Math.max(0.42, sideW * 0.45);
  [-1, 1].forEach((side) => {
    for (let f = 0; f < 3; f++) {
      const fold = new THREE.Mesh(
        new THREE.CylinderGeometry(0.075, 0.085, wallHeight - 0.14, 12),
        drapeMat
      );
      const baseX = side * (winW / 2 + drapeW * 0.25) - side * (f * 0.10);
      fold.position.set(baseX, (wallHeight - 0.14) / 2 + 0.04, 0.14 + (f % 2) * 0.02);
      fold.castShadow = true;
      winGroup.add(fold);
    }
  });

  // Süpürgelik
  const skirt = new THREE.Mesh(new THREE.BoxGeometry(wallWidth, 0.11, 0.025), trimMat);
  skirt.position.set(0, 0.055, 0.012);
  winGroup.add(skirt);

  group.add(winGroup);
  return winGroup;
}

function addTvFeatureWall(group, wallWidth, wallHeight, wallMat, trimMat, position, rotationY) {
  const tvWall = addBoiserieWall(group, wallWidth, wallHeight, wallMat, trimMat, position, rotationY);
  tvWall.name = 'TV_Duvari';

  // Dikey sıcak ceviz ahşap akustik çıtalar + mermer dokulu TV panosu
  const slatMat = new THREE.MeshStandardMaterial({
    color: '#7B5B40',
    roughness: 0.60,
    metalness: 0.06
  });
  const panelMat = new THREE.MeshStandardMaterial({
    color: '#EFECE6',
    roughness: 0.35,
    metalness: 0.04
  });

  const featureW = Math.min(2.90, wallWidth * 0.48);
  const featureH = wallHeight - 0.48;
  const centerPanel = new THREE.Mesh(new THREE.BoxGeometry(featureW * 0.68, featureH, 0.04), panelMat);
  centerPanel.position.set(0, 0.24 + featureH / 2, 0.025);
  centerPanel.receiveShadow = true;
  tvWall.add(centerPanel);

  // Sol ve sağ akustik çıtalar
  const sideSlatCount = 6;
  [-1, 1].forEach((side) => {
    const startX = side * (featureW * 0.34 + 0.06);
    for (let i = 0; i < sideSlatCount; i++) {
      const slat = new THREE.Mesh(new THREE.BoxGeometry(0.032, featureH, 0.035), slatMat);
      slat.position.set(startX + side * (i * 0.068), 0.24 + featureH / 2, 0.022);
      tvWall.add(slat);
    }
  });

  // İnce çerçeveli modern duvar TV ekranı
  const tvFrame = new THREE.Mesh(
    new THREE.BoxGeometry(1.48, 0.86, 0.035),
    new THREE.MeshStandardMaterial({ color: '#18191B', roughness: 0.25, metalness: 0.45 })
  );
  tvFrame.position.set(0, 1.32, 0.062);
  tvFrame.castShadow = true;
  tvWall.add(tvFrame);

  const tvScreen = new THREE.Mesh(
    new THREE.PlaneGeometry(1.42, 0.80),
    new THREE.MeshStandardMaterial({ color: '#101215', roughness: 0.14, metalness: 0.25 })
  );
  tvScreen.position.set(0, 1.32, 0.081);
  tvWall.add(tvScreen);

  return tvWall;
}

function addCeilingAndChandelier(group, width, depth, height, centerX, centerZ, roomType) {
  const ceilGroup = new THREE.Group();
  ceilGroup.name = 'Tavan_ve_Aydinlatma';

  const ceilingMat = new THREE.MeshStandardMaterial({
    color: '#FAF8F4',
    roughness: 0.90,
    metalness: 0.0
  });

  // Ana tavan düzlemi
  const ceiling = new THREE.Mesh(new THREE.PlaneGeometry(width, depth), ceilingMat);
  ceiling.rotation.x = Math.PI / 2;
  ceiling.position.set(centerX, height, centerZ);
  ceilGroup.add(ceiling);

  // Gizli ışık (cove) alçıpan havuzu
  const coveW = width - 0.85;
  const coveD = depth - 0.85;
  const coveLipMat = new THREE.MeshStandardMaterial({ color: '#F5F2EC', roughness: 0.88 });
  const ledMat = new THREE.MeshStandardMaterial({
    color: '#FFF6E5',
    emissive: '#FFE8BF',
    emissiveIntensity: 1.35,
    roughness: 0.3
  });

  const borders = [
    { w: coveW, d: 0.08, x: centerX, z: centerZ - coveD / 2 },
    { w: coveW, d: 0.08, x: centerX, z: centerZ + coveD / 2 },
    { w: 0.08, d: coveD, x: centerX - coveW / 2, z: centerZ },
    { w: 0.08, d: coveD, x: centerX + coveW / 2, z: centerZ }
  ];
  borders.forEach((b) => {
    const lip = new THREE.Mesh(new THREE.BoxGeometry(b.w, 0.09, b.d), coveLipMat);
    lip.position.set(b.x, height - 0.045, b.z);
    ceilGroup.add(lip);

    const led = new THREE.Mesh(
      new THREE.BoxGeometry(Math.max(0.03, b.w - 0.04), 0.018, Math.max(0.03, b.d - 0.04)),
      ledMat
    );
    led.position.set(b.x, height - 0.092, b.z);
    ceilGroup.add(led);
  });

  // Modern bronz halkalı sarkıt avize
  const bronzeMat = new THREE.MeshStandardMaterial({
    color: '#8B7152',
    roughness: 0.32,
    metalness: 0.72
  });
  const glowGlassMat = new THREE.MeshStandardMaterial({
    color: '#FFF9EC',
    emissive: '#FFEBC8',
    emissiveIntensity: 1.5,
    roughness: 0.2
  });

  const chandelier = new THREE.Group();
  chandelier.name = 'Modern_Avize';
  chandelier.position.set(centerX, height, centerZ);

  const canopy = new THREE.Mesh(new THREE.CylinderGeometry(0.14, 0.14, 0.03, 24), bronzeMat);
  canopy.position.y = -0.015;
  chandelier.add(canopy);

  const rod = new THREE.Mesh(new THREE.CylinderGeometry(0.008, 0.008, 0.56, 12), bronzeMat);
  rod.position.y = -0.29;
  chandelier.add(rod);

  if (roomType === 'yemek') {
    // Yemek masası üzeri lineer modern avize
    const bar = new THREE.Mesh(new THREE.BoxGeometry(1.15, 0.035, 0.045), bronzeMat);
    bar.position.y = -0.58;
    chandelier.add(bar);
    [-0.42, 0, 0.42].forEach((gx) => {
      const globe = new THREE.Mesh(new THREE.SphereGeometry(0.095, 20, 16), glowGlassMat);
      globe.position.set(gx, -0.66, 0);
      chandelier.add(globe);
    });
  } else {
    // Salon / Yatak odası çift halkalı modern avize
    const ringOuter = new THREE.Mesh(new THREE.TorusGeometry(0.42, 0.018, 14, 48), bronzeMat);
    ringOuter.rotation.x = Math.PI / 2;
    ringOuter.position.y = -0.56;
    chandelier.add(ringOuter);

    const ringGlow = new THREE.Mesh(new THREE.TorusGeometry(0.40, 0.012, 12, 48), glowGlassMat);
    ringGlow.rotation.x = Math.PI / 2;
    ringGlow.position.y = -0.575;
    chandelier.add(ringGlow);

    const ringInner = new THREE.Mesh(new THREE.TorusGeometry(0.24, 0.014, 12, 36), bronzeMat);
    ringInner.rotation.x = Math.PI / 2;
    ringInner.position.y = -0.66;
    chandelier.add(ringInner);
  }

  ceilGroup.add(chandelier);
  group.add(ceilGroup);
}

function addDecorAccents(group, x, z, floorY = 0) {
  // Köşe tripod lambader
  const lamp = new THREE.Group();
  lamp.name = 'Kose_Lambader';
  lamp.position.set(x, floorY, z);

  const metalMat = new THREE.MeshStandardMaterial({ color: '#4B4138', roughness: 0.4, metalness: 0.65 });
  const shadeMat = new THREE.MeshStandardMaterial({
    color: '#F5EFE4',
    emissive: '#FFE8C2',
    emissiveIntensity: 0.45,
    roughness: 0.85,
    side: THREE.DoubleSide
  });

  const base = new THREE.Mesh(new THREE.CylinderGeometry(0.18, 0.20, 0.025, 24), metalMat);
  base.position.y = 0.0125;
  base.castShadow = true;
  lamp.add(base);

  const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.014, 0.016, 1.48, 12), metalMat);
  pole.position.y = 0.75;
  pole.castShadow = true;
  lamp.add(pole);

  const shade = new THREE.Mesh(new THREE.CylinderGeometry(0.17, 0.23, 0.28, 24, 1, true), shadeMat);
  shade.position.y = 1.54;
  lamp.add(shade);

  group.add(lamp);
}

function addMinimalCoffeeTable(group, pos) {
  // Velar Oturma Odası için eksik orta sehpa tamamlayıcısı (sıfır çarpışma, Ahsap_Baza + Masa_Tabla slotlu)
  const table = new THREE.Group();
  table.name = 'Velar_Orta_Sehpa';
  table.position.set(pos[0], pos[1], pos[2]);

  const topMat = new THREE.MeshStandardMaterial({
    name: 'Masa_Tabla',
    color: '#EFEAE2',
    roughness: 0.28,
    metalness: 0.05
  });
  const baseMat = new THREE.MeshStandardMaterial({
    name: 'Ahsap_Baza',
    color: '#8C6C4F',
    roughness: 0.52,
    metalness: 0.08
  });

  // Oval/yuvarlak çift katlı modern orta sehpa
  const mainTop = new THREE.Mesh(new THREE.CylinderGeometry(0.54, 0.54, 0.036, 40), topMat);
  mainTop.position.set(-0.12, 0.36, 0.0);
  mainTop.castShadow = true;
  mainTop.receiveShadow = true;
  table.add(mainTop);

  const mainBase = new THREE.Mesh(new THREE.CylinderGeometry(0.28, 0.34, 0.34, 32), baseMat);
  mainBase.position.set(-0.12, 0.17, 0.0);
  mainBase.castShadow = true;
  mainBase.receiveShadow = true;
  table.add(mainBase);

  // Tamamlayıcı alçak yan modül
  const subTop = new THREE.Mesh(new THREE.CylinderGeometry(0.36, 0.36, 0.032, 36), baseMat);
  subTop.position.set(0.46, 0.29, 0.16);
  subTop.castShadow = true;
  subTop.receiveShadow = true;
  table.add(subTop);

  const subBase = new THREE.Mesh(new THREE.CylinderGeometry(0.18, 0.22, 0.27, 28), topMat);
  subBase.position.set(0.46, 0.135, 0.16);
  subBase.castShadow = true;
  subBase.receiveShadow = true;
  table.add(subBase);

  group.add(table);
  return table;
}

// ==========================================================================
// 3. ANA MİMARİ KABUK OLUŞTURUCU (VELAR + 4 STANDART ODA TİPİ)
// ==========================================================================
export function buildArchitecturalRoomShell(config = {}, roomType = 'salon') {
  const width = config.width || 6.40;
  const depth = config.depth || 5.80;
  const height = config.height || 3.20;
  const [cx, cy, cz] = config.center || [0, 0, 0];

  const shell = new THREE.Group();
  shell.name = 'Mimari_Oda_Kabugu';
  shell.userData.isArchitecture = true;

  // 1) Ahşap Parke Zemin
  const parquet = createWoodParquetTextures(config.floorStyle || 'warm-oak');
  const floorMat = new THREE.MeshStandardMaterial({
    name: 'Zemin_Materyal',
    map: parquet.map,
    roughnessMap: parquet.roughnessMap,
    roughness: 0.72,
    metalness: 0.04
  });
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(width, depth), floorMat);
  floor.name = 'Zemin';
  floor.rotation.x = -Math.PI / 2;
  floor.position.set(cx, cy - 0.002, cz);
  floor.receiveShadow = true;
  shell.add(floor);

  // 2) Dokuma Salon / Oda Halısı
  if (config.rug) {
    const rugMap = createRugTexture(config.rug.color || '#E8E2D7');
    const rugMat = new THREE.MeshStandardMaterial({
      name: 'Hali_Materyal',
      map: rugMap,
      roughness: 0.94,
      metalness: 0.0
    });
    const rug = new THREE.Mesh(
      new THREE.BoxGeometry(config.rug.width, 0.012, config.rug.depth),
      rugMat
    );
    rug.name = 'Oda_Halisi';
    rug.position.set(config.rug.x ?? cx, cy + 0.004, config.rug.z ?? cz);
    rug.receiveShadow = true;
    shell.add(rug);
  }

  // 3) 4 Kapalı Duvar (Arka -Z, Ön +Z, Sol -X, Sağ +X)
  const wallMat = new THREE.MeshStandardMaterial({
    name: 'Duvar_Materyal',
    color: config.wallColor || '#F4F0E9',
    roughness: 0.90,
    metalness: 0.0
  });
  const accentWallMat = new THREE.MeshStandardMaterial({
    name: 'Vurgu_Duvar_Materyal',
    color: config.accentWallColor || '#E9E2D7',
    roughness: 0.88,
    metalness: 0.0
  });
  const trimMat = new THREE.MeshStandardMaterial({
    name: 'Duvar_Cita_Materyal',
    color: '#F8F6F1',
    roughness: 0.78,
    metalness: 0.0
  });

  const walls = [
    { key: 'back',  w: width, pos: [cx, cy, cz - depth / 2], rotY: 0 },
    { key: 'front', w: width, pos: [cx, cy, cz + depth / 2], rotY: Math.PI },
    { key: 'left',  w: depth, pos: [cx - width / 2, cy, cz], rotY: Math.PI / 2 },
    { key: 'right', w: depth, pos: [cx + width / 2, cy, cz], rotY: -Math.PI / 2 }
  ];

  const windowWallKey = config.windowWall || 'right';
  const tvWallKey = config.tvWall || 'front';
  const consoleWallKey = config.consoleWall || 'back';

  walls.forEach((w) => {
    if (w.key === windowWallKey) {
      addWindowWall(shell, w.w, height, wallMat, trimMat, w.pos, w.rotY);
    } else if (w.key === tvWallKey && tvWallKey !== 'none') {
      addTvFeatureWall(shell, w.w, height, wallMat, trimMat, w.pos, w.rotY);
    } else if (w.key === consoleWallKey) {
      addBoiserieWall(shell, w.w, height, accentWallMat, trimMat, w.pos, w.rotY);
    } else {
      addBoiserieWall(shell, w.w, height, wallMat, trimMat, w.pos, w.rotY);
    }
  });

  // 4) Gizli Işıklı Tavan ve Sarkıt Avize
  addCeilingAndChandelier(shell, width, depth, height, cx, cz, roomType);

  // 5) Köşe Lambaderi (mobilya çakışması olmayan güvenli köşeye)
  const lampX = cx - width / 2 + 0.55;
  const lampZ = cz - depth / 2 + 0.55;
  addDecorAccents(shell, lampX, lampZ, cy);

  // 6) Velar sahnesi için tamamlayıcı orta sehpa
  if (config.includeCoffeeTable && config.coffeeTablePos) {
    addMinimalCoffeeTable(shell, config.coffeeTablePos);
  }

  // 7) Oda içi lokal sıcak ortam dolgu ışığı
  const warmFill = new THREE.PointLight(0xFFF3DE, 0.55, 9.0, 1.5);
  warmFill.position.set(cx, height - 0.65, cz);
  shell.add(warmFill);

  return shell;
}
