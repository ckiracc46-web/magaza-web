"""
Ekol Oturma Odası — Adım 1: Ekol 3'lü Koltuk Geometri Modeli (Blender 3.6)

Revizyon (4 Geometrik Düzeltme):
1. Kalın, dolgun rulo C-kolçaklar + oyuğu tam dolduran tam bombeli silindirik kapsül (Ahsap_Baza)
2. Öne uzanan belirgin bombeli 2'li oturma minderi + minderin gerisinde kalan ince zarif alt baza çıtası
3. Ortası şişkin/dolgun, kenarları dikiş hattıyla incelen ve köşeleri yumuşak bükümlü 2 kırlent
4. Üst omuz geçişi tamamen pürüzsüz, çıkıntısız tek parça dolgun yuvarlatılmış 2'li sırt minderleri

Çıktılar:
- models/ekol/ekol_uclu.blend (dokusuz, düz renk ayrımlı temiz geometri)
- renders/ekol_uclu_kontrol.png (ön çapraz 3/4 kontrol görseli)
"""

import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler


# ---------------------------------------------------------------------------
# Sabitler ve Hedef Ölçüler (Metre)
# ---------------------------------------------------------------------------
TARGET_WIDTH = 2.350     # X: [-1.175, +1.175]
TARGET_DEPTH = 0.980     # Y: [-0.490, +0.490] (ön -Y, arka +Y)
TARGET_HEIGHT = 0.800    # Z: [ 0.000, +0.800]

MATERIAL_NAMES = [
    "Kumas_Ana",
    "Kumas_Kombin",
    "Ahsap_Baza",
    "Ayak_Materyal",
]

MAT_ANA = 0
MAT_KOMBIN = 1
MAT_BAZA = 2
MAT_AYAK = 3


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
    """4 zorunlu ortak materyal slotunu dokusuz düz renk ayrımıyla oluşturur."""
    specs = [
        ("Kumas_Ana",     (0.865, 0.845, 0.805, 1.0), 0.00, 0.92, 0.12, 0.35),
        ("Kumas_Kombin",  (0.730, 0.682, 0.618, 1.0), 0.00, 0.90, 0.12, 0.30),
        ("Ahsap_Baza",    (0.305, 0.222, 0.150, 1.0), 0.45, 0.36, 0.50, 0.00),
        ("Ayak_Materyal", (0.205, 0.148, 0.100, 1.0), 0.72, 0.28, 0.55, 0.00),
    ]

    mats = []
    for name, color, metallic, roughness, specular, sheen in specs:
        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = color
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = specular
        elif "Specular" in bsdf.inputs:
            bsdf.inputs["Specular"].default_value = specular
        if "Sheen Weight" in bsdf.inputs:
            bsdf.inputs["Sheen Weight"].default_value = sheen
        elif "Sheen" in bsdf.inputs:
            bsdf.inputs["Sheen"].default_value = sheen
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


def catmull_rom_sample(ctrl_pts, samples_per_seg=3):
    """Kontrol noktaları üzerinde C1 pürüzsüz eğri örnekler."""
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


def create_superellipsoid_grid(
    bm,
    uv_layer,
    mat_idx,
    nx,
    ny,
    nz,
    size_xyz,
    center_xyz,
    rx,
    ry,
    rz,
    deform_fn=None,
    uv_scale=1.0,
):
    """
    Kübik topolojili, köşeleri ve kenarları yumuşak (rounded box) organik
    minder/gövde geometrisi üretir. Tamamen quad tabanlıdır.
    """
    sx, sy, sz = size_xyz
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    cx, cy, cz = center_xyz

    rx = min(rx, hx * 0.98)
    ry = min(ry, hy * 0.98)
    rz = min(rz, hz * 0.98)

    vert_map = {}

    def param_axis(i, n):
        t = (i / n) * 2.0 - 1.0
        return 0.72 * t + 0.28 * math.sin(t * math.pi * 0.5)

    def rounded_point(px, py, pz):
        x = px * hx
        y = py * hy
        z = pz * hz

        ix = max(-(hx - rx), min(hx - rx, x))
        iy = max(-(hy - ry), min(hy - ry, y))
        iz = max(-(hz - rz), min(hz - rz, z))

        dx = (x - ix) / max(rx, 1e-6)
        dy = (y - iy) / max(ry, 1e-6)
        dz = (z - iz) / max(rz, 1e-6)
        d = math.sqrt(dx * dx + dy * dy + dz * dz)
        if d > 1e-6:
            dx /= d
            dy /= d
            dz /= d

        vx = ix + dx * rx
        vy = iy + dy * ry
        vz = iz + dz * rz

        if deform_fn is not None:
            vx, vy, vz = deform_fn(vx, vy, vz, px, py, pz)

        return Vector((cx + vx, cy + vy, cz + vz))

    def get_v(ix, iy, iz):
        key = (ix, iy, iz)
        v = vert_map.get(key)
        if v is None:
            px = param_axis(ix, nx)
            py = param_axis(iy, ny)
            pz = param_axis(iz, nz)
            v = bm.verts.new(rounded_point(px, py, pz))
            vert_map[key] = v
        return v

    new_faces = []

    for ix in range(nx):
        for iy in range(ny):
            f_top = bm.faces.new((
                get_v(ix, iy, nz),
                get_v(ix + 1, iy, nz),
                get_v(ix + 1, iy + 1, nz),
                get_v(ix, iy + 1, nz),
            ))
            f_bot = bm.faces.new((
                get_v(ix, iy + 1, 0),
                get_v(ix + 1, iy + 1, 0),
                get_v(ix + 1, iy, 0),
                get_v(ix, iy, 0),
            ))
            new_faces.extend((f_top, f_bot))

    for ix in range(nx):
        for iz in range(nz):
            f_front = bm.faces.new((
                get_v(ix, 0, iz),
                get_v(ix + 1, 0, iz),
                get_v(ix + 1, 0, iz + 1),
                get_v(ix, 0, iz + 1),
            ))
            f_back = bm.faces.new((
                get_v(ix + 1, ny, iz),
                get_v(ix, ny, iz),
                get_v(ix, ny, iz + 1),
                get_v(ix + 1, ny, iz + 1),
            ))
            new_faces.extend((f_front, f_back))

    for iy in range(ny):
        for iz in range(nz):
            f_left = bm.faces.new((
                get_v(0, iy + 1, iz),
                get_v(0, iy, iz),
                get_v(0, iy, iz + 1),
                get_v(0, iy + 1, iz + 1),
            ))
            f_right = bm.faces.new((
                get_v(nx, iy, iz),
                get_v(nx, iy + 1, iz),
                get_v(nx, iy + 1, iz + 1),
                get_v(nx, iy, iz + 1),
            ))
            new_faces.extend((f_right, f_left))

    bm.normal_update()
    set_face_mat_and_smooth(new_faces, mat_idx, smooth=True)
    apply_cubic_world_uv(bm, new_faces, uv_layer, scale=uv_scale)
    return list(vert_map.values()), new_faces


