"""
Ekol Yemek Odası — Tam Kapalı 360° Lüks Yemek Odası Sahnesi (Blender 3.6)

Oturma odasındaki "Modern-Klasik Sessiz Lüks (Quiet Luxury)" mimari diliyle birebir uyumlu:
- Mobilyalar (bounding box hesabıyla çarpışmasız, Z = 0.000, ortak materyal slotlarıyla):
  * Ekol_Yemek_Masasi         : ( 0.00, -0.15, 0.00), RotZ =   0°
  * Ekol_Yemek_Sandalyesi_1..6: 2 arka uzun kenar, 2 ön uzun kenar, 2 baş (aynı mesh & materyal slotları!)
  * Ekol_Konsol_ve_Ayna       : ( 0.00,  2.30, 0.00), RotZ =   0° (ayna arka duvara Y = 2.62 hizalı!)
- Tam Kapalı 5.80 m x 5.30 m x 3.20 m Mimari Oda Kabuğu (4 Duvar + Gizli Işıklı Tavan):
  * Halı      (3.60 m x 2.60 m) : Masa ve 6 sandalyenin tamamını altına alır
  * Arka Duvar (Y = +2.65)      : Boiserie çıtalar + süpürgelik
  * Sol Duvar  (X = -2.90)      : Uyumlu boiserie çıtalar + sol arka köşede büyük salon ağacı
  * Sağ Duvar  (X = +2.90)      : Boydan boya antrasit/bronz doğramalı pencere + keten tül perde
  * Ön Duvar   (Y = -2.65)      : Uyumlu boiserie çıtalar + 2 modern duvar apliği
  * Tavan      (Z = +3.20)      : Gizli ışık bantlı (cove) alçıpan tavan + yemek masası lineer sarkıt avize
- Minimal Lüks Aksesuarlar:
  * Yemek masası ortasında geniş taş/seramik kase + 2 ince bronz şamdan
  * Konsol üstünde bir uçta mat seramik vazolar, diğer uçta 2 adet art-book

Çıktılar:
- models/ekol/ekol_yemek_odasi_sahnesi.blend
- renders/ekol_yemek_odasi_kontrol.png
"""

import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler


# ---------------------------------------------------------------------------
# Sahne ve Geometri Yardımcıları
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
    """Dokusuz, temiz Principled BSDF materyali (Blender 3.6 uyumlu)."""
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
    """Merkez ve (sx, sy, sz) boyutlu temiz kutu (bevel sonrası tüm yüzler kesin mat_idx alır!)."""
    prev_faces = set(bm.faces)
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
    bm.faces.ensure_lookup_table()
    faces = [f for f in bm.faces if f not in prev_faces]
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
    if axis.length < 1e-6:
        return []
    z_dir = axis.normalized()
    up = Vector((0.0, 0.0, 1.0)) if abs(z_dir.z) < 0.95 else Vector((1.0, 0.0, 0.0))
    x_dir = up.cross(z_dir).normalized()
    y_dir = z_dir.cross(x_dir).normalized()

    ring0, ring1 = [], []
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


def add_sphere(bm, uv_layer, center, radius, segs=18, rings_n=12, mat_idx=0):
    """Pürüzsüz cam/bronz küre ekler (avize küreleri vb.)."""
    prev_faces = set(bm.faces)
    mat = Matrix.Translation(center)
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings_n, radius=radius, matrix=mat)
    bm.faces.ensure_lookup_table()
    faces = [f for f in bm.faces if f not in prev_faces]
    bm.normal_update()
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


def normalize_mesh_pivot_bottom_center(obj):
    """Obje rotasyon/ölçeğini uygular ve pivotunu tam alt-orta (0, 0, 0)'a kilitler."""
    mesh = obj.data
    mat_rs = obj.matrix_world.to_3x3().to_4x4()
    if mat_rs != Matrix.Identity(4):
        mesh.transform(mat_rs)
        obj.rotation_euler = Euler((0.0, 0.0, 0.0), 'XYZ')
        obj.scale = Vector((1.0, 1.0, 1.0))

    coords = [v.co for v in mesh.vertices]
    cx = 0.5 * (min(c.x for c in coords) + max(c.x for c in coords))
    cy = 0.5 * (min(c.y for c in coords) + max(c.y for c in coords))
    min_z = min(c.z for c in coords)
    if abs(cx) > 1e-5 or abs(cy) > 1e-5 or abs(min_z) > 1e-5:
        mesh.transform(Matrix.Translation((-cx, -cy, -min_z)))
    obj.location = Vector((0.0, 0.0, 0.0))
    mesh.update()


def count_collection_tris(col):
    total = 0
    for obj in col.all_objects:
        if obj.type == 'MESH' and obj.data:
            obj.data.calc_loop_triangles()
            total += len(obj.data.loop_triangles)
    return total


