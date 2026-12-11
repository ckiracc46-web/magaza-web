"""
Ekol Oturma Odası — Adım 4: Ekol 3'lü Zigon Sehpa Takımı Geometri Modeli (Blender 3.6)

Referanslar: Ekol showroom yakın plan 3'lü zigon sehpa fotoğrafları.
Hedef Çıktılar:
- models/ekol/ekol_zigon.blend (dokusuz, düz renk ayrımlı 3'lü iç içe takım)
- renders/ekol_zigon_kontrol.png (ön çapraz 3/4 kontrol görseli)

Standartlar (Ekol Orta Sehpa, Berjer ve 3'lü Koltuk ile tam uyumlu):
- Birim: Metre (1.0)
- 3 Kademeli Boyutlar (çakışmasız gerçek iç içe geçme toleranslı):
  * Büyük Zigon : 0.58 m (G) × 0.42 m (D) × 0.56 m (Y)
  * Orta Zigon  : 0.46 m (G) × 0.38 m (D) × 0.49 m (Y)
  * Küçük Zigon : 0.35 m (G) × 0.34 m (D) × 0.42 m (Y)
- Pivot: Alt-orta merkez (0, 0, 0), 12 ayağın tamamı Z = 0.000 zeminine tam basar
- Üçgen bütçesi: < 25.000 üçgen
- Ortak Materyal Slotları (Ekol Orta Sehpa ile birebir aynı):
  Sehpa_Tabla, Sehpa_Ahsap
"""

import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector


MATERIAL_NAMES = [
    "Sehpa_Tabla",
    "Sehpa_Ahsap",
]

MAT_TABLA = 0
MAT_AHSAP = 1


# ---------------------------------------------------------------------------
# Sahne ve Ortak Sehpa Materyalleri (Ekol Orta Sehpa ile birebir aynı)
# ---------------------------------------------------------------------------
def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.0
    scene.unit_settings.length_unit = 'METERS'
    return scene


