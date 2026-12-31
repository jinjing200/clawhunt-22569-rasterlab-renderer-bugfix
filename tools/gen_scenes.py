# -*- coding: utf-8 -*-
"""生成 rasterlab 的网格、纹理与场景 JSON。

用法：
  python3 tools/gen_scenes.py visible <dir>   # 可见场景（随环境交付）
  python3 tools/gen_scenes.py hidden  <dir>   # 隐藏场景（只在判分 fixtures 里）
"""
import json
import os
import sys


def wjson(path, doc):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def quad_mesh(name, half=1.0):
    return {"name": name,
            "vertices": [[-half, -half, 0.0], [half, -half, 0.0], [half, half, 0.0], [-half, half, 0.0]],
            "normals": [[0.0, 0.0, 1.0]] * 4,
            "uvs": [[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]],
            "indices": [[0, 1, 2], [0, 2, 3]]}


def cube_mesh(name, half=0.5):
    faces = [
        ((0, 0, 1), [(-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)]),
        ((0, 0, -1), [(1, -1, -1), (-1, -1, -1), (-1, 1, -1), (1, 1, -1)]),
        ((1, 0, 0), [(1, -1, 1), (1, -1, -1), (1, 1, -1), (1, 1, 1)]),
        ((-1, 0, 0), [(-1, -1, -1), (-1, -1, 1), (-1, 1, 1), (-1, 1, -1)]),
        ((0, 1, 0), [(-1, 1, 1), (1, 1, 1), (1, 1, -1), (-1, 1, -1)]),
        ((0, -1, 0), [(-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1)]),
    ]
    verts, norms, uvs, idx = [], [], [], []
    for n, pts in faces:
        base = len(verts)
        for (px, py, pz) in pts:
            verts.append([px * half, py * half, pz * half])
            norms.append(list(n))
        uvs.extend([[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]])
        idx.append([base, base + 1, base + 2])
        idx.append([base, base + 2, base + 3])
    return {"name": name, "vertices": verts, "normals": norms, "uvs": uvs, "indices": idx}


def wedge_mesh(name):
    """一个斜楔形：便于制造「一部分在近平面之前」的三角形。"""
    return {"name": name,
            "vertices": [[-1.0, -0.6, 0.0], [1.0, -0.6, 0.0], [0.0, 1.2, 0.0]],
            "normals": [[0.0, 0.0, 1.0]] * 3,
            "uvs": [[0.0, 0.0], [1.0, 0.0], [0.5, 1.0]],
            "indices": [[0, 1, 2]]}


def flat_mesh(name, verts, faces):
    """按面法线生成平直着色网格；自动把绕序修正为从外侧看逆时针。"""
    out_v, out_n, out_uv, out_i = [], [], [], []
    cx = sum(v[0] for v in verts) / len(verts)
    cy = sum(v[1] for v in verts) / len(verts)
    cz = sum(v[2] for v in verts) / len(verts)
    for f in faces:
        a, b, c = verts[f[0]], verts[f[1]], verts[f[2]]
        ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
        vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
        nx = uy * vz - uz * vy
        ny = uz * vx - ux * vz
        nz = ux * vy - uy * vx
        ln = (nx * nx + ny * ny + nz * nz) ** 0.5
        nx, ny, nz = nx / ln, ny / ln, nz / ln
        fx = (a[0] + b[0] + c[0]) / 3.0 - cx
        fy = (a[1] + b[1] + c[1]) / 3.0 - cy
        fz = (a[2] + b[2] + c[2]) / 3.0 - cz
        if nx * fx + ny * fy + nz * fz < 0.0:
            f = [f[0], f[2], f[1]]
            nx, ny, nz = -nx, -ny, -nz
        base = len(out_v)
        for k, vi in enumerate(f):
            out_v.append(list(verts[vi]))
            out_n.append([nx, ny, nz])
            out_uv.append([[0.0, 0.0], [1.0, 0.0], [0.5, 1.0]][k])
        out_i.append([base, base + 1, base + 2])
    return {"name": name, "vertices": out_v, "normals": out_n, "uvs": out_uv, "indices": out_i}


