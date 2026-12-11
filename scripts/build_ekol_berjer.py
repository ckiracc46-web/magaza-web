"""
Ekol Oturma Odası — Adım 2: Ekol Berjer Geometri Modeli (Blender 3.6)

Referanslar: Ekol Berjer stüdyo ön, showroom 3/4 ve arka fotoğrafları.
Hedef Çıktılar:
- models/ekol/ekol_berjer.blend (dokusuz, düz renk ayrımlı temiz geometri)
- renders/ekol_berjer_kontrol.png (ön çapraz 3/4 perspektif kontrol görseli)

Standartlar (Ekol 3'lü Koltuk ile tam uyumlu):
- Birim: Metre (1.0)
- Ölçüler: Genişlik 0.92 m (X), Derinlik 0.88 m (Y), Yükseklik 0.82 m (Z, kabuk ~0.74 m, oturum ~0.44 m)
- Yön: Ön yüz -Y, arka yüz +Y, zemin Z = 0.0, pivot (0, 0, 0) alt-orta merkez
- Üçgen bütçesi: < 25.000 üçgen
- Ortak Materyal Slotları (dokusuz düz renk ayrımı):
  Kumas_Ana, Kumas_Kombin, Ahsap_Baza, Ayak_Materyal
"""

import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler


# ---------------------------------------------------------------------------
# Sabitler ve Hedef Ölçüler (Metre)
# ---------------------------------------------------------------------------
TARGET_WIDTH = 0.920     # X: [-0.460, +0.460]
TARGET_DEPTH = 0.880     # Y: [-0.440, +0.440] (ön -Y, arka +Y)
TARGET_HEIGHT = 0.820    # Z: [ 0.000, +0.820]

MATERIAL_NAMES = [
    "Kumas_Ana",
    "Kumas_Kombin",
    "Ahsap_Baza",
    "Ayak_Materyal",
]

MAT_ANA = 0
MAT_KOMBIN = 1
MAT_BAZA = 2
MAT_AYAK = 3


# ---------------------------------------------------------------------------
# Sahne ve Ortak Dokusuz Materyaller (Ekol 3'lü Koltuk ile birebir aynı)
# ---------------------------------------------------------------------------
def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.0
    scene.unit_settings.length_unit = 'METERS'
    return scene


def create_materials():
    """4 zorunlu ortak materyal slotunu dokusuz düz renk ayrımıyla oluşturur."""
    specs = [
        ("Kumas_Ana",     (0.865, 0.845, 0.805, 1.0), 0.00, 0.92, 0.12, 0.35),
        ("Kumas_Kombin",  (0.730, 0.682, 0.618, 1.0), 0.00, 0.90, 0.12, 0.30),
        ("Ahsap_Baza",    (0.305, 0.222, 0.150, 1.0), 0.45, 0.36, 0.50, 0.00),
        ("Ayak_Materyal", (0.205, 0.148, 0.100, 1.0), 0.72, 0.28, 0.55, 0.00),
    ]

    mats = []
    for name, color, metallic, roughness, specular, sheen in specs:
        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = color
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
        bsdf.inputs["Specular"].default_value = specular
        bsdf.inputs["Sheen"].default_value = sheen
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        mat.diffuse_color = color
        mats.append(mat)
    return mats


# ---------------------------------------------------------------------------
# Matematiksel ve BMesh Yardımcıları
# ---------------------------------------------------------------------------
def smoothstep(edge0, edge1, x):
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def catmull_rom_sample(ctrl_pts, samples_per_seg=4):
    """Kontrol noktaları üzerinde C1 pürüzsüz eğri örnekler."""
    n = len(ctrl_pts)
    out = []
    for i in range(n - 1):
        p0 = ctrl_pts[max(0, i - 1)]
        p1 = ctrl_pts[i]
        p2 = ctrl_pts[i + 1]
        p3 = ctrl_pts[min(n - 1, i + 2)]
        steps = samples_per_seg if i < n - 2 else samples_per_seg + 1
        for k in range(steps):
            t = k / samples_per_seg
            t2 = t * t
            t3 = t2 * t
            vals = []
            for d in range(len(p1)):
                v = 0.5 * (
                    (2.0 * p1[d])
                    + (-p0[d] + p2[d]) * t
                    + (2.0 * p0[d] - 5.0 * p1[d] + 4.0 * p2[d] - p3[d]) * t2
                    + (-p0[d] + 3.0 * p1[d] - 3.0 * p2[d] + p3[d]) * t3
                )
                vals.append(v)
            out.append(tuple(vals))
    return out


def apply_cubic_world_uv(bm, faces, uv_layer, scale=1.0):
    """Gerçek dünya metre ölçeğinde (1 UV = 1 m) temiz UV haritası atar."""
    for f in faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in f.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                u, v = co.x * scale, co.y * scale
            elif ay >= ax:
                u, v = co.x * scale, co.z * scale
            else:
                u, v = co.y * scale, co.z * scale
            loop[uv_layer].uv = (u, v)


