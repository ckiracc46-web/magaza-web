"""
Ekol Oturma Odası — Adım 3: Ekol Orta Sehpa Geometri Modeli (Blender 3.6)

Referanslar: Ekol showroom ve yakın plan orta sehpa fotoğrafları.
Hedef Çıktılar:
- models/ekol/ekol_orta_sehpa.blend (dokusuz, düz renk ayrımlı temiz geometri)
- renders/ekol_orta_sehpa_kontrol.png (ön çapraz 3/4 perspektif kontrol görseli)

Standartlar (Ekol 3'lü Koltuk ve Berjer ile tam uyumlu):
- Birim: Metre (1.0)
- Ölçüler: Genişlik 1.20 m (X), Derinlik 0.72 m (Y), Yükseklik 0.42 m (Z)
- Yön: Ön yüz -Y, arka yüz +Y, zemin Z = 0.0, pivot (0, 0, 0) alt-orta merkez
- Üçgen bütçesi: < 25.000 üçgen
- Materyal slotları (dokusuz düz renk ayrımı):
  Sehpa_Tabla (krem lake üst yüzey + kavisli etek),
  Sehpa_Ahsap (koyu ceviz konturlu kenar çıtası + 4 adet tornalı ceviz ayak)
"""

import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector


# ---------------------------------------------------------------------------
# Sabitler ve Hedef Ölçüler (Metre)
# ---------------------------------------------------------------------------
TARGET_WIDTH = 1.200     # X: [-0.600, +0.600]
TARGET_DEPTH = 0.720     # Y: [-0.360, +0.360]
TARGET_HEIGHT = 0.420    # Z: [ 0.000, +0.420]

MATERIAL_NAMES = [
    "Sehpa_Tabla",
    "Sehpa_Ahsap",
]

MAT_TABLA = 0
MAT_AHSAP = 1


# ---------------------------------------------------------------------------
# Sahne ve Dokusuz Düz Renk Materyaller
# ---------------------------------------------------------------------------
def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.0
    scene.unit_settings.length_unit = 'METERS'
    return scene


def create_materials():
    """Orta sehpa için dokusuz, sade renk/parlaklık ayrımlı 2 materyal slotu."""
    specs = [
        # Krem-bej saten lake üst tabla ve alt etek
        ("Sehpa_Tabla", (0.815, 0.780, 0.715, 1.0), 0.00, 0.24, 0.55),
        # Koyu ceviz saten kenar çerçevesi ve 4 tornalı ayak (lineer uzayda gerçek koyu ceviz)
        ("Sehpa_Ahsap", (0.078, 0.034, 0.015, 1.0), 0.04, 0.32, 0.48),
    ]

    mats = []
    for name, color, metallic, roughness, specular in specs:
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


def make_contoured_table_loop(hx, hy, r_corner, corner_ear=0.012, segs_corner=7, segs_side=10):
    """
    Ekol Orta Sehpa'nın köşelerde ayak başları üzerinde zarifçe dışa taşan
    yuvarlatılmış dikdörtgen (ear-corner) kontur noktalarını üretir (CCW).
    """
    # Önce yumuşak dikdörtgen çevresi üret, ardından 4 köşeye zarif kulak bombesi ekle
    pts = []
    # 4 köşe merkezi: (+, -), (+, +), (-, +), (-, -)
    corners = [
        ( (hx - r_corner), -(hy - r_corner), -math.pi * 0.5,  0.0),           # Sağ-ön
        ( (hx - r_corner),  (hy - r_corner),  0.0,            math.pi * 0.5), # Sağ-arka
        (-(hx - r_corner),  (hy - r_corner),  math.pi * 0.5,  math.pi),       # Sol-arka
        (-(hx - r_corner), -(hy - r_corner),  math.pi,        math.pi * 1.5), # Sol-ön
    ]

    for idx, (cx, cy, a0, a1) in enumerate(corners):
        # Köşe yayı
        for k in range(segs_corner):
            t = k / (segs_corner - 1)
            a = a0 + (a1 - a0) * t
            # Köşe ortasında (t=0.5) referans fotoğraftaki zarif yuvarlak köşe çıkıntısı
            ear = corner_ear * math.sin(t * math.pi) ** 1.3
            rr = r_corner + ear
            pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))

        # Sonraki köşeye düz kenar ara noktaları (yay kavisli etek için gerekli)
        ncx, ncy, na0, _ = corners[(idx + 1) % 4]
        p_start = pts[-1]
        p_end = (ncx + r_corner * math.cos(na0), ncy + r_corner * math.sin(na0))
        for s in range(1, segs_side):
            ts = s / segs_side
            x = p_start[0] * (1.0 - ts) + p_end[0] * ts
            y = p_start[1] * (1.0 - ts) + p_end[1] * ts
            pts.append((x, y))

    return pts


