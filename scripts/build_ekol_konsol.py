"""
Ekol Yemek Odası — Adım 1 (Revizyon): Ekol Konsol ve Aynası 3D Modeli (Blender 3.6)

Revizyon Düzeltmeleri (Referans Fotoğraflara Birebir):
1. Konsolun her iki yuvarlak yan yüzeyinin TAM ORTASINDA (Y = 0.0, 180° / 0°)
   dikey kapak ayrım çizgisi ve üst kenarda zarif gizli açma çentiği.
2. Ayna formu yumurtamsı oval yerine gerçek fotoğraftaki gibi üstü dar düz-yuvarlatılmış,
   yanları aşağı dışa doğru açılan, alt kenarı düz-yatay yuvarlak köşeli organik
   yamuk / yumuşak üçgenimsi (rounded trapezoid) forma getirildi.
3. Sağ-alt köşeye binen bronz madalyon tam dairesel (r = 0.205 m), daha ince
   zarif kubbeli ve aynanın alt kenarından hafifçe aşağı taşan gerçek konumuna alındı.
4. Füme bronz parlak üst tabla, koyu saten bronz madalyon/ayak tonları ve ince
   üst tabla profili referans fotoğraflara birebir dengelendi.

Çıktılar:
- models/ekol_yemek/ekol_konsol.blend
- renders/ekol_konsol_kontrol.png
"""

import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler


# ---------------------------------------------------------------------------
# Sabitler (Metre)
# ---------------------------------------------------------------------------
CONSOLE_WIDTH = 2.100     # X: [-1.050, +1.050]
CONSOLE_DEPTH = 0.480     # Y: [-0.240, +0.240]
CONSOLE_HEIGHT = 0.820    # Z: [ 0.000, +0.820]


# ---------------------------------------------------------------------------
# Sahne ve Dokusuz Materyal Yardımcıları
# ---------------------------------------------------------------------------
def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.0
    scene.unit_settings.length_unit = 'METERS'
    return scene


def make_material(name, color, metallic=0.0, roughness=0.40, specular=0.50, emission=None, emission_strength=0.0):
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
    if emission is not None and emission_strength > 0.0:
        bsdf.inputs["Emission"].default_value = emission
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mat.diffuse_color = color
    return mat


def create_yemek_materials():
    """Ekol Yemek Odası ortak dokusuz materyal slotları (referans fotoğraflara uyumlu tonlar)."""
    return {
        # Sıcak kırık krem / taş lake kapaklar
        "Yemek_Lake_Krem":   make_material("Yemek_Lake_Krem",   (0.735, 0.685, 0.608, 1.0), metallic=0.00, roughness=0.32, specular=0.46),
        # Koyu parlak füme-bronz üst tabla
        "Yemek_Ust_Bronz":   make_material("Yemek_Ust_Bronz",   (0.155, 0.104, 0.066, 1.0), metallic=0.42, roughness=0.11, specular=0.78),
        # Sıcak saten koyu bronz ayaklar, kulp kanalı, ayna çerçevesi ve dairesel madalyon
        "Yemek_Metal_Bronz": make_material("Yemek_Metal_Bronz", (0.215, 0.145, 0.088, 1.0), metallic=0.58, roughness=0.32, specular=0.52),
        # Koyu füme yansıtıcı ayna camı
        "Yemek_Ayna_Cam":    make_material("Yemek_Ayna_Cam",    (0.460, 0.448, 0.438, 1.0), metallic=0.96, roughness=0.04, specular=0.92),
        # Madalyon arkası sıcak LED halka
        "Yemek_Led_Isik":    make_material("Yemek_Led_Isik",    (1.000, 0.945, 0.850, 1.0), metallic=0.00, roughness=0.40, emission=(1.0, 0.92, 0.78, 1.0), emission_strength=4.2),
    }


# ---------------------------------------------------------------------------
# Matematiksel ve BMesh Yardımcıları
# ---------------------------------------------------------------------------
def smoothstep(edge0, edge1, x):
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def apply_cubic_world_uv(bm, faces, uv_layer, scale=1.0):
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


def set_mat_smooth(faces, mat_idx, smooth=True):
    for f in faces:
        f.material_index = mat_idx
        f.smooth = smooth


def make_stadium_loop(half_w, half_d, segs_arc=18, segs_flat=12):
    """Sol ve sağ uçları tam yarım daire (stadium/kapsül) plan konturu üretir (CCW)."""
    r = half_d
    straight_hx = max(0.01, half_w - r)
    pts = []

    for i in range(segs_flat):
        t = i / segs_flat
        pts.append((-straight_hx + 2.0 * straight_hx * t, -r))

    for i in range(segs_arc):
        a = -math.pi * 0.5 + math.pi * (i / segs_arc)
        pts.append((straight_hx + r * math.cos(a), r * math.sin(a)))

    for i in range(segs_flat):
        t = i / segs_flat
        pts.append((straight_hx - 2.0 * straight_hx * t, r))

    for i in range(segs_arc):
        a = math.pi * 0.5 + math.pi * (i / segs_arc)
        pts.append((-straight_hx + r * math.cos(a), r * math.sin(a)))

    return pts


