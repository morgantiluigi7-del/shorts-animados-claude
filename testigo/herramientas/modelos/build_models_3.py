"""
build_models_3.py  -  Tercera tanda de modelos navidenos (Testigo del Pasado)

Misma base que build_models.py y build_models_2.py:
  - glb_engine.py (MeshBuilder, GLBScene, render_scene_preview, animaciones glTF)
  - utilidades de build_models_2.py (materiales, rocas low-poly, cintas)
  - contorno cartoon "Mat_Outline_Black", origen en la base centrada, Y arriba, frente +Z
  - nodos animados siempre como HIJOS de un nodo raiz estatico (como el camello),
    para que normalize_to_ground no choque con las pistas de animacion.
  - sin personas, animales, texto, letras ni rotulos.

Uso:  python build_models_3.py   (genera todo en ./modelos_navidad/ y valida)
"""
import os
import json
import math
import struct
import numpy as np
from glb_engine import MeshBuilder, GLBScene, catmull_rom_chain, euler_to_quat
from build_models_2 import (
    OUT_DIR, TRI_LIMIT, DORADO, AZUL_NOCHE, ROJO, BLANCO_ROTO, PI,
    register_materials, add_lowpoly_rock, add_ribbon, scale_last, finish,
)

os.makedirs(OUT_DIR, exist_ok=True)

# Tonos de apoyo
NIEVE = "#EEF3F8"
NIEVE_SOMBRA = "#C9D7E6"
HIELO = "#BFD9EE"
PINO = "#2F6B4F"
MADERA = "#8A5A3A"
MADERA_OSCURA = "#5E3B24"
LUZ_CALIDA = "#FFD27A"
ARENA = "#E2C28A"
ARENA_OSCURA = "#C9A26A"
TERRACOTA = "#B5532F"


# ---------------------------------------------------------------------------
# Utilidades de animacion (bucles perfectos: primer y ultimo fotograma iguales)
# ---------------------------------------------------------------------------
def loop_times(duration, n=33):
    return np.linspace(0.0, duration, n, dtype=np.float32)


def wrapped_times(duration, phase, n=33, eps=0.002):
    """Tiempos de muestreo + dos claves pegadas en el instante en que u=(t/T+phase) da la vuelta,
    para que el salto de vuelta al inicio sea instantaneo (y oculto con escala 0)."""
    t = list(np.linspace(0.0, duration, n))
    t_wrap = ((1.0 - phase) % 1.0) * duration
    if 1e-4 < t_wrap < duration - 1e-4:
        t += [t_wrap - eps, t_wrap]
    t = np.array(sorted(set(round(x, 5) for x in t)), dtype=np.float32)
    return t


def track(node, path, times, values):
    return {"node_idx": node, "path": path, "times": np.asarray(times, np.float32), "values": [list(v) for v in values]}


def add_palm(mb, x, z, h, base_y=0.0, lean=0.12, trunk_r=0.07, leaf=0.55, trunk_mat="Mat_Palmera_Tronco",
             leaf_mat="Mat_Palmera_Hoja", n_leaves=7):
    trunk = catmull_rom_chain([[x, base_y, z], [x + lean * 0.4, base_y + h * 0.5, z], [x + lean, base_y + h, z]],
                              samples_per_seg=3)
    mb.add_tube(trunk, radii=np.linspace(trunk_r, trunk_r * 0.7, len(trunk)), radial_segs=6, material=trunk_mat)
    # anillos del tronco
    for k in range(1, 4):
        p = trunk[int(len(trunk) * k / 4)]
        mb.add_torus(trunk_r * 0.95, trunk_r * 0.18, major_segs=6, minor_segs=3, center=tuple(p), material=trunk_mat,
                     outline=False)
    top = trunk[-1]
    for k in range(n_leaves):
        a = k * 2 * PI / n_leaves
        d = np.array([math.cos(a), 0, math.sin(a)], np.float32)
        pts = [top, top + d * leaf * 0.5 + np.array([0, leaf * 0.22, 0]), top + d * leaf - np.array([0, leaf * 0.25, 0])]
        pts = catmull_rom_chain(pts, samples_per_seg=3)
        prof = np.interp(np.linspace(0, 1, len(pts)), [0, 0.3, 0.7, 1], [0.05, 0.13, 0.08, 0.01]) * leaf
        mb.add_tube(pts, radii=prof, radial_segs=4, scale_xy=(0.35, 1.0), material=leaf_mat)
    mb.add_sphere(trunk_r * 1.2, rings=4, sectors=6, center=tuple(top), material=trunk_mat)


def add_gable(mb, width, height, depth, base_center, material, outline=True):
    """Prisma triangular (hastial de tejado a dos aguas), base apoyada en base_center, cumbrera en eje Z."""
    bx, by, bz = base_center
    hw, hd = width / 2, depth / 2
    F = [np.array(p, np.float32) for p in ((-hw, 0, hd), (hw, 0, hd), (0, height, hd))]
    B = [p - np.array([0, 0, depth], np.float32) for p in F]
    faces = [(F[0], F[1], F[2]), (B[0], B[2], B[1]),
             (F[1], B[1], B[2]), (F[1], B[2], F[2]), (B[0], F[0], F[2]), (B[0], F[2], B[2]),
             (F[0], B[0], B[1]), (F[0], B[1], F[1])]
    verts, norms, idx = [], [], []
    for (a, b, c) in faces:
        n = np.cross(b - a, c - a)
        n /= np.linalg.norm(n)
        k = len(verts)
        verts += [a, b, c]
        norms += [n, n, n]
        idx += [k, k + 1, k + 2]
    v = np.array(verts, np.float32) + np.array([bx, by, bz], np.float32)
    mb._add_raw(v, np.array(norms, np.float32), idx, material, outline)


def add_curtain(mb, xs, y_bot, y_top, z_of, thick, material, outline=True):
    """Cortina vertical con algo de grosor: borde inferior y_bot(x), superior y_top(x), pliegues en z_of(x)."""
    verts, norms, idx = [], [], []

    def quad(a, b, c, d):
        n = np.cross(b - a, d - a)
        ln = np.linalg.norm(n)
        if ln < 1e-9:
            return
        n /= ln
        k = len(verts)
        verts.extend([a, b, c, d])
        norms.extend([n, n, n, n])
        idx.extend([k, k + 1, k + 2, k, k + 2, k + 3])

    P = []
    for x in xs:
        z = z_of(x)
        P.append((np.array([x, y_bot(x), z + thick], np.float32), np.array([x, y_top(x), z + thick], np.float32),
                  np.array([x, y_bot(x), z - thick], np.float32), np.array([x, y_top(x), z - thick], np.float32)))
    for i in range(len(P) - 1):
        fb0, ft0, bb0, bt0 = P[i]
        fb1, ft1, bb1, bt1 = P[i + 1]
        quad(fb0, fb1, ft1, ft0)   # cara delantera
        quad(bb1, bb0, bt0, bt1)   # cara trasera
        quad(ft0, ft1, bt1, bt0)   # canto superior
        quad(bb0, bb1, fb1, fb0)   # canto inferior
    for (fb, ft, bb, bt), sgn in ((P[0], -1), (P[-1], 1)):
        if sgn < 0:
            quad(bb, fb, ft, bt)
        else:
            quad(fb, bb, bt, ft)
    mb._add_raw(np.array(verts, np.float32), np.array(norms, np.float32), idx, material, outline)


def add_snowy_pine(mb, x, z, h, base_y=0.0, mat_green="Mat_Polo_Pino", mat_snow="Mat_Polo_Nieve"):
    mb.add_cylinder(h * 0.05, h * 0.05, h * 0.18, segs=6, center=(x, base_y + h * 0.09, z), material="Mat_Polo_Madera_Oscura")
    tiers = [(0.36, 0.42, 0.12), (0.28, 0.36, 0.38), (0.19, 0.3, 0.6)]
    for (r, th, y) in tiers:
        cy = base_y + h * (y + th / 2)
        mb.add_cylinder(h * r, 0.0, h * th, segs=8, center=(x, cy, z), material=mat_green)
        # casquete de nieve en la parte alta de cada piso
        mb.add_cylinder(h * r * 0.55, 0.0, h * th * 0.55, segs=8, center=(x, cy + h * th * 0.24, z), material=mat_snow)


