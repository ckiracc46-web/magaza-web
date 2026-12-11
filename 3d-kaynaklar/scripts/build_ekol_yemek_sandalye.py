"""
Ekol Yemek Odası — Adım 3: Ekol Yemek Sandalyesi 3D Geometri Modeli (Blender 3.6)

Referanslar: Ekol showroom yemek sandalyesi fotoğrafları.
Hedef Çıktılar:
- models/ekol_yemek/ekol_yemek_sandalye.blend (Ekol_Yemek_Sandalyesi)
- renders/ekol_yemek_sandalye_kontrol.png (ön-arka 3/4 kontrol görseli)

Anatomik Detaylar:
1. Dolgun, kalın (~11.5 cm) yuvarlatılmış oturum minderi (oturum yüksekliği 0.46 m).
2. Oturumun ~8 cm üzerinde havada duran, yanlara sarılan yarım ay / kavisli dolgun sırt yastığı.
3. Arka zeminden başlayıp oturumun dış yanından ÖNE DOĞRU eğimli yükselerek havada duran
   sırt yastığının dış kanat uçlarına yuvarlak ahşap başlıkla oturan 2 ikonik ceviz arka-yan ayak!
4. Ön oturum altından hafif dışa açılı inen 2 konik ahşap ön ayak ve oturum altı gizli taşıyıcı kayıtlar.

Standartlar:
- Birim: Metre (1.0), Ön yüz -Y, Arka yüz +Y, Zemin Z = 0.000, Pivot (0, 0, 0)
- Ölçüler: Genişlik 0.56 m (X), Derinlik 0.56 m (Y), Yükseklik 0.79 m (Z)
- Üçgen bütçesi: < 25.000 üçgen (6 sandalye kullanımında ultra hafif ~4.000 üçgen/sandalye!)
- Materyal Slotları: Yemek_Sandalye_Kumas, Yemek_Sandalye_Ahsap
"""

import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix


TARGET_WIDTH = 0.560     # X: [-0.280, +0.280]
TARGET_DEPTH = 0.560     # Y: [-0.280, +0.280]
TARGET_HEIGHT = 0.790    # Z: [ 0.000, +0.790]


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.0
    scene.unit_settings.length_unit = 'METERS'
    return scene


def make_material(name, color, metallic=0.0, roughness=0.50, specular=0.35, sheen=0.0):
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
    return mat


def create_materials():
    """Sandalye ortak dokusuz materyalleri (canlı kumaş değişimine hazır)."""
    return [
        # Sıcak kırık krem-vizon dokuma kumaş (oturum + kavisli sırt)
        make_material("Yemek_Sandalye_Kumas", (0.765, 0.730, 0.672, 1.0), metallic=0.00, roughness=0.92, specular=0.14, sheen=0.45),
        # Sıcak koyu ceviz ahşap iskelet ve ayaklar (showroom fotoğrafındaki sıcak ceviz tonu)
        make_material("Yemek_Sandalye_Ahsap", (0.115, 0.062, 0.032, 1.0), metallic=0.05, roughness=0.34, specular=0.46),
    ]


MAT_KUMAS = 0
MAT_AHSAP = 1


def catmull_rom_sample(ctrl_pts, samples_per_seg=4):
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