def extrude_beveled_stadium(bm, uv_layer, half_w, half_d, z_bot, z_top, bevel_r, mat_idx, segs_arc=18, segs_flat=12):
    """Altı ve üstü yumuşak pahlı kapsül/stadium planlı kapalı gövde üretir."""
    base_pts = make_stadium_loop(half_w, half_d, segs_arc=segs_arc, segs_flat=segs_flat)
    n_p = len(base_pts)

    normals = []
    for i in range(n_p):
        p0 = base_pts[(i - 1) % n_p]
        p1 = base_pts[(i + 1) % n_p]
        tx, ty = p1[0] - p0[0], p1[1] - p0[1]
        L = max(math.hypot(tx, ty), 1e-6)
        normals.append((ty / L, -tx / L))

    br = min(bevel_r, (z_top - z_bot) * 0.44)
    z_levels = [
        (z_bot,               -br),
        (z_bot + br * 0.28,   -br * 0.45),
        (z_bot + br,           0.0),
        (z_top - br,           0.0),
        (z_top - br * 0.28,   -br * 0.45),
        (z_top,               -br),
    ]

    rings = []
    for z, off in z_levels:
        ring = []
        for i in range(n_p):
            px, py = base_pts[i]
            nx, ny = normals[i]
            ring.append(bm.verts.new((px + nx * off, py + ny * off, z)))
        rings.append(ring)

    faces = []
    for iz in range(len(rings) - 1):
        r0 = rings[iz]
        r1 = rings[iz + 1]
        for i in range(n_p):
            inext = (i + 1) % n_p
            faces.append(bm.faces.new((r0[i], r0[inext], r1[inext], r1[i])))

    f_bot = bm.faces.new(list(reversed(rings[0])))
    f_top = bm.faces.new(rings[-1])
    faces.extend([f_bot, f_top])

    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    set_mat_smooth(faces, mat_idx, smooth=True)
    f_bot.smooth = False
    f_top.smooth = False
    apply_cubic_world_uv(bm, faces, uv_layer, scale=1.0)
    return faces


