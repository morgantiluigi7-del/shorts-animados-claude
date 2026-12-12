import os
import math
import numpy as np
from glb_engine import (
    MeshBuilder, GLBScene, catmull_rom_chain, euler_to_quat, render_scene_preview
)

OUT_DIR = "modelos_navidad"
os.makedirs(OUT_DIR, exist_ok=True)

def build_trineo_papanoel():
    scene = GLBScene("Trineo_PapaNoel")
    # Brand & object materials
    mat_colors = {
        "Mat_Trineo_Rojo": ("#C0392B", False),
        "Mat_Trineo_Dorado": ("#D4A24C", False),
        "Mat_Trineo_Asiento_Azul": ("#1B2A4A", False),
        "Mat_Trineo_BlancoRoto": ("#F5F0E6", False),
        "Mat_Saco_Regalos": ("#C88A4B", False),
        "Mat_Regalo_Azul": ("#1B2A4A", False),
        "Mat_Regalo_Verde": ("#2E7D5B", False),
        "Mat_Regalo_Dorado": ("#D4A24C", False),
        "Mat_Regalo_Rojo": ("#C0392B", False),
        "Mat_Regalo_Blanco": ("#F5F0E6", False),
    }
    for name, (hx, _) in mat_colors.items():
        scene.add_material(name, hx, roughness=0.88)

    mb = MeshBuilder(outline_thickness=0.016)

    # 1. Curved Gold Runners (left X=+0.54, right X=-0.54)
    for side in (-1.0, 1.0):
        x = side * 0.54
        runner_pts = catmull_rom_chain([
            [x, 0.22, -1.05],
            [x, 0.04, -0.85],
            [x, 0.03,  0.00],
            [x, 0.04,  0.75],
            [x, 0.22,  1.08],
            [x, 0.52,  1.18],
            [x, 0.66,  1.00],
            [x, 0.54,  0.86],
        ], samples_per_seg=7)
        mb.add_tube(runner_pts, radii=0.032, radial_segs=6, material="Mat_Trineo_Dorado")
        # Front tip ball finial
        mb.add_sphere(radius=0.048, rings=8, sectors=12, center=(x, 0.54, 0.86), material="Mat_Trineo_Dorado")
        # Rear tip ball finial
        mb.add_sphere(radius=0.045, rings=8, sectors=12, center=(x, 0.22, -1.05), material="Mat_Trineo_Dorado")

        # 3 vertical gold struts per side
        for z_pos, top_y in [(-0.68, 0.42), (0.0, 0.36), (0.65, 0.42)]:
            mb.add_cylinder(r_bot=0.024, r_top=0.024, height=top_y - 0.03, segs=10,
                            center=(x, 0.03 + (top_y - 0.03)*0.5, z_pos), material="Mat_Trineo_Dorado")

    # Crossbars between runners
    for z_pos in (-0.68, 0.0, 0.65):
        mb.add_cylinder(r_bot=0.022, r_top=0.022, height=1.08, segs=10,
                        center=(0.0, 0.16, z_pos), rot=(0, 0, math.pi*0.5), material="Mat_Trineo_Dorado")

    # 2. Main Sleigh Chassis & Curved Cartoon Side Panels
    # Base floor tub
    mb.add_rounded_box(size=(1.06, 0.22, 1.72), radius=0.08, segs=1, center=(0.0, 0.38, -0.02), material="Mat_Trineo_Rojo")
    # Gold lower molding band
    mb.add_rounded_box(size=(1.10, 0.06, 1.76), radius=0.025, segs=1, center=(0.0, 0.31, -0.02), material="Mat_Trineo_Dorado")

    # Curved backrest (-Z) and front dashboard (+Z)
    mb.add_rounded_box(size=(1.08, 0.64, 0.18), radius=0.07, segs=1, center=(0.0, 0.68, -0.78), rot=(-0.22, 0, 0), material="Mat_Trineo_Rojo")
    mb.add_rounded_box(size=(1.04, 0.48, 0.16), radius=0.06, segs=1, center=(0.0, 0.60, 0.76), rot=(0.24, 0, 0), material="Mat_Trineo_Rojo")

    # Plush Off-White Fur Rim on backrest & dashboard
    mb.add_capsule(radius=0.075, height=1.14, segs=12, cap_rings=3, center=(0.0, 0.98, -0.85), rot=(0, 0, math.pi*0.5), material="Mat_Trineo_BlancoRoto")
    mb.add_capsule(radius=0.065, height=1.08, segs=12, cap_rings=3, center=(0.0, 0.82, 0.82), rot=(0, 0, math.pi*0.5), material="Mat_Trineo_BlancoRoto")

    # Left & Right Sculpted Side Walls + Sweeping Golden Top Rails
    for side in (-1.0, 1.0):
        x_wall = side * 0.50
        # Lower side skirt
        mb.add_rounded_box(size=(0.10, 0.36, 1.62), radius=0.04, segs=1, center=(x_wall, 0.52, -0.02), material="Mat_Trineo_Rojo")
        # Rear high wing panel
        mb.add_rounded_box(size=(0.10, 0.34, 0.56), radius=0.04, segs=1, center=(x_wall, 0.76, -0.56), rot=(-0.15, 0, 0), material="Mat_Trineo_Rojo")
        # Front curved prow wing
        mb.add_rounded_box(size=(0.10, 0.28, 0.46), radius=0.04, segs=1, center=(x_wall, 0.68, 0.56), rot=(0.18, 0, 0), material="Mat_Trineo_Rojo")

        # Sweeping golden top rail along S-curve
        rail_pts = catmull_rom_chain([
            [side * 0.52, 0.98, -0.84],
            [side * 0.52, 0.88, -0.45],
            [side * 0.52, 0.68, -0.05],
            [side * 0.52, 0.72,  0.42],
            [side * 0.52, 0.84,  0.80],
        ], samples_per_seg=6)
        mb.add_tube(rail_pts, radii=0.032, radial_segs=6, material="Mat_Trineo_Dorado")

        # Decorative gold star emblem on side
        mb.add_star_3d(outer_r=0.13, inner_r=0.06, depth=0.04, center=(side * 0.56, 0.52, 0.02),
                       rot=(0, side * math.pi * 0.5, 0), material="Mat_Trineo_Dorado")

    # 3. Night-Blue Cushioned Driver Bench (front half)
    mb.add_rounded_box(size=(0.90, 0.22, 0.52), radius=0.07, segs=1, center=(0.0, 0.52, 0.34), material="Mat_Trineo_Asiento_Azul")
    mb.add_rounded_box(size=(0.88, 0.26, 0.16), radius=0.06, segs=1, center=(0.0, 0.66, 0.12), rot=(-0.15, 0, 0), material="Mat_Trineo_Asiento_Azul")

    # 4. Plump Gift Sacks in the Rear Cargo Area
    # Main big burlap sack
    mb.add_sphere(radius=0.34, rings=8, sectors=12, scale=(1.05, 1.15, 0.95), center=(-0.14, 0.78, -0.36), material="Mat_Saco_Regalos")
    mb.add_cylinder(r_bot=0.14, r_top=0.22, height=0.18, segs=12, center=(-0.14, 1.18, -0.36), material="Mat_Saco_Regalos")
    mb.add_torus(major_r=0.13, minor_r=0.025, major_segs=10, minor_segs=6, center=(-0.14, 1.12, -0.36), material="Mat_Trineo_Dorado")

    # Second off-white sack next to it
    mb.add_sphere(radius=0.28, rings=8, sectors=12, scale=(1.0, 1.10, 0.95), center=(0.24, 0.72, -0.44), material="Mat_Trineo_BlancoRoto")
    mb.add_cylinder(r_bot=0.11, r_top=0.18, height=0.15, segs=12, center=(0.24, 1.05, -0.44), material="Mat_Trineo_BlancoRoto")
    mb.add_torus(major_r=0.10, minor_r=0.022, major_segs=10, minor_segs=6, center=(0.24, 1.00, -0.44), material="Mat_Trineo_Rojo")

    # 5. Colorful Cartoon Wrapped Presents with Ribbons & Bows
    def add_gift_box(size, center, rot, box_mat, ribbon_mat):
        sx, sy, sz = size
        mb.add_rounded_box(size=size, radius=min(sx, sy, sz)*0.12, segs=1, center=center, rot=rot, material=box_mat)
        # Cross ribbons
        mb.add_box(size=(sx + 0.016, sy + 0.016, sz * 0.22), center=center, rot=rot, material=ribbon_mat, outline=False)
        mb.add_box(size=(sx * 0.22, sy + 0.016, sz + 0.016), center=center, rot=rot, material=ribbon_mat, outline=False)
        # Bow loops on top
        from glb_engine import euler_to_mat3
        R = euler_to_mat3(*rot)
        top_offset = R @ np.array([0.0, sy * 0.5 + 0.025, 0.0], dtype=np.float32)
        bow_c = np.asarray(center, dtype=np.float32) + top_offset
        mb.add_sphere(radius=0.04, rings=6, sectors=10, scale=(1.4, 0.7, 0.8), center=bow_c + R @ np.array([0.035, 0, 0]), rot=rot, material=ribbon_mat)
        mb.add_sphere(radius=0.04, rings=6, sectors=10, scale=(1.4, 0.7, 0.8), center=bow_c + R @ np.array([-0.035, 0, 0]), rot=rot, material=ribbon_mat)

    add_gift_box((0.30, 0.26, 0.28), (0.20, 0.62, -0.10), (0.05, 0.35, -0.08), "Mat_Regalo_Azul", "Mat_Regalo_Dorado")
    add_gift_box((0.26, 0.24, 0.26), (-0.22, 0.60, -0.04), (-0.08, -0.25, 0.10), "Mat_Regalo_Verde", "Mat_Regalo_Blanco")
    add_gift_box((0.22, 0.20, 0.22), (0.04, 0.84, -0.16), (0.12, 0.55, 0.14), "Mat_Regalo_Dorado", "Mat_Regalo_Rojo")
    add_gift_box((0.20, 0.18, 0.20), (-0.02, 0.58, 0.14), (0.0, 0.15, 0.0), "Mat_Regalo_Blanco", "Mat_Regalo_Azul")
    add_gift_box((0.18, 0.22, 0.18), (0.22, 0.84, -0.24), (-0.15, 0.2, -0.2), "Mat_Regalo_Rojo", "Mat_Regalo_Dorado")

    mesh_idx = scene.add_mesh_from_builder("Trineo_Mesh", mb)
    scene.add_node("Trineo_PapaNoel_Root", mesh_idx=mesh_idx, is_root=True)
    scene.normalize_to_ground()

    glb_path = os.path.join(OUT_DIR, "trineo_papanoel.glb")
    png_path = os.path.join(OUT_DIR, "trineo_papanoel.png")
    scene.export_glb(glb_path)
    stats = scene.get_stats()
    d = stats["dims"]
    render_scene_preview(
        scene, mat_colors, png_path,
        "1. TRINEO PAPA NOEL (trineo_papanoel.glb)",
        f"Dim: {d[0]:.2f}m x {d[1]:.2f}m x {d[2]:.2f}m | Tris: {stats['total_tris']:,} | +Z Forward",
        cam_yaw_deg=38.0, cam_pitch_deg=22.0
    )
    return stats, list(mat_colors.keys()) + ["Mat_Outline_Black"], []