# ---------------------------------------------------------------------------
# 1. TALLER DEL POLO NORTE
# ---------------------------------------------------------------------------
def build_polo_norte_taller():
    scene = GLBScene("Polo_Norte_Taller")
    mat_colors = {
        "Mat_Polo_Nieve": (NIEVE, False),
        "Mat_Polo_Nieve_Sombra": (NIEVE_SOMBRA, False),
        "Mat_Polo_Hielo": (HIELO, False),
        "Mat_Polo_Madera": (MADERA, False),
        "Mat_Polo_Madera_Oscura": (MADERA_OSCURA, False),
        "Mat_Polo_Tejado_Rojo": (ROJO, False),
        "Mat_Polo_Ladrillo": ("#9E4A36", False),
        "Mat_Polo_Ventana_Luz": (LUZ_CALIDA, True),
        "Mat_Polo_Marco_BlancoRoto": (BLANCO_ROTO, False),
        "Mat_Polo_Puerta_Azul": (AZUL_NOCHE, False),
        "Mat_Polo_Dorado": (DORADO, False),
        "Mat_Polo_Pino": (PINO, False),
        "Mat_Polo_Poste_Blanco": (BLANCO_ROTO, False),
        "Mat_Polo_Poste_Rojo": (ROJO, False),
        "Mat_Polo_Regalo_Verde": ("#2E7D5B", False),
        "Mat_Polo_Farol_Luz": ("#FFE9A8", True),
    }
    register_materials(scene, mat_colors)
    mb = MeshBuilder(outline_thickness=0.03)

    # Base de nieve con montoncitos
    mb.add_cylinder(3.2, 3.4, 0.25, segs=14, center=(0, 0.125, 0), material="Mat_Polo_Nieve")
    for k, (x, z, r) in enumerate(((-2.2, 1.6, 0.5), (2.4, 1.2, 0.45), (-2.5, -1.2, 0.55), (1.9, -1.9, 0.5),
                                   (0.9, 2.4, 0.35))):
        add_lowpoly_rock(mb, r, center=(x, 0.25, z), scale=(1.4, 0.45, 1.2), seed=10 + k, jitter=0.12, flat_bottom=True,
                         material="Mat_Polo_Nieve" if k % 2 else "Mat_Polo_Nieve_Sombra")

    # Casita-taller de madera
    W, D, H = 2.6, 2.0, 1.7
    by = 0.25
    zc = -0.3
    mb.add_box(size=(W, H, D), center=(0, by + H / 2, zc), material="Mat_Polo_Madera")
    for y in np.arange(by + 0.25, by + H, 0.28):  # tablones horizontales
        mb.add_box(size=(W + 0.04, 0.035, 0.02), center=(0, float(y), zc + D / 2 + 0.01), material="Mat_Polo_Madera_Oscura",
                   outline=False)
    for sx in (-1, 1):  # esquineros
        for sz in (-1, 1):
            mb.add_box(size=(0.14, H, 0.14), center=(sx * W / 2, by + H / 2, zc + sz * D / 2), material="Mat_Polo_Madera_Oscura")
    # Hastial triangular delantero y trasero (prisma: cilindro de 3 lados)
    gable_h = 1.3
    add_gable(mb, W, gable_h, D, (0, by + H, zc), "Mat_Polo_Madera")
    # Tejado puntiagudo a dos aguas con aleros
    slope = math.atan2(gable_h, W / 2)
    rl = math.hypot(W / 2, gable_h) + 0.45
    for sgn in (-1, 1):
        cx = sgn * (W / 4 + 0.06)
        cy = by + H + gable_h / 2 + 0.06
        mb.add_box(size=(rl, 0.12, D + 0.6), center=(cx, cy, zc), rot=(0, 0, -sgn * slope), material="Mat_Polo_Tejado_Rojo")
        # capa gruesa de nieve acumulada
        mb.add_rounded_box(size=(rl - 0.05, 0.2, D + 0.66), radius=0.08, segs=1,
                           center=(cx - sgn * 0.08 * math.sin(slope), cy + 0.15 * math.cos(slope), zc),
                           rot=(0, 0, -sgn * slope), material="Mat_Polo_Nieve")
        # canalon de nieve en el alero + carambanos
        ex = sgn * (W / 2 + 0.3)
        ey = by + H - 0.2
        mb.add_capsule(0.1, D + 0.66, segs=8, cap_rings=2, center=(ex, ey + 0.08, zc), rot=(PI / 2, 0, 0),
                       material="Mat_Polo_Nieve")
        for k in range(7):
            zz = zc - D / 2 - 0.2 + k * (D + 0.4) / 6
            ln = 0.12 + 0.1 * ((k * 37) % 3) / 2
            mb.add_cylinder(0.035, 0.0, ln, segs=4, center=(ex, ey - ln / 2, zz), rot=(PI, 0, 0), material="Mat_Polo_Hielo",
                            outline=False)
    # caballete nevado
    mb.add_capsule(0.13, D + 0.7, segs=8, cap_rings=2, center=(0, by + H + gable_h + 0.12, zc), rot=(PI / 2, 0, 0),
                   material="Mat_Polo_Nieve")
    # Chimenea con nieve y remate
    chx, chz = 0.65, zc - 0.3
    mb.add_box(size=(0.4, 1.3, 0.4), center=(chx, by + H + 0.95, chz), material="Mat_Polo_Ladrillo")
    mb.add_box(size=(0.5, 0.1, 0.5), center=(chx, by + H + 1.62, chz), material="Mat_Polo_Ladrillo")
    add_lowpoly_rock(mb, 0.28, center=(chx, by + H + 1.7, chz), scale=(1.0, 0.35, 1.0), seed=3, jitter=0.1,
                     material="Mat_Polo_Nieve")

    # Ventanas calidas iluminadas + puerta
    fz = zc + D / 2
    for x in (-0.8, 0.8):
        mb.add_box(size=(0.62, 0.62, 0.06), center=(x, by + 1.0, fz + 0.02), material="Mat_Polo_Marco_BlancoRoto")
        mb.add_box(size=(0.5, 0.5, 0.06), center=(x, by + 1.0, fz + 0.04), material="Mat_Polo_Ventana_Luz", outline=False)
        mb.add_box(size=(0.04, 0.5, 0.07), center=(x, by + 1.0, fz + 0.05), material="Mat_Polo_Marco_BlancoRoto", outline=False)
        mb.add_box(size=(0.5, 0.04, 0.07), center=(x, by + 1.0, fz + 0.05), material="Mat_Polo_Marco_BlancoRoto", outline=False)
        mb.add_rounded_box(size=(0.72, 0.12, 0.2), radius=0.05, segs=1, center=(x, by + 0.66, fz + 0.08),
                           material="Mat_Polo_Nieve")  # nieve en el alfeizar
    # ventana redonda del hastial
    mb.add_cylinder(0.22, 0.22, 0.06, segs=12, center=(0, by + H + 0.45, fz + 0.02), rot=(PI / 2, 0, 0),
                    material="Mat_Polo_Marco_BlancoRoto")
    mb.add_cylinder(0.16, 0.16, 0.06, segs=12, center=(0, by + H + 0.45, fz + 0.04), rot=(PI / 2, 0, 0),
                    material="Mat_Polo_Ventana_Luz", outline=False)
    mb.add_box(size=(0.6, 1.15, 0.06), center=(0, by + 0.575, fz + 0.02), material="Mat_Polo_Puerta_Azul")
    mb.add_box(size=(0.72, 0.08, 0.08), center=(0, by + 1.2, fz + 0.04), material="Mat_Polo_Marco_BlancoRoto")
    mb.add_sphere(0.04, rings=4, sectors=6, center=(0.2, by + 0.55, fz + 0.07), material="Mat_Polo_Dorado", outline=False)
    mb.add_torus(0.17, 0.05, major_segs=12, minor_segs=4, center=(0, by + 0.85, fz + 0.08), rot=(PI / 2, 0, 0),
                 material="Mat_Polo_Pino")  # corona en la puerta
    mb.add_sphere(0.05, rings=4, sectors=6, center=(0, by + 0.69, fz + 0.12), material="Mat_Polo_Tejado_Rojo")
    # Farol junto a la puerta
    mb.add_box(size=(0.05, 0.05, 0.25), center=(0.48, by + 1.3, fz + 0.12), material="Mat_Polo_Madera_Oscura", outline=False)
    mb.add_cylinder(0.08, 0.1, 0.18, segs=6, center=(0.48, by + 1.18, fz + 0.24), material="Mat_Polo_Farol_Luz")

    # Pila de regalos junto a la puerta
    gifts = [((0.4, 0.32, 0.36), (-0.75, by + 0.16, fz + 0.45), 0.2, "Mat_Polo_Tejado_Rojo", "Mat_Polo_Dorado"),
             ((0.32, 0.28, 0.3), (-0.4, by + 0.14, fz + 0.62), -0.3, "Mat_Polo_Regalo_Verde", "Mat_Polo_Marco_BlancoRoto"),
             ((0.28, 0.26, 0.28), (-0.72, by + 0.45, fz + 0.45), 0.6, "Mat_Polo_Puerta_Azul", "Mat_Polo_Dorado"),
             ((0.22, 0.2, 0.22), (-0.95, by + 0.1, fz + 0.8), 0.1, "Mat_Polo_Dorado", "Mat_Polo_Tejado_Rojo")]
    for (sz, c, yaw, m, rib) in gifts:
        mb.add_box(size=sz, center=c, rot=(0, yaw, 0), material=m)
        mb.add_box(size=(sz[0] + 0.01, sz[1] + 0.01, 0.05), center=c, rot=(0, yaw, 0), material=rib, outline=False)
        mb.add_box(size=(0.05, sz[1] + 0.01, sz[2] + 0.01), center=c, rot=(0, yaw, 0), material=rib, outline=False)
        mb.add_sphere(0.05, rings=4, sectors=6, scale=(1.4, 0.7, 0.8), center=(c[0], c[1] + sz[1] / 2 + 0.03, c[2]),
                      rot=(0, yaw, 0), material=rib)

    # Poste clasico con rayas diagonales (sin cartel)
    px, pz = 1.55, 1.35
    ph = 2.1
    mb.add_cylinder(0.09, 0.09, ph, segs=10, center=(px, 0.25 + ph / 2, pz), material="Mat_Polo_Poste_Blanco")
    helix = [[px + 0.092 * math.cos(a), 0.3 + (a / (2 * PI)) * 0.32, pz + 0.092 * math.sin(a)]
             for a in np.linspace(0, 2 * PI * 5.9, 90)]
    mb.add_tube(helix, radii=0.032, radial_segs=4, scale_xy=(0.4, 1.0), material="Mat_Polo_Poste_Rojo", outline=False)
    mb.add_sphere(0.15, rings=6, sectors=10, center=(px, 0.25 + ph + 0.12, pz), material="Mat_Polo_Dorado")
    add_lowpoly_rock(mb, 0.25, center=(px, 0.26, pz), scale=(1.0, 0.4, 1.0), seed=21, flat_bottom=True,
                     material="Mat_Polo_Nieve")

    # Pinos nevados alrededor
    for (x, z, h) in ((-2.4, -0.6, 2.3), (-1.9, -1.8, 1.8), (2.3, -0.9, 2.5), (2.6, 0.5, 1.6), (-2.6, 0.8, 1.5),
                      (1.3, -2.2, 1.7)):
        add_snowy_pine(mb, x, z, h, base_y=0.25)

    mesh_idx = scene.add_mesh_from_builder("Polo_Norte_Taller_Mesh", mb)
    scene.add_node("Polo_Norte_Taller_Root", mesh_idx=mesh_idx, is_root=True)
    st, mats = finish(scene, mat_colors, "polo_norte_taller", "1. TALLER DEL POLO NORTE (polo_norte_taller.glb)",
                      "Mundo Papa Noel", yaw=26.0, pitch=24.0)
    return st, mats, []