# ---------------------------------------------------------------------------
# PARÇA A: EKOL KONSOL (Her İki Yanın Tam Ortasında Kapak Çizgisi!)
# ---------------------------------------------------------------------------
def build_ekol_konsol(col, mats):
    """
    Ekol Yemek Odası Konsolu (2.10 m x 0.48 m x 0.82 m):
    - Sol ve sağ yarım daire yan yüzeylerin TAM ORTASINDA (Y = 0.0, 180° ve 0°)
      temiz dikey kapak derzi ve üst köşede zarif kavisli açma çentiği!
    - Ön yüzeyde 4 kapak:
      1) Sol kavisli yan kapak (sol yan tam orta Y=0'dan dönüp ön X = -0.525'e kadar)
      2) Orta-sol kapak (üst kenarı eğimli kulp oyuklu)
      3) Orta-sağ kapak (üst kenarı eğimli kulp oyuklu)
      4) Sağ kavisli yan kapak (ön X = +0.525'ten dönüp sağ yan tam orta Y=0'a kadar)
    - Arka gövde kabuğu sol yan orta (Y=0)'dan sağ yan orta (Y=0)'a kesintisiz döner.
    - İnce zarif yuvarlatılmış parlak füme bronz üst tabla (Z: 0.798 -> 0.820 m).
    - Altta 2 adet enine heykelsi saten bronz sütun/plaka ayak (Z: 0.000 -> 0.176 m).
    """
    mat_list = [
        mats["Yemek_Lake_Krem"],    # 0
        mats["Yemek_Ust_Bronz"],    # 1
        mats["Yemek_Metal_Bronz"],  # 2
    ]
    MAT_KREM = 0
    MAT_UST = 1
    MAT_BRONZ = 2

    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")

    # 1) İç Taşıyıcı Gövde & Gizli Bronz Kulp Kanalı Arka Yüzü (kapak derzleri arasında derinlik verir)
    extrude_beveled_stadium(
        bm, uv,
        half_w=1.036, half_d=0.228,
        z_bot=0.172, z_top=0.800,
        bevel_r=0.008, mat_idx=MAT_BRONZ,
        segs_arc=18, segs_flat=10,
    )

    # 2) Alt İnce Krem-Lake Taban Çizgisi + Gölge Derzi (Fotoğraf 2'deki alt zarif şerit!)
    extrude_beveled_stadium(
        bm, uv,
        half_w=1.044, half_d=0.236,
        z_bot=0.162, z_top=0.172,
        bevel_r=0.004, mat_idx=MAT_KREM,
        segs_arc=18, segs_flat=12,
    )

    def build_curved_wrap_panel(pts_2d, z_bot, z_top_fn, thickness=0.016, mat_idx=MAT_KREM):
        """Açık 2D yol (x, y) boyunca yumuşak kenar pahlı kapak/panel oluşturur."""
        n = len(pts_2d)
        norms = []
        for i in range(n):
            p_prev = pts_2d[max(0, i - 1)]
            p_next = pts_2d[min(n - 1, i + 1)]
            tx, ty = p_next[0] - p_prev[0], p_next[1] - p_prev[1]
            L = max(math.hypot(tx, ty), 1e-6)
            norms.append((ty / L, -tx / L))

        bev = 0.0035
        out_bot, out_b2, out_t2, out_top, in_top, in_bot = [], [], [], [], [], []

        for i, (px, py) in enumerate(pts_2d):
            nx, ny = norms[i]
            zt = z_top_fn(px, py, i, n)
            end_in = 0.002 if (i == 0 or i == n - 1) else 0.0
            ox = px - nx * end_in
            oy = py - ny * end_in
            ix = px - nx * thickness
            iy = py - ny * thickness

            out_bot.append(bm.verts.new((px - nx * bev, py - ny * bev, z_bot)))
            out_b2.append(bm.verts.new((ox, oy, z_bot + bev)))
            out_t2.append(bm.verts.new((ox, oy, zt - bev)))
            out_top.append(bm.verts.new((px - nx * bev, py - ny * bev, zt)))
            in_top.append(bm.verts.new((ix, iy, zt)))
            in_bot.append(bm.verts.new((ix, iy, z_bot)))

        p_faces = []
        strips = [out_bot, out_b2, out_t2, out_top, in_top, in_bot]
        ns = len(strips)
        for i in range(n - 1):
            for s in range(ns):
                sn = (s + 1) % ns
                p_faces.append(bm.faces.new((strips[s][i], strips[s][i + 1], strips[sn][i + 1], strips[sn][i])))

        p_faces.append(bm.faces.new((out_bot[0], in_bot[0], in_top[0], out_top[0], out_t2[0], out_b2[0])))
        p_faces.append(bm.faces.new((out_b2[-1], out_t2[-1], out_top[-1], in_top[-1], in_bot[-1], out_bot[-1])))

        bm.normal_update()
        bmesh.ops.recalc_face_normals(bm, faces=p_faces)
        set_mat_smooth(p_faces, mat_idx, smooth=True)
        p_faces[-1].smooth = False
        p_faces[-2].smooth = False
        apply_cubic_world_uv(bm, p_faces, uv, scale=1.0)
        return p_faces

    r_end = 0.240
    hx_str = 1.050 - r_end  # 0.810 m
    z_door_bot = 0.176      # Alt taban çizgisinin 4 mm üstünden başlar (temiz alt derz!)
    z_door_top = 0.798

    # Yan ortadaki kapak derzi açısı: sol tam orta = 180°, sağ tam orta = 0°
    # Her iki tarafta ±1.0° (toplam ~4 mm net dikey kapak çizgisi tam Y = 0.0 ortasında!)
    seam_deg = 1.0

    # --- A) Arka Gövde Kabuğu: Sağ Yan Orta (+1.0°) -> Arka (+Y) -> Sol Yan Orta (179.0°) ---
    rear_pts = []
    # Sağ-arka çeyrek daire (+1.0° -> +90.0°)
    for i in range(11):
        a = math.radians(seam_deg + i * ((90.0 - seam_deg) / 10.0))
        rear_pts.append((hx_str + r_end * math.cos(a), r_end * math.sin(a)))
    # Arka düz sırt (+0.810 -> -0.810, Y = +0.240)
    for i in range(1, 13):
        t = i / 12.0
        rear_pts.append((hx_str - 2.0 * hx_str * t, r_end))
    # Sol-arka çeyrek daire (+90.0° -> +179.0°)
    for i in range(1, 11):
        a = math.radians(90.0 + i * ((180.0 - seam_deg - 90.0) / 10.0))
        rear_pts.append((-hx_str + r_end * math.cos(a), r_end * math.sin(a)))

    # Fotoğraf 1'deki gibi yan orta derzin üst ucunda minik zarif açma çentiği (~1.4 cm kavis)
    def rear_top_z(x, y, idx, total):
        d_end = min(idx, total - 1 - idx)
        if d_end < 3:
            t_dip = 1.0 - (d_end / 3.0)
            return z_door_top - 0.012 * (t_dip ** 1.8)
        return z_door_top

    build_curved_wrap_panel(rear_pts, z_door_bot, rear_top_z, thickness=0.016)

    # --- B) Sol Kavisli Yan Kapak: Sol Yan TAM ORTA (181.0°, Y ~ 0) -> Ön (-Y) -> X = -0.524 ---
    left_door_pts = []
    # Sol-ön çeyrek daire (181.0° -> 270.0°)
    for i in range(12):
        a = math.radians((180.0 + seam_deg) + i * ((270.0 - (180.0 + seam_deg)) / 11.0))
        left_door_pts.append((-hx_str + r_end * math.cos(a), r_end * math.sin(a)))
    # Ön düz kısım (-0.810 -> -0.524)
    for i in range(1, 6):
        t = i / 5.0
        left_door_pts.append((-hx_str + t * (-0.524 - (-hx_str)), -r_end))

    def left_side_door_top_z(x, y, idx, total):
        # Sol yan orta derz ucunda (idx == 0) Fotoğraf 1'deki zarif küçük üst çentik
        if idx < 3:
            t_dip = 1.0 - (idx / 3.0)
            return z_door_top - 0.012 * (t_dip ** 1.8)
        return z_door_top

    build_curved_wrap_panel(left_door_pts, z_door_bot, left_side_door_top_z, thickness=0.016)

    # --- C) Sağ Kavisli Yan Kapak: X = +0.524 -> Ön (-Y) -> Sağ Yan TAM ORTA (-1.0°, Y ~ 0) ---
    right_door_pts = []
    for i in range(6):
        t = i / 5.0
        right_door_pts.append((0.524 + t * (hx_str - 0.524), -r_end))
    # Sağ-ön çeyrek daire (-90.0° -> -1.0°)
    for i in range(1, 12):
        a = math.radians(-90.0 + i * ((90.0 - seam_deg) / 11.0))
        right_door_pts.append((hx_str + r_end * math.cos(a), r_end * math.sin(a)))

    def right_side_door_top_z(x, y, idx, total):
        d_end = total - 1 - idx
        if d_end < 3:
            t_dip = 1.0 - (d_end / 3.0)
            return z_door_top - 0.012 * (t_dip ** 1.8)
        return z_door_top

    build_curved_wrap_panel(right_door_pts, z_door_bot, right_side_door_top_z, thickness=0.016)

    # --- D) Orta-Sol ve Orta-Sağ Kapaklar (Üstte İmza Eğimli Bronz Kulp Oyuğu!) ---
    def center_door_top_z(x, y, idx, total):
        ax = abs(x)
        t_rise = smoothstep(0.448, 0.514, ax)
        return 0.754 + (z_door_top - 0.754) * t_rise

    cl_pts = [(-0.519 + i * ((-0.0025 - (-0.519)) / 18.0), -r_end) for i in range(19)]
    build_curved_wrap_panel(cl_pts, z_door_bot, center_door_top_z, thickness=0.016)

    cr_pts = [(0.0025 + i * ((0.519 - 0.0025) / 18.0), -r_end) for i in range(19)]
    build_curved_wrap_panel(cr_pts, z_door_bot, center_door_top_z, thickness=0.016)

    # 3) Parlak Koyu Füme-Bronz İnce Yuvarlatılmış Üst Tabla Kapağı (Z: 0.798 -> 0.820 m)
    extrude_beveled_stadium(
        bm, uv,
        half_w=1.050, half_d=0.240,
        z_bot=0.798, z_top=0.820,
        bevel_r=0.009, mat_idx=MAT_UST,
        segs_arc=20, segs_flat=12,
    )

    # 4) 2 Adet Heykelsi Enine Saten Bronz Plaka/Sütun Ayak (X = ±0.64 m, Z: 0.000 -> 0.168 m)
    def build_transverse_pedestal_leg(cx):
        rx = 0.036
        hy_str = 0.136  # Toplam derinlik 0.344 m
        leg_pts = []
        for i in range(10):
            a = math.radians(180.0 + i * (180.0 / 9.0))
            leg_pts.append((cx + rx * math.cos(a), -hy_str + rx * math.sin(a)))
        for i in range(10):
            a = math.radians(0.0 + i * (180.0 / 9.0))
            leg_pts.append((cx + rx * math.cos(a),  hy_str + rx * math.sin(a)))

        n_l = len(leg_pts)
        z_prof = [
            (0.000, 0.92),
            (0.005, 0.99),
            (0.012, 1.00),
            (0.160, 1.00),
            (0.170, 0.98),
        ]
        rings = []
        for z, sc in z_prof:
            ring = []
            for px, py in leg_pts:
                ring.append(bm.verts.new((cx + (px - cx) * sc, py * sc, z)))
            rings.append(ring)

        l_faces = []
        for iz in range(len(rings) - 1):
            r0 = rings[iz]
            r1 = rings[iz + 1]
            for i in range(n_l):
                inext = (i + 1) % n_l
                l_faces.append(bm.faces.new((r0[i], r0[inext], r1[inext], r1[i])))

        fb = bm.faces.new(list(reversed(rings[0])))
        ft = bm.faces.new(rings[-1])
        l_faces.extend([fb, ft])

        bm.normal_update()
        bmesh.ops.recalc_face_normals(bm, faces=l_faces)
        set_mat_smooth(l_faces, MAT_BRONZ, smooth=True)
        fb.smooth = False
        ft.smooth = False
        apply_cubic_world_uv(bm, l_faces, uv, scale=1.0)
        return l_faces

    build_transverse_pedestal_leg(-0.640)
    build_transverse_pedestal_leg( 0.640)

    # Kesin boyut ve Z = 0.000 hizalama
    bm.verts.ensure_lookup_table()
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    min_z, max_z = min(zs), max(zs)
    sx = CONSOLE_WIDTH / (max_x - min_x)
    sy = CONSOLE_DEPTH / (max_y - min_y)
    sz = CONSOLE_HEIGHT / (max_z - min_z)
    mid_x = 0.5 * (min_x + max_x)
    mid_y = 0.5 * (min_y + max_y)
    for v in bm.verts:
        v.co.x = (v.co.x - mid_x) * sx
        v.co.y = (v.co.y - mid_y) * sy
        v.co.z = (v.co.z - min_z) * sz

    bm.normal_update()
    mesh = bpy.data.meshes.new("Ekol_Konsol_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    mesh.use_auto_smooth = True
    mesh.auto_smooth_angle = math.radians(48.0)
    mesh.validate(verbose=False)

    obj = bpy.data.objects.new("Ekol_Konsol", mesh)
    obj.location = (0.0, 0.0, 0.0)
    col.objects.link(obj)
    for m in mat_list:
        obj.data.materials.append(m)
    return obj


# ---------------------------------------------------------------------------
# PARÇA B: EKOL KONSOL AYNASI (Gerçek Yuvarlatılmış Yamuk / Organik Üçgen + Dairesel Disk!)
# ---------------------------------------------------------------------------
def build_rounded_polygon_2d(corners, radii, segs_corner=10, segs_edge=4):
    """
    Verilen (x, z) köşe listesi ve her köşe için yuvarlatma yarıçaplarından
    pürüzsüz, düz kenarlı + yuvarlak köşeli organik yamuk/üçgen konturu üretir (CCW).
    """
    n = len(corners)
    pts = []

    for i in range(n):
        p_prev = Vector(corners[(i - 1) % n])
        p_curr = Vector(corners[i])
        p_next = Vector(corners[(i + 1) % n])
        r = radii[i]

        v1 = (p_prev - p_curr)
        v2 = (p_next - p_curr)
        l1 = v1.length
        l2 = v2.length
        u1 = v1 / max(l1, 1e-6)
        u2 = v2 / max(l2, 1e-6)

        # İki kenar arası iç açı
        dot = max(-0.999, min(0.999, u1.dot(u2)))
        half_angle = 0.5 * math.acos(dot)
        tan_half = math.tan(half_angle)
        dist = min(r / max(tan_half, 1e-4), l1 * 0.45, l2 * 0.45)
        r_eff = dist * tan_half

        t1 = p_curr + u1 * dist
        t2 = p_curr + u2 * dist

        # Açıortay üzerinde daire merkezi
        bis = (u1 + u2)
        if bis.length < 1e-6:
            pts.append((p_curr.x, p_curr.y))
            continue
        bis.normalize()
        center = p_curr + bis * (r_eff / max(math.sin(half_angle), 1e-4))

        a1 = math.atan2(t1.y - center.y, t1.x - center.x)
        a2 = math.atan2(t2.y - center.y, t2.x - center.x)
        # CCW en kısa yay farkı
        da = a2 - a1
        while da <= -math.pi:
            da += math.tau
        while da > math.pi:
            da -= math.tau

        for k in range(segs_corner):
            frac = k / (segs_corner - 1)
            a = a1 + da * frac
            pts.append((center.x + r_eff * math.cos(a), center.y + r_eff * math.sin(a)))

    # Kenar ortalarına ara noktalar ekleyerek düzgün dağılım sağla
    return pts


def build_ekol_konsol_aynasi(col, mats):
    """
    Referans fotoğraflara (media_1796909347879_42e09a7d.jpg & media_1796851478566_99b9b0de.jpg)
    birebir sadık Ekol Konsol Aynası:
    1) Üstü dar ve hafif düzleşmiş (yuvarlak omuzlu), sol ve sağ yanları aşağı
       dışa doğru eğimli açılan, alt kenarı yatay-düz ve köşeleri yumuşak
       yuvarlatılmış ikonik yamuk/A-formlu organik füme ayna!
    2) Aynanın sağ-alt köşesinin üzerine binen ve alt kenardan ~5 cm aşağı sarkan
       TAM DAİRESEL, zarif bombeli koyu saten bronz madalyon disk!
    3) Madalyon arkasından duvara sıcak halo veren gizli LED halka.
    """
    mat_list = [
        mats["Yemek_Metal_Bronz"],  # 0: İnce çerçeve + dairesel bronz madalyon
        mats["Yemek_Ayna_Cam"],     # 1: Füme ayna camı
        mats["Yemek_Led_Isik"],     # 2: Madalyon arkası gizli LED halka
    ]
    MAT_BRONZ = 0
    MAT_AYNA = 1
    MAT_LED = 2

    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")

    # --- 1) Gerçek Yuvarlatılmış Yamuk (Rounded Trapezoid / Organik A-Form) Ayna ---
    # Fotoğraf 2 ve yemek odası geniş açılarındaki kesin siluet (CCW köşeler):
    # - Alt kenar: sol-alt (-0.335, -0.455) -> sağ-alt (+0.325, -0.420) [hafif yukarı eğimli düz taban!]
    # - Üst kenar: sağ-üst (+0.165, +0.475) -> sol-üst (-0.175, +0.495) [dar, yumuşak düz omuzlu tepe!]
    # - Sol ve sağ yanlar: üstten alta dışa doğru temiz açılan eğimli kenarlar!
    mirror_corners = [
        (-0.340, -0.455),  # Sol-alt geniş yuvarlak köşe
        ( 0.335, -0.415),  # Sağ-alt köşe (madalyonun arkasında kalır)
        ( 0.172,  0.478),  # Sağ-üst dar yuvarlak omuz
        (-0.178,  0.498),  # Sol-üst dar yuvarlak omuz
    ]
    mirror_radii = [0.135, 0.145, 0.125, 0.125]
    raw_pts = build_rounded_polygon_2d(mirror_corners, mirror_radii, segs_corner=12)

    # Konturun ağırlık merkezi (düzgün çerçeve ölçekleme için)
    n_m = len(raw_pts)
    cx_m = sum(p[0] for p in raw_pts) / n_m
    cz_m = sum(p[1] for p in raw_pts) / n_m

    # Dışa normaller (sabit kalınlıklı ince 1.1 cm bronz çerçeve için — ölçek değil ofset!)
    m_norms = []
    for i in range(n_m):
        p0 = raw_pts[(i - 1) % n_m]
        p1 = raw_pts[(i + 1) % n_m]
        tx, tz = p1[0] - p0[0], p1[1] - p0[1]
        L = max(math.hypot(tx, tz), 1e-6)
        # CCW in (X, Z) -> dış normal = (+tz, -tx)
        m_norms.append((tz / L, -tx / L))

    # İnce 1.1 cm bronz çerçeve profili (ofset_dış, y_derinlik)
    frame_prof = [
        (-0.011,  0.012),  # İç arka
        ( 0.000,  0.012),  # Dış arka
        ( 0.002, -0.010),  # Dış ön
        (-0.011, -0.011),  # İç ön
    ]
    f_rings = []
    for off, dy in frame_prof:
        ring = []
        for i in range(n_m):
            px, pz = raw_pts[i]
            nx, nz = m_norms[i]
            ring.append(bm.verts.new((px + nx * off, dy, pz + nz * off)))
        f_rings.append(ring)

    frame_faces = []
    for k in range(len(f_rings)):
        r0 = f_rings[k]
        r1 = f_rings[(k + 1) % len(f_rings)]
        for i in range(n_m):
            inext = (i + 1) % n_m
            frame_faces.append(bm.faces.new((r0[i], r0[inext], r1[inext], r1[i])))

    # Ön ayna camı (MAT_AYNA)
    m_ring = [bm.verts.new((raw_pts[i][0] - m_norms[i][0] * 0.010, -0.0115,
                            raw_pts[i][1] - m_norms[i][1] * 0.010)) for i in range(n_m)]
    v_mc = bm.verts.new((cx_m, -0.0115, cz_m))
    mirror_faces = []
    for i in range(n_m):
        inext = (i + 1) % n_m
        mirror_faces.append(bm.faces.new((m_ring[inext], m_ring[i], v_mc)))

    # Arka kapatma
    b_ring = [bm.verts.new((raw_pts[i][0] - m_norms[i][0] * 0.010, 0.012,
                            raw_pts[i][1] - m_norms[i][1] * 0.010)) for i in range(n_m)]
    v_bc = bm.verts.new((cx_m, 0.012, cz_m))
    for i in range(n_m):
        inext = (i + 1) % n_m
        frame_faces.append(bm.faces.new((b_ring[i], b_ring[inext], v_bc)))

    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=frame_faces)
    set_mat_smooth(frame_faces, MAT_BRONZ, smooth=True)
    set_mat_smooth(mirror_faces, MAT_AYNA, smooth=False)
    apply_cubic_world_uv(bm, frame_faces + mirror_faces, uv, scale=1.0)

    # --- 2) TAM DAİRESEL, Zarif Kubbeli Koyu Bronz Madalyon Disk ---
    # Fotoğraf 2 & 99b9b0de.jpg'ye birebir:
    # - Tam daire (med_r = 0.212 m -> çap 42.4 cm!)
    # - Aynanın sağ-alt köşesinin üstüne biner ve alt kenardan ~4 cm aşağı sarkar!
    # - Dev yarım küre top değil, zarif ~4.0 cm kalınlığında yumuşak bombeli disk!
    med_cx =  0.255
    med_cz = -0.275
    med_r  =  0.212
    med_y_back = -0.013
    med_depth  =  0.042

    n_rad = 40
    # (r_scale, y_offset_from_back): ortası hafif tatlı kubbe, kenarı yumuşak yuvarlak!
    dome_profile = [
        (0.20, -med_depth),
        (0.48, -med_depth * 0.96),
        (0.72, -med_depth * 0.88),
        (0.88, -med_depth * 0.72),
        (0.96, -med_depth * 0.48),
        (1.00, -med_depth * 0.22),
        (0.98,  0.000),
        (0.84,  0.009),
    ]

    v_med_front = bm.verts.new((med_cx, med_y_back - med_depth - 0.001, med_cz))
    v_med_back  = bm.verts.new((med_cx, med_y_back + 0.009, med_cz))

    med_rings = []
    for r_sc, dy in dome_profile:
        ring = []
        for i in range(n_rad):
            a = (i / n_rad) * math.tau
            x = med_cx + med_r * r_sc * math.cos(a)
            z = med_cz + med_r * r_sc * math.sin(a)
            ring.append(bm.verts.new((x, med_y_back + dy, z)))
        med_rings.append(ring)

    med_faces = []
    r0 = med_rings[0]
    for i in range(n_rad):
        inext = (i + 1) % n_rad
        med_faces.append(bm.faces.new((v_med_front, r0[inext], r0[i])))
    for k in range(len(med_rings) - 1):
        ra = med_rings[k]
        rb = med_rings[k + 1]
        for i in range(n_rad):
            inext = (i + 1) % n_rad
            med_faces.append(bm.faces.new((ra[i], ra[inext], rb[inext], rb[i])))
    rl = med_rings[-1]
    for i in range(n_rad):
        inext = (i + 1) % n_rad
        med_faces.append(bm.faces.new((rl[i], rl[inext], v_med_back)))

    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=med_faces)
    set_mat_smooth(med_faces, MAT_BRONZ, smooth=True)
    apply_cubic_world_uv(bm, med_faces, uv, scale=1.0)

    # --- 3) Madalyon Arkası Gizli LED Halka (MAT_LED) ---
    led_faces = []
    led_r0, led_r1 = [], []
    for i in range(n_rad):
        a = (i / n_rad) * math.tau
        ca, sa = math.cos(a), math.sin(a)
        led_r0.append(bm.verts.new((med_cx + med_r * 0.86 * ca, med_y_back + 0.013, med_cz + med_r * 0.86 * sa)))
        led_r1.append(bm.verts.new((med_cx + med_r * 0.95 * ca, med_y_back + 0.013, med_cz + med_r * 0.95 * sa)))
    for i in range(n_rad):
        inext = (i + 1) % n_rad
        led_faces.append(bm.faces.new((led_r0[i], led_r0[inext], led_r1[inext], led_r1[i])))
    bm.normal_update()
    set_mat_smooth(led_faces, MAT_LED, smooth=True)
    apply_cubic_world_uv(bm, led_faces, uv, scale=1.0)

    bm.normal_update()
    mesh = bpy.data.meshes.new("Ekol_Konsol_Aynasi_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    mesh.use_auto_smooth = True
    mesh.auto_smooth_angle = math.radians(52.0)
    mesh.validate(verbose=False)

    obj = bpy.data.objects.new("Ekol_Konsol_Aynasi", mesh)
    obj.location = (-0.08, 0.225, 1.50)
    col.objects.link(obj)
    for m in mat_list:
        obj.data.materials.append(m)
    return obj


# ---------------------------------------------------------------------------
# Kontrol Render'ı (Ön 3/4 + İsteğe Bağlı Yan Kapak Kontrolü) ve İstatistikler
# ---------------------------------------------------------------------------
def get_obj_stats(obj):
    mesh = obj.data
    mesh.calc_loop_triangles()
    coords = [obj.matrix_world @ v.co for v in mesh.vertices]
    xs = [c.x for c in coords]
    ys = [c.y for c in coords]
    zs = [c.z for c in coords]
    return {
        "name": obj.name,
        "verts": len(mesh.vertices),
        "polys": len(mesh.polygons),
        "tris": len(mesh.loop_triangles),
        "size": (max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)),
        "z_bounds": (min(zs), max(zs)),
        "mats": [s.material.name for s in obj.material_slots if s.material],
    }


