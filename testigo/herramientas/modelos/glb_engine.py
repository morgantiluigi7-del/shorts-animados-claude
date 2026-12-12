import os
import json
import struct
import math
import numpy as np
from PIL import Image, ImageDraw

def hex_to_linear_rgba(hex_str, alpha=1.0):
    hex_str = hex_str.lstrip('#')
    r = int(hex_str[0:2], 16) / 255.0
    g = int(hex_str[2:4], 16) / 255.0
    b = int(hex_str[4:6], 16) / 255.0
    def srgb_to_lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return [round(srgb_to_lin(r), 6), round(srgb_to_lin(g), 6), round(srgb_to_lin(b), 6), alpha]

def hex_to_srgb_rgb(hex_str):
    hex_str = hex_str.lstrip('#')
    return np.array([
        int(hex_str[0:2], 16) / 255.0,
        int(hex_str[2:4], 16) / 255.0,
        int(hex_str[4:6], 16) / 255.0
    ], dtype=np.float32)

def euler_to_mat3(rx, ry, rz):
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]], dtype=np.float32)
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]], dtype=np.float32)
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]], dtype=np.float32)
    return Rz @ Ry @ Rx

def euler_to_quat(rx, ry, rz):
    cx, sx = math.cos(rx * 0.5), math.sin(rx * 0.5)
    cy, sy = math.cos(ry * 0.5), math.sin(ry * 0.5)
    cz, sz = math.cos(rz * 0.5), math.sin(rz * 0.5)
    w = cx * cy * cz + sx * sy * sz
    x = sx * cy * cz - cx * sy * sz
    y = cx * sy * cz + sx * cy * sz
    z = cx * cy * sz - sx * sy * cz
    n = math.sqrt(x*x + y*y + z*z + w*w)
    return [round(x/n, 6), round(y/n, 6), round(z/n, 6), round(w/n, 6)]

def catmull_rom_chain(points, samples_per_seg=8, closed=False):
    pts = np.asarray(points, dtype=np.float32)
    n = len(pts)
    if n < 2:
        return pts
    result = []
    num_segs = n if closed else n - 1
    for i in range(num_segs):
        p0 = pts[(i - 1) % n] if closed else pts[max(0, i - 1)]
        p1 = pts[i % n]
        p2 = pts[(i + 1) % n]
        p3 = pts[(i + 2) % n] if closed else pts[min(n - 1, i + 2)]
        steps = samples_per_seg if (i < num_segs - 1 or closed) else samples_per_seg + 1
        for s in range(steps):
            t = s / float(samples_per_seg)
            t2 = t * t
            t3 = t2 * t
            val = 0.5 * (
                (2.0 * p1)
                + (-p0 + p2) * t
                + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
                + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
            )
            result.append(val)
    return np.array(result, dtype=np.float32)