def set_face_mat_and_smooth(faces, mat_idx, smooth=True):
    for f in faces:
        f.material_index = mat_idx
        f.smooth = smooth


def make_d_contour_pts():
    """
    Oturum tamburu ve kavisli bronz baza halkası için ORTAK pürüzsüz D-konturu!
    Böylece oturum tamburu bronz baza halkasına 360° boyunca SIFIR boşlukla,
    tam hizalı ve arka yarım dairede sıfır kırışıklıkla oturur!

    Saat yönünün tersi (sol-ön -> sağ-ön -> arka yarım daire -> sol-ön):
    - Ön genişlik: X in [-0.318, +0.318] (63.6 cm)
    - Ön kenar: Y ~ -0.428 m (hafif dışbükey tatlı kavis)
    - Arka yarım daire: merkez (0.0, -0.025), rx = 0.318, ry = 0.352 -> Y_back = +0.327 m
    """
    pts = []
    # 1) Ön hafif dışbükey yay (sol-ön -> sağ-ön)
    for i in range(11):
        t = i / 10.0
        u = t * 2.0 - 1.0  # -1 .. +1
        x = 0.252 * u
        y = -0.422 - 0.012 * math.cos(u * math.pi * 0.5)
        pts.append((x, y))

    # 2) Sağ-ön yuvarlak köşe (r = 0.066): (0.252, -0.422) -> (0.318, -0.356)
    for i in range(1, 6):
        a = math.radians(-90.0 + i * (90.0 / 5.0))
        x = 0.252 + 0.066 * math.cos(a)
        y = -0.356 + 0.066 * math.sin(a)
        pts.append((x, y))

    # 3) Sağ yan düz geçiş: (0.318, -0.356) -> (0.318, -0.025)
    for i in range(1, 5):
        t = i / 4.0
        pts.append((0.318, -0.356 + t * 0.331))

    # 4) Arka pürüzsüz yarım daire (sağ -> arka orta -> sol)
    n_rear = 20
    for i in range(1, n_rear):
        a = (i / n_rear) * math.pi  # 0 -> pi
        x = 0.318 * math.cos(a)
        y = -0.025 + 0.352 * math.sin(a)
        pts.append((x, y))

    # 5) Sol yan düz geçiş: (-0.318, -0.025) -> (-0.318, -0.356)
    for i in range(0, 5):
        t = i / 4.0
        pts.append((-0.318, -0.025 - t * 0.331))

    # 6) Sol-ön yuvarlak köşe: (-0.318, -0.356) -> (-0.252, -0.422)
    for i in range(1, 5):
        a = math.radians(180.0 + i * (90.0 / 5.0))
        x = -0.252 + 0.066 * math.cos(a)
        y = -0.356 + 0.066 * math.sin(a)
        pts.append((x, y))

    return pts


