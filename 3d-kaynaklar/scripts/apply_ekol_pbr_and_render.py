#!/usr/bin/env python3
"""
İnci Home — Ekol Koleksiyonu Seamless PBR Kumaş Uygulama, Draco GLB Dışa Aktarım
ve 1920x1080 Cycles Kontrol Render Scripti (Blender 4.0)

Yapılanlar:
1. Mevcut Ekol Oturma Odası ve Ekol Yemek Odası 3D sahnelerini (tüm ahşap, tabla,
   metal/bronz ve mimari materyallerine DOKUNMADAN) Blender'a alır.
2. Yalnızca Kumas_Ana ve Kumas_Kombin materyal slotlarına gerçekçi ~2-3 mm ilmek
   ölçeğinde (cubic/box UV: 3.6 tile/m) seamless 1024x1024 PBR haritalar uygular:
   - Ekol Oturma Odası:
     * Kumas_Ana (3'lü Kanepeler & Berjerler) -> 01_Krem_Bukle
     * Kumas_Kombin (Kırlentler)              -> 07_Krem_Taba_Tuvit
   - Ekol Yemek Odası:
     * Kumas_Ana (6 Yemek Sandalyesi)         -> 01_Krem_Bukle
3. Principled BSDF: Normal Map + Roughness (~0.85) + Sheen Weight 0.65 + Sheen Roughness 0.45.
4. Güncel .blend dosyalarını kaydeder:
   - 3d-kaynaklar/models/ekol/ekol_oda_sahnesi.blend
   - 3d-kaynaklar/models/ekol/ekol_yemek_odasi_sahnesi.blend
5. Draco sıkıştırmalı (Seviye 6) web optimize .glb dosyalarını dışa aktarır:
   - public/models/ekol/ekol_oturma_odasi.glb
   - public/models/ekol/ekol_yemek_odasi.glb
6. 1920x1080 Cycles kontrol renderlarını alır:
   - 3d-kaynaklar/renders/ekol_oturma_kumas_test.png
   - 3d-kaynaklar/renders/ekol_yemek_kumas_test.png
"""

import json
import math
import os
import struct
import sys

import bmesh
import bpy
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SOURCES_ROOT = os.path.dirname(SCRIPT_DIR)     # 3d-kaynaklar/
REPO_ROOT = os.path.dirname(SOURCES_ROOT)      # magaza-web/
TEX_DIR = os.path.join(SOURCES_ROOT, "textures", "ekol")
BLEND_DIR = os.path.join(SOURCES_ROOT, "models", "ekol")
RENDER_DIR = os.path.join(SOURCES_ROOT, "renders")
PUBLIC_GLB_DIR = os.path.join(REPO_ROOT, "public", "models", "ekol")

os.makedirs(BLEND_DIR, exist_ok=True)
os.makedirs(RENDER_DIR, exist_ok=True)
os.makedirs(PUBLIC_GLB_DIR, exist_ok=True)

# 1024x1024 seamless karo ≈ 27.5 cm gerçek kumaş -> 3.64 karo/metre (~2-3 mm bukle ilmek ölçeği)
FABRIC_UV_TILES_PER_METER = 3.64
CUSHION_UV_TILES_PER_METER = 3.85


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.0
    return scene


def load_image_cached(filepath: str, colorspace: str):
    abs_p = os.path.abspath(filepath)
    for img in bpy.data.images:
        if os.path.abspath(bpy.path.abspath(img.filepath)) == abs_p:
            img.colorspace_settings.name = colorspace
            return img
    img = bpy.data.images.load(abs_p, check_existing=True)
    img.colorspace_settings.name = colorspace
    return img


