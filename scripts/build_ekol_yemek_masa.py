"""
Ekol Yemek Odası — Adım 2: Ekol Yemek Masası 3D Geometri Modeli (Blender 3.6)

Referanslar: Ekol showroom yemek masası (kapalı ve orta füme bronz ekli açık) fotoğrafları.
Hedef Çıktılar:
- models/ekol_yemek/ekol_yemek_masa.blend (Ekol_Yemek_Masasi)
- renders/ekol_yemek_masa_kontrol.png (ön çapraz 3/4 kontrol görseli)

Standartlar:
- Birim: Metre (1.0), Ön yüz -Y, Arka yüz +Y, Zemin Z = 0.000, Pivot (0, 0, 0)
- Ölçüler: Genişlik 2.05 m (X), Derinlik 0.98 m (Y), Yükseklik 0.77 m (Z)
- Üçgen bütçesi: < 25.000 üçgen
- Ortak Materyal Slotları (Ekol Konsol ile aynı isim/tonlar):
  Yemek_Lake_Krem, Yemek_Ust_Bronz, Yemek_Metal_Bronz
"""

import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix


TARGET_WIDTH = 2.050     # X: [-1.025, +1.025]
TARGET_DEPTH = 0.980     # Y: [-0.490, +0.490]
TARGET_HEIGHT = 0.770    # Z: [ 0.000, +0.770]


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.0
    scene.unit_settings.length_unit = 'METERS'
    return scene


def make_material(name, color, metallic=0.0, roughness=0.40, specular=0.50):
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
    return mat


def create_materials():
    """Ekol Konsol ile birebir aynı ortak dokusuz yemek odası materyal slotları."""
    return [
        make_material("Yemek_Lake_Krem",   (0.755, 0.708, 0.635, 1.0), metallic=0.00, roughness=0.22, specular=0.58),
        make_material("Yemek_Ust_Bronz",   (0.165, 0.112, 0.072, 1.0), metallic=0.40, roughness=0.14, specular=0.75),
        make_material("Yemek_Metal_Bronz", (0.220, 0.150, 0.092, 1.0), metallic=0.58, roughness=0.32, specular=0.52),
    ]


MAT_KREM = 0
MAT_UST_BRONZ = 1
MAT_BRONZ = 2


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


def add_beveled_slab_segment(bm, uv_layer, x0, x1, hy, r_left, r_right, z_bot, z_top, mat_idx, segs_corner=8):
    """
    Üst tabla dilimi (sol kanat, orta füme bronz ek veya sağ kanat) üretir.
    Kenar profili referans fotoğraftaki gibi üstü yumuşak yuvarlatılmış,
    alt kenarı zarif içeri pahlı (undercut chamfer) modern masa tablasıdır!
    İç birleşim kenarlarında Y profili kesintisiz birebir hizalıdır (0 basamak!).
    """
    # 2D dış kontur (CCW): her nokta (x, y, nx_out, ny_out, is_seam_x)
    pts = []
    corners = [
        (x1 - r_right, -(hy - r_right), r_right, -math.pi * 0.5, 0.0,           +1.0, -1.0),
        (x1 - r_right,  (hy - r_right), r_right,  0.0,           math.pi * 0.5, +1.0, +1.0),
        (x0 + r_left,   (hy - r_left),  r_left,   math.pi * 0.5, math.pi,       -1.0, +1.0),
        (x0 + r_left,  -(hy - r_left),  r_left,   math.pi,       math.pi * 1.5, -1.0, -1.0),
    ]

    for cx, cy, r, a0, a1, sx_c, sy_c in corners:
        if r <= 0.004:
            ax = x1 if sx_c > 0 else x0
            ay = -hy if sy_c < 0 else hy
            # Birleşim köşesi: Y yönünde tam dış kenar ofseti (ny = sy_c), X yönünde ince derz pahı (nx = sx_c)
            pts.append((ax, ay, sx_c, sy_c, True))
        else:
            for k in range(segs_corner):
                a = a0 + (a1 - a0) * (k / (segs_corner - 1))
                ca, sa = math.cos(a), math.sin(a)
                pts.append((cx + r * ca, cy + r * sa, ca, sa, False))

    n_p = len(pts)
    h = z_top - z_bot
    # Profil istasyonları: (z, outer_offset, seam_x_offset)
    prof = [
        (z_bot,            -0.015,  0.0000),  # Alt içe pahlı kenar (undercut)
        (z_bot + h * 0.32, -0.006,  0.0000),
        (z_bot + h * 0.65,  0.000,  0.0000),  # En geniş orta-üst hat
        (z_top - 0.006,    -0.001,  0.0000),
        (z_top - 0.002,    -0.004, -0.0008),
        (z_top,            -0.009, -0.0016),  # Üst yumuşak yuvarlatılmış kenar + 1.6 mm ince derz
    ]

    rings = []
    for z, off, seam_ox in prof:
        ring = []
        for px, py, nx, ny, is_seam in pts:
            if is_seam:
                # Y tamamen dış kenarla aynı hizada kalır -> krem ve bronz arasında 0 basamak!
                vx = px + nx * seam_ox
                vy = py + ny * off
            else:
                vx = px + nx * off
                vy = py + ny * off
            ring.append(bm.verts.new((vx, vy, z)))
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