# ---------------------------------------------------------------------------
# 2. AURORA BOREAL (cintas separadas + animacion "ondular" 4 s)
# ---------------------------------------------------------------------------
def build_aurora_boreal():
    scene = GLBScene("Aurora_Boreal")
    mat_colors = {
        "Mat_Aurora_Verde": ("#3DF5A0", True),
        "Mat_Aurora_Turquesa": ("#3FD6E0", True),
        "Mat_Aurora_Violeta": ("#9B6BFF", True),
        "Mat_Aurora_Magenta": ("#D06BF0", True),
    }
    register_materials(scene, mat_colors)
    for m in mat_colors:
        scene.materials[m]["doubleSided"] = True

    # (material inferior, material superior, profundidad z, altura base, longitud, amplitud, fase)
    ribbons = [
        ("Mat_Aurora_Verde", "Mat_Aurora_Violeta", -1.2, 0.0, 9.0, 0.7, 0.0),
        ("Mat_Aurora_Turquesa", "Mat_Aurora_Magenta", -0.4, 0.6, 7.5, 0.55, 1.3),
        ("Mat_Aurora_Verde", "Mat_Aurora_Turquesa", 0.4, 0.2, 8.0, 0.6, 2.4),
        ("Mat_Aurora_Violeta", "Mat_Aurora_Magenta", 1.2, 1.0, 6.5, 0.5, 3.7),
    ]
    T = 4.0
    times = loop_times(T, 41)
    child_nodes = []
    tracks = []
    for i, (m_low, m_high, z0, y0, length, amp, ph) in enumerate(ribbons):
        mb = MeshBuilder(outline_thickness=0.05)
        xs = np.linspace(-length / 2, length / 2, 60)
        # cortina ondulada: cinta muy aplanada (tubo con seccion eliptica alta y fina)
        fold = lambda x, a_=amp, p_=ph: a_ * math.sin(x * 1.1 + p_) + 0.25 * a_ * math.sin(x * 2.3 + 2 * p_)
        env = lambda x, L_=length: max(0.0, min(1.0, (L_ / 2 - abs(x)) / 1.5))  # se afina en los extremos
        y_b = lambda x, p_=ph, e_=env: 0.9 + 0.2 * math.sin(x * 0.8 + p_) + (1 - e_(x)) * 1.0
        y_m = lambda x, p_=ph: 2.0 + 0.25 * math.sin(x * 0.7 + p_ + 0.5)
        # borde superior con "rayos" verticales irregulares
        y_t = lambda x, p_=ph, e_=env: (2.0 + (1.3 + 0.55 * abs(math.sin(x * 2.6 + p_)) + 0.3 * math.sin(x * 5.3 + 2 * p_))
                                        * (0.35 + 0.65 * e_(x)))
        add_curtain(mb, xs, y_b, lambda x: y_m(x) + 0.02, fold, 0.025, m_low)
        add_curtain(mb, xs, y_m, lambda x: max(y_t(x), y_m(x) + 0.1), lambda x: fold(x) - 0.01, 0.025, m_high)
        name = f"Aurora_{i + 1:02d}"
        mesh_idx = scene.add_mesh_from_builder(name + "_Mesh", mb)
        base = np.array([0.0, y0, z0], np.float32)
        node = scene.add_node(name, mesh_idx=mesh_idx, translation=tuple(base))
        child_nodes.append(node)
        # Animacion suave y desfasada: vaiven lateral, balanceo y "respiracion" vertical
        off = i * PI / 2
        tr, rot, sc = [], [], []
        for t in times:
            w = 2 * PI * t / T + off
            tr.append(base + np.array([0.35 * math.sin(w), 0.12 * math.sin(2 * w), 0.2 * math.cos(w)]))
            rot.append(euler_to_quat(0.05 * math.sin(w + 0.7), 0.1 * math.sin(w), 0.03 * math.cos(2 * w)))
            sc.append([1.0 + 0.04 * math.cos(w), 1.0 + 0.12 * math.sin(w + 1.1), 1.0 + 0.25 * math.sin(2 * w)])
        tracks += [track(node, "translation", times, tr), track(node, "rotation", times, rot),
                   track(node, "scale", times, sc)]
    scene.add_node("Aurora_Boreal_Root", children=child_nodes, is_root=True)
    scene.add_animation("ondular", tracks)
    st, mats = finish(scene, mat_colors, "aurora_boreal", "2. AURORA BOREAL (aurora_boreal.glb)",
                      "4 nodos Aurora_01..04 | anim 'ondular' 4s", yaw=0.0, pitch=14.0)
    return st, mats, [("ondular", T)]


