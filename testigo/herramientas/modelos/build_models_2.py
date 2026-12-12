"""
build_models_2.py  -  Segunda tanda de modelos navidenos (Testigo del Pasado)

Reutiliza glb_engine.py (MeshBuilder, GLBScene, render_scene_preview) con las
mismas convenciones de la primera tanda (build_models.py):
  - materiales "Mat_<Modelo>_<Parte>" definidos en mat_colors {nombre: (hex, emisivo)}
  - contorno cartoon por casco invertido en "Mat_Outline_Black"
  - origen en la base centrada (normalize_to_ground), Y arriba, frente hacia +Z
  - exportacion GLB + captura PNG con render_scene_preview

Uso:  python build_models_2.py   (genera todo en ./modelos_navidad/)
"""
import os
import math
import numpy as np
from glb_engine import (
    MeshBuilder, GLBScene, catmull_rom_chain, euler_to_mat3, render_scene_preview
)

OUT_DIR = "modelos_navidad"
os.makedirs(OUT_DIR, exist_ok=True)
TRI_LIMIT = 20000

# Paleta base del canal
DORADO = "#D4A24C"
AZUL_NOCHE = "#1B2A4A"
ROJO = "#C0392B"
BLANCO_ROTO = "#F5F0E6"

PI = math.pi


# ---------------------------------------------------------------------------
# Utilidades comunes
# ---------------------------------------------------------------------------
def register_materials(scene, mat_colors, special=None):
    """Mismo criterio que build_models.py: emisivos con roughness 0.2 y strength 3.5.
    special = {nombre: dict(kwargs extra para add_material)} (p.ej. metalicos)."""
    special = special or {}
    for name, (hx, is_em) in mat_colors.items():
        if name in special:
            scene.add_material(name, hx, **special[name])
        elif is_em:
            scene.add_material(name, hx, roughness=0.2, emissive_hex=hx, emissive_strength=3.5)
        else:
            scene.add_material(name, hx, roughness=0.88)


def used_materials(scene):
    used = []
    for m in scene.meshes:
        for mat in m["primitives"].keys():
            if mat not in used and mat != "Mat_Outline_Black":
                used.append(mat)
    used.append("Mat_Outline_Black")
    return used


def scale_last(mb, material, scale, pivot):
    """Escala (no uniforme) la ultima pieza anadida a un material, respecto a pivot."""
    v, n, idx, outl = mb.parts[material][-1]
    s = np.asarray(scale, dtype=np.float32)
    p = np.asarray(pivot, dtype=np.float32)
    v2 = (v - p) * s + p
    n2 = n / np.maximum(s, 1e-4)
    n2 /= np.maximum(np.linalg.norm(n2, axis=1, keepdims=True), 1e-6)
    mb.parts[material][-1] = (v2.astype(np.float32), n2.astype(np.float32), idx, outl)


def add_lowpoly_rock(mb, radius, center, scale=(1, 1, 1), rot=(0, 0, 0), rings=4, sectors=7,
                     jitter=0.22, seed=0, material="default", outline=True, flat_bottom=False):
    """Roca/terron low-poly facetado (sombreado plano). Sirve para corcho, musgo y carbon."""
    rng = np.random.default_rng(seed)
    sx, sy, sz = scale
    noise = {}
    grid = []
    for r in range(rings + 1):
        phi = PI * r / rings
        row = []
        for s in range(sectors):
            key = (0, 0) if r == 0 else ((rings, 0) if r == rings else (r, s))
            if key not in noise:
                noise[key] = 1.0 + rng.uniform(-jitter, jitter)
            k = noise[key]
            th = 2 * PI * s / sectors + (0.5 * PI / sectors if r % 2 else 0.0)
            x = math.sin(phi) * math.sin(th) * radius * sx * k
            y = math.cos(phi) * radius * sy * k
            z = math.sin(phi) * math.cos(th) * radius * sz * k
            if flat_bottom and y < -radius * sy * 0.35:
                y = -radius * sy * 0.35
            row.append((x, y, z))
        grid.append(row)
    tris = []
    for r in range(rings):
        for s in range(sectors):
            s1 = (s + 1) % sectors
            a, b = grid[r][s], grid[r][s1]
            c, d = grid[r + 1][s], grid[r + 1][s1]
            if r > 0:
                tris.append((a, c, b))
            if r < rings - 1:
                tris.append((b, c, d))
    verts, norms, idx = [], [], []
    for (p0, p1, p2) in tris:
        p0, p1, p2 = np.array(p0), np.array(p1), np.array(p2)
        fn = np.cross(p1 - p0, p2 - p0)
        ln = np.linalg.norm(fn)
        if ln < 1e-9:
            continue
        fn /= ln
        b = len(verts)
        verts.extend([p0, p1, p2])
        norms.extend([fn, fn, fn])
        idx.extend([b, b + 1, b + 2])
    v, n = mb._transform(np.array(verts, dtype=np.float32), np.array(norms, dtype=np.float32), center, rot)
    mb._add_raw(v, n, idx, material, outline)


def add_ribbon(mb, points, width, material, y_jitter=0.0, seed=0, outline=False, thickness=0.0):
    """Cinta plana (en XZ) siguiendo una polilinea; arrugada en Y para el papel de plata."""
    rng = np.random.default_rng(seed)
    pts = np.asarray(points, dtype=np.float32)
    n_pts = len(pts)
    w = np.full(n_pts, width, dtype=np.float32) if np.isscalar(width) else np.asarray(width, np.float32)
    left, right = [], []
    for i in range(n_pts):
        t = pts[min(i + 1, n_pts - 1)] - pts[max(i - 1, 0)]
        t[1] = 0
        t /= max(np.linalg.norm(t), 1e-6)
        side = np.array([-t[2], 0.0, t[0]], dtype=np.float32)
        jl = rng.uniform(-y_jitter, y_jitter)
        jr = rng.uniform(-y_jitter, y_jitter)
        left.append(pts[i] + side * w[i] * 0.5 + np.array([0, jl, 0]))
        right.append(pts[i] - side * w[i] * 0.5 + np.array([0, jr, 0]))
    verts, norms, idx = [], [], []
    for i in range(n_pts - 1):
        quad = [left[i], right[i], right[i + 1], left[i + 1]]
        for (a, b, c) in ((0, 1, 2), (0, 2, 3)):
            p0, p1, p2 = quad[a], quad[b], quad[c]
            fn = np.cross(p1 - p0, p2 - p0)
            ln = np.linalg.norm(fn)
            if ln < 1e-9:
                continue
            fn /= ln
            if fn[1] < 0:
                p1, p2 = p2, p1
                fn = -fn
            base = len(verts)
            verts.extend([p0, p1, p2])
            norms.extend([fn, fn, fn])
            idx.extend([base, base + 1, base + 2])
    mb._add_raw(np.array(verts, np.float32), np.array(norms, np.float32), idx, material, outline)


def finish(scene, mat_colors, fname, title, subtitle_extra, yaw, pitch):
    scene.normalize_to_ground()
    glb_path = os.path.join(OUT_DIR, fname + ".glb")
    png_path = os.path.join(OUT_DIR, fname + ".png")
    scene.export_glb(glb_path)
    stats = scene.get_stats()
    d = stats["dims"]
    render_scene_preview(
        scene, mat_colors, png_path, title,
        f"Dim: {d[0]:.2f}m x {d[1]:.2f}m x {d[2]:.2f}m | Tris: {stats['total_tris']:,} | {subtitle_extra}",
        cam_yaw_deg=yaw, cam_pitch_deg=pitch
    )
    return stats, used_materials(scene)