class MeshBuilder:
    def __init__(self, outline_thickness=0.016):
        self.parts = {}  # material_name -> list of (verts, normals, indices, use_outline)
        self.outline_thickness = outline_thickness

    def _add_raw(self, verts, normals, indices, material, outline=True):
        verts = np.asarray(verts, dtype=np.float32)
        normals = np.asarray(normals, dtype=np.float32)
        indices = np.asarray(indices, dtype=np.uint32)
        if material not in self.parts:
            self.parts[material] = []
        self.parts[material].append((verts, normals, indices, outline))

    def _transform(self, verts, normals, center=(0,0,0), rot=(0,0,0)):
        R = euler_to_mat3(*rot)
        v_out = (verts @ R.T) + np.asarray(center, dtype=np.float32)
        n_out = normals @ R.T
        norms = np.linalg.norm(n_out, axis=1, keepdims=True)
        norms = np.maximum(norms, 1e-8)
        n_out = n_out / norms
        return v_out, n_out

    def add_sphere(self, radius=0.5, rings=10, sectors=16, scale=(1,1,1), center=(0,0,0), rot=(0,0,0), material="default", outline=True):
        verts = []
        normals = []
        indices = []
        sx, sy, sz = scale
        for r in range(rings + 1):
            phi = math.pi * r / rings
            y = math.cos(phi)
            sin_phi = math.sin(phi)
            for s in range(sectors + 1):
                theta = 2.0 * math.pi * s / sectors
                x = sin_phi * math.sin(theta)
                z = sin_phi * math.cos(theta)
                px, py, pz = x * radius * sx, y * radius * sy, z * radius * sz
                nx, ny, nz = x / max(sx, 1e-4), y / max(sy, 1e-4), z / max(sz, 1e-4)
                verts.append([px, py, pz])
                normals.append([nx, ny, nz])
        stride = sectors + 1
        for r in range(rings):
            for s in range(sectors):
                i0 = r * stride + s
                i1 = i0 + 1
                i2 = (r + 1) * stride + s
                i3 = i2 + 1
                if r > 0:
                    indices.extend([i0, i2, i1])
                if r < rings - 1:
                    indices.extend([i1, i2, i3])
        v, n = self._transform(np.array(verts, dtype=np.float32), np.array(normals, dtype=np.float32), center, rot)
        self._add_raw(v, n, indices, material, outline)

    def add_rounded_box(self, size=(1,1,1), radius=0.1, segs=2, center=(0,0,0), rot=(0,0,0), material="default", outline=True):
        sx, sy, sz = size
        r = min(radius, sx * 0.45, sy * 0.45, sz * 0.45)
        outer_ext = np.array([sx * 0.5, sy * 0.5, sz * 0.5], dtype=np.float32)
        inner_ext = np.maximum(outer_ext - r, 0.0)
        # Non-uniform grid concentrated near the rounded bevels
        if segs <= 1:
            grid = np.array([-1.0, -0.55, 0.55, 1.0], dtype=np.float32)
        else:
            grid = np.array([-1.0, -0.78, -0.45, 0.45, 0.78, 1.0], dtype=np.float32)
        n = len(grid)
        verts = []
        normals = []
        indices = []

        faces = [
            (np.array([1,0,0], dtype=np.float32), np.array([0,0,-1], dtype=np.float32), np.array([0,1,0], dtype=np.float32)),
            (np.array([-1,0,0], dtype=np.float32), np.array([0,0,1], dtype=np.float32), np.array([0,1,0], dtype=np.float32)),
            (np.array([0,1,0], dtype=np.float32), np.array([1,0,0], dtype=np.float32), np.array([0,0,-1], dtype=np.float32)),
            (np.array([0,-1,0], dtype=np.float32), np.array([1,0,0], dtype=np.float32), np.array([0,0,1], dtype=np.float32)),
            (np.array([0,0,1], dtype=np.float32), np.array([1,0,0], dtype=np.float32), np.array([0,1,0], dtype=np.float32)),
            (np.array([0,0,-1], dtype=np.float32), np.array([-1,0,0], dtype=np.float32), np.array([0,1,0], dtype=np.float32)),
        ]

        for normal_dir, u_dir, v_dir in faces:
            base_idx = len(verts)
            for iv in range(n):
                for iu in range(n):
                    p_unit = normal_dir + grid[iu] * u_dir + grid[iv] * v_dir
                    p_box = p_unit * outer_ext
                    closest = np.clip(p_box, -inner_ext, inner_ext)
                    delta = p_box - closest
                    d_len = float(np.linalg.norm(delta))
                    if d_len > 1e-6:
                        n_vec = delta / d_len
                        pos = closest + n_vec * r
                    else:
                        n_vec = normal_dir
                        pos = p_box
                    verts.append(pos)
                    normals.append(n_vec)
            for iv in range(n - 1):
                for iu in range(n - 1):
                    i0 = base_idx + iv * n + iu
                    i1 = i0 + 1
                    i2 = i0 + n
                    i3 = i2 + 1
                    indices.extend([i0, i1, i3, i0, i3, i2])

        v, n_arr = self._transform(np.array(verts, dtype=np.float32), np.array(normals, dtype=np.float32), center, rot)
        self._add_raw(v, n_arr, indices, material, outline)

    def add_box(self, size=(1,1,1), center=(0,0,0), rot=(0,0,0), material="default", outline=True):
        hx, hy, hz = size[0]*0.5, size[1]*0.5, size[2]*0.5
        verts = []
        normals = []
        indices = []
        quads = [
            ([hx,-hy,hz], [hx,-hy,-hz], [hx,hy,-hz], [hx,hy,hz], [1,0,0]),
            ([-hx,-hy,-hz], [-hx,-hy,hz], [-hx,hy,hz], [-hx,hy,-hz], [-1,0,0]),
            ([-hx,hy,hz], [hx,hy,hz], [hx,hy,-hz], [-hx,hy,-hz], [0,1,0]),
            ([-hx,-hy,-hz], [hx,-hy,-hz], [hx,-hy,hz], [-hx,-hy,hz], [0,-1,0]),
            ([-hx,-hy,hz], [hx,-hy,hz], [hx,hy,hz], [-hx,hy,hz], [0,0,1]),
            ([hx,-hy,-hz], [-hx,-hy,-hz], [-hx,hy,-hz], [hx,hy,-hz], [0,0,-1]),
        ]
        for p0, p1, p2, p3, n in quads:
            b = len(verts)
            verts.extend([p0, p1, p2, p3])
            normals.extend([n, n, n, n])
            indices.extend([b, b+1, b+2, b, b+2, b+3])
        v, n_arr = self._transform(np.array(verts, dtype=np.float32), np.array(normals, dtype=np.float32), center, rot)
        self._add_raw(v, n_arr, indices, material, outline)

    def add_cylinder(self, r_bot=0.5, r_top=0.5, height=1.0, segs=14, center=(0,0,0), rot=(0,0,0), cap_bot=True, cap_top=True, material="default", outline=True):
        hy = height * 0.5
        verts = []
        normals = []
        indices = []
        slope = (r_bot - r_top) / max(height, 1e-5)
        for s in range(segs + 1):
            theta = 2.0 * math.pi * s / segs
            sin_t, cos_t = math.sin(theta), math.cos(theta)
            nx, ny, nz = sin_t, slope, cos_t
            ln = math.sqrt(nx*nx + ny*ny + nz*nz)
            nx, ny, nz = nx/ln, ny/ln, nz/ln
            verts.append([sin_t * r_bot, -hy, cos_t * r_bot])
            normals.append([nx, ny, nz])
            verts.append([sin_t * r_top, hy, cos_t * r_top])
            normals.append([nx, ny, nz])
        for s in range(segs):
            i0 = s * 2
            i1 = i0 + 1
            i2 = i0 + 2
            i3 = i0 + 3
            indices.extend([i0, i2, i1, i1, i2, i3])

        if cap_top and r_top > 1e-5:
            c_idx = len(verts)
            verts.append([0.0, hy, 0.0])
            normals.append([0.0, 1.0, 0.0])
            for s in range(segs + 1):
                theta = 2.0 * math.pi * s / segs
                verts.append([math.sin(theta) * r_top, hy, math.cos(theta) * r_top])
                normals.append([0.0, 1.0, 0.0])
            for s in range(segs):
                indices.extend([c_idx, c_idx + 1 + s, c_idx + 2 + s])

        if cap_bot and r_bot > 1e-5:
            c_idx = len(verts)
            verts.append([0.0, -hy, 0.0])
            normals.append([0.0, -1.0, 0.0])
            for s in range(segs + 1):
                theta = 2.0 * math.pi * s / segs
                verts.append([math.sin(theta) * r_bot, -hy, math.cos(theta) * r_bot])
                normals.append([0.0, -1.0, 0.0])
            for s in range(segs):
                indices.extend([c_idx, c_idx + 2 + s, c_idx + 1 + s])

        v, n_arr = self._transform(np.array(verts, dtype=np.float32), np.array(normals, dtype=np.float32), center, rot)
        self._add_raw(v, n_arr, indices, material, outline)

    def add_capsule(self, radius=0.2, height=1.0, segs=12, cap_rings=3, center=(0,0,0), rot=(0,0,0), material="default", outline=True):
        cyl_h = max(0.0, height - 2.0 * radius)
        hy = cyl_h * 0.5
        verts = []
        normals = []
        indices = []
        for r in range(cap_rings + 1):
            phi = (math.pi * 0.5) * r / cap_rings
            y = math.cos(phi)
            sp = math.sin(phi)
            for s in range(segs + 1):
                th = 2.0 * math.pi * s / segs
                x, z = sp * math.sin(th), sp * math.cos(th)
                verts.append([x * radius, hy + y * radius, z * radius])
                normals.append([x, y, z])
        for r in range(cap_rings + 1):
            phi = (math.pi * 0.5) + (math.pi * 0.5) * r / cap_rings
            y = math.cos(phi)
            sp = math.sin(phi)
            for s in range(segs + 1):
                th = 2.0 * math.pi * s / segs
                x, z = sp * math.sin(th), sp * math.cos(th)
                verts.append([x * radius, -hy + y * radius, z * radius])
                normals.append([x, y, z])
        total_rings = (cap_rings + 1) * 2
        stride = segs + 1
        for r in range(total_rings - 1):
            for s in range(segs):
                i0 = r * stride + s
                i1 = i0 + 1
                i2 = (r + 1) * stride + s
                i3 = i2 + 1
                if r > 0:
                    indices.extend([i0, i2, i1])
                if r < total_rings - 2:
                    indices.extend([i1, i2, i3])
        v, n_arr = self._transform(np.array(verts, dtype=np.float32), np.array(normals, dtype=np.float32), center, rot)
        self._add_raw(v, n_arr, indices, material, outline)

    def add_torus(self, major_r=0.5, minor_r=0.1, major_segs=18, minor_segs=8, arc=2*math.pi, center=(0,0,0), rot=(0,0,0), material="default", outline=True):
        verts = []
        normals = []
        indices = []
        for i in range(major_segs + 1):
            u = arc * i / major_segs
            cu, su = math.cos(u), math.sin(u)
            for j in range(minor_segs + 1):
                v = 2.0 * math.pi * j / minor_segs
                cv, sv = math.cos(v), math.sin(v)
                r = major_r + minor_r * cv
                px = r * cu
                py = minor_r * sv
                pz = r * su
                nx = cv * cu
                ny = sv
                nz = cv * su
                verts.append([px, py, pz])
                normals.append([nx, ny, nz])
        stride = minor_segs + 1
        for i in range(major_segs):
            for j in range(minor_segs):
                i0 = i * stride + j
                i1 = i0 + 1
                i2 = (i + 1) * stride + j
                i3 = i2 + 1
                indices.extend([i0, i1, i3, i0, i3, i2])
        v, n_arr = self._transform(np.array(verts, dtype=np.float32), np.array(normals, dtype=np.float32), center, rot)
        self._add_raw(v, n_arr, indices, material, outline)

    def add_tube(self, points, radii, radial_segs=10, closed=False, cap_ends=True, scale_xy=(1.0, 1.0), material="default", outline=True):
        pts = np.asarray(points, dtype=np.float32)
        n_pts = len(pts)
        if np.isscalar(radii):
            r_arr = np.full(n_pts, float(radii), dtype=np.float32)
        else:
            r_arr = np.asarray(radii, dtype=np.float32)

        tangents = np.zeros_like(pts)
        for i in range(n_pts):
            if closed:
                t = pts[(i + 1) % n_pts] - pts[(i - 1) % n_pts]
            else:
                if i == 0:
                    t = pts[1] - pts[0]
                elif i == n_pts - 1:
                    t = pts[-1] - pts[-2]
                else:
                    t = pts[i + 1] - pts[i - 1]
            ln = np.linalg.norm(t)
            tangents[i] = t / max(ln, 1e-6)

        normals_frame = np.zeros_like(pts)
        binormals_frame = np.zeros_like(pts)
        up = np.array([0.0, 1.0, 0.0], dtype=np.float32)
        if abs(np.dot(tangents[0], up)) > 0.92:
            up = np.array([1.0, 0.0, 0.0], dtype=np.float32)
        b0 = np.cross(tangents[0], up)
        b0 /= np.linalg.norm(b0)
        n0 = np.cross(b0, tangents[0])
        normals_frame[0] = n0
        binormals_frame[0] = b0

        for i in range(1, n_pts):
            t_prev = tangents[i - 1]
            t_curr = tangents[i]
            axis = np.cross(t_prev, t_curr)
            ax_len = np.linalg.norm(axis)
            if ax_len > 1e-6:
                axis /= ax_len
                cos_a = np.clip(np.dot(t_prev, t_curr), -1.0, 1.0)
                angle = math.acos(cos_a)
                nf = normals_frame[i - 1]
                normals_frame[i] = (nf * math.cos(angle)
                                    + np.cross(axis, nf) * math.sin(angle)
                                    + axis * np.dot(axis, nf) * (1.0 - math.cos(angle)))
            else:
                normals_frame[i] = normals_frame[i - 1]
            normals_frame[i] /= np.linalg.norm(normals_frame[i])
            binormals_frame[i] = np.cross(tangents[i], normals_frame[i])

        verts = []
        v_norms = []
        indices = []
        sx, sy = scale_xy
        for i in range(n_pts):
            p = pts[i]
            nf = normals_frame[i]
            bf = binormals_frame[i]
            rad = r_arr[i]
            for s in range(radial_segs + 1):
                th = 2.0 * math.pi * s / radial_segs
                ct, st = math.cos(th), math.sin(th)
                dir_v = (nf * ct * sx + bf * st * sy)
                pos = p + dir_v * rad
                n_dir = (nf * ct / max(sx, 1e-4) + bf * st / max(sy, 1e-4))
                n_dir /= max(np.linalg.norm(n_dir), 1e-6)
                verts.append(pos)
                v_norms.append(n_dir)

        stride = radial_segs + 1
        ring_count = n_pts if closed else n_pts - 1
        for i in range(ring_count):
            i_next = (i + 1) % n_pts
            for s in range(radial_segs):
                a0 = i * stride + s
                a1 = a0 + 1
                b0 = i_next * stride + s
                b1 = b0 + 1
                indices.extend([a0, a1, b0, a1, b1, b0])

        if cap_ends and not closed:
            c_start = len(verts)
            verts.append(pts[0])
            v_norms.append(-tangents[0])
            for s in range(radial_segs + 1):
                th = 2.0 * math.pi * s / radial_segs
                dir_v = (normals_frame[0] * math.cos(th) * sx + binormals_frame[0] * math.sin(th) * sy)
                verts.append(pts[0] + dir_v * r_arr[0])
                v_norms.append(-tangents[0])
            for s in range(radial_segs):
                indices.extend([c_start, c_start + 2 + s, c_start + 1 + s])

            c_end = len(verts)
            verts.append(pts[-1])
            v_norms.append(tangents[-1])
            for s in range(radial_segs + 1):
                th = 2.0 * math.pi * s / radial_segs
                dir_v = (normals_frame[-1] * math.cos(th) * sx + binormals_frame[-1] * math.sin(th) * sy)
                verts.append(pts[-1] + dir_v * r_arr[-1])
                v_norms.append(tangents[-1])
            for s in range(radial_segs):
                indices.extend([c_end, c_end + 1 + s, c_end + 2 + s])

        self._add_raw(verts, v_norms, indices, material, outline)

    def add_star_3d(self, outer_r=0.4, inner_r=0.18, depth=0.1, points=5, center=(0,0,0), rot=(0,0,0), material="default", outline=True):
        verts = []
        normals = []
        indices = []
        hz = depth * 0.5
        ring_xy = []
        for i in range(points * 2):
            ang = math.pi * 0.5 + math.pi * i / points
            r = outer_r if i % 2 == 0 else inner_r
            ring_xy.append((r * math.cos(ang), r * math.sin(ang)))

        n_ring = len(ring_xy)
        for i in range(n_ring):
            x0, y0 = ring_xy[i]
            x1, y1 = ring_xy[(i + 1) % n_ring]
            dx, dy = x1 - x0, y1 - y0
            ln = math.hypot(dx, dy)
            nx, ny = dy / ln, -dx / ln
            b = len(verts)
            verts.extend([[x0, y0, -hz], [x1, y1, -hz], [x1, y1, hz], [x0, y0, hz]])
            normals.extend([[nx, ny, 0], [nx, ny, 0], [nx, ny, 0], [nx, ny, 0]])
            indices.extend([b, b+1, b+2, b, b+2, b+3])

        apex_f = [0.0, 0.0, hz + depth * 0.35]
        for i in range(n_ring):
            x0, y0 = ring_xy[i]
            x1, y1 = ring_xy[(i + 1) % n_ring]
            p0 = np.array([x0, y0, hz], dtype=np.float32)
            p1 = np.array([x1, y1, hz], dtype=np.float32)
            pa = np.array(apex_f, dtype=np.float32)
            fn = np.cross(p1 - p0, pa - p0)
            fn /= max(np.linalg.norm(fn), 1e-6)
            b = len(verts)
            verts.extend([p0, p1, pa])
            normals.extend([fn, fn, fn])
            indices.extend([b, b+1, b+2])

        apex_b = [0.0, 0.0, -hz - depth * 0.35]
        for i in range(n_ring):
            x0, y0 = ring_xy[i]
            x1, y1 = ring_xy[(i + 1) % n_ring]
            p0 = np.array([x0, y0, -hz], dtype=np.float32)
            p1 = np.array([x1, y1, -hz], dtype=np.float32)
            pa = np.array(apex_b, dtype=np.float32)
            fn = np.cross(pa - p0, p1 - p0)
            fn /= max(np.linalg.norm(fn), 1e-6)
            b = len(verts)
            verts.extend([p0, pa, p1])
            normals.extend([fn, fn, fn])
            indices.extend([b, b+1, b+2])

        v, n_arr = self._transform(np.array(verts, dtype=np.float32), np.array(normals, dtype=np.float32), center, rot)
        self._add_raw(v, n_arr, indices, material, outline)

    def build_primitives(self):
        out = {}
        outline_verts_list = []
        outline_norms_list = []
        outline_idx_list = []
        outline_v_offset = 0

        for mat, part_list in self.parts.items():
            m_verts = []
            m_norms = []
            m_idx = []
            v_off = 0
            for v, n, idx, use_outline in part_list:
                m_verts.append(v)
                m_norms.append(n)
                m_idx.append(idx + v_off)
                v_off += len(v)

                if use_outline and self.outline_thickness > 0:
                    keys = np.round(v, 5)
                    _, inv = np.unique(keys, axis=0, return_inverse=True)
                    smooth_n = np.zeros_like(n)
                    np.add.at(smooth_n, inv, n)
                    lens = np.linalg.norm(smooth_n, axis=1, keepdims=True)
                    lens = np.maximum(lens, 1e-6)
                    smooth_n /= lens

                    ov = v + smooth_n * self.outline_thickness
                    on = -smooth_n
                    oidx = idx.reshape(-1, 3)[:, [0, 2, 1]].reshape(-1) + outline_v_offset
                    outline_verts_list.append(ov)
                    outline_norms_list.append(on)
                    outline_idx_list.append(oidx)
                    outline_v_offset += len(ov)

            out[mat] = (
                np.vstack(m_verts).astype(np.float32),
                np.vstack(m_norms).astype(np.float32),
                np.concatenate(m_idx).astype(np.uint32),
            )

        if outline_verts_list:
            out["Mat_Outline_Black"] = (
                np.vstack(outline_verts_list).astype(np.float32),
                np.vstack(outline_norms_list).astype(np.float32),
                np.concatenate(outline_idx_list).astype(np.uint32),
            )
        return out