# ---------------------------------------------------------------------------
# Parça 1: Havada Asılı Kalın At Nalı Sırt-Kolçak Kabuğu (Kumas_Ana)
# ---------------------------------------------------------------------------
def build_horseshoe_shell(bm, uv_layer):
    """
    Ekol Berjer'in tek parça, kalın, dolgun at nalı (U-formlu) sırt ve kolçak kabuğu.
    - Alt kenarı Z ~ 0.350 m hizasında havada kalarak altındaki yuvarlak oturum
      tamburunu ve 3 bronz sütun ayağı tamamen görünür bırakır.
    - İç yan yüzü oturum tamburunun yanlarına sıkıca temas eder (boşluk bırakmaz).
    """
    ctrl_u = [
        # Sol ön kolçak ucu (oturum ön yüzünün ~10 cm gerisinde, dolgun oval burun)
        (-0.340, -0.238, 0.538, 0.178, 0.114, 0.094),
        (-0.348, -0.055, 0.544, 0.182, 0.114, 0.094),
        (-0.326,  0.145, 0.552, 0.186, 0.118, 0.092),
        (-0.212,  0.292, 0.558, 0.188, 0.122, 0.090),
        # Arka orta tepe (referans arka fotoğraftaki gibi daha dolgun yuvarlak dış bombe)
        ( 0.000,  0.324, 0.560, 0.188, 0.124, 0.090),
        # Sağ yarı (simetrik)
        ( 0.212,  0.292, 0.558, 0.188, 0.122, 0.090),
        ( 0.326,  0.145, 0.552, 0.186, 0.118, 0.092),
        ( 0.348, -0.055, 0.544, 0.182, 0.114, 0.094),
        ( 0.340, -0.238, 0.538, 0.178, 0.114, 0.094),
    ]

    spine = catmull_rom_sample(ctrl_u, samples_per_seg=4)
    n_s = len(spine)

    tangents = []
    normals = []
    arc_s = [0.0]

    for i in range(n_s):
        if i == 0:
            dx = spine[1][0] - spine[0][0]
            dy = spine[1][1] - spine[0][1]
        elif i == n_s - 1:
            dx = spine[-1][0] - spine[-2][0]
            dy = spine[-1][1] - spine[-2][1]
        else:
            dx = spine[i + 1][0] - spine[i - 1][0]
            dy = spine[i + 1][1] - spine[i - 1][1]
        L = max(math.hypot(dx, dy), 1e-6)
        tx, ty = dx / L, dy / L
        tangents.append((tx, ty))
        normals.append((-ty, tx))
        if i > 0:
            arc_s.append(arc_s[-1] + math.hypot(spine[i][0] - spine[i - 1][0],
                                                spine[i][1] - spine[i - 1][1]))

    extended_stations = []
    cap_depth = 0.102

    x0, y0, zc0, hh0, ro0, ri0 = spine[0]
    tx0, ty0 = tangents[0]
    nx0, ny0 = normals[0]
    for phi_deg in (82.0, 64.0, 44.0, 22.0):
        phi = math.radians(phi_deg)
        s_p = math.sin(phi)
        c_p = math.cos(phi)
        cx = x0 - tx0 * (cap_depth * s_p)
        cy = y0 - ty0 * (cap_depth * s_p)
        extended_stations.append((cx, cy, nx0, ny0, zc0, hh0 * c_p, ro0 * c_p, ri0 * c_p, -cap_depth * s_p))

    for i in range(n_s):
        x, y, zc, hh, ro, ri = spine[i]
        nx, ny = normals[i]
        extended_stations.append((x, y, nx, ny, zc, hh, ro, ri, arc_s[i]))

    x1, y1, zc1, hh1, ro1, ri1 = spine[-1]
    tx1, ty1 = tangents[-1]
    nx1, ny1 = normals[-1]
    for phi_deg in (22.0, 44.0, 64.0, 82.0):
        phi = math.radians(phi_deg)
        s_p = math.sin(phi)
        c_p = math.cos(phi)
        cx = x1 + tx1 * (cap_depth * s_p)
        cy = y1 + ty1 * (cap_depth * s_p)
        extended_stations.append((cx, cy, nx1, ny1, zc1, hh1 * c_p, ro1 * c_p, ri1 * c_p, arc_s[-1] + cap_depth * s_p))

    n_ring = 22
    rings = []
    ring_uv_v = None

    for sx_c, sy_c, nx, ny, zc, hh, ro, ri, s_arc in extended_stations:
        ring = []
        raw_pts = []
        for k in range(n_ring):
            a = (k / n_ring) * math.tau
            ca = math.cos(a)
            sa = math.sin(a)
            r_rad = ro if ca >= 0.0 else ri
            e_r = math.copysign(abs(ca) ** 0.84, ca) * r_rad
            e_z = math.copysign(abs(sa) ** 0.84, sa) * hh

            tilt_out = 0.016 * (e_z / max(hh, 1e-4)) * (hh / 0.185)
            radial = e_r + tilt_out

            x = sx_c + nx * radial
            y = sy_c + ny * radial
            z = zc + e_z
            raw_pts.append((radial, e_z))
            ring.append(bm.verts.new((x, y, z)))

        if ring_uv_v is None:
            ring_uv_v = [0.0]
            for k in range(1, n_ring + 1):
                p0 = raw_pts[k - 1]
                p1 = raw_pts[k % n_ring]
                ring_uv_v.append(ring_uv_v[-1] + math.hypot(p1[0] - p0[0], p1[1] - p0[1]))

        rings.append((s_arc, ring))

    new_faces = []
    for i in range(len(rings) - 1):
        s0, r0_v = rings[i]
        s1, r1_v = rings[i + 1]
        for k in range(n_ring):
            kn = (k + 1) % n_ring
            f = bm.faces.new((r0_v[k], r0_v[kn], r1_v[kn], r1_v[k]))
            uvs = [(s0, ring_uv_v[k]), (s0, ring_uv_v[kn]), (s1, ring_uv_v[kn]), (s1, ring_uv_v[k])]
            for loop, uv in zip(f.loops, uvs):
                loop[uv_layer].uv = uv
            new_faces.append(f)

    for end_idx, flip in [(0, True), (-1, False)]:
        _, r_end = rings[end_idx]
        center_co = sum((v.co for v in r_end), Vector((0.0, 0.0, 0.0))) / len(r_end)
        if end_idx == 0:
            center_co.x -= tx0 * 0.008
            center_co.y -= ty0 * 0.008
        else:
            center_co.x += tx1 * 0.008
            center_co.y += ty1 * 0.008
        v_pole = bm.verts.new(center_co)
        for k in range(n_ring):
            kn = (k + 1) % n_ring
            verts = (r_end[kn], r_end[k], v_pole) if flip else (r_end[k], r_end[kn], v_pole)
            f = bm.faces.new(verts)
            apply_cubic_world_uv(bm, [f], uv_layer, scale=1.0)
            new_faces.append(f)

    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=new_faces)
    set_face_mat_and_smooth(new_faces, MAT_ANA, smooth=True)
    return new_faces