# ---------------------------------------------------------------------------
# Düzeltme 1A: Kalın, Dolgun Yuvarlak Rulo C-Kolçaklar (Kumas_Ana)
# ---------------------------------------------------------------------------
def build_c_wrap_armrest(bm, uv_layer, side=1):
    """
    Et kalınlığı artırılmış, tamamen yuvarlak rulo formunda C-kavisli kolçak:
    - Üst kemer, dış yan duvar ve alt taban boyunca dolgun kalın rulo hacmi.
    - Keskin köşe ve düz şerit görünümü tamamen kaldırıldı.
    - Alt rulo kıvrımı Z = 0.000 zeminine tam ve geniş oturur.
    - Ön dikey yuva (X in [0.920, 1.062], Z in [0.072, 0.484]) bombeli bronz
      kapsülü sıfır boşlukla sıkıca sarar.
    """
    # Sağ kolçak için (X > 0) kalın dolgun Catmull-Rom C-omurgası: (x, z, r_out, r_in)
    # Dış kenar max X = 1.175, üst max Z ~ 0.618, zemin Z = 0.000
    ctrl_spine = [
        # 1) Üst-iç dolgun yuvarlak rulo (oturum üstüne yumuşakça oturur)
        (0.896, 0.470, 0.084, 0.032),
        (0.932, 0.508, 0.106, 0.030),
        (0.996, 0.514, 0.108, 0.030),   # Üst tepe (Z_top ~ 0.622, iç yuva Z ~ 0.484)
        # 2) Kalın kavisli üst-dış omuz ve dolgun yuvarlak dış yan gövde
        (1.060, 0.476, 0.096, 0.028),
        (1.088, 0.390, 0.086, 0.027),   # İç yuva X ~ 1.061
        (1.090, 0.285, 0.085, 0.027),   # En dış bombe: 1.090 + 0.085 = 1.175
        # 3) Geniş kavisli, yumuşak oval ön-alt yay (sivri alt köşe tamamen ovalleştirildi)
        (1.070, 0.188, 0.084, 0.026),   # Dış yan erkenden geniş oval kavise döner
        (1.032, 0.114, 0.082, 0.025),   # Geniş yarıçaplı, dolgun alt-dış oval omuz
        (0.984, 0.082, 0.082, 0.024),   # Dolgun oval zemin rulosu: Z_min = 0.000, iç yuva Z ~ 0.106
        (0.934, 0.102, 0.076, 0.024),   # Kapsül altından simetrik yumuşak oval yükseliş
        (0.904, 0.158, 0.064, 0.023),   # Oturum yan alt köşesine pürüzsüz dolgun birleşim
    ]

    spine = catmull_rom_sample(ctrl_spine, samples_per_seg=3)
    spine = [(x, max(z, r_out), r_out, r_in) for (x, z, r_out, r_in) in spine]

    n_s = len(spine)
    tangents = []
    normals = []
    arc_s = [0.0]

    for i in range(n_s):
        if i == 0:
            dx = spine[1][0] - spine[0][0]
            dz = spine[1][1] - spine[0][1]
        elif i == n_s - 1:
            dx = spine[-1][0] - spine[-2][0]
            dz = spine[-1][1] - spine[-2][1]
        else:
            dx = spine[i + 1][0] - spine[i - 1][0]
            dz = spine[i + 1][1] - spine[i - 1][1]
        L = max(math.hypot(dx, dz), 1e-6)
        tx, tz = dx / L, dz / L
        tangents.append((tx, tz))
        normals.append((-tz, tx))
        if i > 0:
            arc_s.append(arc_s[-1] + math.hypot(spine[i][0] - spine[i - 1][0],
                                                spine[i][1] - spine[i - 1][1]))

    hy_base = 0.490
    ry_base = 0.118  # Derin, dolgun rulo ön/arka yuvarlatma

    def stadium_ring(r_out, r_in, hy_loc, ry_loc, sx_c, sz_c):
        """
        Ön yarıda (-Y) bronz kapsülü saran derin C-yuvasını korur;
        arka yüzde (+Y) ise referans arka fotoğraftaki gibi KESİNTİSİZ,
        OYUKSZ, TAM DOLU pürüzsüz yuvarlak kolçak arka yüzeyi oluşturur!
        """
        pts = []
        ry_clamped = min(ry_loc, hy_loc * 0.88)
        y_straight = hy_loc - ry_clamped

        def asym_n(cos_a):
            return (r_out * cos_a) if cos_a >= 0.0 else (r_in * cos_a)

        # 1) Ön rulo yay (-Y): a = 0 -> pi (orijinal derin C-yuvası)
        n_arc = 7
        for k in range(n_arc):
            a = math.pi * (k / (n_arc - 1))
            no = asym_n(math.cos(a))
            yo = -y_straight - ry_clamped * math.sin(a)
            pts.append((no, yo, 0.0))  # 3. eleman: arka-dolu karışım ağırlığı (0 = normal C-profil)

        # 2) İç yan (-n): önden arkaya geçiş (arka kısım koltuk içinde gizli)
        n_mid = 3
        for k in range(1, n_mid):
            t = k / n_mid
            yo = -y_straight + 2.0 * y_straight * t
            # Arkaya yaklaştıkça iç noktayı yavaşça dolu arka merkeze çek
            rear_blend = smoothstep(0.35, 1.0, t)
            pts.append((-r_in, yo, rear_blend))

        # 3) Arka tam dolu yüz (+Y):
        #    k = 0..3 (a = pi -> 1.5*pi): arka iç yarı -> oyuk bırakmadan düz-bombeli
        #    arka yüz boyunca (0.915, 0.285) merkezinden dış omurga sırtına akar!
        #    k = 3..6 (a = 1.5*pi -> 2*pi): arka-dış köşe yuvarlatması (kesintisiz kavis)
        for k in range(n_arc):
            a = math.pi + math.pi * (k / (n_arc - 1))
            if k < 3:
                # k=0 -> merkez (1.0), k=1 -> 0.65, k=2 -> 0.30 (pürüzsüz dışbükey arka kapak)
                w_close = (3 - k) / 3.0
                # Arka kapak hafif dışbükey (+0.486 .. +0.490)
                yo = hy_loc - 0.008 * (w_close ** 1.6)
                pts.append((0.0, yo, w_close))
            else:
                no = asym_n(math.cos(a))
                yo = y_straight - ry_clamped * math.sin(a)
                pts.append((no, yo, 0.0))

        # 4) Dış yan (+n): önden arkaya kesintisiz pürüzsüz dış duvar
        for k in range(1, n_mid):
            t = k / n_mid
            pts.append((r_out, y_straight - 2.0 * y_straight * t, 0.0))

        return pts

    # 3B tam yuvarlak kubbe uç kapatmaları (sıfır keskin kenar)
    extended_stations = []

    x0, z0, ro0, ri0 = spine[0]
    tx0, tz0 = tangents[0]
    nx0, nz0 = normals[0]
    r_cap0 = 0.55 * ro0 + 0.45 * ri0
    for phi_deg in (76.0, 52.0, 26.0):
        phi = math.radians(phi_deg)
        s_phi = math.sin(phi)
        c_phi = math.cos(phi)
        cx = x0 - tx0 * (r_cap0 * s_phi)
        cz = z0 - tz0 * (r_cap0 * s_phi)
        hy_loc = hy_base - (1.0 - c_phi) * 0.062
        ry_loc = ry_base * (0.45 + 0.55 * c_phi)
        extended_stations.append((cx, cz, nx0, nz0, ro0 * c_phi, ri0 * c_phi, hy_loc, ry_loc, -r_cap0 * s_phi))

    for i in range(n_s):
        x, z, ro, ri = spine[i]
        nx, nz = normals[i]
        # Alt yayda (Z < 0.255) ön kenarı sivrilmeden yumuşak oval bir yayla hafifçe geriye yuvarla
        bottom_oval_w = 1.0 - smoothstep(0.082, 0.255, z)
        hy_loc = hy_base - 0.024 * (bottom_oval_w ** 1.35)
        ry_loc = ry_base * (1.0 + 0.26 * bottom_oval_w)
        extended_stations.append((x, z, nx, nz, ro, ri, hy_loc, ry_loc, arc_s[i]))

    x1, z1, ro1, ri1 = spine[-1]
    tx1, tz1 = tangents[-1]
    nx1, nz1 = normals[n_s - 1]
    r_cap1 = 0.55 * ro1 + 0.45 * ri1
    for phi_deg in (26.0, 52.0, 76.0):
        phi = math.radians(phi_deg)
        s_phi = math.sin(phi)
        c_phi = math.cos(phi)
        cx = x1 + tx1 * (r_cap1 * s_phi)
        cz = z1 + tz1 * (r_cap1 * s_phi)
        hy_loc = (hy_base - 0.018) - (1.0 - c_phi) * 0.056
        ry_loc = (ry_base * 1.18) * (0.45 + 0.55 * c_phi)
        extended_stations.append((cx, cz, nx1, nz1, ro1 * c_phi, ri1 * c_phi, hy_loc, ry_loc, arc_s[-1] + r_cap1 * s_phi))

    rings = []
    ring_uv_v = None
    # Arka yüzün tamamen kapandığı iç merkez noktası (arka kasa birleşim hizası)
    rear_center_x = 0.915
    rear_center_z = 0.285

    for sx_c, sz_c, nx, nz, r_out, r_in, hy_loc, ry_loc, s_arc in extended_stations:
        st_pts = stadium_ring(r_out, r_in, hy_loc, ry_loc, sx_c, sz_c)
        if ring_uv_v is None:
            ring_uv_v = [0.0]
            for k in range(1, len(st_pts) + 1):
                p0 = st_pts[k - 1]
                p1 = st_pts[k % len(st_pts)]
                ring_uv_v.append(ring_uv_v[-1] + math.hypot(p1[0] - p0[0], p1[1] - p0[1]))

        ring = []
        for no, yo, w_close in st_pts:
            y_norm = abs(yo) / hy_base
            top_w = smoothstep(0.32, 0.54, sz_c)
            z_crown_drop = 0.015 * (y_norm ** 2.6) * top_w
            side_w = smoothstep(0.98, 1.10, sx_c)
            x_side_taper = 0.008 * (y_norm ** 2.8) * side_w

            x_raw = sx_c + nx * no - x_side_taper
            z_raw = max(0.0, sz_c + nz * no - z_crown_drop)

            if w_close > 0.0:
                x = x_raw * (1.0 - w_close) + rear_center_x * w_close
                z = z_raw * (1.0 - w_close) + rear_center_z * w_close
            else:
                x = x_raw
                z = z_raw

            v = bm.verts.new((side * x, yo, z))
            ring.append(v)
        rings.append((s_arc, ring))

    n_k = len(rings[0][1])
    new_faces = []

    for i in range(len(rings) - 1):
        s0, r0_v = rings[i]
        s1, r1_v = rings[i + 1]
        for k in range(n_k):
            kn = (k + 1) % n_k
            if side > 0:
                verts = (r0_v[k], r0_v[kn], r1_v[kn], r1_v[k])
                uvs = [(s0, ring_uv_v[k]), (s0, ring_uv_v[kn]), (s1, ring_uv_v[kn]), (s1, ring_uv_v[k])]
            else:
                verts = (r0_v[kn], r0_v[k], r1_v[k], r1_v[kn])
                uvs = [(s0, ring_uv_v[kn]), (s0, ring_uv_v[k]), (s1, ring_uv_v[k]), (s1, ring_uv_v[kn])]
            f = bm.faces.new(verts)
            for loop, uv in zip(f.loops, uvs):
                loop[uv_layer].uv = uv
            new_faces.append(f)

    # Su geçirmez pürüzsüz kubbe uç kapatmaları (sıfır delik / sıfır pinç)
    for end_idx, flip in [(0, True), (-1, False)]:
        _, r_end = rings[end_idx]
        center_co = sum((v.co for v in r_end), Vector((0.0, 0.0, 0.0))) / len(r_end)
        v_pole = bm.verts.new(center_co)
        for k in range(n_k):
            kn = (k + 1) % n_k
            verts = (r_end[kn], r_end[k], v_pole) if (flip == (side > 0)) else (r_end[k], r_end[kn], v_pole)
            f = bm.faces.new(verts)
            apply_cubic_world_uv(bm, [f], uv_layer, scale=1.0)
            new_faces.append(f)

    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=new_faces)
    set_face_mat_and_smooth(new_faces, MAT_ANA, smooth=True)

    # İç dolgu bloğu: sadece kapsülün arkasındaki iç boşluğu kapatır (arka yüzden dışarı taşmaz)
    _, core_faces = create_superellipsoid_grid(
        bm,
        uv_layer,
        MAT_ANA,
        nx=5,
        ny=7,
        nz=6,
        size_xyz=(0.150, 0.620, 0.400),
        center_xyz=(side * 0.985, 0.030, 0.278),
        rx=0.035,
        ry=0.050,
        rz=0.045,
        deform_fn=None,
        uv_scale=1.0,
    )
    return new_faces + core_faces