def build_camello():
    scene = GLBScene("Camello_Oriental")
    # Distinct materials so user can easily swap colors for 3 variants (Melchor, Gaspar, Baltasar)
    mat_colors = {
        "Mat_Camello_Piel": ("#D8A460", False),
        "Mat_Camello_Pezunas": ("#4A3525", False),
        "Mat_Camello_Manta_Principal": ("#1B2A4A", False),
        "Mat_Camello_Manta_Secundaria": ("#C0392B", False),
        "Mat_Camello_Ribete_Dorado": ("#D4A24C", False),
        "Mat_Camello_Silla_Cojin": ("#F5F0E6", False),
    }
    for name, (hx, _) in mat_colors.items():
        scene.add_material(name, hx, roughness=0.90)

    outline_t = 0.015

    # --- A. TORSO + HUMP + ORIENTAL BLANKETS & SADDLE ---
    mb_torso = MeshBuilder(outline_thickness=outline_t)
    # Main rounded barrel torso (centered around Y=1.18, Z=0)
    mb_torso.add_capsule(radius=0.33, height=1.28, segs=10, cap_rings=4,
                         center=(0.0, 1.18, 0.0), rot=(math.pi * 0.5, 0, 0), material="Mat_Camello_Piel")
    # Plump cartoon hump
    mb_torso.add_sphere(radius=0.32, rings=8, sectors=12, scale=(0.88, 1.18, 1.10),
                        center=(0.0, 1.56, -0.02), material="Mat_Camello_Piel")

    # Rich Oriental Saddle Blanket (layered curved rounded boxes draped over torso)
    # Bottom scalloped fringe blanket (Gold)
    mb_torso.add_rounded_box(size=(0.76, 0.54, 0.94), radius=0.09, segs=1,
                             center=(0.0, 1.24, -0.02), material="Mat_Camello_Ribete_Dorado")
    # Main Oriental Blanket (Night Blue - easy to swap per King!)
    mb_torso.add_rounded_box(size=(0.79, 0.46, 0.86), radius=0.09, segs=1,
                             center=(0.0, 1.28, -0.02), material="Mat_Camello_Manta_Principal")
    # Upper Crimson Accent Blanket
    mb_torso.add_rounded_box(size=(0.81, 0.34, 0.72), radius=0.08, segs=1,
                             center=(0.0, 1.35, -0.02), material="Mat_Camello_Manta_Secundaria")

    # Decorative gold tassels along blanket lower edge
    for side in (-1.0, 1.0):
        for z_t in (-0.34, -0.12, 0.10, 0.32):
            mb_torso.add_sphere(radius=0.036, rings=6, sectors=8, scale=(0.8, 1.5, 0.8),
                                center=(side * 0.39, 0.96, z_t), material="Mat_Camello_Ribete_Dorado")

    # Oriental Wooden/Cushioned Saddle Frame (No Rider)
    mb_torso.add_rounded_box(size=(0.66, 0.24, 0.62), radius=0.07, segs=1,
                             center=(0.0, 1.66, -0.02), material="Mat_Camello_Silla_Cojin")
    # Front & Back ornate saddle pommels (Gold + Red)
    mb_torso.add_rounded_box(size=(0.56, 0.28, 0.14), radius=0.05, segs=1,
                             center=(0.0, 1.82, 0.24), rot=(0.25, 0, 0), material="Mat_Camello_Ribete_Dorado")
    mb_torso.add_rounded_box(size=(0.56, 0.30, 0.14), radius=0.05, segs=1,
                             center=(0.0, 1.84, -0.28), rot=(-0.25, 0, 0), material="Mat_Camello_Ribete_Dorado")
    # Saddle strap & stirrups
    mb_torso.add_torus(major_r=0.36, minor_r=0.025, major_segs=14, minor_segs=6,
                       center=(0.0, 1.20, 0.12), rot=(0, 0, math.pi * 0.5), material="Mat_Camello_Ribete_Dorado")
    for side in (-1.0, 1.0):
        mb_torso.add_cylinder(r_bot=0.015, r_top=0.015, height=0.38, segs=6,
                              center=(side * 0.42, 1.12, 0.14), material="Mat_Camello_Ribete_Dorado")
        mb_torso.add_torus(major_r=0.055, minor_r=0.016, major_segs=12, minor_segs=6,
                           center=(side * 0.42, 0.92, 0.14), rot=(0, math.pi*0.5, 0), material="Mat_Camello_Ribete_Dorado")

    # Ornamental chest collar with golden bells
    mb_torso.add_torus(major_r=0.26, minor_r=0.032, major_segs=16, minor_segs=6,
                       center=(0.0, 1.24, 0.48), rot=(0.55, 0, 0), material="Mat_Camello_Manta_Secundaria")
    for bx, by, bz in [(0.0, 1.02, 0.62), (0.14, 1.08, 0.58), (-0.14, 1.08, 0.58)]:
        mb_torso.add_sphere(radius=0.04, rings=6, sectors=8, center=(bx, by, bz), material="Mat_Camello_Ribete_Dorado")

    mesh_torso = scene.add_mesh_from_builder("Camello_Torso_Mesh", mb_torso)

    # --- B. NECK (pivot at (0, 1.24, 0.48)) ---
    mb_neck = MeshBuilder(outline_thickness=outline_t)
    neck_pts = catmull_rom_chain([
        [0.0, 0.00, 0.00],
        [0.0, 0.12, 0.24],
        [0.0, 0.36, 0.36],
        [0.0, 0.62, 0.38],
    ], samples_per_seg=6)
    neck_radii = np.linspace(0.19, 0.13, len(neck_pts))
    mb_neck.add_tube(neck_pts, radii=neck_radii, radial_segs=12, material="Mat_Camello_Piel")
    # Decorative neck tassel band
    mb_neck.add_torus(major_r=0.145, minor_r=0.022, major_segs=10, minor_segs=6,
                      center=(0.0, 0.42, 0.37), rot=(math.pi*0.45, 0, 0), material="Mat_Camello_Ribete_Dorado")
    mesh_neck = scene.add_mesh_from_builder("Camello_Cuello_Mesh", mb_neck)

    # --- C. HEAD (pivot at top of neck (0, 0.62, 0.38) relative to neck) - NO FACE! ---
    mb_head = MeshBuilder(outline_thickness=outline_t)
    # Stylized smooth cartoon cranium
    mb_head.add_sphere(radius=0.16, rings=8, sectors=12, scale=(0.95, 1.05, 1.15),
                       center=(0.0, 0.06, 0.06), material="Mat_Camello_Piel")
    # Rounded cartoon snout/muzzle (completely clean, no eyes/mouth/nostrils)
    mb_head.add_capsule(radius=0.115, height=0.34, segs=12, cap_rings=4,
                        center=(0.0, 0.01, 0.22), rot=(math.pi * 0.56, 0, 0), material="Mat_Camello_Piel")
    # Cute rounded ears
    for side in (-1.0, 1.0):
        mb_head.add_sphere(radius=0.055, rings=7, sectors=10, scale=(0.65, 1.25, 0.8),
                           center=(side * 0.13, 0.18, -0.02), rot=(0, 0, -side * 0.35), material="Mat_Camello_Piel")
    # Ornamental golden bridle strap (purely decorative, no face features)
    mb_head.add_torus(major_r=0.125, minor_r=0.018, major_segs=10, minor_segs=6,
                      center=(0.0, 0.03, 0.16), rot=(math.pi * 0.5, 0, 0), material="Mat_Camello_Ribete_Dorado")
    mb_head.add_sphere(radius=0.035, rings=6, sectors=8, center=(0.0, 0.21, 0.08), material="Mat_Camello_Ribete_Dorado")
    mesh_head = scene.add_mesh_from_builder("Camello_Cabeza_Mesh", mb_head)

    # --- D. TAIL (pivot at (0, 1.24, -0.56)) ---
    mb_tail = MeshBuilder(outline_thickness=outline_t)
    tail_pts = catmull_rom_chain([
        [0.0, 0.0, 0.0],
        [0.0, -0.18, -0.08],
        [0.0, -0.38, -0.06],
    ], samples_per_seg=5)
    mb_tail.add_tube(tail_pts, radii=np.linspace(0.045, 0.026, len(tail_pts)), radial_segs=6, material="Mat_Camello_Piel")
    mb_tail.add_sphere(radius=0.055, rings=7, sectors=10, scale=(0.8, 1.4, 0.8),
                       center=(0.0, -0.42, -0.06), material="Mat_Camello_Pezunas")
    mesh_tail = scene.add_mesh_from_builder("Camello_Cola_Mesh", mb_tail)

    # --- E. LEGS (Upper + Lower segments for realistic articulated walk) ---
    mb_leg_up = MeshBuilder(outline_thickness=outline_t)
    mb_leg_up.add_capsule(radius=0.095, height=0.56, segs=10, cap_rings=3,
                          center=(0.0, -0.22, 0.0), material="Mat_Camello_Piel")
    mesh_leg_up = scene.add_mesh_from_builder("Camello_Pata_Sup_Mesh", mb_leg_up)

    mb_leg_low = MeshBuilder(outline_thickness=outline_t)
    mb_leg_low.add_capsule(radius=0.072, height=0.52, segs=10, cap_rings=3,
                           center=(0.0, -0.22, 0.0), material="Mat_Camello_Piel")
    # Cartoon padded camel foot / hoof
    mb_leg_low.add_cylinder(r_bot=0.105, r_top=0.082, height=0.11, segs=12,
                            center=(0.0, -0.45, 0.02), material="Mat_Camello_Pezunas")
    mesh_leg_low = scene.add_mesh_from_builder("Camello_Pata_Inf_Mesh", mb_leg_low)

    # Assemble Node Hierarchy
    head_node = scene.add_node("Cabeza", mesh_idx=mesh_head, translation=(0.0, 0.62, 0.38))
    neck_node = scene.add_node("Cuello", mesh_idx=mesh_neck, translation=(0.0, 1.24, 0.48), children=[head_node])
    tail_node = scene.add_node("Cola", mesh_idx=mesh_tail, translation=(0.0, 1.24, -0.56))

    leg_configs = [
        ("Pata_Del_Izq", ( 0.21, 1.00,  0.42)),
        ("Pata_Del_Der", (-0.21, 1.00,  0.42)),
        ("Pata_Tras_Izq", ( 0.21, 1.00, -0.42)),
        ("Pata_Tras_Der", (-0.21, 1.00, -0.42)),
    ]
    leg_nodes = {}
    leg_children = []
    for lname, pos in leg_configs:
        low_idx = scene.add_node(f"{lname}_Inf", mesh_idx=mesh_leg_low, translation=(0.0, -0.44, 0.0))
        up_idx = scene.add_node(f"{lname}_Sup", mesh_idx=mesh_leg_up, translation=pos, children=[low_idx])
        leg_nodes[lname] = (up_idx, low_idx)
        leg_children.append(up_idx)

    torso_node = scene.add_node(
        "Torso", mesh_idx=mesh_torso, translation=(0.0, 0.0, 0.0),
        children=[neck_node, tail_node] + leg_children
    )
    root_node = scene.add_node("Camello_Root", children=[torso_node], is_root=True)
    scene.normalize_to_ground()

    # --- F. LOOPING "caminar" ANIMATION (1.6 seconds, 33 frames) ---
    duration = 1.6
    n_frames = 33
    times = np.linspace(0.0, duration, n_frames, dtype=np.float32)
    phases = 2.0 * math.pi * (times / duration)

    # Camel pacing / cartoon walk phase offsets
    leg_phase_map = {
        "Pata_Del_Izq":  0.0,
        "Pata_Tras_Izq": 0.45,
        "Pata_Del_Der":  math.pi,
        "Pata_Tras_Der": math.pi + 0.45,
    }

    tracks = []
    for lname, ph0 in leg_phase_map.items():
        up_idx, low_idx = leg_nodes[lname]
        up_quats = []
        low_quats = []
        for ph in phases:
            s = math.sin(ph + ph0)
            c = math.cos(ph + ph0)
            # Upper leg swings forward (+X rot in glTF tilts -Y forward toward +Z? Wait: R_x(+theta): y' = y cos - z sin, z' = y sin + z cos. For y < 0, negative theta moves -Y toward +Z!)
            hip_angle = -0.34 * s
            # Knee bends when leg swings forward (when c > 0)
            knee_bend = max(0.0, c) * 0.52 + 0.08
            up_quats.append(euler_to_quat(hip_angle, 0.0, 0.0))
            low_quats.append(euler_to_quat(knee_bend, 0.0, 0.0))
        tracks.append({"node_idx": up_idx, "path": "rotation", "times": times, "values": up_quats})
        tracks.append({"node_idx": low_idx, "path": "rotation", "times": times, "values": low_quats})

    # Torso gentle vertical bob & subtle roll
    torso_trans = []
    torso_quats = []
    neck_quats = []
    head_quats = []
    tail_quats = []
    for ph in phases:
        bob = 0.032 * abs(math.sin(ph))
        roll = 0.035 * math.sin(ph)
        pitch = 0.02 * math.cos(2.0 * ph)
        torso_trans.append([0.0, bob, 0.0])
        torso_quats.append(euler_to_quat(pitch, 0.0, roll))
        neck_quats.append(euler_to_quat(0.09 * math.sin(2.0 * ph), 0.0, -roll * 0.5))
        head_quats.append(euler_to_quat(-0.08 * math.sin(2.0 * ph), 0.0, 0.0))
        tail_quats.append(euler_to_quat(0.06 * math.cos(2.0 * ph), 0.0, 0.18 * math.sin(ph)))

    tracks.append({"node_idx": torso_node, "path": "translation", "times": times, "values": torso_trans})
    tracks.append({"node_idx": torso_node, "path": "rotation", "times": times, "values": torso_quats})
    tracks.append({"node_idx": neck_node, "path": "rotation", "times": times, "values": neck_quats})
    tracks.append({"node_idx": head_node, "path": "rotation", "times": times, "values": head_quats})
    tracks.append({"node_idx": tail_node, "path": "rotation", "times": times, "values": tail_quats})

    scene.add_animation("caminar", tracks)

    glb_path = os.path.join(OUT_DIR, "camello.glb")
    png_path = os.path.join(OUT_DIR, "camello.png")
    scene.export_glb(glb_path)
    stats = scene.get_stats()
    d = stats["dims"]
    render_scene_preview(
        scene, mat_colors, png_path,
        "2. CAMELLO ORIENTAL ANIMADO (camello.glb)",
        f"Dim: {d[0]:.2f}m x {d[1]:.2f}m x {d[2]:.2f}m | Tris: {stats['total_tris']:,} | Anim: 'caminar'",
        cam_yaw_deg=48.0, cam_pitch_deg=18.0
    )
    return stats, list(mat_colors.keys()) + ["Mat_Outline_Black"], ["caminar (1.6s bucle)"]