def render_kontrol_images(scene, out_front_png, out_side_png=None):
    """Ön 3/4 ve opsiyonel yan kapak kontrol render'larını alır."""
    os.makedirs(os.path.dirname(out_front_png), exist_ok=True)
    temp_objs = []
    temp_mats = []

    bpy.ops.mesh.primitive_plane_add(size=10.0, location=(0.0, 0.0, 0.0))
    floor = bpy.context.active_object
    floor.name = "_TempFloor"
    fmat = make_material("_TempFloorMat", (0.76, 0.74, 0.70, 1.0), roughness=0.72)
    floor.data.materials.append(fmat)
    temp_objs.append(floor)
    temp_mats.append(fmat)

    bpy.ops.mesh.primitive_plane_add(size=10.0, location=(0.0, 0.265, 2.5), rotation=(math.radians(90.0), 0.0, 0.0))
    wall = bpy.context.active_object
    wall.name = "_TempWall"
    wmat = make_material("_TempWallMat", (0.68, 0.66, 0.64, 1.0), roughness=0.88)
    wall.data.materials.append(wmat)
    temp_objs.append(wall)
    temp_mats.append(wmat)

    world = bpy.data.worlds.new("_TempWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.72, 0.72, 0.74, 1.0)
    bg.inputs["Strength"].default_value = 0.42

    lights_spec = [
        ("KeyLight",   'AREA',  ( 2.2, -2.5, 2.4), (0.0, 0.0, 0.85), 210.0, 2.2, (1.00, 0.97, 0.92)),
        ("FillLight",  'AREA',  (-2.5, -2.0, 1.8), (0.0, 0.0, 0.85), 100.0, 2.5, (0.96, 0.98, 1.00)),
        ("MirrorHalo", 'POINT', ( 0.24,  0.23, 1.22), None,           26.0, 0.14,(1.00, 0.88, 0.66)),
    ]
    for lname, ltype, loc, target, energy, size, color in lights_spec:
        ldata = bpy.data.lights.new(name=lname, type=ltype)
        ldata.energy = energy
        ldata.color = color
        if ltype == 'AREA':
            ldata.size = size
        else:
            ldata.shadow_soft_size = size
        lobj = bpy.data.objects.new(lname, ldata)
        lobj.location = loc
        if target is not None:
            lobj.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        scene.collection.objects.link(lobj)
        temp_objs.append(lobj)

    cdata = bpy.data.cameras.new("_TempCam")
    cdata.lens = 45.0
    cobj = bpy.data.objects.new("_TempCam", cdata)
    scene.collection.objects.link(cobj)
    scene.camera = cobj
    temp_objs.append(cobj)

    scene.render.engine = 'BLENDER_EEVEE'
    scene.eevee.taa_render_samples = 40
    scene.eevee.use_gtao = True
    scene.eevee.gtao_distance = 0.35
    scene.eevee.use_soft_shadows = True
    scene.eevee.use_ssr = True
    scene.eevee.use_bloom = True
    scene.eevee.bloom_intensity = 0.08
    scene.render.resolution_x = 1440
    scene.render.resolution_y = 1080
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'Filmic'
    scene.view_settings.look = 'None'

    # 1) Ön-sol 3/4 ana kontrol görseli (konsol + ayna)
    cam_loc = Vector((-1.90, -2.85, 1.48))
    target = Vector((0.02, 0.05, 0.96))
    cobj.location = cam_loc
    cobj.rotation_euler = (target - cam_loc).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = out_front_png
    bpy.ops.render.render(write_still=True)

    # 2) Yan kapak çizgisi doğrulama açısı (Fotoğraf 1 açısı!)
    if out_side_png:
        os.makedirs(os.path.dirname(out_side_png), exist_ok=True)
        cam_side = Vector((-2.15, -0.78, 1.05))
        tgt_side = Vector((-0.45,  0.00, 0.48))
        cobj.location = cam_side
        cobj.rotation_euler = (tgt_side - cam_side).to_track_quat('-Z', 'Y').to_euler()
        scene.render.filepath = out_side_png
        bpy.ops.render.render(write_still=True)

    for o in temp_objs:
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.worlds.remove(world, do_unlink=True)
    for m in temp_mats:
        bpy.data.materials.remove(m, do_unlink=True)


def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(script_dir)
    out_blend = os.path.join(project_root, "models", "ekol_yemek", "ekol_konsol.blend")
    out_render = os.path.join(project_root, "renders", "ekol_konsol_kontrol.png")
    os.makedirs(os.path.dirname(out_blend), exist_ok=True)

    out_side = None
    if "--" in sys.argv:
        extra = sys.argv[sys.argv.index("--") + 1:]
        if "--side-render" in extra:
            idx = extra.index("--side-render")
            if idx + 1 < len(extra):
                out_side = extra[idx + 1]

    scene = clear_scene()
    mats = create_yemek_materials()
    col = bpy.data.collections.new("Ekol_Konsol_Set")
    scene.collection.children.link(col)

    obj_konsol = build_ekol_konsol(col, mats)
    obj_ayna = build_ekol_konsol_aynasi(col, mats)

    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=out_blend)

    if "--skip-render" not in sys.argv:
        render_kontrol_images(scene, out_render, out_side_png=out_side)

    s_k = get_obj_stats(obj_konsol)
    s_a = get_obj_stats(obj_ayna)
    total_tris = s_k["tris"] + s_a["tris"]

    print("=== EKOL KONSOL & AYNA REVIZE RAPORU ===")
    print(f"Blend Dosyasi   : {out_blend}")
    print(f"Kontrol Gorseli : {out_render}")
    print(f"Ekol_Konsol     : {s_k['tris']} ucgen | Boyut: {s_k['size'][0]:.3f} x {s_k['size'][1]:.3f} x {s_k['size'][2]:.3f} m | Z: {s_k['z_bounds'][0]:.4f}..{s_k['z_bounds'][1]:.4f} | Mats: {s_k['mats']}")
    print(f"Ekol_Ayna       : {s_a['tris']} ucgen | Boyut: {s_a['size'][0]:.3f} x {s_a['size'][1]:.3f} x {s_a['size'][2]:.3f} m | Z: {s_a['z_bounds'][0]:.4f}..{s_a['z_bounds'][1]:.4f} | Mats: {s_a['mats']}")
    print(f"TOPLAM UCGEN    : {total_tris} (Limit: < 25000)")
    print("========================================")


if __name__ == "__main__":
    main()