class GLBScene:
    def __init__(self, scene_name="Scene"):
        self.scene_name = scene_name
        self.materials = {}
        self.meshes = []
        self.nodes = []
        self.root_nodes = []
        self.animations = []
        self.add_material("Mat_Outline_Black", "#0B0B10", unlit=True)

    def add_material(self, name, hex_color, roughness=0.92, metallic=0.0, emissive_hex=None, emissive_strength=1.0, unlit=False, double_sided=False):
        mat = {
            "name": name,
            "pbrMetallicRoughness": {
                "baseColorFactor": hex_to_linear_rgba(hex_color, 1.0),
                "metallicFactor": float(metallic),
                "roughnessFactor": float(roughness),
            },
            "doubleSided": bool(double_sided),
        }
        if emissive_hex is not None:
            rgb = hex_to_linear_rgba(emissive_hex)[:3]
            mat["emissiveFactor"] = rgb
            if emissive_strength > 1.0:
                mat["extensions"] = {
                    "KHR_materials_emissive_strength": {
                        "emissiveStrength": float(emissive_strength)
                    }
                }
        if unlit:
            mat.setdefault("extensions", {})["KHR_materials_unlit"] = {}
        self.materials[name] = mat

    def add_mesh_from_builder(self, mesh_name, builder):
        prims = builder.build_primitives()
        mesh_idx = len(self.meshes)
        self.meshes.append({
            "name": mesh_name,
            "primitives": prims
        })
        return mesh_idx

    def add_node(self, name, mesh_idx=None, translation=(0,0,0), rotation_euler=(0,0,0), children=None, is_root=False):
        node_idx = len(self.nodes)
        node = {"name": name}
        if mesh_idx is not None:
            node["mesh"] = mesh_idx
        if any(abs(x) > 1e-6 for x in translation):
            node["translation"] = [round(float(x), 6) for x in translation]
        if any(abs(x) > 1e-6 for x in rotation_euler):
            node["rotation"] = euler_to_quat(*rotation_euler)
        if children:
            node["children"] = list(children)
        self.nodes.append(node)
        if is_root:
            self.root_nodes.append(node_idx)
        return node_idx

    def add_animation(self, anim_name, tracks):
        self.animations.append({
            "name": anim_name,
            "tracks": tracks
        })

    def get_stats(self):
        all_pts = []
        main_tris = 0
        outline_tris = 0

        def traverse(node_idx, parent_mat):
            nonlocal main_tris, outline_tris
            node = self.nodes[node_idx]
            T = np.eye(4, dtype=np.float32)
            if "translation" in node:
                T[:3, 3] = node["translation"]
            if "rotation" in node:
                x, y, z, w = node["rotation"]
                R = np.array([
                    [1 - 2*(y*y + z*z), 2*(x*y - z*w),     2*(x*z + y*w)],
                    [2*(x*y + z*w),     1 - 2*(x*x + z*z), 2*(y*z - x*w)],
                    [2*(x*z - y*w),     2*(y*z + x*w),     1 - 2*(x*x + y*y)]
                ], dtype=np.float32)
                T[:3, :3] = R
            world = parent_mat @ T
            if "mesh" in node:
                m = self.meshes[node["mesh"]]
                for mat_name, (v, n, idx) in m["primitives"].items():
                    tri_c = len(idx) // 3
                    if mat_name == "Mat_Outline_Black":
                        outline_tris += tri_c
                    else:
                        main_tris += tri_c
                        vh = np.hstack([v, np.ones((len(v), 1), dtype=np.float32)])
                        vw = (vh @ world.T)[:, :3]
                        all_pts.append(vw)
            for c in node.get("children", []):
                traverse(c, world)

        for r in self.root_nodes:
            traverse(r, np.eye(4, dtype=np.float32))

        pts = np.vstack(all_pts)
        bmin = pts.min(axis=0)
        bmax = pts.max(axis=0)
        dims = bmax - bmin
        return {
            "dims": dims,
            "bmin": bmin,
            "bmax": bmax,
            "main_tris": main_tris,
            "outline_tris": outline_tris,
            "total_tris": main_tris + outline_tris
        }

    def normalize_to_ground(self):
        stats = self.get_stats()
        bmin, bmax = stats["bmin"], stats["bmax"]
        cx = 0.5 * (bmin[0] + bmax[0])
        cz = 0.5 * (bmin[2] + bmax[2])
        dy = -bmin[1]
        for r in self.root_nodes:
            node = self.nodes[r]
            t = list(node.get("translation", [0.0, 0.0, 0.0]))
            t[0] -= float(cx)
            t[1] += float(dy)
            t[2] -= float(cz)
            node["translation"] = [round(x, 6) for x in t]

    def export_glb(self, filepath):
        bin_buf = bytearray()
        buffer_views = []
        accessors = []

        def add_buffer_view(data_bytes, target=None):
            while len(bin_buf) % 4 != 0:
                bin_buf.append(0)
            offset = len(bin_buf)
            bin_buf.extend(data_bytes)
            bv = {
                "buffer": 0,
                "byteOffset": offset,
                "byteLength": len(data_bytes)
            }
            if target is not None:
                bv["target"] = target
            idx = len(buffer_views)
            buffer_views.append(bv)
            return idx

        def add_accessor(bv_idx, comp_type, count, acc_type, min_vals=None, max_vals=None):
            acc = {
                "bufferView": bv_idx,
                "componentType": comp_type,
                "count": count,
                "type": acc_type
            }
            if min_vals is not None:
                acc["min"] = [round(float(x), 6) for x in min_vals]
            if max_vals is not None:
                acc["max"] = [round(float(x), 6) for x in max_vals]
            idx = len(accessors)
            accessors.append(acc)
            return idx

        mat_names = list(self.materials.keys())
        mat_name_to_idx = {name: i for i, name in enumerate(mat_names)}
        gltf_materials = [self.materials[name] for name in mat_names]

        gltf_meshes = []
        for m in self.meshes:
            prims_json = []
            for mat_name, (verts, norms, indices) in m["primitives"].items():
                v_bytes = verts.astype("<f4").tobytes()
                n_bytes = norms.astype("<f4").tobytes()
                i_bytes = indices.astype("<u4").tobytes()

                bv_v = add_buffer_view(v_bytes, target=34962)
                bv_n = add_buffer_view(n_bytes, target=34962)
                bv_i = add_buffer_view(i_bytes, target=34963)

                acc_v = add_accessor(bv_v, 5126, len(verts), "VEC3", verts.min(axis=0), verts.max(axis=0))
                acc_n = add_accessor(bv_n, 5126, len(norms), "VEC3")
                acc_i = add_accessor(bv_i, 5125, len(indices), "SCALAR", [int(indices.min())], [int(indices.max())])

                prims_json.append({
                    "attributes": {
                        "POSITION": acc_v,
                        "NORMAL": acc_n
                    },
                    "indices": acc_i,
                    "material": mat_name_to_idx[mat_name],
                    "mode": 4
                })
            gltf_meshes.append({
                "name": m["name"],
                "primitives": prims_json
            })

        gltf_animations = []
        for anim in self.animations:
            samplers = []
            channels = []
            for tr in anim["tracks"]:
                times = np.asarray(tr["times"], dtype="<f4")
                vals = np.asarray(tr["values"], dtype="<f4")
                bv_t = add_buffer_view(times.tobytes())
                bv_v = add_buffer_view(vals.tobytes())
                acc_t = add_accessor(bv_t, 5126, len(times), "SCALAR", [float(times.min())], [float(times.max())])
                acc_type = "VEC4" if tr["path"] == "rotation" else "VEC3"
                acc_v = add_accessor(bv_v, 5126, len(vals), acc_type)
                s_idx = len(samplers)
                samplers.append({
                    "input": acc_t,
                    "interpolation": "LINEAR",
                    "output": acc_v
                })
                channels.append({
                    "sampler": s_idx,
                    "target": {
                        "node": tr["node_idx"],
                        "path": tr["path"]
                    }
                })
            gltf_animations.append({
                "name": anim["name"],
                "samplers": samplers,
                "channels": channels
            })

        extensions_used = []
        for mat in gltf_materials:
            for ext in mat.get("extensions", {}):
                if ext not in extensions_used:
                    extensions_used.append(ext)

        while len(bin_buf) % 4 != 0:
            bin_buf.append(0)

        gltf = {
            "asset": {
                "version": "2.0",
                "generator": "Navidad3D-Cartoon-GLB-Generator"
            },
            "scene": 0,
            "scenes": [{
                "name": self.scene_name,
                "nodes": self.root_nodes
            }],
            "nodes": self.nodes,
            "meshes": gltf_meshes,
            "materials": gltf_materials,
            "accessors": accessors,
            "bufferViews": buffer_views,
            "buffers": [{
                "byteLength": len(bin_buf)
            }]
        }
        if gltf_animations:
            gltf["animations"] = gltf_animations
        if extensions_used:
            gltf["extensionsUsed"] = extensions_used

        json_bytes = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
        while len(json_bytes) % 4 != 0:
            json_bytes += b" "

        total_len = 12 + 8 + len(json_bytes) + 8 + len(bin_buf)
        header = struct.pack("<III", 0x46546C67, 2, total_len)
        json_hdr = struct.pack("<II", len(json_bytes), 0x4E4F534A)
        bin_hdr = struct.pack("<II", len(bin_buf), 0x004E4942)

        with open(filepath, "wb") as f:
            f.write(header)
            f.write(json_hdr)
            f.write(json_bytes)
            f.write(bin_hdr)
            f.write(bin_buf)