def add_splayed_prism_leg(bm, uv_layer, p_bot, p_top, sx_bot, sy_bot, sx_top, sy_top, mat_idx):
    """
    Altından üstüne doğru hafif genişleyen, köşeleri yumuşak pahlı heykelsi
    bronz yemek masası ayağı üretir (Z = 0.000 tam düz zemin teması!).
    """
    v_bot = Vector(p_bot)
    v_top = Vector(p_top)

    # Pahlı dikdörtgen kesit (12 noktalı yumuşak köşeli dikdörtgen)
    def chamfer_rect_pts(hx, hy, cr):
        cr = min(cr, hx * 0.45, hy * 0.45)
        pts = []
        corners = [
            ( hx - cr, -(hy - cr), -math.pi * 0.5, 0.0),
            ( hx - cr,  (hy - cr),  0.0,           math.pi * 0.5),
            (-(hx - cr), (hy - cr), math.pi * 0.5, math.pi),
            (-(hx - cr), -(hy - cr), math.pi,      math.pi * 1.5),
        ]
        for cx, cy, a0, a1 in corners:
            for k in range(3):
                a = a0 + (a1 - a0) * (k / 2.0)
                pts.append((cx + cr * math.cos(a), cy + cr * math.sin(a)))
        return pts

    z_fracs = [0.00, 0.01, 0.15, 0.55, 0.90, 1.00]
    rings = []
    for t in z_fracs:
        c = v_bot.lerp(v_top, t)
        sx = sx_bot * (1.0 - t) + sx_top * t
        sy = sy_bot * (1.0 - t) + sy_top * t
        sc = 0.94 if t == 0.0 else 1.0
        pts = chamfer_rect_pts(sx * 0.5 * sc, sy * 0.5 * sc, cr=0.009)
        ring = [bm.verts.new((c.x + px, c.y + py, c.z)) for (px, py) in pts]
        rings.append(ring)

    n_r = len(rings[0])
    faces = []
    for iz in range(len(rings) - 1):
        r0 = rings[iz]
        r1 = rings[iz + 1]
        for i in range(n_r):
            inext = (i + 1) % n_r
            faces.append(bm.faces.new((r0[i], r0[inext], r1[inext], r1[i])))

    fb = bm.faces.new(list(reversed(rings[0])))
    ft = bm.faces.new(rings[-1])
    faces.extend([fb, ft])

    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    set_mat_smooth(faces, mat_idx, smooth=True)
    fb.smooth = False
    ft.smooth = False
    apply_cubic_world_uv(bm, faces, uv_layer, scale=1.0)
    return faces


def add_beveled_bar(bm, uv_layer, center, size, mat_idx, bevel=0.004):
    prev_faces = set(bm.faces)
    mat = Matrix.Translation(center) @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
    verts = ret["verts"]
    edges = list({e for v in verts for e in v.link_edges})
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=2, profile=0.5, affect='EDGES', clamp_overlap=True)
    bm.faces.ensure_lookup_table()
    faces = [f for f in bm.faces if f not in prev_faces]
    bm.normal_update()
    set_mat_smooth(faces, mat_idx, smooth=True)
    apply_cubic_world_uv(bm, faces, uv_layer, scale=1.0)
    return faces