def build_carroza_cabalgata():
    scene = GLBScene("Carroza_Cabalgata_Reyes")
    mat_colors = {
        "Mat_Carroza_Base_Azul": ("#1B2A4A", False),
        "Mat_Carroza_Telas_Rojo": ("#C0392B", False),
        "Mat_Carroza_Dorado": ("#D4A24C", False),
        "Mat_Carroza_BlancoRoto": ("#F5F0E6", False),
        "Mat_Carroza_Ruedas": ("#182032", False),
        "Mat_Carroza_Bombillas_Emissive": ("#FFF3B0", True),
        "Mat_Cesta_Mimbre": ("#C68642", False),
        "Mat_Caramelo_Rojo": ("#C0392B", False),
        "Mat_Caramelo_Azul": ("#1B2A4A", False),
        "Mat_Caramelo_Dorado": ("#D4A24C", False),
        "Mat_Caramelo_Blanco": ("#F5F0E6", False),
    }
    for name, (hx, is_em) in mat_colors.items():
        if is_em:
            scene.add_material(name, hx, roughness=0.2, emissive_hex="#FFD54F", emissive_strength=3.5)
        else:
            scene.add_material(name, hx, roughness=0.88)

    mb = MeshBuilder(outline_thickness=0.018)

    # 1. Large Parade Float Lower Platform & Skirts (W=2.3, L=3.6)
    # Main night-blue lower body
    mb.add_rounded_box(size=(2.24, 0.68, 3.44), radius=0.10, segs=1, center=(0.0, 0.52, 0.0), material="Mat_Carroza_Base_Azul")
    # Rounded royal red front prow (+Z)
    mb.add_cylinder(r_bot=1.10, r_top=1.10, height=0.68, segs=14, center=(0.0, 0.52, 1.45), material="Mat_Carroza_Telas_Rojo")
    # Gold heavy perimeter trim rails (bottom & top of skirt)
    mb.add_rounded_box(size=(2.32, 0.10, 3.52), radius=0.04, segs=1, center=(0.0, 0.22, 0.0), material="Mat_Carroza_Dorado")
    mb.add_rounded_box(size=(2.34, 0.12, 3.54), radius=0.04, segs=1, center=(0.0, 0.88, 0.0), material="Mat_Carroza_Dorado")
    mb.add_torus(major_r=1.14, minor_r=0.055, major_segs=20, minor_segs=6, arc=math.pi,
                 center=(0.0, 0.88, 1.45), rot=(0, 0, 0), material="Mat_Carroza_Dorado")

    # 4 Chunky Cartoon Parade Wheels tucked slightly under the skirts
    for side in (-1.0, 1.0):
        for z_w in (-1.05, 1.05):
            mb.add_cylinder(r_bot=0.28, r_top=0.28, height=0.18, segs=10,
                            center=(side * 1.04, 0.28, z_w), rot=(0, 0, math.pi*0.5), material="Mat_Carroza_Ruedas")
            mb.add_cylinder(r_bot=0.13, r_top=0.13, height=0.20, segs=10,
                            center=(side * 1.04, 0.28, z_w), rot=(0, 0, math.pi*0.5), material="Mat_Carroza_Dorado")

    # 2. Festive Draped Fabric Swags ("Telas") around the float sides
    for side in (-1.0, 1.0):
        for z_c in (-1.05, 0.0, 1.05):
            swag_pts = catmull_rom_chain([
                [side * 1.15, 0.84, z_c - 0.48],
                [side * 1.18, 0.56, z_c - 0.24],
                [side * 1.19, 0.46, z_c],
                [side * 1.18, 0.56, z_c + 0.24],
                [side * 1.15, 0.84, z_c + 0.48],
            ], samples_per_seg=4)
            mb.add_tube(swag_pts, radii=0.055, radial_segs=6, scale_xy=(0.65, 1.35), material="Mat_Carroza_Telas_Rojo")
            # Off-white inner swag
            swag_inner = swag_pts.copy()
            swag_inner[:, 1] += 0.11
            swag_inner[:, 0] += side * 0.01
            mb.add_tube(swag_inner, radii=0.04, radial_segs=6, scale_xy=(0.65, 1.2), material="Mat_Carroza_BlancoRoto")
            # Gold tassel drop at swag joints
            mb.add_sphere(radius=0.055, rings=6, sectors=8, scale=(0.8, 1.5, 0.8),
                          center=(side * 1.16, 0.78, z_c + 0.48), material="Mat_Carroza_Dorado")

    # 3. Upper Deck, Royal Steps & Empty Throne ("Trono Vacío")
    # Main off-white deck
    mb.add_rounded_box(size=(2.12, 0.14, 3.30), radius=0.05, segs=1, center=(0.0, 0.94, 0.0), material="Mat_Carroza_BlancoRoto")
    # Stepped dais at rear (-Z)
    mb.add_rounded_box(size=(1.68, 0.22, 1.65), radius=0.05, segs=1, center=(0.0, 1.08, -0.68), material="Mat_Carroza_BlancoRoto")
    mb.add_rounded_box(size=(1.36, 0.22, 1.25), radius=0.05, segs=1, center=(0.0, 1.28, -0.78), material="Mat_Carroza_BlancoRoto")
    # Red royal carpet runner down the steps
    mb.add_box(size=(0.68, 0.46, 1.48), center=(0.0, 1.18, -0.45), material="Mat_Carroza_Telas_Rojo")

    # Empty Royal Throne on top dais (Z = -0.82, Y base = 1.39, facing +Z)
    ty = 1.39
    tz = -0.84
    # Throne base & red velvet cushion
    mb.add_rounded_box(size=(0.86, 0.34, 0.76), radius=0.06, segs=1, center=(0.0, ty + 0.17, tz), material="Mat_Carroza_Dorado")
    mb.add_rounded_box(size=(0.74, 0.14, 0.66), radius=0.05, segs=1, center=(0.0, ty + 0.38, tz + 0.02), material="Mat_Carroza_Telas_Rojo")
    # Throne armrests
    for side in (-1.0, 1.0):
        mb.add_rounded_box(size=(0.14, 0.56, 0.74), radius=0.04, segs=1, center=(side * 0.40, ty + 0.32, tz), material="Mat_Carroza_Dorado")
        mb.add_sphere(radius=0.085, rings=8, sectors=10, center=(side * 0.40, ty + 0.62, tz + 0.32), material="Mat_Carroza_Dorado")
    # High ornate backrest with night-blue velvet panel & crown top
    mb.add_rounded_box(size=(0.88, 1.18, 0.16), radius=0.06, segs=1, center=(0.0, ty + 0.76, tz - 0.32), material="Mat_Carroza_Dorado")
    mb.add_rounded_box(size=(0.68, 0.94, 0.18), radius=0.05, segs=1, center=(0.0, ty + 0.76, tz - 0.30), material="Mat_Carroza_Base_Azul")
    # Crown finial on throne top
    mb.add_sphere(radius=0.14, rings=8, sectors=12, scale=(1.3, 0.9, 0.8), center=(0.0, ty + 1.42, tz - 0.32), material="Mat_Carroza_Dorado")

    # 4. Grand Bethlehem Star Arch & Decorative Stars ("Estrellas")
    arch_pts = catmull_rom_chain([
        [-1.02, 0.96, -1.38],
        [-0.96, 2.05, -1.38],
        [-0.52, 2.68, -1.38],
        [ 0.00, 2.86, -1.38],
        [ 0.52, 2.68, -1.38],
        [ 0.96, 2.05, -1.38],
        [ 1.02, 0.96, -1.38],
    ], samples_per_seg=5)
    mb.add_tube(arch_pts, radii=0.075, radial_segs=6, material="Mat_Carroza_Base_Azul")

    # Giant Star of Bethlehem crowning the arch
    mb.add_star_3d(outer_r=0.46, inner_r=0.20, depth=0.12, center=(0.0, 3.05, -1.36), material="Mat_Carroza_Dorado")
    # Flanking stars on arch & front prow & sides
    for sx, sy, sz, sr, ry in [
        (-0.76, 2.48, -1.35, 0.24, 0.0),
        ( 0.76, 2.48, -1.35, 0.24, 0.0),
        ( 0.00, 0.55,  2.58, 0.30, 0.0),
        (-1.17, 0.56,  0.00, 0.24, -math.pi*0.5),
        ( 1.17, 0.56,  0.00, 0.24,  math.pi*0.5),
    ]:
        mb.add_star_3d(outer_r=sr, inner_r=sr*0.44, depth=0.08, center=(sx, sy, sz), rot=(0, ry, 0), material="Mat_Carroza_Dorado")

    # 5. Lit Emissive Lightbulbs ("Bombillas encendidas")
    bulb_positions = []
    # Along left & right upper rails
    for side in (-1.0, 1.0):
        for z_b in np.linspace(-1.45, 1.45, 9):
            bulb_positions.append((side * 1.17, 0.94, float(z_b)))
    # Along front curved prow
    for ang in np.linspace(-math.pi * 0.42, math.pi * 0.42, 7):
        bulb_positions.append((1.14 * math.sin(ang), 0.94, 1.45 + 1.14 * math.cos(ang)))
    # Along the rear star arch
    for idx_p in range(1, len(arch_pts) - 1, 2):
        p = arch_pts[idx_p]
        bulb_positions.append((float(p[0]), float(p[1]), float(p[2]) + 0.08))

    for bx, by, bz in bulb_positions:
        mb.add_sphere(radius=0.045, rings=4, sectors=5, center=(bx, by, bz),
                      material="Mat_Carroza_Bombillas_Emissive", outline=False)

    # 6. Baskets Overflowing with Candies ("Cestas de caramelos")
    candy_mats = ["Mat_Caramelo_Rojo", "Mat_Caramelo_Azul", "Mat_Caramelo_Dorado", "Mat_Caramelo_Blanco"]
    basket_coords = [
        (-0.74, 1.00,  1.28),
        ( 0.74, 1.00,  1.28),
        (-0.82, 1.00,  0.22),
        ( 0.82, 1.00,  0.22),
    ]
    rng = np.random.default_rng(42)
    for bx, by, bz in basket_coords:
        # Woven basket body + thick rim
        mb.add_cylinder(r_bot=0.18, r_top=0.25, height=0.30, segs=12, center=(bx, by + 0.15, bz), material="Mat_Cesta_Mimbre")
        mb.add_torus(major_r=0.25, minor_r=0.028, major_segs=10, minor_segs=6, center=(bx, by + 0.30, bz), material="Mat_Carroza_Dorado")
        # Mound of colorful candies inside
        for c_i in range(7):
            ang = rng.uniform(0, 2 * math.pi)
            rad = rng.uniform(0.0, 0.19)
            cx = bx + rad * math.cos(ang)
            cz = bz + rad * math.sin(ang)
            cy = by + 0.29 + (0.20 - rad) * 0.45 + rng.uniform(0.0, 0.04)
            c_mat = candy_mats[c_i % len(candy_mats)]
            mb.add_sphere(radius=0.048, rings=4, sectors=5, scale=(1.2, 0.85, 0.9),
                          center=(cx, cy, cz), rot=(rng.uniform(0, 3), rng.uniform(0, 3), 0),
                          material=c_mat, outline=False)

    mesh_idx = scene.add_mesh_from_builder("Carroza_Mesh", mb)
    scene.add_node("Carroza_Cabalgata_Root", mesh_idx=mesh_idx, is_root=True)
    scene.normalize_to_ground()

    glb_path = os.path.join(OUT_DIR, "carroza_cabalgata.glb")
    png_path = os.path.join(OUT_DIR, "carroza_cabalgata.png")
    scene.export_glb(glb_path)
    stats = scene.get_stats()
    d = stats["dims"]
    render_scene_preview(
        scene, mat_colors, png_path,
        "3. CARROZA CABALGATA REYES (carroza_cabalgata.glb)",
        f"Dim: {d[0]:.2f}m x {d[1]:.2f}m x {d[2]:.2f}m | Tris: {stats['total_tris']:,} | Emissive Bulbs",
        cam_yaw_deg=34.0, cam_pitch_deg=24.0
    )
    return stats, list(mat_colors.keys()) + ["Mat_Outline_Black"], []