def render_scene_preview(scene, material_hex_map, out_png, title_text, subtitle_text, img_size=900, cam_yaw_deg=34.0, cam_pitch_deg=22.0):
    tris_v = []
    tris_n = []
    tris_col = []
    tris_is_outline = []
    tris_is_emissive = []

    def traverse(node_idx, parent_mat):
        node = scene.nodes[node_idx]
        T = np.eye(4, dtype=np.float32)
        if "translation" in node:
            T[:3, 3] = node["translation"]
        if "rotation" in node:
            x, y, z, w = node["rotation"]
            R = np.array([
                [1 - 2*(y*y + z*z), 2*(x*y - z*w),     2*(x*z + y*w)],
                [2*(x*y + z*w),     1 - 2*(x*x + z*z), 2*(y*z - x*w)],
                [2*(x*z - y*w),     2*(y*z + x*w),     1 - 2*(x*x + y*y)]
            ], dtype=np.float32)
            T[:3, :3] = R
        world = parent_mat @ T
        rot3 = world[:3, :3]

        if "mesh" in node:
            m = scene.meshes[node["mesh"]]
            for mat_name, (v, n, idx) in m["primitives"].items():
                vh = np.hstack([v, np.ones((len(v), 1), dtype=np.float32)])
                vw = (vh @ world.T)[:, :3]
                nw = n @ rot3.T
                t_idx = idx.reshape(-1, 3)
                tv = vw[t_idx]
                tn = nw[t_idx].mean(axis=1)
                ln = np.linalg.norm(tn, axis=1, keepdims=True)
                tn /= np.maximum(ln, 1e-6)

                is_out = (mat_name == "Mat_Outline_Black")
                info = material_hex_map.get(mat_name, ("#CCCCCC", False))
                col = hex_to_srgb_rgb(info[0])
                is_em = info[1]

                tris_v.append(tv)
                tris_n.append(tn)
                tris_col.append(np.tile(col, (len(tv), 1)))
                tris_is_outline.append(np.full(len(tv), is_out, dtype=bool))
                tris_is_emissive.append(np.full(len(tv), is_em, dtype=bool))

        for c in node.get("children", []):
            traverse(c, world)

    for r in scene.root_nodes:
        traverse(r, np.eye(4, dtype=np.float32))

    V = np.vstack(tris_v)
    N = np.vstack(tris_n)
    C = np.vstack(tris_col)
    IS_OUT = np.concatenate(tris_is_outline)
    IS_EM = np.concatenate(tris_is_emissive)

    stats = scene.get_stats()
    center = 0.5 * (stats["bmin"] + stats["bmax"])
    radius = float(np.linalg.norm(stats["dims"])) * 0.56

    yaw = math.radians(cam_yaw_deg)
    pitch = math.radians(cam_pitch_deg)
    cam_dir = np.array([
        math.cos(pitch) * math.sin(yaw),
        math.sin(pitch),
        math.cos(pitch) * math.cos(yaw)
    ], dtype=np.float32)
    cam_pos = center + cam_dir * (radius * 3.2)
    forward = -cam_dir
    world_up = np.array([0.0, 1.0, 0.0], dtype=np.float32)
    right = np.cross(forward, world_up)
    right /= np.linalg.norm(right)
    up = np.cross(right, forward)

    rel = V - cam_pos
    z_cam = rel @ forward
    x_cam = rel @ right
    y_cam = rel @ up

    scale_px = (img_size * 0.41) / radius
    sx = img_size * 0.5 + x_cam * scale_px
    sy = img_size * 0.52 - y_cam * scale_px

    e1x = sx[:, 1] - sx[:, 0]
    e1y = sy[:, 1] - sy[:, 0]
    e2x = sx[:, 2] - sx[:, 0]
    e2y = sy[:, 2] - sy[:, 0]
    area2 = e1x * e2y - e1y * e2x
    front_mask = area2 < -1e-4

    sx = sx[front_mask]
    sy = sy[front_mask]
    z_cam = z_cam[front_mask]
    N = N[front_mask]
    C = C[front_mask]
    IS_OUT = IS_OUT[front_mask]
    IS_EM = IS_EM[front_mask]
    area2 = area2[front_mask]

    light_dir = np.array([0.52, 0.78, 0.45], dtype=np.float32)
    light_dir /= np.linalg.norm(light_dir)
    ndotl = N @ light_dir
    shade = np.where(ndotl > 0.35, 1.06, np.where(ndotl > -0.1, 0.88, 0.72))
    lit_col = np.clip(C * shade[:, None], 0.0, 1.0)
    lit_col[IS_EM] = np.clip(C[IS_EM] * 1.25 + 0.15, 0.0, 1.0)
    lit_col[IS_OUT] = np.array([0.05, 0.05, 0.08], dtype=np.float32)

    yy, xx = np.mgrid[0:img_size, 0:img_size].astype(np.float32)
    grad = yy / img_size
    bg_top = np.array([0.96, 0.94, 0.90], dtype=np.float32)
    bg_bot = np.array([0.86, 0.89, 0.94], dtype=np.float32)
    img = bg_top[None, None, :] * (1.0 - grad[:, :, None]) + bg_bot[None, None, :] * grad[:, :, None]

    sh_y = img_size * 0.74
    dist_sh = ((xx - img_size * 0.5) / (img_size * 0.28))**2 + ((yy - sh_y) / (img_size * 0.07))**2
    sh_mask = np.clip(1.0 - dist_sh, 0.0, 1.0) ** 2
    img = img * (1.0 - 0.14 * sh_mask[:, :, None])

    zbuf = np.full((img_size, img_size), np.inf, dtype=np.float32)

    min_x = np.clip(np.floor(sx.min(axis=1)).astype(np.int32), 0, img_size - 1)
    max_x = np.clip(np.ceil(sx.max(axis=1)).astype(np.int32), 0, img_size - 1)
    min_y = np.clip(np.floor(sy.min(axis=1)).astype(np.int32), 0, img_size - 1)
    max_y = np.clip(np.ceil(sy.max(axis=1)).astype(np.int32), 0, img_size - 1)

    for i in range(len(sx)):
        x0, x1 = min_x[i], max_x[i]
        y0, y1 = min_y[i], max_y[i]
        if x1 <= x0 or y1 <= y0:
            continue
        px = np.arange(x0, x1 + 1, dtype=np.float32)[None, :] + 0.5
        py = np.arange(y0, y1 + 1, dtype=np.float32)[:, None] + 0.5

        ax, ay = sx[i, 0], sy[i, 0]
        bx, by = sx[i, 1], sy[i, 1]
        cx, cy = sx[i, 2], sy[i, 2]
        inv_a = 1.0 / area2[i]

        w0 = ((bx - px) * (cy - py) - (by - py) * (cx - px)) * inv_a
        w1 = ((cx - px) * (ay - py) - (cy - py) * (ax - px)) * inv_a
        w2 = 1.0 - w0 - w1

        inside = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
        if not np.any(inside):
            continue
        zz = w0 * z_cam[i, 0] + w1 * z_cam[i, 1] + w2 * z_cam[i, 2]
        sub_z = zbuf[y0:y1+1, x0:x1+1]
        upd = inside & (zz < sub_z)
        if np.any(upd):
            sub_z[upd] = zz[upd]
            img[y0:y1+1, x0:x1+1][upd] = lit_col[i]

    pil_img = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
    draw = ImageDraw.Draw(pil_img)
    draw.rectangle([0, 0, img_size, 74], fill=(27, 42, 74))
    draw.rectangle([0, 74, img_size, 80], fill=(212, 162, 76))
    draw.text((28, 16), title_text, fill=(245, 240, 230))
    draw.text((28, 44), subtitle_text, fill=(212, 162, 76))
    pil_img.save(out_png)