def pyramid_mesh(name):
    verts = [[-0.5, -0.5, -0.5], [0.5, -0.5, -0.5], [0.5, -0.5, 0.5], [-0.5, -0.5, 0.5], [0.0, 0.62, 0.0]]
    faces = [[0, 1, 2], [0, 2, 3], [0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]]
    return flat_mesh(name, verts, faces)


def checker_tex(w=8, h=8, a=(230, 230, 235), b=(40, 70, 160)):
    px = []
    for y in range(h):
        for x in range(w):
            px.append(list(a if (x + y) % 2 == 0 else b))
    return {"width": w, "height": h, "pixels": px}


def grad_tex(w=4, h=4):
    px = []
    for y in range(h):
        for x in range(w):
            px.append([20 + x * 70, 30 + y * 70, 200 - (x + y) * 20])
    return {"width": w, "height": h, "pixels": px}


def base_assets(root):
    wjson(os.path.join(root, "meshes", "cube.json"), cube_mesh("cube"))
    wjson(os.path.join(root, "meshes", "quad.json"), quad_mesh("quad"))
    wjson(os.path.join(root, "meshes", "wedge.json"), wedge_mesh("wedge"))
    wjson(os.path.join(root, "meshes", "pyramid.json"), pyramid_mesh("pyramid"))
    wjson(os.path.join(root, "textures", "checker.json"), checker_tex())
    wjson(os.path.join(root, "textures", "grad.json"), grad_tex())


LIGHT = {"direction": [-0.45, 0.72, 0.52], "color": [1.0, 0.98, 0.95], "ambient": [0.10, 0.11, 0.14]}


def scene(name, w, h, eye, target, fov, near, far, objects, bg=(24, 28, 36), light=None):
    return {"name": name, "width": w, "height": h,
            "camera": {"eye": eye, "target": target, "up": [0.0, 1.0, 0.0],
                       "fov_y_deg": fov, "near": near, "far": far},
            "light": light or LIGHT,
            "background": list(bg),
            "objects": objects}


def visible_scenes():
    out = []
    out.append(scene("v1_cube", 128, 96, [0.9, 0.7, 3.2], [0.0, 0.0, 0.0], 45, 0.5, 20.0, [
        {"mesh": "meshes/cube.json", "tint": [0.85, 0.55, 0.35], "shininess": 24.0, "specular": 0.35,
         "model": {"translate": [0.0, 0.0, 0.0], "rotate_y_deg": 28.0, "rotate_x_deg": -12.0, "scale": [1.0, 1.0, 1.0]}}]))
    out.append(scene("v2_floor_texture", 128, 96, [0.0, 1.15, 1.9], [0.0, -0.35, -0.2], 55, 0.3, 30.0, [
        {"mesh": "meshes/quad.json", "texture": "textures/checker.json", "tint": [1.0, 1.0, 1.0],
         "shininess": 16.0, "specular": 0.15,
         "model": {"translate": [0.0, -0.6, 0.0], "rotate_x_deg": -90.0, "scale": [3.2, 3.2, 1.0]}}]))
    out.append(scene("v3_near_clip", 128, 96, [0.0, 0.0, 0.6], [0.0, 0.0, -1.0], 60, 0.5, 20.0, [
        {"mesh": "meshes/wedge.json", "tint": [0.35, 0.75, 0.85], "shininess": 20.0, "specular": 0.3,
         "model": {"translate": [0.0, 0.0, 0.2], "rotate_y_deg": 52.0, "scale": [1.2, 1.2, 1.0]}},
        {"mesh": "meshes/cube.json", "tint": [0.8, 0.4, 0.4], "shininess": 20.0, "specular": 0.2,
         "model": {"translate": [0.55, 0.1, -1.2], "rotate_y_deg": 20.0, "scale": [0.6, 0.6, 0.6]}}]))
    out.append(scene("v4_stretch_light", 128, 96, [1.2, 0.9, 3.0], [0.0, 0.0, 0.0], 45, 0.5, 20.0, [
        {"mesh": "meshes/pyramid.json", "tint": [0.75, 0.75, 0.8], "shininess": 30.0, "specular": 0.4,
         "model": {"translate": [0.0, 0.0, 0.0], "rotate_y_deg": 20.0, "rotate_x_deg": -18.0, "scale": [0.3, 2.6, 1.0]}}]))
    out.append(scene("v5_glass_alpha", 128, 96, [0.8, 0.6, 3.2], [0.0, 0.0, 0.0], 45, 0.5, 20.0, [
        {"mesh": "meshes/cube.json", "tint": [0.9, 0.5, 0.3], "shininess": 24.0, "specular": 0.3,
         "model": {"translate": [0.0, 0.0, 0.0], "rotate_y_deg": 24.0, "scale": [1.0, 1.0, 1.0]}},
        {"mesh": "meshes/quad.json", "tint": [0.25, 0.55, 0.95], "alpha": 0.45, "shininess": 8.0, "specular": 0.0,
         "model": {"translate": [0.0, 0.0, 0.62], "rotate_y_deg": 12.0, "scale": [0.75, 0.75, 1.0]}}]))
    out.append(scene("v6_depth_order", 128, 96, [0.0, 0.0, 2.6], [0.0, 0.0, 0.0], 45, 0.5, 20.0, [
        {"mesh": "meshes/quad.json", "tint": [0.2, 0.8, 0.4], "shininess": 16.0, "specular": 0.2,
         "model": {"translate": [0.0, 0.0, 0.8], "scale": [0.7, 0.7, 1.0]}},
        {"mesh": "meshes/quad.json", "tint": [0.9, 0.2, 0.5], "shininess": 16.0, "specular": 0.2,
         "model": {"translate": [0.25, 0.1, -0.2], "scale": [1.0, 1.0, 1.0]}}]))
    return out