# ---------------------------------------------------------------------------
# 3. DESIERTO DE ORIENTE
# ---------------------------------------------------------------------------
def build_desierto_oriente():
    scene = GLBScene("Desierto_Oriente")
    mat_colors = {
        "Mat_Desierto_Arena": (ARENA, False),
        "Mat_Desierto_Arena_Sombra": (ARENA_OSCURA, False),
        "Mat_Desierto_Camino": ("#F1D9A8", False),
        "Mat_Desierto_Agua": ("#3FA7D6", False),
        "Mat_Desierto_Hierba": ("#6E9E45", False),
        "Mat_Palmera_Tronco": ("#8C6239", False),
        "Mat_Palmera_Hoja": ("#3F8A44", False),
        "Mat_Ciudad_Muro": ("#B9875A", False),
        "Mat_Ciudad_Muro_Claro": ("#D3A773", False),
        "Mat_Ciudad_Cupula_Dorada": (DORADO, False),
        "Mat_Ciudad_Ventana": (AZUL_NOCHE, False),
        "Mat_Ciudad_Ventana_Luz": (LUZ_CALIDA, True),
    }
    register_materials(scene, mat_colors, special={
        "Mat_Desierto_Agua": dict(roughness=0.08, metallic=0.3, emissive_hex="#2A86B8", emissive_strength=1.0),
        "Mat_Ciudad_Cupula_Dorada": dict(roughness=0.35, metallic=0.6),
    })
    mb = MeshBuilder(outline_thickness=0.03)

    # Suelo base y dunas suaves low-poly
    mb.add_box(size=(12.0, 0.2, 8.0), center=(0, 0.1, 0), material="Mat_Desierto_Arena")
    dunes = [(-3.4, 2.0, 1.4, 0.55), (4.4, 2.8, 0.9, 0.4), (-2.6, -0.9, 1.7, 0.75), (3.4, -1.0, 1.6, 0.8),
             (0.3, -1.9, 1.8, 0.6), (-3.9, -2.6, 1.2, 0.6), (3.9, -2.8, 1.2, 0.6), (-1.3, 2.9, 1.0, 0.35)]
    for k, (x, z, r, h) in enumerate(dunes):
        add_lowpoly_rock(mb, r, center=(x, 0.2, z), scale=(1.5, h / r, 1.0), rings=4, sectors=9, jitter=0.08,
                         seed=60 + k, flat_bottom=True,
                         material="Mat_Desierto_Arena" if k % 2 == 0 else "Mat_Desierto_Arena_Sombra")
    # Camino de arena marcado (desde delante hacia la ciudad)
    path = catmull_rom_chain([[0.6, 0, 3.4], [0.2, 0, 2.2], [-0.4, 0, 1.0], [0.2, 0, -0.4], [0.0, 0, -2.4]],
                             samples_per_seg=5)
    path[:, 1] = 0.205
    add_ribbon(mb, path, 0.7, "Mat_Desierto_Camino", seed=2)
    for sgn in (-1, 1):  # bordes de piedrecitas
        for k in range(0, len(path), 3):
            p = path[k]
            mb.add_sphere(0.05, rings=3, sectors=5, center=(p[0] + sgn * 0.42, 0.22, p[2]), material="Mat_Desierto_Arena_Sombra",
                          outline=False)

    # Oasis con lamina de agua brillante
    ox, oz = 2.2, 1.3
    add_lowpoly_rock(mb, 1.0, center=(ox, 0.2, oz), scale=(1.4, 0.06, 1.0), rings=3, sectors=10, jitter=0.1, seed=7,
                     flat_bottom=True, material="Mat_Desierto_Hierba")
    mb.add_cylinder(1.05, 1.05, 0.04, segs=10, center=(ox, 0.25, oz), material="Mat_Desierto_Agua")
    scale_last(mb, "Mat_Desierto_Agua", (1.15, 1.0, 0.75), (ox, 0.25, oz))
    for k, (dx, dz) in enumerate(((-1.4, 0.2), (1.3, -0.3), (0.2, 0.9), (-0.6, -0.85))):
        add_lowpoly_rock(mb, 0.18, center=(ox + dx, 0.24, oz + dz), scale=(1.4, 0.6, 1.0), seed=80 + k,
                         material="Mat_Desierto_Hierba")
    add_palm(mb, ox - 1.2, oz - 0.6, 2.2, base_y=0.2, lean=0.3, trunk_r=0.08, leaf=0.9)
    add_palm(mb, ox + 1.1, oz - 0.4, 1.8, base_y=0.2, lean=-0.25, trunk_r=0.07, leaf=0.8)
    add_palm(mb, ox + 0.2, oz + 0.95, 1.4, base_y=0.2, lean=0.15, trunk_r=0.06, leaf=0.7)
    add_palm(mb, -3.0, 0.6, 2.0, base_y=0.2, lean=-0.2, trunk_r=0.07, leaf=0.85)

    # Silueta de ciudad oriental al fondo (cupulas y torres)
    cz = -3.0
    blocks = [(-3.8, 1.4, 1.6), (-2.3, 2.0, 1.2), (-0.9, 1.6, 1.8), (0.9, 2.4, 1.4), (2.4, 1.5, 1.6), (3.8, 1.9, 1.2)]
    for k, (x, h, w) in enumerate(blocks):
        m = "Mat_Ciudad_Muro" if k % 2 else "Mat_Ciudad_Muro_Claro"
        mb.add_box(size=(w, h, 0.9), center=(x, 0.2 + h / 2, cz), material=m)
        for j in range(int(w / 0.3)):  # almenas
            mb.add_box(size=(0.15, 0.15, 0.9), center=(x - w / 2 + 0.15 + j * 0.3, 0.2 + h + 0.07, cz), material=m,
                       outline=False)
        for j in range(2):  # ventanas
            lit = (k + j) % 3 == 0
            mb.add_box(size=(0.16, 0.26, 0.04), center=(x - w * 0.2 + j * w * 0.4, 0.2 + h * 0.6, cz + 0.46),
                       material="Mat_Ciudad_Ventana_Luz" if lit else "Mat_Ciudad_Ventana", outline=False)
    for (x, r, base_h) in ((-0.9, 0.75, 1.6), (0.9, 0.55, 2.4), (-3.8, 0.5, 1.4), (2.4, 0.6, 1.5)):  # cupulas
        mb.add_cylinder(r * 0.95, r * 0.95, 0.3, segs=12, center=(x, 0.2 + base_h + 0.15, cz), material="Mat_Ciudad_Muro_Claro")
        mb.add_sphere(r, rings=7, sectors=12, scale=(1.0, 1.15, 1.0), center=(x, 0.2 + base_h + 0.3, cz),
                      material="Mat_Ciudad_Cupula_Dorada")
        mb.add_cylinder(0.04, 0.0, 0.5, segs=5, center=(x, 0.2 + base_h + 0.3 + r * 1.15 + 0.2, cz),
                        material="Mat_Ciudad_Cupula_Dorada")
    for (x, h) in ((-1.9, 3.6), (1.7, 4.0), (-3.0, 3.0), (3.2, 3.3)):  # torres / minaretes
        mb.add_cylinder(0.22, 0.26, h, segs=8, center=(x, 0.2 + h / 2, cz - 0.1), material="Mat_Ciudad_Muro_Claro")
        mb.add_cylinder(0.34, 0.34, 0.1, segs=8, center=(x, 0.2 + h * 0.75, cz - 0.1), material="Mat_Ciudad_Muro")
        mb.add_cylinder(0.3, 0.3, 0.1, segs=8, center=(x, 0.2 + h, cz - 0.1), material="Mat_Ciudad_Muro")
        mb.add_sphere(0.22, rings=5, sectors=8, scale=(1, 1.3, 1), center=(x, 0.2 + h + 0.2, cz - 0.1),
                      material="Mat_Ciudad_Cupula_Dorada")
        mb.add_cylinder(0.03, 0.0, 0.35, segs=4, center=(x, 0.2 + h + 0.6, cz - 0.1), material="Mat_Ciudad_Cupula_Dorada")

    mesh_idx = scene.add_mesh_from_builder("Desierto_Oriente_Mesh", mb)
    scene.add_node("Desierto_Oriente_Root", mesh_idx=mesh_idx, is_root=True)
    st, mats = finish(scene, mat_colors, "desierto_oriente", "3. DESIERTO DE ORIENTE (desierto_oriente.glb)",
                      "Mundo Reyes Magos", yaw=18.0, pitch=30.0)
    return st, mats, []