def create_materials():
    """Ekol Orta Sehpa ile birebir aynı dokusuz düz renk/parlaklık materyal slotları."""
    specs = [
        ("Sehpa_Tabla", (0.815, 0.780, 0.715, 1.0), 0.00, 0.24, 0.55),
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


def make_zigon_contoured_loop(hx, hy, r_corner, corner_ear=0.010, segs_corner=6, segs_side=8):
    """
    Yakın plan zigon fotoğrafındaki zarif köşe kulaklı (ogee corner-ear)
    yuvarlatılmış dikdörtgen konturu üretir (CCW).
    """
    pts = []
    corners = [
        ( (hx - r_corner), -(hy - r_corner), -math.pi * 0.5,  0.0),
        ( (hx - r_corner),  (hy - r_corner),  0.0,            math.pi * 0.5),
        (-(hx - r_corner),  (hy - r_corner),  math.pi * 0.5,  math.pi),
        (-(hx - r_corner), -(hy - r_corner),  math.pi,        math.pi * 1.5),
    ]

    for idx, (cx, cy, a0, a1) in enumerate(corners):
        for k in range(segs_corner):
            t = k / (segs_corner - 1)
            a = a0 + (a1 - a0) * t
            # Köşe çıkıntısı (fotoğraftaki gibi zarif dışa kavisli köşe kulakçığı)
            ear = corner_ear * math.sin(t * math.pi) ** 1.25
            rr = r_corner + ear
            pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))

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
# Tekil Zigon Sehpa Üretici (Büyük / Orta / Küçük için parametrik)
# ---------------------------------------------------------------------------
def build_single_zigon(bm, uv_layer, width, depth, height, offset_y=0.0, leg_scale=1.0):
    """
    Tek bir Ekol Zigon sehpasını verilen genişlik, derinlik, yükseklik ve
    kademeli Y yerleşimine göre üretir:
    1) Köşe kulaklı koyu ceviz üst kenar çerçevesi (Sehpa_Ahsap)
    2) Krem lake üst tabla + kavisli alt etek (Sehpa_Tabla)
    3) 4 adet ince zarif tornalı ceviz ayak (Sehpa_Ahsap, tam Z = 0.000 temaslı)
    """
    all_faces = []

    rim_h = 0.018          # Üst ceviz çerçeve kalınlığı (1.8 cm)
    rim_w = 0.020          # Üst ceviz bordür genişliği (2.0 cm)
    apron_h = 0.036        # Krem lake alt etek yüksekliği (3.6 cm)
    z_top = height
    z_rim_bot = height - rim_h
    z_apron_bot = z_rim_bot - apron_h

    ear = 0.009
    hx_out = width * 0.5 - ear
    hy_out = depth * 0.5 - ear

    # --- 1) Konturlu Koyu Ceviz Kenar Çerçevesi (Sehpa_Ahsap) ---
    outer_pts = make_zigon_contoured_loop(
        hx=hx_out, hy=hy_out, r_corner=0.028, corner_ear=ear, segs_corner=6, segs_side=8
    )
    n_p = len(outer_pts)

    normals = []
    for i in range(n_p):
        p_prev = outer_pts[(i - 1) % n_p]
        p_next = outer_pts[(i + 1) % n_p]
        tx = p_next[0] - p_prev[0]
        ty = p_next[1] - p_prev[1]
        L = max(math.hypot(tx, ty), 1e-6)
        normals.append((ty / L, -tx / L))

    sec_profile = [
        (-rim_w, z_rim_bot),
        (-rim_w, z_top - 0.003),
        (-rim_w + 0.003, z_top),
        (-0.004, z_top),
        ( 0.000, z_top - 0.003),
        ( 0.0015, 0.5 * (z_top + z_rim_bot)),
        ( 0.000, z_rim_bot + 0.003),
        (-0.004, z_rim_bot),
    ]
    n_s = len(sec_profile)

    rim_rings = []
    for i in range(n_p):
        px, py = outer_pts[i]
        nx, ny = normals[i]
        ring = []
        for off_n, z in sec_profile:
            ring.append(bm.verts.new((px + nx * off_n, py + ny * off_n + offset_y, z)))
        rim_rings.append(ring)

    rim_faces = []
    for i in range(n_p):
        r0 = rim_rings[i]
        r1 = rim_rings[(i + 1) % n_p]
        for k in range(n_s):
            kn = (k + 1) % n_s
            rim_faces.append(bm.faces.new((r0[k], r1[k], r1[kn], r0[kn])))

    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=rim_faces)
    set_face_mat_and_smooth(rim_faces, MAT_AHSAP, smooth=True)
    apply_cubic_world_uv(bm, rim_faces, uv_layer, scale=1.0)
    all_faces.extend(rim_faces)

    # --- 2A) Krem Lake Üst Tabla (Sehpa_Tabla) ---
    top_pts = make_zigon_contoured_loop(
        hx=hx_out - rim_w + 0.004,
        hy=hy_out - rim_w + 0.004,
        r_corner=0.018,
        corner_ear=0.006,
        segs_corner=6,
        segs_side=8,
    )
    n_t = len(top_pts)
    r_outer = [bm.verts.new((x, y + offset_y, z_top - 0.0008)) for (x, y) in top_pts]
    r_mid = [bm.verts.new((x * 0.55, y * 0.55 + offset_y, z_top - 0.0004)) for (x, y) in top_pts]
    v_center = bm.verts.new((0.0, offset_y, z_top - 0.0004))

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

    # --- 2B) Krem Lake Kavisli Alt Etek (Sehpa_Tabla) ---
    hx_ap = hx_out - 0.010
    hy_ap = hy_out - 0.010
    apron_pts = make_zigon_contoured_loop(
        hx=hx_ap, hy=hy_ap, r_corner=0.022, corner_ear=0.005, segs_corner=6, segs_side=8
    )
    n_a = len(apron_pts)

    a_normals = []
    for i in range(n_a):
        p_prev = apron_pts[(i - 1) % n_a]
        p_next = apron_pts[(i + 1) % n_a]
        tx = p_next[0] - p_prev[0]
        ty = p_next[1] - p_prev[1]
        L = max(math.hypot(tx, ty), 1e-6)
        a_normals.append((ty / L, -tx / L))

    def apron_bot_z(x, y):
        nx_c = min(1.0, abs(x) / max(hx_ap, 1e-4))
        ny_c = min(1.0, abs(y) / max(hy_ap, 1e-4))
        corner_prox = smoothstep(0.66, 0.98, nx_c) * smoothstep(0.60, 0.98, ny_c)
        return z_apron_bot + 0.006 - 0.011 * corner_prox

    z_rings = []
    for lv in range(5):
        ring = []
        for i in range(n_a):
            px, py = apron_pts[i]
            nx, ny = a_normals[i]
            zb = apron_bot_z(px, py)
            if lv == 0:
                off, z = 0.000, z_rim_bot + 0.001
            elif lv == 1:
                off, z = 0.001, 0.5 * (z_rim_bot + zb)
            elif lv == 2:
                off, z = 0.000, zb + 0.004
            elif lv == 3:
                off, z = -0.003, zb
            else:
                off, z = -0.016, zb
            ring.append(bm.verts.new((px + nx * off, py + ny * off + offset_y, z)))
        z_rings.append(ring)

    v_under = bm.verts.new((0.0, offset_y, z_apron_bot + 0.006))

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
        apron_faces.append(bm.faces.new((r_in[inext], r_in[i], v_under)))

    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=apron_faces)
    set_face_mat_and_smooth(apron_faces, MAT_TABLA, smooth=True)
    apply_cubic_world_uv(bm, apron_faces, uv_layer, scale=1.0)
    all_faces.extend(apron_faces)

    # --- 3) 4 Adet Zarif Tornalı Ceviz Ayak (Sehpa_Ahsap, tam Z = 0.000 temaslı) ---
    # Yakın plan fotoğraftaki gibi: köşede eteğe gömülü değil, etek köşesini dıştan
    # zarifçe destekleyen üst blok + üst küçük boğum + uzun zarif alt baluster boğumu!
    leg_inset_x = 0.038
    leg_inset_y = 0.038
    lx_pos = width * 0.5 - leg_inset_x
    ly_pos = depth * 0.5 - leg_inset_y
    leg_positions = [
        (-lx_pos, -ly_pos + offset_y),
        ( lx_pos, -ly_pos + offset_y),
        (-lx_pos,  ly_pos + offset_y),
        ( lx_pos,  ly_pos + offset_y),
    ]

    # Yüksekliğe ölçeklenmiş zarif zigon torna profili (etek alt köşesiyle sıfır çakışma!)
    z_leg_top = z_apron_bot - 0.004
    r_sc = leg_scale
    rel_profile = [
        (0.000, 0.0075 * r_sc),   # Zemin pabuç pahı (Z = 0.000)
        (0.010, 0.0092 * r_sc),   # Alt ince uç
        (0.160, 0.0125 * r_sc),   # Zarif konik alt mil
        (0.340, 0.0168 * r_sc),   # Uzun zarif alt boğum şişmesi
        (0.470, 0.0195 * r_sc),   # Ana zarif alt boğum zirvesi (fotoğraftaki uzun damla form!)
        (0.580, 0.0175 * r_sc),
        (0.655, 0.0115 * r_sc),   # Dar torna boynu (girinti)
        (0.715, 0.0162 * r_sc),   # Üst küçük yuvarlak boğum başlangıcı
        (0.765, 0.0182 * r_sc),   # Üst küçük boğum zirvesi
        (0.815, 0.0155 * r_sc),
        (0.855, 0.0118 * r_sc),   # Üst dar boyun
        (0.925, 0.0148 * r_sc),   # Üst etek altı başlık
        (1.000, 0.0125 * r_sc),   # Etek altına temiz gizli ankraj
    ]

    segs = 18
    for lx, ly in leg_positions:
        rings = []
        for zr, r in rel_profile:
            z = zr * z_leg_top
            ring = []
            for i in range(segs):
                a = (i / segs) * math.tau
                ring.append(bm.verts.new((lx + r * math.cos(a), ly + r * math.sin(a), z)))
            rings.append((z, r, ring))

        # Etek içine ankraj uzantısı (dışarı taşmayan ince bağlantı)
        z_anchor = z_apron_bot + 0.014
        r_anchor = 0.0105 * r_sc
        anchor_ring = []
        for i in range(segs):
            a = (i / segs) * math.tau
            anchor_ring.append(bm.verts.new((lx + r_anchor * math.cos(a), ly + r_anchor * math.sin(a), z_anchor)))
        rings.append((z_anchor, r_anchor, anchor_ring))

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
# Ana 3'lü Zigon Takımı Birleştirme, Pivot ve Kayıt
# ---------------------------------------------------------------------------
def build_ekol_zigon_set():
    scene = clear_scene()
    materials = create_materials()

    col = bpy.data.collections.new("Ekol_Zigon_Takimi")
    scene.collection.children.link(col)

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # 3 kademeli iç içe zigon sehpa (showroom fotoğrafındaki basamaklı sergileme düzeni)
    # 1) Büyük Zigon (arka-üst)
    build_single_zigon(bm, uv_layer, width=0.580, depth=0.420, height=0.560, offset_y= 0.065, leg_scale=1.02)
    # 2) Orta Zigon (orta kademe, önde ~5.5 cm basamaklı taşma, yanlardan tam boşluklu!)
    build_single_zigon(bm, uv_layer, width=0.460, depth=0.380, height=0.490, offset_y=-0.010, leg_scale=0.96)
    # 3) Küçük Zigon (ön-alt kademe, önde ~5.5 cm basamaklı taşma, tam boşluklu!)
    build_single_zigon(bm, uv_layer, width=0.350, depth=0.340, height=0.420, offset_y=-0.085, leg_scale=0.90)

    # Pivotu tam alt-orta merkez (0, 0, 0) ve zemin tam Z = 0.000 yap
    bm.verts.ensure_lookup_table()
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]

    mid_x = 0.5 * (min(xs) + max(xs))
    mid_y = 0.5 * (min(ys) + max(ys))
    min_z = min(zs)

    for v in bm.verts:
        v.co.x -= mid_x
        v.co.y -= mid_y
        v.co.z -= min_z

    bm.normal_update()

    mesh = bpy.data.meshes.new("Ekol_Zigon_Takimi_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    mesh.use_auto_smooth = True
    mesh.auto_smooth_angle = math.radians(50.0)
    mesh.validate(verbose=False)

    obj = bpy.data.objects.new("Ekol_Zigon_Takimi", mesh)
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

    bpy.ops.mesh.primitive_plane_add(size=8.0, location=(0.0, 0.0, 0.0))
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
        ("KeyLight",  'AREA', ( 1.4, -1.6, 1.8), 140.0, 1.3),
        ("FillLight", 'AREA', (-1.6, -1.3, 1.3),  75.0, 1.5),
        ("RimLight",  'AREA', ( 0.0,  1.6, 1.5),  95.0, 1.4),
    ]
    for lname, ltype, loc, energy, size in lights_spec:
        ldata = bpy.data.lights.new(name=lname, type=ltype)
        ldata.energy = energy
        ldata.size = size
        lobj = bpy.data.objects.new(lname, ldata)
        lobj.location = loc
        direction = Vector((0.0, 0.0, 0.28)) - Vector(loc)
        lobj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
        scene.collection.objects.link(lobj)
        temp_objs.append(lobj)

    cdata = bpy.data.cameras.new("_TempCam")
    cdata.lens = 50.0
    cobj = bpy.data.objects.new("_TempCam", cdata)
    cam_loc = Vector((-0.88, -1.18, 0.78))
    target = Vector((0.00, 0.00, 0.28))
    cobj.location = cam_loc
    cobj.rotation_euler = (target - cam_loc).to_track_quat('-Z', 'Y').to_euler()
    scene.collection.objects.link(cobj)
    scene.camera = cobj
    temp_objs.append(cobj)

    scene.render.engine = 'BLENDER_EEVEE'
    scene.eevee.taa_render_samples = 32
    scene.eevee.use_gtao = True
    scene.eevee.gtao_distance = 0.22
    scene.eevee.use_soft_shadows = True
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 900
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
    out_blend = os.path.join(project_root, "models", "ekol", "ekol_zigon.blend")
    out_render = os.path.join(project_root, "renders", "ekol_zigon_kontrol.png")
    os.makedirs(os.path.dirname(out_blend), exist_ok=True)

    scene, obj = build_ekol_zigon_set()
    stats = get_model_stats(obj)

    bpy.ops.wm.save_as_mainfile(filepath=out_blend)

    if "--skip-render" not in sys.argv:
        render_kontrol_image(scene, out_render)

    print("=== EKOL 3'LU ZIGON SEHPA RAPORU ===")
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
    print("====================================")


if __name__ == "__main__":
    main()