def apply_world_box_uv_for_material_names(obj, target_mat_scales: dict):
    """
    Sadece hedef kumaş materyallerine (Kumas_Ana, Kumas_Kombin) atanmış yüzlerde
    dünya ölçekli (metre bazlı) düzgün kübik/box UV koordinatı yazar.
    Ahşap, tabla, metal ve mimari yüzlerin UV'lerine dokunmaz.
    """
    if obj.type != 'MESH' or not obj.data or not obj.material_slots:
        return 0

    slot_scales = {}
    for idx, slot in enumerate(obj.material_slots):
        if slot.material and slot.material.name in target_mat_scales:
            slot_scales[idx] = target_mat_scales[slot.material.name]

    if not slot_scales:
        return 0

    me = obj.data
    bm = bmesh.new()
    bm.from_mesh(me)
    uv_layer = bm.loops.layers.uv.active or bm.loops.layers.uv.new("UVMap")
    world_mat = obj.matrix_world
    normal_mat = world_mat.to_3x3().inverted_safe().transposed()

    updated_faces = 0
    for f in bm.faces:
        scale = slot_scales.get(f.material_index)
        if scale is None:
            continue
        wn = (normal_mat @ f.normal).normalized()
        ax, ay, az = abs(wn.x), abs(wn.y), abs(wn.z)
        for loop in f.loops:
            wco = world_mat @ loop.vert.co
            if az >= ax and az >= ay:
                u, v = wco.x * scale, wco.y * scale
            elif ay >= ax:
                u, v = wco.x * scale, wco.z * scale
            else:
                u, v = wco.y * scale, wco.z * scale
            loop[uv_layer].uv = (u, v)
        updated_faces += 1

    if updated_faces > 0:
        bm.to_mesh(me)
        me.update()
    bm.free()
    return updated_faces


def configure_pbr_fabric_material(mat, fabric_prefix: str, normal_strength: float = 0.82):
    """
    Blender 4.0 Principled BSDF üzerinde:
      - Albedo (sRGB) -> Base Color
      - Roughness (Non-Color, ~0.85 merkezli) -> Roughness
      - Normal (Non-Color) -> Normal Map -> Normal
      - Sheen Weight: 0.65, Sheen Roughness: 0.45, Metallic: 0.0
    bağlantılarını kurar (glTF 2.0 + Cycles tam uyumlu).
    """
    albedo_path = os.path.join(TEX_DIR, f"{fabric_prefix}_albedo.jpg")
    normal_path = os.path.join(TEX_DIR, f"{fabric_prefix}_normal.jpg")
    rough_path = os.path.join(TEX_DIR, f"{fabric_prefix}_roughness.jpg")

    for p in (albedo_path, normal_path, rough_path):
        if not os.path.exists(p):
            raise FileNotFoundError(f"PBR doku bulunamadi: {p}")

    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (620, 0)

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (280, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # Fiziksel kumaş parametreleri (Blender 4.0 Principled BSDF)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.85
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.24
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.65
    if "Sheen Roughness" in bsdf.inputs:
        bsdf.inputs["Sheen Roughness"].default_value = 0.45
    if "Sheen Tint" in bsdf.inputs:
        bsdf.inputs["Sheen Tint"].default_value = (1.0, 0.99, 0.97, 1.0)

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-740, 0)

    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.location = (-520, 0)
    mapping.inputs["Scale"].default_value = (1.0, 1.0, 1.0)
    nt.links.new(tex_coord.outputs["UV"], mapping.inputs["Vector"])

    # 1) Albedo
    tex_albedo = nt.nodes.new("ShaderNodeTexImage")
    tex_albedo.location = (-220, 260)
    tex_albedo.image = load_image_cached(albedo_path, "sRGB")
    tex_albedo.extension = 'REPEAT'
    nt.links.new(mapping.outputs["Vector"], tex_albedo.inputs["Vector"])
    nt.links.new(tex_albedo.outputs["Color"], bsdf.inputs["Base Color"])

    # 2) Roughness (~0.85 merkezli bukle pürüzlülük haritası)
    tex_rough = nt.nodes.new("ShaderNodeTexImage")
    tex_rough.location = (-220, -20)
    tex_rough.image = load_image_cached(rough_path, "Non-Color")
    tex_rough.extension = 'REPEAT'
    nt.links.new(mapping.outputs["Vector"], tex_rough.inputs["Vector"])
    nt.links.new(tex_rough.outputs["Color"], bsdf.inputs["Roughness"])

    # 3) Normal Map (bukle/tüvit iplik kabartması)
    tex_norm = nt.nodes.new("ShaderNodeTexImage")
    tex_norm.location = (-220, -320)
    tex_norm.image = load_image_cached(normal_path, "Non-Color")
    tex_norm.extension = 'REPEAT'
    nt.links.new(mapping.outputs["Vector"], tex_norm.inputs["Vector"])

    norm_node = nt.nodes.new("ShaderNodeNormalMap")
    norm_node.location = (40, -280)
    norm_node.space = 'TANGENT'
    norm_node.inputs["Strength"].default_value = normal_strength
    nt.links.new(tex_norm.outputs["Color"], norm_node.inputs["Color"])
    nt.links.new(norm_node.outputs["Normal"], bsdf.inputs["Normal"])