# ---------------------------------------------------------------------------
# Parça 1: Dolgun Yuvarlatılmış Oturum Minderi (Yemek_Sandalye_Kumas)
# ---------------------------------------------------------------------------
def build_chair_seat(bm, uv_layer):
    """
    Fotoğraftaki kalın (~11.5 cm), ön kenarı yumuşak dışbükey kavisli, arkası
    yuvarlatılmış dolgun oturum minderi (Z: 0.345 -> 0.462 m).
    """
    # Pürüzsüz yuvarlatılmış D-oturum plan konturu (genişlik ~0.465 m, derinlik ~0.46 m)
    pts = []
    # Ön hafif dışbükey kavis (-Y ~ -0.242)
    for i in range(9):
        u = (i / 8.0) * 2.0 - 1.0
        x = 0.168 * u
        y = -0.232 - 0.010 * math.cos(u * math.pi * 0.5)
        pts.append((x, y))
    # Sağ-ön köşe (r = 0.064)
    for i in range(1, 5):
        a = math.radians(-90.0 + i * (90.0 / 4.0))
        pts.append((0.168 + 0.064 * math.cos(a), -0.168 + 0.064 * math.sin(a)))
    # Sağ yan (-0.168 -> +0.060, hafifçe arkaya daralır -> uzun yan ayak dışından temizce geçer!)
    for i in range(1, 5):
        t = i / 4.0
        pts.append((0.232 - 0.014 * t, -0.168 + t * 0.228))
    # Arka yuvarlak yay (merkez (0, 0.060), rx=0.218, ry=0.162)
    for i in range(1, 13):
        a = (i / 13.0) * math.pi
        pts.append((0.218 * math.cos(a), 0.060 + 0.162 * math.sin(a)))
    # Sol yan (+0.060 -> -0.168)
    for i in range(0, 5):
        t = i / 4.0
        pts.append((-0.218 - 0.014 * t, 0.060 - t * 0.228))
    # Sol-ön köşe
    for i in range(1, 4):
        a = math.radians(180.0 + i * (90.0 / 4.0))
        pts.append((-0.168 + 0.064 * math.cos(a), -0.168 + 0.064 * math.sin(a)))

    n_p = len(pts)
    cy_mid = -0.025

    norms = []
    for i in range(n_p):
        p0 = pts[(i - 1) % n_p]
        p1 = pts[(i + 1) % n_p]
        tx, ty = p1[0] - p0[0], p1[1] - p0[1]
        L = max(math.hypot(tx, ty), 1e-6)
        norms.append((ty / L, -tx / L))

    # Dolgun yastık yan kesit profili (Z: 0.345 -> 0.452, merkez bombe -> 0.462 m)
    levels = [
        (0.345, -0.020),
        (0.354, -0.005),
        (0.375,  0.006),
        (0.405,  0.010),  # Yan dolgun bombe
        (0.432,  0.004),
        (0.448, -0.014),  # Üst şelale yuvarlatması
    ]

    rings = []
    for z, off in levels:
        ring = [bm.verts.new((pts[i][0] + norms[i][0] * off, pts[i][1] + norms[i][1] * off, z)) for i in range(n_p)]
        rings.append(ring)

    # Üst oturum yüzeyi (3 eşmerkezli halka + merkez bombe Z = 0.462 m)
    for sc, zt in [(0.74, 0.456), (0.42, 0.460), (0.16, 0.462)]:
        ring = [bm.verts.new((pts[i][0] * sc, cy_mid + (pts[i][1] - cy_mid) * sc, zt)) for i in range(n_p)]
        rings.append(ring)
    v_top = bm.verts.new((0.0, cy_mid, 0.463))

    # Alt kapanış
    bot_in = [bm.verts.new((pts[i][0] * 0.65, cy_mid + (pts[i][1] - cy_mid) * 0.65, 0.342)) for i in range(n_p)]
    v_bot = bm.verts.new((0.0, cy_mid, 0.342))

    faces = []
    for iz in range(len(rings) - 1):
        r0, r1 = rings[iz], rings[iz + 1]
        for i in range(n_p):
            inext = (i + 1) % n_p
            faces.append(bm.faces.new((r0[i], r0[inext], r1[inext], r1[i])))
    rl = rings[-1]
    for i in range(n_p):
        inext = (i + 1) % n_p
        faces.append(bm.faces.new((rl[i], rl[inext], v_top)))
    rb0 = rings[0]
    for i in range(n_p):
        inext = (i + 1) % n_p
        faces.append(bm.faces.new((rb0[inext], rb0[i], bot_in[i], bot_in[inext])))
        faces.append(bm.faces.new((bot_in[inext], bot_in[i], v_bot)))

    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    set_mat_smooth(faces, MAT_KUMAS, smooth=True)
    apply_cubic_world_uv(bm, faces, uv_layer, scale=1.0)
    return faces