# ---------------------------------------------------------------------------
# Parça 2: Bronz Baza Halkasıyla Birebir Hizalı Dolgun D-Oturum Tamburu (Kumas_Ana)
# ---------------------------------------------------------------------------
def build_seat_drum(bm, uv_layer, d_pts):
    """
    Bronz baza halkasıyla ORTAK D-konturundan üretilen, altta bronz halkaya
    360° boyunca sıfır boşlukla tam oturan, üstte ve önde dolgun bombeli,
    arkada pürüzsüz yarım daire tamburlu tek parça oturma minderi.
    """
    n_p = len(d_pts)
    # Kontur merkezi (üst ve alt kapak eşmerkezli halkaları için)
    cy_mid = -0.055

    # Dikey profil istasyonları: (z, radial_offset_from_d_pts, top_crown_factor)
    # Bronz baza halkası Z = 0.168, r_z = 0.015 -> üstü Z = 0.183!
    # Oturum tamburu Z = 0.175'te bronz halkanın tam üstüne gömülerek oturur (SIFIR boşluk!)
    # ve ön/yanlarda +1.6 cm dolgun döşeme şişkinliği (bombe) ile yükselir.
    side_levels = [
        (0.175, -0.010, 0.0),   # Bronz halka üstüne tam oturan alt kenar
        (0.184,  0.004, 0.0),   # Alt yumuşak yuvarlatma başlangıcı
        (0.205,  0.014, 0.0),   # Alt-orta dolgun şişme
        (0.265,  0.019, 0.0),   # Orta gövde dolgun bombe (minder baza halkasının hafif önünde!)
        (0.335,  0.015, 0.0),   # Üst-orta geçiş
        (0.380,  0.002, 0.0),   # Üst şelale (waterfall) omuz başlangıcı
        (0.408, -0.022, 0.0),   # Üst şelale yuvarlatması
        (0.422, -0.055, 0.3),   # Üst minder yüzeyine geçiş
    ]

    # Her kontur noktası için dışa normal hesapla
    normals = []
    arc_u = [0.0]
    for i in range(n_p):
        p_prev = d_pts[(i - 1) % n_p]
        p_next = d_pts[(i + 1) % n_p]
        tx = p_next[0] - p_prev[0]
        ty = p_next[1] - p_prev[1]
        L = max(math.hypot(tx, ty), 1e-6)
        normals.append((ty / L, -tx / L))
        if i > 0:
            arc_u.append(arc_u[-1] + math.hypot(d_pts[i][0] - d_pts[i - 1][0],
                                                d_pts[i][1] - d_pts[i - 1][1]))
    arc_u.append(arc_u[-1] + math.hypot(d_pts[0][0] - d_pts[-1][0], d_pts[0][1] - d_pts[-1][1]))

    rings = []
    for z, r_off, _ in side_levels:
        ring = []
        for i in range(n_p):
            px, py = d_pts[i]
            nx, ny = normals[i]
            x = px + nx * r_off
            y = py + ny * r_off
            ring.append(bm.verts.new((x, y, z)))
        rings.append((z, ring))

    # Üst oturum yüzeyi: 3 eşmerkezli halka + merkez tepe noktası (Z_max = 0.440 m dolgun bombe!)
    top_rings_spec = [
        (0.70, 0.431),
        (0.40, 0.437),
        (0.16, 0.440),
    ]
    for scale_xy, z_top in top_rings_spec:
        ring = []
        for i in range(n_p):
            px, py = d_pts[i]
            x = px * scale_xy
            y = cy_mid + (py - cy_mid) * scale_xy
            ring.append(bm.verts.new((x, y, z_top)))
        rings.append((z_top, ring))

    v_top_center = bm.verts.new((0.0, cy_mid, 0.441))

    # Alt kapanış: 1 iç halka + alt merkez noktası (tamamen su geçirmez)
    bot_inner = []
    for i in range(n_p):
        px, py = d_pts[i]
        bot_inner.append(bm.verts.new((px * 0.65, cy_mid + (py - cy_mid) * 0.65, 0.172)))
    v_bot_center = bm.verts.new((0.0, cy_mid, 0.172))

    faces = []

    # Yan + üst eşmerkezli halkalar (tamamen quad)
    for iz in range(len(rings) - 1):
        z0, r0 = rings[iz]
        z1, r1 = rings[iz + 1]
        for i in range(n_p):
            inext = (i + 1) % n_p
            f = bm.faces.new((r0[i], r0[inext], r1[inext], r1[i]))
            faces.append(f)

    # Üst merkez kubbe kapanışı
    r_top_last = rings[-1][1]
    for i in range(n_p):
        inext = (i + 1) % n_p
        faces.append(bm.faces.new((r_top_last[i], r_top_last[inext], v_top_center)))

    # Alt kapanış (bronza oturan düz taban)
    r_bot0 = rings[0][1]
    for i in range(n_p):
        inext = (i + 1) % n_p
        faces.append(bm.faces.new((r_bot0[inext], r_bot0[i], bot_inner[i], bot_inner[inext])))
        faces.append(bm.faces.new((bot_inner[inext], bot_inner[i], v_bot_center)))

    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    set_face_mat_and_smooth(faces, MAT_ANA, smooth=True)
    apply_cubic_world_uv(bm, faces, uv_layer, scale=1.0)
    return faces