# ---------------------------------------------------------------------------
# 1 & 2. Ekol Yemek Odası Mobilyalarını Yükle, Ortak Slotlara Bağla ve
#        Bounding Box Hesabıyla Çarpışmasız Yerleştir
# ---------------------------------------------------------------------------
def load_and_place_dining_furniture(scene, yemek_models_dir):
    """
    - Ekol_Yemek_Masasi: (0.00, -0.15, 0.00), RotZ = 0°
    - 6 Adet Ekol_Yemek_Sandalyesi: bounding box ile hesaplanmış doğal 11 cm içeri çekili düzen
      * Arka uzun kenar (2): X = ±0.52, RotZ = 0° (öne / masaya bakar)
      * Ön uzun kenar   (2): X = ±0.52, RotZ = 180° (arkaya / masaya bakar)
      * Sol & Sağ baş   (2): Y = -0.15, RotZ = +90° (sol -> +X) ve -90° (sağ -> -X)
    - Ekol_Konsol_ve_Ayna: (0.00, 2.30, 0.00), RotZ = 0°; ayna arka duvara (Y = 2.62) hizalı!
    """
    col = get_or_create_collection(scene, "Ekol_Yemek_Mobilyalar")

    def append_objects(fname, names):
        fpath = os.path.join(yemek_models_dir, fname)
        if not os.path.exists(fpath):
            raise FileNotFoundError(f"Mobilya dosyasi bulunamadi: {fpath}")
        with bpy.data.libraries.load(fpath, link=False) as (data_from, data_to):
            data_to.objects = [n for n in names if n in data_from.objects]
        out = {}
        for n in names:
            obj = bpy.data.objects.get(n)
            if obj is None:
                raise RuntimeError(f"{fpath} icinde {n} bulunamadi!")
            out[n] = obj
        return out

    # Kaynak modelleri sahneye al
    masa = append_objects("ekol_yemek_masa.blend", ["Ekol_Yemek_Masasi"])["Ekol_Yemek_Masasi"]
    sandalye_base = append_objects("ekol_yemek_sandalye.blend", ["Ekol_Yemek_Sandalyesi"])["Ekol_Yemek_Sandalyesi"]
    konsol_dict = append_objects("ekol_konsol.blend", ["Ekol_Konsol", "Ekol_Konsol_Aynasi"])
    konsol = konsol_dict["Ekol_Konsol"]
    ayna = konsol_dict["Ekol_Konsol_Aynasi"]

    # Her mobilyanın pivotunu alt-orta (0, 0, 0)'a kilitle (Scale=1, Rot=0)
    normalize_mesh_pivot_bottom_center(masa)
    normalize_mesh_pivot_bottom_center(sandalye_base)
    normalize_mesh_pivot_bottom_center(konsol)
    # Aynanın sadece rotasyon/ölçeğini temizle (duvar asma yüksekliği korunacak)
    ayna.rotation_euler = Euler((0.0, 0.0, 0.0), 'XYZ')
    ayna.scale = Vector((1.0, 1.0, 1.0))

    # --- Ortak Materyal Slotlarını Tekilleştir & Canlı Renk Değişimi İçin Standardize Et ---
    # Kumas_Ana      : Tüm 6 sandalyenin döşeme kumaşı (canlı renk değişimi!)
    # Ayak_Materyal  : Tüm 6 sandalyenin ceviz ahşap ayak & şasisi
    # Ahsap_Baza     : Masa & konsol + ayna saten bronz ayak/çerçeve/madalyon aksamı
    # Yemek_Lake_Krem: Masa & konsol krem lake gövde/kanatlar
    # Yemek_Ust_Bronz: Masa orta füme-bronz şerit & konsol füme-bronz üst tabla
    # Yemek_Ayna_Cam : Füme ayna camı
    # Yemek_Led_Isik : Ayna madalyonu arkası sıcak LED halka
    slot_remap = {
        "Yemek_Sandalye_Kumas": "Kumas_Ana",
        "Yemek_Sandalye_Ahsap": "Ayak_Materyal",
        "Yemek_Metal_Bronz":    "Ahsap_Baza",
        "Yemek_Lake_Krem":      "Yemek_Lake_Krem",
        "Yemek_Ust_Bronz":      "Yemek_Ust_Bronz",
        "Yemek_Ayna_Cam":       "Yemek_Ayna_Cam",
        "Yemek_Led_Isik":       "Yemek_Led_Isik",
    }

    canonical_mats = {}
    for mat in list(bpy.data.materials):
        base = mat.name.split(".")[0]
        target_name = slot_remap.get(base)
        if target_name and target_name not in canonical_mats:
            mat.name = target_name
            canonical_mats[target_name] = mat

    for obj in (masa, sandalye_base, konsol, ayna):
        for idx, slot in enumerate(obj.material_slots):
            if slot.material:
                base = slot.material.name.split(".")[0]
                target_name = slot_remap.get(base, base)
                if target_name in canonical_mats:
                    obj.data.materials[idx] = canonical_mats[target_name]

    for mat in list(bpy.data.materials):
        if mat.users == 0:
            bpy.data.materials.remove(mat)

    # --- Gerçek Bounding Box Ölçümlerini Oku (Sıfır Tahmin!) ---
    masa_bx, masa_by, masa_bz = get_world_bbox(masa)
    masa_w = masa_bx[1] - masa_bx[0]
    masa_d = masa_by[1] - masa_by[0]
    masa_h = masa_bz[1] - masa_bz[0]

    chair_bx, chair_by, chair_bz = get_world_bbox(sandalye_base)
    chair_w = chair_bx[1] - chair_bx[0]
    chair_d = chair_by[1] - chair_by[0]
    chair_half_d = chair_d * 0.5

    konsol_bx, konsol_by, konsol_bz = get_world_bbox(konsol)
    konsol_d = konsol_by[1] - konsol_by[0]
    konsol_h = konsol_bz[1] - konsol_bz[0]

    # 1) Ekol Yemek Masası -> (0.00, -0.15, 0.00), RotZ = 0°
    table_cx = 0.00
    table_cy = -0.15
    col.objects.link(masa)
    masa.location = Vector((table_cx, table_cy, 0.00))
    masa.rotation_euler = Euler((0.0, 0.0, 0.0), 'XYZ')

    table_x_min = table_cx - masa_w * 0.5
    table_x_max = table_cx + masa_w * 0.5
    table_y_min = table_cy - masa_d * 0.5
    table_y_max = table_cy + masa_d * 0.5

    # 2) 6 Adet Ekol Yemek Sandalyesi (Aynı Mesh Data + Aynı Kumas_Ana & Ayak_Materyal Slotları!)
    # Ön kenarları masa kenarının 0.11 m altında (doğal yemek düzeni, sıfır ayak çarpışması!)
    tuck = 0.110
    y_back_row  = table_y_max + chair_half_d - tuck
    y_front_row = table_y_min - chair_half_d + tuck
    x_left_head = table_x_min - chair_half_d + tuck
    x_right_head = table_x_max + chair_half_d - tuck

    # Sandalye local ön yüzü -Y'dir:
    # - Arka sıra (Y > masa): -Y'ye (masaya) bakmalı -> RotZ = 0°
    # - Ön sıra   (Y < masa): +Y'ye (masaya) bakmalı -> RotZ = 180°
    # - Sol baş   (X < masa): +X'e  (masaya) bakmalı -> RotZ = +90°
    # - Sağ baş   (X > masa): -X'e  (masaya) bakmalı -> RotZ = -90°
    chair_specs = [
        ("Ekol_Yemek_Sandalyesi_1", (-0.52, y_back_row,  0.00),    0.0),
        ("Ekol_Yemek_Sandalyesi_2", ( 0.52, y_back_row,  0.00),    0.0),
        ("Ekol_Yemek_Sandalyesi_3", (-0.52, y_front_row, 0.00),  180.0),
        ("Ekol_Yemek_Sandalyesi_4", ( 0.52, y_front_row, 0.00),  180.0),
        ("Ekol_Yemek_Sandalyesi_5", (x_left_head,  table_cy, 0.00),   90.0),
        ("Ekol_Yemek_Sandalyesi_6", (x_right_head, table_cy, 0.00),  -90.0),
    ]

    sandalye_base.name = chair_specs[0][0]
    chairs = [sandalye_base]
    for cname, _, _ in chair_specs[1:]:
        c_copy = bpy.data.objects.new(cname, sandalye_base.data)
        chairs.append(c_copy)

    for c_obj, (_, loc, rot_deg) in zip(chairs, chair_specs):
        if c_obj.name not in col.objects:
            col.objects.link(c_obj)
        c_obj.location = Vector(loc)
        c_obj.rotation_euler = Euler((0.0, 0.0, math.radians(rot_deg)), 'XYZ')
        c_obj.scale = Vector((1.0, 1.0, 1.0))

    # 3) Ekol Konsol ve Konsol Aynası -> Ekol_Konsol_ve_Ayna kapsayıcısı (0.00, 2.30, 0.00)
    konsol_root = bpy.data.objects.new("Ekol_Konsol_ve_Ayna", None)
    konsol_root.empty_display_type = 'PLAIN_AXES'
    konsol_root.empty_display_size = 0.25
    konsol_root.location = Vector((0.00, 2.30, 0.00))
    konsol_root.rotation_euler = Euler((0.0, 0.0, 0.0), 'XYZ')
    col.objects.link(konsol_root)

    col.objects.link(konsol)
    konsol.parent = konsol_root
    konsol.location = Vector((0.00, 0.00, 0.00))

    col.objects.link(ayna)
    ayna.parent = konsol_root
    # Arka duvar Y_world = 2.65 -> ayna Y_world = 2.62 (local Y = +0.32),
    # Madalyon sağ-alta taşkın olduğundan X = -0.06 ile görsel ağırlık merkezi konsolun tam ortasına oturur!
    ayna.location = Vector((-0.06, 2.62 - 2.30, 1.52))

    # Z = 0.000 zemin temas doğrulaması
    bpy.context.view_layer.update()
    grounded_objs = [masa] + chairs + [konsol]
    for obj in grounded_objs:
        _, _, bz = get_world_bbox(obj)
        if abs(bz[0]) > 1e-4:
            obj.location.z -= bz[0]
            bpy.context.view_layer.update()

    # Koridor ve yüzey verileri (aksesuar yerleşimi ve doğrulama raporu için)
    corridor_y = (2.30 - konsol_d * 0.5) - (y_back_row + chair_half_d)
    meta = {
        "table_center": (table_cx, table_cy),
        "table_top_z": masa_h,
        "table_size": (masa_w, masa_d, masa_h),
        "chair_size": (chair_w, chair_d, chair_bz[1] - chair_bz[0]),
        "konsol_center": (0.00, 2.30),
        "konsol_top_z": konsol_h,
        "corridor_y": corridor_y,
    }
    return col, [masa] + chairs + [konsol, ayna], meta