# ---------------------------------------------------------------------------
# Ana Yemek Masası Modeli
# ---------------------------------------------------------------------------
def build_ekol_yemek_masa():
    scene = clear_scene()
    materials = create_materials()

    col = bpy.data.collections.new("Ekol_Yemek_Masasi")
    scene.collection.children.link(col)

    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")

    # 1) Üst Tabla (Z: 0.726 -> 0.770 m, 4.4 cm zarif undercut pahlı profil)
    # Sol krem kanat + Orta füme-bronz açılır yaprak + Sağ krem kanat (Fotoğraf 2'ye birebir!)
    z_top = 0.770
    z_bot = 0.726
    hy = 0.490
    r_c = 0.068

    # Sol krem lake tabla kanadı: X in [-1.025, -0.171]
    add_beveled_slab_segment(bm, uv, -1.025, -0.171, hy, r_left=r_c, r_right=0.0, z_bot=z_bot, z_top=z_top, mat_idx=MAT_KREM)
    # Orta füme-bronz açılır orta şerit: X in [-0.170, +0.170] (34 cm genişlik, tam aynı kesit ve yükseklik!)
    add_beveled_slab_segment(bm, uv, -0.170,  0.170, hy, r_left=0.0, r_right=0.0, z_bot=z_bot, z_top=z_top, mat_idx=MAT_UST_BRONZ)
    # Sağ krem lake tabla kanadı: X in [+0.171, +1.025]
    add_beveled_slab_segment(bm, uv,  0.171,  1.025, hy, r_left=0.0, r_right=r_c, z_bot=z_bot, z_top=z_top, mat_idx=MAT_KREM)

    # 2) Alt Taşıyıcı Bronz Kasnak / Şasi Çerçevesi (Z: 0.668 -> 0.728 m, fotoğrafta net görünen bronz çerçeve)
    # Ön ve arka uzun taşıyıcı kirişler
    add_beveled_bar(bm, uv, (0.0, -0.352, 0.698), (1.60, 0.044, 0.058), MAT_BRONZ, bevel=0.004)
    add_beveled_bar(bm, uv, (0.0,  0.352, 0.698), (1.60, 0.044, 0.058), MAT_BRONZ, bevel=0.004)
    # Sol ve sağ kısa baş kirişleri
    add_beveled_bar(bm, uv, (-0.785, 0.0, 0.698), (0.048, 0.71, 0.058), MAT_BRONZ, bevel=0.004)
    add_beveled_bar(bm, uv, ( 0.785, 0.0, 0.698), (0.048, 0.71, 0.058), MAT_BRONZ, bevel=0.004)
    # Orta açılır ray mekanizma destek kirişi (gizli alt destek)
    add_beveled_bar(bm, uv, (0.0, 0.0, 0.710), (1.52, 0.24, 0.032), MAT_BRONZ, bevel=0.003)

    # 3) 4 Adet Dışa Açılı Heykelsi Saten Bronz Ayak (Z = 0.000 -> 0.728 m)
    # Fotoğraf 1 & 2'deki güçlü, köşeleri yumuşak pahlı dışa eğimli (A-frame) bronz ayaklar
    for sx in (-1, 1):
        for sy in (-1, 1):
            p_bot = (sx * 0.870, sy * 0.390, 0.000)
            p_top = (sx * 0.785, sy * 0.350, 0.728)
            add_splayed_prism_leg(
                bm, uv,
                p_bot=p_bot, p_top=p_top,
                sx_bot=0.068, sy_bot=0.048,
                sx_top=0.092, sy_top=0.058,
                mat_idx=MAT_BRONZ,
            )

    # 4) Kısa Kenarlarda Ayakları Bağlayan İmza Yatay Bronz Kayıt Çıtası (Z = 0.596 m, Fotoğraf 1 & 2!)
    for sx in (-1, 1):
        # Z = 0.596 hizasında ayağın X/Y konumu: t = 0.596 / 0.728 = 0.8187
        t_bar = 0.596 / 0.728
        x_bar = sx * (0.870 * (1.0 - t_bar) + 0.785 * t_bar)
        y_leg = 0.390 * (1.0 - t_bar) + 0.350 * t_bar
        add_beveled_bar(bm, uv, (x_bar, 0.0, 0.596), (0.038, y_leg * 1.96, 0.038), MAT_BRONZ, bevel=0.004)

    # Kesin boyut ve Z = 0.000 hizalama
    bm.verts.ensure_lookup_table()
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    sx_f = TARGET_WIDTH / (max(xs) - min(xs))
    sy_f = TARGET_DEPTH / (max(ys) - min(ys))
    sz_f = TARGET_HEIGHT / (max(zs) - min(zs))
    mid_x = 0.5 * (min(xs) + max(xs))
    mid_y = 0.5 * (min(ys) + max(ys))
    min_z = min(zs)
    for v in bm.verts:
        v.co.x = (v.co.x - mid_x) * sx_f
        v.co.y = (v.co.y - mid_y) * sy_f
        v.co.z = (v.co.z - min_z) * sz_f

    bm.normal_update()
    mesh = bpy.data.meshes.new("Ekol_Yemek_Masasi_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    mesh.use_auto_smooth = True
    mesh.auto_smooth_angle = math.radians(48.0)
    mesh.validate(verbose=False)

    obj = bpy.data.objects.new("Ekol_Yemek_Masasi", mesh)
    obj.location = (0.0, 0.0, 0.0)
    col.objects.link(obj)
    for m in materials:
        obj.data.materials.append(m)

    return scene, obj


def get_stats(obj):
    mesh = obj.data
    mesh.calc_loop_triangles()
    coords = [obj.matrix_world @ v.co for v in mesh.vertices]
    xs, ys, zs = [c.x for c in coords], [c.y for c in coords], [c.z for c in coords]
    return {
        "verts": len(mesh.vertices),
        "polys": len(mesh.polygons),
        "tris": len(mesh.loop_triangles),
        "size": (max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)),
        "z_bounds": (min(zs), max(zs)),
        "mats": [s.material.name for s in obj.material_slots if s.material],
    }


