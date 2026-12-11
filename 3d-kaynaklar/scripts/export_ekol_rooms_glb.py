"""
Ekol Oturma Odası & Ekol Yemek Odası — Web Optimize GLB (Draco) Dışa Aktarım Scripti (Blender 3.6)

Kaynaklar ve Hedefler:
- 3d-kaynaklar/models/ekol/ekol_oda_sahnesi.blend         -> public/models/ekol/ekol_oturma_odasi.glb
- 3d-kaynaklar/models/ekol/ekol_yemek_odasi_sahnesi.blend -> public/models/ekol/ekol_yemek_odasi.glb

Kurallar:
- Yalnızca 3D MESH geometrileri ve materyaller dışa aktarılır (CAMERA, LIGHT, EMPTY temizlenir).
- Parent altındaki mesh'lerin dünya dönüşümleri (Keep Transform) korunarak parent'tan ayrılır.
- Apply Modifiers aktif, ölçek (1, 1, 1) doğrulanır.
- Canlı renk/doku değişimi için ortak materyal slot isimleri korunur.
- Draco mesh sıkıştırma (seviye 6) ile web hızı optimize edilir.
- Export sonrası .glb ikili dosyası (JSON chunk) okunarak boyut, üçgen, Draco ve materyal slotları doğrulanır.
"""

import json
import os
import struct
import bpy


def inspect_glb(glb_path):
    """Dışa aktarılan .glb dosyasının JSON başlığını okuyarak kesin doğrulama yapar."""
    size_bytes = os.path.getsize(glb_path)
    with open(glb_path, "rb") as f:
        magic, version, length = struct.unpack("<4sII", f.read(12))
        if magic != b"glTF":
            raise ValueError(f"Gecersiz GLB basligi: {glb_path}")
        chunk_len, chunk_type = struct.unpack("<I4s", f.read(8))
        if chunk_type != b"JSON":
            raise ValueError(f"JSON chunk bulunamadi: {glb_path}")
        gltf = json.loads(f.read(chunk_len).decode("utf-8"))

    mats = [m.get("name", "") for m in gltf.get("materials", [])]
    nodes = gltf.get("nodes", [])
    meshes = gltf.get("meshes", [])
    cameras = gltf.get("cameras", [])
    exts = gltf.get("extensionsUsed", [])
    draco_used = "KHR_draco_mesh_compression" in exts

    # Empty node kontrolü (mesh içermeyen düğümler)
    non_mesh_nodes = [n.get("name", "") for n in nodes if "mesh" not in n]

    return {
        "size_bytes": size_bytes,
        "size_mb": size_bytes / (1024.0 * 1024.0),
        "version": version,
        "mesh_count": len(meshes),
        "node_count": len(nodes),
        "camera_count": len(cameras),
        "non_mesh_nodes": non_mesh_nodes,
        "draco_used": draco_used,
        "extensions": exts,
        "materials": mats,
    }