# ---------------------------------------------------------------------------
# Parça 1: Konturlu Ceviz Kenar Çerçevesi (Sehpa_Ahsap)
# ---------------------------------------------------------------------------
def build_walnut_rim(bm, uv_layer):
    """
    Üst tablanın 4 kenarını ve köşe çıkıntılarını saran, kenarları yumuşak
    pahlı/profilli koyu ceviz çerçeve çıtası (Z: 0.396 -> 0.420 m).
    """
    # Dış kontur: yarım genişlik 0.588 + 0.012 ear = 0.600 m (tam 1.20 m!)
    #             yarım derinlik 0.348 + 0.012 ear = 0.360 m (tam 0.72 m!)
    outer_pts = make_contoured_table_loop(
        hx=0.588, hy=0.348, r_corner=0.042, corner_ear=0.012, segs_corner=7, segs_side=10
    )
    n_p = len(outer_pts)

    # Dışa normaller
    normals = []
    for i in range(n_p):
        p_prev = outer_pts[(i - 1) % n_p]
        p_next = outer_pts[(i + 1) % n_p]
        tx = p_next[0] - p_prev[0]
        ty = p_next[1] - p_prev[1]
        L = max(math.hypot(tx, ty), 1e-6)
        normals.append((ty / L, -tx / L))

    # Çerçeve kesit profili: (normal_offset_from_outer, z)
    # 0.0 = dış kenar, negatif = içe doğru (yaklaşık 2.8 cm genişlikte ceviz bordür)
    sec_profile = [
        (-0.028, 0.396),   # İç alt
        (-0.028, 0.416),   # İç üst pah başlangıcı
        (-0.025, 0.420),   # İç üst kenar (lake tablayla birleşim)
        (-0.005, 0.420),   # Üst yüzey
        ( 0.000, 0.416),   # Dış üst yuvarlak pah
        ( 0.002, 0.408),   # Dış orta hafif bombe
        ( 0.000, 0.400),   # Dış alt yuvarlak pah
        (-0.005, 0.396),   # Alt yüzey
    ]
    n_s = len(sec_profile)

    rings = []
    for i in range(n_p):
        px, py = outer_pts[i]
        nx, ny = normals[i]
        ring = []
        for off_n, z in sec_profile:
            ring.append(bm.verts.new((px + nx * off_n, py + ny * off_n, z)))
        rings.append(ring)

    faces = []
    for i in range(n_p):
        r0 = rings[i]
        r1 = rings[(i + 1) % n_p]
        for k in range(n_s):
            kn = (k + 1) % n_s
            faces.append(bm.faces.new((r0[k], r1[k], r1[kn], r0[kn])))

    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    set_face_mat_and_smooth(faces, MAT_AHSAP, smooth=True)
    apply_cubic_world_uv(bm, faces, uv_layer, scale=1.0)
    return faces