# ---------------------------------------------------------------------------
# 1. CALLE ESPANOLA DE NOCHE
# ---------------------------------------------------------------------------
def build_calle_espanola_noche():
    scene = GLBScene("Calle_Espanola_Noche")
    mat_colors = {
        "Mat_Calle_Asfalto": ("#2B3245", False),
        "Mat_Calle_Linea": (BLANCO_ROTO, False),
        "Mat_Calle_Acera": ("#9A9384", False),
        "Mat_Calle_Bordillo": ("#C9C1AE", False),
        "Mat_Calle_Fachada_Ocre": ("#D9A86C", False),
        "Mat_Calle_Fachada_Terracota": ("#C47A5A", False),
        "Mat_Calle_Fachada_Crema": ("#E6D5AE", False),
        "Mat_Calle_Piedra_BlancoRoto": (BLANCO_ROTO, False),
        "Mat_Calle_Ventana_Noche": (AZUL_NOCHE, False),
        "Mat_Calle_Ventana_Luz": ("#FFD27A", True),
        "Mat_Calle_Persiana": ("#8C7A5E", False),
        "Mat_Calle_Forja": ("#24242C", False),
        "Mat_Calle_Escaparate_Luz": ("#FFE2A0", True),
        "Mat_Calle_Toldo_Rojo": (ROJO, False),
        "Mat_Calle_Toldo_Azul": (AZUL_NOCHE, False),
        "Mat_Calle_Toldo_Verde": ("#2E6B4F", False),
        "Mat_Calle_Puerta_Madera": ("#6B4428", False),
        "Mat_Calle_Cable_Dorado": (DORADO, False),
        "Mat_Calle_Bombilla_Calida": ("#FFE9A8", True),
        "Mat_Calle_Bombilla_Dorada": ("#FFC24D", True),
        "Mat_Calle_Farola_Luz": ("#FFF1C4", True),
    }
    register_materials(scene, mat_colors)
    mb = MeshBuilder(outline_thickness=0.035)

    L = 8.0            # largo de la calle (eje Z)
    half_road = 2.0    # calzada 4 m
    walk_w = 1.3       # aceras
    fx = half_road + walk_w   # plano de fachada (x = +-3.3)
    depth = 1.0               # fondo del bloque (trasera cerrada y lisa)

    # Calzada, aceras, bordillos y lineas
    mb.add_box(size=(2 * half_road, 0.10, L), center=(0, -0.05, 0), material="Mat_Calle_Asfalto")
    for sgn in (-1, 1):
        mb.add_box(size=(walk_w, 0.15, L), center=(sgn * (half_road + walk_w / 2), 0.075 - 0.10 + 0.10, 0),
                   material="Mat_Calle_Acera")
        mb.add_box(size=(0.16, 0.16, L), center=(sgn * (half_road + 0.08), 0.08, 0), material="Mat_Calle_Bordillo",
                   outline=False)
    for z in np.arange(-L / 2 + 0.5, L / 2, 1.5):
        mb.add_box(size=(0.12, 0.01, 0.8), center=(0, 0.005, float(z) + 0.4), material="Mat_Calle_Linea", outline=False)

    facade_mats = ["Mat_Calle_Fachada_Ocre", "Mat_Calle_Fachada_Crema", "Mat_Calle_Fachada_Terracota"]
    toldo_mats = ["Mat_Calle_Toldo_Rojo", "Mat_Calle_Toldo_Verde", "Mat_Calle_Toldo_Azul"]
    ground_h = 3.4
    floor_h = 2.8
    rng = np.random.default_rng(7)

    n_bld = 3
    bw = L / n_bld
    for sgn in (-1, 1):
        inward = -sgn  # direccion hacia el centro de la calle
        for bi in range(n_bld):
            zc = -L / 2 + bw * (bi + 0.5)
            floors = [4, 3, 4][bi] if sgn < 0 else [3, 4, 3][bi]
            H = ground_h + floors * floor_h
            mat_f = facade_mats[(bi + (1 if sgn > 0 else 0)) % 3]
            # Bloque macizo (trasera plana y cerrada)
            mb.add_box(size=(depth, H, bw - 0.02), center=(sgn * (fx + depth / 2), H / 2, zc), material=mat_f)
            # Zocalo de piedra en bajos y cornisa superior
            mb.add_box(size=(0.06, 0.5, bw - 0.02), center=(sgn * (fx - 0.03), 0.25, zc),
                       material="Mat_Calle_Piedra_BlancoRoto", outline=False)
            mb.add_box(size=(0.35, 0.25, bw + 0.02), center=(sgn * (fx - 0.12), H - 0.12, zc),
                       material="Mat_Calle_Piedra_BlancoRoto")
            # Imposta entre bajo y primer piso
            mb.add_box(size=(0.14, 0.14, bw - 0.02), center=(sgn * (fx - 0.07), ground_h, zc),
                       material="Mat_Calle_Piedra_BlancoRoto", outline=False)

            # --- Bajo comercial iluminado + portal ---
            shop_w = bw * 0.55
            shop_z = zc - bw * 0.15
            mb.add_box(size=(0.08, 2.0, shop_w), center=(sgn * (fx - 0.02), 1.55, shop_z),
                       material="Mat_Calle_Escaparate_Luz", outline=False)
            mb.add_box(size=(0.06, 2.2, shop_w + 0.16), center=(sgn * (fx + 0.005), 1.55, shop_z),
                       material="Mat_Calle_Forja", outline=False)
            # Toldo inclinado (sin rotulos)
            mb.add_box(size=(0.9, 0.06, shop_w + 0.2), center=(sgn * fx + inward * 0.42, 2.85, shop_z),
                       rot=(0, 0, inward * -0.28), material=toldo_mats[(bi + (sgn > 0)) % 3])
            # Portal del edificio (puerta de madera)
            door_z = zc + bw * 0.33
            mb.add_box(size=(0.08, 2.4, 0.9), center=(sgn * (fx - 0.02), 1.2, door_z), material="Mat_Calle_Puerta_Madera")
            mb.add_box(size=(0.06, 0.45, 0.9), center=(sgn * (fx - 0.03), 2.75, door_z),
                       material="Mat_Calle_Ventana_Luz", outline=False)

            # --- Pisos: 2 balcones por planta ---
            for f in range(floors):
                y0 = ground_h + f * floor_h + 0.35
                for wz in (zc - bw * 0.24, zc + bw * 0.24):
                    lit = rng.random() < 0.38
                    # Marco de piedra y hueco
                    mb.add_box(size=(0.05, 2.15, 1.05), center=(sgn * (fx - 0.01), y0 + 1.05, wz),
                               material="Mat_Calle_Piedra_BlancoRoto", outline=False)
                    mb.add_box(size=(0.07, 1.9, 0.85), center=(sgn * (fx - 0.03), y0 + 0.95, wz),
                               material="Mat_Calle_Ventana_Luz" if lit else "Mat_Calle_Ventana_Noche", outline=False)
                    # Persiana enrollable (bajada a distinta altura) + cajon
                    drop = float(rng.uniform(0.35, 1.2))
                    mb.add_box(size=(0.05, drop, 0.86), center=(sgn * (fx - 0.06), y0 + 1.9 - drop / 2, wz),
                               material="Mat_Calle_Persiana", outline=False)
                    mb.add_box(size=(0.16, 0.2, 0.95), center=(sgn * (fx - 0.08), y0 + 1.98, wz),
                               material="Mat_Calle_Persiana")
                    # Balcon: losa + barandilla de forja simplificada
                    bd = 0.5
                    mb.add_box(size=(bd, 0.1, 1.25), center=(sgn * fx + inward * bd / 2, y0 - 0.05, wz),
                               material="Mat_Calle_Piedra_BlancoRoto")
                    rail_x = sgn * fx + inward * (bd - 0.03)
                    mb.add_box(size=(0.05, 0.05, 1.25), center=(rail_x, y0 + 0.95, wz), material="Mat_Calle_Forja")
                    mb.add_box(size=(0.03, 0.03, 1.2), center=(rail_x, y0 + 0.12, wz), material="Mat_Calle_Forja",
                               outline=False)
                    for k in range(6):
                        bzk = wz - 0.55 + k * 0.22
                        mb.add_box(size=(0.025, 0.9, 0.025), center=(rail_x, y0 + 0.5, bzk),
                                   material="Mat_Calle_Forja", outline=False)
                    for sz_ in (-1, 1):
                        mb.add_box(size=(bd - 0.03, 0.05, 0.03),
                                   center=(sgn * fx + inward * (bd / 2), y0 + 0.95, wz + sz_ * 0.61),
                                   material="Mat_Calle_Forja", outline=False)

        # Farolas fernandinas simplificadas adosadas a fachada
        for zf in (-2.0, 2.0):
            px = sgn * (fx - 0.05)
            mb.add_cylinder(0.03, 0.03, 0.6, segs=6, center=(px + inward * 0.3, 4.4, zf), rot=(0, 0, PI / 2),
                            material="Mat_Calle_Forja")
            mb.add_cylinder(0.12, 0.17, 0.35, segs=6, center=(px + inward * 0.6, 4.15, zf), material="Mat_Calle_Farola_Luz")
            mb.add_cylinder(0.2, 0.05, 0.14, segs=6, center=(px + inward * 0.6, 4.38, zf), material="Mat_Calle_Forja")

    # --- Arcos de luces navidenas cruzando la calle ---
    span = fx - 0.05
    for ai, za in enumerate((-3.0, -1.0, 1.0, 3.0)):
        y_base, y_top = 6.3, 7.4
        ctrl = [[-span, y_base, za], [-span * 0.55, y_top - 0.25, za], [0, y_top, za],
                [span * 0.55, y_top - 0.25, za], [span, y_base, za]]
        arc = catmull_rom_chain(ctrl, samples_per_seg=6)
        mb.add_tube(arc, radii=0.035, radial_segs=5, material="Mat_Calle_Cable_Dorado")
        # Segunda guirnalda colgante (catenaria) bajo el arco
        hang = catmull_rom_chain([[-span, y_base, za], [-span * 0.5, y_base - 0.35, za], [0, y_base - 0.45, za],
                                  [span * 0.5, y_base - 0.35, za], [span, y_base, za]], samples_per_seg=6)
        mb.add_tube(hang, radii=0.02, radial_segs=4, material="Mat_Calle_Cable_Dorado", outline=False)
        for ci, curve in enumerate((arc, hang)):
            seg_len = np.cumsum(np.r_[0, np.linalg.norm(np.diff(curve, axis=0), axis=1)])
            total = seg_len[-1]
            n_b = 18 if ci == 0 else 12
            for k in range(1, n_b):
                t = total * k / n_b
                j = int(np.searchsorted(seg_len, t)) - 1
                j = max(0, min(j, len(curve) - 2))
                f = (t - seg_len[j]) / max(seg_len[j + 1] - seg_len[j], 1e-6)
                p = curve[j] * (1 - f) + curve[j + 1] * f
                m = "Mat_Calle_Bombilla_Calida" if (k + ai) % 2 else "Mat_Calle_Bombilla_Dorada"
                mb.add_sphere(0.07, rings=4, sectors=6, center=tuple(p - np.array([0, 0.06, 0])), material=m,
                              outline=False)
        # Estrella central del arco
        mb.add_star_3d(0.42, 0.18, 0.08, 5, center=(0, y_top + 0.42, za), material="Mat_Calle_Bombilla_Dorada")

    mesh_idx = scene.add_mesh_from_builder("Calle_Espanola_Noche_Mesh", mb)
    scene.add_node("Calle_Espanola_Noche_Root", mesh_idx=mesh_idx, is_root=True)
    return finish(scene, mat_colors, "calle_espanola_noche",
                  "1. CALLE ESPANOLA DE NOCHE (calle_espanola_noche.glb)", "Calle en eje Z", yaw=-28.0, pitch=38.0)