def prepare_and_export(blend_path, out_glb_path, material_renames=None):
    """Blend dosyasını açar, temizler, materyal slotlarını korur ve Draco GLB olarak dışa aktarır."""
    if not os.path.exists(blend_path):
        raise FileNotFoundError(f"Kaynak blend dosyasi bulunamadi: {blend_path}")

    os.makedirs(os.path.dirname(out_glb_path), exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=blend_path)
    bpy.context.view_layer.update()

    # 1) Parent (örn. Ekol_Konsol_ve_Ayna Empty) altındaki mesh'leri dünya konumlarını koruyarak ayır
    for obj in list(bpy.data.objects):
        if obj.type == 'MESH' and obj.parent is not None:
            world_mat = obj.matrix_world.copy()
            obj.parent = None
            obj.matrix_world = world_mat

    bpy.context.view_layer.update()

    # 2) CAMERA, LIGHT, EMPTY ve mesh dışı tüm yardımcı nesneleri sahneden kaldır (kaynak .blend'e dokunmadan)
    for obj in list(bpy.data.objects):
        if obj.type != 'MESH':
            bpy.data.objects.remove(obj, do_unlink=True)

    # 3) Ölçeklerin (1, 1, 1) olduğunu doğrula (farklı ölçek varsa uygula)
    for obj in bpy.data.objects:
        if obj.type == 'MESH':
            sx, sy, sz = obj.scale
            if abs(sx - 1.0) > 1e-4 or abs(sy - 1.0) > 1e-4 or abs(sz - 1.0) > 1e-4:
                bpy.ops.object.select_all(action='DESELECT')
                obj.select_set(True)
                bpy.context.view_layer.objects.active = obj
                bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

    # 4) Opsiyonel ortak materyal slot ismi uyumu (örn. yemek masası tablası -> Masa_Tabla)
    if material_renames:
        for old_name, new_name in material_renames.items():
            mat = bpy.data.materials.get(old_name)
            if mat is not None and bpy.data.materials.get(new_name) is None:
                mat.name = new_name

    # Kullanılmayan yetim materyal/data bloklarını temizle
    for mat in list(bpy.data.materials):
        if mat.users == 0:
            bpy.data.materials.remove(mat)

    # 5) Toplam üçgen sayısını hesapla (değerlendirilmiş mesh üzerinden, instanced objeler dahil)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    total_tris = 0
    unique_mesh_tris = 0
    counted_meshes = set()
    for obj in bpy.data.objects:
        if obj.type == 'MESH':
            ev = obj.evaluated_get(depsgraph)
            me = ev.to_mesh()
            me.calc_loop_triangles()
            tri_cnt = len(me.loop_triangles)
            total_tris += tri_cnt
            if obj.data.name not in counted_meshes:
                counted_meshes.add(obj.data.name)
                unique_mesh_tris += tri_cnt
            ev.to_mesh_clear()

    # 6) GLB (Draco level 6, Apply Modifiers, sadece MESH + Materyaller) dışa aktar
    bpy.ops.export_scene.gltf(
        filepath=out_glb_path,
        export_format='GLB',
        use_selection=False,
        export_apply=True,
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_materials='EXPORT',
        export_cameras=False,
        export_lights=False,
        export_extras=False,
        export_animations=False,
        export_draco_mesh_compression_enable=True,
        export_draco_mesh_compression_level=6,
        export_draco_position_quantization=14,
        export_draco_normal_quantization=10,
        export_draco_texcoord_quantization=12,
    )

    glb_info = inspect_glb(out_glb_path)
    glb_info["total_tris"] = total_tris
    glb_info["unique_mesh_tris"] = unique_mesh_tris
    return glb_info


def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    sources_root = os.path.dirname(script_dir)       # 3d-kaynaklar/
    project_root = os.path.dirname(sources_root)     # inci-home-showroom/
    models_dir = os.path.join(sources_root, "models", "ekol")
    exports_dir = os.path.join(project_root, "public", "models", "ekol")

    jobs = [
        (
            "Ekol Oturma Odasi",
            os.path.join(models_dir, "ekol_oda_sahnesi.blend"),
            os.path.join(exports_dir, "ekol_oturma_odasi.glb"),
            None,
        ),
        (
            "Ekol Yemek Odasi",
            os.path.join(models_dir, "ekol_yemek_odasi_sahnesi.blend"),
            os.path.join(exports_dir, "ekol_yemek_odasi.glb"),
            {"Yemek_Lake_Krem": "Masa_Tabla"},
        ),
    ]

    print("\n================ EKOL GLB EXPORT RAPORU ================")
    for label, src_blend, dst_glb, renames in jobs:
        info = prepare_and_export(src_blend, dst_glb, material_renames=renames)
        print(f"\n[{label}]")
        print(f"  Kaynak Blend     : {src_blend}")
        print(f"  Cikti GLB        : {dst_glb}")
        print(f"  Dosya Boyutu     : {info['size_mb']:.3f} MB ({info['size_bytes']:,} byte)")
        print(f"  Draco Sikistirma : {'AKTIF (Seviye 6)' if info['draco_used'] else 'PASIF'}")
        print(f"  Toplam Ucgen     : {info['total_tris']:,} (Benzersiz mesh: {info['unique_mesh_tris']:,})")
        print(f"  Node / Mesh      : {info['node_count']} node / {info['mesh_count']} mesh | Kamera: {info['camera_count']} | Bos/Empty Node: {info['non_mesh_nodes']}")
        print(f"  Materyal Slotlari ({len(info['materials'])} adet):")
        print(f"    {info['materials']}")
    print("\n========================================================")


if __name__ == "__main__":
    main()