# ---------------------------------------------------------------------------
# Düzeltme 1B: Tam Bombeli Silindirik Bronz Kapsül (Ahsap_Baza)
# ---------------------------------------------------------------------------
def build_arm_bronze_insert(bm, uv_layer, side=1):
    """
    Kolçak önündeki dikey yuvayı tam genişlikte dolduran, düz levha yerine
    ön yüzü dışa doğru yarım-silindirik yuvarlak/bombeli ve üst-alt uçları
    kubbe formlu gerçek kapsül silindir.
    """
    # Gerçek dikey kapsül (yarım küre alt/üst kubbe + tam bombeli silindir gövde)
    # X: [0.916, 1.066] -> genişlik 0.150 m (r_x = 0.075 m), oyuğu tam doldurur!
    # Z: [0.066, 0.494] -> yükseklik 0.428 m
    # Y: ön bombe -0.484 m'ye kadar dışa doğru yumuşak yuvarlak şişer
    cx = side * 0.991
    cy = -0.396
    cz = 0.294
    rx = 0.078    # Yatay yarıçap (genişlik 15.6 cm — oyuğu sıfır boşlukla doldurur)
    ry = 0.092    # Ön-arka derinlik yarıçapı (dışa doğru tam bombeli silindir)
    rz_dome = 0.066
    h_cyl = 0.264  # Toplam Z = 0.264 + 2*0.066 = 0.396 m -> Z in [0.096, 0.492], kalın oval alt yuvaya sıfır oturur

    n_theta = 24
    # Z profilleri: alt kubbe (5 adım) + gövde (4 adım) + üst kubbe (5 adım)
    z_levels = []
    # Alt yarım kubbe (-90° -> 0°)
    for i in range(6):
        phi = math.radians(-90.0 + i * (90.0 / 5.0))
        z_levels.append((-h_cyl * 0.5 + rz_dome * math.sin(phi), math.cos(phi)))
    # Dikey silindir gövde
    for i in range(1, 5):
        t = i / 5.0
        z_levels.append((-h_cyl * 0.5 + h_cyl * t, 1.0))
    # Üst yarım kubbe (0° -> +90°)
    for i in range(6):
        phi = math.radians(i * (90.0 / 5.0))
        z_levels.append((h_cyl * 0.5 + rz_dome * math.sin(phi), math.cos(phi)))

    # Kutup noktaları (alt ve üst kubbe tepe noktası)
    v_bot = bm.verts.new((cx, cy, cz + z_levels[0][0]))
    v_top = bm.verts.new((cx, cy, cz + z_levels[-1][0]))

    rings = []
    for z_off, rad_scale in z_levels[1:-1]:
        ring = []
        for j in range(n_theta):
            a = (j / n_theta) * math.tau
            ca = math.cos(a)
            sa = math.sin(a)
            # Ön yüzde (sa < 0 -> -Y) tam bombeli dolgun silindir,
            # yan omuzlarda hafif süperelips dolgunluk (p=1.75)
            sx_e = math.copysign(abs(ca) ** 0.88, ca)
            sy_e = math.copysign(abs(sa) ** 0.88, sa)
            x = cx + rx * rad_scale * sx_e
            y = cy + ry * rad_scale * sy_e
            z = cz + z_off
            ring.append(bm.verts.new((x, y, z)))
        rings.append(ring)

    cap_faces = []
    # Alt kubbe fan (v_bot -> rings[0])
    r0 = rings[0]
    for j in range(n_theta):
        jn = (j + 1) % n_theta
        cap_faces.append(bm.faces.new((v_bot, r0[jn], r0[j])))

    # Gövde ve kubbe halkaları
    for iz in range(len(rings) - 1):
        ra = rings[iz]
        rb = rings[iz + 1]
        for j in range(n_theta):
            jn = (j + 1) % n_theta
            cap_faces.append(bm.faces.new((ra[j], ra[jn], rb[jn], rb[j])))

    # Üst kubbe fan (rings[-1] -> v_top)
    rl = rings[-1]
    for j in range(n_theta):
        jn = (j + 1) % n_theta
        cap_faces.append(bm.faces.new((rl[j], rl[jn], v_top)))

    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=cap_faces)
    set_face_mat_and_smooth(cap_faces, MAT_BAZA, smooth=True)
    apply_cubic_world_uv(bm, cap_faces, uv_layer, scale=1.0)
    return cap_faces