# ---------------------------------------------------------------------------
# 4. PALACIO ORIENTAL
# ---------------------------------------------------------------------------
def build_palacio_oriental():
    scene = GLBScene("Palacio_Oriental")
    mat_colors = {
        "Mat_Palacio_Muro": ("#E8CFA2", False),
        "Mat_Palacio_Muro_Sombra": ("#CFAF7E", False),
        "Mat_Palacio_Arco_Interior": (AZUL_NOCHE, False),
        "Mat_Palacio_Azulejo_Azul": ("#2F5DA8", False),
        "Mat_Palacio_Dorado": (DORADO, False),
        "Mat_Palacio_Tela_Roja": (ROJO, False),
        "Mat_Palacio_Tela_Azul": (AZUL_NOCHE, False),
        "Mat_Palacio_BlancoRoto": (BLANCO_ROTO, False),
        "Mat_Palacio_Farol_Luz": ("#FFC85A", True),
        "Mat_Palacio_Forja": ("#2A2228", False),
        "Mat_Palacio_Celosia_Luz": (LUZ_CALIDA, True),
    }
    register_materials(scene, mat_colors, special={
        "Mat_Palacio_Dorado": dict(roughness=0.35, metallic=0.6),
    })
    mb = MeshBuilder(outline_thickness=0.035)

    W, H, D = 9.0, 5.0, 2.0
    # Escalinata y cuerpo principal
    for k in range(3):
        mb.add_box(size=(4.0 - k * 0.4, 0.15, 0.9 - k * 0.25), center=(0, 0.075 + k * 0.15, 0.45 - k * 0.12 + 0.35),
                   material="Mat_Palacio_BlancoRoto")
    mb.add_box(size=(W, H, D), center=(0, H / 2, -D / 2), material="Mat_Palacio_Muro")
    mb.add_box(size=(W + 0.1, 0.5, 0.12), center=(0, 0.25, 0.06), material="Mat_Palacio_Muro_Sombra")
    mb.add_box(size=(W + 0.2, 0.22, 0.25), center=(0, H - 0.1, 0.02), material="Mat_Palacio_Muro_Sombra")
    # Friso de azulejos azules
    mb.add_box(size=(W, 0.3, 0.05), center=(0, H - 0.45, 0.025), material="Mat_Palacio_Azulejo_Azul", outline=False)
    for k in range(18):
        mb.add_box(size=(0.12, 0.12, 0.06), center=(-W / 2 + 0.25 + k * 0.5, H - 0.45, 0.04), rot=(0, 0, PI / 4),
                   material="Mat_Palacio_Dorado", outline=False)
    # Almenas escalonadas
    for k in range(15):
        x = -W / 2 + 0.3 + k * (W - 0.6) / 14
        mb.add_box(size=(0.28, 0.35, 0.3), center=(x, H + 0.17, -0.12), material="Mat_Palacio_Muro")
        mb.add_cylinder(0.14, 0.0, 0.18, segs=4, center=(x, H + 0.44, -0.12), rot=(0, PI / 4, 0), material="Mat_Palacio_Muro")

    # Gran arco de herradura central
    ar = 1.25            # radio del arco
    ac_y = 2.55          # centro del circulo
    open_half = ar * math.sin(math.radians(60))  # abertura inferior mas estrecha que el circulo
    mb.add_cylinder(ar, ar, 0.06, segs=24, center=(0, ac_y, 0.03), rot=(PI / 2, 0, 0), material="Mat_Palacio_Arco_Interior",
                    outline=False)
    jamb_top = ac_y - ar * math.cos(math.radians(60))
    mb.add_box(size=(2 * open_half, jamb_top, 0.06), center=(0, jamb_top / 2, 0.03), material="Mat_Palacio_Arco_Interior",
               outline=False)
    # Alfiz (marco rectangular) y dovelas del arco en herradura (240 grados)
    mb.add_box(size=(3.4, 0.16, 0.14), center=(0, ac_y + ar + 0.45, 0.07), material="Mat_Palacio_Dorado")
    for sgn in (-1, 1):
        mb.add_box(size=(0.16, ac_y + ar + 0.45, 0.14), center=(sgn * 1.7, (ac_y + ar + 0.45) / 2, 0.07),
                   material="Mat_Palacio_Dorado")
    arc_span = math.radians(240)
    mb.add_torus(ar + 0.12, 0.12, major_segs=24, minor_segs=5, arc=arc_span, center=(0, ac_y, 0.08),
                 rot=(PI / 2, 0, PI / 2 + arc_span / 2), material="Mat_Palacio_Azulejo_Azul")
    n_dov = 13
    for k in range(n_dov):
        a = -arc_span / 2 + arc_span * (k + 0.5) / n_dov
        mb.add_box(size=(0.1, 0.32, 0.08), center=((ar + 0.12) * math.sin(a), ac_y + (ar + 0.12) * math.cos(a), 0.18),
                   rot=(0, 0, -a), material="Mat_Palacio_BlancoRoto" if k % 2 else "Mat_Palacio_Dorado", outline=False)
    # Puerta de dos hojas al fondo del arco con tachuelas doradas
    for sgn in (-1, 1):
        mb.add_box(size=(0.85, 2.4, 0.05), center=(sgn * 0.45, 1.2, 0.065), material="Mat_Palacio_Tela_Azul", outline=False)
        for r in range(4):
            for c in range(2):
                mb.add_sphere(0.04, rings=3, sectors=5, center=(sgn * (0.25 + c * 0.4), 0.4 + r * 0.55, 0.1),
                              material="Mat_Palacio_Dorado", outline=False)

    # Ventanas lobuladas con celosia iluminada
    for x in (-3.4, -2.3, 2.3, 3.4):
        for y in (1.6, 3.3):
            mb.add_box(size=(0.6, 0.9, 0.05), center=(x, y, 0.025), material="Mat_Palacio_Celosia_Luz", outline=False)
            mb.add_cylinder(0.3, 0.3, 0.05, segs=12, center=(x, y + 0.45, 0.025), rot=(PI / 2, 0, 0),
                            material="Mat_Palacio_Celosia_Luz", outline=False)
            for k in range(3):  # celosia
                mb.add_box(size=(0.03, 1.15, 0.06), center=(x - 0.18 + k * 0.18, y + 0.12, 0.05), material="Mat_Palacio_Forja",
                           outline=False)
            mb.add_box(size=(0.6, 0.03, 0.06), center=(x, y + 0.1, 0.05), material="Mat_Palacio_Forja", outline=False)
            mb.add_box(size=(0.8, 0.08, 0.2), center=(x, y - 0.48, 0.1), material="Mat_Palacio_Muro_Sombra")

    # Torres laterales con cupulillas
    for sgn in (-1, 1):
        tx = sgn * (W / 2 + 0.3)
        mb.add_cylinder(0.7, 0.75, 6.2, segs=10, center=(tx, 3.1, -0.6), material="Mat_Palacio_Muro_Sombra")
        mb.add_cylinder(0.85, 0.85, 0.2, segs=10, center=(tx, 6.25, -0.6), material="Mat_Palacio_Muro")
        mb.add_cylinder(0.6, 0.6, 0.6, segs=10, center=(tx, 6.65, -0.6), material="Mat_Palacio_Muro")
        mb.add_sphere(0.62, rings=6, sectors=10, scale=(1, 1.25, 1), center=(tx, 6.95, -0.6), material="Mat_Palacio_Dorado")
        mb.add_cylinder(0.04, 0.0, 0.6, segs=4, center=(tx, 7.95, -0.6), material="Mat_Palacio_Dorado")
        mb.add_box(size=(1.48, 0.25, 0.12), center=(tx, 4.6, 0.12), material="Mat_Palacio_Azulejo_Azul", outline=False)

    # Gran cupula dorada central sobre tambor
    mb.add_cylinder(1.6, 1.6, 1.0, segs=16, center=(0, H + 0.5, -1.6), material="Mat_Palacio_Muro")
    for th in np.linspace(-1.1, 1.1, 7):  # ventanitas del tambor (cara frontal)
        mb.add_box(size=(0.28, 0.55, 0.05), center=(1.61 * math.sin(th), H + 0.5, -1.6 + 1.61 * math.cos(th)),
                   rot=(0, float(th), 0), material="Mat_Palacio_Arco_Interior", outline=False)
    mb.add_sphere(1.6, rings=9, sectors=16, scale=(1.0, 1.2, 1.0), center=(0, H + 1.0, -1.6), material="Mat_Palacio_Dorado")
    mb.add_cylinder(0.12, 0.12, 0.25, segs=6, center=(0, H + 3.0, -1.6), material="Mat_Palacio_Dorado")
    mb.add_sphere(0.16, rings=4, sectors=8, center=(0, H + 3.2, -1.6), material="Mat_Palacio_Dorado")
    mb.add_cylinder(0.05, 0.0, 0.7, segs=5, center=(0, H + 3.65, -1.6), material="Mat_Palacio_Dorado")
    add_star = mb.add_star_3d  # pequena estrella de 8 puntas en el remate
    add_star(0.2, 0.09, 0.05, 8, center=(0, H + 4.1, -1.6), material="Mat_Palacio_Dorado")

    # Telas decorativas: guirnaldas colgantes y estandartes lisos (sin texto ni simbolos)
    for (x0, x1, m) in ((-4.3, -1.9, "Mat_Palacio_Tela_Roja"), (1.9, 4.3, "Mat_Palacio_Tela_Roja"),
                        (-1.9, 1.9, "Mat_Palacio_Tela_Azul")):
        sag = catmull_rom_chain([[x0, 4.35, 0.22], [(x0 + x1) / 2, 3.75, 0.35], [x1, 4.35, 0.22]], samples_per_seg=8)
        mb.add_tube(sag, radii=0.09, radial_segs=6, scale_xy=(2.2, 0.5), material=m)
    for x in (-1.9, 1.9, -4.3, 4.3):
        mb.add_sphere(0.1, rings=4, sectors=6, center=(x, 4.35, 0.25), material="Mat_Palacio_Dorado")
    for sgn in (-1, 1):
        bx = sgn * 2.0
        mb.add_cylinder(0.035, 0.035, 1.0, segs=5, center=(bx, 3.6, 0.2), rot=(0, 0, PI / 2), material="Mat_Palacio_Dorado")
        mb.add_rounded_box(size=(0.8, 2.2, 0.04), radius=0.015, segs=1, center=(bx, 2.48, 0.2), material="Mat_Palacio_Tela_Roja")
        mb.add_box(size=(0.84, 0.1, 0.05), center=(bx, 1.42, 0.2), material="Mat_Palacio_Dorado", outline=False)
        mb.add_cylinder(0.4, 0.0, 0.3, segs=3, center=(bx, 1.25, 0.2), rot=(PI, PI / 6 + PI / 2, 0),
                        material="Mat_Palacio_Tela_Roja")
        scale_last(mb, "Mat_Palacio_Tela_Roja", (1.0, 1.0, 0.1), (bx, 1.25, 0.2))
        for k in range(3):  # borlas
            mb.add_sphere(0.04, rings=3, sectors=5, center=(bx - 0.25 + k * 0.25, 1.33, 0.24), material="Mat_Palacio_Dorado",
                          outline=False)

    # Faroles emisivos colgantes
    for x in (-3.2, -1.0, 1.0, 3.2):
        mb.add_box(size=(0.05, 0.05, 0.45), center=(x, 4.1, 0.25), material="Mat_Palacio_Forja", outline=False)
        mb.add_cylinder(0.012, 0.012, 0.35, segs=4, center=(x, 3.9, 0.45), material="Mat_Palacio_Forja", outline=False)
        mb.add_cylinder(0.14, 0.18, 0.12, segs=6, center=(x, 3.68, 0.45), material="Mat_Palacio_Dorado")
        mb.add_cylinder(0.14, 0.12, 0.35, segs=6, center=(x, 3.45, 0.45), material="Mat_Palacio_Farol_Luz")
        mb.add_cylinder(0.12, 0.0, 0.18, segs=6, center=(x, 3.2, 0.45), rot=(PI, 0, 0), material="Mat_Palacio_Dorado")
        mb.add_cylinder(0.1, 0.0, 0.25, segs=6, center=(x, 3.86, 0.45), material="Mat_Palacio_Dorado")

    mesh_idx = scene.add_mesh_from_builder("Palacio_Oriental_Mesh", mb)
    scene.add_node("Palacio_Oriental_Root", mesh_idx=mesh_idx, is_root=True)
    st, mats = finish(scene, mat_colors, "palacio_oriental", "4. PALACIO ORIENTAL (palacio_oriental.glb)",
                      "Mundo Reyes Magos", yaw=18.0, pitch=12.0)
    return st, mats, []