# ---------------------------------------------------------------------------
# Parça 3: Oturum Altını Sıfır Boşlukla Saran Kavisli Bronz Baza (Ahsap_Baza)
# ---------------------------------------------------------------------------
def build_curved_bronze_base(bm, uv_layer, d_pts):
    """
    Oturum tamburunun alt çevresini sıfır boşlukla sıkıca saran ince yuvarlatılmış
    bronz baza halkası (Z_center = 0.168 m, yarıçap ~1.6 cm).
    Önde oturum bombesinin hafif gerisinde, arkada oturum tamburuyla birebir
    yarım daire kavisinde döner.
    """
    n_p = len(d_pts)
    n_sec = 12
    z_rail = 0.168
    r_rad = 0.016
    r_z = 0.015

    rings = []
    for i in range(n_p):
        p_prev = d_pts[(i - 1) % n_p]
        p_curr = d_pts[i]
        p_next = d_pts[(i + 1) % n_p]
        tx = p_next[0] - p_prev[0]
        ty = p_next[1] - p_prev[1]
        L = max(math.hypot(tx, ty), 1e-6)
        nx, ny = ty / L, -tx / L

        # Halka oturum konturundan 4 mm içeride konumlanır -> asla raf gibi taşmaz!
        cx = p_curr[0] - nx * 0.004
        cy = p_curr[1] - ny * 0.004

        ring = []
        for k in range(n_sec):
            a = (k / n_sec) * math.tau
            ca = math.cos(a)
            sa = math.sin(a)
            dr = r_rad * math.copysign(abs(ca) ** 0.85, ca)
            dz = r_z * math.copysign(abs(sa) ** 0.85, sa)
            ring.append(bm.verts.new((cx + nx * dr, cy + ny * dr, z_rail + dz)))
        rings.append(ring)

    rail_faces = []
    for i in range(n_p):
        r0 = rings[i]
        r1 = rings[(i + 1) % n_p]
        for k in range(n_sec):
            kn = (k + 1) % n_sec
            rail_faces.append(bm.faces.new((r0[k], r0[kn], r1[kn], r1[k])))

    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=rail_faces)
    set_face_mat_and_smooth(rail_faces, MAT_BAZA, smooth=True)
    apply_cubic_world_uv(bm, rail_faces, uv_layer, scale=1.0)
    return rail_faces


# ---------------------------------------------------------------------------
# Parça 4: 3 Adet İkonik Dikey Bronz Sütun Ayak (Ayak_Materyal)
# ---------------------------------------------------------------------------
def build_berjer_legs(bm, uv_layer):
    """
    Referans fotoğraflardaki 3'lü mimari bronz sütun ayak yapısı:
    - Sol & Sağ 2 Uzun Yan Sütun Ayak (X = ±0.326, Y = -0.175):
      Z = 0.000 zemininden başlayıp bronz baza halkasının dışından geçerek
      havada asılı kolçak kabuğunun altına (Z = 0.390 m) kadar yükselir.
    - 1 Arka Orta Sütun Ayak (X = 0.000, Y = +0.312):
      Z = 0.000 zemininden tam kavisli arka bronz baza halkasının altına
      (Z = 0.174 m) kadar yükselir (dışarı taşmaz, alttan temizce taşır!).
    """
    all_faces = []

    def make_stadium_pillar(cx, cy, z_bot, z_top, sx, sy, segs=20):
        hx = sx * 0.5
        hy = sy * 0.5
        z_levels = [
            (z_bot,         0.88),
            (z_bot + 0.004, 0.98),
            (z_bot + 0.010, 1.00),
            (z_bot + 0.145, 1.00),
            (z_top - 0.008, 1.00),
            (z_top,         0.94),
        ]
        rings = []
        for z, sc in z_levels:
            ring = []
            for i in range(segs):
                a = (i / segs) * math.tau
                ca = math.cos(a)
                sa = math.sin(a)
                px = math.copysign(abs(ca) ** 0.62, ca) * hx * sc
                py = math.copysign(abs(sa) ** 0.62, sa) * hy * sc
                ring.append(bm.verts.new((cx + px, cy + py, z)))
            rings.append(ring)

        faces = []
        for iz in range(len(rings) - 1):
            r0 = rings[iz]
            r1 = rings[iz + 1]
            for i in range(segs):
                inext = (i + 1) % segs
                faces.append(bm.faces.new((r0[i], r0[inext], r1[inext], r1[i])))

        f_bot = bm.faces.new(list(reversed(rings[0])))
        f_top = bm.faces.new(rings[-1])
        faces.extend([f_bot, f_top])

        bm.normal_update()
        bmesh.ops.recalc_face_normals(bm, faces=faces)
        set_face_mat_and_smooth(faces, MAT_AYAK, smooth=True)
        f_bot.smooth = False
        f_top.smooth = False
        apply_cubic_world_uv(bm, faces, uv_layer, scale=1.0)
        return faces

    # 1) Sol ve Sağ Uzun Yan Bronz Sütunlar (Z = 0.000 -> 0.390, kolçak altına doğrudan bağlı)
    for side in (-1, 1):
        all_faces.extend(
            make_stadium_pillar(
                cx=side * 0.326,
                cy=-0.175,
                z_bot=0.000,
                z_top=0.390,
                sx=0.036,
                sy=0.082,
                segs=20,
            )
        )

    # 2) Arka Orta Uzun Bronz Sütun Ayak (referans arka fotoğraftaki gibi!):
    #    Z = 0.000 zemininden başlayıp kavisli arka bronz baza halkasının dışından
    #    geçerek doğrudan havada asılı at nalı sırt kabuğunun altına (Z = 0.402 m)
    #    kadar yükselir ve arka sırtı taşır!
    all_faces.extend(
        make_stadium_pillar(
            cx=0.000,
            cy=0.336,
            z_bot=0.000,
            z_top=0.402,
            sx=0.072,
            sy=0.046,
            segs=20,
        )
    )

    return all_faces