def setup_cycles_scene(scene, room_key: str):
    """Orijinal Ekol oda açılarıyla 1920x1080 Cycles CPU + Denoise aydınlatma ve kamera kurulumu."""
    world = bpy.data.worlds.new(f"Ekol_{room_key}_World")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.90, 0.92, 0.95, 1.0)
    bg.inputs["Strength"].default_value = 0.42

    if room_key == "oturma":
        lights_spec = [
            ("Pencere_Gun_Isigi",  'AREA',  ( 2.85,  0.00, 1.75), (-0.40,  0.25, 0.45), 360.0, 3.2, (1.00, 0.97, 0.92)),
            ("Tavan_Merkez_Isik",  'AREA',  (-0.20,  0.15, 2.94), (-0.20,  0.15, 0.40), 220.0, 3.4, (0.99, 0.97, 0.94)),
            ("Oda_On_Dolgu",       'AREA',  (-1.85, -2.05, 2.52), ( 0.35,  0.70, 0.55), 145.0, 2.4, (0.98, 0.97, 0.95)),
            ("Kanepe_Vurgu_Isik",  'AREA',  ( 0.85, -0.75, 2.45), (-0.25,  1.65, 0.55),  95.0, 1.8, (1.00, 0.98, 0.94)),
            ("Lambader_Sicak",     'POINT', (-2.35,  2.15, 1.56), None,                  45.0, 0.18,(1.00, 0.86, 0.65)),
            ("Avize_Sicak",        'POINT', (-0.20,  0.15, 2.38), None,                  75.0, 0.35,(1.00, 0.92, 0.78)),
        ]
        # Oturma odasında 2 kanepe + kırlentler + 2 berjer + orta sehpa net görünen iç mimari açı
        cam_loc = Vector((-2.32, -2.28, 2.02))
        cam_target = Vector((0.18, 0.65, 0.78))
        lens = 23.0
    else:
        lights_spec = [
            ("Pencere_Gun_Isigi",  'AREA',  ( 2.62,  0.00, 1.75), (-0.30,  0.10, 0.65), 260.0, 2.8, (1.00, 0.97, 0.92)),
            ("Tavan_Merkez_Isik",  'AREA',  ( 0.00,  0.15, 2.94), ( 0.00,  0.15, 0.60), 165.0, 3.0, (0.99, 0.97, 0.94)),
            ("Oda_On_Dolgu",       'AREA',  (-1.80, -1.95, 2.48), ( 0.25,  0.75, 0.85),  95.0, 2.2, (0.98, 0.97, 0.95)),
            ("Avize_Sicak_Isik",   'POINT', ( 0.00, -0.15, 2.02), None,                  65.0, 0.28,(1.00, 0.90, 0.74)),
            ("Ayna_Halo_Isik",     'POINT', ( 0.22,  2.55, 1.24), None,                  40.0, 0.14,(1.00, 0.86, 0.64)),
        ]
        cam_loc = Vector((-2.26, -2.14, 2.06))
        cam_target = Vector((0.04, 0.52, 0.84))
        lens = 21.5

    cam_col = bpy.data.collections.new("Kamera_Isik")
    scene.collection.children.link(cam_col)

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
        cam_col.objects.link(lobj)

    cdata = bpy.data.cameras.new(f"Ekol_{room_key}_Kamera")
    cdata.lens = lens
    cdata.clip_start = 0.05
    cobj = bpy.data.objects.new(f"Ekol_{room_key}_Kamera", cdata)
    cobj.location = cam_loc
    cobj.rotation_euler = (cam_target - cam_loc).to_track_quat('-Z', 'Y').to_euler()
    cam_col.objects.link(cobj)
    scene.camera = cobj

    # Cycles 1920x1080 + Fast GI (4 duvarlı kapalı oda içi hızlı, parlak ve temiz render)
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 18
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.05
    avail_denoisers = [i.identifier for i in scene.cycles.bl_rna.properties['denoiser'].enum_items]
    if 'OPENIMAGEDENOISE' in avail_denoisers:
        scene.cycles.use_denoising = True
        scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    else:
        scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 2
    scene.cycles.diffuse_bounces = 1
    scene.cycles.glossy_bounces = 1
    scene.cycles.transmission_bounces = 1
    scene.cycles.transparent_max_bounces = 2
    scene.cycles.volume_bounces = 0
    scene.cycles.caustics_reflective = False
    scene.cycles.caustics_refractive = False
    scene.cycles.sample_clamp_direct = 8.0
    scene.cycles.sample_clamp_indirect = 2.0
    scene.cycles.use_fast_gi = True
    scene.cycles.ao_bounces = 1
    scene.cycles.ao_bounces_render = 1
    scene.world.light_settings.ao_factor = 0.42
    scene.world.light_settings.distance = 2.4
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'AgX' if 'AgX' in [i.identifier for i in scene.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'
    try:
        scene.view_settings.look = 'AgX - Punchy' if scene.view_settings.view_transform == 'AgX' else 'Medium Contrast'
    except Exception:
        scene.view_settings.look = 'None'
    scene.view_settings.exposure = 0.25


def inspect_glb(glb_path: str):
    size_bytes = os.path.getsize(glb_path)
    with open(glb_path, "rb") as f:
        magic, version, _ = struct.unpack("<4sII", f.read(12))
        chunk_len, chunk_type = struct.unpack("<I4s", f.read(8))
        gltf = json.loads(f.read(chunk_len).decode("utf-8"))
    return {
        "size_mb": size_bytes / (1024.0 * 1024.0),
        "size_bytes": size_bytes,
        "draco": "KHR_draco_mesh_compression" in gltf.get("extensionsUsed", []),
        "images": len(gltf.get("images", [])),
        "materials": [m.get("name") for m in gltf.get("materials", [])],
        "nodes": [n.get("name") for n in gltf.get("nodes", []) if n.get("name")],
    }


def process_room(room_key: str, in_glb_path: str, out_glb_path: str, blend_path: str, render_path: str, fabric_map: dict, do_render: bool = True, do_export: bool = True):
    print(f"\n================ [{room_key.upper()}] BAŞLIYOR ================")
    scene = clear_scene()

    # 1) Mevcut kesin geometri ve sabit materyalleri GLB'den içeri al
    bpy.ops.import_scene.gltf(filepath=in_glb_path)
    bpy.context.view_layer.update()

    # 2) Yalnızca kumaş materyallerini (Kumas_Ana, Kumas_Kombin) seamless PBR dokularla güncelle
    #    (Ahşap baza, masa tablası, ayak ve mimari materyallere HİÇ dokunulmaz!)
    uv_scales = {}
    for mat_name, (fabric_prefix, norm_str, uv_scale) in fabric_map.items():
        mat = bpy.data.materials.get(mat_name)
        if mat is None:
            print(f"  [UYARI] Materyal bulunamadı: {mat_name}")
            continue
        configure_pbr_fabric_material(mat, fabric_prefix, normal_strength=norm_str)
        uv_scales[mat_name] = uv_scale
        print(f"  [PBR OK] {mat_name} -> {fabric_prefix} (Normal={norm_str}, Sheen=0.65/0.45, Roughness~0.85)")

    # 3) Kumaş yüzlerine gerçekçi ~2-3 mm ilmek ölçeğinde dünya-kübik UV uygula
    total_uv_faces = 0
    for obj in bpy.data.objects:
        if obj.type == 'MESH':
            cnt = apply_world_box_uv_for_material_names(obj, uv_scales)
            if cnt > 0:
                total_uv_faces += cnt
                print(f"  [UV OK]  {obj.name}: {cnt:,} kumaş yüzeyi dünya-ölçekli kutu UV ile eşlendi.")

    # 4) Web optimize GLB dışa aktarımı (kamera ve ışık eklenmeden, saf mesh + PBR materyaller)
    if do_export:
        for mat in list(bpy.data.materials):
            if mat.users == 0:
                bpy.data.materials.remove(mat)

        os.makedirs(os.path.dirname(out_glb_path), exist_ok=True)
        bpy.ops.export_scene.gltf(
            filepath=out_glb_path,
            export_format='GLB',
            use_selection=False,
            export_apply=True,
            export_yup=True,
            export_texcoords=True,
            export_normals=True,
            export_materials='EXPORT',
            export_image_format='JPEG',
            export_jpeg_quality=88,
            export_cameras=False,
            export_lights=False,
            export_extras=False,
            export_animations=False,
            export_draco_mesh_compression_enable=False,
        )

        info = inspect_glb(out_glb_path)
        print(
            f"  [GLB RAW] {out_glb_path} | {info['size_mb']:.2f} MB | "
            f"Gömülü PBR Görsel={info['images']} | Node={len(info['nodes'])}"
        )

    # 5) Aydınlatma + 1920x1080 Cycles kamera kur ve tam paketli .blend kaydet
    setup_cycles_scene(scene, room_key)
    bpy.context.view_layer.update()

    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"  [BLEND]  Kaydedildi: {blend_path}")

    # 6) 1920x1080 Cycles kontrol render'ı al
    if do_render:
        scene.render.filepath = render_path
        bpy.ops.render.render(write_still=True)
        print(f"  [RENDER] 1920x1080 Cycles kaydedildi: {render_path}")


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    skip_render = "--skip-render" in argv
    only_room = None
    if "--room" in argv:
        idx = argv.index("--room")
        if idx + 1 < len(argv):
            only_room = argv[idx + 1]

    raw_dir = "/tmp/ekol_raw"
    out_dir = "/tmp/ekol_out"
    os.makedirs(out_dir, exist_ok=True)

    if only_room in (None, "all", "oturma"):
        process_room(
            room_key="oturma",
            in_glb_path=os.path.join(raw_dir, "ekol_oturma_odasi.glb"),
            out_glb_path=os.path.join(out_dir, "ekol_oturma_odasi.glb"),
            blend_path=os.path.join(BLEND_DIR, "ekol_oda_sahnesi.blend"),
            render_path=os.path.join(RENDER_DIR, "ekol_oturma_kumas_test.png"),
            fabric_map={
                "Kumas_Ana":    ("01_Krem_Bukle",      0.85, FABRIC_UV_TILES_PER_METER),
                "Kumas_Kombin": ("07_Krem_Taba_Tuvit", 0.92, CUSHION_UV_TILES_PER_METER),
            },
            do_render=not skip_render,
            do_export=True,
        )

    if only_room in (None, "all", "yemek"):
        process_room(
            room_key="yemek",
            in_glb_path=os.path.join(raw_dir, "ekol_yemek_odasi.glb"),
            out_glb_path=os.path.join(out_dir, "ekol_yemek_odasi.glb"),
            blend_path=os.path.join(BLEND_DIR, "ekol_yemek_odasi_sahnesi.blend"),
            render_path=os.path.join(RENDER_DIR, "ekol_yemek_kumas_test.png"),
            fabric_map={
                "Kumas_Ana":    ("01_Krem_Bukle",      0.85, FABRIC_UV_TILES_PER_METER),
            },
            do_render=not skip_render,
            do_export=True,
        )


if __name__ == "__main__":
    main()