# ---------------------------------------------------------------------------
# 5. ESTRELLA DE BELEN (anim "brillar" 3 s)
# ---------------------------------------------------------------------------
def build_estrella_belen():
    scene = GLBScene("Estrella_Belen")
    mat_colors = {
        "Mat_Estrella_Dorada": (DORADO, True),
        "Mat_Estrella_Nucleo": ("#FFE9A8", True),
        "Mat_Estela_Dorada": ("#E8B95C", True),
        "Mat_Estela_Clara": ("#FFF1C4", True),
    }
    register_materials(scene, mat_colors)

    # Estrella (centrada en su nodo para escalar/rotar sobre si misma)
    mb_s = MeshBuilder(outline_thickness=0.02)
    mb_s.add_star_3d(0.75, 0.3, 0.22, 8, material="Mat_Estrella_Dorada")
    mb_s.add_star_3d(0.42, 0.18, 0.3, 8, rot=(0, 0, PI / 8), material="Mat_Estrella_Nucleo", outline=False)
    mb_s.add_sphere(0.12, rings=5, sectors=8, scale=(1, 1, 1.6), material="Mat_Estrella_Nucleo", outline=False)

    # Estela de cometa estilizada (hacia +X y abajo, por detras de la estrella)
    mb_t = MeshBuilder(outline_thickness=0.02)
    streams = [(0.0, 0.0, 0.17, "Mat_Estela_Dorada"), (0.32, 0.05, 0.11, "Mat_Estela_Clara"),
               (-0.3, -0.05, 0.11, "Mat_Estela_Clara"), (0.6, 0.1, 0.06, "Mat_Estela_Dorada"),
               (-0.55, -0.1, 0.06, "Mat_Estela_Dorada")]
    for (dy, dz, r0, m) in streams:
        pts = catmull_rom_chain([[0.3, dy * 0.3, -0.12 + dz], [1.4, dy * 0.6 - 0.25, -0.15 + dz],
                                 [2.6, dy - 0.65, -0.18 + dz], [3.6, dy * 1.4 - 1.2, -0.2 + dz]], samples_per_seg=5)
        radii = np.linspace(r0, 0.01, len(pts))
        mb_t.add_tube(pts, radii=radii, radial_segs=6, scale_xy=(1.0, 0.45), material=m)
    for k, (x, y) in enumerate(((1.2, 0.45), (2.0, -0.05), (2.9, -0.4), (1.7, -0.75), (3.3, -1.25), (2.4, -1.15))):
        mb_t.add_star_3d(0.11 - 0.01 * (k % 3), 0.04, 0.04, 4, center=(x, y, -0.1), material="Mat_Estela_Clara")

    m_star = scene.add_mesh_from_builder("Estrella_Mesh", mb_s)
    m_tail = scene.add_mesh_from_builder("Estela_Mesh", mb_t)
    pos = (0.0, 1.5, 0.0)
    n_tail = scene.add_node("Estela", mesh_idx=m_tail, translation=pos)
    n_star = scene.add_node("Estrella", mesh_idx=m_star, translation=pos)
    scene.add_node("Estrella_Belen_Root", children=[n_tail, n_star], is_root=True)

    T = 3.0
    times = loop_times(T, 37)
    sc, rot, sc_t = [], [], []
    for t in times:
        w = 2 * PI * t / T
        p = 1.0 + 0.09 * math.sin(w) + 0.03 * math.sin(2 * w)
        sc.append([p, p, p])
        rot.append(euler_to_quat(0.0, 0.0, 0.1 * math.sin(w)))
        sc_t.append([1.0 + 0.05 * math.sin(w - 0.6), 1.0 + 0.03 * math.sin(w - 0.6), 1.0])
    scene.add_animation("brillar", [track(n_star, "scale", times, sc), track(n_star, "rotation", times, rot),
                                    track(n_tail, "scale", times, sc_t)])
    st, mats = finish(scene, mat_colors, "estrella_belen", "5. ESTRELLA DE BELEN (estrella_belen.glb)",
                      "8 puntas + estela | anim 'brillar' 3s", yaw=0.0, pitch=4.0)
    return st, mats, [("brillar", T)]


# ---------------------------------------------------------------------------
# 6. FUEGO DE CHIMENEA (3 capas, anim "arder" 1 s)
# ---------------------------------------------------------------------------
def build_fuego_chimenea():
    scene = GLBScene("Fuego_Chimenea")
    mat_colors = {
        "Mat_Fuego_Rojo": ("#E2412B", True),
        "Mat_Fuego_Naranja": ("#FF8A1F", True),
        "Mat_Fuego_Amarillo": ("#FFE066", True),
    }
    register_materials(scene, mat_colors)

    # capas superpuestas de atras (roja, grande) a delante (amarilla, pequena)
    layers = [("Llama_Roja", "Mat_Fuego_Rojo", 1.0, -0.08, [(-0.22, 0.55, 0.13), (0.0, 0.8, 0.17), (0.24, 0.6, 0.13),
                                                            (-0.38, 0.35, 0.1), (0.4, 0.38, 0.1)]),
              ("Llama_Naranja", "Mat_Fuego_Naranja", 0.75, 0.0, [(-0.16, 0.45, 0.11), (0.03, 0.62, 0.14),
                                                                  (0.2, 0.45, 0.11), (-0.3, 0.28, 0.08)]),
              ("Llama_Amarilla", "Mat_Fuego_Amarillo", 0.55, 0.08, [(-0.08, 0.32, 0.09), (0.08, 0.42, 0.1),
                                                                    (0.2, 0.25, 0.07)])]
    T = 1.0
    times = loop_times(T, 25)
    nodes, tracks = [], []
    for i, (name, mat, s, z, flames) in enumerate(layers):
        mb = MeshBuilder(outline_thickness=0.012)
        mb.add_sphere(0.36 * s, rings=4, sectors=9, scale=(1.3, 0.45, 0.6), center=(0, 0.08 * s, 0), material=mat)
        for (x, h, r) in flames:
            # llama facetada estilizada: base redondeada + punta curvada
            mb.add_sphere(r, rings=4, sectors=7, scale=(1.0, 0.9, 0.75), center=(x, r * 0.8, 0), material=mat)
            tip = catmull_rom_chain([[x, r * 0.8, 0], [x + 0.03, r * 0.8 + h * 0.45, 0],
                                     [x - 0.04, r * 0.8 + h * 0.8, 0], [x + 0.02, r * 0.8 + h, 0]], samples_per_seg=3)
            mb.add_tube(tip, radii=np.linspace(r * 0.95, 0.008, len(tip)), radial_segs=6, scale_xy=(1.0, 0.7),
                        material=mat)
        mesh_idx = scene.add_mesh_from_builder(name + "_Mesh", mb)
        node = scene.add_node(name, mesh_idx=mesh_idx, translation=(0.0, 0.0, z))
        nodes.append(node)
        ph = i * 2 * PI / 3
        sc, rot = [], []
        for t in times:
            w = 2 * PI * t / T + ph
            sy = 1.0 + 0.14 * math.sin(w) + 0.06 * math.sin(3 * w + 0.5)
            sx = 1.0 - 0.07 * math.sin(w) + 0.03 * math.sin(2 * w)
            sc.append([sx, sy, sx])
            rot.append(euler_to_quat(0.0, 0.0, 0.05 * math.sin(2 * w + i)))
        tracks += [track(node, "scale", times, sc), track(node, "rotation", times, rot)]
    scene.add_node("Fuego_Chimenea_Root", children=nodes, is_root=True)
    scene.add_animation("arder", tracks)
    st, mats = finish(scene, mat_colors, "fuego_chimenea", "6. FUEGO DE CHIMENEA (fuego_chimenea.glb)",
                      "3 capas | anim 'arder' 1s", yaw=0.0, pitch=10.0)
    return st, mats, [("arder", T)]