# ---------------------------------------------------------------------------
# Parça 2: Havada Duran Kavisli Yarım Ay Sırt Yastığı (Yemek_Sandalye_Kumas)
# ---------------------------------------------------------------------------
def build_crescent_backrest(bm, uv_layer):
    """
    Oturumun ~8 cm üzerinde havada duran, yanlara doğru sarılarak zarifçe alçalan
    (arkada Z = 0.790 m, yan kanat uçlarında Z ~ 0.720 m) dolgun yarım ay sırt kabuğu.
    """
    # X-Y düzleminde sol yan kanattan arka ortaya, oradan sağ yan kanada kavisli omurga:
    # (x, y, z_center, half_height, half_thickness)
    # Yan kanat uçları dış yüzü X ~ ±0.252, Z: 0.545 .. 0.715 -> uzun eğimli arka-yan ayak dış yüzeyine tam oturur!
    ctrl_u = [
        (-0.219, -0.032, 0.630, 0.084, 0.033),   # Sol yan kanat ucu (dış yüz X = -0.252)
        (-0.218,  0.090, 0.648, 0.104, 0.040),
        (-0.148,  0.200, 0.664, 0.118, 0.044),
        ( 0.000,  0.238, 0.670, 0.120, 0.046),   # Arka orta zirve (Z_top = 0.790 m!)
        ( 0.148,  0.200, 0.664, 0.118, 0.044),
        ( 0.218,  0.090, 0.648, 0.104, 0.040),
        ( 0.219, -0.032, 0.630, 0.084, 0.033),   # Sağ yan kanat ucu (dış yüz X = +0.252)
    ]

    spine = catmull_rom_sample(ctrl_u, samples_per_seg=4)
    n_s = len(spine)

    tangents, normals = [], []
    for i in range(n_s):
        if i == 0:
            dx, dy = spine[1][0] - spine[0][0], spine[1][1] - spine[0][1]
        elif i == n_s - 1:
            dx, dy = spine[-1][0] - spine[-2][0], spine[-1][1] - spine[-2][1]
        else:
            dx, dy = spine[i + 1][0] - spine[i - 1][0], spine[i + 1][1] - spine[i - 1][1]
        L = max(math.hypot(dx, dy), 1e-6)
        tx, ty = dx / L, dy / L
        tangents.append((tx, ty))
        normals.append((-ty, tx))  # Dışa bakan normal

    # İki kanat ucunda pürüzsüz yuvarlak uç kubbeleri
    ext = []
    cap_d = 0.034

    x0, y0, z0, h0, r0 = spine[0]
    tx0, ty0 = tangents[0]
    nx0, ny0 = normals[0]
    for phi_deg in (78.0, 52.0, 26.0):
        phi = math.radians(phi_deg)
        s_p, c_p = math.sin(phi), math.cos(phi)
        ext.append((x0 - tx0 * cap_d * s_p, y0 - ty0 * cap_d * s_p, nx0, ny0, z0, h0 * c_p, r0 * c_p))

    for i in range(n_s):
        x, y, zc, hh, rt = spine[i]
        nx, ny = normals[i]
        ext.append((x, y, nx, ny, zc, hh, rt))

    x1, y1, z1, h1, r1 = spine[-1]
    tx1, ty1 = tangents[-1]
    nx1, ny1 = normals[-1]
    for phi_deg in (26.0, 52.0, 78.0):
        phi = math.radians(phi_deg)
        s_p, c_p = math.sin(phi), math.cos(phi)
        ext.append((x1 + tx1 * cap_d * s_p, y1 + ty1 * cap_d * s_p, nx1, ny1, z1, h1 * c_p, r1 * c_p))

    n_ring = 16
    rings = []
    for sx_c, sy_c, nx, ny, zc, hh, rt in ext:
        ring = []
        for k in range(n_ring):
            a = (k / n_ring) * math.tau
            ca, sa = math.cos(a), math.sin(a)
            er = math.copysign(abs(ca) ** 0.85, ca) * rt
            ez = math.copysign(abs(sa) ** 0.85, sa) * hh
            # Ergonomik hafif geriye yatış (~10°): üst kısım dışa/arkaya hafif yaslanır
            tilt = 0.020 * (ez / max(hh, 1e-4)) * (hh / 0.120)
            rad = er + tilt
            ring.append(bm.verts.new((sx_c + nx * rad, sy_c + ny * rad, zc + ez)))
        rings.append(ring)

    faces = []
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(n_ring):
            kn = (k + 1) % n_ring
            faces.append(bm.faces.new((r0[k], r0[kn], r1[kn], r1[k])))

    # Kutup noktalarıyla su geçirmez pürüzsüz kapatma
    for end_idx, flip in [(0, True), (-1, False)]:
        re = rings[end_idx]
        c_co = sum((v.co for v in re), Vector((0.0, 0.0, 0.0))) / len(re)
        vp = bm.verts.new(c_co)
        for k in range(n_ring):
            kn = (k + 1) % n_ring
            verts = (re[kn], re[k], vp) if flip else (re[k], re[kn], vp)
            faces.append(bm.faces.new(verts))

    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    set_mat_smooth(faces, MAT_KUMAS, smooth=True)
    apply_cubic_world_uv(bm, faces, uv_layer, scale=1.0)
    return faces