def build_tejado_chimenea():
    scene = GLBScene("Tejado_Chimenea_Nevado")
    mat_colors = {
        "Mat_Tejado_Tejas": ("#B84A27", False),
        "Mat_Tejado_Madera": ("#5C3A21", False),
        "Mat_Nieve": ("#F5F0E6", False),
        "Mat_Chimenea_Ladrillo": ("#C0392B", False),
        "Mat_Chimenea_Ladrillo_Oscuro": ("#962D22", False),
        "Mat_Chimenea_Hueco_Interior": ("#121622", False),
    }
    for name, (hx, _) in mat_colors.items():
        scene.add_material(name, hx, roughness=0.92)

    mb = MeshBuilder(outline_thickness=0.016)

    # Pitched Spanish Roof Section sloping down toward +Z (pitch angle ~26 deg)
    pitch = math.radians(26.0)
    roof_w = 2.50
    roof_slope_len = 2.35
    roof_center = (0.0, 0.85, 0.0)

    # Structural wooden roof deck & exposed cartoon rafters underneath
    mb.add_rounded_box(size=(roof_w, 0.14, roof_slope_len), radius=0.03, segs=1,
                       center=roof_center, rot=(pitch, 0, 0), material="Mat_Tejado_Madera")

    # Exposed timber rafters underneath so side/low angles look great
    for x_r in np.linspace(-1.08, 1.08, 5):
        mb.add_rounded_box(size=(0.12, 0.14, roof_slope_len + 0.08), radius=0.02, segs=1,
                           center=(float(x_r), 0.73, 0.03), rot=(pitch, 0, 0), material="Mat_Tejado_Madera")

    # Side gable fascia trim boards
    for side in (-1.0, 1.0):
        mb.add_rounded_box(size=(0.08, 0.22, roof_slope_len + 0.06), radius=0.02, segs=1,
                           center=(side * (roof_w * 0.5), 0.83, 0.02), rot=(pitch, 0, 0), material="Mat_Tejado_Madera")

    # Rows of Curved Spanish Terracotta Barrel Tiles ("Tejas")
    n_cols = 11
    n_rows = 7
    xs = np.linspace(-1.08, 1.08, n_cols)
    local_zs = np.linspace(-0.96, 0.96, n_rows)
    cp, sp = math.cos(pitch), math.sin(pitch)

    for r_i, lz in enumerate(local_zs):
        for c_i, lx in enumerate(xs):
            # Transform local roof coords (lx, +0.11, lz) into world
            wy = roof_center[1] + 0.11 * cp - lz * sp
            wz = roof_center[2] + 0.11 * sp + lz * cp
            mb.add_cylinder(r_bot=0.095, r_top=0.082, height=0.34, segs=10,
                            center=(float(lx), wy, wz), rot=(math.pi * 0.5 + pitch, 0, 0),
                            material="Mat_Tejado_Tejas", outline=(r_i in (0, n_rows-1) or c_i in (0, n_cols-1)))

    # Thick Cartoon Snow Blankets ("Nieve") over the roof & overhanging eaves
    # Upper snow drift blanket
    mb.add_rounded_box(size=(2.54, 0.18, 1.35), radius=0.08, segs=1,
                       center=(0.0, 1.18, -0.44), rot=(pitch, 0, 0), material="Mat_Nieve")
    # Side snow patches
    mb.add_rounded_box(size=(0.82, 0.16, 1.05), radius=0.07, segs=1,
                       center=(-0.84, 0.72, 0.52), rot=(pitch, 0, 0), material="Mat_Nieve")
    mb.add_rounded_box(size=(0.76, 0.16, 0.92), radius=0.07, segs=1,
                       center=(0.86, 0.74, 0.48), rot=(pitch, 0, 0), material="Mat_Nieve")

    # Puffy snow rolls overhanging the front +Z eave
    eave_y = roof_center[1] + 0.12 * cp - 1.12 * sp
    eave_z = roof_center[2] + 0.12 * sp + 1.12 * cp
    for x_s, rad_s in [(-0.92, 0.14), (-0.52, 0.12), (-0.12, 0.10), (0.35, 0.13), (0.82, 0.15)]:
        mb.add_sphere(radius=rad_s, rings=8, sectors=10, scale=(1.8, 0.95, 1.1),
                      center=(x_s, eave_y, eave_z), material="Mat_Nieve")

    # Brick Chimney with Hollow Interior Shaft ("sin humo, solo hueco")
    cx, cz = -0.32, -0.25
    chim_w = 0.76
    chim_d = 0.72
    wall_t = 0.15
    y_bot = 0.82
    y_top = 2.02
    chim_h = y_top - y_bot
    ym = 0.5 * (y_bot + y_top)

    # 4 Chimney walls forming a true hollow open-top shaft!
    # Front (+Z) & Back (-Z) walls
    mb.add_rounded_box(size=(chim_w, chim_h, wall_t), radius=0.03, segs=1,
                       center=(cx, ym, cz + (chim_d - wall_t)*0.5), material="Mat_Chimenea_Ladrillo")
    mb.add_rounded_box(size=(chim_w, chim_h, wall_t), radius=0.03, segs=1,
                       center=(cx, ym, cz - (chim_d - wall_t)*0.5), material="Mat_Chimenea_Ladrillo")
    # Left (-X) & Right (+X) walls
    inner_d = chim_d - 2.0 * wall_t
    mb.add_rounded_box(size=(wall_t, chim_h, inner_d + 0.04), radius=0.03, segs=1,
                       center=(cx - (chim_w - wall_t)*0.5, ym, cz), material="Mat_Chimenea_Ladrillo")
    mb.add_rounded_box(size=(wall_t, chim_h, inner_d + 0.04), radius=0.03, segs=1,
                       center=(cx + (chim_w - wall_t)*0.5, ym, cz), material="Mat_Chimenea_Ladrillo")

    # Dark hollow interior floor/liner deep inside the shaft (so looking down sees a deep dark flue)
    mb.add_box(size=(chim_w - 2*wall_t + 0.01, 0.45, inner_d + 0.01),
               center=(cx, y_bot + 0.25, cz), material="Mat_Chimenea_Hueco_Interior", outline=False)

    # Stylized protruding cartoon bricks around the chimney exterior
    brick_spots = [
        (cx - 0.22, 1.38, cz + chim_d*0.5 + 0.015, (0.22, 0.11, 0.05)),
        (cx + 0.18, 1.56, cz + chim_d*0.5 + 0.015, (0.24, 0.11, 0.05)),
        (cx - 0.12, 1.74, cz + chim_d*0.5 + 0.015, (0.20, 0.11, 0.05)),
        (cx + chim_w*0.5 + 0.015, 1.44, cz + 0.14, (0.05, 0.11, 0.22)),
        (cx + chim_w*0.5 + 0.015, 1.68, cz - 0.14, (0.05, 0.11, 0.22)),
        (cx - chim_w*0.5 - 0.015, 1.52, cz - 0.10, (0.05, 0.11, 0.22)),
    ]
    for bx, by, bz, bsz in brick_spots:
        mb.add_rounded_box(size=bsz, radius=0.015, segs=1, center=(bx, by, bz), material="Mat_Chimenea_Ladrillo_Oscuro")

    # Chimney top brick collar + Puffy Snow Rim leaving center hole completely open!
    collar_w = chim_w + 0.12
    collar_d = chim_d + 0.12
    for sx, sz, w_seg, d_seg in [
        (cx, cz + (collar_d - 0.16)*0.5, collar_w, 0.16),
        (cx, cz - (collar_d - 0.16)*0.5, collar_w, 0.16),
        (cx - (collar_w - 0.16)*0.5, cz, 0.16, collar_d - 0.28),
        (cx + (collar_w - 0.16)*0.5, cz, 0.16, collar_d - 0.28),
    ]:
        mb.add_rounded_box(size=(w_seg, 0.11, d_seg), radius=0.025, segs=1,
                           center=(sx, y_top + 0.02, sz), material="Mat_Chimenea_Ladrillo_Oscuro")
        mb.add_rounded_box(size=(w_seg + 0.04, 0.09, d_seg + 0.04), radius=0.035, segs=1,
                           center=(sx, y_top + 0.10, sz), material="Mat_Nieve")

    mesh_idx = scene.add_mesh_from_builder("Tejado_Chimenea_Mesh", mb)
    scene.add_node("Tejado_Chimenea_Root", mesh_idx=mesh_idx, is_root=True)
    scene.normalize_to_ground()

    glb_path = os.path.join(OUT_DIR, "tejado_chimenea.glb")
    png_path = os.path.join(OUT_DIR, "tejado_chimenea.png")
    scene.export_glb(glb_path)
    stats = scene.get_stats()
    d = stats["dims"]
    render_scene_preview(
        scene, mat_colors, png_path,
        "4. TEJADO CON CHIMENEA (tejado_chimenea.glb)",
        f"Dim: {d[0]:.2f}m x {d[1]:.2f}m x {d[2]:.2f}m | Tris: {stats['total_tris']:,} | Hueco sin humo",
        cam_yaw_deg=35.0, cam_pitch_deg=28.0
    )
    return stats, list(mat_colors.keys()) + ["Mat_Outline_Black"], []