# ---------------------------------------------------------------------------
# 2. SALON NAVIDENO ANOS 80-90
# ---------------------------------------------------------------------------
def build_salon_navidad():
    scene = GLBScene("Salon_Navidad")
    mat_colors = {
        "Mat_Salon_Suelo_Terrazo": ("#C9B79A", False),
        "Mat_Salon_Alfombra": ("#7A2E2E", False),
        "Mat_Salon_Pared_Papel": ("#E8D7A8", False),
        "Mat_Salon_Pared_Raya": ("#D6BF86", False),
        "Mat_Salon_Zocalo_Madera": ("#7A4E2D", False),
        "Mat_Salon_Chimenea_Piedra": ("#D8CDBB", False),
        "Mat_Salon_Hogar_Oscuro": ("#231C1C", False),
        "Mat_Salon_Lena": ("#5C3A22", False),
        "Mat_Salon_Llama_Exterior": ("#FF7A1A", True),
        "Mat_Salon_Llama_Media": ("#FFB627", True),
        "Mat_Salon_Llama_Nucleo": ("#FFF1A8", True),
        "Mat_Salon_Calcetin_Rojo": (ROJO, False),
        "Mat_Salon_BlancoRoto": (BLANCO_ROTO, False),
        "Mat_Salon_Sofa_Tapizado": ("#8A5A3A", False),
        "Mat_Salon_Cojin_Azul": (AZUL_NOCHE, False),
        "Mat_Salon_Faldillas": ("#9E2F2A", False),
        "Mat_Salon_Dorado": (DORADO, False),
        "Mat_Salon_Arbol_Verde": ("#2F6B45", False),
        "Mat_Salon_Bola_Azul": ("#3C5DA8", False),
        "Mat_Salon_Mueble_Madera": ("#6E4527", False),
        "Mat_Salon_TV_Carcasa": ("#3A3530", False),
        "Mat_Salon_TV_Pantalla": ("#7FA6C9", True),
        "Mat_Salon_Cuadro_Paisaje": ("#5C88A6", False),
    }
    register_materials(scene, mat_colors)
    mb = MeshBuilder(outline_thickness=0.018)

    W, D, Hh = 5.0, 4.0, 2.8
    t = 0.12
    # Suelo y paredes (trasera + laterales), frente abierto hacia +Z
    mb.add_box(size=(W, 0.08, D), center=(0, -0.04, 0), material="Mat_Salon_Suelo_Terrazo")
    mb.add_box(size=(W + 2 * t, Hh, t), center=(0, Hh / 2, -D / 2 - t / 2), material="Mat_Salon_Pared_Papel")
    for sgn in (-1, 1):
        mb.add_box(size=(t, Hh, D), center=(sgn * (W / 2 + t / 2), Hh / 2, 0), material="Mat_Salon_Pared_Papel")
    # Papel pintado a rayas (pared trasera y laterales)
    for x in np.arange(-W / 2 + 0.2, W / 2, 0.4):
        mb.add_box(size=(0.12, Hh - 0.9, 0.01), center=(float(x), 0.9 + (Hh - 0.9) / 2, -D / 2 + 0.006),
                   material="Mat_Salon_Pared_Raya", outline=False)
    for sgn in (-1, 1):
        for z in np.arange(-D / 2 + 0.2, D / 2, 0.4):
            mb.add_box(size=(0.01, Hh - 0.9, 0.12), center=(sgn * (W / 2 - 0.006), 0.9 + (Hh - 0.9) / 2, float(z)),
                       material="Mat_Salon_Pared_Raya", outline=False)
    # Zocalo de madera
    mb.add_box(size=(W, 0.9, 0.03), center=(0, 0.45, -D / 2 + 0.015), material="Mat_Salon_Zocalo_Madera", outline=False)
    mb.add_box(size=(W, 0.05, 0.06), center=(0, 0.9, -D / 2 + 0.03), material="Mat_Salon_Zocalo_Madera")
    for sgn in (-1, 1):
        mb.add_box(size=(0.03, 0.9, D), center=(sgn * (W / 2 - 0.015), 0.45, 0), material="Mat_Salon_Zocalo_Madera",
                   outline=False)
        mb.add_box(size=(0.06, 0.05, D), center=(sgn * (W / 2 - 0.03), 0.9, 0), material="Mat_Salon_Zocalo_Madera")
    # Alfombra
    mb.add_rounded_box(size=(2.6, 0.02, 1.8), radius=0.008, segs=1, center=(0.1, 0.01, 0.4), material="Mat_Salon_Alfombra")
    mb.add_box(size=(2.3, 0.022, 0.06), center=(0.1, 0.012, -0.35), material="Mat_Salon_Dorado", outline=False)
    mb.add_box(size=(2.3, 0.022, 0.06), center=(0.1, 0.012, 1.15), material="Mat_Salon_Dorado", outline=False)

    # --- Chimenea (pared trasera, centro) ---
    cz = -D / 2 + 0.25
    mb.add_box(size=(1.9, 0.12, 0.7), center=(0, 0.06, cz + 0.12), material="Mat_Salon_Chimenea_Piedra")  # solera
    for sgn in (-1, 1):
        mb.add_box(size=(0.35, 1.15, 0.5), center=(sgn * 0.68, 0.12 + 0.575, cz), material="Mat_Salon_Chimenea_Piedra")
    mb.add_box(size=(1.0, 0.3, 0.5), center=(0, 1.12, cz), material="Mat_Salon_Chimenea_Piedra")
    mb.add_box(size=(1.0, 0.98, 0.05), center=(0, 0.61, cz - 0.22), material="Mat_Salon_Hogar_Oscuro", outline=False)
    mb.add_box(size=(1.0, 0.02, 0.45), center=(0, 0.13, cz), material="Mat_Salon_Hogar_Oscuro", outline=False)
    mb.add_box(size=(2.0, 0.1, 0.62), center=(0, 1.32, cz + 0.05), material="Mat_Salon_Mueble_Madera")  # repisa
    mb.add_box(size=(1.2, 1.3, 0.3), center=(0, 2.02, cz - 0.08), material="Mat_Salon_Chimenea_Piedra")  # campana
    # Lenos
    for (x, rz, ry) in ((-0.15, PI / 2, 0.25), (0.15, PI / 2, -0.25), (0.0, PI / 2, PI / 2)):
        mb.add_cylinder(0.06, 0.06, 0.55, segs=7, center=(x * (1 if ry != PI / 2 else 0), 0.2 + (0.08 if ry == PI / 2 else 0), cz),
                        rot=(0, ry, rz), material="Mat_Salon_Lena")
    # Llamas estilizadas por capas (conos facetados emisivos)
    flames = [(-0.22, 0.42, 0.11), (0.0, 0.58, 0.14), (0.22, 0.45, 0.11), (-0.1, 0.36, 0.08), (0.12, 0.38, 0.08)]
    for (fx_, h, r) in flames:
        mb.add_cylinder(r, 0.0, h, segs=6, center=(fx_, 0.25 + h / 2, cz + 0.02), material="Mat_Salon_Llama_Exterior",
                        outline=False)
        mb.add_cylinder(r * 0.66, 0.0, h * 0.72, segs=6, center=(fx_, 0.25 + h * 0.36, cz + 0.07), rot=(0, 0.3, 0),
                        material="Mat_Salon_Llama_Media", outline=False)
        mb.add_cylinder(r * 0.36, 0.0, h * 0.45, segs=5, center=(fx_, 0.25 + h * 0.225, cz + 0.11),
                        material="Mat_Salon_Llama_Nucleo", outline=False)
    # Calcetines navidenos colgados de la repisa
    for i, x in enumerate((-0.6, 0.0, 0.6)):
        zc_ = cz + 0.38
        mb.add_rounded_box(size=(0.16, 0.32, 0.06), radius=0.025, segs=1, center=(x, 1.08, zc_),
                           material="Mat_Salon_Calcetin_Rojo")
        mb.add_rounded_box(size=(0.24, 0.13, 0.065), radius=0.03, segs=1, center=(x + 0.05, 0.93, zc_),
                           material="Mat_Salon_Calcetin_Rojo")
        mb.add_rounded_box(size=(0.2, 0.08, 0.08), radius=0.025, segs=1, center=(x, 1.25, zc_),
                           material="Mat_Salon_BlancoRoto")
        mb.add_sphere(0.025, rings=4, sectors=6, center=(x, 1.3, zc_ - 0.03), material="Mat_Salon_Dorado", outline=False)
    # Cuadro sobre la chimenea (paisaje, marco dorado)
    mb.add_box(size=(0.9, 0.6, 0.04), center=(-1.55, 1.7, -D / 2 + 0.03), material="Mat_Salon_Dorado")
    mb.add_box(size=(0.78, 0.48, 0.02), center=(-1.55, 1.7, -D / 2 + 0.055), material="Mat_Salon_Cuadro_Paisaje",
               outline=False)

    # --- Sofa clasico (pared izquierda, mirando a +X) ---
    sx0 = -W / 2 + 0.5
    sz0 = 0.3
    mb.add_rounded_box(size=(0.8, 0.42, 1.9), radius=0.08, segs=1, center=(sx0, 0.25, sz0), material="Mat_Salon_Sofa_Tapizado")
    mb.add_rounded_box(size=(0.25, 0.65, 1.9), radius=0.08, segs=1, center=(sx0 - 0.32, 0.72, sz0),
                       material="Mat_Salon_Sofa_Tapizado")
    for sgn in (-1, 1):
        mb.add_rounded_box(size=(0.8, 0.55, 0.22), radius=0.09, segs=1, center=(sx0, 0.4, sz0 + sgn * 1.0),
                           material="Mat_Salon_Sofa_Tapizado")
    for k in (-0.45, 0.45):
        mb.add_rounded_box(size=(0.6, 0.13, 0.86), radius=0.05, segs=1, center=(sx0 + 0.05, 0.52, sz0 + k),
                           material="Mat_Salon_Sofa_Tapizado")
    mb.add_rounded_box(size=(0.16, 0.38, 0.38), radius=0.07, segs=1, center=(sx0 - 0.12, 0.75, sz0 - 0.55),
                       rot=(0, 0, -0.2), material="Mat_Salon_Cojin_Azul")
    mb.add_rounded_box(size=(0.16, 0.36, 0.36), radius=0.07, segs=1, center=(sx0 - 0.12, 0.75, sz0 + 0.6),
                       rot=(0.15, 0, -0.2), material="Mat_Salon_Dorado")
    # Tapete de ganchillo en el respaldo
    mb.add_box(size=(0.03, 0.3, 0.45), center=(sx0 - 0.44, 0.95, sz0), material="Mat_Salon_BlancoRoto", outline=False)

    # --- Mesa camilla redonda con faldillas ---
    mx, mz = 0.35, 0.55
    mb.add_cylinder(0.66, 0.56, 0.7, segs=16, center=(mx, 0.36, mz), cap_bot=False, material="Mat_Salon_Faldillas")
    mb.add_torus(0.66, 0.025, major_segs=16, minor_segs=5, center=(mx, 0.03, mz), material="Mat_Salon_Dorado")
    mb.add_cylinder(0.6, 0.6, 0.04, segs=16, center=(mx, 0.73, mz), material="Mat_Salon_Mueble_Madera")
    mb.add_cylinder(0.36, 0.36, 0.01, segs=12, center=(mx, 0.755, mz), material="Mat_Salon_BlancoRoto", outline=False)
    # Fuente de turron/polvorones encima
    mb.add_cylinder(0.14, 0.17, 0.04, segs=10, center=(mx, 0.78, mz), material="Mat_Salon_Dorado")
    for k in range(4):
        a = k * PI / 2 + 0.3
        mb.add_rounded_box(size=(0.08, 0.035, 0.05), radius=0.01, segs=1,
                           center=(mx + 0.07 * math.cos(a), 0.815, mz + 0.07 * math.sin(a)), rot=(0, a, 0),
                           material="Mat_Salon_Llama_Media" if k % 2 else "Mat_Salon_BlancoRoto", outline=False)

    # --- Arbol de Navidad decorado (esquina trasera derecha) ---
    tx, tz = W / 2 - 0.65, -D / 2 + 0.7
    mb.add_cylinder(0.22, 0.17, 0.3, segs=8, center=(tx, 0.15, tz), material="Mat_Salon_Calcetin_Rojo")
    mb.add_cylinder(0.06, 0.06, 0.25, segs=6, center=(tx, 0.38, tz), material="Mat_Salon_Lena", outline=False)
    tiers = [(0.62, 0.65, 0.5), (0.5, 0.6, 0.95), (0.38, 0.55, 1.35), (0.25, 0.48, 1.72)]
    for (r, h, y) in tiers:
        mb.add_cylinder(r, 0.0, h, segs=9, center=(tx, y + h / 2 - 0.05, tz), material="Mat_Salon_Arbol_Verde")
    # Espumillon en espiral
    spiral = []
    for k in range(60):
        u = k / 59
        y = 0.5 + u * 1.55
        r = 0.6 * (1 - u) + 0.1
        a = u * 2 * PI * 3.2
        spiral.append([tx + r * math.cos(a), y, tz + r * math.sin(a)])
    mb.add_tube(spiral, radii=0.035, radial_segs=5, material="Mat_Salon_Dorado")
    # Bolas
    rng = np.random.default_rng(3)
    bola_mats = ["Mat_Salon_Calcetin_Rojo", "Mat_Salon_Dorado", "Mat_Salon_Bola_Azul", "Mat_Salon_BlancoRoto"]
    for k in range(22):
        u = (k + 0.5) / 22
        y = 0.55 + u * 1.5
        r = 0.6 * (1 - u) + 0.04
        a = k * 2.399
        mb.add_sphere(0.055, rings=5, sectors=8, center=(tx + r * math.cos(a), y, tz + r * math.sin(a)),
                      material=bola_mats[k % 4])
    mb.add_star_3d(0.16, 0.07, 0.05, 5, center=(tx, 2.3, tz), material="Mat_Salon_Dorado")
    # Regalos bajo el arbol
    for (dx, dz, s, m) in ((-0.45, 0.4, 0.22, "Mat_Salon_Calcetin_Rojo"), (0.1, 0.55, 0.18, "Mat_Salon_Bola_Azul"),
                           (-0.15, 0.7, 0.15, "Mat_Salon_Dorado")):
        mb.add_box(size=(s, s * 0.8, s), center=(tx + dx, s * 0.4, tz + dz), rot=(0, 0.3, 0), material=m)

    # --- Mueble con TV de tubo (esquina trasera izquierda, epoca 80-90) ---
    vx, vz = -W / 2 + 0.75, -D / 2 + 0.35
    mb.add_box(size=(1.1, 0.55, 0.45), center=(vx, 0.275, vz), material="Mat_Salon_Mueble_Madera")
    mb.add_rounded_box(size=(0.62, 0.5, 0.45), radius=0.05, segs=1, center=(vx, 0.8, vz), material="Mat_Salon_TV_Carcasa")
    mb.add_box(size=(0.46, 0.36, 0.02), center=(vx - 0.05, 0.8, vz + 0.23), material="Mat_Salon_TV_Pantalla", outline=False)
    for sgn in (-1, 1):  # antena de cuernos en V
        th = -sgn * 0.45
        mb.add_cylinder(0.006, 0.006, 0.4, segs=4, center=(vx - math.sin(th) * 0.2, 1.05 + math.cos(th) * 0.2, vz),
                        rot=(0, 0, th), material="Mat_Salon_TV_Carcasa", outline=False)

    mesh_idx = scene.add_mesh_from_builder("Salon_Navidad_Mesh", mb)
    scene.add_node("Salon_Navidad_Root", mesh_idx=mesh_idx, is_root=True)
    return finish(scene, mat_colors, "salon_navidad",
                  "2. SALON NAVIDENO ANOS 80-90 (salon_navidad.glb)", "Diorama frente +Z", yaw=0.0, pitch=24.0)