# ---------------------------------------------------------------------------
# Parça 3: İkonik Arka-Ön Eğimli Ahşap Yan Ayaklar + Kısa Ön Ayaklar + Alt Kayıt
# ---------------------------------------------------------------------------
def add_rounded_leg_tube(bm, uv_layer, p_bot, p_top, rx_bot, ry_bot, rx_top, ry_top, mat_idx,
                         dome_top=False, flatten_floor=False, segs=16):
    """Pürüzsüz yuvarlak/oval konik ahşap sandalye ayağı veya yatay kayıt."""
    v_bot = Vector(p_bot)
    v_top = Vector(p_top)
    axis = (v_top - v_bot)
    z_dir = axis.normalized()

    # Lokal kesit eksenleri (x_dir yatay eksene yakın, z_dir'e dik; yatay çubuklarda da güvenli!)
    ref = Vector((1.0, 0.0, 0.0)) if abs(z_dir.x) < 0.85 else Vector((0.0, 0.0, 1.0))
    y_dir = z_dir.cross(ref).normalized()
    x_dir = y_dir.cross(z_dir).normalized()

    t_steps = [0.00, 0.015, 0.25, 0.60, 0.94, 1.00]
    rings = []
    for t in t_steps:
        c = v_bot.lerp(v_top, t)
        rx = rx_bot * (1.0 - t) + rx_top * t
        ry = ry_bot * (1.0 - t) + ry_top * t
        sc = 0.90 if (t == 0.0 and flatten_floor) else 1.0
        ring = []
        for i in range(segs):
            a = (i / segs) * math.tau
            ca, sa = math.cos(a), math.sin(a)
            # Hafif oval-yuvarlatılmış ahşap kesit
            dx = math.copysign(abs(ca) ** 0.82, ca) * rx * sc
            dy = math.copysign(abs(sa) ** 0.82, sa) * ry * sc
            p = c + x_dir * dx + y_dir * dy
            # Sadece yere basan ayaklarda alt uç tam Z = 0.000 düzlemine düz bassın!
            if t == 0.0 and flatten_floor:
                p.z = 0.0
            ring.append(bm.verts.new(p))
        rings.append(ring)

    # Üst uç yuvarlak ahşap başlık kubbesi (sırtın dış yanına oturan görünür üst başlık!)
    if dome_top:
        for phi_deg in (30.0, 62.0):
            phi = math.radians(phi_deg)
            c = v_top + z_dir * (ry_top * 0.88 * math.sin(phi))
            sc = math.cos(phi)
            ring = []
            for i in range(segs):
                a = (i / segs) * math.tau
                ca, sa = math.cos(a), math.sin(a)
                dx = math.copysign(abs(ca) ** 0.82, ca) * rx_top * sc
                dy = math.copysign(abs(sa) ** 0.82, sa) * ry_top * sc
                ring.append(bm.verts.new(c + x_dir * dx + y_dir * dy))
            rings.append(ring)

    faces = []
    for iz in range(len(rings) - 1):
        r0, r1 = rings[iz], rings[iz + 1]
        for i in range(segs):
            inext = (i + 1) % segs
            faces.append(bm.faces.new((r0[i], r0[inext], r1[inext], r1[i])))

    fb = bm.faces.new(list(reversed(rings[0])))
    faces.append(fb)
    if dome_top:
        vp = bm.verts.new(v_top + z_dir * (ry_top * 0.94))
        rl = rings[-1]
        for i in range(segs):
            inext = (i + 1) % segs
            faces.append(bm.faces.new((rl[i], rl[inext], vp)))
    else:
        ft = bm.faces.new(rings[-1])
        faces.append(ft)

    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    set_mat_smooth(faces, mat_idx, smooth=True)
    fb.smooth = False
    if not dome_top:
        faces[-1].smooth = False
    apply_cubic_world_uv(bm, faces, uv_layer, scale=1.0)
    return faces