# ---------------------------------------------------------------------------
# Düzeltme 2A: Öne Uzanan Belirgin Bombeli 2'li Oturma Minderleri (Kumas_Ana)
# ---------------------------------------------------------------------------
def build_seat_cushion(bm, uv_layer, side=1):
    """
    Ön yüzü alt baza çıtasının üstünde öne doğru uzanan, hem üst hem de ön
    yüzeyinde belirgin dolgun döşeme şişkinliği (bombe) bulunan 2 parçalı
    yekpare oturma minderi.
    """
    # X: ±0.005 .. ±0.925 (genişlik 0.920 m, kapsülün iç yüzüne sıfır yaslanır)
    # Y: -0.486 (ön, baza çıtasının 2.2 cm önünde!) -> +0.295 (sırt altı)
    # Z: 0.120 (baza üstü) -> 0.440 (belirgin üst bombe ile)
    width = 0.924
    cx = side * (0.005 + width * 0.5)  # ±0.467 -> dış kenar ±0.929
    depth = 0.786                       # Y: -0.488 -> +0.298
    cy = -0.095
    height = 0.298                      # Z: 0.120 -> 0.418 (+0.024 bombe = ~0.442 m)
    cz = 0.269

    def seat_deform(vx, vy, vz, px, py, pz):
        crown_x = math.cos(px * math.pi * 0.5) ** 0.65
        crown_y = math.cos(py * math.pi * 0.5) ** 0.62

        # 1) Belirgin üst döşeme şişkinliği (bombe +2.5 cm)
        if pz > 0:
            vz += 0.025 * crown_x * crown_y * (pz ** 1.05)
            # Üst-ön kenarda yumuşak şelale (waterfall) geçişi
            if py < -0.42:
                t_front = smoothstep(-0.42, -1.0, py)
                vz -= 0.018 * t_front * (pz ** 1.4)
                vy -= 0.010 * math.sin(t_front * math.pi) * pz

        # 2) Belirgin ön yüz döşeme bombesi (+1.8 cm) ve alt ön yüzün baza üstünde
        #    dolgun öne uzanması (baza kesinlikle öne taşmaz!)
        if py < 0:
            front_w = (-py) ** 1.2
            belly_z = math.cos(pz * math.pi * 0.5) ** 0.55
            vy -= 0.018 * crown_x * belly_z * front_w
            # Alt ön bölgede (pz < 0) ön yüzeyi dolgun şekilde öne koru
            if pz < 0:
                low_hold = smoothstep(0.0, -0.82, pz) * (1.0 - smoothstep(-0.82, -1.0, pz))
                vy -= 0.026 * low_hold * ((-py) ** 1.5) * (0.35 + 0.65 * crown_x)

        # 3) Orta modül derin dikey dikiş hattı (seam tuck)
        inner_px = -side * px
        if inner_px > 0.72:
            t_seam = smoothstep(0.72, 1.0, inner_px)
            tuck = 0.0085 * (t_seam ** 2)
            vz -= tuck * max(0.0, pz)
            vy += tuck * max(0.0, -py)

        return vx, vy, vz

    _, faces = create_superellipsoid_grid(
        bm,
        uv_layer,
        MAT_ANA,
        nx=16,
        ny=14,
        nz=10,
        size_xyz=(width, depth, height),
        center_xyz=(cx, cy, cz),
        rx=0.044,
        ry=0.052,   # Alt-ön köşeyi aşırı geri çekmeden baza üstünde dolgun tutar
        rz=0.046,
        deform_fn=seat_deform,
        uv_scale=1.0,
    )
    return faces