# ---------------------------------------------------------------------------
# Parça 5: Merkezde Dolgun Şişkin Kare Kırlent (Kumas_Kombin)
# ---------------------------------------------------------------------------
def build_center_pillow(bm, uv_layer):
    """
    Ekol Berjer'in tam ortasında sırt kavisine yaslanan, ortası dolgun şişkin,
    kenarları dikiş hattıyla incelen ve köşeleri yumuşak bükümlü tek kare kırlent.
    """
    pw = 0.435
    ph = 0.425
    pt = 0.220

    nu = 16
    nv = 16

    def pillow_thickness(u, v):
        cu = math.cos(u * math.pi * 0.5)
        cv = math.cos(v * math.pi * 0.5)
        puff = (max(0.0, cu * cv)) ** 0.72
        diag_ripple = 1.0 + 0.032 * math.cos(3.0 * u * v * math.pi) * (1.0 - max(abs(u), abs(v)))
        gravity_belly = 1.0 + 0.10 * max(0.0, -v) * cu
        return (pt * 0.5) * puff * diag_ripple * gravity_belly + 0.004

    def pillow_xy(u, v):
        edge_cinch_x = 1.0 - 0.072 * (1.0 - v * v)
        edge_cinch_z = 1.0 - 0.072 * (1.0 - u * u)
        corner_ear = 1.0 + 0.045 * (u * u) * (v * v)

        x = (pw * 0.5) * u * edge_cinch_x * corner_ear
        z = (ph * 0.5) * v * edge_cinch_z * corner_ear

        corner_curl = (u * u) * (v * v)
        y_bend = 0.028 * (u * u) + 0.020 * (v * v) - 0.016 * corner_curl * (1.0 if v > 0 else -0.5)
        z -= 0.012 * corner_curl * (1.0 if v > 0 else -0.4)
        return x, y_bend, z

    front_grid = [[None] * (nv + 1) for _ in range(nu + 1)]
    back_grid = [[None] * (nv + 1) for _ in range(nu + 1)]
    all_verts = []

    for iu in range(nu + 1):
        u = (iu / nu) * 2.0 - 1.0
        for iv in range(nv + 1):
            v = (iv / nv) * 2.0 - 1.0
            x, y_bend, z = pillow_xy(u, v)
            h = pillow_thickness(u, v)

            is_border = (iu == 0 or iu == nu or iv == 0 or iv == nv)
            if is_border:
                vf = bm.verts.new((x, y_bend - 0.003, z))
                vb = bm.verts.new((x, y_bend + 0.003, z))
            else:
                vf = bm.verts.new((x, y_bend - h, z))
                vb = bm.verts.new((x, y_bend + h, z))
            front_grid[iu][iv] = vf
            back_grid[iu][iv] = vb
            all_verts.extend((vf, vb))

    pillow_faces = []
    for iu in range(nu):
        for iv in range(nv):
            u0 = (iu / nu) * pw
            u1 = ((iu + 1) / nu) * pw
            v0 = (iv / nv) * ph
            v1 = ((iv + 1) / nv) * ph

            ff = bm.faces.new((
                front_grid[iu][iv],
                front_grid[iu + 1][iv],
                front_grid[iu + 1][iv + 1],
                front_grid[iu][iv + 1],
            ))
            for loop, uv in zip(ff.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                loop[uv_layer].uv = uv

            fb = bm.faces.new((
                back_grid[iu + 1][iv],
                back_grid[iu][iv],
                back_grid[iu][iv + 1],
                back_grid[iu + 1][iv + 1],
            ))
            for loop, uv in zip(fb.loops, [(u1, v0), (u0, v0), (u0, v1), (u1, v1)]):
                loop[uv_layer].uv = uv

            pillow_faces.extend((ff, fb))

    border_f = []
    border_b = []
    for iu in range(nu):
        border_f.append(front_grid[iu][0])
        border_b.append(back_grid[iu][0])
    for iv in range(nv):
        border_f.append(front_grid[nu][iv])
        border_b.append(back_grid[nu][iv])
    for iu in range(nu, 0, -1):
        border_f.append(front_grid[iu][nv])
        border_b.append(back_grid[iu][nv])
    for iv in range(nv, 0, -1):
        border_f.append(front_grid[0][iv])
        border_b.append(back_grid[0][iv])

    nb = len(border_f)
    for i in range(nb):
        inext = (i + 1) % nb
        fs = bm.faces.new((border_f[i], border_b[i], border_b[inext], border_f[inext]))
        apply_cubic_world_uv(bm, [fs], uv_layer, scale=1.0)
        pillow_faces.append(fs)

    rot = Euler((math.radians(-15.5), math.radians(1.5), math.radians(-2.0)), 'XYZ')
    loc = Vector((0.0, 0.128, 0.614))
    xform = Matrix.Translation(loc) @ rot.to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=xform, verts=all_verts)

    set_face_mat_and_smooth(pillow_faces, MAT_KOMBIN, smooth=True)
    return pillow_faces