# ---------------------------------------------------------------------------
# 3. BELEN (sin figuras de personas ni animales)
# ---------------------------------------------------------------------------
def build_belen():
    scene = GLBScene("Belen_Tradicional")
    mat_colors = {
        "Mat_Belen_Corcho": ("#A8784C", False),
        "Mat_Belen_Corcho_Oscuro": ("#7E5634", False),
        "Mat_Belen_Musgo": ("#4E7A3A", False),
        "Mat_Belen_Musgo_Oscuro": ("#3A6230", False),
        "Mat_Belen_Papel_Plata": ("#CDD3DC", False),
        "Mat_Belen_Arena": ("#D9C48F", False),
        "Mat_Belen_Base_Madera": ("#5E3E25", False),
        "Mat_Belen_Paja": ("#E3C065", False),
        "Mat_Belen_Casa_Cal": (BLANCO_ROTO, False),
        "Mat_Belen_Teja": ("#B5532F", False),
        "Mat_Belen_Hueco": (AZUL_NOCHE, False),
        "Mat_Belen_Ventana_Luz": ("#FFD27A", True),
        "Mat_Belen_Estrella": (DORADO, True),
        "Mat_Belen_Palmera_Hoja": ("#3F7D3A", False),
    }
    register_materials(scene, mat_colors, special={
        "Mat_Belen_Papel_Plata": dict(roughness=0.12, metallic=1.0),
    })
    mb = MeshBuilder(outline_thickness=0.008)

    BW, BD = 1.6, 1.0
    top = 0.05
    mb.add_box(size=(BW, 0.05, BD), center=(0, 0.025, 0), material="Mat_Belen_Base_Madera")

    # Rio de papel de plata cruzando el belen de izquierda a derecha (zona media)
    river = np.array([[x, top + 0.006, 0.06 + 0.07 * math.sin(x * 4.2)] for x in np.linspace(-0.8, 0.8, 26)],
                     dtype=np.float32)
    add_ribbon(mb, river, 0.13, "Mat_Belen_Papel_Plata", y_jitter=0.004, seed=11)

    rng = np.random.default_rng(5)
    # Colina trasera de corcho donde estan las casitas (mitad izquierda)
    for k in range(7):
        x = -0.72 + k * 0.16
        add_lowpoly_rock(mb, 0.16, center=(x, top + 0.07, -0.36 + rng.uniform(-0.03, 0.03)), scale=(1.2, 0.6, 0.9),
                         seed=100 + k, material="Mat_Belen_Corcho" if k % 2 else "Mat_Belen_Corcho_Oscuro")
    for k in range(4):
        x = -0.62 + k * 0.2
        add_lowpoly_rock(mb, 0.12, center=(x, top + 0.17, -0.41), scale=(1.3, 0.55, 0.8), seed=150 + k,
                         material="Mat_Belen_Corcho")
    # Parches de musgo
    moss_spots = [(-0.62, 0.32), (-0.35, 0.38), (0.3, 0.36), (0.62, 0.32), (0.7, -0.15), (-0.72, -0.12),
                  (0.12, -0.18), (-0.15, -0.16), (0.45, 0.42)]
    for k, (x, z) in enumerate(moss_spots):
        add_lowpoly_rock(mb, 0.09, center=(x, top + 0.005, z), scale=(1.4, 0.35, 1.1), seed=200 + k, flat_bottom=True,
                         material="Mat_Belen_Musgo" if k % 2 else "Mat_Belen_Musgo_Oscuro")
    # Camino de arena: delante -> puente -> portal
    bx = -0.02
    bz = 0.06 + 0.07 * math.sin(bx * 4.2)
    path_a = catmull_rom_chain([[-0.1, top, 0.5], [-0.06, top, 0.32], [bx, top, bz + 0.12]], samples_per_seg=4)
    path_b = catmull_rom_chain([[bx, top, bz - 0.12], [0.2, top, -0.12], [0.42, top, -0.2]], samples_per_seg=4)
    for p, sd in ((path_a, 3), (path_b, 4)):
        p[:, 1] = top + 0.004
        add_ribbon(mb, p, 0.09, "Mat_Belen_Arena", seed=sd)

    # Puente de corcho en arco sobre el rio (cruza en Z)
    mb.add_torus(0.11, 0.022, major_segs=8, minor_segs=5, arc=PI, center=(bx - 0.045, top, bz), rot=(-PI / 2, PI / 2, 0),
                 material="Mat_Belen_Corcho_Oscuro")
    mb.add_torus(0.11, 0.022, major_segs=8, minor_segs=5, arc=PI, center=(bx + 0.045, top, bz), rot=(-PI / 2, PI / 2, 0),
                 material="Mat_Belen_Corcho_Oscuro")
    for k in range(7):
        a = PI * (k + 0.5) / 7
        mb.add_box(size=(0.11, 0.014, 0.035), center=(bx, top + 0.11 * math.sin(a) + 0.02, bz - 0.11 * math.cos(a)),
                   rot=(a - PI / 2, 0, 0), material="Mat_Belen_Corcho", outline=False)

    # --- Portal de corcho (atras a la derecha) ---
    px, pz = 0.48, -0.3
    for k, (dx, dz, h) in enumerate(((-0.18, 0.0, 0.32), (0.18, 0.0, 0.3), (0.0, -0.14, 0.36))):
        for j in range(3):
            add_lowpoly_rock(mb, 0.07, center=(px + dx, top + 0.05 + j * 0.1, pz + dz),
                             scale=(0.75 if dz == 0 else 2.6, 0.8, 1.6 if dz == 0 else 0.7),
                             seed=300 + k * 10 + j, jitter=0.18,
                             material="Mat_Belen_Corcho" if (j + k) % 2 else "Mat_Belen_Corcho_Oscuro")
    # Tejado inclinado de corcho con vigas
    mb.add_box(size=(0.5, 0.03, 0.34), center=(px, top + 0.37, pz - 0.02), rot=(0.25, 0, 0), material="Mat_Belen_Corcho_Oscuro")
    for dx in (-0.16, 0.0, 0.16):
        mb.add_box(size=(0.025, 0.025, 0.38), center=(px + dx, top + 0.39, pz), rot=(0.25, 0, 0),
                   material="Mat_Belen_Base_Madera", outline=False)
    mb.add_cylinder(0.012, 0.012, 0.3, segs=5, center=(px - 0.2, top + 0.16, pz + 0.13), material="Mat_Belen_Base_Madera")
    mb.add_cylinder(0.012, 0.012, 0.3, segs=5, center=(px + 0.2, top + 0.16, pz + 0.13), material="Mat_Belen_Base_Madera")
    # Suelo de paja y pesebre vacio
    add_lowpoly_rock(mb, 0.15, center=(px, top + 0.005, pz + 0.02), scale=(1.3, 0.12, 0.9), seed=40, flat_bottom=True,
                     material="Mat_Belen_Paja", outline=False)
    mb.add_box(size=(0.12, 0.05, 0.07), center=(px, top + 0.045, pz + 0.01), material="Mat_Belen_Base_Madera")
    add_lowpoly_rock(mb, 0.05, center=(px, top + 0.075, pz + 0.01), scale=(1.1, 0.35, 0.6), seed=41,
                     material="Mat_Belen_Paja", outline=False)
    # Estrella de Belen sobre el portal
    mb.add_cylinder(0.004, 0.004, 0.25, segs=4, center=(px, top + 0.52, pz - 0.05), material="Mat_Belen_Base_Madera",
                    outline=False)
    mb.add_star_3d(0.06, 0.025, 0.02, 5, center=(px, top + 0.66, pz - 0.05), material="Mat_Belen_Estrella")
    mb.add_cylinder(0.006, 0.0, 0.16, segs=4, center=(px + 0.06, top + 0.6, pz - 0.05), rot=(0, 0, 0.9),
                    material="Mat_Belen_Estrella", outline=False)

    # --- Casitas de pueblo encaladas ---
    def casita(x, y, z, w, h, d, yaw):
        R = euler_to_mat3(0, yaw, 0)
        c = np.array([x, y, z], dtype=np.float32)
        mb.add_box(size=(w, h, d), center=(x, y + h / 2, z), rot=(0, yaw, 0), material="Mat_Belen_Casa_Cal")
        roof_c = c + np.array([0, h + 0.035, 0], np.float32)
        mb.add_cylinder(max(w, d) * 0.78, 0.0, 0.08, segs=4, center=tuple(roof_c), rot=(0, yaw + PI / 4, 0),
                        material="Mat_Belen_Teja")
        door = c + R @ np.array([0, 0.03, d / 2 + 0.002], np.float32)
        mb.add_box(size=(0.03, 0.05, 0.006), center=tuple(door), rot=(0, yaw, 0), material="Mat_Belen_Hueco", outline=False)
        win = c + R @ np.array([w * 0.28, h * 0.68, d / 2 + 0.002], np.float32)
        mb.add_box(size=(0.022, 0.022, 0.006), center=tuple(win), rot=(0, yaw, 0), material="Mat_Belen_Ventana_Luz",
                   outline=False)

    casita(-0.6, top + 0.17, -0.36, 0.13, 0.1, 0.1, 0.15)
    casita(-0.4, top + 0.22, -0.42, 0.11, 0.13, 0.09, -0.1)
    casita(-0.18, top + 0.17, -0.36, 0.12, 0.09, 0.1, 0.25)
    casita(-0.6, top + 0.0, 0.36, 0.12, 0.1, 0.1, 0.3)
    casita(0.66, top + 0.0, 0.38, 0.1, 0.09, 0.09, -0.35)

    # Palmeras
    for (x, z, h) in ((0.76, -0.12, 0.38), (-0.32, 0.34, 0.32), (0.2, 0.3, 0.28)):
        trunk = catmull_rom_chain([[x, top, z], [x + 0.02, top + h * 0.5, z], [x - 0.01, top + h, z]], samples_per_seg=3)
        mb.add_tube(trunk, radii=0.014, radial_segs=5, material="Mat_Belen_Corcho_Oscuro")
        for k in range(6):
            a = k * PI / 3
            mb.add_sphere(0.06, rings=3, sectors=5, scale=(1.6, 0.18, 0.45),
                          center=(x - 0.01 + 0.06 * math.cos(a), top + h + 0.0, z + 0.06 * math.sin(a)),
                          rot=(0, -a, -0.35), material="Mat_Belen_Palmera_Hoja")

    mesh_idx = scene.add_mesh_from_builder("Belen_Mesh", mb)
    scene.add_node("Belen_Root", mesh_idx=mesh_idx, is_root=True)
    return finish(scene, mat_colors, "belen", "3. BELEN TRADICIONAL (belen.glb)", "Sin figuras", yaw=18.0, pitch=34.0)


