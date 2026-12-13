#!/usr/bin/env python3
"""
İnci Home — Ekol Oturma & Yemek Odası Lüks Katalog Mimarisi Yükseltme Betiği (Blender 4.0)

Yapılanlar (her iki yapilacak/*.blend sahnesi için):
1. Arka Duvar Giydirmesi:
   - Ortada Bookmatch damarlı beyaz/bej mermer panel (arch_marble_bookmatch_*.jpg)
   - Yanlarda akustik koyu keçe üstü 3D dikey ceviz ahşap çıtalı paneller (Walnut Slat Wall)
   - Birleşimlerde ince parlak fırçalanmış pirinç (Brushed Brass) şeritler & ceviz süpürgelik
2. Zemin & Halı:
   - Koyu ceviz lamine parke (Roughness ~0.28, damar ve derz normal/roughness varyasyonu)
   - Kenar bordürlü, açık krem-bej klasik motifli dokuma salon/yemek halısı
3. Pencere, Perde & Bahçe Manzarası:
   - Antrasit siyah alüminyum pencere doğramaları
   - İki yana dökümlü keten fon perdeler + ışık geçiren tül perde
   - Pencere dışında ışık geçiren gün ışıklı yeşil villa bahçesi arka plan düzlemi
4. Sıcak-Soğuk Işık Kontrastı & Kristal Aplikler:
   - Mermer panelin iki yanına 2700K sıcak altın ışıklı kristal duvar aplikleri
   - Pencereden soğuk-nötr gün ışığı (5800K) + iç mekânda 2700K sıcak aplik/avize/lambader kontrastı
5. Kumaş, Ahşap & Bronz Shader Kalitesi:
   - Bukle/tüvit kumaşta artırılmış Normal + mikro Bump + Sheen Weight (0.85)
   - Sehpa tablaları, ahşap ayaklar ve bronz şeritlerde gerçekçi Roughness varyasyonu & clearcoat
6. Lüks Dekoratif Aksesuarlar:
   - Orta sehpa, yan/köşe sehpalar ve konsol üzerine sert kapaklı mimari kitaplar,
     metalik/seramik vazolar ve bronz dekoratif heykelsi objeler
7. Göreli (Relative //textures/ekol/) Doku Paketlemesi (Unpacked, <100 MB GitHub uyumlu)
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
YAPILACAK_DIR = os.path.join(REPO_ROOT, "yapilacak")
TEX_DIR = os.path.join(YAPILACAK_DIR, "textures", "ekol")


# ---------------------------------------------------------------------------
# Doku & Materyal Yardımcıları (Göreli Yol: //textures/ekol/)
# ---------------------------------------------------------------------------
def load_rel_image(filename: str, colorspace: str = "sRGB"):
    abs_path = os.path.join(TEX_DIR, filename)
    if not os.path.exists(abs_path):
        raise FileNotFoundError(f"Doku bulunamadi: {abs_path}")
    rel_path = f"//textures/ekol/{filename}"

    for img in bpy.data.images:
        if img.name == filename or os.path.basename(img.filepath) == filename:
            img.filepath = rel_path
            img.colorspace_settings.name = colorspace
            if img.packed_file is not None:
                img.unpack(method='USE_ORIGINAL')
            img.reload()
            return img

    img = bpy.data.images.load(abs_path, check_existing=False)
    img.name = filename
    img.filepath = rel_path
    img.colorspace_settings.name = colorspace
    return img


def get_or_new_mat(name: str):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.node_tree.nodes.clear()
    return mat


def set_bsdf_input(bsdf, names, value):
    if isinstance(names, str):
        names = (names,)
    for n in names:
        if n in bsdf.inputs:
            bsdf.inputs[n].default_value = value
            return


def make_pbr_image_material(
    name: str,
    albedo_file: str,
    normal_file: str = None,
    rough_file: str = None,
    uv_scale=(1.0, 1.0, 1.0),
    normal_strength: float = 1.0,
    rough_remap=None,  # (out_min, out_max)
    bump_from_rough: float = 0.0,
    bump_dist: float = 0.002,
    metallic: float = 0.0,
    sheen_weight: float = 0.0,
    sheen_rough: float = 0.5,
    sheen_tint=(1.0, 0.98, 0.95, 1.0),
    coat_weight: float = 0.0,
    coat_rough: float = 0.15,
    spec_level: float = 0.45,
):
    mat = get_or_new_mat(name)
    nt = mat.node_tree
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (700, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (320, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    set_bsdf_input(bsdf, "Metallic", metallic)
    set_bsdf_input(bsdf, ("Specular IOR Level", "Specular"), spec_level)
    set_bsdf_input(bsdf, ("Sheen Weight", "Sheen"), sheen_weight)
    set_bsdf_input(bsdf, "Sheen Roughness", sheen_rough)
    if "Sheen Tint" in bsdf.inputs:
        inp = bsdf.inputs["Sheen Tint"]
        if len(inp.default_value) == 4:
            inp.default_value = sheen_tint
        else:
            inp.default_value = 0.4
    set_bsdf_input(bsdf, ("Coat Weight", "Clearcoat"), coat_weight)
    set_bsdf_input(bsdf, ("Coat Roughness", "Clearcoat Roughness"), coat_rough)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-860, 0)
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.location = (-640, 0)
    mp.inputs["Scale"].default_value = uv_scale
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

    # Albedo
    t_alb = nt.nodes.new("ShaderNodeTexImage")
    t_alb.location = (-320, 280)
    t_alb.image = load_rel_image(albedo_file, "sRGB")
    t_alb.extension = 'REPEAT'
    nt.links.new(mp.outputs["Vector"], t_alb.inputs["Vector"])
    nt.links.new(t_alb.outputs["Color"], bsdf.inputs["Base Color"])

    # Roughness
    t_rgh = None
    if rough_file:
        t_rgh = nt.nodes.new("ShaderNodeTexImage")
        t_rgh.location = (-320, 0)
        t_rgh.image = load_rel_image(rough_file, "Non-Color")
        t_rgh.extension = 'REPEAT'
        nt.links.new(mp.outputs["Vector"], t_rgh.inputs["Vector"])
        if rough_remap is not None:
            mr = nt.nodes.new("ShaderNodeMapRange")
            mr.location = (20, 0)
            mr.inputs["From Min"].default_value = 0.0
            mr.inputs["From Max"].default_value = 1.0
            mr.inputs["To Min"].default_value = rough_remap[0]
            mr.inputs["To Max"].default_value = rough_remap[1]
            nt.links.new(t_rgh.outputs["Color"], mr.inputs["Value"])
            nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
        else:
            nt.links.new(t_rgh.outputs["Color"], bsdf.inputs["Roughness"])

    # Normal + opsiyonel mikro Bump zinciri
    norm_out = None
    if normal_file:
        t_nrm = nt.nodes.new("ShaderNodeTexImage")
        t_nrm.location = (-320, -300)
        t_nrm.image = load_rel_image(normal_file, "Non-Color")
        t_nrm.extension = 'REPEAT'
        nt.links.new(mp.outputs["Vector"], t_nrm.inputs["Vector"])

        n_node = nt.nodes.new("ShaderNodeNormalMap")
        n_node.location = (0, -280)
        n_node.space = 'TANGENT'
        n_node.inputs["Strength"].default_value = normal_strength
        nt.links.new(t_nrm.outputs["Color"], n_node.inputs["Color"])
        norm_out = n_node.outputs["Normal"]

    if bump_from_rough > 0.0 and t_rgh is not None:
        b_node = nt.nodes.new("ShaderNodeBump")
        b_node.location = (160, -240)
        b_node.inputs["Strength"].default_value = bump_from_rough
        b_node.inputs["Distance"].default_value = bump_dist
        nt.links.new(t_rgh.outputs["Color"], b_node.inputs["Height"])
        if norm_out is not None:
            nt.links.new(norm_out, b_node.inputs["Normal"])
        norm_out = b_node.outputs["Normal"]

    if norm_out is not None:
        nt.links.new(norm_out, bsdf.inputs["Normal"])

    return mat


def make_procedural_luxury_material(
    name: str,
    base_color,
    metallic: float = 0.0,
    rough_min: float = 0.25,
    rough_max: float = 0.42,
    noise_scale: float = 18.0,
    noise_detail: float = 6.0,
    bump_strength: float = 0.04,
    bump_distance: float = 0.002,
    coat_weight: float = 0.0,
    coat_rough: float = 0.12,
    anisotropic: float = 0.0,
    sheen_weight: float = 0.0,
    sheen_rough: float = 0.55,
    stretch_xyz=(1.0, 1.0, 1.0),
):
    mat = get_or_new_mat(name)
    nt = mat.node_tree
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (640, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (280, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    bsdf.inputs["Base Color"].default_value = base_color
    set_bsdf_input(bsdf, "Metallic", metallic)
    set_bsdf_input(bsdf, ("Coat Weight", "Clearcoat"), coat_weight)
    set_bsdf_input(bsdf, ("Coat Roughness", "Clearcoat Roughness"), coat_rough)
    set_bsdf_input(bsdf, "Anisotropic", anisotropic)
    set_bsdf_input(bsdf, ("Sheen Weight", "Sheen"), sheen_weight)
    set_bsdf_input(bsdf, "Sheen Roughness", sheen_rough)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-680, -80)
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.location = (-480, -80)
    mp.inputs["Scale"].default_value = stretch_xyz
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-260, -80)
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = noise_detail
    noise.inputs["Roughness"].default_value = 0.62
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.location = (-20, 40)
    mr.inputs["From Min"].default_value = 0.25
    mr.inputs["From Max"].default_value = 0.78
    mr.inputs["To Min"].default_value = rough_min
    mr.inputs["To Max"].default_value = rough_max
    nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    if bump_strength > 0.0:
        bump = nt.nodes.new("ShaderNodeBump")
        bump.location = (20, -210)
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = bump_distance
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def make_architectural_glass_material(name: str = "Cam_Materyal"):
    """Gün ışığını ve bahçe manzarasını sıfır gürültüyle geçiren mimari pencere camı."""
    mat = get_or_new_mat(name)
    nt = mat.node_tree
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (640, 0)

    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (-260, 280)
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (0, 80)
    transp.inputs["Color"].default_value = (0.97, 0.99, 1.0, 1.0)

    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.location = (0, -100)
    glossy.inputs["Color"].default_value = (0.95, 0.98, 1.0, 1.0)
    glossy.inputs["Roughness"].default_value = 0.03

    fresnel = nt.nodes.new("ShaderNodeLayerWeight")
    fresnel.location = (-240, -140)
    fresnel.inputs["Blend"].default_value = 0.08

    mix_glass = nt.nodes.new("ShaderNodeMixShader")
    mix_glass.location = (240, -40)
    nt.links.new(fresnel.outputs["Facing"], mix_glass.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_glass.inputs[1])
    nt.links.new(glossy.outputs["BSDF"], mix_glass.inputs[2])

    # Gölge ışınları camdan %100 engelsiz geçsin
    mix_shadow = nt.nodes.new("ShaderNodeMixShader")
    mix_shadow.location = (440, 40)
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_shadow.inputs["Fac"])
    nt.links.new(mix_glass.outputs["Shader"], mix_shadow.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_shadow.inputs[2])
    nt.links.new(mix_shadow.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_sheer_curtain_material(name: str = "Perde_Materyal"):
    """Dış bahçe ışığını yumuşakça geçiren zarif keten-tül perde materyali."""
    mat = get_or_new_mat(name)
    nt = mat.node_tree
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (640, 0)

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (0, 140)
    bsdf.inputs["Base Color"].default_value = (0.94, 0.92, 0.88, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.88
    set_bsdf_input(bsdf, ("Sheen Weight", "Sheen"), 0.55)

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (0, -120)
    transp.inputs["Color"].default_value = (0.97, 0.96, 0.94, 1.0)

    mix_sheer = nt.nodes.new("ShaderNodeMixShader")
    mix_sheer.location = (280, 40)
    mix_sheer.inputs["Fac"].default_value = 0.64  # %64 geçirgenlik -> dış bahçe net ama yumuşak görünür
    nt.links.new(bsdf.outputs["BSDF"], mix_sheer.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_sheer.inputs[2])

    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (20, 320)
    mix_shad = nt.nodes.new("ShaderNodeMixShader")
    mix_shad.location = (460, 60)
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_shad.inputs["Fac"])
    nt.links.new(mix_sheer.outputs["Shader"], mix_shad.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_shad.inputs[2])
    nt.links.new(mix_shad.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_garden_backdrop_material(name: str = "Bahce_Manzara_Mat"):
    """Pencere dışında ışık geçiren, gün ışıklı yeşil bahçe manzara düzlemi."""
    mat = get_or_new_mat(name)
    nt = mat.node_tree
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (620, 0)

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.location = (-280, 60)
    tex.image = load_rel_image("arch_garden_backdrop.jpg", "sRGB")
    tex.extension = 'CLIP'

    emit = nt.nodes.new("ShaderNodeEmission")
    emit.location = (80, 120)
    emit.inputs["Strength"].default_value = 1.65
    nt.links.new(tex.outputs["Color"], emit.inputs["Color"])

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (80, -80)
    transp.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)

    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (-100, 300)

    mix_s = nt.nodes.new("ShaderNodeMixShader")
    mix_s.location = (360, 60)
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_s.inputs["Fac"])
    nt.links.new(emit.outputs["Emission"], mix_s.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_s.inputs[2])
    nt.links.new(mix_s.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_crystal_glass_material(name: str = "Kristal_Aplik_Cam"):
    mat = get_or_new_mat(name)
    nt = mat.node_tree
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (520, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (180, 0)
    bsdf.inputs["Base Color"].default_value = (1.0, 0.94, 0.84, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.08
    bsdf.inputs["IOR"].default_value = 1.54
    set_bsdf_input(bsdf, ("Transmission Weight", "Transmission"), 0.88)
    set_bsdf_input(bsdf, ("Coat Weight", "Clearcoat"), 0.50)
    set_bsdf_input(bsdf, ("Emission Color", "Emission"), (1.0, 0.78, 0.44, 1.0))
    set_bsdf_input(bsdf, "Emission Strength", 1.8)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_warm_filament_material(name: str = "Kristal_Aplik_Isik_2700K", strength: float = 22.0):
    mat = get_or_new_mat(name)
    nt = mat.node_tree
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (420, 0)
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.location = (140, 0)
    # 2700K sıcak altın ışık tonu
    emit.inputs["Color"].default_value = (1.0, 0.72, 0.35, 1.0)
    emit.inputs["Strength"].default_value = strength
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
    return mat


# ---------------------------------------------------------------------------
# Geometri Yardımcıları
# ---------------------------------------------------------------------------
def ensure_collection(name: str):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    return col


def remove_existing_objects(prefix_list):
    for obj in list(bpy.data.objects):
        if any(obj.name.startswith(p) for p in prefix_list):
            bpy.data.objects.remove(obj, do_unlink=True)


def add_box_uv_bm(bm, scale=(1.0, 1.0)):
    uv_layer = bm.loops.layers.uv.active or bm.loops.layers.uv.new("UVMap")
    sx, sy = scale
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in f.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                u, v = co.x * sx, co.y * sy
            elif ay >= ax:
                u, v = co.x * sx, co.z * sy
            else:
                u, v = co.y * sx, co.z * sy
            loop[uv_layer].uv = (u, v)


def create_mesh_object(name: str, bm: bmesh.types.BMesh, materials: list, col, smooth: bool = False):
    bm.normal_update()
    me = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    for m in materials:
        me.materials.append(m)
    obj = bpy.data.objects.new(name, me)
    col.objects.link(obj)
    return obj


def bm_add_box(bm, center, size, mat_idx=0, bevel_width=0.0):
    cx, cy, cz = center
    sx, sy, sz = size
    ret = bmesh.ops.create_cube(bm, size=1.0)
    verts = ret["verts"]
    mat_t = Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0))
    bmesh.ops.transform(bm, matrix=mat_t, verts=verts)
    faces = list({f for v in verts for f in v.link_faces})
    if bevel_width > 0.0:
        edges = list({e for f in faces for e in f.edges if e.is_valid})
        bev = bmesh.ops.bevel(bm, geom=edges, offset=bevel_width, segments=2, affect='EDGES', clamp_overlap=True)
        faces = [f for f in (set(faces) | set(bev.get("faces", []))) if f.is_valid]
    for f in faces:
        if f.is_valid:
            f.material_index = mat_idx
    return faces


def bm_add_cylinder(bm, center, radius_bot, radius_top, height, segments=24, mat_idx=0):
    ret = bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segments,
        radius1=radius_bot,
        radius2=radius_top,
        depth=height,
    )
    verts = ret["verts"]
    bmesh.ops.transform(bm, matrix=Matrix.Translation(center), verts=verts)
    faces = list({f for v in verts for f in v.link_faces})
    for f in faces:
        f.material_index = mat_idx
        f.smooth = True
    return faces


def bm_add_lathe(bm, profile_rz, center, segments=28, mat_idx=0, cap_top=True, cap_bot=True):
    """Döner yüzey (vazo, kase, küre vb.) üretir; profile_rz = [(r, z_local), ...]."""
    cx, cy, cz = center
    rings = []
    for r, z in profile_rz:
        ring = []
        for i in range(segments):
            a = (i / segments) * math.tau
            ring.append(bm.verts.new((cx + r * math.cos(a), cy + r * math.sin(a), cz + z)))
        rings.append(ring)

    faces = []
    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        for i in range(segments):
            inext = (i + 1) % segments
            f = bm.faces.new((r0[i], r0[inext], r1[inext], r1[i]))
            f.material_index = mat_idx
            f.smooth = True
            faces.append(f)

    if cap_bot and profile_rz[0][0] > 1e-4:
        f = bm.faces.new(list(reversed(rings[0])))
        f.material_index = mat_idx
        faces.append(f)
    if cap_top and profile_rz[-1][0] > 1e-4:
        f = bm.faces.new(rings[-1])
        f.material_index = mat_idx
        faces.append(f)
    return faces


# ---------------------------------------------------------------------------
# 1. Arka Duvar Giydirmesi (Bookmatch Mermer + Ceviz Çıtalar + Pirinç Şerit)
# ---------------------------------------------------------------------------
def build_luxury_feature_wall(
    col,
    wall_y: float,
    x_min: float,
    x_max: float,
    marble_x0: float,
    marble_x1: float,
    z_top: float,
    mats: dict,
):
    # A) Bookmatch Mermer Merkez Panel (1:1 planar ön UV -> ortadan ayna simetrili damar!)
    bm = bmesh.new()
    z0 = 0.09
    cx = 0.5 * (marble_x0 + marble_x1)
    mw = marble_x1 - marble_x0
    mh = z_top - z0
    panel_depth = 0.032
    cy = wall_y - panel_depth * 0.5 + 0.002
    bm_add_box(bm, (cx, cy, z0 + mh * 0.5), (mw, panel_depth, mh), mat_idx=0, bevel_width=0.003)

    uv_layer = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        for loop in f.loops:
            co = loop.vert.co
            u = (co.x - marble_x0) / max(mw, 1e-5)
            v = (co.z - z0) / max(mh, 1e-5)
            loop[uv_layer].uv = (u, v)
    create_mesh_object("Luks_Mermer_Panel", bm, [mats["marble"]], col, smooth=False)

    # B) Yanlarda Akustik Koyu Keçe + 3D Dikey Ceviz Çıtalı Paneller (Walnut Slat Wall)
    bm_slat = bmesh.new()
    bays = [
        (x_min + 0.02, marble_x0 - 0.028),
        (marble_x1 + 0.028, x_max - 0.02),
    ]
    felt_y = wall_y - 0.006
    slat_w = 0.028
    slat_d = 0.024
    pitch = 0.052
    slat_cy = wall_y - 0.012 - slat_d * 0.5

    for bx0, bx1 in bays:
        bw = bx1 - bx0
        if bw < 0.08:
            continue
        # Akustik koyu antrasit keçe arka plaka (mat_idx=1)
        bm_add_box(bm_slat, (0.5 * (bx0 + bx1), felt_y, z0 + mh * 0.5), (bw, 0.012, mh), mat_idx=1)
        # Dikey ceviz çıtalar (mat_idx=0)
        n_slats = max(2, int(bw / pitch))
        real_pitch = bw / n_slats
        for i in range(n_slats):
            sx = bx0 + (i + 0.5) * real_pitch
            bm_add_box(bm_slat, (sx, slat_cy, z0 + mh * 0.5), (slat_w, slat_d, mh), mat_idx=0, bevel_width=0.002)

    add_box_uv_bm(bm_slat, scale=(0.85, 0.45))
    create_mesh_object("Luks_Ceviz_Cita_Duvar", bm_slat, [mats["walnut_slat"], mats["acoustic_felt"]], col, smooth=False)

    # C) İnce Parlak Pirinç (Brushed Brass) Birleşim Şeritleri + Ceviz Süpürgelik
    bm_trim = bmesh.new()
    brass_y = wall_y - 0.036 * 0.5 - 0.004
    # Mermer-çıta birleşim yerlerinde 2 dikey parlak pirinç şerit
    for bx in (marble_x0 - 0.014, marble_x1 + 0.014):
        bm_add_box(bm_trim, (bx, brass_y, z0 + mh * 0.5), (0.022, 0.038, mh), mat_idx=0, bevel_width=0.002)
    # Yan çıta bölmelerini zarifçe bölen ince pirinç dikey vurgular
    for bx0, bx1 in bays:
        mid_b = 0.5 * (bx0 + bx1)
        bm_add_box(bm_trim, (mid_b, brass_y, z0 + mh * 0.5), (0.014, 0.038, mh), mat_idx=0, bevel_width=0.0015)
    # Üst tavan birleşimi ve süpürgelik üstü yatay ince pirinç şeritler
    full_w = (x_max - x_min) - 0.02
    full_cx = 0.5 * (x_min + x_max)
    bm_add_box(bm_trim, (full_cx, brass_y, z_top - 0.010), (full_w, 0.038, 0.018), mat_idx=0)
    bm_add_box(bm_trim, (full_cx, brass_y, z0 + 0.009), (full_w, 0.038, 0.016), mat_idx=0)

    # Koyu ceviz süpürgelik (mat_idx=1) arka ve sol duvar alt kenarı boyunca
    bm_add_box(bm_trim, (full_cx, wall_y - 0.014, 0.045), (full_w + 0.04, 0.028, 0.090), mat_idx=1)
    add_box_uv_bm(bm_trim, scale=(1.0, 1.0))
    create_mesh_object("Luks_Pirinc_ve_Supurgelik", bm_trim, [mats["brass"], mats["walnut_slat"]], col, smooth=False)


# ---------------------------------------------------------------------------
# 2. Sıcak Altın Işıklı (2700K) Kristal Duvar Aplikleri
# ---------------------------------------------------------------------------
def build_crystal_sconces(col, positions_xyz: list, wall_y: float, mats: dict):
    for idx, (sx, sz) in enumerate(positions_xyz):
        side_lbl = "Sol" if idx == 0 else "Sag"
        bm = bmesh.new()
        # Pirinç duvar montaj plakası (mat_idx=0)
        bm_add_box(bm, (sx, wall_y - 0.042, sz), (0.068, 0.018, 0.36), mat_idx=0, bevel_width=0.003)
        # Üst ve alt pirinç tutucu halkalar
        for dz in (-0.155, 0.155):
            bm_add_cylinder(bm, (sx, wall_y - 0.088, sz + dz), 0.044, 0.044, 0.022, segments=24, mat_idx=0)
            bm_add_box(bm, (sx, wall_y - 0.064, sz + dz), (0.028, 0.045, 0.018), mat_idx=0)

        # Yivli 7'li kristal cam prizma çubukları (mat_idx=1)
        n_rods = 7
        for r_i in range(n_rods):
            ang = math.pi * (0.12 + 0.76 * (r_i / (n_rods - 1)))  # ön yarım çember (-Y yönü)
            rx = sx + 0.034 * math.cos(ang)
            ry = (wall_y - 0.088) - 0.034 * math.sin(ang)
            bm_add_cylinder(bm, (rx, ry, sz), 0.0085, 0.0085, 0.30, segments=6, mat_idx=1)

        # İç sıcak 2700K LED ışık çekirdeği (mat_idx=2)
        bm_add_cylinder(bm, (sx, wall_y - 0.088, sz), 0.014, 0.014, 0.27, segments=16, mat_idx=2)
        add_box_uv_bm(bm, scale=(2.0, 2.0))
        create_mesh_object(
            f"Luks_Kristal_Aplik_{side_lbl}",
            bm,
            [mats["brass"], mats["crystal_glass"], mats["sconce_emit"]],
            col,
            smooth=True,
        )

        # 2700K sıcak altın Cycles duvar yıkama ışığı
        ldata = bpy.data.lights.new(name=f"Luks_Aplik_Isik_{side_lbl}", type='POINT')
        ldata.energy = 42.0
        ldata.color = (1.0, 0.72, 0.36)  # 2700K sıcak altın
        ldata.shadow_soft_size = 0.08
        lobj = bpy.data.objects.new(f"Luks_Aplik_Isik_{side_lbl}", ldata)
        lobj.location = (sx, wall_y - 0.145, sz)
        col.objects.link(lobj)


# ---------------------------------------------------------------------------
# 3. İki Yana Dökümlü Keten Fon Perdeler + Dış Bahçe Manzara Düzlemi
# ---------------------------------------------------------------------------
def build_draped_linen_curtains_and_garden(
    col,
    window_x: float,
    curtain_x: float,
    y_min: float,
    y_max: float,
    z_top: float,
    mats: dict,
):
    # A) İki yana dökümlü kalın keten fon perde panelleri (Sol & Sağ)
    bm = bmesh.new()
    panel_spans = [
        (y_min + 0.04, y_min + 0.88),
        (y_max - 0.88, y_max - 0.04),
    ]
    n_y = 42
    n_z = 12
    for p_idx, (py0, py1) in enumerate(panel_spans):
        grid = []
        for iz in range(n_z + 1):
            tz = iz / n_z
            z = 0.012 + (z_top - 0.020) * tz
            # Altta hafif yumuşak döküm genişlemesi
            bottom_flare = (1.0 - tz) ** 2 * 0.025
            row = []
            for iy in range(n_y + 1):
                ty = iy / n_y
                y = py0 + (py1 - py0) * ty
                # Organik derin perde pilileri
                pleat = 0.052 * math.sin(ty * math.pi * 11.0 + p_idx * 1.4) + 0.014 * math.sin(ty * math.pi * 22.0)
                x = curtain_x - 0.075 + pleat - bottom_flare
                row.append(bm.verts.new((x, y, z)))
            grid.append(row)

        for iz in range(n_z):
            for iy in range(n_y):
                f = bm.faces.new((grid[iz][iy], grid[iz][iy + 1], grid[iz + 1][iy + 1], grid[iz + 1][iy]))
                f.material_index = 0
                f.smooth = True

    add_box_uv_bm(bm, scale=(1.2, 1.2))
    obj_c = create_mesh_object("Luks_Keten_Fon_Perde", bm, [mats["linen_curtain"]], col, smooth=True)
    # Kumaşa hafif fiziksel kalınlık (Solidify)
    sol = obj_c.modifiers.new("PerdeKalinlik", 'SOLIDIFY')
    sol.thickness = 0.008

    # B) Pencere dışı ışık geçiren yeşil bahçe/peyzaj arka plan düzlemi
    bm_g = bmesh.new()
    gx = window_x + 1.45
    gy0, gy1 = y_min - 1.6, y_max + 1.6
    gz0, gz1 = -0.35, 3.85
    v0 = bm_g.verts.new((gx, gy0, gz0))
    v1 = bm_g.verts.new((gx, gy1, gz0))
    v2 = bm_g.verts.new((gx, gy1, gz1))
    v3 = bm_g.verts.new((gx, gy0, gz1))
    # -X (oda içi) yönüne bakan yüz
    f = bm_g.faces.new((v0, v3, v2, v1))
    f.material_index = 0
    uv_layer = bm_g.loops.layers.uv.new("UVMap")
    uvs = [(0.0, 0.0), (0.0, 1.0), (1.0, 1.0), (1.0, 0.0)]
    for loop, uv in zip(f.loops, uvs):
        loop[uv_layer].uv = uv
    create_mesh_object("Luks_Bahce_Manzara", bm_g, [mats["garden"]], col, smooth=False)


# ---------------------------------------------------------------------------
# 4. Zemin & Halı UV + Materyal Güncellemesi
# ---------------------------------------------------------------------------
def apply_world_floor_uv(obj, scale_xy=(0.75, 0.75)):
    me = obj.data
    bm = bmesh.new()
    bm.from_mesh(me)
    uv_layer = bm.loops.layers.uv.active or bm.loops.layers.uv.new("UVMap")
    wm = obj.matrix_world
    for f in bm.faces:
        for loop in f.loops:
            wco = wm @ loop.vert.co
            loop[uv_layer].uv = (wco.x * scale_xy[0], wco.y * scale_xy[1])
    bm.to_mesh(me)
    bm.free()
    me.update()


def apply_planar_rug_uv(obj):
    me = obj.data
    bm = bmesh.new()
    bm.from_mesh(me)
    uv_layer = bm.loops.layers.uv.active or bm.loops.layers.uv.new("UVMap")
    wm = obj.matrix_world
    xs = [(wm @ v.co).x for v in bm.verts]
    ys = [(wm @ v.co).y for v in bm.verts]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    dx = max(max_x - min_x, 1e-5)
    dy = max(max_y - min_y, 1e-5)
    for f in bm.faces:
        for loop in f.loops:
            wco = wm @ loop.vert.co
            loop[uv_layer].uv = ((wco.x - min_x) / dx, (wco.y - min_y) / dy)
    bm.to_mesh(me)
    bm.free()
    me.update()


# ---------------------------------------------------------------------------
# 5. Lüks Dekoratif Objeler (Mimari Kitaplar, Seramik/Metalik Vazolar, Bronz Heykel)
# ---------------------------------------------------------------------------
def add_hardcover_book_stack(bm, base_xyz, books_spec, cover_mat_indices, page_mat_idx, brass_mat_idx):
    """Sert kapaklı mimari kahve masası kitap yığını (kapak + sayfa bloğu + pirinç sırt bandı)."""
    bx, by, bz = base_xyz
    cur_z = bz
    for i, (w, d, h, rot_deg) in enumerate(books_spec):
        c_mat = cover_mat_indices[i % len(cover_mat_indices)]
        # Önce eksen hizalı oluştur, sonra Z etrafında döndür
        v_before = set(bm.verts)
        # Sayfa bloğu (hafif içeride)
        bm_add_box(bm, (0.0, 0.0, h * 0.5), (w - 0.008, d - 0.010, h - 0.007), mat_idx=page_mat_idx)
        # Üst ve alt sert kapaklar
        bm_add_box(bm, (0.0, 0.0, 0.0025), (w, d, 0.005), mat_idx=c_mat)
        bm_add_box(bm, (0.0, 0.0, h - 0.0025), (w, d, 0.005), mat_idx=c_mat)
        # Kitap sırtı (+Y veya -Y kenarında)
        bm_add_box(bm, (0.0, -d * 0.5 + 0.003, h * 0.5), (w, 0.006, h), mat_idx=c_mat)
        # Sırtta ince altın/pirinç tipografi şeridi
        bm_add_box(bm, (0.0, -d * 0.5 - 0.0005, h * 0.5), (w * 0.42, 0.002, h * 0.30), mat_idx=brass_mat_idx)

        new_verts = list(set(bm.verts) - v_before)
        mat_xform = Matrix.Translation((bx, by, cur_z)) @ Matrix.Rotation(math.radians(rot_deg), 4, 'Z')
        bmesh.ops.transform(bm, matrix=mat_xform, verts=new_verts)
        cur_z += h + 0.0005
    return cur_z


def add_bronze_ring_sculpture(bm, base_xyz, scale=1.0, mat_bronze=0, mat_stone=1):
    """Köşe/yan sehpa için lüks traverten kaideli fırçalanmış bronz heykelsi obje."""
    bx, by, bz = base_xyz
    # Traverten taş kaide
    plinth_h = 0.028 * scale
    bm_add_box(bm, (bx, by, bz + plinth_h * 0.5), (0.095 * scale, 0.095 * scale, plinth_h), mat_idx=mat_stone, bevel_width=0.003 * scale)
    # Bronz dikey destek çubuğu
    stem_h = 0.042 * scale
    bm_add_cylinder(bm, (bx, by, bz + plinth_h + stem_h * 0.5), 0.007 * scale, 0.007 * scale, stem_h, segments=16, mat_idx=mat_bronze)

    # İç içe geçen iki zarif bronz torus halkası
    center_z = bz + plinth_h + stem_h + 0.072 * scale
    for r_maj, r_min, tilt_x, tilt_z in (
        (0.072 * scale, 0.011 * scale, 90.0, 22.0),
        (0.052 * scale, 0.009 * scale, 72.0, -35.0),
    ):
        n_u, n_v = 28, 12
        rings = []
        rot_m = Euler((math.radians(tilt_x), 0.0, math.radians(tilt_z)), 'XYZ').to_matrix().to_4x4()
        for iu in range(n_u):
            u = (iu / n_u) * math.tau
            cu, su = math.cos(u), math.sin(u)
            ring = []
            for iv in range(n_v):
                v = (iv / n_v) * math.tau
                rr = r_maj + r_min * math.cos(v)
                local_p = Vector((rr * cu, rr * su, r_min * math.sin(v)))
                wp = Vector((bx, by, center_z)) + (rot_m @ local_p)
                ring.append(bm.verts.new(wp))
            rings.append(ring)
        for iu in range(n_u):
            iun = (iu + 1) % n_u
            for iv in range(n_v):
                ivn = (iv + 1) % n_v
                f = bm.faces.new((rings[iu][iv], rings[iun][iv], rings[iun][ivn], rings[iu][ivn]))
                f.material_index = mat_bronze
                f.smooth = True


def build_living_room_decor(col, mats: dict):
    # Mevcut basit Sehpa_Dekor yerine zengin mimari kitap + seramik/pirinç vazo + bronz obje seti
    old = bpy.data.objects.get("Sehpa_Dekor")
    if old:
        bpy.data.objects.remove(old, do_unlink=True)

    decor_mats = [
        mats["book_cream"],   # 0
        mats["book_dark"],    # 1
        mats["book_taupe"],   # 2
        mats["book_pages"],   # 3
        mats["brass"],        # 4
        mats["ceramic_cream"],# 5
        mats["ceramic_dark"], # 6
        mats["travertine"],   # 7
    ]

    # 1) Orta Sehpa Üstü Dekor (Z = 0.420, X in [-0.80, 0.40], Y in [-0.21, 0.51])
    bm = bmesh.new()
    top_z = add_hardcover_book_stack(
        bm,
        (-0.36, 0.14, 0.420),
        [
            (0.30, 0.23, 0.032, -8.0),
            (0.26, 0.20, 0.026, -3.0),
            (0.22, 0.17, 0.022, 5.0),
        ],
        [1, 0, 2],
        page_mat_idx=3,
        brass_mat_idx=4,
    )
    # Üst kitabın üzerinde küçük dekoratif bronz küre / düğüm
    bm_add_lathe(
        bm,
        [(0.038 * math.sin(math.pi * k / 12), 0.038 * (1.0 - math.cos(math.pi * k / 12))) for k in range(1, 12)],
        (-0.35, 0.14, top_z),
        segments=22,
        mat_idx=4,
    )

    # Sağda zarif yivli seramik vazo (Z = 0.420)
    vase_prof_ceramic = [
        (0.052, 0.000), (0.072, 0.045), (0.082, 0.105),
        (0.068, 0.165), (0.036, 0.215), (0.042, 0.245), (0.034, 0.245),
    ]
    bm_add_lathe(bm, vase_prof_ceramic, (0.05, 0.19, 0.420), segments=28, mat_idx=5)

    # Yanında daha ince uzun fırçalanmış pirinç/metalik vazo
    vase_prof_metal = [
        (0.036, 0.000), (0.048, 0.060), (0.052, 0.140),
        (0.038, 0.220), (0.022, 0.275), (0.028, 0.305), (0.022, 0.305),
    ]
    bm_add_lathe(bm, vase_prof_metal, (0.17, 0.06, 0.420), segments=28, mat_idx=4)

    add_box_uv_bm(bm, scale=(2.0, 2.0))
    create_mesh_object("Luks_Orta_Sehpa_Dekor", bm, decor_mats, col, smooth=False)

    # 2) Zigon Yan Sehpa Üstü Bronz Dekoratif Obje & Seramik Vazo (Ekol_Zigon_Takimi top Z = 0.560)
    bm_z = bmesh.new()
    add_bronze_ring_sculpture(bm_z, (1.94, 0.02, 0.560), scale=1.05, mat_bronze=4, mat_stone=7)
    vase_bud = [(0.026, 0.0), (0.040, 0.045), (0.034, 0.105), (0.018, 0.145), (0.022, 0.158)]
    bm_add_lathe(bm_z, vase_bud, (2.06, -0.09, 0.560), segments=24, mat_idx=6)
    add_box_uv_bm(bm_z, scale=(2.0, 2.0))
    create_mesh_object("Luks_Zigon_Sehpa_Dekor", bm_z, decor_mats, col, smooth=True)

    # 3) Sol Köşe Sehpası + Üzerinde Bronz Dekoratif Heykel & Mimari Kitap
    #    Konum: (-1.98, 1.46, 0.0) -> 2 kanepe ve lambader arasındaki temiz köşe boşluğu!
    bm_ks = bmesh.new()
    kx, ky = -1.98, 1.46
    # Koyu ceviz sütun ayak + yuvarlak ceviz tabla + ince pirinç kenar çemberi
    bm_add_cylinder(bm_ks, (kx, ky, 0.014), 0.17, 0.16, 0.028, segments=32, mat_idx=1)  # alt pirinç taban
    bm_add_cylinder(bm_ks, (kx, ky, 0.270), 0.075, 0.065, 0.485, segments=28, mat_idx=0)  # ceviz gövde
    bm_add_cylinder(bm_ks, (kx, ky, 0.525), 0.245, 0.245, 0.028, segments=36, mat_idx=0)  # ceviz üst tabla
    bm_add_cylinder(bm_ks, (kx, ky, 0.510), 0.248, 0.248, 0.010, segments=36, mat_idx=1)  # pirinç kenar şeridi
    add_box_uv_bm(bm_ks, scale=(1.2, 1.2))
    create_mesh_object("Luks_Kose_Sehpa", bm_ks, [mats["walnut_slat"], mats["brass"]], col, smooth=True)

    bm_kd = bmesh.new()
    book_top = add_hardcover_book_stack(
        bm_kd,
        (kx, ky, 0.539),
        [(0.24, 0.19, 0.028, 18.0)],
        [0],
        page_mat_idx=3,
        brass_mat_idx=4,
    )
    add_bronze_ring_sculpture(bm_kd, (kx + 0.01, ky, book_top), scale=0.92, mat_bronze=4, mat_stone=7)
    add_box_uv_bm(bm_kd, scale=(2.0, 2.0))
    create_mesh_object("Luks_Kose_Sehpa_Dekor", bm_kd, decor_mats, col, smooth=True)


def build_dining_room_decor(col, mats: dict):
    for old_name in ("Konsol_Dekor", "Masa_Dekor"):
        old = bpy.data.objects.get(old_name)
        if old:
            bpy.data.objects.remove(old, do_unlink=True)

    decor_mats = [
        mats["book_cream"],    # 0
        mats["book_dark"],     # 1
        mats["book_taupe"],    # 2
        mats["book_pages"],    # 3
        mats["brass"],         # 4
        mats["ceramic_cream"], # 5
        mats["ceramic_dark"],  # 6
        mats["travertine"],    # 7
    ]

    # 1) Konsol Üstü Dekor (Z = 0.820, X in [-1.05, 1.05], Y in [2.06, 2.54])
    bm_k = bmesh.new()
    # Sol tarafta mimari kitap yığını + bronz heykel
    top_z = add_hardcover_book_stack(
        bm_k,
        (-0.62, 2.29, 0.820),
        [(0.28, 0.21, 0.030, 6.0), (0.24, 0.18, 0.024, -4.0)],
        [1, 0],
        page_mat_idx=3,
        brass_mat_idx=4,
    )
    add_bronze_ring_sculpture(bm_k, (-0.61, 2.29, top_z), scale=0.88, mat_bronze=4, mat_stone=7)

    # Sağ tarafta seramik + uzun fırçalanmış pirinç ikili vazo grubu
    vase_a = [(0.052, 0.0), (0.075, 0.06), (0.080, 0.13), (0.056, 0.21), (0.034, 0.26), (0.040, 0.285)]
    vase_b = [(0.036, 0.0), (0.050, 0.07), (0.054, 0.16), (0.034, 0.26), (0.022, 0.33), (0.028, 0.355)]
    bm_add_lathe(bm_k, vase_a, (0.64, 2.31, 0.820), segments=28, mat_idx=5)
    bm_add_lathe(bm_k, vase_b, (0.79, 2.25, 0.820), segments=28, mat_idx=4)
    add_box_uv_bm(bm_k, scale=(2.0, 2.0))
    create_mesh_object("Luks_Konsol_Dekor", bm_k, decor_mats, col, smooth=True)

    # 2) Yemek Masası Ortası Dekor (Z = 0.770, center X=0.0, Y=-0.15)
    bm_m = bmesh.new()
    # Geniş traverten/seramik merkez kase
    bowl_prof = [(0.065, 0.0), (0.095, 0.025), (0.145, 0.065), (0.160, 0.098), (0.148, 0.098), (0.120, 0.048), (0.060, 0.022)]
    bm_add_lathe(bm_m, bowl_prof, (-0.12, -0.15, 0.770), segments=32, mat_idx=7)
    # Yanında 2 farklı boy fırçalanmış pirinç şamdan/vazo
    for cx, cy, h_sc, m_i in ((0.18, -0.12, 1.0, 4), (0.29, -0.20, 0.78, 6)):
        prof = [(0.032, 0.0), (0.042, 0.06 * h_sc), (0.046, 0.14 * h_sc), (0.026, 0.24 * h_sc), (0.020, 0.29 * h_sc)]
        bm_add_lathe(bm_m, prof, (cx, cy, 0.770), segments=24, mat_idx=m_i)
    add_box_uv_bm(bm_m, scale=(2.0, 2.0))
    create_mesh_object("Luks_Masa_Dekor", bm_m, decor_mats, col, smooth=True)


# ---------------------------------------------------------------------------
# 6. Mevcut Kumaş, Ahşap, Sehpa ve Duvar Materyallerini Lüks Seviyeye Yükselt
# ---------------------------------------------------------------------------
def upgrade_existing_materials(is_living: bool) -> dict:
    # A) Yeni lüks mimari materyal kütüphanesi
    mats = {}
    mats["marble"] = make_pbr_image_material(
        "Luks_Mermer_Bookmatch",
        "arch_marble_bookmatch_albedo.jpg",
        normal_file="arch_marble_bookmatch_normal.jpg",
        rough_file="arch_marble_bookmatch_roughness.jpg",
        uv_scale=(1.0, 1.0, 1.0),
        normal_strength=0.45,
        rough_remap=(0.10, 0.30),
        coat_weight=0.35,
        coat_rough=0.06,
        spec_level=0.58,
    )
    mats["walnut_slat"] = make_pbr_image_material(
        "Luks_Ceviz_Cita",
        "arch_walnut_slat_albedo.jpg",
        normal_file="arch_walnut_slat_normal.jpg",
        rough_file="arch_walnut_slat_roughness.jpg",
        uv_scale=(1.0, 1.0, 1.0),
        normal_strength=0.75,
        rough_remap=(0.28, 0.44),
        coat_weight=0.14,
        coat_rough=0.18,
    )
    mats["acoustic_felt"] = make_procedural_luxury_material(
        "Luks_Akustik_Kece",
        (0.045, 0.043, 0.042, 1.0),
        metallic=0.0,
        rough_min=0.88,
        rough_max=0.96,
        noise_scale=95.0,
        bump_strength=0.12,
        sheen_weight=0.35,
    )
    mats["brass"] = make_procedural_luxury_material(
        "Luks_Pirinc_Brushed",
        (0.76, 0.58, 0.28, 1.0),
        metallic=0.95,
        rough_min=0.18,
        rough_max=0.30,
        noise_scale=42.0,
        bump_strength=0.03,
        anisotropic=0.35,
        stretch_xyz=(1.0, 1.0, 14.0),
    )
    mats["crystal_glass"] = make_crystal_glass_material("Kristal_Aplik_Cam")
    mats["sconce_emit"] = make_warm_filament_material("Kristal_Aplik_Isik_2700K", strength=22.0)
    mats["linen_curtain"] = make_procedural_luxury_material(
        "Luks_Keten_Fon_Perde_Mat",
        (0.56, 0.50, 0.44, 1.0),  # Sıcak taş-vizon keten fon perde
        metallic=0.0,
        rough_min=0.84,
        rough_max=0.94,
        noise_scale=85.0,
        bump_strength=0.08,
        sheen_weight=0.72,
        sheen_rough=0.58,
    )
    mats["garden"] = make_garden_backdrop_material("Bahce_Manzara_Mat")

    # Dekor materyalleri
    mats["book_cream"] = make_procedural_luxury_material("Luks_Kitap_Krem", (0.82, 0.78, 0.70, 1.0), 0.0, 0.65, 0.78, 60.0, bump_strength=0.04)
    mats["book_dark"] = make_procedural_luxury_material("Luks_Kitap_Koyu", (0.12, 0.11, 0.10, 1.0), 0.0, 0.58, 0.72, 55.0, bump_strength=0.04)
    mats["book_taupe"] = make_procedural_luxury_material("Luks_Kitap_Vizon", (0.38, 0.30, 0.24, 1.0), 0.0, 0.62, 0.76, 55.0, bump_strength=0.04)
    mats["book_pages"] = make_procedural_luxury_material("Luks_Kitap_Sayfa", (0.90, 0.87, 0.80, 1.0), 0.0, 0.82, 0.90, 120.0, bump_strength=0.05)
    mats["ceramic_cream"] = make_procedural_luxury_material("Luks_Seramik_Krem", (0.85, 0.81, 0.74, 1.0), 0.0, 0.22, 0.36, 26.0, bump_strength=0.04, coat_weight=0.35, coat_rough=0.10)
    mats["ceramic_dark"] = make_procedural_luxury_material("Luks_Seramik_Koyu", (0.16, 0.14, 0.13, 1.0), 0.0, 0.26, 0.42, 24.0, bump_strength=0.05, coat_weight=0.25, coat_rough=0.12)
    mats["travertine"] = make_procedural_luxury_material("Luks_Traverten_Tas", (0.78, 0.73, 0.65, 1.0), 0.0, 0.42, 0.62, 22.0, bump_strength=0.10)

    # B) Zemin -> Koyu Ceviz Lamine Parke (Roughness ~0.28)
    make_pbr_image_material(
        "Zemin_Materyal",
        "arch_walnut_parquet_albedo.jpg",
        normal_file="arch_walnut_parquet_normal.jpg",
        rough_file="arch_walnut_parquet_roughness.jpg",
        uv_scale=(1.0, 1.0, 1.0),
        normal_strength=0.82,
        rough_remap=(0.21, 0.36),  # Ortalama ~0.28 ceviz parke yansıması
        coat_weight=0.20,
        coat_rough=0.14,
        spec_level=0.52,
    )

    # C) Halı -> Kenar Bordürlü Açık Krem-Bej Klasik Motifli Dokuma Salon Halısı
    make_pbr_image_material(
        "Hali_Materyal",
        "arch_classic_rug_albedo.jpg",
        normal_file="arch_classic_rug_normal.jpg",
        rough_file="arch_classic_rug_roughness.jpg",
        uv_scale=(1.0, 1.0, 1.0),
        normal_strength=0.95,
        rough_remap=(0.82, 0.96),
        bump_from_rough=0.18,
        bump_dist=0.003,
        sheen_weight=0.58,
        sheen_rough=0.68,
    )

    # D) Yan Duvarlar -> Sıcak İpek Mat Alçı / Kireçbadana (ölü bembeyaz yerine sıcak krem-grej)
    make_procedural_luxury_material(
        "Duvar_Materyal",
        (0.76, 0.72, 0.66, 1.0),  # Sıcak mimari krem-bej (sRGB ~#E2DBD0)
        metallic=0.0,
        rough_min=0.78,
        rough_max=0.90,
        noise_scale=12.0,
        bump_strength=0.03,
    )
    if "Tavan_Materyal" in bpy.data.materials:
        make_procedural_luxury_material("Tavan_Materyal", (0.86, 0.84, 0.80, 1.0), 0.0, 0.84, 0.92, 10.0, bump_strength=0.015)

    # E) Pencere Doğraması -> Antrasit Siyah Alüminyum, Cam & Tül Perde
    make_procedural_luxury_material(
        "Dograma_Materyal",
        (0.032, 0.035, 0.040, 1.0),  # Antrasit siyah elektrostatik alüminyum
        metallic=0.84,
        rough_min=0.26,
        rough_max=0.36,
        noise_scale=48.0,
        bump_strength=0.02,
    )
    make_architectural_glass_material("Cam_Materyal")
    make_sheer_curtain_material("Perde_Materyal")

    # F) Kumaş Shader Kalitesi (Kumas_Ana & Kumas_Kombin):
    #    Güçlendirilmiş Normal (1.35 / 1.45) + Mikro Bump + Sheen Weight (0.85)
    if "Kumas_Ana" in bpy.data.materials:
        make_pbr_image_material(
            "Kumas_Ana",
            "01_Krem_Bukle_albedo.jpg",
            normal_file="01_Krem_Bukle_normal.jpg",
            rough_file="01_Krem_Bukle_roughness.jpg",
            uv_scale=(1.85, 1.85, 1.0),
            normal_strength=1.35,
            rough_remap=(0.76, 0.96),
            bump_from_rough=0.28,
            bump_dist=0.0025,
            sheen_weight=0.85,
            sheen_rough=0.60,
            sheen_tint=(0.98, 0.96, 0.92, 1.0),
            spec_level=0.22,
        )
    if "Kumas_Kombin" in bpy.data.materials:
        make_pbr_image_material(
            "Kumas_Kombin",
            "07_Krem_Taba_Tuvit_albedo.jpg",
            normal_file="07_Krem_Taba_Tuvit_normal.jpg",
            rough_file="07_Krem_Taba_Tuvit_roughness.jpg",
            uv_scale=(1.45, 1.45, 1.0),
            normal_strength=1.45,
            rough_remap=(0.76, 0.96),
            bump_from_rough=0.30,
            bump_dist=0.0025,
            sheen_weight=0.85,
            sheen_rough=0.62,
            sheen_tint=(0.94, 0.88, 0.80, 1.0),
            spec_level=0.22,
        )

    # G) Sehpa Tablaları, Ahşap Ayaklar ve Kolçak Bronz/Ceviz Şeritleri -> Gerçekçi Roughness Varyasyonu
    if "Ahsap_Baza" in bpy.data.materials:
        # Kolçak yanındaki bronz/ceviz kapsül & baza çıtası: ipeksi metalik-bronz yansıma varyasyonu
        make_procedural_luxury_material(
            "Ahsap_Baza",
            (0.28, 0.20, 0.13, 1.0),
            metallic=0.58,
            rough_min=0.22,
            rough_max=0.36,
            noise_scale=28.0,
            bump_strength=0.03,
            coat_weight=0.30,
            coat_rough=0.12,
            anisotropic=0.25,
            stretch_xyz=(1.0, 1.0, 8.0),
        )
    if "Ayak_Materyal" in bpy.data.materials:
        make_procedural_luxury_material(
            "Ayak_Materyal",
            (0.16, 0.10, 0.06, 1.0),
            metallic=0.18,
            rough_min=0.24,
            rough_max=0.38,
            noise_scale=30.0,
            bump_strength=0.04,
            coat_weight=0.28,
            coat_rough=0.14,
            stretch_xyz=(1.0, 1.0, 6.0),
        )
    if "Sehpa_Tabla" in bpy.data.materials:
        # İpek mat krem lake üst tabla -> kırılımlı saten lake yansıması
        make_procedural_luxury_material(
            "Sehpa_Tabla",
            (0.84, 0.80, 0.73, 1.0),
            metallic=0.0,
            rough_min=0.16,
            rough_max=0.26,
            noise_scale=16.0,
            bump_strength=0.015,
            coat_weight=0.45,
            coat_rough=0.08,
        )
    if "Sehpa_Ahsap" in bpy.data.materials:
        make_procedural_luxury_material(
            "Sehpa_Ahsap",
            (0.19, 0.12, 0.075, 1.0),
            metallic=0.05,
            rough_min=0.24,
            rough_max=0.38,
            noise_scale=24.0,
            bump_strength=0.045,
            coat_weight=0.25,
            coat_rough=0.14,
            stretch_xyz=(6.0, 1.0, 1.0),
        )
    if "Yemek_Lake_Krem" in bpy.data.materials:
        make_procedural_luxury_material(
            "Yemek_Lake_Krem",
            (0.84, 0.80, 0.74, 1.0),
            metallic=0.0,
            rough_min=0.15,
            rough_max=0.25,
            noise_scale=16.0,
            bump_strength=0.015,
            coat_weight=0.48,
            coat_rough=0.08,
        )
    if "Yemek_Ust_Bronz" in bpy.data.materials:
        make_procedural_luxury_material(
            "Yemek_Ust_Bronz",
            (0.24, 0.18, 0.13, 1.0),
            metallic=0.72,
            rough_min=0.14,
            rough_max=0.26,
            noise_scale=32.0,
            bump_strength=0.02,
            coat_weight=0.38,
            coat_rough=0.08,
        )
    if "Aksesuar_Bronz" in bpy.data.materials:
        make_procedural_luxury_material(
            "Aksesuar_Bronz",
            (0.68, 0.52, 0.28, 1.0),
            metallic=0.92,
            rough_min=0.18,
            rough_max=0.30,
            noise_scale=38.0,
            bump_strength=0.025,
            anisotropic=0.30,
        )
    if "Gizli_Isik_Bant" in bpy.data.materials:
        make_warm_filament_material("Gizli_Isik_Bant", strength=4.2)

    return mats


# ---------------------------------------------------------------------------
# 7. Sıcak-Soğuk Katalog Aydınlatması & Cycles Kamera Ayarları
# ---------------------------------------------------------------------------
def configure_warm_cool_lighting_and_camera(scene, is_living: bool):
    # Mevcut ışıkları sıcak-soğuk katalog kontrastına göre dengele
    if is_living:
        tuning = {
            "Pencere_Gun_Isigi": (310.0, (0.90, 0.96, 1.00)),  # 5800K taze gün ışığı (soğuk-nötr kontrast)
            "Tavan_Merkez_Isik": (85.0,  (1.00, 0.94, 0.86)),  # Yumuşak dolgu (gölgeleri öldürmez)
            "Oda_On_Dolgu":      (48.0,  (0.95, 0.97, 1.00)),  # Hafif soğuk ön dolgu
            "Avize_Sicak":       (78.0,  (1.00, 0.74, 0.38)),  # 2700K sıcak altın avize
            "Lambader_Sicak":    (55.0,  (1.00, 0.70, 0.34)),  # 2700K sıcak köşe lambader
        }
        cam_loc = Vector((-1.92, -2.36, 1.62))
        cam_target = Vector((0.18, 1.15, 0.82))
        cam_lens = 24.0
    else:
        tuning = {
            "Pencere_Gun_Isigi": (245.0, (0.90, 0.96, 1.00)),  # 5800K taze gün ışığı
            "Tavan_Merkez_Isik": (68.0,  (1.00, 0.94, 0.86)),
            "Oda_On_Dolgu":      (40.0,  (0.95, 0.97, 1.00)),
            "Avize_Sicak_Isik":  (72.0,  (1.00, 0.74, 0.38)),  # 2700K sıcak altın avize
            "Ayna_Halo_Isik":    (46.0,  (1.00, 0.72, 0.36)),  # 2700K sıcak ayna arkası halo
        }
        cam_loc = Vector((-1.88, -2.18, 1.64))
        cam_target = Vector((0.20, 0.95, 0.88))
        cam_lens = 23.0

    for lname, (energy, col) in tuning.items():
        lobj = bpy.data.objects.get(lname)
        if lobj and lobj.type == 'LIGHT':
            lobj.data.energy = energy
            lobj.data.color = col

    # Dünya arka planı: hafif soğuk dış gökyüzü dolgu (dış pencereden doğal ton)
    if scene.world and scene.world.use_nodes:
        bg = scene.world.node_tree.nodes.get("Background")
        if bg:
            bg.inputs["Color"].default_value = (0.82, 0.90, 1.0, 1.0)
            bg.inputs["Strength"].default_value = 0.45

    # Aktif kamerayı oda içi lüks katalog açısına (mermer duvar + aplikler + mobilyalar + pencere) ayarla
    cam = scene.camera
    if cam is None:
        cdata = bpy.data.cameras.new("Katalog_Kamera")
        cam = bpy.data.objects.new("Katalog_Kamera", cdata)
        scene.collection.objects.link(cam)
        scene.camera = cam
    cam.data.lens = cam_lens
    cam.data.clip_start = 0.05
    cam.location = cam_loc
    cam.rotation_euler = (cam_target - cam_loc).to_track_quat('-Z', 'Y').to_euler()

    # Cycles lüks katalog ayarları (AgX / Filmic + GPU hazır)
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 96
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 6
    scene.cycles.sample_clamp_direct = 10.0
    scene.cycles.sample_clamp_indirect = 3.0
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'

    avail_vt = [i.identifier for i in scene.view_settings.bl_rna.properties['view_transform'].enum_items]
    scene.view_settings.view_transform = 'AgX' if 'AgX' in avail_vt else 'Filmic'
    try:
        scene.view_settings.look = 'AgX - Punchy' if scene.view_settings.view_transform == 'AgX' else 'Medium High Contrast'
    except Exception:
        scene.view_settings.look = 'None'
    scene.view_settings.exposure = 0.15


def fix_window_frame_material_indices():
    """Oturma odasında Duvar_Materyal slotunda kalmış 208 alüminyum doğrama yüzünü Dograma_Materyal slotuna atar."""
    win = bpy.data.objects.get("Sag_Pencere_Cephe")
    if not win or win.type != 'MESH' or len(win.material_slots) < 2:
        return
    dograma_idx = None
    for i, s in enumerate(win.material_slots):
        if s.material and s.material.name == "Dograma_Materyal":
            dograma_idx = i
            break
    if dograma_idx is None:
        return
    bm = bmesh.new()
    bm.from_mesh(win.data)
    bm.faces.ensure_lookup_table()
    visited = set()
    reassigned = 0
    for f in bm.faces:
        if f.index in visited:
            continue
        stack = [f]
        comp = []
        while stack:
            cur = stack.pop()
            if cur.index in visited:
                continue
            visited.add(cur.index)
            comp.append(cur)
            for e in cur.edges:
                for nf in e.link_faces:
                    if nf.index not in visited:
                        stack.append(nf)
        # 26 yüzlü pahlı alüminyum profil adacıklarını Dograma_Materyal'a geçir (6 yüzlü duvar/cam hariç)
        if len(comp) >= 16 and comp[0].material_index == 0:
            for cf in comp:
                cf.material_index = dograma_idx
                reassigned += 1
    if reassigned > 0:
        bm.to_mesh(win.data)
        win.data.update()
        print(f"  [WINDOW FIX] Sag_Pencere_Cephe: {reassigned} doğrama yüzeyi antrasit Dograma_Materyal slotuna atandı.")
    bm.free()


# ---------------------------------------------------------------------------
# Ana İşlem: Oturma & Yemek Odası Yükseltme
# ---------------------------------------------------------------------------
def upgrade_scene(blend_path: str, is_living: bool, test_render_path: str = None):
    print(f"\n================ YÜKSELTİLİYOR: {os.path.basename(blend_path)} ================")
    bpy.ops.wm.open_mainfile(filepath=blend_path)
    scene = bpy.context.scene

    # Önce varsa önceki yükseltme objelerini temizle (idempotent)
    remove_existing_objects(("Luks_",))
    arch_col = ensure_collection("Luks_Mimari_ve_Dekor")

    # 1) Materyal yükseltmeleri & yeni lüks materyaller + pencere doğrama slot onarımı
    mats = upgrade_existing_materials(is_living=is_living)
    fix_window_frame_material_indices()

    # 2) Zemin (koyu ceviz parke UV) & Halı (bordürlü klasik halı UV)
    zemin = bpy.data.objects.get("Zemin")
    if zemin and zemin.type == 'MESH':
        apply_world_floor_uv(zemin, scale_xy=(0.76, 0.76))

    rug_name = "Salon_Halisi" if is_living else "Yemek_Halisi"
    rug = bpy.data.objects.get(rug_name)
    if rug and rug.type == 'MESH':
        apply_planar_rug_uv(rug)

    # 3) Arka Duvar Lüks Giydirme, Kristal Aplikler, Keten Fon Perdeler, Bahçe Manzarası & Dekor
    if is_living:
        # Duvar aynasını yeni 3.2 cm mermer panelin önüne al (çakışma önlemi)
        mirror = bpy.data.objects.get("Duvar_Aynasi")
        if mirror and mirror.location.y > -0.02:
            mirror.location.y -= 0.036

        build_luxury_feature_wall(
            arch_col,
            wall_y=2.88,
            x_min=-3.08,
            x_max=3.08,
            marble_x0=-1.62,
            marble_x1=1.12,
            z_top=3.04,
            mats=mats,
        )
        build_crystal_sconces(arch_col, [(-1.24, 1.66), (0.74, 1.66)], wall_y=2.88, mats=mats)
        build_draped_linen_curtains_and_garden(
            arch_col,
            window_x=3.28,
            curtain_x=2.92,
            y_min=-2.82,
            y_max=2.82,
            z_top=3.04,
            mats=mats,
        )
        build_living_room_decor(arch_col, mats)
    else:
        mirror = bpy.data.objects.get("Ekol_Konsol_Aynasi")
        if mirror and mirror.location.y > -0.02:
            mirror.location.y -= 0.036
        halo = bpy.data.objects.get("Ayna_Halo_Isik")
        if halo and halo.location.y > 2.57:
            halo.location.y -= 0.036

        build_luxury_feature_wall(
            arch_col,
            wall_y=2.63,
            x_min=-2.88,
            x_max=2.88,
            marble_x0=-1.36,
            marble_x1=1.36,
            z_top=3.04,
            mats=mats,
        )
        build_crystal_sconces(arch_col, [(-0.96, 1.62), (0.96, 1.62)], wall_y=2.63, mats=mats)
        build_draped_linen_curtains_and_garden(
            arch_col,
            window_x=3.08,
            curtain_x=2.72,
            y_min=-2.58,
            y_max=2.58,
            z_top=3.04,
            mats=mats,
        )
        build_dining_room_decor(arch_col, mats)

    # 4) Sıcak-soğuk katalog ışığı & kamera
    configure_warm_cool_lighting_and_camera(scene, is_living=is_living)

    # 5) Kullanılmayan veri bloklarını temizle, tüm dokuları harici göreli (//textures/ekol/) yap
    for img in bpy.data.images:
        if img.packed_file is not None:
            img.unpack(method='USE_ORIGINAL')
        if img.filepath:
            base = os.path.basename(img.filepath)
            if os.path.exists(os.path.join(TEX_DIR, base)):
                img.filepath = f"//textures/ekol/{base}"

    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_as_mainfile(filepath=blend_path, compress=True)

    # Özet doğrulama
    size_mb = os.path.getsize(blend_path) / (1024 * 1024)
    total_tris = 0
    for o in bpy.data.objects:
        if o.type == 'MESH':
            o.data.calc_loop_triangles()
            total_tris += len(o.data.loop_triangles)
    rel_ok = all((not img.filepath) or img.filepath.startswith("//textures/ekol/") for img in bpy.data.images)
    packed_cnt = sum(1 for img in bpy.data.images if img.packed_file is not None)
    print(f"  [SAVED] {blend_path} | {size_mb:.2f} MB | Tris={total_tris:,} | Images={len(bpy.data.images)} | RelOK={rel_ok} | Packed={packed_cnt}")
    for img in bpy.data.images:
        print(f"    -> {img.name:38s} | {img.filepath}")

    # 6) İstenirse hızlı CPU Cycles önizleme render'ı al (sadece görsel doğrulama için, blend'i değiştirmez)
    if test_render_path:
        scene.render.resolution_x = 1280
        scene.render.resolution_y = 720
        scene.cycles.device = 'CPU'
        scene.cycles.use_denoising = False
        scene.cycles.samples = 14
        scene.cycles.max_bounces = 3
        scene.cycles.diffuse_bounces = 2
        scene.cycles.glossy_bounces = 2
        scene.cycles.transmission_bounces = 4
        scene.cycles.transparent_max_bounces = 4
        scene.cycles.use_fast_gi = True
        scene.cycles.ao_bounces = 1
        scene.cycles.ao_bounces_render = 1
        scene.world.light_settings.ao_factor = 0.25
        scene.world.light_settings.distance = 2.0
        scene.render.filepath = test_render_path
        bpy.ops.render.render(write_still=True)
        print(f"  [PREVIEW RENDER] {test_render_path}")


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    do_preview = "--preview" in argv
    only_room = None
    if "--room" in argv:
        idx = argv.index("--room")
        if idx + 1 < len(argv):
            only_room = argv[idx + 1]

    art_dir = "/home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/5d961a9b-6b6e-4e8a-b75e-424c2a504ebd"

    if only_room in (None, "all", "oturma"):
        upgrade_scene(
            os.path.join(YAPILACAK_DIR, "ekol_oturma_odasi.blend"),
            is_living=True,
            test_render_path=os.path.join(art_dir, "luks_ekol_oturma_preview.png") if do_preview else None,
        )

    if only_room in (None, "all", "yemek"):
        upgrade_scene(
            os.path.join(YAPILACAK_DIR, "ekol_yemek_odasi.blend"),
            is_living=False,
            test_render_path=os.path.join(art_dir, "luks_ekol_yemek_preview.png") if do_preview else None,
        )


if __name__ == "__main__":
    main()