# ---------------------------------------------------------------------------
# Ana Berjer Birleştirme, Ölçek Doğrulama ve Kayıt
# ---------------------------------------------------------------------------
def build_ekol_berjer():
    scene = clear_scene()
    materials = create_materials()

    col = bpy.data.collections.new("Ekol_Berjer")
    scene.collection.children.link(col)

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # Ortak D-konturu: oturum tamburu ve bronz baza halkası birebir eşleşir!
    d_pts = make_d_contour_pts()

    # 1) Havada asılı kalın at nalı sırt-kolçak kabuğu (Kumas_Ana)
    build_horseshoe_shell(bm, uv_layer)

    # 2) Bronz baza halkasıyla birebir hizalı dolgun D-oturum tamburu (Kumas_Ana)
    build_seat_drum(bm, uv_layer, d_pts)

    # 3) Kavisli çevresel bronz baza halkası (Ahsap_Baza)
    build_curved_bronze_base(bm, uv_layer, d_pts)

    # 4) 3 adet ikonik dikey bronz sütun ayak (Ayak_Materyal)
    build_berjer_legs(bm, uv_layer)

    # 5) Merkezde şişkin kare sırt kırlenti (Kumas_Kombin)
    build_center_pillow(bm, uv_layer)

    # Hedef boyutlara (0.92 x 0.88 x 0.82 m) ve alt-orta pivot (0, 0, 0)'a hizala
    bm.verts.ensure_lookup_table()
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]

    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    min_z, max_z = min(zs), max(zs)

    cur_w = max_x - min_x
    cur_d = max_y - min_y
    cur_h = max_z - min_z
    mid_x = 0.5 * (min_x + max_x)
    mid_y = 0.5 * (min_y + max_y)

    sx = TARGET_WIDTH / cur_w
    sy = TARGET_DEPTH / cur_d
    sz = TARGET_HEIGHT / cur_h

    for v in bm.verts:
        v.co.x = (v.co.x - mid_x) * sx
        v.co.y = (v.co.y - mid_y) * sy
        v.co.z = (v.co.z - min_z) * sz

    bm.normal_update()

    mesh = bpy.data.meshes.new("Ekol_Berjer_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    mesh.use_auto_smooth = True
    mesh.auto_smooth_angle = math.radians(55.0)
    mesh.validate(verbose=False)

    obj = bpy.data.objects.new("Ekol_Berjer", mesh)
    obj.location = (0.0, 0.0, 0.0)
    obj.rotation_euler = (0.0, 0.0, 0.0)
    obj.scale = (1.0, 1.0, 1.0)
    col.objects.link(obj)

    for mat in materials:
        obj.data.materials.append(mat)

    return scene, obj


def get_model_stats(obj):
    """Toplam üçgen sayısı, dış ölçüler, oturum yüksekliği ve materyal slotlarını hesaplar."""
    mesh = obj.data
    mesh.calc_loop_triangles()
    tri_count = len(mesh.loop_triangles)
    poly_count = len(mesh.polygons)
    vert_count = len(mesh.vertices)

    coords = [obj.matrix_world @ v.co for v in mesh.vertices]
    min_x = min(c.x for c in coords)
    max_x = max(c.x for c in coords)
    min_y = min(c.y for c in coords)
    max_y = max(c.y for c in coords)
    min_z = min(c.z for c in coords)
    max_z = max(c.z for c in coords)

    mat_slots = [slot.material.name for slot in obj.material_slots if slot.material]
    mat_face_counts = {name: 0 for name in mat_slots}
    for p in mesh.polygons:
        name = mat_slots[p.material_index]
        mat_face_counts[name] += 1

    seat_zs = [
        c.z for c in coords
        if -0.18 <= c.x <= 0.18 and -0.32 <= c.y <= -0.10 and 0.34 <= c.z <= 0.48
    ]
    seat_h = max(seat_zs) if seat_zs else 0.0

    return {
        "vertices": vert_count,
        "polygons": poly_count,
        "triangles": tri_count,
        "width_m": max_x - min_x,
        "depth_m": max_y - min_y,
        "height_m": max_z - min_z,
        "seat_height_m": seat_h,
        "bounds_x": (min_x, max_x),
        "bounds_y": (min_y, max_y),
        "bounds_z": (min_z, max_z),
        "pivot": tuple(obj.location),
        "materials": mat_slots,
        "material_faces": mat_face_counts,
        "uv_layers": [uv.name for uv in mesh.uv_layers],
    }


def render_kontrol_image(scene, out_png_path):
    """Ön çapraz (3/4 perspektif) açısından dokusuz/kil kontrol render'ı alır."""
    os.makedirs(os.path.dirname(out_png_path), exist_ok=True)
    temp_objs = []

    bpy.ops.mesh.primitive_plane_add(size=10.0, location=(0.0, 0.0, 0.0))
    floor = bpy.context.active_object
    floor.name = "_TempFloor"
    fmat = bpy.data.materials.new("_TempFloorMat")
    fmat.use_nodes = True
    fmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.84, 0.84, 0.84, 1.0)
    fmat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.82
    floor.data.materials.append(fmat)
    temp_objs.append(floor)

    world = bpy.data.worlds.new("_TempWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.78, 0.78, 0.80, 1.0)
    bg.inputs["Strength"].default_value = 0.65

    lights_spec = [
        ("KeyLight",  'AREA', ( 1.9, -2.1, 2.2), 180.0, 1.6),
        ("FillLight", 'AREA', (-2.2, -1.7, 1.6),  90.0, 2.0),
        ("RimLight",  'AREA', ( 0.2,  2.2, 2.0), 120.0, 1.8),
    ]
    for lname, ltype, loc, energy, size in lights_spec:
        ldata = bpy.data.lights.new(name=lname, type=ltype)
        ldata.energy = energy
        ldata.size = size
        lobj = bpy.data.objects.new(lname, ldata)
        lobj.location = loc
        direction = Vector((0.0, 0.0, 0.42)) - Vector(loc)
        lobj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
        scene.collection.objects.link(lobj)
        temp_objs.append(lobj)

    cdata = bpy.data.cameras.new("_TempCam")
    cdata.lens = 50.0
    cobj = bpy.data.objects.new("_TempCam", cdata)
    cam_loc = Vector((1.28, -1.68, 0.82))
    target = Vector((0.00, 0.00, 0.40))
    cobj.location = cam_loc
    cobj.rotation_euler = (target - cam_loc).to_track_quat('-Z', 'Y').to_euler()
    scene.collection.objects.link(cobj)
    scene.camera = cobj
    temp_objs.append(cobj)

    scene.render.engine = 'BLENDER_EEVEE'
    scene.eevee.taa_render_samples = 32
    scene.eevee.use_gtao = True
    scene.eevee.gtao_distance = 0.30
    scene.eevee.use_soft_shadows = True
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 960
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'Filmic'
    scene.view_settings.look = 'None'

    scene.render.filepath = out_png_path
    bpy.ops.render.render(write_still=True)

    for o in temp_objs:
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.worlds.remove(world, do_unlink=True)
    bpy.data.materials.remove(fmat, do_unlink=True)


def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(script_dir)
    out_blend = os.path.join(project_root, "models", "ekol", "ekol_berjer.blend")
    out_render = os.path.join(project_root, "renders", "ekol_berjer_kontrol.png")
    os.makedirs(os.path.dirname(out_blend), exist_ok=True)

    scene, obj = build_ekol_berjer()
    stats = get_model_stats(obj)

    bpy.ops.wm.save_as_mainfile(filepath=out_blend)

    if "--skip-render" not in sys.argv:
        render_kontrol_image(scene, out_render)

    print("=== EKOL BERJER GEOMETRI RAPORU ===")
    print(f"Blend Dosyasi   : {out_blend}")
    print(f"Kontrol Gorseli : {out_render}")
    print(f"Vertex Sayisi   : {stats['vertices']}")
    print(f"Polygon Sayisi  : {stats['polygons']}")
    print(f"Ucgen Sayisi    : {stats['triangles']} (Limit: < 25000)")
    print(f"Genislik (X)    : {stats['width_m']:.4f} m  {stats['bounds_x']}")
    print(f"Derinlik (Y)    : {stats['depth_m']:.4f} m  {stats['bounds_y']}")
    print(f"Yukseklik (Z)   : {stats['height_m']:.4f} m  {stats['bounds_z']}")
    print(f"Oturum Yukseklik: {stats['seat_height_m']:.4f} m")
    print(f"Pivot           : {stats['pivot']}")
    print(f"UV Katmanlari   : {stats['uv_layers']}")
    print(f"Materyal Slotlar: {stats['materials']}")
    print(f"Materyal Yuzey  : {stats['material_faces']}")
    print("===================================")


if __name__ == "__main__":
    main()