def render_kontrol(scene, out_png):
    os.makedirs(os.path.dirname(out_png), exist_ok=True)
    temp_objs, temp_mats = [], []

    bpy.ops.mesh.primitive_plane_add(size=12.0, location=(0.0, 0.0, 0.0))
    fl = bpy.context.active_object
    fm = make_material("_TempFloorMat", (0.78, 0.76, 0.72, 1.0), roughness=0.75)
    fl.data.materials.append(fm)
    temp_objs.append(fl)
    temp_mats.append(fm)

    world = bpy.data.worlds.new("_TempWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.76, 0.76, 0.78, 1.0)
    bg.inputs["Strength"].default_value = 0.55

    for lname, loc, energy, size in [
        ("Key",  ( 2.4, -2.6, 2.6), 240.0, 2.2),
        ("Fill", (-2.6, -2.0, 2.0), 115.0, 2.5),
        ("Rim",  ( 0.0,  2.6, 2.2), 130.0, 2.2),
    ]:
        ld = bpy.data.lights.new(lname, 'AREA')
        ld.energy = energy
        ld.size = size
        lo = bpy.data.objects.new(lname, ld)
        lo.location = loc
        lo.rotation_euler = (Vector((0.0, 0.0, 0.45)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        scene.collection.objects.link(lo)
        temp_objs.append(lo)

    cd = bpy.data.cameras.new("_TempCam")
    cd.lens = 45.0
    co = bpy.data.objects.new("_TempCam", cd)
    cam_loc = Vector((-2.32, -2.52, 1.44))
    co.location = cam_loc
    co.rotation_euler = (Vector((0.0, 0.0, 0.40)) - cam_loc).to_track_quat('-Z', 'Y').to_euler()
    scene.collection.objects.link(co)
    scene.camera = co
    temp_objs.append(co)

    scene.render.engine = 'BLENDER_EEVEE'
    scene.eevee.taa_render_samples = 36
    scene.eevee.use_gtao = True
    scene.eevee.gtao_distance = 0.35
    scene.eevee.use_soft_shadows = True
    scene.eevee.use_ssr = True
    scene.render.resolution_x = 1440
    scene.render.resolution_y = 960
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'Filmic'
    scene.view_settings.look = 'None'

    scene.render.filepath = out_png
    bpy.ops.render.render(write_still=True)

    for o in temp_objs:
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.worlds.remove(world, do_unlink=True)
    for m in temp_mats:
        bpy.data.materials.remove(m, do_unlink=True)


def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(script_dir)
    out_blend = os.path.join(project_root, "models", "ekol_yemek", "ekol_yemek_masa.blend")
    out_render = os.path.join(project_root, "renders", "ekol_yemek_masa_kontrol.png")
    os.makedirs(os.path.dirname(out_blend), exist_ok=True)

    scene, obj = build_ekol_yemek_masa()
    bpy.ops.wm.save_as_mainfile(filepath=out_blend)

    if "--skip-render" not in sys.argv:
        render_kontrol(scene, out_render)

    st = get_stats(obj)
    print("=== EKOL YEMEK MASASI RAPORU ===")
    print(f"Blend Dosyasi   : {out_blend}")
    print(f"Kontrol Gorseli : {out_render}")
    print(f"Ucgen Sayisi    : {st['tris']} (Limit: < 25000)")
    print(f"Boyutlar (m)    : {st['size'][0]:.4f} x {st['size'][1]:.4f} x {st['size'][2]:.4f}")
    print(f"Z Sinirlari     : {st['z_bounds'][0]:.4f} .. {st['z_bounds'][1]:.4f}")
    print(f"Materyal Slotlar: {st['mats']}")
    print("================================")


if __name__ == "__main__":
    main()