# ---------------------------------------------------------------------------
# Düzeltme 2B: Minderin Gerisinde Kalan İnce Zarif Alt Baza Çıtası (Ahsap_Baza)
# ---------------------------------------------------------------------------
def build_baza_frame(bm, uv_layer):
    """
    Oturma minderinin önünden kesinlikle taşmayan; minderin tam altında, ön
    kenarı minder ön yüzünden ~1.5 cm içeride duran ince zarif yatay baza çıtası.
    """
    all_faces = []

    for side in (-1, 1):
        # Minder alt ön yüzü Y ~ -0.478 -> Baza çıtası ön yüzü Y = -0.448 (tam içeride, asla taşmaz!)
        bar_w = 0.916
        bar_cx = side * (0.005 + bar_w * 0.5)
        _, f_bar = create_superellipsoid_grid(
            bm,
            uv_layer,
            MAT_BAZA,
            nx=9,
            ny=5,
            nz=4,
            size_xyz=(bar_w, 0.052, 0.025),
            center_xyz=(bar_cx, -0.422, 0.109),
            rx=0.008,
            ry=0.011,
            rz=0.010,
            deform_fn=None,
            uv_scale=1.0,
        )
        all_faces.extend(f_bar)

        # Alt taşıyıcı gizli şasi (mindere tam hizalı)
        _, f_chassis = create_superellipsoid_grid(
            bm,
            uv_layer,
            MAT_BAZA,
            nx=5,
            ny=5,
            nz=2,
            size_xyz=(0.900, 0.800, 0.032),
            center_xyz=(side * 0.460, -0.020, 0.112),
            rx=0.008,
            ry=0.008,
            rz=0.006,
            deform_fn=None,
            uv_scale=1.0,
        )
        all_faces.extend(f_chassis)

    return all_faces