# ---------------------------------------------------------------------------
# 4. MESA CON ROSCON DE REYES
# ---------------------------------------------------------------------------
def build_mesa_roscon():
    scene = GLBScene("Mesa_Roscon")
    mat_colors = {
        "Mat_Mesa_Madera": ("#6E4527", False),
        "Mat_Mesa_Mantel": (BLANCO_ROTO, False),
        "Mat_Mesa_Mantel_Cenefa": (ROJO, False),
        "Mat_Roscon_Masa": ("#C98B45", False),
        "Mat_Roscon_Azucar": ("#FFFDF5", False),
        "Mat_Roscon_Almendra": ("#E8D3A6", False),
        "Mat_Fruta_Roja": ("#D2302C", False),
        "Mat_Fruta_Verde": ("#5FA640", False),
        "Mat_Fruta_Naranja": ("#F08A24", False),
        "Mat_Corona_Carton_Dorado": (DORADO, False),
        "Mat_Plato_Loza": ("#EDE7DA", False),
        "Mat_Taza_Azul": (AZUL_NOCHE, False),
        "Mat_Chocolate": ("#4A2A18", False),
        "Mat_Bolsa_Carbon": ("#1B2A4A", False),
        "Mat_Cinta_Dorada": (DORADO, False),
        "Mat_Carbon_Dulce": ("#1C1C22", False),
        "Mat_Churro": ("#D9A15A", False),
    }
    register_materials(scene, mat_colors, special={
        "Mat_Carbon_Dulce": dict(roughness=0.35),
        "Mat_Chocolate": dict(roughness=0.3),
    })
    mb = MeshBuilder(outline_thickness=0.006)

    # Mesa rectangular con mantel
    TW, TD, TH = 1.2, 0.8, 0.75
    for sx in (-1, 1):
        for sz in (-1, 1):
            mb.add_box(size=(0.06, TH - 0.04, 0.06), center=(sx * (TW / 2 - 0.08), (TH - 0.04) / 2, sz * (TD / 2 - 0.08)),
                       material="Mat_Mesa_Madera")
    mb.add_box(size=(TW, 0.04, TD), center=(0, TH - 0.02, 0), material="Mat_Mesa_Madera")
    mb.add_box(size=(TW + 0.06, 0.012, TD + 0.06), center=(0, TH + 0.006, 0), material="Mat_Mesa_Mantel")
    for sz in (-1, 1):
        mb.add_box(size=(TW + 0.06, 0.18, 0.01), center=(0, TH - 0.08, sz * (TD / 2 + 0.03)), material="Mat_Mesa_Mantel")
        mb.add_box(size=(TW + 0.062, 0.03, 0.012), center=(0, TH - 0.15, sz * (TD / 2 + 0.031)),
                   material="Mat_Mesa_Mantel_Cenefa", outline=False)
    for sx in (-1, 1):
        mb.add_box(size=(0.01, 0.18, TD + 0.06), center=(sx * (TW / 2 + 0.03), TH - 0.08, 0), material="Mat_Mesa_Mantel")
        mb.add_box(size=(0.012, 0.03, TD + 0.062), center=(sx * (TW / 2 + 0.031), TH - 0.15, 0),
                   material="Mat_Mesa_Mantel_Cenefa", outline=False)
    y0 = TH + 0.012

    # Fuente + roscon
    mb.add_cylinder(0.24, 0.2, 0.02, segs=18, center=(0, y0 + 0.01, 0), material="Mat_Plato_Loza")
    ry = y0 + 0.02
    mb.add_torus(0.15, 0.065, major_segs=20, minor_segs=8, center=(0, ry + 0.035, 0), material="Mat_Roscon_Masa")
    scale_last(mb, "Mat_Roscon_Masa", (1, 0.55, 1), (0, ry, 0))
    top_y = ry + 0.035 + 0.065 * 0.55
    rng = np.random.default_rng(21)
    fruit_mats = ["Mat_Fruta_Roja", "Mat_Fruta_Verde", "Mat_Fruta_Naranja"]
    for k in range(12):
        a = k * 2 * PI / 12
        cx, cz = 0.15 * math.cos(a), 0.15 * math.sin(a)
        m = fruit_mats[k % 3]
        if m == "Mat_Fruta_Naranja":
            mb.add_box(size=(0.05, 0.012, 0.03), center=(cx, top_y + 0.004, cz), rot=(0, -a, 0.15), material=m)
        elif m == "Mat_Fruta_Verde":
            mb.add_sphere(0.018, rings=4, sectors=7, scale=(1.8, 0.7, 0.9), center=(cx, top_y + 0.004, cz), rot=(0, -a, 0),
                          material=m)
        else:
            mb.add_sphere(0.02, rings=5, sectors=8, center=(cx, top_y + 0.008, cz), material=m)
        # azucar perlado y almendras entre la fruta
        a2 = a + PI / 12
        for j in range(3):
            rr = 0.15 + rng.uniform(-0.03, 0.03)
            mb.add_box(size=(0.01, 0.008, 0.01), center=(rr * math.cos(a2 + j * 0.06), top_y + 0.002, rr * math.sin(a2 + j * 0.06)),
                       rot=(0, rng.uniform(0, PI), 0), material="Mat_Roscon_Azucar", outline=False)
        mb.add_sphere(0.012, rings=3, sectors=6, scale=(1.6, 0.4, 0.9),
                      center=(0.13 * math.cos(a2), top_y - 0.002, 0.13 * math.sin(a2)), rot=(0, -a2, 0),
                      material="Mat_Roscon_Almendra", outline=False)

    # Corona de carton dorada apoyada encima del roscon
    cy = top_y - 0.004
    cr = 0.115
    mb.add_cylinder(cr, cr, 0.045, segs=16, center=(0, cy + 0.0225, 0), cap_bot=False, cap_top=False,
                    material="Mat_Corona_Carton_Dorado")
    scene.materials["Mat_Corona_Carton_Dorado"]["doubleSided"] = True
    for k in range(8):
        a = k * 2 * PI / 8
        mb.add_cylinder(0.03, 0.0, 0.05, segs=4, center=(cr * math.sin(a), cy + 0.07, cr * math.cos(a)),
                        rot=(0, a + PI / 4, 0), material="Mat_Corona_Carton_Dorado")
        mb.add_sphere(0.008, rings=3, sectors=5, center=((cr + 0.004) * math.sin(a + PI / 8), cy + 0.022,
                                                         (cr + 0.004) * math.cos(a + PI / 8)),
                      material="Mat_Fruta_Roja", outline=False)

    # Tazas de chocolate caliente con plato
    cup_pos = [(-0.42, 0.22), (0.42, 0.22), (-0.38, -0.22), (0.4, -0.2)]
    for i, (x, z) in enumerate(cup_pos):
        mb.add_cylinder(0.075, 0.07, 0.012, segs=12, center=(x, y0 + 0.006, z), material="Mat_Plato_Loza")
        mb.add_cylinder(0.04, 0.05, 0.085, segs=12, center=(x, y0 + 0.055, z), cap_top=False,
                        material="Mat_Taza_Azul" if i % 2 else "Mat_Plato_Loza")
        mb.add_cylinder(0.047, 0.047, 0.004, segs=12, center=(x, y0 + 0.09, z), material="Mat_Chocolate", outline=False)
        hx = 1 if x > 0 else -1
        mb.add_torus(0.022, 0.006, major_segs=8, minor_segs=4, center=(x + hx * 0.055, y0 + 0.058, z), rot=(PI / 2, 0, 0),
                     material="Mat_Taza_Azul" if i % 2 else "Mat_Plato_Loza")

    # Plato de churros (toque espanol)
    mb.add_cylinder(0.11, 0.09, 0.015, segs=12, center=(0.0, y0 + 0.008, 0.29), material="Mat_Plato_Loza")
    for k in range(4):
        pts = catmull_rom_chain([[-0.07, 0, 0], [0, 0.012, 0.01 * (k % 2)], [0.07, 0, 0]], samples_per_seg=3)
        pts = pts + np.array([0.0, y0 + 0.025 + (k // 2) * 0.016, 0.26 + 0.022 * k - 0.01], np.float32)
        mb.add_tube(pts, radii=0.011, radial_segs=5, material="Mat_Churro")

    # Bolsa de carbon dulce
    bx, bz = 0.02, -0.31
    mb.add_sphere(0.085, rings=6, sectors=10, scale=(1.0, 0.95, 0.8), center=(bx, y0 + 0.08, bz), material="Mat_Bolsa_Carbon")
    mb.add_cylinder(0.035, 0.08, 0.06, segs=9, center=(bx, y0 + 0.19, bz), cap_bot=False, material="Mat_Bolsa_Carbon")
    mb.add_torus(0.05, 0.008, major_segs=10, minor_segs=4, center=(bx, y0 + 0.16, bz), material="Mat_Cinta_Dorada")
    mb.add_sphere(0.018, rings=4, sectors=6, scale=(1.5, 0.7, 0.8), center=(bx + 0.03, y0 + 0.165, bz + 0.05),
                  material="Mat_Cinta_Dorada")
    mb.add_sphere(0.018, rings=4, sectors=6, scale=(1.5, 0.7, 0.8), center=(bx - 0.01, y0 + 0.165, bz + 0.055),
                  material="Mat_Cinta_Dorada")
    for k in range(4):
        add_lowpoly_rock(mb, 0.028, center=(bx + rng.uniform(-0.03, 0.03), y0 + 0.215, bz + rng.uniform(-0.03, 0.03)),
                         rings=3, sectors=5, seed=500 + k, material="Mat_Carbon_Dulce")
    for k in range(3):
        add_lowpoly_rock(mb, 0.025, center=(bx + 0.1 + 0.035 * k, y0 + 0.018, bz + 0.07 - 0.02 * k), rings=3, sectors=5,
                         seed=520 + k, flat_bottom=True, material="Mat_Carbon_Dulce")

    mesh_idx = scene.add_mesh_from_builder("Mesa_Roscon_Mesh", mb)
    scene.add_node("Mesa_Roscon_Root", mesh_idx=mesh_idx, is_root=True)
    return finish(scene, mat_colors, "mesa_roscon", "4. MESA CON ROSCON DE REYES (mesa_roscon.glb)", "Frente +Z",
                  yaw=20.0, pitch=36.0)


# ---------------------------------------------------------------------------
# 5. TORRE DEL RELOJ (inspirada en la Real Casa de Correos, sin rotulos)
# ---------------------------------------------------------------------------
def build_puerta_del_sol_reloj():
    scene = GLBScene("Puerta_Del_Sol_Reloj")
    mat_colors = {
        "Mat_Reloj_Ladrillo": ("#B35A43", False),
        "Mat_Reloj_Piedra": (BLANCO_ROTO, False),
        "Mat_Reloj_Granito": ("#B8B2A6", False),
        "Mat_Reloj_Ventana": (AZUL_NOCHE, False),
        "Mat_Reloj_Ventana_Luz": ("#FFD27A", True),
        "Mat_Reloj_Forja": ("#22232B", False),
        "Mat_Reloj_Esfera": ("#FFF8E6", True),
        "Mat_Reloj_Agujas": ("#14141A", False),
        "Mat_Reloj_Bola_Dorada": (DORADO, False),
        "Mat_Reloj_Campana": ("#8C6A3A", False),
        "Mat_Reloj_Pizarra": ("#3B4152", False),
        "Mat_Reloj_Bandera_Rojo": (ROJO, False),
    }
    register_materials(scene, mat_colors, special={
        "Mat_Reloj_Bola_Dorada": dict(roughness=0.3, metallic=0.85),
        "Mat_Reloj_Esfera": dict(roughness=0.5, emissive_hex="#FFF3D6", emissive_strength=1.0),
    })
    mb = MeshBuilder(outline_thickness=0.04)

    FW, FH, FD = 10.0, 11.5, 2.0
    fz = 0.0  # plano de fachada (frente +Z)
    # Cuerpo principal de ladrillo
    mb.add_box(size=(FW, FH, FD), center=(0, FH / 2, -FD / 2), material="Mat_Reloj_Ladrillo")
    # Zocalo de granito, impostas y cornisa de piedra
    mb.add_box(size=(FW + 0.1, 1.2, 0.12), center=(0, 0.6, 0.06), material="Mat_Reloj_Granito")
    mb.add_box(size=(FW + 0.1, 0.2, 0.2), center=(0, 4.0, 0.1), material="Mat_Reloj_Piedra")
    mb.add_box(size=(FW + 0.4, 0.45, 0.45), center=(0, FH - 0.2, 0.0), material="Mat_Reloj_Piedra")
    # Pilastras de esquina y centrales
    for x in (-FW / 2 + 0.3, -1.7, 1.7, FW / 2 - 0.3):
        mb.add_box(size=(0.6, FH - 0.6, 0.14), center=(x, (FH - 0.6) / 2, 0.07), material="Mat_Reloj_Piedra")

    # Planta baja: tres arcos de acceso (oscuros, sin rotulos)
    for x in (-1.0, 0.0, 1.0):
        mb.add_box(size=(0.75, 2.4, 0.06), center=(x, 1.2 + 0.05, 0.03), material="Mat_Reloj_Ventana")
        mb.add_cylinder(0.375, 0.375, 0.06, segs=10, center=(x, 2.45, 0.03), rot=(PI / 2, 0, 0), material="Mat_Reloj_Ventana",
                        outline=False)
        mb.add_box(size=(0.95, 0.18, 0.1), center=(x, 2.95, 0.05), material="Mat_Reloj_Piedra", outline=False)
    for x in (-3.8, -2.6, 2.6, 3.8):
        mb.add_box(size=(0.7, 1.6, 0.06), center=(x, 2.2, 0.03), material="Mat_Reloj_Ventana", outline=False)
        mb.add_box(size=(0.9, 0.15, 0.1), center=(x, 3.1, 0.05), material="Mat_Reloj_Piedra", outline=False)

    # Plantas superiores: balcones con forja y frontones
    rng = np.random.default_rng(9)
    cols = [-3.8, -2.6, -1.0, 0.0, 1.0, 2.6, 3.8]
    for fl, yb in enumerate((4.3, 7.4)):
        for x in cols:
            lit = rng.random() < 0.35
            mb.add_box(size=(0.95, 2.2, 0.08), center=(x, yb + 1.15, 0.04), material="Mat_Reloj_Piedra", outline=False)
            mb.add_box(size=(0.7, 1.9, 0.1), center=(x, yb + 1.05, 0.05),
                       material="Mat_Reloj_Ventana_Luz" if lit else "Mat_Reloj_Ventana", outline=False)
            # Frontoncillo
            mb.add_box(size=(1.1, 0.16, 0.22), center=(x, yb + 2.35, 0.11), material="Mat_Reloj_Piedra")
            # Balcon
            mb.add_box(size=(1.2, 0.12, 0.55), center=(x, yb, 0.27), material="Mat_Reloj_Granito")
            mb.add_box(size=(1.2, 0.05, 0.05), center=(x, yb + 0.95, 0.52), material="Mat_Reloj_Forja")
            for k in range(6):
                mb.add_box(size=(0.03, 0.9, 0.03), center=(x - 0.55 + k * 0.22, yb + 0.5, 0.52), material="Mat_Reloj_Forja",
                           outline=False)

    # Atico central sobre la cornisa
    ay = FH
    mb.add_box(size=(4.2, 1.1, 1.6), center=(0, ay + 0.55, -0.9), material="Mat_Reloj_Ladrillo")
    mb.add_box(size=(4.4, 0.2, 1.7), center=(0, ay + 1.15, -0.9), material="Mat_Reloj_Piedra")
    # Balaustrada lateral sobre la cornisa
    for sgn in (-1, 1):
        for k in range(9):
            mb.add_cylinder(0.07, 0.07, 0.55, segs=5, center=(sgn * (2.6 + k * 0.28), ay + 0.28, 0.0),
                            material="Mat_Reloj_Piedra", outline=False)
        mb.add_box(size=(2.6, 0.12, 0.22), center=(sgn * (3.7), ay + 0.6, 0.0), material="Mat_Reloj_Piedra")

    # Cuerpo de la torre del reloj
    ty = ay + 1.25
    tw, th, td = 2.4, 2.7, 1.6
    mb.add_box(size=(tw, th, td), center=(0, ty + th / 2, -0.9), material="Mat_Reloj_Piedra")
    mb.add_box(size=(tw + 0.3, 0.25, td + 0.3), center=(0, ty + th + 0.12, -0.9), material="Mat_Reloj_Piedra")
    # Remate curvo a los lados de la torre (volutas)
    for sgn in (-1, 1):
        mb.add_torus(0.45, 0.13, major_segs=8, minor_segs=5, arc=PI / 2, center=(sgn * (tw / 2), ty + 0.0, -0.1),
                     rot=(PI / 2, 0, PI / 2 if sgn < 0 else 0), material="Mat_Reloj_Piedra")
    # Esfera del reloj (sin numeros, solo marcas)
    cy = ty + th / 2 + 0.05
    czf = -0.9 + td / 2
    mb.add_cylinder(0.92, 0.92, 0.12, segs=24, center=(0, cy, czf + 0.06), rot=(PI / 2, 0, 0), material="Mat_Reloj_Forja")
    mb.add_cylinder(0.82, 0.82, 0.04, segs=24, center=(0, cy, czf + 0.14), rot=(PI / 2, 0, 0), material="Mat_Reloj_Esfera",
                    outline=False)
    for k in range(12):
        a = k * 2 * PI / 12
        L = 0.17 if k % 3 == 0 else 0.1
        r = 0.68
        mb.add_box(size=(0.05 if k % 3 else 0.08, L, 0.02), center=(r * math.sin(a), cy + r * math.cos(a), czf + 0.17),
                   rot=(0, 0, -a), material="Mat_Reloj_Agujas", outline=False)
    # Agujas casi a las 12 (campanadas): 11:58
    for (L, w, ang) in ((0.42, 0.06, -0.02), (0.6, 0.04, -2 * PI * 58 / 60)):
        mb.add_box(size=(w, L, 0.02), center=(L / 2 * math.sin(-ang), cy + L / 2 * math.cos(-ang), czf + 0.19),
                   rot=(0, 0, ang), material="Mat_Reloj_Agujas", outline=False)
    mb.add_cylinder(0.05, 0.05, 0.04, segs=8, center=(0, cy, czf + 0.2), rot=(PI / 2, 0, 0), material="Mat_Reloj_Agujas",
                    outline=False)

    # Templete de forja con campana, mastil y bola dorada
    by = ty + th + 0.25
    mb.add_cylinder(1.0, 1.0, 0.15, segs=8, center=(0, by + 0.075, -0.9), material="Mat_Reloj_Pizarra")
    for k in range(4):
        a = PI / 4 + k * PI / 2
        p0 = [0.85 * math.cos(a), by + 0.15, -0.9 + 0.85 * math.sin(a)]
        p1 = [0.75 * math.cos(a), by + 1.1, -0.9 + 0.75 * math.sin(a)]
        p2 = [0.3 * math.cos(a), by + 2.0, -0.9 + 0.3 * math.sin(a)]
        p3 = [0.04 * math.cos(a), by + 2.35, -0.9 + 0.04 * math.sin(a)]
        mb.add_tube(catmull_rom_chain([p0, p1, p2, p3], samples_per_seg=4), radii=0.05, radial_segs=5,
                    material="Mat_Reloj_Forja")
    mb.add_torus(0.78, 0.035, major_segs=16, minor_segs=4, center=(0, by + 1.0, -0.9), material="Mat_Reloj_Forja")
    # Campana
    mb.add_cylinder(0.35, 0.18, 0.5, segs=10, center=(0, by + 0.75, -0.9), material="Mat_Reloj_Campana")
    mb.add_sphere(0.18, rings=4, sectors=10, center=(0, by + 1.0, -0.9), material="Mat_Reloj_Campana")
    # Mastil + bola dorada (baja en Nochevieja)
    mb.add_cylinder(0.06, 0.05, 2.6, segs=6, center=(0, by + 2.3 + 1.3, -0.9), material="Mat_Reloj_Forja")
    mb.add_sphere(0.42, rings=8, sectors=14, center=(0, by + 3.3, -0.9), material="Mat_Reloj_Bola_Dorada")
    mb.add_torus(0.43, 0.03, major_segs=14, minor_segs=4, center=(0, by + 3.3, -0.9), material="Mat_Reloj_Forja")
    # Veleta (forma simple, sin texto)
    mb.add_box(size=(0.6, 0.04, 0.04), center=(0, by + 4.75, -0.9), material="Mat_Reloj_Forja")
    mb.add_cylinder(0.08, 0.0, 0.18, segs=4, center=(0.36, by + 4.75, -0.9), rot=(0, 0, -PI / 2), material="Mat_Reloj_Forja")

    mesh_idx = scene.add_mesh_from_builder("Torre_Reloj_Mesh", mb)
    scene.add_node("Puerta_Del_Sol_Reloj_Root", mesh_idx=mesh_idx, is_root=True)
    return finish(scene, mat_colors, "puerta_del_sol_reloj",
                  "5. TORRE DEL RELOJ - CAMPANADAS (puerta_del_sol_reloj.glb)", "Sin rotulos", yaw=24.0, pitch=14.0)


# ---------------------------------------------------------------------------
# 6. KIT DE REGALOS (8 nodos separados)
# ---------------------------------------------------------------------------
def build_kit_regalos():
    scene = GLBScene("Kit_Regalos")
    mat_colors = {
        "Mat_Regalo_Rojo": (ROJO, False),
        "Mat_Regalo_Azul": (AZUL_NOCHE, False),
        "Mat_Regalo_Dorado": (DORADO, False),
        "Mat_Regalo_Blanco": (BLANCO_ROTO, False),
        "Mat_Regalo_Verde": ("#2E7D5B", False),
        "Mat_Regalo_Morado": ("#5B3A7A", False),
        "Mat_Regalo_Rosa": ("#D9707A", False),
    }
    register_materials(scene, mat_colors)

    def bow(mb, top_y, size, mat, style, R=np.eye(3), yaw=0.0):
        s = size
        if style == "lazo":
            for sgn in (-1, 1):
                mb.add_sphere(0.5 * s, rings=5, sectors=8, scale=(1.3, 0.65, 0.7),
                              center=(sgn * 0.45 * s * math.cos(yaw), top_y + 0.28 * s, -sgn * 0.45 * s * math.sin(yaw)),
                              rot=(0, yaw, sgn * 0.35), material=mat)
            mb.add_sphere(0.22 * s, rings=4, sectors=7, center=(0, top_y + 0.2 * s, 0), material=mat)
        elif style == "aros":
            for k in range(3):
                mb.add_torus(0.35 * s, 0.07 * s, major_segs=10, minor_segs=4, center=(0, top_y + 0.32 * s, 0),
                             rot=(PI / 2, k * PI / 3 + yaw, 0), material=mat)
        elif style == "estrella":
            mb.add_star_3d(0.6 * s, 0.26 * s, 0.18 * s, 5, center=(0, top_y + 0.6 * s, 0), rot=(0, yaw, 0), material=mat)
        elif style == "pompon":
            mb.add_sphere(0.4 * s, rings=6, sectors=9, center=(0, top_y + 0.32 * s, 0), material=mat)
        elif style == "rizos":
            for k in range(5):
                a = k * 2 * PI / 5 + yaw
                pts = catmull_rom_chain([[0, top_y, 0], [0.35 * s * math.cos(a), top_y + 0.3 * s, 0.35 * s * math.sin(a)],
                                         [0.6 * s * math.cos(a), top_y + 0.05 * s, 0.6 * s * math.sin(a)]],
                                        samples_per_seg=3)
                mb.add_tube(pts, radii=0.05 * s, radial_segs=4, material=mat)

    def box_gift(size, body, ribbon, style, yaw=0.0, bow_size=None):
        mb = MeshBuilder(outline_thickness=0.008)
        sx, sy, sz = size
        mb.add_rounded_box(size=size, radius=min(size) * 0.08, segs=1, center=(0, sy / 2, 0), rot=(0, yaw, 0), material=body)
        mb.add_box(size=(sx + 0.012, sy + 0.012, sz * 0.18), center=(0, sy / 2, 0), rot=(0, yaw, 0), material=ribbon,
                   outline=False)
        mb.add_box(size=(sx * 0.18, sy + 0.012, sz + 0.012), center=(0, sy / 2, 0), rot=(0, yaw, 0), material=ribbon,
                   outline=False)
        bow(mb, sy, bow_size or min(sx, sz) * 0.32, ribbon, style, yaw=yaw)
        return mb

    def round_gift(r, h, body, ribbon, style):
        mb = MeshBuilder(outline_thickness=0.008)
        mb.add_cylinder(r, r, h, segs=16, center=(0, h / 2, 0), material=body)
        mb.add_cylinder(r * 1.04, r * 1.04, h * 0.22, segs=16, center=(0, h - h * 0.11, 0), material=body)  # tapa
        mb.add_box(size=(r * 2.04, h + 0.01, r * 0.3), center=(0, h / 2 + 0.003, 0), material=ribbon, outline=False)
        mb.add_box(size=(r * 0.3, h + 0.01, r * 2.04), center=(0, h / 2 + 0.003, 0), material=ribbon, outline=False)
        bow(mb, h, r * 0.6, ribbon, style)
        return mb

    def stacked_gift():
        mb = MeshBuilder(outline_thickness=0.008)
        mb.add_rounded_box(size=(0.3, 0.16, 0.3), radius=0.02, segs=1, center=(0, 0.08, 0), material="Mat_Regalo_Verde")
        mb.add_box(size=(0.312, 0.172, 0.05), center=(0, 0.08, 0), material="Mat_Regalo_Rojo", outline=False)
        mb.add_rounded_box(size=(0.2, 0.13, 0.2), radius=0.018, segs=1, center=(0, 0.225, 0), rot=(0, 0.4, 0),
                           material="Mat_Regalo_Blanco")
        mb.add_box(size=(0.04, 0.142, 0.212), center=(0, 0.225, 0), rot=(0, 0.4, 0), material="Mat_Regalo_Rojo", outline=False)
        bow(mb, 0.29, 0.07, "lazo", "lazo", yaw=0.4) if False else bow(mb, 0.29, 0.07, "Mat_Regalo_Rojo", "lazo", yaw=0.4)
        return mb

    gifts = [
        ("Regalo_01", box_gift((0.32, 0.32, 0.32), "Mat_Regalo_Rojo", "Mat_Regalo_Dorado", "lazo")),
        ("Regalo_02", box_gift((0.22, 0.48, 0.22), "Mat_Regalo_Azul", "Mat_Regalo_Blanco", "aros")),
        ("Regalo_03", box_gift((0.5, 0.14, 0.34), "Mat_Regalo_Dorado", "Mat_Regalo_Rojo", "lazo")),
        ("Regalo_04", round_gift(0.15, 0.24, "Mat_Regalo_Blanco", "Mat_Regalo_Verde", "pompon")),
        ("Regalo_05", box_gift((0.18, 0.18, 0.18), "Mat_Regalo_Verde", "Mat_Regalo_Dorado", "estrella")),
        ("Regalo_06", box_gift((0.6, 0.12, 0.14), "Mat_Regalo_Morado", "Mat_Regalo_Dorado", "rizos", bow_size=0.07)),
        ("Regalo_07", stacked_gift()),
        ("Regalo_08", box_gift((0.38, 0.26, 0.28), "Mat_Regalo_Rosa", "Mat_Regalo_Azul", "aros")),
    ]
    # Cuadricula 4 x 2 (separacion 0.8 m) para que no se solapen
    child_nodes = []
    for i, (name, mb) in enumerate(gifts):
        col, row = i % 4, i // 4
        mesh_idx = scene.add_mesh_from_builder(name + "_Mesh", mb)
        child_nodes.append(scene.add_node(name, mesh_idx=mesh_idx,
                                          translation=(-1.2 + col * 0.8, 0.0, -0.4 + row * 0.8)))
    scene.add_node("Kit_Regalos_Root", children=child_nodes, is_root=True)
    return finish(scene, mat_colors, "kit_regalos", "6. KIT DE REGALOS (kit_regalos.glb)",
                  "8 nodos Regalo_01..08", yaw=12.0, pitch=30.0)


# ---------------------------------------------------------------------------
# 7. COPOS DE NIEVE (6 nodos separados)
# ---------------------------------------------------------------------------
def build_copos_nieve():
    scene = GLBScene("Copos_Nieve")
    mat_colors = {
        "Mat_Copo_BlancoRoto": (BLANCO_ROTO, False),
        "Mat_Copo_Hielo": ("#BFD9EE", False),
    }
    register_materials(scene, mat_colors)
    T = 0.018  # grosor de los copos (plano XY, frente +Z)
    R = 0.15   # radio aproximado

    def arm(mb, ang, r0, r1, w, mat, outline=True):
        L = r1 - r0
        rm = (r0 + r1) / 2
        mb.add_box(size=(w, L, T), center=(rm * -math.sin(ang), rm * math.cos(ang), 0), rot=(0, 0, ang), material=mat,
                   outline=outline)

    def branch(mb, ang, r_at, length, w, spread, mat):
        bx, by = r_at * -math.sin(ang), r_at * math.cos(ang)
        for sgn in (-1, 1):
            a2 = ang + sgn * spread
            mb.add_box(size=(w, length, T * 0.9), center=(bx + length / 2 * -math.sin(a2), by + length / 2 * math.cos(a2), 0),
                       rot=(0, 0, a2), material=mat)

    def copo(design):
        mb = MeshBuilder(outline_thickness=0.006)
        A = [k * PI / 3 for k in range(6)]
        m1, m2 = "Mat_Copo_BlancoRoto", "Mat_Copo_Hielo"
        if design == 1:      # estrella simple con ramitas en V
            mb.add_cylinder(0.03, 0.03, T, segs=6, rot=(PI / 2, 0, 0), material=m1)
            for a in A:
                arm(mb, a, 0.0, R, 0.022, m1)
                branch(mb, a, R * 0.6, 0.055, 0.016, 0.7, m1)
        elif design == 2:    # dendrita con dos niveles de ramas
            for a in A:
                arm(mb, a, 0.0, R, 0.018, m1)
                branch(mb, a, R * 0.4, 0.05, 0.013, 0.95, m2)
                branch(mb, a, R * 0.7, 0.04, 0.013, 0.8, m1)
                branch(mb, a, R * 0.9, 0.025, 0.012, 0.7, m2)
        elif design == 3:    # placa hexagonal con hexagono interior y puntas
            mb.add_cylinder(0.075, 0.075, T, segs=6, rot=(PI / 2, 0, 0), material=m2)
            mb.add_torus(0.045, 0.007, major_segs=6, minor_segs=4, rot=(PI / 2, 0, 0), material=m1, outline=False)
            for a in A:
                arm(mb, a, 0.06, R, 0.02, m1)
                mb.add_cylinder(0.022, 0.0, 0.04, segs=4, center=(R * -math.sin(a), R * math.cos(a), 0),
                                rot=(0, 0, a), material=m1)
        elif design == 4:    # brazos con bolitas y anillo
            mb.add_sphere(0.03, rings=4, sectors=8, scale=(1, 1, 0.6), material=m1)
            mb.add_torus(0.085, 0.01, major_segs=12, minor_segs=4, rot=(PI / 2, 0, 0), material=m2)
            for a in A:
                arm(mb, a, 0.0, R * 0.92, 0.018, m1)
                mb.add_sphere(0.022, rings=4, sectors=6, center=(R * -math.sin(a), R * math.cos(a), 0), material=m2)
        elif design == 5:    # helecho: brazos anchos con 12 puntas (6 largas + 6 cortas)
            mb.add_cylinder(0.035, 0.035, T, segs=12, rot=(PI / 2, 0, 0), material=m2)
            for a in A:
                arm(mb, a, 0.0, R, 0.028, m1)
                arm(mb, a + PI / 6, 0.0, R * 0.55, 0.018, m2)
                branch(mb, a, R * 0.78, 0.045, 0.014, 0.6, m1)
        else:                # brazos con placas hexagonales y chevrons
            mb.add_cylinder(0.04, 0.04, T, segs=6, rot=(PI / 2, 0, 0), material=m2)
            for a in A:
                arm(mb, a, 0.0, R * 0.95, 0.016, m1)
                for rr, pr in ((0.55, 0.026), (0.95, 0.03)):
                    mb.add_cylinder(pr, pr, T * 1.1, segs=6, center=(R * rr * -math.sin(a), R * rr * math.cos(a), 0),
                                    rot=(PI / 2, 0, 0), material=m2)
                branch(mb, a, R * 0.3, 0.04, 0.012, 0.75, m1)
                branch(mb, a, R * 0.75, 0.035, 0.012, 0.75, m1)
        return mb

    child_nodes = []
    for i in range(6):
        mb = copo(i + 1)
        name = f"Copo_{i + 1:02d}"
        mesh_idx = scene.add_mesh_from_builder(name + "_Mesh", mb)
        child_nodes.append(scene.add_node(name, mesh_idx=mesh_idx, translation=(-1.0 + i * 0.4, 0.0, 0.0)))
    scene.add_node("Copos_Nieve_Root", children=child_nodes, is_root=True)
    return finish(scene, mat_colors, "copos_nieve", "7. COPOS DE NIEVE (copos_nieve.glb)",
                  "6 nodos Copo_01..06", yaw=0.0, pitch=8.0)


# ---------------------------------------------------------------------------
if __name__ == "__main__":
    builders = [
        ("calle_espanola_noche.glb", build_calle_espanola_noche),
        ("salon_navidad.glb", build_salon_navidad),
        ("belen.glb", build_belen),
        ("mesa_roscon.glb", build_mesa_roscon),
        ("puerta_del_sol_reloj.glb", build_puerta_del_sol_reloj),
        ("kit_regalos.glb", build_kit_regalos),
        ("copos_nieve.glb", build_copos_nieve),
    ]
    results = {}
    for fname, fn in builders:
        print(f"Generando {fname} ...", flush=True)
        results[fname] = fn()

    print()
    hdr = f"{'Archivo':26s} | {'Dimensiones X x Y x Z (m)':27s} | {'Triangulos':>10s} | {'<20k':4s} | Materiales"
    print(hdr)
    print("-" * len(hdr) + "-" * 60)
    all_ok = True
    for fname, (stats, mats) in results.items():
        d = stats["dims"]
        ok = stats["total_tris"] < TRI_LIMIT
        all_ok &= ok
        dims = f"{d[0]:6.2f} x {d[1]:6.2f} x {d[2]:6.2f}"
        print(f"{fname:26s} | {dims:27s} | {stats['total_tris']:10,d} | {'OK' if ok else 'NO':4s} | {', '.join(mats)}")
    print()
    print("TODOS LOS MODELOS < 20.000 TRIANGULOS" if all_ok else "ATENCION: algun modelo supera 20.000 triangulos")