# ---------------------------------------------------------------------------
# 7. HUMO (5 nubes, anim "subir" 3 s)
# ---------------------------------------------------------------------------
def build_humo():
    scene = GLBScene("Humo")
    mat_colors = {
        "Mat_Humo_Claro": ("#E3E6EC", False),
        "Mat_Humo_Gris": ("#B9BFCA", False),
    }
    register_materials(scene, mat_colors)
    T = 3.0
    rise = 2.4
    nodes, tracks = [], []
    rng = np.random.default_rng(4)
    for i in range(5):
        mb = MeshBuilder(outline_thickness=0.012)
        puffs = [(0.0, 0.0, 0.0, 0.22), (0.17, -0.04, 0.02, 0.15), (-0.16, -0.03, -0.02, 0.16),
                 (0.05, 0.13, 0.0, 0.14), (-0.06, -0.08, 0.1, 0.12)]
        for k, (x, y, z, r) in enumerate(puffs):
            r *= rng.uniform(0.85, 1.1)
            mb.add_sphere(r, rings=5, sectors=8, center=(x, y, z), material="Mat_Humo_Claro" if k % 2 == 0 else "Mat_Humo_Gris")
        name = f"Humo_{i + 1:02d}"
        mesh_idx = scene.add_mesh_from_builder(name + "_Mesh", mb)
        phase = i / 5.0
        rest = (0.12 * math.sin(phase * 2 * PI * 1.5), 0.25 + phase * rise, 0.0)  # pose de reposo = columna de humo
        node = scene.add_node(name, mesh_idx=mesh_idx, translation=rest)
        nodes.append(node)
        times = wrapped_times(T, phase, 31)
        t_wrap = (1.0 - phase) * T  # instante en que esta nube vuelve abajo (escala 0, salto invisible)
        tr, sc = [], []
        for t in times:
            t = float(t)
            if t < t_wrap - 0.0015:
                u = t / T + phase
            elif t < t_wrap - 1e-5:
                u = 0.9995
            else:
                u = (t - t_wrap) / T
            u = min(max(u, 0.0), 1.0)
            y = 0.25 + u * rise
            x = 0.12 * math.sin(u * 2 * PI * 1.5)
            s = (math.sin(PI * u) ** 0.6) * (0.55 + 0.9 * u)
            tr.append([x, y, 0.0])
            sc.append([s, s, s])
        tracks += [track(node, "translation", times, tr), track(node, "scale", times, sc)]
    scene.add_node("Humo_Root", children=nodes, is_root=True)
    scene.add_animation("subir", tracks)
    st, mats = finish(scene, mat_colors, "humo", "7. HUMO (humo.glb)", "5 nubes | anim 'subir' 3s", yaw=0.0, pitch=8.0)
    return st, mats, [("subir", T)]


# ---------------------------------------------------------------------------
# 8. FUEGOS ARTIFICIALES (4 explosiones, anim "explotar" 2 s)
# ---------------------------------------------------------------------------
def build_fuegos_artificiales():
    scene = GLBScene("Fuegos_Artificiales")
    mat_colors = {
        "Mat_Chispa_Dorada": (DORADO, True),
        "Mat_Chispa_Roja": (ROJO, True),
        "Mat_Chispa_Azul": ("#4F7DFF", True),
        "Mat_Chispa_Blanca": (BLANCO_ROTO, True),
    }
    register_materials(scene, mat_colors)

    def fib_dirs(n):
        out = []
        ga = PI * (3 - math.sqrt(5))
        for k in range(n):
            y = 1 - 2 * (k + 0.5) / n
            r = math.sqrt(1 - y * y)
            out.append(np.array([r * math.cos(ga * k), y, r * math.sin(ga * k)], np.float32))
        return out

    bursts = [("Explosion_Dorada", "Mat_Chispa_Dorada", (-1.6, 3.2, 0.0), 1.1),
              ("Explosion_Roja", "Mat_Chispa_Roja", (1.5, 3.6, -0.3), 0.95),
              ("Explosion_Azul", "Mat_Chispa_Azul", (-0.3, 2.0, 0.3), 0.85),
              ("Explosion_Blanca", "Mat_Chispa_Blanca", (1.9, 1.7, 0.2), 0.75)]
    T = 2.0
    nodes, tracks = [], []
    for i, (name, mat, pos, R) in enumerate(bursts):
        mb = MeshBuilder(outline_thickness=0.01)
        mb.add_sphere(0.09 * R, rings=4, sectors=8, material=mat)
        for k, d in enumerate(fib_dirs(26)):
            # rotacion que lleva +Y a la direccion d
            pitch = math.acos(max(-1.0, min(1.0, float(d[1]))))
            yaw = math.atan2(float(d[0]), float(d[2]))
            L = R * (0.55 if k % 2 else 0.4)
            c = d * (R * 0.35 + L / 2)
            mb.add_cylinder(0.025 * R, 0.0, L, segs=4, center=tuple(c), rot=(pitch, yaw, 0), material=mat)
            mb.add_sphere(0.045 * R, rings=3, sectors=5, center=tuple(d * (R * 0.35 + L + 0.04 * R)), material=mat,
                          outline=False)
        # Nota: euler_to_mat3 aplica Rz*Ry*Rx -> primero inclinacion (X) y luego giro (Y)
        mesh_idx = scene.add_mesh_from_builder(name + "_Mesh", mb)
        node = scene.add_node(name, mesh_idx=mesh_idx, translation=pos)
        nodes.append(node)
        phase = i * 0.25
        times = loop_times(T, 41)
        sc = []
        for t in times:
            u = (float(t) / T + phase) % 1.0
            if u < 0.5:      # expansion rapida desde el centro
                s = 1.0 - (1.0 - u / 0.5) ** 3
            elif u < 0.7:    # se abre un poco mas
                s = 1.0 + 0.1 * (u - 0.5) / 0.2
            else:            # las chispas se apagan encogiendo
                s = 1.1 * (1.0 - (u - 0.7) / 0.3) ** 1.5
            s = max(s, 0.0)
            sc.append([s, s, s])
        tracks += [track(node, "scale", times, sc)]
    scene.add_node("Fuegos_Artificiales_Root", children=nodes, is_root=True)
    scene.add_animation("explotar", tracks)
    st, mats = finish(scene, mat_colors, "fuegos_artificiales", "8. FUEGOS ARTIFICIALES (fuegos_artificiales.glb)",
                      "4 explosiones | anim 'explotar' 2s", yaw=0.0, pitch=8.0)
    return st, mats, [("explotar", T)]