# ---------------------------------------------------------------------------
# Arka Basamaklı Alt Kasa ve İki Parçalı Sırt Minderleri (Referans Arka Görsele Birebir)
# ---------------------------------------------------------------------------
def build_backrest_and_rear(bm, uv_layer):
    """
    Referans arka fotoğrafa birebir uyumlu arka kasa + sırt geometrisi:
    1) Alt Arka Kasa / Basamak (2 sıkı bitişik modül, Z: 0.115 -> 0.430 m, arka yüz Y = +0.462 m):
       Kolçak arka yüzünün ~3 cm gerisinde, üstünde belirgin ~12 cm düz yatay
       basamak (raf/omuz) bırakan gergin döşemeli alt arka gövde.
    2) İki Parçalı Üst Sırt Bloğu (Z: 0.375 -> 0.800 m, arka yüz Y ~ +0.340 m):
       Ortadan ince temiz dikey dikişle sıkıca birleşen, dış köşeleri yumuşak
       yuvarlatılmış, hafif geriye eğimli ve üst kenarı pürüzsüz yuvarlak
       dolgun sırt minderleri.
    """
    all_faces = []

    for side in (-1, 1):
        # 1) Alt Arka Kasa ve Düz Basamak Ledge (2 sıkı modül, ortada ince ~4 mm derz)
        rear_w = 0.922
        rear_cx = side * (0.002 + rear_w * 0.5)  # ±0.463 -> kolçak içine tam oturur (±0.924)
        # Y: +0.200 -> +0.464 (arka yüz kolçak arka yüzü +0.490'dan ~2.6 cm içeride — fotoğraftaki gibi!)
        # Z: 0.112 -> 0.428 (üst düz basamak oturum yüksekliği hizasında, kolçak tepesi 0.62'nin altında!)
        _, f_rear = create_superellipsoid_grid(
            bm,
            uv_layer,
            MAT_ANA,
            nx=10,
            ny=6,
            nz=6,
            size_xyz=(rear_w, 0.264, 0.316),
            center_xyz=(rear_cx, 0.332, 0.270),
            rx=0.014,
            ry=0.018,
            rz=0.018,
            deform_fn=None,
            uv_scale=1.0,
        )
        all_faces.extend(f_rear)

        # 2) İki Parçalı Üst Sırt Bloğu (Z: 0.375 -> 0.800 m)
        # Arka yüzü Y ~ +0.340'ta yükselerek alt arka kasa üstünde ~12.5 cm
        # temiz yatay basamak oluşturur (referans arka fotoğrafla birebir!)
        back_w = 0.920
        back_cx = side * (0.002 + back_w * 0.5)  # Ortada sıkı bitişik temiz dikiş hattı
        back_h = 0.410                            # 0.375 .. 0.785 (+0.015 üst kubbe = 0.800)
        back_cz = 0.580
        back_d = 0.228                            # Şık, gergin ~22.8 cm sırt kalınlığı
        back_cy = 0.232                           # Ön ~+0.118 (oturum derinliği ~60 cm!), Arka ~+0.346

        def back_deform(vx, vy, vz, px, py, pz):
            # Hafif ergonomik geriye yatış (~9° — önden rahat, arkadan dik-şık siluet)
            vy += 0.032 * pz

            crown_x = math.cos(px * math.pi * 0.5) ** 0.65
            crown_z = math.cos(pz * math.pi * 0.5) ** 0.65

            # Ön yüzde dolgun bel/sırt yastığı şişkinliği
            if py < 0:
                vy -= 0.028 * crown_x * crown_z * ((-py) ** 1.15)
            else:
                # Arka yüz referans fotoğraftaki gibi gergin ve düz-yumuşak
                vy -= 0.004 * (1.0 - crown_x) * py

            # Üst taçta tek parça kesintisiz yumuşak yuvarlatma
            if pz > 0:
                vz += 0.015 * crown_x * math.cos(py * math.pi * 0.5) * (pz ** 1.25)

            # Dış köşede (kolçağa yakın) geniş yumuşak yuvarlatma, orta dikişte sıkı birleşim!
            outer_px = side * px  # +1 dış kolçak tarafı, -1 orta birleşim tarafı
            if outer_px > 0.55 and pz > 0.25:
                t_out = smoothstep(0.55, 1.0, outer_px) * smoothstep(0.25, 1.0, pz)
                vx -= side * 0.034 * (t_out ** 1.4)
                vz -= 0.022 * (t_out ** 1.4)
            # Orta birleşimde üst köşeyi sıkı tut (fotoğraftaki gibi tek çizgi hissi, derin V boşluk yok)
            if outer_px < -0.70:
                t_in = smoothstep(-0.70, -1.0, outer_px)
                # Hafif dışa çekerek orta boşluğu ~6 mm temiz dikişe indir
                vx -= side * 0.012 * t_in * (1.0 - 0.5 * max(0.0, pz))

            return vx, vy, vz

        _, f_back = create_superellipsoid_grid(
            bm,
            uv_layer,
            MAT_ANA,
            nx=16,
            ny=10,
            nz=12,
            size_xyz=(back_w, back_d, back_h),
            center_xyz=(back_cx, back_cy, back_cz),
            rx=0.042,
            ry=0.072,
            rz=0.074,
            deform_fn=back_deform,
            uv_scale=1.0,
        )
        all_faces.extend(f_back)

    return all_faces


# ---------------------------------------------------------------------------
# Kısa Konik Ayaklar (Ayak_Materyal)
# ---------------------------------------------------------------------------
def build_legs(bm, uv_layer):
    """Alt bazanın altında ortada ve arkada Z = 0.000 zeminine tam basan kısa konik ayaklar."""
    all_faces = []
    leg_positions = [
        (-0.082, -0.390),
        ( 0.082, -0.390),
        (-0.082,  0.275),
        ( 0.082,  0.275),
        (-0.740,  0.275),
        ( 0.740,  0.275),
    ]

    profile = [
        (0.000, 0.0125),
        (0.003, 0.0145),
        (0.012, 0.0155),
        (0.056, 0.0185),
        (0.094, 0.0220),
        (0.102, 0.0225),
    ]
    segs = 16

    for lx, ly in leg_positions:
        rings = []
        for z, r in profile:
            ring = []
            for i in range(segs):
                a = (i / segs) * math.tau
                v = bm.verts.new((lx + r * math.cos(a), ly + r * math.sin(a), z))
                ring.append(v)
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

        set_face_mat_and_smooth(leg_faces, MAT_AYAK, smooth=True)
        f_bot.smooth = False
        f_top.smooth = False
        all_faces.extend(leg_faces)

    return all_faces