# ---------------------------------------------------------------------------
# 3. Tam Kapalı Lüks Yemek Odası Mimari Kabuğu (5.80 m x 5.30 m x 3.20 m)
# ---------------------------------------------------------------------------
def build_dining_architectural_shell(scene):
    """
    Oturma odasıyla birebir aynı "Modern-Klasik Sessiz Lüks" mimari kabuk:
    - Geniş taş/parke zemin + 3.60 m x 2.60 m pahlı yemek halısı
    - Arka duvar (Y = +2.65) boiserie çıtalı + süpürgelik
    - Sol duvar  (X = -2.90) boiserie çıtalı + süpürgelik
    - Sağ duvar  (X = +2.90) boydan boya antrasit/bronz doğramalı pencere + keten tül perde
    - Ön duvar   (Y = -2.65) boiserie çıtalı karşı duvar + 2 modern duvar apliği
    - Tavan      (Z = +3.20) gizli ışık bantlı (cove) alçıpan tavan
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
    mat_bronze   = make_flat_material("Aksesuar_Bronz",    (0.240, 0.175, 0.118, 1.0), metallic=0.72, roughness=0.28, specular=0.55)
    mat_sconce   = make_flat_material("Aplik_Cam",         (1.000, 0.940, 0.840, 1.0), metallic=0.0,  roughness=0.35, emission=(1.0, 0.91, 0.76, 1.0), emission_strength=1.8)

    room_h  = 3.20
    x_left  = -2.90
    x_right =  2.90
    y_front = -2.65
    y_back  =  2.65
    room_w  = x_right - x_left   # 5.80 m
    room_d  = y_back - y_front   # 5.30 m

    def add_boiserie_frame_on_y(bm, uv, y_face, inward_sign, x0, x1, z0, z1):
        pw, ph = x1 - x0, z1 - z0
        pcx, pcz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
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
        pw, ph = y1 - y0, z1 - z0
        pcy, pcz = 0.5 * (y0 + y1), 0.5 * (z0 + z1)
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

    # --- A) Geniş Açık Taş/Parke Zemin (Z = 0.000) ---
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    add_box(bm, uv, (0.0, 0.0, -0.05), (room_w + 0.50, room_d + 0.50, 0.10), mat_idx=0)
    finalize_mesh_obj(bm, "Zemin", col, [mat_floor])

    # --- B) Lüks Yemek Halısı: 3.60 m x 2.60 m @ (0.00, -0.15, 0.004) ---
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    add_box(bm, uv, (0.00, -0.15, 0.004), (3.60, 2.60, 0.007), mat_idx=0, bevel=0.003, bevel_segs=2, smooth=True)
    finalize_mesh_obj(bm, "Yemek_Halisi", col, [mat_rug])

    # --- C) Arka Duvar (Y = +2.65, H = 3.20 m) + Boiserie + Süpürgelik ---
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    add_box(bm, uv, (0.0, y_back + 0.09, room_h * 0.5), (room_w + 0.36, 0.18, room_h), mat_idx=0)
    add_box(bm, uv, (0.0, y_back - 0.009, 0.060), (room_w, 0.018, 0.120), mat_idx=0, bevel=0.003, bevel_segs=1, smooth=True)
    # 3 dengeli boiserie panosu: geniş orta pano (X: -1.25 .. +1.25) konsol ve aynayı zarifçe çerçeveler!
    for x0, x1 in [(-2.62, -1.48), (-1.25, 1.25), (1.48, 2.62)]:
        add_boiserie_frame_on_y(bm, uv, y_back, -1.0, x0, x1, 0.28, 2.82)
    finalize_mesh_obj(bm, "Arka_Duvar", col, [mat_wall])

    # --- D) Sol Duvar (X = -2.90, H = 3.20 m) + Uyumlu Boiserie + Süpürgelik ---
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    add_box(bm, uv, (x_left - 0.09, 0.0, room_h * 0.5), (0.18, room_d + 0.36, room_h), mat_idx=0)
    add_box(bm, uv, (x_left + 0.009, 0.0, 0.060), (0.018, room_d, 0.120), mat_idx=0, bevel=0.003, bevel_segs=1, smooth=True)
    for y0, y1 in [(-2.38, -1.08), (-0.85, 0.85), (1.08, 2.38)]:
        add_boiserie_frame_on_x(bm, uv, x_left, +1.0, y0, y1, 0.28, 2.82)
    finalize_mesh_obj(bm, "Sol_Duvar", col, [mat_wall])

    # --- E) Sağ Duvar (X = +2.90): Boydan Boya Antrasit/Bronz Doğramalı Pencere ---
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    win_y0 = -2.38
    win_y1 =  2.38
    win_len = win_y1 - win_y0

    add_box(bm, uv, (x_right + 0.09,  2.52, room_h * 0.5), (0.18, 0.28, room_h), mat_idx=0)
    add_box(bm, uv, (x_right + 0.09, -2.52, room_h * 0.5), (0.18, 0.28, room_h), mat_idx=0)
    add_box(bm, uv, (x_right + 0.09,  0.00, 3.12), (0.18, room_d + 0.36, 0.16), mat_idx=0)

    add_box(bm, uv, (x_right + 0.025, 0.0, 0.025), (0.070, win_len, 0.050), mat_idx=1, bevel=0.003, bevel_segs=1, smooth=True)
    add_box(bm, uv, (x_right + 0.025, 0.0, 3.020), (0.070, win_len, 0.055), mat_idx=1, bevel=0.003, bevel_segs=1, smooth=True)
    add_box(bm, uv, (x_right + 0.025, 0.0, 2.500), (0.058, win_len, 0.038), mat_idx=1, bevel=0.003, bevel_segs=1, smooth=True)
    for my in (win_y0 + 0.022, -1.18, 0.00, 1.18, win_y1 - 0.022):
        add_box(bm, uv, (x_right + 0.025, my, 1.52), (0.064, 0.044, 3.00), mat_idx=1, bevel=0.003, bevel_segs=1, smooth=True)

    add_box(bm, uv, (x_right + 0.078, 0.0, 1.52), (0.010, win_len - 0.06, 2.96), mat_idx=2)
    finalize_mesh_obj(bm, "Sag_Pencere_Cephe", col, [mat_wall, mat_mullion, mat_glass])

    # --- F) Keten Tül Perdeler (Sağ Pencere Kenarları, X = +2.76) ---
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")

    def build_drapery_panel(y_start, y_end, x_base, z_bot=0.015, z_top=3.04, ny=34, nz=10, waves=5.5, amp=0.038):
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

    pf1 = build_drapery_panel( 1.56,  2.58, x_base=2.76, waves=5.0, amp=0.038)
    pf2 = build_drapery_panel(-2.58, -1.56, x_base=2.76, waves=5.0, amp=0.038)
    bm.normal_update()
    apply_cubic_world_uv(bm, pf1 + pf2, uv, scale=1.0)
    finalize_mesh_obj(bm, "Tul_Perde", col, [mat_curtain])

    # --- G) Ön Duvar (Y = -2.65): 360° Kapalı Karşı Mimari Duvar + Boiserie + 2 Duvar Apliği ---
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    add_box(bm, uv, (0.0, y_front - 0.09, room_h * 0.5), (room_w + 0.36, 0.18, room_h), mat_idx=0)
    add_box(bm, uv, (0.0, y_front + 0.009, 0.060), (room_w, 0.018, 0.120), mat_idx=0, bevel=0.003, bevel_segs=1, smooth=True)
    for x0, x1 in [(-2.62, -1.48), (-1.25, 1.25), (1.48, 2.62)]:
        add_boiserie_frame_on_y(bm, uv, y_front, +1.0, x0, x1, 0.28, 2.82)

    # 2 Adet Modern Dikey Bronz & Opal Cam Duvar Apliği (orta boiserie panosunun sağ ve sol yanında)
    for sx in (-1.365, 1.365):
        add_box(bm, uv, (sx, y_front + 0.020, 1.58), (0.045, 0.028, 0.16), mat_idx=1, bevel=0.005, bevel_segs=2, smooth=True)
        add_lathe(bm, uv, [(1.36, 0.016), (1.37, 0.018), (1.79, 0.018), (1.80, 0.016)], center_xy=(sx, y_front + 0.052), segs=16, mat_idx=2)

    finalize_mesh_obj(bm, "On_Duvar", col, [mat_wall, mat_bronze, mat_sconce])

    # --- H) Tam Kapalı Gizli Işık Bantlı (Cove) Alçıpan Tavan (Z = 3.20 m) ---
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    add_box(bm, uv, (0.0, 0.0, room_h + 0.07), (room_w + 0.40, room_d + 0.40, 0.14), mat_idx=0)

    soffit_w = 0.40
    soffit_h = 0.16
    sz_c = room_h - soffit_h * 0.5
    add_box(bm, uv, (0.0, y_back  - soffit_w * 0.5, sz_c), (room_w, soffit_w, soffit_h), mat_idx=0, bevel=0.004, bevel_segs=1, smooth=True)
    add_box(bm, uv, (0.0, y_front + soffit_w * 0.5, sz_c), (room_w, soffit_w, soffit_h), mat_idx=0, bevel=0.004, bevel_segs=1, smooth=True)
    add_box(bm, uv, (x_left  + soffit_w * 0.5, 0.0, sz_c), (soffit_w, room_d - 2 * soffit_w, soffit_h), mat_idx=0, bevel=0.004, bevel_segs=1, smooth=True)
    add_box(bm, uv, (x_right - soffit_w * 0.5, 0.0, sz_c), (soffit_w, room_d - 2 * soffit_w, soffit_h), mat_idx=0, bevel=0.004, bevel_segs=1, smooth=True)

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
# 4. Minimal Lüks Yemek Odası Aksesuarları (< 15.000 Üçgen)
# ---------------------------------------------------------------------------
def build_dining_accessories(scene, meta):
    """
    1) Lineer Modern Yemek Masası Sarkıt Avizesi: (0.00, -0.15, Z = 2.05 .. 3.20 m)
    2) Sol Arka Köşede Büyük Taş Saksılı Salon Ağacı: (-2.35, 2.15, 0.00)
    3) Yemek Masası Üstü Dekor: Geniş taş/seramik dekoratif kase + 2 ince uzun şamdan
    4) Konsol Üstü Dekor: Sol uçta mat seramik vazolar, sağ uçta 2 adet art-book tasarım kitabı
    """
    col = get_or_create_collection(scene, "Aksesuarlar")

    mat_bronze   = make_flat_material("Aksesuar_Bronz",     (0.240, 0.175, 0.118, 1.0), metallic=0.72, roughness=0.28, specular=0.55)
    mat_avize_lt = make_flat_material("Avize_Isik_Cam",     (1.000, 0.950, 0.865, 1.0), metallic=0.00, roughness=0.22, emission=(1.0, 0.93, 0.81, 1.0), emission_strength=2.6)
    mat_pot      = make_flat_material("Saksi_Tas",          (0.765, 0.742, 0.702, 1.0), metallic=0.00, roughness=0.86, specular=0.18)
    mat_soil     = make_flat_material("Toprak_Materyal",    (0.145, 0.110, 0.082, 1.0), metallic=0.00, roughness=0.96, specular=0.05)
    mat_bark     = make_flat_material("Bitki_Govde",        (0.220, 0.165, 0.118, 1.0), metallic=0.00, roughness=0.88, specular=0.12)
    mat_leaf     = make_flat_material("Bitki_Yaprak",       (0.215, 0.295, 0.175, 1.0), metallic=0.00, roughness=0.62, specular=0.28)
    mat_stone    = make_flat_material("Seramik_Kase",       (0.825, 0.795, 0.748, 1.0), metallic=0.00, roughness=0.70, specular=0.28)
    mat_candle   = make_flat_material("Mum_Krem",           (0.925, 0.900, 0.845, 1.0), metallic=0.00, roughness=0.48, specular=0.35)
    mat_vase     = make_flat_material("Seramik_Vazo",       (0.840, 0.812, 0.765, 1.0), metallic=0.00, roughness=0.64, specular=0.32)
    mat_vase2    = make_flat_material("Seramik_Vazo_Koyu",  (0.460, 0.420, 0.375, 1.0), metallic=0.00, roughness=0.72, specular=0.26)
    mat_book1    = make_flat_material("Kitap_Kapak_Krem",   (0.765, 0.725, 0.665, 1.0), metallic=0.00, roughness=0.82, specular=0.18)
    mat_book2    = make_flat_material("Kitap_Kapak_Koyu",   (0.205, 0.192, 0.180, 1.0), metallic=0.00, roughness=0.78, specular=0.20)
    mat_pages    = make_flat_material("Kitap_Sayfa",        (0.915, 0.898, 0.862, 1.0), metallic=0.00, roughness=0.90, specular=0.10)

    tcx, tcy = meta["table_center"]
    z_table = meta["table_top_z"]
    kcx, kcy = meta["konsol_center"]
    z_konsol = meta["konsol_top_z"]

    # -----------------------------------------------------------------------
    # 1) Lineer Modern Yemek Masası Sarkıt Avizesi (0.00, -0.15, Z = 2.05 m)
    # -----------------------------------------------------------------------
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")

    # Lineer tavan rozeti (Z = 3.165 .. 3.200)
    add_box(bm, uv, (0.0, 0.0, 3.182), (0.96, 0.085, 0.036), mat_idx=0, bevel=0.006, bevel_segs=2, smooth=True)

    # 2 adet ince saten bronz askı çubuğu (Z = 2.13 .. 3.17)
    for sx in (-0.38, 0.38):
        add_tube_segment(bm, uv, (sx, 0.0, 2.12), (sx, 0.0, 3.17), 0.004, 0.004, segs=8, mat_idx=0)

    # Ana yatay heykelsi saten bronz bar (1.36 m uzunluk, Z = 2.115 m)
    add_box(bm, uv, (0.0, 0.0, 2.115), (1.36, 0.032, 0.028), mat_idx=0, bevel=0.008, bevel_segs=2, smooth=True)
    # Altına gizli sıcak LED difüzör çizgisi (Z = 2.098)
    add_box(bm, uv, (0.0, 0.0, 2.098), (1.26, 0.018, 0.010), mat_idx=1, bevel=0.002, bevel_segs=1, smooth=True)

    # 4 adet zarif opal cam küre (alternatif ön-arka asimetrik zarif denge, alt uç Z ~ 2.05 m!)
    globe_specs = [
        (-0.56,  0.048, 2.120, 0.056),
        (-0.19, -0.048, 2.110, 0.062),
        ( 0.19,  0.048, 2.110, 0.062),
        ( 0.56, -0.048, 2.120, 0.056),
    ]
    for gx, gy, gz, gr in globe_specs:
        # Bar -> küre bağlantı bronz kolu
        add_tube_segment(bm, uv, (gx, 0.0, 2.115), (gx, gy * 0.85, gz), 0.006, 0.006, segs=8, mat_idx=0)
        # Bronz duy bileziği
        add_lathe(bm, uv, [(gz - gr * 0.15, 0.014), (gz + gr * 0.15, 0.014)], center_xy=(gx, gy * 0.55), segs=12, mat_idx=0)
        # Parlayan opal cam küre (alt nokta ~ 2.05 m!)
        add_sphere(bm, uv, (gx, gy, gz), radius=gr, segs=18, rings_n=12, mat_idx=1)

    finalize_mesh_obj(bm, "Yemek_Avizesi", col, [mat_bronze, mat_avize_lt], loc=(tcx, tcy, 0.00))

    # -----------------------------------------------------------------------
    # 2) Sol Arka Köşe Büyük Taş Saksılı Salon Ağacı: (-2.35, 2.15, 0.00)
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
        v0 = bm.verts.new(p0)
        vl = bm.verts.new(p_mid + side * (width * 0.5))
        vr = bm.verts.new(p_mid - side * (width * 0.5))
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
    finalize_mesh_obj(bm, "Salon_Bitkisi", col, [mat_pot, mat_soil, mat_bark, mat_leaf], loc=(-2.35, 2.15, 0.00))

    # -----------------------------------------------------------------------
    # 3) Yemek Masası Üstü Dekor: Geniş Taş/Seramik Kase + 2 Uzun İnce Şamdan
    # -----------------------------------------------------------------------
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")

    # Geniş ayaklı taş/seramik kase (masa ortasının hafif solunda, füme şerit üzerinde zarif odak)
    bowl_prof = [
        (0.000, 0.072),
        (0.008, 0.076),
        (0.036, 0.068),
        (0.044, 0.095),
        (0.065, 0.145),
        (0.096, 0.172),
        (0.114, 0.175),
        (0.118, 0.168),
        (0.112, 0.160),
        (0.072, 0.132),
        (0.048, 0.075),
        (0.044, 0.015),
    ]
    add_lathe(bm, uv, bowl_prof, center_xy=(tcx - 0.04, tcy + 0.01), z_offset=z_table, segs=32, mat_idx=0, cap_bot=True, cap_top=True)

    # 2 Adet Uzun İnce Saten Bronz Şamdan + Krem İnce Mum (kademeli yükseklikler)
    def add_candlestick(cx, cy, stem_h, candle_h):
        holder_prof = [
            (0.000, 0.038),
            (0.006, 0.040),
            (0.014, 0.018),
            (0.026, 0.007),
            (stem_h - 0.028, 0.006),
            (stem_h - 0.018, 0.018),
            (stem_h,         0.019),
            (stem_h + 0.004, 0.015),
            (stem_h - 0.014, 0.013),
        ]
        add_lathe(bm, uv, holder_prof, center_xy=(cx, cy), z_offset=z_table, segs=20, mat_idx=1, cap_bot=True, cap_top=False)
        candle_prof = [
            (stem_h - 0.010, 0.0105),
            (stem_h + candle_h - 0.008, 0.0095),
            (stem_h + candle_h,         0.0055),
        ]
        add_lathe(bm, uv, candle_prof, center_xy=(cx, cy), z_offset=z_table, segs=16, mat_idx=2, cap_bot=True, cap_top=True)

    add_candlestick(tcx + 0.24, tcy - 0.05, stem_h=0.22, candle_h=0.14)
    add_candlestick(tcx + 0.34, tcy + 0.05, stem_h=0.16, candle_h=0.12)

    finalize_mesh_obj(bm, "Masa_Dekor", col, [mat_stone, mat_bronze, mat_candle])

    # -----------------------------------------------------------------------
    # 4) Konsol Üstü Dekor: Bir Uçta Mat Seramik Vazolar, Diğer Uçta 2 Art-Book
    # -----------------------------------------------------------------------
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")

    # Sol uç: Uzun mat krem seramik vazo + yanında daha alçak koyu seramik eşlikçi vazo
    vase_tall = [
        (0.000, 0.050),
        (0.010, 0.062),
        (0.060, 0.086),
        (0.130, 0.094),
        (0.195, 0.072),
        (0.245, 0.044),
        (0.285, 0.040),
        (0.305, 0.046),
        (0.310, 0.041),
        (0.305, 0.035),
        (0.240, 0.032),
    ]
    add_lathe(bm, uv, vase_tall, center_xy=(kcx - 0.70, kcy - 0.02), z_offset=z_konsol, segs=26, mat_idx=0, cap_bot=True, cap_top=False)

    vase_short = [
        (0.000, 0.042),
        (0.012, 0.056),
        (0.055, 0.072),
        (0.110, 0.068),
        (0.148, 0.042),
        (0.172, 0.036),
        (0.178, 0.039),
        (0.174, 0.031),
        (0.130, 0.028),
    ]
    add_lathe(bm, uv, vase_short, center_xy=(kcx - 0.52, kcy + 0.04), z_offset=z_konsol, segs=24, mat_idx=1, cap_bot=True, cap_top=False)

    # Sağ uç: Üst üste 2 büyük boy art-book tasarım kitabı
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
        local_box((0.002, 0.0, h * 0.5), (w - 0.010, d - 0.008, h - 2.0 * cover_t), 4)

    add_art_book((kcx + 0.65, kcy - 0.01), z_konsol, w=0.33, d=0.25, h=0.032, rot_deg=-6.0, cover_mat_idx=2)
    add_art_book((kcx + 0.64, kcy - 0.02), z_konsol + 0.032, w=0.27, d=0.20, h=0.026, rot_deg=7.0, cover_mat_idx=3)

    finalize_mesh_obj(bm, "Konsol_Dekor", col, [mat_vase, mat_vase2, mat_book1, mat_book2, mat_pages])

    return col


# ---------------------------------------------------------------------------
# 5. Aydınlatma ve Oda İçi Kontrol Kamerası
# ---------------------------------------------------------------------------
def setup_lighting_and_camera(scene):
    """360° tam kapalı yemek odası sıcak-doğal aydınlatması ve oda içi kontrol kamerası."""
    col = get_or_create_collection(scene, "Kamera_Isik")

    world = bpy.data.worlds.new("Ekol_Yemek_World")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.86, 0.89, 0.93, 1.0)
    bg.inputs["Strength"].default_value = 0.28

    lights_spec = [
        # Sağ panoramik pencereden içeri doğal gün ışığı (dengeli, kontrastı bozmayan şiddet)
        ("Pencere_Gun_Isigi",  'AREA',  ( 2.65,  0.00, 1.75), (-0.30,  0.10, 0.65), 195.0, 2.8, (1.00, 0.97, 0.92)),
        # Tavan havuzu merkez dolgu ışığı
        ("Tavan_Merkez_Isik",  'AREA',  ( 0.00,  0.15, 2.96), ( 0.00,  0.15, 0.60), 115.0, 3.0, (0.99, 0.97, 0.94)),
        # Ön-sol oda içi yumuşak dolgu (sandalyeler + konsol detayları)
        ("Oda_On_Dolgu",       'AREA',  (-1.80, -1.95, 2.48), ( 0.25,  0.75, 0.85),  62.0, 2.2, (0.98, 0.97, 0.95)),
        # Yemek masası avize sıcak vurgusu
        ("Avize_Sicak_Isik",   'POINT', ( 0.00, -0.15, 2.02), None,                  58.0, 0.28,(1.00, 0.88, 0.68)),
        # Konsol aynası madalyon arkası sıcak LED duvar halosu
        ("Ayna_Halo_Isik",     'POINT', ( 0.22,  2.59, 1.24), None,                  36.0, 0.14,(1.00, 0.85, 0.60)),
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

    # Kontrol Kamerası: kesinlikle oda duvarlarının İÇİNDE (-2.30, -2.18, 2.15)
    # (Duvarlar X = ±2.90, Y = ±2.65, Tavan Z = 3.04..3.20 -> her yüzeyden >= 47 cm içeride!)
    cdata = bpy.data.cameras.new("Yemek_Odasi_Kontrol_Kamerasi")
    cdata.lens = 20.5   # Geniş iç mimari lens: masa + 6 sandalye + konsol + ayna + avize + sol köşe ağacı + pencere tek karede!
    cdata.clip_start = 0.05
    cobj = bpy.data.objects.new("Yemek_Odasi_Kontrol_Kamerasi", cdata)
    cam_loc = Vector((-2.30, -2.18, 2.15))
    cam_target = Vector((0.02, 0.56, 0.92))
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
    scene.eevee.use_bloom = True
    scene.eevee.bloom_intensity = 0.05
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 1000
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'Filmic'
    scene.view_settings.look = 'Medium Contrast'

    return col, cobj


# ---------------------------------------------------------------------------
# Ana Kurulum, Doğrulama Raporu, Kayıt ve Kontrol Render'ı
# ---------------------------------------------------------------------------
def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(script_dir)
    yemek_models_dir = os.path.join(project_root, "models", "ekol_yemek")
    out_blend = os.path.join(project_root, "models", "ekol", "ekol_yemek_odasi_sahnesi.blend")
    out_render = os.path.join(project_root, "renders", "ekol_yemek_odasi_kontrol.png")
    os.makedirs(os.path.dirname(out_blend), exist_ok=True)
    os.makedirs(os.path.dirname(out_render), exist_ok=True)

    scene = clear_scene()

    col_mob, furniture_objs, meta = load_and_place_dining_furniture(scene, yemek_models_dir)
    col_arch = build_dining_architectural_shell(scene)
    col_acc = build_dining_accessories(scene, meta)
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

    print("=== EKOL 360 KAPALI YEMEK ODASI SAHNE RAPORU ===")
    print(f"Sahne Dosyasi       : {out_blend}")
    print(f"Kontrol Gorseli     : {out_render}")
    print(f"Oda Ic Boyutlari    : 5.80 m (X) x 5.30 m (Y) x 3.20 m (Z) [4 Duvar + Tavan Kapali]")
    print(f"Kamera Konumu       : ({cam_obj.location.x:.2f}, {cam_obj.location.y:.2f}, {cam_obj.location.z:.2f}) [Duvarlarin icinde]")
    print(f"Servis Koridoru     : {meta['corridor_y']:.2f} m (Arka sandalye <-> Konsol on kenari, Hedef: >= 1.10 m)")
    print(f"Mobilya Ucgenleri   : {tris_mob} (1 masa + 6 sandalye + konsol + ayna)")
    print(f"Mimari Ucgenleri    : {tris_arch}")
    print(f"Aksesuar Ucgenleri  : {tris_acc} (Limit: < 15000)")
    print(f"TOPLAM UCGEN SAYISI : {tris_total}")
    print("--- Mobilya Zemin ve Ortak Materyal Dogrulamasi ---")
    for obj in furniture_objs:
        bx, by, bz = get_world_bbox(obj)
        mats = [s.material.name for s in obj.material_slots if s.material]
        wloc = obj.matrix_world.translation
        wrot = math.degrees(obj.matrix_world.to_euler().z)
        print(f"  {obj.name:24s} | Loc: ({wloc.x:+.2f}, {wloc.y:+.2f}, {wloc.z:+.4f}) "
              f"| RotZ: {wrot:+6.1f} deg | Z_min: {bz[0]:.4f} m | Mats: {mats}")
    print("================================================")


if __name__ == "__main__":
    main()