def hidden_scenes():
    out = []
    out.append(scene("h1_cube_tilt", 144, 108, [-1.1, 0.85, 2.9], [0.05, 0.0, 0.0], 42, 0.4, 25.0, [
        {"mesh": "meshes/cube.json", "tint": [0.5, 0.7, 0.9], "shininess": 40.0, "specular": 0.5,
         "model": {"translate": [0.05, 0.0, 0.0], "rotate_y_deg": -33.0, "rotate_x_deg": 17.0, "scale": [1.1, 1.1, 1.1]}}]))
    out.append(scene("h2_floor_texture", 144, 108, [0.35, 1.05, 1.75], [-0.1, -0.4, -0.3], 58, 0.3, 30.0, [
        {"mesh": "meshes/quad.json", "texture": "textures/checker.json", "tint": [0.95, 1.0, 0.9],
         "shininess": 12.0, "specular": 0.1,
         "model": {"translate": [0.0, -0.55, 0.1], "rotate_x_deg": -90.0, "rotate_y_deg": 14.0, "scale": [3.6, 3.0, 1.0]}}]))
    out.append(scene("h3_near_clip", 144, 108, [0.1, 0.05, 0.55], [-0.05, 0.0, -1.0], 64, 0.45, 20.0, [
        {"mesh": "meshes/wedge.json", "tint": [0.9, 0.8, 0.3], "shininess": 18.0, "specular": 0.25,
         "model": {"translate": [-0.05, 0.0, 0.16], "rotate_y_deg": 47.0, "scale": [1.3, 1.3, 1.0]}},
        {"mesh": "meshes/cube.json", "tint": [0.35, 0.6, 0.85], "shininess": 22.0, "specular": 0.3,
         "model": {"translate": [-0.5, -0.15, -1.4], "rotate_y_deg": -25.0, "scale": [0.7, 0.7, 0.7]}}]))
    out.append(scene("h4_stretch", 144, 108, [-0.9, 1.0, 3.1], [0.0, 0.0, 0.0], 44, 0.5, 20.0, [
        {"mesh": "meshes/pyramid.json", "tint": [0.8, 0.7, 0.6], "shininess": 26.0, "specular": 0.45,
         "model": {"translate": [0.0, 0.0, 0.0], "rotate_y_deg": -28.0, "rotate_x_deg": 12.0, "scale": [0.45, 1.9, 1.0]}}]))
    out.append(scene("h5_alpha", 144, 108, [-0.7, 0.55, 3.0], [0.0, 0.0, 0.0], 46, 0.5, 20.0, [
        {"mesh": "meshes/cube.json", "tint": [0.25, 0.75, 0.55], "shininess": 22.0, "specular": 0.3,
         "model": {"translate": [-0.15, -0.05, 0.0], "rotate_y_deg": -22.0, "scale": [1.05, 1.05, 1.05]}},
        {"mesh": "meshes/quad.json", "tint": [0.95, 0.35, 0.25], "alpha": 0.35, "shininess": 8.0, "specular": 0.0,
         "model": {"translate": [0.1, 0.05, 0.66], "rotate_y_deg": -10.0, "scale": [0.8, 0.8, 1.0]}}]))
    out.append(scene("h6_depth_order", 144, 108, [0.0, 0.1, 2.5], [0.0, 0.0, 0.0], 46, 0.5, 20.0, [
        {"mesh": "meshes/quad.json", "tint": [0.85, 0.75, 0.2], "shininess": 14.0, "specular": 0.2,
         "model": {"translate": [-0.1, 0.0, 0.75], "scale": [0.75, 0.75, 1.0]}},
        {"mesh": "meshes/quad.json", "tint": [0.2, 0.45, 0.9], "shininess": 14.0, "specular": 0.2,
         "model": {"translate": [0.15, -0.05, -0.35], "rotate_y_deg": 0.0, "scale": [1.15, 1.15, 1.0]}}]))
    out.append(scene("h7_mixed", 160, 120, [1.3, 1.0, 3.3], [0.0, -0.1, 0.0], 48, 0.4, 25.0, [
        {"mesh": "meshes/quad.json", "texture": "textures/checker.json", "tint": [1.0, 1.0, 1.0],
         "shininess": 14.0, "specular": 0.1,
         "model": {"translate": [0.0, -0.65, 0.0], "rotate_x_deg": -90.0, "rotate_y_deg": 10.0, "scale": [3.4, 3.4, 1.0]}},
        {"mesh": "meshes/cube.json", "texture": "textures/grad.json", "tint": [1.0, 1.0, 1.0],
         "shininess": 28.0, "specular": 0.35,
         "model": {"translate": [0.0, -0.1, 0.0], "rotate_y_deg": 26.0, "rotate_x_deg": -14.0, "scale": [0.55, 1.3, 0.9]}},
        {"mesh": "meshes/pyramid.json", "tint": [0.95, 0.62, 0.22], "shininess": 30.0, "specular": 0.4,
         "model": {"translate": [-0.55, 0.12, 0.1], "rotate_y_deg": 30.0, "rotate_x_deg": -10.0, "scale": [0.4, 1.4, 0.8]}},
        {"mesh": "meshes/quad.json", "tint": [0.3, 0.6, 0.95], "alpha": 0.4, "shininess": 8.0, "specular": 0.0,
         "model": {"translate": [0.1, 0.1, 0.55], "rotate_y_deg": 16.0, "scale": [0.6, 0.6, 1.0]}}]))
    out.append(scene("h8_tex_alpha", 144, 108, [0.0, 0.35, 2.2], [0.0, 0.0, 0.0], 50, 0.35, 20.0, [
        {"mesh": "meshes/quad.json", "texture": "textures/grad.json", "tint": [0.9, 0.95, 1.0],
         "shininess": 20.0, "specular": 0.2,
         "model": {"translate": [0.0, 0.0, -0.25], "rotate_x_deg": -35.0, "rotate_y_deg": 18.0, "scale": [1.3, 1.3, 1.0]}},
        {"mesh": "meshes/quad.json", "texture": "textures/checker.json", "tint": [1.0, 0.9, 0.9], "alpha": 0.55,
         "shininess": 10.0, "specular": 0.05,
         "model": {"translate": [0.05, 0.0, 0.5], "rotate_y_deg": -12.0, "scale": [0.8, 0.8, 1.0]}}]))
    return out


def main():
    mode, root = sys.argv[1], sys.argv[2]
    base_assets(os.path.join(root, "scenes"))
    scenes = visible_scenes() if mode == "visible" else hidden_scenes()
    for s in scenes:
        wjson(os.path.join(root, "scenes", s["name"] + ".json"), s)
    print("%s: %d scenes -> %s" % (mode, len(scenes), root))


if __name__ == "__main__":
    main()
