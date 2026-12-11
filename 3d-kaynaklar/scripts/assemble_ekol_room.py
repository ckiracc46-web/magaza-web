"""
Ekol Oturma Odası — Tam Kapalı 360° Lüks Salon Sahnesi (Blender 3.6)

İçerik:
- 6 Ekol Mobilya Parçası (3+3+1+1 Takım + Orta & Zigon Sehpa, sıfır çarpışma, Z=0):
  * Ekol_Uclu_Koltuk_1 & Ekol_Uclu_Koltuk_2 (aynı ortak materyal slotlarını paylaşır)
  * Ekol_Berjer_1 & Ekol_Berjer_2 (aynı ortak materyal slotlarını paylaşır)
  * Ekol_Orta_Sehpa & Ekol_Zigon_Takimi (aynı Sehpa_Tabla & Sehpa_Ahsap slotlarını paylaşır)
- Tam Kapalı 6.20 m x 5.80 m x 3.20 m Mimari Oda Kabuğu (4 Duvar + Gizli Işıklı Tavan):
  * Arka Duvar (Y = +2.90): Boiserie duvar çıtaları + organik bronz çerçeveli duvar aynası
  * Sol Duvar  (X = -3.10): Uyumlu boiserie duvar çıtaları + sol arka köşede tripod lambader
  * Sağ Duvar  (X = +3.10): Boydan boya antrasit/bronz doğramalı pencere + keten tül perdeler
  * Ön Duvar   (Y = -2.90): Minimalist konsol / TV ünitesi nişi + 2 modern duvar apliği
  * Tavan      (Z = +3.20): Gizli ışık bantlı (cove) alçıpan tavan + modern sarkıt avize
  * Halı       (4.00 m x 3.20 m): 2 kanepe ve 2 berjerin ön ayaklarını altına alan lüks halı

Çıktılar:
- models/ekol/ekol_oda_sahnesi.blend
- renders/ekol_oda_kontrol.png (oda içi ön-sol köşeden kontrol görseli)
"""

import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler


# ---------------------------------------------------------------------------
# Sahne ve Temel Yardımcılar
# ---------------------------------------------------------------------------
def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.0
    scene.unit_settings.length_unit = 'METERS'
    return scene


def get_or_create_collection(scene, name):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        scene.collection.children.link(col)
    return col