# ---------------------------------------------------------------------------
# Parça 2: Krem Lake Üst Tabla + Kavisli Alt Etek (Sehpa_Tabla)
# ---------------------------------------------------------------------------
def build_cream_top_and_apron(bm, uv_layer):
    """
    1) Ceviz çerçeve içine tam oturan saten krem lake üst yüzey (Z: 0.398 -> 0.419 m).
    2) Ceviz çerçevenin ~1.2 cm gerisinden inen, köşelerde tornalı ayaklara
       doğru zarifçe aşağı kıvrılan krem lake alt etek / kasnak (Z: 0.340..0.354 -> 0.398 m).
    """
    all_faces = []

    # --- A) Üst Krem Lake Tabla (Z = 0.419 m, ceviz çerçeve içine tam boşluksuz oturur) ---
    top_pts = make_contoured_table_loop(
        hx=0.568, hy=0.328, r_corner=0.030, corner_ear=0.008, segs_corner=7, segs_side=10
    )
    n_t = len(top_pts)
    r_outer = [bm.verts.new((x, y, 0.419)) for (x, y) in top_pts]
    r_mid = [bm.verts.new((x * 0.55, y * 0.55, 0.4195)) for (x, y) in top_pts]
    v_center = bm.verts.new((0.0, 0.0, 0.4195))

    top_faces = []
    for i in range(n_t):
        inext = (i + 1) % n_t
        top_faces.append(bm.faces.new((r_outer[i], r_outer[inext], r_mid[inext], r_mid[i])))
        top_faces.append(bm.faces.new((r_mid[i], r_mid[inext], v_center)))

    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=top_faces)
    set_face_mat_and_smooth(top_faces, MAT_TABLA, smooth=True)
    apply_cubic_world_uv(bm, top_faces, uv_layer, scale=1.0)
    all_faces.extend(top_faces)

    # --- B) Kavisli Krem Lake Alt Etek / Kasnak (Z: ~0.340..0.354 -> 0.398 m) ---
    # Referans fotoğraftaki gibi: ortada hafif daha yüksek (Z = 0.354),
    # 4 köşeye yaklaştıkça zarifçe aşağı kavislenerek ayak başlarına bağlanır (Z = 0.336)!
    apron_pts = make_contoured_table_loop(
        hx=0.570, hy=0.330, r_corner=0.036, corner_ear=0.008, segs_corner=7, segs_side=10
    )
    n_a = len(apron_pts)

    # Dışa normaller
    a_normals = []
    for i in range(n_a):
        p_prev = apron_pts[(i - 1) % n_a]
        p_next = apron_pts[(i + 1) % n_a]
        tx = p_next[0] - p_prev[0]
        ty = p_next[1] - p_prev[1]
        L = max(math.hypot(tx, ty), 1e-6)
        a_normals.append((ty / L, -tx / L))

    def apron_bottom_z(x, y):
        # Köşe yakınlığı: hem |x|/0.57 hem |y|/0.33 yüksekse köşedeyiz!
        nx_c = min(1.0, abs(x) / 0.570)
        ny_c = min(1.0, abs(y) / 0.330)
        corner_prox = smoothstep(0.68, 0.98, nx_c) * smoothstep(0.60, 0.98, ny_c)
        # Orta düz kenarda Z = 0.354, köşe kulaklarında zarif aşağı kavis Z = 0.336
        return 0.354 - 0.018 * corner_prox

    # 5 seviyeli pürüzsüz pahlı etek duvarı (üst -> alt pah -> iç taban)
    z_rings = []
    for level_idx in range(5):
        ring = []
        for i in range(n_a):
            px, py = apron_pts[i]
            nx, ny = a_normals[i]
            zb = apron_bottom_z(px, py)
            if level_idx == 0:
                off, z = 0.000, 0.398
            elif level_idx == 1:
                off, z = 0.001, 0.376
            elif level_idx == 2:
                off, z = 0.000, zb + 0.005
            elif level_idx == 3:
                off, z = -0.004, zb
            else:
                off, z = -0.022, zb
            ring.append(bm.verts.new((px + nx * off, py + ny * off, z)))
        z_rings.append(ring)

    # Alt kapalı gövde tabanı (alttan bakınca boşluk görünmesin)
    v_under_center = bm.verts.new((0.0, 0.0, 0.354))

    apron_faces = []
    for iz in range(len(z_rings) - 1):
        r0 = z_rings[iz]
        r1 = z_rings[iz + 1]
        for i in range(n_a):
            inext = (i + 1) % n_a
            apron_faces.append(bm.faces.new((r0[i], r0[inext], r1[inext], r1[i])))

    r_in = z_rings[-1]
    for i in range(n_a):
        inext = (i + 1) % n_a
        apron_faces.append(bm.faces.new((r_in[inext], r_in[i], v_under_center)))

    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=apron_faces)
    set_face_mat_and_smooth(apron_faces, MAT_TABLA, smooth=True)
    apply_cubic_world_uv(bm, apron_faces, uv_layer, scale=1.0)
    all_faces.extend(apron_faces)
    return all_faces