def build_balcon_espanol():
    scene = GLBScene("Balcon_Espanol_Reyes")
    mat_colors = {
        "Mat_Balcon_Muro_Blanco": ("#F5F0E6", False),
        "Mat_Balcon_Suelo": ("#C8B59E", False),
        "Mat_Balcon_Forja": ("#1B2A4A", False),
        "Mat_Balcon_Dorado": ("#D4A24C", False),
        "Mat_Maceta_Terracota": ("#C0392B", False),
        "Mat_Planta_Verde": ("#2E7D5B", False),
        "Mat_Zapato_1_Azul": ("#1B2A4A", False),
        "Mat_Zapato_2_Rojo": ("#C0392B", False),
        "Mat_Zapato_3_Dorado": ("#D4A24C", False),
        "Mat_Zapato_Suela_Blanca": ("#F5F0E6", False),
    }
    for name, (hx, _) in mat_colors.items():
        scene.add_material(name, hx, roughness=0.90)

    mb = MeshBuilder(outline_thickness=0.014)

    # 1. Spanish Balcony Slab, Molded Edge, Corbels & Facade Backdrop
    balc_w = 2.30
    balc_d = 1.18
    slab_h = 0.22
    floor_y = 0.34

    # Main floor slab (Y from 0.12 to 0.34)
    mb.add_rounded_box(size=(balc_w, slab_h, balc_d), radius=0.03, segs=1,
                       center=(0.0, floor_y - slab_h*0.5, 0.08), material="Mat_Balcon_Muro_Blanco")
    # Tiled floor top surface
    mb.add_box(size=(balc_w - 0.10, 0.03, balc_d - 0.08),
               center=(0.0, floor_y + 0.01, 0.08), material="Mat_Balcon_Suelo", outline=False)

    # Two decorative sculpted brackets / corbels under the slab
    for x_c in (-0.76, 0.76):
        mb.add_rounded_box(size=(0.18, 0.16, 0.78), radius=0.04, segs=1,
                           center=(x_c, 0.08, 0.02), material="Mat_Balcon_Muro_Blanco")

    # Spanish Apartment Facade Wall & French Balcony Door behind (-Z)
    wall_z = -0.52
    mb.add_rounded_box(size=(balc_w + 0.16, 1.72, 0.16), radius=0.03, segs=1,
                       center=(0.0, 0.86, wall_z), material="Mat_Balcon_Muro_Blanco")
    # Golden stucco door frame molding
    mb.add_rounded_box(size=(1.18, 1.46, 0.08), radius=0.02, segs=1,
                       center=(0.0, floor_y + 0.72, wall_z + 0.08), material="Mat_Balcon_Dorado")
    # Night-blue shuttered Spanish balcony doors
    for side in (-1.0, 1.0):
        mb.add_rounded_box(size=(0.48, 1.34, 0.06), radius=0.02, segs=1,
                           center=(side * 0.26, floor_y + 0.68, wall_z + 0.10), material="Mat_Balcon_Forja")
        # Gold door handle
        mb.add_sphere(radius=0.026, rings=6, sectors=8,
                      center=(side * 0.06, floor_y + 0.64, wall_z + 0.14), material="Mat_Balcon_Dorado")

    # 2. Wrought-Iron Railing ("Barandilla de forja")
    rail_h = 0.88
    front_z = 0.60
    left_x = -1.06
    right_x = 1.06
    y_rail_bot = floor_y + 0.08
    y_rail_top = floor_y + rail_h

    # Corner & front vertical iron posts with gold finials
    for px, pz in [(left_x, front_z), (right_x, front_z), (left_x, -0.42), (right_x, -0.42)]:
        mb.add_cylinder(r_bot=0.028, r_top=0.028, height=rail_h + 0.04, segs=10,
                        center=(px, floor_y + rail_h*0.5 + 0.02, pz), material="Mat_Balcon_Forja")
        mb.add_sphere(radius=0.046, rings=7, sectors=10,
                      center=(px, y_rail_top + 0.06, pz), material="Mat_Balcon_Dorado")

    # Top handrail & bottom bar (front + left + right)
    for y_bar, rad_b in [(y_rail_top, 0.026), (y_rail_top - 0.14, 0.018), (y_rail_bot, 0.020)]:
        # Front bar
        mb.add_cylinder(r_bot=rad_b, r_top=rad_b, height=right_x - left_x, segs=10,
                        center=(0.0, y_bar, front_z), rot=(0, 0, math.pi*0.5), material="Mat_Balcon_Forja")
        # Left & right side bars
        for sx in (left_x, right_x):
            mb.add_cylinder(r_bot=rad_b, r_top=rad_b, height=front_z - (-0.42), segs=10,
                            center=(sx, y_bar, 0.09), rot=(math.pi*0.5, 0, 0), material="Mat_Balcon_Forja")

    # Vertical balusters along front & sides
    for bx in np.linspace(left_x + 0.16, right_x - 0.16, 11):
        mb.add_cylinder(r_bot=0.014, r_top=0.014, height=rail_h - 0.08, segs=6,
                        center=(float(bx), floor_y + rail_h*0.5 + 0.04, front_z), material="Mat_Balcon_Forja")
    for sx in (left_x, right_x):
        for bz in np.linspace(-0.26, front_z - 0.16, 5):
            mb.add_cylinder(r_bot=0.014, r_top=0.014, height=rail_h - 0.08, segs=6,
                            center=(sx, floor_y + rail_h*0.5 + 0.04, float(bz)), material="Mat_Balcon_Forja")

    # Ornamental wrought-iron rings/scrolls in top frieze & center medallion
    for rx in np.linspace(left_x + 0.24, right_x - 0.24, 8):
        mb.add_torus(major_r=0.052, minor_r=0.012, major_segs=12, minor_segs=6,
                     center=(float(rx), y_rail_top - 0.07, front_z), rot=(math.pi*0.5, 0, 0), material="Mat_Balcon_Forja")
    # Decorative central gold & iron scroll rings
    mb.add_torus(major_r=0.14, minor_r=0.016, major_segs=16, minor_segs=6,
                 center=(0.0, floor_y + 0.44, front_z), rot=(math.pi*0.5, 0, 0), material="Mat_Balcon_Dorado")

    # 3. Terracotta Flowerpot ("Maceta") in front-right corner
    px, pz = 0.76, 0.30
    mb.add_cylinder(r_bot=0.14, r_top=0.20, height=0.28, segs=10,
                    center=(px, floor_y + 0.16, pz), material="Mat_Maceta_Terracota")
    mb.add_torus(major_r=0.20, minor_r=0.026, major_segs=16, minor_segs=6,
                 center=(px, floor_y + 0.30, pz), material="Mat_Maceta_Terracota")
    # Lush cartoon green plant bush inside pot
    for dx, dy, dz, r_leaf in [
        (0.0, 0.42, 0.0, 0.17),
        (-0.09, 0.36, 0.06, 0.12),
        (0.09, 0.37, -0.05, 0.12),
        (0.02, 0.35, -0.09, 0.11),
    ]:
        mb.add_sphere(radius=r_leaf, rings=8, sectors=10,
                      center=(px + dx, floor_y + dy, pz + dz), material="Mat_Planta_Verde")

    # 4. Three Pairs of Shoes on the Balcony Floor for the Three Kings ("Tres pares de zapatos")
    def add_cartoon_shoe(x, z, scale_s, yaw, upper_mat):
        # White rubber sole
        mb.add_rounded_box(size=(0.12 * scale_s, 0.032 * scale_s, 0.27 * scale_s), radius=0.014 * scale_s, segs=1,
                           center=(x, floor_y + 0.025 + 0.016 * scale_s, z), rot=(0, yaw, 0),
                           material="Mat_Zapato_Suela_Blanca")
        # Rounded shoe upper + toe box
        mb.add_rounded_box(size=(0.11 * scale_s, 0.075 * scale_s, 0.24 * scale_s), radius=0.032 * scale_s, segs=1,
                           center=(x, floor_y + 0.025 + 0.055 * scale_s, z + 0.01 * scale_s), rot=(0, yaw, 0),
                           material=upper_mat)
        # Puffy toe cap
        mb.add_sphere(radius=0.056 * scale_s, rings=7, sectors=10, scale=(1.0, 0.72, 1.25),
                      center=(x + math.sin(yaw)*0.07*scale_s, floor_y + 0.025 + 0.048*scale_s, z + math.cos(yaw)*0.07*scale_s),
                      rot=(0, yaw, 0), material=upper_mat)
        # White laces / strap detail
        mb.add_rounded_box(size=(0.08 * scale_s, 0.018 * scale_s, 0.07 * scale_s), radius=0.006 * scale_s, segs=1,
                           center=(x + math.sin(yaw)*0.02*scale_s, floor_y + 0.025 + 0.092*scale_s, z + math.cos(yaw)*0.02*scale_s),
                           rot=(0.25, yaw, 0), material="Mat_Zapato_Suela_Blanca", outline=False)

    # Pair 1: Adult Blue (left)
    add_cartoon_shoe(-0.68, 0.26, 1.05,  0.06, "Mat_Zapato_1_Azul")
    add_cartoon_shoe(-0.52, 0.28, 1.05, -0.04, "Mat_Zapato_1_Azul")

    # Pair 2: Adult Red (center)
    add_cartoon_shoe(-0.18, 0.28, 0.98,  0.03, "Mat_Zapato_2_Rojo")
    add_cartoon_shoe(-0.03, 0.26, 0.98, -0.05, "Mat_Zapato_2_Rojo")

    # Pair 3: Child Gold (right, next to flowerpot)
    add_cartoon_shoe(0.28, 0.30, 0.76,  0.08, "Mat_Zapato_3_Dorado")
    add_cartoon_shoe(0.41, 0.29, 0.76, -0.06, "Mat_Zapato_3_Dorado")

    mesh_idx = scene.add_mesh_from_builder("Balcon_Espanol_Mesh", mb)
    scene.add_node("Balcon_Espanol_Root", mesh_idx=mesh_idx, is_root=True)
    scene.normalize_to_ground()

    glb_path = os.path.join(OUT_DIR, "balcon_espanol.glb")
    png_path = os.path.join(OUT_DIR, "balcon_espanol.png")
    scene.export_glb(glb_path)
    stats = scene.get_stats()
    d = stats["dims"]
    render_scene_preview(
        scene, mat_colors, png_path,
        "5. BALCON ESPANOL CON ZAPATOS (balcon_espanol.glb)",
        f"Dim: {d[0]:.2f}m x {d[1]:.2f}m x {d[2]:.2f}m | Tris: {stats['total_tris']:,} | 3 Pares Zapatos",
        cam_yaw_deg=32.0, cam_pitch_deg=26.0
    )
    return stats, list(mat_colors.keys()) + ["Mat_Outline_Black"], []


if __name__ == "__main__":
    results = {}
    results["trineo_papanoel.glb"] = build_trineo_papanoel()
    results["camello.glb"] = build_camello()
    results["carroza_cabalgata.glb"] = build_carroza_cabalgata()
    results["tejado_chimenea.glb"] = build_tejado_chimenea()
    results["balcon_espanol.glb"] = build_balcon_espanol()

    for fname, (stats, mats, anims) in results.items():
        d = stats["dims"]
        print(f"{fname:24s} | Dim(X,Y,Z): {d[0]:.2f} x {d[1]:.2f} x {d[2]:.2f} m | MainTris: {stats['main_tris']} | OutTris: {stats['outline_tris']} | Total: {stats['total_tris']} | Anims: {anims}")