# ---------------------------------------------------------------------------
# Düzeltme 3: Şişkin, Yumuşak, Dikiş Kenarlı Gerçek Yastık Formunda Kırlentler
# ---------------------------------------------------------------------------
def build_throw_pillow(bm, uv_layer, side=1):
    """
    Düz levha görünümü tamamen kaldırılmış; orta kısmı belirgin şişkin/dolgun,
    kenarları dikiş hattıyla zarifçe incelen, köşeleri yumuşak bükümlü ve doğal
    kıvrımlı gerçek dekoratif kırlent (Kumas_Kombin).
    """
    pw = 0.435
    ph = 0.420
    pt = 0.235  # Ultra-dolgun şişkin yastık kalınlığı (~23.5 cm merkez)

    nu = 16
    nv = 16

    def pillow_thickness(u, v):
        """Merkezde yüksek kubbe, kenarlara doğru gerçek dikiş incelmesi."""
        cu = math.cos(u * math.pi * 0.5)
        cv = math.cos(v * math.pi * 0.5)
        # Dolgun kubbe (kosinüs * yumuşak güç) -> ortası belirgin şişkin, kenarları ince!
        puff = (max(0.0, cu * cv)) ** 0.72
        # Gerçekçi yumuşak dolgu dalgalanması (köşelerden merkeze hafif doğal kırışıklık)
        diag_ripple = 1.0 + 0.035 * math.cos(3.0 * u * v * math.pi) * (1.0 - max(abs(u), abs(v)))
        # Alt ağırlık şişkinliği (yerçekimiyle yastık alt-ortada biraz daha dolgun)
        gravity_belly = 1.0 + 0.10 * max(0.0, -v) * cu
        return (pt * 0.5) * puff * diag_ripple * gravity_belly + 0.004

    def pillow_xy(u, v):
        """Kenar ortaları hafif içe çekik (dikiş gerginliği), köşeler yumuşak bükümlü."""
        # Kenar ortalarında belirgin yumuşak bel incelmesi (-7.5%), köşelerde doğal yastık kulağı
        edge_cinch_x = 1.0 - 0.075 * (1.0 - v * v)
        edge_cinch_z = 1.0 - 0.075 * (1.0 - u * u)
        corner_ear = 1.0 + 0.045 * (u * u) * (v * v)

        x = (pw * 0.5) * u * edge_cinch_x * corner_ear
        z = (ph * 0.5) * v * edge_cinch_z * corner_ear

        # Yumuşak köşe bükümü: üst köşeler hafif öne/içe, alt kenar oturuma yumuşak oturur
        corner_curl = (u * u) * (v * v)
        # Üst kenar hafif öne kavisli, alt kenar sırt/oturum birleşimine sarılarak arkaya kıvrık
        y_bend = 0.026 * (u * u) + 0.022 * (v * v) - 0.018 * corner_curl * (1.0 if v > 0 else -0.5)
        # Köşe uçları hafif aşağı/dışa yumuşak sarkma (doğal kumaş dökümü)
        z -= 0.014 * corner_curl * (1.0 if v > 0 else -0.4)
        return x, y_bend, z

    front_grid = [[None] * (nv + 1) for _ in range(nu + 1)]
    back_grid = [[None] * (nv + 1) for _ in range(nu + 1)]
    all_verts = []

    for iu in range(nu + 1):
        u = (iu / nu) * 2.0 - 1.0
        for iv in range(nv + 1):
            v = (iv / nv) * 2.0 - 1.0
            x, y_bend, z = pillow_xy(u, v)
            h = pillow_thickness(u, v)

            is_border = (iu == 0 or iu == nu or iv == 0 or iv == nv)
            if is_border:
                # İnce sıkıştırılmış dikiş hattı (6 mm toplam kenar kalınlığı)
                vf = bm.verts.new((x, y_bend - 0.003, z))
                vb = bm.verts.new((x, y_bend + 0.003, z))
            else:
                vf = bm.verts.new((x, y_bend - h, z))
                vb = bm.verts.new((x, y_bend + h, z))
            front_grid[iu][iv] = vf
            back_grid[iu][iv] = vb
            all_verts.extend((vf, vb))

    pillow_faces = []
    for iu in range(nu):
        for iv in range(nv):
            u0 = (iu / nu) * pw
            u1 = ((iu + 1) / nu) * pw
            v0 = (iv / nv) * ph
            v1 = ((iv + 1) / nv) * ph

            ff = bm.faces.new((
                front_grid[iu][iv],
                front_grid[iu + 1][iv],
                front_grid[iu + 1][iv + 1],
                front_grid[iu][iv + 1],
            ))
            for loop, uv in zip(ff.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                loop[uv_layer].uv = uv

            fb = bm.faces.new((
                back_grid[iu + 1][iv],
                back_grid[iu][iv],
                back_grid[iu][iv + 1],
                back_grid[iu + 1][iv + 1],
            ))
            for loop, uv in zip(fb.loops, [(u1, v0), (u0, v0), (u0, v1), (u1, v1)]):
                loop[uv_layer].uv = uv

            pillow_faces.extend((ff, fb))

    border_f = []
    border_b = []
    for iu in range(nu):
        border_f.append(front_grid[iu][0])
        border_b.append(back_grid[iu][0])
    for iv in range(nv):
        border_f.append(front_grid[nu][iv])
        border_b.append(back_grid[nu][iv])
    for iu in range(nu, 0, -1):
        border_f.append(front_grid[iu][nv])
        border_b.append(back_grid[iu][nv])
    for iv in range(nv, 0, -1):
        border_f.append(front_grid[0][iv])
        border_b.append(back_grid[0][iv])

    nb = len(border_f)
    for i in range(nb):
        inext = (i + 1) % nb
        fs = bm.faces.new((border_f[i], border_b[i], border_b[inext], border_f[inext]))
        apply_cubic_world_uv(bm, [fs], uv_layer, scale=1.0)
        pillow_faces.append(fs)

    # Doğal showroom köşe yerleşimi (oturum üzerine yumuşak gömülü, sırta yaslı, şişkin karın öne açık)
    if side < 0:
        rot = Euler((math.radians(-20.0), math.radians(-11.0), math.radians(26.0)), 'XYZ')
        loc = Vector((-0.682, -0.025, 0.582))
    else:
        rot = Euler((math.radians(-22.0), math.radians(12.5), math.radians(-24.0)), 'XYZ')
        loc = Vector(( 0.678, -0.020, 0.580))

    xform = Matrix.Translation(loc) @ rot.to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=xform, verts=all_verts)

    set_face_mat_and_smooth(pillow_faces, MAT_KOMBIN, smooth=True)
    return pillow_faces