# ---------------------------------------------------------------------------
# Parça 3: 4 Adet Tornalı Heykelsi Ceviz Ayak (Sehpa_Ahsap)
# ---------------------------------------------------------------------------
def build_turned_walnut_legs(bm, uv_layer):
    """
    Referans fotoğraflardaki karakteristik tornalı ahşap sehpa ayakları:
    - Altta zarifçe daralan uzun konik gövde (Z: 0.000 -> 0.165 m),
    - Dar boğum boynu + dolgun yuvarlak alt boğum (baluster bulb, Z: 0.175 -> 0.258 m),
    - İnce bilezikli üst boyun + dolgun üst başlık boğumu (Z: 0.268 -> 0.348 m),
    - Üst tabla köşesine oturan bağlantı başlığı (Z: 0.348 -> 0.398 m).
    """
    # 4 köşe ayak konumu (etek içine taşmadan tam köşe başı altında!)
    leg_positions = [
        (-0.532, -0.292),
        ( 0.532, -0.292),
        (-0.532,  0.292),
        ( 0.532,  0.292),
    ]

    # Torna profili: (z, radius) — Z = 0.000 tam zemin temaslı
    lathe_profile = [
        (0.000, 0.0115),   # Zemin pabuç pahı
        (0.004, 0.0140),   # Alt uç
        (0.045, 0.0180),   # Konik alt mil
        (0.105, 0.0235),
        (0.152, 0.0280),   # Alt mil üstü
        (0.164, 0.0250),   # Alt boğum boynu geçişi
        (0.174, 0.0195),   # Dar alt boyun (torna girintisi)
        (0.184, 0.0245),   # Ana büyük yuvarlak boğum başlangıcı
        (0.200, 0.0325),
        (0.220, 0.0365),   # Ana büyük boğum en geniş noktası!
        (0.240, 0.0335),
        (0.254, 0.0255),
        (0.264, 0.0200),   # Orta dar boyun girintisi
        (0.273, 0.0255),   # Zarif orta bilezik (ring bead)
        (0.281, 0.0215),   # Üst boyun
        (0.295, 0.0305),   # Üst boğum yükselişi
        (0.312, 0.0350),   # Üst dolgun boğum zirvesi!
        (0.328, 0.0300),
        (0.338, 0.0235),   # Etek altına temiz gizlenen bağlantı başlığı (dışarı taşmaz!)
        (0.365, 0.0220),   # Etek içine temiz ankraj
    ]

    segs = 22
    all_faces = []

    for lx, ly in leg_positions:
        rings = []
        for z, r in lathe_profile:
            ring = []
            for i in range(segs):
                a = (i / segs) * math.tau
                ring.append(bm.verts.new((lx + r * math.cos(a), ly + r * math.sin(a), z)))
            rings.append((z, r, ring))

        leg_faces = []
        for iz in range(len(rings) - 1):
            z0, r0, rg0 = rings[iz]
            z1, r1, rg1 = rings[iz + 1]
            for i in range(segs):
                inext = (i + 1) % segs
                f = bm.faces.new((rg0[i], rg0[inext], rg1[inext], rg1[i]))
                u0 = (i / segs) * math.tau * r0
                u1 = ((i + 1) / segs) * math.tau * r0
                for loop, uv in zip(f.loops, [(u0, z0), (u1, z0), (u1, z1), (u0, z1)]):
                    loop[uv_layer].uv = uv
                leg_faces.append(f)

        f_bot = bm.faces.new(list(reversed(rings[0][2])))
        f_top = bm.faces.new(rings[-1][2])
        apply_cubic_world_uv(bm, [f_bot, f_top], uv_layer, scale=1.0)
        leg_faces.extend([f_bot, f_top])

        set_face_mat_and_smooth(leg_faces, MAT_AHSAP, smooth=True)
        f_bot.smooth = False
        f_top.smooth = False
        all_faces.extend(leg_faces)

    return all_faces


