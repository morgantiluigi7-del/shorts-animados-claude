"""
build_cartera.py  -  Objeto clave del Short «Papá Noel vs Reyes Magos»: la cartera del padre.

Misma base que build_models*.py:
  - glb_engine.py (MeshBuilder, GLBScene, render_scene_preview, animaciones glTF)
  - utilidades de build_models_2.py / build_models_3.py (materiales, finish, track, validate_glb)
  - contorno cartoon "Mat_Outline_Black" (casco invertido), origen en la base centrada, +Y arriba, frente +Z
  - nodos animados como HIJOS del nodo raíz estático Cartera_Root
  - sin texto, números, logos, personas ni animales realistas

Medidas: cartera real cerrada ~0,11 x 0,09 m; se construye ya a escala x4 (~0,44 x 0,36 m) para que se lea en cámara.
La cartera está tumbada, con la bisagra (el pliegue) en el borde trasero (z = 0) a lo largo del eje X.

Animaciones (bucle):
  - "abrir" 1,2 s: Tapa gira sobre la bisagra de 0° (cerrada) a 170° (abierta)
  - "polilla_vuela" 2,0 s: la Polilla sale del interior y sube ~0,6 m en espiral aleteando

Uso:  python build_cartera.py   (genera modelos_navidad/cartera.glb + cartera.png y valida)
"""
import os
import math
import numpy as np
from glb_engine import MeshBuilder, GLBScene, render_scene_preview, catmull_rom_chain, euler_to_quat
from build_models_2 import OUT_DIR, PI, register_materials, used_materials
from build_models_3 import loop_times, track, validate_glb

K = 4.0                       # escala de lectura en cámara
W, D = 0.11 * K, 0.09 * K     # 0,44 x 0,36 m de planta (cerrada)
HB, HT = 0.021, 0.021         # grosor de piel de base y tapa
LIN = 0.004                   # grosor del forro
MARGEN = 0.016                # borde de piel alrededor del forro

PIEL, COSTURA, FORRO, RANURA = "#7A4A2B", "#A8703F", "#D9C3A0", "#C4AA82"
BILLETE, BILLETE_SOMBRA = "#7E9B6E", "#6A8660"
POLILLA, POLILLA_ALA, POLILLA_OJO, POLILLA_PUPILA = "#8C8070", "#A39683", "#F5F0E6", "#1A1712"


def costuras(mb, y, x0, x1, z0, z1, paso=0.024):
    """trazos de costura (rayas cortas) alrededor de un rectángulo, a la altura y"""
    def tramo(a, b, fijo, eje):
        n = max(2, int(abs(b - a) / paso))
        for i in range(n):
            t = (i + 0.5) / n
            c = a + (b - a) * t
            if eje == "x":
                mb.add_box((paso * 0.55, 0.003, 0.005), center=(c, y, fijo), material="Mat_Cartera_Costura", outline=False)
            else:
                mb.add_box((0.005, 0.003, paso * 0.55), center=(fijo, y, c), material="Mat_Cartera_Costura", outline=False)
    tramo(x0, x1, z0, "x"); tramo(x0, x1, z1, "x"); tramo(z0, z1, x0, "z"); tramo(z0, z1, x1, "z")