def build_chair_legs_and_frame(bm, uv_layer):
    """
    Showroom referans fotoğraflarına birebir uygun Ekol Yemek Sandalyesi iskeleti:
    1) Sol ve sağda ARKA zeminden (+Y) başlayıp oturumun dışından ÖNE DOĞRU (-Y) eğimli yükselerek
       havada duran sırt yastığının dış yan kanat ucuna kubbeli başlıkla oturan 2 uzun ceviz ayak!
    2) Ön oturum altından hafif dışa-öne açılı inen 2 kısa konik ön ayak.
    3) Oturum altında 4 ayağı birbirine bağlayan temiz ahşap H-şasi kayıtları.
    """
    all_faces = []

    for side in (-1, 1):
        # 1) İkonik Uzun Eğimli Arka->Sırt Yan Ayağı (Z = 0.000 -> 0.678 m, üstte yuvarlak ceviz kubbe!)
        # Arka zemin: (±0.236, +0.232, 0.000) -> Oturum dış yanına teğet -> Sırt kanat dış yüzü: (±0.260, -0.022, 0.678)
        p_rear_bot = (side * 0.236,  0.232, 0.000)
        p_rear_top = (side * 0.260, -0.022, 0.678)
        all_faces.extend(
            add_rounded_leg_tube(
                bm, uv_layer,
                p_bot=p_rear_bot,
                p_top=p_rear_top,
                rx_bot=0.013, ry_bot=0.017,
                rx_top=0.014, ry_top=0.021,
                mat_idx=MAT_AHSAP,
                dome_top=True,
                flatten_floor=True,
                segs=16,
            )
        )

        # 2) Kısa Konik Ön Ayak (Z = 0.000 -> 0.360 m, ön oturum altına sağlam bağlantı)
        p_front_bot = (side * 0.222, -0.225, 0.000)
        p_front_top = (side * 0.194, -0.165, 0.360)
        all_faces.extend(
            add_rounded_leg_tube(
                bm, uv_layer,
                p_bot=p_front_bot,
                p_top=p_front_top,
                rx_bot=0.013, ry_bot=0.015,
                rx_top=0.017, ry_top=0.019,
                mat_idx=MAT_AHSAP,
                dome_top=False,
                flatten_floor=True,
                segs=16,
            )
        )

        # 3) Yan alt bağlantı kaydı (ön ayak üstü ile uzun arka-yan ayağı Z = 0.338'de birleştirir!)
        t_join = 0.338 / 0.678
        x_join = side * (0.236 * (1.0 - t_join) + 0.260 * t_join)
        y_join = 0.232 * (1.0 - t_join) + (-0.022) * t_join
        all_faces.extend(
            add_rounded_leg_tube(
                bm, uv_layer,
                p_bot=(side * 0.196, -0.165, 0.338),
                p_top=(x_join,        y_join, 0.338),
                rx_bot=0.012, ry_bot=0.014,
                rx_top=0.012, ry_top=0.014,
                mat_idx=MAT_AHSAP,
                dome_top=False,
                flatten_floor=False,
                segs=10,
            )
        )

    # Ön ve arka enine alt kayıtlar (oturum altında temiz çapraz mukavemet)
    t_join = 0.338 / 0.678
    x_rear_bar = 0.236 * (1.0 - t_join) + 0.260 * t_join
    y_rear_bar = 0.232 * (1.0 - t_join) + (-0.022) * t_join
    for y_r, hx_r in [(-0.165, 0.194), (y_rear_bar, x_rear_bar - 0.004)]:
        mat = Matrix.Translation((0.0, y_r, 0.338)) @ Matrix.Diagonal((hx_r * 2.0, 0.030, 0.024, 1.0))
        ret = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
        fs = list({f for v in ret["verts"] for f in v.link_faces})
        set_mat_smooth(fs, MAT_AHSAP, smooth=False)
        apply_cubic_world_uv(bm, fs, uv_layer, scale=1.0)
        all_faces.extend(fs)

    return all_faces