# ---------------------------------------------------------------------------
# Ana Orta Sehpa Birleştirme, Ölçek Doğrulama ve Kayıt
# ---------------------------------------------------------------------------
def build_ekol_orta_sehpa():
    scene = clear_scene()
    materials = create_materials()

    col = bpy.data.collections.new("Ekol_Orta_Sehpa")
    scene.collection.children.link(col)

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # 1) Konturlu koyu ceviz üst kenar çerçevesi (Sehpa_Ahsap)
    build_walnut_rim(bm, uv_layer)

    # 2) Krem lake üst tabla ve kavisli alt etek (Sehpa_Tabla)
    build_cream_top_and_apron(bm, uv_layer)

    # 3) 4 adet tornalı heykelsi ceviz ayak (Sehpa_Ahsap)
    build_turned_walnut_legs(bm, uv_layer)

    # Hedef boyutlara (1.20 x 0.72 x 0.42 m) ve alt-orta pivot (0, 0, 0)'a hizala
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

    mesh = bpy.data.meshes.new("Ekol_Orta_Sehpa_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    mesh.use_auto_smooth = True
    mesh.auto_smooth_angle = math.radians(50.0)
    mesh.validate(verbose=False)

    obj = bpy.data.objects.new("Ekol_Orta_Sehpa", mesh)
    obj.location = (0.0, 0.0, 0.0)
    obj.rotation_euler = (0.0, 0.0, 0.0)
    obj.scale = (1.0, 1.0, 1.0)
    col.objects.link(obj)

    for mat in materials:
        obj.data.materials.append(mat)

    return scene, obj


def get_model_stats(obj):
    """Toplam üçgen sayısı, dış ölçüler ve materyal slotlarını hesaplar."""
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

    return {
        "vertices": vert_count,
        "polygons": poly_count,
        "triangles": tri_count,
        "width_m": max_x - min_x,
        "depth_m": max_y - min_y,
        "height_m": max_z - min_z,
        "bounds_x": (min_x, max_x),
        "bounds_y": (min_y, max_y),
        "bounds_z": (min_z, max_z),
        "pivot": tuple(obj.location),
        "materials": mat_slots,
        "material_faces": mat_face_counts,
        "uv_layers": [uv.name for uv in mesh.uv_layers],
    }


def render_kontrol_image(scene, out_png_path):
    """Ön çapraz (3/4 perspektif) açısından kontrol render'ı alır."""
    os.makedirs(os.path.dirname(out_png_path), exist_ok=True)
    temp_objs = []

    bpy.ops.mesh.primitive_plane_add(size=10.0, location=(0.0, 0.0, 0.0))
    floor = bpy.context.active_object
    floor.name = "_TempFloor"
    fmat = bpy.data.materials.new("_TempFloorMat")
    fmat.use_nodes = True
    fmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.85, 0.84, 0.82, 1.0)
    fmat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.80
    floor.data.materials.append(fmat)
    temp_objs.append(floor)

    world = bpy.data.worlds.new("_TempWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.78, 0.78, 0.80, 1.0)
    bg.inputs["Strength"].default_value = 0.65

    lights_spec = [
        ("KeyLight",  'AREA', ( 1.8, -2.0, 2.0), 170.0, 1.5),
        ("FillLight", 'AREA', (-2.0, -1.6, 1.5),  85.0, 1.8),
        ("RimLight",  'AREA', ( 0.0,  2.0, 1.8), 110.0, 1.6),
    ]
    for lname, ltype, loc, energy, size in lights_spec:
        ldata = bpy.data.lights.new(name=lname, type=ltype)
        ldata.energy = energy
        ldata.size = size
        lobj = bpy.data.objects.new(lname, ldata)
        lobj.location = loc
        direction = Vector((0.0, 0.0, 0.22)) - Vector(loc)
        lobj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
        scene.collection.objects.link(lobj)
        temp_objs.append(lobj)

    cdata = bpy.data.cameras.new("_TempCam")
    cdata.lens = 50.0
    cobj = bpy.data.objects.new("_TempCam", cdata)
    cam_loc = Vector((-1.15, -1.65, 0.78))
    target = Vector((0.00, 0.00, 0.22))
    cobj.location = cam_loc
    cobj.rotation_euler = (target - cam_loc).to_track_quat('-Z', 'Y').to_euler()
    scene.collection.objects.link(cobj)
    scene.camera = cobj
    temp_objs.append(cobj)

    scene.render.engine = 'BLENDER_EEVEE'
    scene.eevee.taa_render_samples = 32
    scene.eevee.use_gtao = True
    scene.eevee.gtao_distance = 0.25
    scene.eevee.use_soft_shadows = True
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 800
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
    out_blend = os.path.join(project_root, "models", "ekol", "ekol_orta_sehpa.blend")
    out_render = os.path.join(project_root, "renders", "ekol_orta_sehpa_kontrol.png")
    os.makedirs(os.path.dirname(out_blend), exist_ok=True)

    scene, obj = build_ekol_orta_sehpa()
    stats = get_model_stats(obj)

    bpy.ops.wm.save_as_mainfile(filepath=out_blend)

    if "--skip-render" not in sys.argv:
        render_kontrol_image(scene, out_render)

    print("=== EKOL ORTA SEHPA GEOMETRI RAPORU ===")
    print(f"Blend Dosyasi   : {out_blend}")
    print(f"Kontrol Gorseli : {out_render}")
    print(f"Vertex Sayisi   : {stats['vertices']}")
    print(f"Polygon Sayisi  : {stats['polygons']}")
    print(f"Ucgen Sayisi    : {stats['triangles']} (Limit: < 25000)")
    print(f"Genislik (X)    : {stats['width_m']:.4f} m  {stats['bounds_x']}")
    print(f"Derinlik (Y)    : {stats['depth_m']:.4f} m  {stats['bounds_y']}")
    print(f"Yukseklik (Z)   : {stats['height_m']:.4f} m  {stats['bounds_z']}")
    print(f"Pivot           : {stats['pivot']}")
    print(f"UV Katmanlari   : {stats['uv_layers']}")
    print(f"Materyal Slotlar: {stats['materials']}")
    print(f"Materyal Yuzey  : {stats['material_faces']}")
    print("=======================================")


if __name__ == "__main__":
    main()