def build_cartera():
    scene = GLBScene("Cartera")
    mat_colors = {
        "Mat_Cartera_Piel": (PIEL, False),
        "Mat_Cartera_Costura": (COSTURA, False),
        "Mat_Cartera_Forro": (FORRO, False),
        "Mat_Cartera_Ranura": (RANURA, False),
        "Mat_Cartera_Billete": (BILLETE, False),
        "Mat_Cartera_Billete_Pliegue": (BILLETE_SOMBRA, False),
        "Mat_Cartera_Polilla": (POLILLA, False),
        "Mat_Cartera_Polilla_Ala": (POLILLA_ALA, False),
        "Mat_Cartera_Polilla_Ojo": (POLILLA_OJO, False),
        "Mat_Cartera_Polilla_Pupila": (POLILLA_PUPILA, False),
    }
    register_materials(scene, mat_colors)

    # ---------------- Base_Cartera (mitad inferior, estática) ----------------
    mb = MeshBuilder(outline_thickness=0.006)
    mb.add_rounded_box((W, HB, D), radius=0.008, segs=2, center=(0, HB / 2, D / 2), material="Mat_Cartera_Piel")
    # forro interior y bolsillo de billetes junto al pliegue
    mb.add_box((W - 2 * MARGEN, LIN, D - 2 * MARGEN), center=(0, HB + LIN / 2 - 0.001, D / 2), material="Mat_Cartera_Forro", outline=False)
    mb.add_box((W - 2 * MARGEN, LIN * 0.8, D * 0.42), center=(0, HB + LIN + 0.0005, D * 0.62), material="Mat_Cartera_Ranura", outline=False)
    costuras(mb, HB + 0.0005, -W / 2 + MARGEN * 0.5, W / 2 - MARGEN * 0.5, MARGEN * 0.5, D - MARGEN * 0.5)
    # Billete arrugado: tres tramos plegados en zigzag que asoman por el lado derecho
    tramos = [(0.07, 0.10, 0.00, -0.10), (0.155, 0.09, 0.006, 0.22), (0.235, 0.08, 0.001, -0.28)]
    for i, (cx, ln, dy, rz) in enumerate(tramos):
        mb.add_box((ln, 0.0035, 0.13 - i * 0.012), center=(cx, HB + LIN + 0.003 + dy, D * 0.55 + i * 0.006),
                   rot=(0.05 * (i - 1), 0.12 * (1 - i), rz), material="Mat_Cartera_Billete" if i != 1 else "Mat_Cartera_Billete_Pliegue")
    # arruga en la punta (pico doblado)
    mb.add_box((0.03, 0.0035, 0.06), center=(0.275, HB + LIN + 0.012, D * 0.52), rot=(0.5, 0.3, 0.6), material="Mat_Cartera_Billete_Pliegue")
    m_base = scene.add_mesh_from_builder("Base_Cartera_Mesh", mb)

    # ---------------- Tapa (origen en la bisagra: x = 0, y = HB, z = 0) ----------------
    mt = MeshBuilder(outline_thickness=0.006)
    mt.add_rounded_box((W, HT, D), radius=0.008, segs=2, center=(0, LIN + HT / 2, D / 2), material="Mat_Cartera_Piel")
    mt.add_box((W - 2 * MARGEN, LIN, D - 2 * MARGEN), center=(0, LIN / 2 + 0.0005, D / 2), material="Mat_Cartera_Forro", outline=False)
    # dos ranuras lisas para tarjetas, en la cara interior (abajo cuando está cerrada)
    for k in range(2):
        mt.add_box((W - 2 * MARGEN - 0.02, 0.002, D * 0.2), center=(0, -0.0006, D * (0.38 + 0.26 * k)), material="Mat_Cartera_Ranura", outline=False)
        mt.add_box((W - 2 * MARGEN - 0.02, 0.0025, 0.004), center=(0, -0.0012, D * (0.38 + 0.26 * k) - D * 0.1), material="Mat_Cartera_Costura", outline=False)
    costuras(mt, LIN + HT + 0.0005, -W / 2 + MARGEN * 0.5, W / 2 - MARGEN * 0.5, MARGEN * 0.5, D - MARGEN * 0.5)
    # pliegue redondeado de la bisagra
    mt.add_cylinder(0.012, 0.012, W * 0.98, segs=10, center=(0, LIN * 0.5, 0.0), rot=(0, 0, PI / 2), material="Mat_Cartera_Piel")
    m_tapa = scene.add_mesh_from_builder("Tapa_Mesh", mt)

    # ---------------- Polilla cartoon (cuerpo + dos alas articuladas) ----------------
    mp = MeshBuilder(outline_thickness=0.004)
    mp.add_capsule(radius=0.014, height=0.05, segs=10, cap_rings=3, center=(0, 0, 0), rot=(PI / 2, 0, 0), material="Mat_Cartera_Polilla")
    mp.add_sphere(0.016, rings=6, sectors=10, center=(0, 0.004, 0.036), material="Mat_Cartera_Polilla")
    for s in (-1, 1):
        mp.add_sphere(0.0075, rings=5, sectors=8, center=(0.008 * s, 0.012, 0.047), material="Mat_Cartera_Polilla_Ojo", outline=False)
        mp.add_sphere(0.0038, rings=4, sectors=6, center=(0.009 * s, 0.013, 0.053), material="Mat_Cartera_Polilla_Pupila", outline=False)
        ant = catmull_rom_chain([[0.006 * s, 0.016, 0.044], [0.014 * s, 0.035, 0.06], [0.026 * s, 0.045, 0.058]], samples_per_seg=3)
        mp.add_tube(ant, radii=np.linspace(0.0022, 0.0014, len(ant)), radial_segs=5, material="Mat_Cartera_Polilla", outline=False)
    m_pol = scene.add_mesh_from_builder("Polilla_Mesh", mp)

    def ala(signo):
        ma = MeshBuilder(outline_thickness=0.004)
        ma.add_sphere(0.05, rings=5, sectors=10, scale=(1.0, 0.08, 0.75), center=(0.05 * signo, 0, 0.008), material="Mat_Cartera_Polilla_Ala")
        ma.add_sphere(0.032, rings=4, sectors=9, scale=(1.0, 0.08, 0.8), center=(0.03 * signo, 0, -0.035), material="Mat_Cartera_Polilla_Ala")
        ma.add_sphere(0.012, rings=4, sectors=8, scale=(1.0, 0.3, 1.0), center=(0.058 * signo, 0.004, 0.012), material="Mat_Cartera_Polilla", outline=False)
        return scene.add_mesh_from_builder(("Ala_Izq" if signo < 0 else "Ala_Der") + "_Mesh", ma)
    m_ai, m_ad = ala(-1), ala(1)

    n_base = scene.add_node("Base_Cartera", mesh_idx=m_base)
    n_tapa = scene.add_node("Tapa", mesh_idx=m_tapa, translation=(0.0, HB, 0.0))
    n_ai = scene.add_node("Ala_Izq", mesh_idx=m_ai, translation=(-0.01, 0.004, 0.0))
    n_ad = scene.add_node("Ala_Der", mesh_idx=m_ad, translation=(0.01, 0.004, 0.0))
    p0 = (0.0, HB + 0.012, D * 0.5)
    n_pol = scene.add_node("Polilla", mesh_idx=m_pol, translation=p0, children=[n_ai, n_ad])
    scene.nodes[n_pol]["scale"] = [0.001, 0.001, 0.001]   # dormida dentro de la cartera hasta que vuela
    scene.add_node("Cartera_Root", children=[n_base, n_tapa, n_pol], is_root=True)

    # ---------------- animaciones ----------------
    TA = 1.2
    ta = loop_times(TA, 25)
    ease = lambda u: u * u * (3 - 2 * u)
    rot_tapa = [euler_to_quat(-math.radians(170.0) * ease(min(1.0, t / (TA * 0.85))), 0.0, 0.0) for t in ta]
    scene.add_animation("abrir", [track(n_tapa, "rotation", ta, rot_tapa)])

    TP = 2.0
    tp = loop_times(TP, 49)
    tr, sc, rot, rai, rad_ = [], [], [], [], []
    for t in tp:
        u = t / TP
        ang = 2 * PI * 1.75 * u
        r = 0.13 * ease(min(1.0, u * 2.0))
        tr.append([p0[0] + r * math.cos(ang), p0[1] + 0.6 * ease(u), p0[2] + r * math.sin(ang)])
        s = min(1.0, u / 0.08) * (1.0 if u < 0.92 else max(0.001, (1.0 - u) / 0.08))
        s = max(s, 0.001)
        sc.append([s, s, s])
        rot.append(euler_to_quat(-0.35, -ang - PI / 2, 0.12 * math.sin(ang * 2)))
        flap = 0.95 * math.sin(2 * PI * 9.0 * u)
        rai.append(euler_to_quat(0.0, 0.0, -flap))
        rad_.append(euler_to_quat(0.0, 0.0, flap))
    scene.add_animation("polilla_vuela", [track(n_pol, "translation", tp, tr), track(n_pol, "scale", tp, sc),
                                          track(n_pol, "rotation", tp, rot),
                                          track(n_ai, "rotation", tp, rai), track(n_ad, "rotation", tp, rad_)])

    # ---------------- exportar + vista previa (semiabierta, polilla saliendo) ----------------
    scene.normalize_to_ground()
    glb_path = os.path.join(OUT_DIR, "cartera.glb")
    scene.export_glb(glb_path)
    stats = scene.get_stats()
    d = stats["dims"]
    rest = (dict(scene.nodes[n_tapa]), dict(scene.nodes[n_pol]), dict(scene.nodes[n_ai]), dict(scene.nodes[n_ad]))
    scene.nodes[n_tapa]["rotation"] = euler_to_quat(-math.radians(118.0), 0.0, 0.0)
    scene.nodes[n_pol]["translation"] = [0.06, HB + 0.2, D * 0.62]
    scene.nodes[n_pol]["rotation"] = euler_to_quat(-0.5, 0.6, 0.0)
    scene.nodes[n_pol].pop("scale", None)
    scene.nodes[n_ai]["rotation"] = euler_to_quat(0.0, 0.0, -0.45)
    scene.nodes[n_ad]["rotation"] = euler_to_quat(0.0, 0.0, 0.45)
    render_scene_preview(scene, mat_colors, os.path.join(OUT_DIR, "cartera.png"), "CARTERA DEL PADRE (cartera.glb)",
                         f"Dim: {d[0]:.2f}m x {d[1]:.2f}m x {d[2]:.2f}m | Tris: {stats['total_tris']:,} | anims 'abrir' 1.2s, 'polilla_vuela' 2s",
                         cam_yaw_deg=28.0, cam_pitch_deg=30.0)
    scene.nodes[n_tapa], scene.nodes[n_pol], scene.nodes[n_ai], scene.nodes[n_ad] = rest
    return stats, used_materials(scene)