# ---------------------------------------------------------------------------
# Ana Sandalye Birleştirme ve Kayıt
# ---------------------------------------------------------------------------
def build_ekol_yemek_sandalye():
    scene = clear_scene()
    materials = create_materials()

    col = bpy.data.collections.new("Ekol_Yemek_Sandalyesi")
    scene.collection.children.link(col)

    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")

    build_chair_seat(bm, uv)
    build_crescent_backrest(bm, uv)
    build_chair_legs_and_frame(bm, uv)

    # Hedef boyutlara (0.56 x 0.56 x 0.79 m) ve tam alt-orta pivot (0, 0, 0)'a hizala
    bm.verts.ensure_lookup_table()
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    sx = TARGET_WIDTH / (max(xs) - min(xs))
    sy = TARGET_DEPTH / (max(ys) - min(ys))
    sz = TARGET_HEIGHT / (max(zs) - min(zs))
    mid_x = 0.5 * (min(xs) + max(xs))
    mid_y = 0.5 * (min(ys) + max(ys))
    min_z = min(zs)
    for v in bm.verts:
        v.co.x = (v.co.x - mid_x) * sx
        v.co.y = (v.co.y - mid_y) * sy
        v.co.z = (v.co.z - min_z) * sz

    bm.normal_update()
    mesh = bpy.data.meshes.new("Ekol_Yemek_Sandalyesi_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    mesh.use_auto_smooth = True
    mesh.auto_smooth_angle = math.radians(52.0)
    mesh.validate(verbose=False)

    obj = bpy.data.objects.new("Ekol_Yemek_Sandalyesi", mesh)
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
    seat_zs = [c.z for c in coords if -0.10 <= c.x <= 0.10 and -0.12 <= c.y <= 0.06 and 0.40 <= c.z <= 0.50]
    return {
        "verts": len(mesh.vertices),
        "polys": len(mesh.polygons),
        "tris": len(mesh.loop_triangles),
        "size": (max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)),
        "seat_h": max(seat_zs) if seat_zs else 0.0,
        "z_bounds": (min(zs), max(zs)),
        "mats": [s.material.name for s in obj.material_slots if s.material],
    }