# ---------------------------------------------------------------------------
# Ana Koltuk Birleştirme, Ölçek Doğrulama ve Kayıt
# ---------------------------------------------------------------------------
def build_ekol_uclu_sofa():
    scene = clear_scene()
    materials = create_materials()

    col = bpy.data.collections.new("Ekol_Uclu_Koltuk")
    scene.collection.children.link(col)

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # 1) Kalın, dolgun rulo C-kavisli kolçaklar (Kumas_Ana)
    build_c_wrap_armrest(bm, uv_layer, side=-1)
    build_c_wrap_armrest(bm, uv_layer, side= 1)

    # 2) Tam bombeli silindirik bronz kapsül paneller (Ahsap_Baza)
    build_arm_bronze_insert(bm, uv_layer, side=-1)
    build_arm_bronze_insert(bm, uv_layer, side= 1)

    # 3) Öne uzanan belirgin bombeli 2'li oturma minderleri (Kumas_Ana)
    build_seat_cushion(bm, uv_layer, side=-1)
    build_seat_cushion(bm, uv_layer, side= 1)

    # 4) Üst omuz geçişi pürüzsüz tek parça dolgun 2'li sırt minderleri (Kumas_Ana)
    build_backrest_and_rear(bm, uv_layer)

    # 5) Minderin tam altında geride kalan ince zarif alt baza çıtası (Ahsap_Baza)
    build_baza_frame(bm, uv_layer)

    # 6) Kısa konik ayaklar (Ayak_Materyal)
    build_legs(bm, uv_layer)

    # 7) Şişkin, yumuşak dikiş kenarlı 2 adet köşe kırlenti (Kumas_Kombin)
    build_throw_pillow(bm, uv_layer, side=-1)
    build_throw_pillow(bm, uv_layer, side= 1)

    # Hedef ölçülere (2.35 x 0.98 x 0.80 m) ve alt-orta pivot (0, 0, 0)'a hizala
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

    mesh = bpy.data.meshes.new("Ekol_Uclu_Koltuk_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    mesh.use_auto_smooth = True
    mesh.auto_smooth_angle = math.radians(55.0)
    mesh.validate(verbose=False)

    obj = bpy.data.objects.new("Ekol_Uclu_Koltuk", mesh)
    obj.location = (0.0, 0.0, 0.0)
    obj.rotation_euler = (0.0, 0.0, 0.0)
    obj.scale = (1.0, 1.0, 1.0)
    col.objects.link(obj)

    for mat in materials:
        obj.data.materials.append(mat)

    return scene, obj


def get_model_stats(obj):
    """Toplam üçgen sayısı, dış ölçüler, oturum yüksekliği ve materyal slotlarını hesaplar."""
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

    seat_zs = [
        c.z for c in coords
        if -0.52 <= c.x <= -0.20 and -0.28 <= c.y <= -0.08 and 0.35 <= c.z <= 0.47
    ]
    seat_h = max(seat_zs) if seat_zs else 0.0

    # Minder ön ucu vs baza ön ucu hiza doğrulaması
    seat_front_y = min(
        c.y for c in coords
        if -0.60 <= c.x <= -0.20 and 0.14 <= c.z <= 0.38
    )
    baza_front_y = min(
        c.y for c in coords
        if -0.60 <= c.x <= -0.20 and 0.09 <= c.z <= 0.125
    )

    return {
        "vertices": vert_count,
        "polygons": poly_count,
        "triangles": tri_count,
        "width_m": max_x - min_x,
        "depth_m": max_y - min_y,
        "height_m": max_z - min_z,
        "seat_height_m": seat_h,
        "seat_front_y": seat_front_y,
        "baza_front_y": baza_front_y,
        "bounds_x": (min_x, max_x),
        "bounds_y": (min_y, max_y),
        "bounds_z": (min_z, max_z),
        "pivot": tuple(obj.location),
        "materials": mat_slots,
        "material_faces": mat_face_counts,
        "uv_layers": [uv.name for uv in mesh.uv_layers],
    }


def render_kontrol_image(scene, out_png_path):
    """Aynı ön çapraz (3/4 perspektif) açısından dokusuz/kil kontrol render'ı alır."""
    os.makedirs(os.path.dirname(out_png_path), exist_ok=True)
    temp_objs = []

    bpy.ops.mesh.primitive_plane_add(size=14.0, location=(0.0, 0.0, 0.0))
    floor = bpy.context.active_object
    floor.name = "_TempFloor"
    fmat = bpy.data.materials.new("_TempFloorMat")
    fmat.use_nodes = True
    fmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.84, 0.84, 0.84, 1.0)
    fmat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.82
    floor.data.materials.append(fmat)
    temp_objs.append(floor)

    world = bpy.data.worlds.new("_TempWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.78, 0.78, 0.80, 1.0)
    bg.inputs["Strength"].default_value = 0.65

    lights_spec = [
        ("KeyLight",  'AREA', ( 2.6, -2.6, 2.5), 250.0, 1.9),
        ("FillLight", 'AREA', (-2.9, -2.1, 1.8), 115.0, 2.4),
        ("RimLight",  'AREA', ( 0.2,  2.8, 2.3), 150.0, 2.2),
    ]
    for lname, ltype, loc, energy, size in lights_spec:
        ldata = bpy.data.lights.new(name=lname, type=ltype)
        ldata.energy = energy
        ldata.size = size
        lobj = bpy.data.objects.new(lname, ldata)
        lobj.location = loc
        direction = Vector((0.0, 0.0, 0.40)) - Vector(loc)
        lobj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
        scene.collection.objects.link(lobj)
        temp_objs.append(lobj)

    cdata = bpy.data.cameras.new("_TempCam")
    cdata.lens = 50.0
    cobj = bpy.data.objects.new("_TempCam", cdata)
    cam_loc = Vector((-2.15, -2.75, 1.02))
    target = Vector((0.02, 0.00, 0.38))
    cobj.location = cam_loc
    cobj.rotation_euler = (target - cam_loc).to_track_quat('-Z', 'Y').to_euler()
    scene.collection.objects.link(cobj)
    scene.camera = cobj
    temp_objs.append(cobj)

    scene.render.engine = 'BLENDER_EEVEE'
    scene.eevee.taa_render_samples = 32
    scene.eevee.use_gtao = True
    scene.eevee.gtao_distance = 0.35
    scene.eevee.use_soft_shadows = True
    scene.render.resolution_x = 1440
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
    out_blend = os.path.join(project_root, "models", "ekol", "ekol_uclu.blend")
    out_render = os.path.join(project_root, "renders", "ekol_uclu_kontrol.png")
    os.makedirs(os.path.dirname(out_blend), exist_ok=True)

    scene, obj = build_ekol_uclu_sofa()
    stats = get_model_stats(obj)

    bpy.ops.wm.save_as_mainfile(filepath=out_blend)

    if "--skip-render" not in sys.argv:
        render_kontrol_image(scene, out_render)

    print("=== EKOL 3'LU KOLTUK REVIZE GEOMETRI RAPORU ===")
    print(f"Blend Dosyasi   : {out_blend}")
    print(f"Kontrol Gorseli : {out_render}")
    print(f"Vertex Sayisi   : {stats['vertices']}")
    print(f"Polygon Sayisi  : {stats['polygons']}")
    print(f"Ucgen Sayisi    : {stats['triangles']} (Limit: < 25000)")
    print(f"Genislik (X)    : {stats['width_m']:.4f} m  {stats['bounds_x']}")
    print(f"Derinlik (Y)    : {stats['depth_m']:.4f} m  {stats['bounds_y']}")
    print(f"Yukseklik (Z)   : {stats['height_m']:.4f} m  {stats['bounds_z']}")
    print(f"Oturum Yukseklik: {stats['seat_height_m']:.4f} m")
    print(f"Minder On Y     : {stats['seat_front_y']:.4f} m")
    print(f"Baza On Y       : {stats['baza_front_y']:.4f} m (Baza minderden geride: {stats['baza_front_y'] > stats['seat_front_y']})")
    print(f"Pivot           : {stats['pivot']}")
    print(f"UV Katmanlari   : {stats['uv_layers']}")
    print(f"Materyal Slotlar: {stats['materials']}")
    print(f"Materyal Yuzey  : {stats['material_faces']}")
    print("===============================================")


if __name__ == "__main__":
    main()