if __name__ == "__main__":
    print("Generando cartera.glb ...", flush=True)
    stats, mats = build_cartera()
    path = os.path.join(OUT_DIR, "cartera.glb")
    tris, anims, n_nodes, n_meshes = validate_glb(path, ["Cartera_Root", "Base_Cartera", "Tapa", "Polilla", "Ala_Izq", "Ala_Der"], ("abrir", 1.2))
    assert any(n == "polilla_vuela" and abs(dur - 2.0) < 1e-3 for n, dur, _ in anims), "falta animacion polilla_vuela"
    propios = [m for m in mats if m != "Mat_Outline_Black"]
    assert all(m.startswith("Mat_Cartera_") for m in propios), "material sin prefijo Mat_Cartera_"
    d = stats["dims"]
    print()
    print(f"Dimensiones (X, Y, Z): {d[0]:.3f} x {d[1]:.3f} x {d[2]:.3f} m (cerrada, pose de reposo)")
    print(f"Triangulos: {tris:,} (limite 20.000) | nodos {n_nodes} | mallas {n_meshes}")
    print("Materiales:", ", ".join(mats))
    for n, dur, ch in anims:
        print(f"Animacion '{n}': {dur:g} s, {ch} pistas")
    print("VALIDACION COMPLETA: cartera.glb + cartera.png correctos")