def render_kontrol(scene, out_png, out_rear_png=None):
    os.makedirs(os.path.dirname(out_png), exist_ok=True)
    temp_objs, temp_mats = [], []

    bpy.ops.mesh.primitive_plane_add(size=8.0, location=(0.0, 0.0, 0.0))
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
        ("Key",  ( 1.6, -1.8, 2.0), 165.0, 1.5),
        ("Fill", (-1.8, -1.4, 1.5),  85.0, 1.8),
        ("Rim",  ( 0.0,  1.8, 1.7), 110.0, 1.6),
    ]:
        ld = bpy.data.lights.new(lname, 'AREA')
        ld.energy = energy
        ld.size = size
        lo = bpy.data.objects.new(lname, ld)
        lo.location = loc
        lo.rotation_euler = (Vector((0.0, 0.0, 0.42)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        scene.collection.objects.link(lo)
        temp_objs.append(lo)

    cd = bpy.data.cameras.new("_TempCam")
    cd.lens = 50.0
    co = bpy.data.objects.new("_TempCam", cd)
    scene.collection.objects.link(co)
    scene.camera = co
    temp_objs.append(co)

    scene.render.engine = 'BLENDER_EEVEE'
    scene.eevee.taa_render_samples = 36
    scene.eevee.use_gtao = True
    scene.eevee.gtao_distance = 0.28
    scene.eevee.use_soft_shadows = True
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 960
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'Filmic'
    scene.view_settings.look = 'None'

    # 1) Ön-yan 3/4 açı (tüm ayaklar ve kavisli sırt kadrajda tam görünür!)
    cam1 = Vector((1.48, -1.58, 1.00))
    co.location = cam1
    co.rotation_euler = (Vector((0.0, 0.0, 0.39)) - cam1).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = out_png
    bpy.ops.render.render(write_still=True)

    # 2) Arka-yan 3/4 açı (referans fotoğraftaki sırt + arka-yan eğimli ayak görünümü!)
    if out_rear_png:
        os.makedirs(os.path.dirname(out_rear_png), exist_ok=True)
        cam2 = Vector((-1.50, 1.50, 1.02))
        co.location = cam2
        co.rotation_euler = (Vector((0.0, 0.0, 0.39)) - cam2).to_track_quat('-Z', 'Y').to_euler()
        scene.render.filepath = out_rear_png
        bpy.ops.render.render(write_still=True)

    for o in temp_objs:
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.worlds.remove(world, do_unlink=True)
    for m in temp_mats:
        bpy.data.materials.remove(m, do_unlink=True)


def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(script_dir)
    out_blend = os.path.join(project_root, "models", "ekol_yemek", "ekol_yemek_sandalye.blend")
    out_render = os.path.join(project_root, "renders", "ekol_yemek_sandalye_kontrol.png")
    os.makedirs(os.path.dirname(out_blend), exist_ok=True)

    out_rear = None
    if "--" in sys.argv:
        extra = sys.argv[sys.argv.index("--") + 1:]
        if "--rear-render" in extra:
            idx = extra.index("--rear-render")
            if idx + 1 < len(extra):
                out_rear = extra[idx + 1]

    scene, obj = build_ekol_yemek_sandalye()
    bpy.ops.wm.save_as_mainfile(filepath=out_blend)

    if "--skip-render" not in sys.argv:
        render_kontrol(scene, out_render, out_rear_png=out_rear)

    st = get_stats(obj)
    print("=== EKOL YEMEK SANDALYESI RAPORU ===")
    print(f"Blend Dosyasi   : {out_blend}")
    print(f"Kontrol Gorseli : {out_render}")
    print(f"Ucgen Sayisi    : {st['tris']} (Limit: < 25000)")
    print(f"Boyutlar (m)    : {st['size'][0]:.4f} x {st['size'][1]:.4f} x {st['size'][2]:.4f}")
    print(f"Oturum Yukseklik: {st['seat_h']:.4f} m")
    print(f"Z Sinirlari     : {st['z_bounds'][0]:.4f} .. {st['z_bounds'][1]:.4f}")
    print(f"Materyal Slotlar: {st['mats']}")
    print("====================================")


if __name__ == "__main__":
    main()