def make_flat_material(
    name,
    color,
    metallic=0.0,
    roughness=0.85,
    specular=0.30,
    sheen=0.0,
    alpha=1.0,
    emission=None,
    emission_strength=0.0,
):
    """Dokusuz, temiz Principled BSDF materyali oluşturur (Blender 3.6 uyumlu)."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing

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
    bsdf.inputs["Alpha"].default_value = alpha
    if emission is not None and emission_strength > 0.0:
        bsdf.inputs["Emission"].default_value = emission
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    if alpha < 0.99:
        mat.blend_method = 'BLEND'
        mat.shadow_method = 'NONE'

    mat.diffuse_color = color
    return mat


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


def finalize_mesh_obj(bm, name, collection, materials, auto_smooth_deg=50.0, loc=(0.0, 0.0, 0.0)):
    bm.normal_update()
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    mesh.use_auto_smooth = True
    mesh.auto_smooth_angle = math.radians(auto_smooth_deg)
    mesh.validate(verbose=False)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    collection.objects.link(obj)
    for m in materials:
        obj.data.materials.append(m)
    return obj


def add_box(bm, uv_layer, center, size, mat_idx=0, bevel=0.0, bevel_segs=2, smooth=False):
    """Merkez ve (sx, sy, sz) boyutlu temiz kutu (opsiyonel yumuşak pahlı) ekler."""
    cx, cy, cz = center
    sx, sy, sz = size
    mat = Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0))
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
    verts = ret["verts"]
    edges = list({e for v in verts for e in v.link_edges})
    if bevel > 0.0:
        bmesh.ops.bevel(
            bm,
            geom=edges,
            offset=bevel,
            segments=bevel_segs,
            profile=0.5,
            affect='EDGES',
            clamp_overlap=True,
        )
    bm.verts.ensure_lookup_table()
    visited = set()
    stack = [v for v in verts if v.is_valid]
    if not stack:
        return []
    faces = set()
    while stack:
        v = stack.pop()
        if v in visited:
            continue
        visited.add(v)
        for f in v.link_faces:
            faces.add(f)
            for fv in f.verts:
                if fv not in visited:
                    stack.append(fv)
    faces = list(faces)
    bm.normal_update()
    for f in faces:
        f.material_index = mat_idx
        f.smooth = smooth
    apply_cubic_world_uv(bm, faces, uv_layer, scale=1.0)
    return faces


def add_lathe(bm, uv_layer, profile_zr, center_xy=(0.0, 0.0), z_offset=0.0, segs=24, mat_idx=0, cap_bot=True, cap_top=True):
    """(z, r) torna profilinden pürüzsüz dönel yüzey oluşturur."""
    cx, cy = center_xy
    rings = []
    for z, r in profile_zr:
        ring = []
        for i in range(segs):
            a = (i / segs) * math.tau
            ring.append(bm.verts.new((cx + r * math.cos(a), cy + r * math.sin(a), z + z_offset)))
        rings.append(ring)

    faces = []
    for iz in range(len(rings) - 1):
        r0 = rings[iz]
        r1 = rings[iz + 1]
        for i in range(segs):
            inext = (i + 1) % segs
            faces.append(bm.faces.new((r0[i], r0[inext], r1[inext], r1[i])))

    flat_caps = []
    if cap_bot:
        fb = bm.faces.new(list(reversed(rings[0])))
        faces.append(fb)
        flat_caps.append(fb)
    if cap_top:
        ft = bm.faces.new(rings[-1])
        faces.append(ft)
        flat_caps.append(ft)

    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    for f in faces:
        f.material_index = mat_idx
        f.smooth = (f not in flat_caps)
    apply_cubic_world_uv(bm, faces, uv_layer, scale=1.0)
    return faces


def add_tube_segment(bm, uv_layer, p0, p1, r0, r1, segs=10, mat_idx=0):
    """p0 -> p1 arası konik silindirik tüp ekler."""
    v0 = Vector(p0)
    v1 = Vector(p1)
    axis = v1 - v0
    length = axis.length
    if length < 1e-6:
        return []
    z_dir = axis.normalized()
    up = Vector((0.0, 0.0, 1.0)) if abs(z_dir.z) < 0.95 else Vector((1.0, 0.0, 0.0))
    x_dir = up.cross(z_dir).normalized()
    y_dir = z_dir.cross(x_dir).normalized()

    ring0 = []
    ring1 = []
    for i in range(segs):
        a = (i / segs) * math.tau
        d = x_dir * math.cos(a) + y_dir * math.sin(a)
        ring0.append(bm.verts.new(v0 + d * r0))
        ring1.append(bm.verts.new(v1 + d * r1))

    faces = []
    for i in range(segs):
        inext = (i + 1) % segs
        faces.append(bm.faces.new((ring0[i], ring0[inext], ring1[inext], ring1[i])))
    fb = bm.faces.new(list(reversed(ring0)))
    ft = bm.faces.new(ring1)
    faces.extend([fb, ft])

    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    for f in faces:
        f.material_index = mat_idx
        f.smooth = True
    fb.smooth = False
    ft.smooth = False
    apply_cubic_world_uv(bm, faces, uv_layer, scale=1.0)
    return faces


def add_torus_ring(bm, uv_layer, center, major_r, minor_rx, minor_rz, segs_major=36, segs_minor=10, mat_idx=0, rot_euler=(0.0, 0.0, 0.0)):
    """Modern sarkıt avize için şık halka/torus profili üretir."""
    xform = Matrix.Translation(center) @ Euler(rot_euler, 'XYZ').to_matrix().to_4x4()
    rings = []
    for i in range(segs_major):
        a = (i / segs_major) * math.tau
        ca, sa = math.cos(a), math.sin(a)
        ring = []
        for j in range(segs_minor):
            b = (j / segs_minor) * math.tau
            cb, sb = math.cos(b), math.sin(b)
            r = major_r + minor_rx * cb
            p_local = Vector((r * ca, r * sa, minor_rz * sb))
            ring.append(bm.verts.new(xform @ p_local))
        rings.append(ring)

    faces = []
    for i in range(segs_major):
        r0 = rings[i]
        r1 = rings[(i + 1) % segs_major]
        for j in range(segs_minor):
            jn = (j + 1) % segs_minor
            faces.append(bm.faces.new((r0[j], r1[j], r1[jn], r0[jn])))

    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    for f in faces:
        f.material_index = mat_idx
        f.smooth = True
    apply_cubic_world_uv(bm, faces, uv_layer, scale=1.0)
    return faces


def get_world_bbox(obj):
    coords = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    xs = [c.x for c in coords]
    ys = [c.y for c in coords]
    zs = [c.z for c in coords]
    return (min(xs), max(xs)), (min(ys), max(ys)), (min(zs), max(zs))


def count_collection_tris(col):
    total = 0
    for obj in col.all_objects:
        if obj.type == 'MESH' and obj.data:
            obj.data.calc_loop_triangles()
            total += len(obj.data.loop_triangles)
    return total


# ---------------------------------------------------------------------------
# 1. 3+3+1+1 Ekol Mobilya Takımı (Aynı Ortak Materyal Slotlarını Paylaşır)
# ---------------------------------------------------------------------------
def load_and_place_ekol_furniture(scene, models_dir):
    """
    2 Adet 3'lü Kanepe + 2 Adet Berjer + Orta Sehpa + Zigon Sehpa takımını
    sıfır çarpışma ile yerleştirir. 2. kanepe ve 2. berjer aynı mesh/materyal
    slotlarını paylaşır (web sitesinde tek tıkla renk değişimi tüm takımı günceller).
    """
    col = get_or_create_collection(scene, "Ekol_Mobilyalar")

    def append_object(fname, src_obj_name):
        fpath = os.path.join(models_dir, fname)
        if not os.path.exists(fpath):
            raise FileNotFoundError(f"Mobilya dosyasi bulunamadi: {fpath}")
        with bpy.data.libraries.load(fpath, link=False) as (data_from, data_to):
            data_to.objects = [src_obj_name] if src_obj_name in data_from.objects else list(data_from.objects)
        obj = bpy.data.objects.get(src_obj_name)
        if obj is None:
            raise RuntimeError(f"{fpath} icinde {src_obj_name} bulunamadi!")
        return obj

    # Temel 4 kaynağı yükle
    sofa_1 = append_object("ekol_uclu.blend", "Ekol_Uclu_Koltuk")
    sofa_1.name = "Ekol_Uclu_Koltuk_1"

    # 2. Kanepe: aynı mesh ve materyal slotlarını paylaşan bağlı kopya!
    sofa_2 = bpy.data.objects.new("Ekol_Uclu_Koltuk_2", sofa_1.data)

    berjer_1 = append_object("ekol_berjer.blend", "Ekol_Berjer")
    berjer_1.name = "Ekol_Berjer_1"

    # 2. Berjer: aynı mesh ve materyal slotlarını paylaşan bağlı kopya!
    berjer_2 = bpy.data.objects.new("Ekol_Berjer_2", berjer_1.data)

    orta_sehpa = append_object("ekol_orta_sehpa.blend", "Ekol_Orta_Sehpa")
    zigon = append_object("ekol_zigon.blend", "Ekol_Zigon_Takimi")

    placements = [
        (sofa_1,     (-0.25,  1.85, 0.00),    0.0),   # Arka duvar önü -> öne bakar
        (sofa_2,     (-2.05, -0.15, 0.00),   90.0),   # Sol duvar önü  -> sağa / merkeze bakar
        (orta_sehpa, (-0.20,  0.15, 0.00),    0.0),   # İki kanepenin ortası
        (berjer_1,   ( 1.65,  0.85, 0.00),  -45.0),   # Sağ ön-arka çapraz -> orta sehpaya dönük
        (berjer_2,   ( 1.65, -0.85, 0.00), -125.0),   # Sağ ön-alt çapraz  -> orta sehpaya dönük
        (zigon,      ( 1.95,  0.00, 0.00),  -90.0),   # İki berjerin tam arasında -> odaya dönük
    ]

    furniture_objs = []
    for obj, loc, rot_deg in placements:
        if obj.name not in col.objects:
            col.objects.link(obj)
        obj.location = Vector(loc)
        obj.rotation_euler = Euler((0.0, 0.0, math.radians(rot_deg)), 'XYZ')
        obj.scale = Vector((1.0, 1.0, 1.0))
        furniture_objs.append(obj)

    # Ortak materyal slotlarını kesin isimlerle tekilleştir (sıfır .001 kopyası!)
    canonical_names = [
        "Kumas_Ana",
        "Kumas_Kombin",
        "Ahsap_Baza",
        "Ayak_Materyal",
        "Sehpa_Tabla",
        "Sehpa_Ahsap",
    ]
    canonical_mats = {n: bpy.data.materials[n] for n in canonical_names if n in bpy.data.materials}

    for obj in furniture_objs:
        for idx, slot in enumerate(obj.material_slots):
            if slot.material:
                base = slot.material.name.split(".")[0]
                if base in canonical_mats:
                    obj.data.materials[idx] = canonical_mats[base]

    for mat in list(bpy.data.materials):
        if mat.users == 0:
            bpy.data.materials.remove(mat)

    # Z = 0.000 bounding-box zemin doğrulaması
    bpy.context.view_layer.update()
    for obj in furniture_objs:
        _, _, bz = get_world_bbox(obj)
        if abs(bz[0]) > 1e-4:
            obj.location.z -= bz[0]
            bpy.context.view_layer.update()

    return col, furniture_objs


# ---------------------------------------------------------------------------
# 2. Tam Kapalı 6.20 m x 5.80 m x 3.20 m Mimari Oda Kabuğu (4 Duvar + Tavan)
# ---------------------------------------------------------------------------
def build_architectural_shell(scene):
    """
    360° kamera dönüşünde dışarıda boşluk bırakmayan tam kapalı lüks salon kabuğu:
    - Zemin + 4.00 m x 3.20 m pahlı lüks halı
    - Arka duvar (Y = +2.90) boiserie çıtalı
    - Sol duvar (X = -3.10) boiserie çıtalı
    - Sağ duvar (X = +3.10) boydan boya pencere + keten tül perde
    - Ön duvar (Y = -2.90) minimalist konsol/TV ünitesi nişi + 2 duvar apliği
    - Tavan (Z = +3.20) gizli ışık bantlı (cove) alçıpan tavan
    """
    col = get_or_create_collection(scene, "Mimari_Yapi")

    mat_floor    = make_flat_material("Zemin_Materyal",    (0.665, 0.638, 0.592, 1.0), metallic=0.0,  roughness=0.66, specular=0.35)
    mat_rug      = make_flat_material("Hali_Materyal",     (0.585, 0.548, 0.495, 1.0), metallic=0.0,  roughness=0.96, specular=0.10, sheen=0.45)
    mat_wall     = make_flat_material("Duvar_Materyal",    (0.755, 0.735, 0.702, 1.0), metallic=0.0,  roughness=0.88, specular=0.15)
    mat_ceiling  = make_flat_material("Tavan_Materyal",    (0.845, 0.835, 0.818, 1.0), metallic=0.0,  roughness=0.90, specular=0.12)
    mat_cove_led = make_flat_material("Gizli_Isik_Bant",   (1.000, 0.945, 0.855, 1.0), metallic=0.0,  roughness=0.50, emission=(1.0, 0.93, 0.82, 1.0), emission_strength=2.2)
    mat_mullion  = make_flat_material("Dograma_Materyal",  (0.045, 0.040, 0.036, 1.0), metallic=0.72, roughness=0.30, specular=0.55)
    mat_glass    = make_flat_material("Cam_Materyal",      (0.840, 0.895, 0.945, 1.0), metallic=0.0,  roughness=0.05, specular=0.85, alpha=0.10)
    mat_curtain  = make_flat_material("Perde_Materyal",    (0.910, 0.895, 0.868, 1.0), metallic=0.0,  roughness=0.88, specular=0.12, sheen=0.35, alpha=0.74)
    mat_niche    = make_flat_material("Nis_Arka_Materyal", (0.640, 0.612, 0.572, 1.0), metallic=0.0,  roughness=0.86, specular=0.15)
    mat_console  = make_flat_material("Konsol_Lake",       (0.810, 0.782, 0.732, 1.0), metallic=0.0,  roughness=0.28, specular=0.50)
    mat_walnut   = make_flat_material("Konsol_Ahsap",      (0.095, 0.046, 0.022, 1.0), metallic=0.04, roughness=0.34, specular=0.46)
    mat_tv       = make_flat_material("TV_Ekran",          (0.025, 0.026, 0.028, 1.0), metallic=0.15, roughness=0.12, specular=0.75)
    mat_bronze   = make_flat_material("Aksesuar_Bronz",    (0.240, 0.175, 0.118, 1.0), metallic=0.72, roughness=0.28, specular=0.55)
    mat_sconce   = make_flat_material("Aplik_Cam",         (1.000, 0.940, 0.840, 1.0), metallic=0.0,  roughness=0.35, emission=(1.0, 0.91, 0.76, 1.0), emission_strength=1.8)

    room_h  = 3.20
    x_left  = -3.10
    x_right =  3.10
    y_front = -2.90
    y_back  =  2.90
    room_w  = x_right - x_left   # 6.20 m
    room_d  = y_back - y_front   # 5.80 m

    def add_boiserie_frame_on_y(bm, uv, y_face, inward_sign, x0, x1, z0, z1):
        """Y düzlemindeki duvar yüzeyine çift çerçeveli zarif boiserie çıta ekler."""
        pw = x1 - x0
        ph = z1 - z0
        pcx = 0.5 * (x0 + x1)
        pcz = 0.5 * (z0 + z1)
        bw, bd = 0.028, 0.014
        ym = y_face + inward_sign * (bd * 0.5)
        add_box(bm, uv, (pcx, ym, z1), (pw + bw, bd, bw), mat_idx=0, bevel=0.003, bevel_segs=1, smooth=True)
        add_box(bm, uv, (pcx, ym, z0), (pw + bw, bd, bw), mat_idx=0, bevel=0.003, bevel_segs=1, smooth=True)
        add_box(bm, uv, (x0,  ym, pcz), (bw, bd, ph), mat_idx=0, bevel=0.003, bevel_segs=1, smooth=True)
        add_box(bm, uv, (x1,  ym, pcz), (bw, bd, ph), mat_idx=0, bevel=0.003, bevel_segs=1, smooth=True)
        ins, ibw, ibd = 0.090, 0.016, 0.009
        ymi = y_face + inward_sign * (ibd * 0.5)
        add_box(bm, uv, (pcx, ymi, z1 - ins), (pw - 2 * ins + ibw, ibd, ibw), mat_idx=0, bevel=0.002, bevel_segs=1, smooth=True)
        add_box(bm, uv, (pcx, ymi, z0 + ins), (pw - 2 * ins + ibw, ibd, ibw), mat_idx=0, bevel=0.002, bevel_segs=1, smooth=True)
        add_box(bm, uv, (x0 + ins, ymi, pcz), (ibw, ibd, ph - 2 * ins), mat_idx=0, bevel=0.002, bevel_segs=1, smooth=True)
        add_box(bm, uv, (x1 - ins, ymi, pcz), (ibw, ibd, ph - 2 * ins), mat_idx=0, bevel=0.002, bevel_segs=1, smooth=True)

    def add_boiserie_frame_on_x(bm, uv, x_face, inward_sign, y0, y1, z0, z1):
        """X düzlemindeki duvar yüzeyine çift çerçeveli zarif boiserie çıta ekler."""
        pw = y1 - y0
        ph = z1 - z0
        pcy = 0.5 * (y0 + y1)
        pcz = 0.5 * (z0 + z1)
        bw, bd = 0.028, 0.014
        xm = x_face + inward_sign * (bd * 0.5)
        add_box(bm, uv, (xm, pcy, z1), (bd, pw + bw, bw), mat_idx=0, bevel=0.003, bevel_segs=1, smooth=True)
        add_box(bm, uv, (xm, pcy, z0), (bd, pw + bw, bw), mat_idx=0, bevel=0.003, bevel_segs=1, smooth=True)
        add_box(bm, uv, (xm, y0,  pcz), (bd, bw, ph), mat_idx=0, bevel=0.003, bevel_segs=1, smooth=True)
        add_box(bm, uv, (xm, y1,  pcz), (bd, bw, ph), mat_idx=0, bevel=0.003, bevel_segs=1, smooth=True)
        ins, ibw, ibd = 0.090, 0.016, 0.009
        xmi = x_face + inward_sign * (ibd * 0.5)
        add_box(bm, uv, (xmi, pcy, z1 - ins), (ibd, pw - 2 * ins + ibw, ibw), mat_idx=0, bevel=0.002, bevel_segs=1, smooth=True)
        add_box(bm, uv, (xmi, pcy, z0 + ins), (ibd, pw - 2 * ins + ibw, ibw), mat_idx=0, bevel=0.002, bevel_segs=1, smooth=True)
        add_box(bm, uv, (xmi, y0 + ins, pcz), (ibd, ibw, ph - 2 * ins), mat_idx=0, bevel=0.002, bevel_segs=1, smooth=True)
        add_box(bm, uv, (xmi, y1 - ins, pcz), (ibd, ibw, ph - 2 * ins), mat_idx=0, bevel=0.002, bevel_segs=1, smooth=True)

    # --- A) Geniş Açık Taş Zemin (Z = 0.000) ---
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    add_box(bm, uv, (0.0, 0.0, -0.05), (room_w + 0.50, room_d + 0.50, 0.10), mat_idx=0)
    finalize_mesh_obj(bm, "Zemin", col, [mat_floor])

    # --- B) Büyük Lüks Salon Halısı: 4.00 m x 3.20 m (2 kanepe + 2 berjer ön ayaklarını içine alır) ---
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    add_box(bm, uv, (-0.10, 0.25, 0.004), (4.00, 3.20, 0.007), mat_idx=0, bevel=0.003, bevel_segs=2, smooth=True)
    finalize_mesh_obj(bm, "Salon_Halisi", col, [mat_rug])

    # --- C) Arka Duvar (Y = +2.90, H = 3.20 m) + Boiserie + Süpürgelik ---
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    add_box(bm, uv, (0.0, y_back + 0.09, room_h * 0.5), (room_w + 0.36, 0.18, room_h), mat_idx=0)
    add_box(bm, uv, (0.0, y_back - 0.009, 0.060), (room_w, 0.018, 0.120), mat_idx=0, bevel=0.003, bevel_segs=1, smooth=True)
    # 3 dengeli boiserie panosu (orta pano 1. kanepe & aynayı çerçeveler)
    for x0, x1 in [(-2.78, -1.52), (-1.28, 0.78), (1.02, 2.72)]:
        add_boiserie_frame_on_y(bm, uv, y_back, -1.0, x0, x1, 0.28, 2.82)
    finalize_mesh_obj(bm, "Arka_Duvar", col, [mat_wall])

    # --- D) Sol Duvar (X = -3.10, H = 3.20 m) + Uyumlu Boiserie + Süpürgelik ---
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    add_box(bm, uv, (x_left - 0.09, 0.0, room_h * 0.5), (0.18, room_d + 0.36, room_h), mat_idx=0)
    add_box(bm, uv, (x_left + 0.009, 0.0, 0.060), (0.018, room_d, 0.120), mat_idx=0, bevel=0.003, bevel_segs=1, smooth=True)
    # 3 dengeli boiserie panosu (orta pano 2. kanepeyi çerçeveler)
    for y0, y1 in [(-2.58, -1.42), (-1.18, 0.88), (1.12, 2.58)]:
        add_boiserie_frame_on_x(bm, uv, x_left, +1.0, y0, y1, 0.28, 2.82)
    finalize_mesh_obj(bm, "Sol_Duvar", col, [mat_wall])

    # --- E) Sağ Duvar (X = +3.10): Boydan Boya Modern Salon Penceresi ---
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    win_y0 = -2.62
    win_y1 =  2.62
    win_len = win_y1 - win_y0

    # Pencere sağ/sol dar duvar kolonları ve üst lento (mat_wall = 0)
    add_box(bm, uv, (x_right + 0.09,  2.76, room_h * 0.5), (0.18, 0.30, room_h), mat_idx=0)
    add_box(bm, uv, (x_right + 0.09, -2.76, room_h * 0.5), (0.18, 0.30, room_h), mat_idx=0)
    add_box(bm, uv, (x_right + 0.09,  0.00, 3.12), (0.18, room_d + 0.36, 0.16), mat_idx=0)

    # İnce antrasit/bronz doğrama çerçeve ve kayıtlar (mat_mullion = 1)
    add_box(bm, uv, (x_right + 0.025, 0.0, 0.025), (0.070, win_len, 0.050), mat_idx=1, bevel=0.003, bevel_segs=1, smooth=True)
    add_box(bm, uv, (x_right + 0.025, 0.0, 3.020), (0.070, win_len, 0.055), mat_idx=1, bevel=0.003, bevel_segs=1, smooth=True)
    add_box(bm, uv, (x_right + 0.025, 0.0, 2.500), (0.058, win_len, 0.038), mat_idx=1, bevel=0.003, bevel_segs=1, smooth=True)
    # 5 dikey ince kayıt -> 4 büyük panoramik cam bölme
    for my in (win_y0 + 0.022, -1.30, 0.00, 1.30, win_y1 - 0.022):
        add_box(bm, uv, (x_right + 0.025, my, 1.52), (0.064, 0.044, 3.00), mat_idx=1, bevel=0.003, bevel_segs=1, smooth=True)

    # Mimari cam panel (doğramanın 3.5 cm dışında -> doğramalar keskin koyu okunur)
    add_box(bm, uv, (x_right + 0.078, 0.0, 1.52), (0.010, win_len - 0.06, 2.96), mat_idx=2)
    finalize_mesh_obj(bm, "Sag_Pencere_Cephe", col, [mat_wall, mat_mullion, mat_glass])

    # --- F) Hafif Dalgalı Modern Keten Tül Perde (Sağ Pencere Kenarları, X = +2.96) ---
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")

    def build_drapery_panel(y_start, y_end, x_base, z_bot=0.015, z_top=3.04, ny=34, nz=10, waves=5.5, amp=0.042):
        grid = [[None] * (nz + 1) for _ in range(ny + 1)]
        for iy in range(ny + 1):
            ty = iy / ny
            y = y_start + (y_end - y_start) * ty
            for iz in range(nz + 1):
                tz = iz / nz
                z = z_bot + (z_top - z_bot) * tz
                fold_amp = amp * (0.72 + 0.28 * (1.0 - tz))
                x = x_base + fold_amp * math.sin(ty * waves * math.tau)
                y_sway = y + 0.012 * math.sin(tz * math.pi) * (0.5 - ty)
                grid[iy][iz] = bm.verts.new((x, y_sway, z))

        p_faces = []
        for iy in range(ny):
            for iz in range(nz):
                f = bm.faces.new((grid[iy][iz], grid[iy + 1][iz], grid[iy + 1][iz + 1], grid[iy][iz + 1]))
                f.material_index = 0
                f.smooth = True
                p_faces.append(f)
        return p_faces

    pf1 = build_drapery_panel( 1.72,  2.82, x_base=2.96, waves=5.5, amp=0.040)
    pf2 = build_drapery_panel(-2.82, -1.72, x_base=2.96, waves=5.5, amp=0.040)
    bm.normal_update()
    apply_cubic_world_uv(bm, pf1 + pf2, uv, scale=1.0)
    finalize_mesh_obj(bm, "Tul_Perde", col, [mat_curtain])

    # --- G) Ön Duvar (Y = -2.90): Tam Kapalı Karşı Cephe + TV/Konsol Nişi + 2 Duvar Apliği ---
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    # Ana ön duvar gövdesi (mat_wall = 0)
    add_box(bm, uv, (0.0, y_front - 0.09, room_h * 0.5), (room_w + 0.36, 0.18, room_h), mat_idx=0)
    add_box(bm, uv, (0.0, y_front + 0.009, 0.060), (room_w, 0.018, 0.120), mat_idx=0, bevel=0.003, bevel_segs=1, smooth=True)
    # Ön duvar sol/sağ kanat boiserie çerçeveleri
    add_boiserie_frame_on_y(bm, uv, y_front, +1.0, -2.78, -1.72, 0.28, 2.82)
    add_boiserie_frame_on_y(bm, uv, y_front, +1.0,  1.42,  2.72, 0.28, 2.82)

    # Ortada mimari TV/Konsol niş çerçevesi (sol-sağ çıkma kolonlar + üst alınlık, mat_wall = 0)
    niche_cx = -0.15
    # Niş yan dikey duvar çıkmaları (12 cm derinlik -> modern gömme niş etkisi)
    add_box(bm, uv, (niche_cx - 1.38, y_front + 0.06, 1.56), (0.14, 0.12, 3.00), mat_idx=0, bevel=0.004, bevel_segs=1, smooth=True)
    add_box(bm, uv, (niche_cx + 1.38, y_front + 0.06, 1.56), (0.14, 0.12, 3.00), mat_idx=0, bevel=0.004, bevel_segs=1, smooth=True)
    add_box(bm, uv, (niche_cx,        y_front + 0.06, 2.94), (2.90, 0.12, 0.24), mat_idx=0, bevel=0.004, bevel_segs=1, smooth=True)

    # Niş arka dokulu kontrast paneli (mat_niche = 1)
    add_box(bm, uv, (niche_cx, y_front + 0.015, 1.66), (2.62, 0.025, 2.34), mat_idx=1)

    # Yere yakın minimalist modern konsol / TV ünitesi (X: 2.52 m, D: 0.42 m, Z: 0.08..0.44 m)
    # Alt gizli bronz baza (mat_bronze = 5)
    add_box(bm, uv, (niche_cx, y_front + 0.19, 0.040), (2.36, 0.34, 0.080), mat_idx=5)
    # 4 kapaklı krem lake gövde (mat_console = 2)
    for k in range(4):
        kx = niche_cx - 0.945 + k * 0.630
        add_box(bm, uv, (kx, y_front + 0.21, 0.255), (0.618, 0.40, 0.340), mat_idx=2, bevel=0.004, bevel_segs=2, smooth=True)
    # Üst ince koyu ceviz tabla (mat_walnut = 3)
    add_box(bm, uv, (niche_cx, y_front + 0.215, 0.436), (2.54, 0.42, 0.022), mat_idx=3, bevel=0.004, bevel_segs=2, smooth=True)

    # Minimalist çerçevesiz duvar TV ekranı (mat_tv = 4) + ince bronz çerçeve (mat_bronze = 5)
    add_box(bm, uv, (niche_cx, y_front + 0.045, 1.32), (1.58, 0.024, 0.90), mat_idx=5, bevel=0.003, bevel_segs=1, smooth=True)
    add_box(bm, uv, (niche_cx, y_front + 0.058, 1.32), (1.55, 0.008, 0.87), mat_idx=4)

    # 2 Adet Modern Dikey Bronz & Opal Cam Duvar Apliği (nişin sağ ve sol yanında)
    for sx in (niche_cx - 1.56, niche_cx + 1.56):
        # Duvar rozeti ve bronz gövde (mat_bronze = 5)
        add_box(bm, uv, (sx, y_front + 0.020, 1.52), (0.045, 0.028, 0.16), mat_idx=5, bevel=0.005, bevel_segs=2, smooth=True)
        # Dikey parlayan opal cam tüp (mat_sconce = 6)
        add_lathe(bm, uv, [(1.30, 0.016), (1.31, 0.018), (1.73, 0.018), (1.74, 0.016)], center_xy=(sx, y_front + 0.052), segs=16, mat_idx=6)

    finalize_mesh_obj(bm, "On_Duvar", col, [mat_wall, mat_niche, mat_console, mat_walnut, mat_tv, mat_bronze, mat_sconce])

    # --- H) Tam Kapalı Gizli Işık Bantlı (Cove) Alçıpan Tavan (Z = 3.20 m) ---
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    # Üst ana tavan plakası (Z = 3.20 .. 3.34 -> 360° tam kapalı!)
    add_box(bm, uv, (0.0, 0.0, room_h + 0.07), (room_w + 0.40, room_d + 0.40, 0.14), mat_idx=0)

    # Çevresel düşük alçıpan bant (cove soffit: 42 cm genişlik, Z = 3.04 .. 3.20 m)
    soffit_w = 0.42
    soffit_h = 0.16
    sz_c = room_h - soffit_h * 0.5
    # Arka, ön, sol, sağ bantlar
    add_box(bm, uv, (0.0, y_back  - soffit_w * 0.5, sz_c), (room_w, soffit_w, soffit_h), mat_idx=0, bevel=0.004, bevel_segs=1, smooth=True)
    add_box(bm, uv, (0.0, y_front + soffit_w * 0.5, sz_c), (room_w, soffit_w, soffit_h), mat_idx=0, bevel=0.004, bevel_segs=1, smooth=True)
    add_box(bm, uv, (x_left  + soffit_w * 0.5, 0.0, sz_c), (soffit_w, room_d - 2 * soffit_w, soffit_h), mat_idx=0, bevel=0.004, bevel_segs=1, smooth=True)
    add_box(bm, uv, (x_right - soffit_w * 0.5, 0.0, sz_c), (soffit_w, room_d - 2 * soffit_w, soffit_h), mat_idx=0, bevel=0.004, bevel_segs=1, smooth=True)

    # Gizli LED ışık şeridi (havuz iç kenarı boyunca sıcak ışık çizgisi, mat_cove_led = 1)
    led_z = room_h - 0.065
    inner_x = x_right - soffit_w
    inner_y = y_back - soffit_w
    add_box(bm, uv, (0.0,  inner_y + 0.010, led_z), (2 * inner_x, 0.018, 0.024), mat_idx=1)
    add_box(bm, uv, (0.0, -inner_y - 0.010, led_z), (2 * inner_x, 0.018, 0.024), mat_idx=1)
    add_box(bm, uv, ( inner_x + 0.010, 0.0, led_z), (0.018, 2 * inner_y, 0.024), mat_idx=1)
    add_box(bm, uv, (-inner_x - 0.010, 0.0, led_z), (0.018, 2 * inner_y, 0.024), mat_idx=1)

    finalize_mesh_obj(bm, "Tavan", col, [mat_ceiling, mat_cove_led])

    return col


# ---------------------------------------------------------------------------
# 3. Minimal Lüks Aksesuarlar + Modern Sarkıt Avize (Aksesuarlar < 15.000 Üçgen)
# ---------------------------------------------------------------------------
def build_luxury_accessories(scene):
    """
    1) Organik asimetrik ince bronz çerçeveli duvar aynası (-0.25, 2.86, 1.68)
    2) Sol arka köşe tasarım tripod lambader (-2.35, 2.15, 0.00)
    3) Sağ arka pencere köşesi büyük taş saksılı salon ağacı (2.48, 2.32, 0.00)
    4) Orta sehpa üstü 2 art-book + mat seramik vazo (sehpa merkezi -0.20, 0.15, Z = 0.420)
    5) Oda merkezinde tavandan sarkan zarif çift halkalı modern sarkıt avize (-0.20, 0.15, 3.20)
    """
    col = get_or_create_collection(scene, "Aksesuarlar")

    mat_bronze   = make_flat_material("Aksesuar_Bronz",     (0.240, 0.175, 0.118, 1.0), metallic=0.72, roughness=0.28, specular=0.55)
    mat_mirror   = make_flat_material("Ayna_Cam",           (0.860, 0.875, 0.885, 1.0), metallic=0.96, roughness=0.05, specular=0.90)
    mat_lamp_leg = make_flat_material("Lambader_Metal",     (0.065, 0.062, 0.060, 1.0), metallic=0.55, roughness=0.38, specular=0.45)
    mat_shade    = make_flat_material("Abajur_Kumas",       (0.925, 0.895, 0.835, 1.0), metallic=0.00, roughness=0.88, specular=0.15, sheen=0.35, emission=(1.0, 0.91, 0.76, 1.0), emission_strength=0.45)
    mat_pot      = make_flat_material("Saksi_Tas",          (0.765, 0.742, 0.702, 1.0), metallic=0.00, roughness=0.86, specular=0.18)
    mat_soil     = make_flat_material("Toprak_Materyal",    (0.145, 0.110, 0.082, 1.0), metallic=0.00, roughness=0.96, specular=0.05)
    mat_bark     = make_flat_material("Bitki_Govde",        (0.220, 0.165, 0.118, 1.0), metallic=0.00, roughness=0.88, specular=0.12)
    mat_leaf     = make_flat_material("Bitki_Yaprak",       (0.215, 0.295, 0.175, 1.0), metallic=0.00, roughness=0.62, specular=0.28)
    mat_book1    = make_flat_material("Kitap_Kapak_Krem",   (0.765, 0.725, 0.665, 1.0), metallic=0.00, roughness=0.82, specular=0.18)
    mat_book2    = make_flat_material("Kitap_Kapak_Koyu",   (0.205, 0.192, 0.180, 1.0), metallic=0.00, roughness=0.78, specular=0.20)
    mat_pages    = make_flat_material("Kitap_Sayfa",        (0.915, 0.898, 0.862, 1.0), metallic=0.00, roughness=0.90, specular=0.10)
    mat_vase     = make_flat_material("Seramik_Vazo",       (0.840, 0.812, 0.765, 1.0), metallic=0.00, roughness=0.64, specular=0.32)
    mat_avize_lt = make_flat_material("Avize_Isik_Cam",     (1.000, 0.950, 0.865, 1.0), metallic=0.00, roughness=0.25, emission=(1.0, 0.93, 0.81, 1.0), emission_strength=2.8)

    # -----------------------------------------------------------------------
    # 1) Organik Asimetrik Duvar Aynası (Arka duvar üzerinde 1. kanepe hizasında)
    # -----------------------------------------------------------------------
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    n_m = 48

    def organic_mirror_pt(a, scale=1.0):
        rx = 0.56 * (1.0 + 0.08 * math.cos(2.0 * a - 0.5) + 0.055 * math.sin(3.0 * a + 0.4))
        rz = 0.46 * (1.0 + 0.07 * math.sin(2.0 * a + 0.7) - 0.045 * math.cos(3.0 * a - 0.2))
        return rx * math.cos(a) * scale, rz * math.sin(a) * scale

    frame_prof = [(0.965, 0.015), (1.000, 0.015), (1.005, -0.011), (0.960, -0.011)]
    f_rings = []
    for sc, dy in frame_prof:
        ring = []
        for i in range(n_m):
            a = (i / n_m) * math.tau
            x, z = organic_mirror_pt(a, scale=sc)
            ring.append(bm.verts.new((x, dy, z)))
        f_rings.append(ring)

    frame_faces = []
    for k in range(len(f_rings)):
        r0 = f_rings[k]
        r1 = f_rings[(k + 1) % len(f_rings)]
        for i in range(n_m):
            inext = (i + 1) % n_m
            f = bm.faces.new((r0[i], r0[inext], r1[inext], r1[i]))
            f.material_index = 0
            f.smooth = True
            frame_faces.append(f)

    m_ring = [bm.verts.new((organic_mirror_pt((i / n_m) * math.tau, 0.968)[0], -0.012,
                            organic_mirror_pt((i / n_m) * math.tau, 0.968)[1])) for i in range(n_m)]
    v_mc = bm.verts.new((0.0, -0.012, 0.0))
    mirror_faces = []
    for i in range(n_m):
        inext = (i + 1) % n_m
        f = bm.faces.new((m_ring[inext], m_ring[i], v_mc))
        f.material_index = 1
        f.smooth = False
        mirror_faces.append(f)

    b_ring = [bm.verts.new((organic_mirror_pt((i / n_m) * math.tau, 0.965)[0], 0.015,
                            organic_mirror_pt((i / n_m) * math.tau, 0.965)[1])) for i in range(n_m)]
    v_bc = bm.verts.new((0.0, 0.015, 0.0))
    for i in range(n_m):
        inext = (i + 1) % n_m
        f = bm.faces.new((b_ring[i], b_ring[inext], v_bc))
        f.material_index = 0
        f.smooth = False
        frame_faces.append(f)

    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=frame_faces)
    apply_cubic_world_uv(bm, frame_faces + mirror_faces, uv, scale=1.0)
    finalize_mesh_obj(bm, "Duvar_Aynasi", col, [mat_bronze, mat_mirror], loc=(-0.25, 2.86, 1.68))

    # -----------------------------------------------------------------------
    # 2) Sol Arka Köşe Tasarım Tripod Lambader: (-2.35, 2.15, 0.00)
    # -----------------------------------------------------------------------
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")

    for k in range(3):
        a = math.radians(30.0 + k * 120.0)
        p_bot = (0.27 * math.cos(a), 0.27 * math.sin(a), 0.000)
        p_top = (0.022 * math.cos(a), 0.022 * math.sin(a), 1.360)
        add_tube_segment(bm, uv, p_bot, p_top, r0=0.008, r1=0.010, segs=10, mat_idx=0)

    add_lathe(bm, uv, [(1.32, 0.024), (1.34, 0.030), (1.38, 0.030), (1.40, 0.014), (1.64, 0.010)], segs=18, mat_idx=1)

    shade_prof = [
        (1.400, 0.220),
        (1.404, 0.224),
        (1.565, 0.208),
        (1.726, 0.192),
        (1.730, 0.188),
        (1.726, 0.184),
        (1.565, 0.200),
        (1.404, 0.215),
    ]
    add_lathe(bm, uv, shade_prof, segs=28, mat_idx=2, cap_bot=False, cap_top=False)
    finalize_mesh_obj(bm, "Kose_Lambader", col, [mat_lamp_leg, mat_bronze, mat_shade], loc=(-2.35, 2.15, 0.00))

    # -----------------------------------------------------------------------
    # 3) Büyük Taş Saksılı Minimal Salon Ağacı: (2.48, 2.32, 0.00)
    # -----------------------------------------------------------------------
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")

    pot_prof = [
        (0.000, 0.175),
        (0.015, 0.192),
        (0.085, 0.215),
        (0.250, 0.228),
        (0.435, 0.222),
        (0.456, 0.216),
        (0.460, 0.205),
        (0.454, 0.195),
        (0.395, 0.195),
    ]
    add_lathe(bm, uv, pot_prof, segs=24, mat_idx=0, cap_bot=True, cap_top=False)
    add_lathe(bm, uv, [(0.395, 0.196), (0.408, 0.194), (0.416, 0.045)], segs=18, mat_idx=1, cap_bot=False, cap_top=True)

    trunk_pts = [
        (0.000,  0.000, 0.400, 0.026),
        (0.016, -0.012, 0.680, 0.021),
        (-0.012, 0.014, 0.960, 0.017),
        (0.006, -0.006, 1.240, 0.012),
    ]
    for i in range(len(trunk_pts) - 1):
        x0, y0, z0, r0 = trunk_pts[i]
        x1, y1, z1, r1 = trunk_pts[i + 1]
        add_tube_segment(bm, uv, (x0, y0, z0), (x1, y1, z1), r0, r1, segs=8, mat_idx=2)

    branches = [
        ((-0.010,  0.012, 0.96), (-0.16, -0.12, 1.25), (-0.28, -0.20, 1.50)),
        (( 0.002,  0.004, 1.05), ( 0.18, -0.13, 1.35), ( 0.28, -0.22, 1.62)),
        (( 0.005, -0.002, 1.14), (-0.14,  0.16, 1.44), (-0.24,  0.24, 1.70)),
        (( 0.006, -0.006, 1.20), ( 0.16,  0.14, 1.52), ( 0.22,  0.20, 1.78)),
        (( 0.006, -0.006, 1.24), (-0.02, -0.04, 1.58), (-0.04, -0.06, 1.90)),
    ]

    leaf_faces = []

    def add_leaf(pos, dir_vec, length=0.095, width=0.038):
        d = dir_vec.normalized()
        up = Vector((0.0, 0.0, 1.0)) if abs(d.z) < 0.92 else Vector((1.0, 0.0, 0.0))
        side = d.cross(up).normalized()
        nrm = side.cross(d).normalized()
        p0 = Vector(pos)
        p_mid = p0 + d * (length * 0.48) + nrm * (length * 0.08)
        p_tip = p0 + d * length - nrm * (length * 0.05)
        p_l = p_mid + side * (width * 0.5)
        p_r = p_mid - side * (width * 0.5)

        v0 = bm.verts.new(p0)
        vl = bm.verts.new(p_l)
        vr = bm.verts.new(p_r)
        vt = bm.verts.new(p_tip)
        vm = bm.verts.new(p_mid + nrm * (length * 0.04))

        for tri in ((v0, vl, vm), (v0, vm, vr), (vl, vt, vm), (vm, vt, vr)):
            f = bm.faces.new(tri)
            f.material_index = 3
            f.smooth = True
            leaf_faces.append(f)

    for b_idx, (p0, p1, p2) in enumerate(branches):
        add_tube_segment(bm, uv, p0, p1, 0.011, 0.007, segs=7, mat_idx=2)
        add_tube_segment(bm, uv, p1, p2, 0.007, 0.003, segs=6, mat_idx=2)
        for k in range(34):
            t = 0.22 + 0.78 * (k / 33.0)
            u = 1.0 - t
            pt = Vector(p0) * (u * u) + Vector(p1) * (2.0 * u * t) + Vector(p2) * (t * t)
            ang = k * 2.39996 + b_idx * 1.1
            pitch = -0.15 + 0.55 * math.sin(k * 0.7 + b_idx)
            l_dir = Vector((math.cos(ang), math.sin(ang), pitch))
            l_len = 0.088 + 0.038 * math.sin(t * math.pi)
            add_leaf(pt, l_dir, length=l_len, width=l_len * 0.38)

    bm.normal_update()
    apply_cubic_world_uv(bm, leaf_faces, uv, scale=2.0)
    finalize_mesh_obj(bm, "Salon_Bitkisi", col, [mat_pot, mat_soil, mat_bark, mat_leaf], loc=(2.48, 2.32, 0.00))

    # -----------------------------------------------------------------------
    # 4) Orta Sehpa Üstü Dekor: 2 Art-Book + Mat Seramik Vazo (-0.20, 0.15, Z = 0.420)
    # -----------------------------------------------------------------------
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")

    def add_art_book(loc_xy, z_base, w, d, h, rot_deg, cover_mat_idx):
        rot = Matrix.Rotation(math.radians(rot_deg), 4, 'Z')
        base_m = Matrix.Translation((loc_xy[0], loc_xy[1], z_base)) @ rot
        cover_t = 0.0035

        def local_box(l_center, l_size, m_idx):
            m = base_m @ Matrix.Translation(l_center) @ Matrix.Diagonal((l_size[0], l_size[1], l_size[2], 1.0))
            ret = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
            vs = ret["verts"]
            fs = list({f for v in vs for f in v.link_faces})
            for f in fs:
                f.material_index = m_idx
                f.smooth = False
            apply_cubic_world_uv(bm, fs, uv, scale=2.0)

        local_box((0.0, 0.0, cover_t * 0.5), (w, d, cover_t), cover_mat_idx)
        local_box((0.0, 0.0, h - cover_t * 0.5), (w, d, cover_t), cover_mat_idx)
        local_box((-w * 0.5 + cover_t * 0.5, 0.0, h * 0.5), (cover_t, d, h), cover_mat_idx)
        local_box((0.002, 0.0, h * 0.5), (w - 0.010, d - 0.008, h - 2.0 * cover_t), 2)

    z_table = 0.420
    # Sehpa merkezi (-0.20, 0.15) üzerine hizalı
    add_art_book((-0.33, 0.17), z_table, w=0.33, d=0.25, h=0.032, rot_deg=7.0, cover_mat_idx=0)
    add_art_book((-0.32, 0.16), z_table + 0.032, w=0.27, d=0.20, h=0.026, rot_deg=-6.0, cover_mat_idx=1)

    vase_prof = [
        (0.000, 0.046),
        (0.008, 0.056),
        (0.045, 0.074),
        (0.095, 0.082),
        (0.145, 0.070),
        (0.185, 0.046),
        (0.215, 0.038),
        (0.236, 0.043),
        (0.240, 0.039),
        (0.236, 0.033),
        (0.185, 0.030),
    ]
    add_lathe(bm, uv, vase_prof, center_xy=(-0.025, 0.145), z_offset=z_table, segs=26, mat_idx=3, cap_bot=True, cap_top=False)
    finalize_mesh_obj(bm, "Sehpa_Dekor", col, [mat_book1, mat_book2, mat_pages, mat_vase])

    # -----------------------------------------------------------------------
    # 5) Oda Merkezinde Modern Çift Halkalı Sarkıt Avize: (-0.20, 0.15, 3.20)
    # -----------------------------------------------------------------------
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")

    # Tavan rozeti (Z = 3.16 .. 3.20)
    add_lathe(bm, uv, [(3.165, 0.115), (3.175, 0.120), (3.200, 0.120)], segs=22, mat_idx=0)

    # Üst büyük bronz halka (r = 0.44 m, Z = 2.52 m) + iç opal LED halka
    add_torus_ring(bm, uv, (0.0, 0.0, 2.52), major_r=0.44, minor_rx=0.012, minor_rz=0.016, segs_major=40, segs_minor=10, mat_idx=0)
    add_torus_ring(bm, uv, (0.0, 0.0, 2.505), major_r=0.432, minor_rx=0.007, minor_rz=0.007, segs_major=40, segs_minor=8, mat_idx=1)

    # Alt küçük hafif açılı bronz halka (r = 0.28 m, Z = 2.36 m, 6° modern eğim)
    tilt = (math.radians(6.0), math.radians(-4.0), 0.0)
    add_torus_ring(bm, uv, (0.0, 0.0, 2.36), major_r=0.28, minor_rx=0.011, minor_rz=0.014, segs_major=36, segs_minor=10, mat_idx=0, rot_euler=tilt)
    add_torus_ring(bm, uv, (0.0, 0.0, 2.346), major_r=0.273, minor_rx=0.006, minor_rz=0.006, segs_major=36, segs_minor=8, mat_idx=1, rot_euler=tilt)

    # İnce askı telleri (3 üst halka + 3 alt halka)
    for k in range(3):
        a = math.radians(k * 120.0)
        add_tube_segment(bm, uv, (0.08 * math.cos(a), 0.08 * math.sin(a), 3.17), (0.44 * math.cos(a), 0.44 * math.sin(a), 2.53), 0.0022, 0.0022, segs=6, mat_idx=0)
        b = math.radians(60.0 + k * 120.0)
        add_tube_segment(bm, uv, (0.06 * math.cos(b), 0.06 * math.sin(b), 3.17), (0.28 * math.cos(b), 0.28 * math.sin(b), 2.37), 0.0020, 0.0020, segs=6, mat_idx=0)

    finalize_mesh_obj(bm, "Modern_Avize", col, [mat_bronze, mat_avize_lt], loc=(-0.20, 0.15, 0.00))

    return col


# ---------------------------------------------------------------------------
# 4. Aydınlatma ve Oda İçi Kamera Kurulumu
# ---------------------------------------------------------------------------
def setup_lighting_and_camera(scene):
    """Tam kapalı 360° lüks salon aydınlatması ve duvarların içinde konumlandırılmış kontrol kamerası."""
    col = get_or_create_collection(scene, "Kamera_Isik")

    world = bpy.data.worlds.new("Ekol_Oda_World")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.86, 0.89, 0.93, 1.0)
    bg.inputs["Strength"].default_value = 0.45

    lights_spec = [
        # Sağ panoramik pencereden içeri doğal gün ışığı (pencere içinden yumuşak geçiş)
        ("Pencere_Gun_Isigi",  'AREA',  ( 2.85,  0.00, 1.75), (-0.40,  0.25, 0.45), 340.0, 3.2, (1.00, 0.97, 0.92)),
        # Tavan havuzu merkez dolgu ışığı (tavanın hemen altında, Z = 2.98)
        ("Tavan_Merkez_Isik",  'AREA',  (-0.20,  0.15, 2.96), (-0.20,  0.15, 0.40), 210.0, 3.4, (0.99, 0.97, 0.94)),
        # Ön-sol yumuşak oda içi dolgu (2. kanepe & arka duvar detayları için)
        ("Oda_On_Dolgu",       'AREA',  (-1.90, -2.10, 2.55), ( 0.40,  0.70, 0.55), 115.0, 2.4, (0.98, 0.97, 0.95)),
        # Sol arka köşe lambader sıcak vurgu
        ("Lambader_Sicak",     'POINT', (-2.35,  2.15, 1.56), None,                  42.0, 0.18,(1.00, 0.84, 0.60)),
        # Avize sıcak parıltı vurgusu
        ("Avize_Sicak",        'POINT', (-0.20,  0.15, 2.38), None,                  65.0, 0.35,(1.00, 0.90, 0.74)),
    ]
    for lname, ltype, loc, target, energy, size, color in lights_spec:
        ldata = bpy.data.lights.new(name=lname, type=ltype)
        ldata.energy = energy
        ldata.color = color
        if ltype == 'AREA':
            ldata.size = size
        elif ltype == 'POINT':
            ldata.shadow_soft_size = size
        lobj = bpy.data.objects.new(lname, ldata)
        lobj.location = loc
        if target is not None:
            lobj.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        col.objects.link(lobj)

    # Kontrol Kamerası: kesinlikle oda duvarlarının İÇİNDE (-2.40, -2.35, 2.15)
    # (Duvarlar X = ±3.10, Y = ±2.90, Tavan Z = 3.04..3.20 -> her yüzeyden >55 cm içeride!)
    cdata = bpy.data.cameras.new("Oda_Kontrol_Kamerasi")
    cdata.lens = 22.0   # Geniş iç mimari lens: 2 kanepe + 2 berjer + orta/zigon + avize + ayna + pencere tek karede!
    cdata.clip_start = 0.05
    cobj = bpy.data.objects.new("Oda_Kontrol_Kamerasi", cdata)
    cam_loc = Vector((-2.40, -2.35, 2.15))
    cam_target = Vector((0.22, 0.62, 0.88))
    cobj.location = cam_loc
    cobj.rotation_euler = (cam_target - cam_loc).to_track_quat('-Z', 'Y').to_euler()
    col.objects.link(cobj)
    scene.camera = cobj

    scene.render.engine = 'BLENDER_EEVEE'
    scene.eevee.taa_render_samples = 48
    scene.eevee.use_gtao = True
    scene.eevee.gtao_distance = 0.45
    scene.eevee.use_soft_shadows = True
    scene.eevee.use_ssr = True
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 1000
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'Filmic'
    scene.view_settings.look = 'None'

    return col, cobj


# ---------------------------------------------------------------------------
# Ana Kurulum, Doğrulama Raporu, Kayıt ve Render
# ---------------------------------------------------------------------------
def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(script_dir)
    models_dir = os.path.join(project_root, "models", "ekol")
    out_blend = os.path.join(models_dir, "ekol_oda_sahnesi.blend")
    out_render = os.path.join(project_root, "renders", "ekol_oda_kontrol.png")
    os.makedirs(os.path.dirname(out_render), exist_ok=True)

    scene = clear_scene()

    col_mob, furniture_objs = load_and_place_ekol_furniture(scene, models_dir)
    col_arch = build_architectural_shell(scene)
    col_acc = build_luxury_accessories(scene)
    col_cam, cam_obj = setup_lighting_and_camera(scene)

    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=out_blend)

    if "--skip-render" not in sys.argv:
        scene.render.filepath = out_render
        bpy.ops.render.render(write_still=True)

    tris_mob = count_collection_tris(col_mob)
    tris_arch = count_collection_tris(col_arch)
    tris_acc = count_collection_tris(col_acc)
    tris_total = tris_mob + tris_arch + tris_acc

    print("=== EKOL 360 KAPALI SALON SAHNE RAPORU ===")
    print(f"Sahne Dosyasi       : {out_blend}")
    print(f"Kontrol Gorseli     : {out_render}")
    print(f"Oda Ic Boyutlari    : 6.20 m (X) x 5.80 m (Y) x 3.20 m (Z) [4 Duvar + Tavan Kapali]")
    print(f"Kamera Konumu       : ({cam_obj.location.x:.2f}, {cam_obj.location.y:.2f}, {cam_obj.location.z:.2f}) [Duvarlarin icinde]")
    print(f"Mobilya Ucgenleri   : {tris_mob} (6 parca: 2 kanepe + 2 berjer + orta + zigon)")
    print(f"Mimari Ucgenleri    : {tris_arch}")
    print(f"Aksesuar Ucgenleri  : {tris_acc} (Limit: < 15000)")
    print(f"TOPLAM UCGEN SAYISI : {tris_total}")
    print("--- Mobilya Zemin ve Ortak Materyal Dogrulamasi ---")
    for obj in furniture_objs:
        bx, by, bz = get_world_bbox(obj)
        mats = [s.material.name for s in obj.material_slots if s.material]
        print(f"  {obj.name:18s} | Loc: ({obj.location.x:+.2f}, {obj.location.y:+.2f}, {obj.location.z:+.4f}) "
              f"| RotZ: {math.degrees(obj.rotation_euler.z):+6.1f} deg | Z_min: {bz[0]:.4f} m | Mats: {mats}")
    print("==========================================")


if __name__ == "__main__":
    main()