# ---------------------------------------------------------------------------
# 9. CONFETI Y CARAMELOS (20 piezas separadas)
# ---------------------------------------------------------------------------
def build_confeti_caramelos():
    scene = GLBScene("Confeti_Caramelos")
    mat_colors = {
        "Mat_Pieza_Rojo": (ROJO, False),
        "Mat_Pieza_Dorado": (DORADO, False),
        "Mat_Pieza_Azul": (AZUL_NOCHE, False),
        "Mat_Pieza_BlancoRoto": (BLANCO_ROTO, False),
        "Mat_Pieza_Verde": ("#2E9E5B", False),
        "Mat_Pieza_Rosa": ("#E85D8A", False),
        "Mat_Pieza_Turquesa": ("#2BB3C0", False),
        "Mat_Pieza_Morado": ("#7A4FB5", False),
        "Mat_Pieza_Naranja": ("#F08A24", False),
    }
    register_materials(scene, mat_colors)
    cols = list(mat_colors.keys())
    rng = np.random.default_rng(12)

    def caramelo(style, body, alt):
        mb = MeshBuilder(outline_thickness=0.004)
        if style == "clasico":
            mb.add_sphere(0.035, rings=6, sectors=10, scale=(1.35, 1.0, 1.0), rot=(0, 0, 0), material=body)
        elif style == "cilindro":
            mb.add_cylinder(0.03, 0.03, 0.08, segs=10, rot=(0, 0, PI / 2), material=body)
        else:  # rayado
            mb.add_sphere(0.034, rings=6, sectors=10, scale=(1.4, 1.0, 1.0), material=body)
            for x in (-0.02, 0.02):
                mb.add_torus(0.033, 0.006, major_segs=10, minor_segs=4, center=(x, 0, 0), rot=(0, 0, PI / 2), material=alt,
                             outline=False)
        half = 0.045 if style != "cilindro" else 0.04
        for sgn in (-1, 1):  # extremos retorcidos del envoltorio
            mb.add_cylinder(0.008, 0.008, 0.02, segs=5, center=(sgn * (half + 0.005), 0, 0), rot=(0, 0, PI / 2),
                            material=alt, outline=False)
            mb.add_cylinder(0.008, 0.03, 0.035, segs=6, center=(sgn * (half + 0.03), 0, 0), rot=(0, 0, -sgn * PI / 2),
                            material=alt)
        return mb

    def confeti(style, m):
        mb = MeshBuilder(outline_thickness=0.003)
        tilt = (float(rng.uniform(-0.6, 0.6)), float(rng.uniform(0, PI)), float(rng.uniform(-0.6, 0.6)))
        if style == "rect":
            mb.add_box(size=(0.05, 0.006, 0.025), rot=tilt, material=m)
        elif style == "circulo":
            mb.add_cylinder(0.022, 0.022, 0.006, segs=10, rot=tilt, material=m)
        elif style == "estrella":
            mb.add_star_3d(0.03, 0.013, 0.006, 5, rot=(tilt[0] + PI / 2, tilt[1], tilt[2]), material=m)
        elif style == "triangulo":
            mb.add_cylinder(0.03, 0.03, 0.006, segs=3, rot=tilt, material=m)
        else:  # tira rizada
            pts = [[x, 0.008 * math.sin(x * 120), 0.0] for x in np.linspace(-0.035, 0.035, 9)]
            mb.add_tube(np.array(pts, np.float32), radii=0.005, radial_segs=4, scale_xy=(0.4, 1.6), material=m)
        return mb

    pieces = []
    candy_styles = ["clasico", "rayado", "cilindro"]
    confetti_styles = ["rect", "circulo", "estrella", "triangulo", "tira"]
    for k in range(20):
        if k % 2 == 0:
            j = k // 2
            body = cols[j % len(cols)]
            alt = cols[(j + 3) % len(cols)]
            if alt == body:
                alt = "Mat_Pieza_BlancoRoto"
            pieces.append(caramelo(candy_styles[j % 3], body, alt))
        else:
            j = k // 2
            pieces.append(confeti(confetti_styles[j % 5], cols[(j * 2 + 1) % len(cols)]))

    nodes = []
    for k, mb in enumerate(pieces):
        name = f"Pieza_{k + 1:02d}"
        mesh_idx = scene.add_mesh_from_builder(name + "_Mesh", mb)
        c, r = k % 5, k // 5
        nodes.append(scene.add_node(name, mesh_idx=mesh_idx, translation=(-0.4 + c * 0.2, 0.0, -0.3 + r * 0.2)))
    scene.add_node("Confeti_Caramelos_Root", children=nodes, is_root=True)
    st, mats = finish(scene, mat_colors, "confeti_caramelos", "9. CONFETI Y CARAMELOS (confeti_caramelos.glb)",
                      "20 nodos Pieza_01..20", yaw=0.0, pitch=42.0)
    return st, mats, []


# ---------------------------------------------------------------------------
# Validacion independiente del GLB (lee el archivo como lo haria un cargador)
# ---------------------------------------------------------------------------
def validate_glb(path, expect_nodes=(), expect_anim=None):
    data = open(path, "rb").read()
    magic, ver, total = struct.unpack("<III", data[:12])
    assert magic == 0x46546C67 and ver == 2 and total == len(data), "cabecera GLB invalida"
    jlen, jtype = struct.unpack("<II", data[12:20])
    assert jtype == 0x4E4F534A
    gltf = json.loads(data[20:20 + jlen])
    blen, btype = struct.unpack("<II", data[20 + jlen:28 + jlen])
    assert btype == 0x004E4942 and blen == gltf["buffers"][0]["byteLength"]
    acc = gltf["accessors"]
    for bv in gltf["bufferViews"]:
        assert bv["byteOffset"] + bv["byteLength"] <= blen
    tris = 0
    for m in gltf["meshes"]:
        for p in m["primitives"]:
            assert acc[p["attributes"]["POSITION"]]["count"] == acc[p["attributes"]["NORMAL"]]["count"]
            tris += acc[p["indices"]]["count"] // 3
            assert acc[p["indices"]]["max"][0] < acc[p["attributes"]["POSITION"]]["count"]
    names = [n["name"] for n in gltf["nodes"]]
    for n in expect_nodes:
        assert n in names, f"falta nodo {n}"
    anims = []
    for a in gltf.get("animations", []):
        dur = 0.0
        for s in a["samplers"]:
            ti, vo = acc[s["input"]], acc[s["output"]]
            assert ti["count"] == vo["count"], "pista con claves desiguales"
            dur = max(dur, ti["max"][0])
        for c in a["channels"]:
            assert c["target"]["node"] < len(gltf["nodes"])
        anims.append((a["name"], round(dur, 3), len(a["channels"])))
    if expect_anim:
        assert any(n == expect_anim[0] and abs(d - expect_anim[1]) < 1e-3 for n, d, _ in anims), \
            f"falta animacion {expect_anim}"
    assert tris < TRI_LIMIT, f"{tris} triangulos"
    png = path[:-4] + ".png"
    assert os.path.exists(png) and os.path.getsize(png) > 1000, "falta PNG"
    return tris, anims, len(gltf["nodes"]), len(gltf["meshes"])


if __name__ == "__main__":
    builders = [
        ("polo_norte_taller.glb", build_polo_norte_taller, [], None),
        ("aurora_boreal.glb", build_aurora_boreal, [f"Aurora_{i:02d}" for i in range(1, 5)], ("ondular", 4.0)),
        ("desierto_oriente.glb", build_desierto_oriente, [], None),
        ("palacio_oriental.glb", build_palacio_oriental, [], None),
        ("estrella_belen.glb", build_estrella_belen, ["Estrella", "Estela"], ("brillar", 3.0)),
        ("fuego_chimenea.glb", build_fuego_chimenea, ["Llama_Roja", "Llama_Naranja", "Llama_Amarilla"], ("arder", 1.0)),
        ("humo.glb", build_humo, [f"Humo_{i:02d}" for i in range(1, 6)], ("subir", 3.0)),
        ("fuegos_artificiales.glb", build_fuegos_artificiales,
         ["Explosion_Dorada", "Explosion_Roja", "Explosion_Azul", "Explosion_Blanca"], ("explotar", 2.0)),
        ("confeti_caramelos.glb", build_confeti_caramelos, [f"Pieza_{i:02d}" for i in range(1, 21)], None),
    ]
    rows = []
    all_ok = True
    for fname, fn, exp_nodes, exp_anim in builders:
        print(f"Generando {fname} ...", flush=True)
        stats, mats, anims = fn()
        try:
            tris, file_anims, n_nodes, n_meshes = validate_glb(os.path.join(OUT_DIR, fname), exp_nodes, exp_anim)
            ok = "OK"
        except AssertionError as e:
            ok, tris, file_anims, n_nodes, n_meshes = f"ERROR: {e}", stats["total_tris"], [], 0, 0
            all_ok = False
        rows.append((fname, stats["dims"], tris, n_nodes, n_meshes, mats, file_anims, ok))

    print()
    hdr = (f"{'Archivo':25s} | {'Dim X x Y x Z (m)':24s} | {'Tris':>6s} | {'Nodos':>5s} | {'Mallas':>6s} | "
           f"{'Animacion (s, pistas)':22s} | {'Valid.':6s} | Materiales")
    print(hdr)
    print("-" * 200)
    for (fname, d, tris, nn, nm, mats, anims, ok) in rows:
        a = ", ".join(f"{n} {dur:g}s/{ch}" for n, dur, ch in anims) or "-"
        print(f"{fname:25s} | {d[0]:6.2f} x {d[1]:6.2f} x {d[2]:6.2f} | {tris:6d} | {nn:5d} | {nm:6d} | {a:22s} | "
              f"{ok:6s} | {', '.join(mats)}")
    print()
    print("VALIDACION COMPLETA: 9 GLB + 9 PNG correctos, todos < 20.000 triangulos" if all_ok
          else "ATENCION: hay errores de validacion")
