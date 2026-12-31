"""场景渲染管线：场景 JSON → 线性帧缓冲 → 8 位 sRGB PPM + 统计 JSON。"""
import hashlib
import json
import os

from . import vec
from .clip import clip_near
from .color import quantize8, srgb_to_linear
from .mesh import load_mesh, load_texture, resolve
from .raster import rasterize


def model_matrix(m):
    t = tuple(float(c) for c in m.get("translate", [0.0, 0.0, 0.0]))
    ry = float(m.get("rotate_y_deg", 0.0))
    rx = float(m.get("rotate_x_deg", 0.0))
    s = tuple(float(c) for c in m.get("scale", [1.0, 1.0, 1.0]))
    return vec.m4_mul(vec.m4_translate(t),
                      vec.m4_mul(vec.m4_rotate_y(ry),
                                 vec.m4_mul(vec.m4_rotate_x(rx), vec.m4_scale(s))))


def to_screen(v, width, height):
    w = v[3]
    iw = 1.0 / w
    nx = v[0] * iw
    ny = v[1] * iw
    nz = v[2] * iw
    sx = (nx * 0.5 + 0.5) * width
    sy = (1.0 - (ny * 0.5 + 0.5)) * height
    return (sx, sy, nz * 0.5 + 0.5, iw, v[4], v[5], v[6], v[7], v[8], v[9], v[10], v[11])


def render_scene(scene, base_dir):
    """返回 (fb, zbuf, stats)；fb 为线性光 RGB 列表（长度 width*height）。"""
    width = int(scene["width"])
    height = int(scene["height"])
    cam = scene["camera"]
    eye = tuple(float(c) for c in cam["eye"])
    view = vec.m4_look_at(eye, tuple(float(c) for c in cam["target"]),
                          tuple(float(c) for c in cam.get("up", [0.0, 1.0, 0.0])))
    proj = vec.m4_perspective(float(cam["fov_y_deg"]), float(width) / float(height),
                              float(cam["near"]), float(cam["far"]))
    bg = tuple(srgb_to_linear(c / 255.0) for c in scene.get("background", [0, 0, 0]))
    fb = [bg] * (width * height)
    zbuf = [1e30] * (width * height)
    ldoc = scene["light"]
    light = {"direction": vec.v3_norm(tuple(float(c) for c in ldoc["direction"])),
             "color": tuple(float(c) for c in ldoc.get("color", [1.0, 1.0, 1.0])),
             "ambient": tuple(float(c) for c in ldoc.get("ambient", [0.1, 0.1, 0.1]))}
    stats = {"triangles_total": 0, "triangles_clipped": 0,
             "triangles_culled": 0, "pixels_shaded": 0}
    for obj in scene["objects"]:
        mesh = load_mesh(resolve(base_dir, obj["mesh"]))
        tex = load_texture(resolve(base_dir, obj["texture"])) if obj.get("texture") else None
        mat = {"texture": tex,
               "tint": tuple(float(c) for c in obj.get("tint", [1.0, 1.0, 1.0])),
               "alpha": float(obj.get("alpha", 1.0)),
               "shininess": float(obj.get("shininess", 32.0)),
               "specular": float(obj.get("specular", 0.25))}
        model = model_matrix(obj.get("model", {}))
        mvp = vec.m4_mul(proj, vec.m4_mul(view, model))
        m3 = vec.m3_from_m4(model)
        nmat = vec.m3_inverse_transpose(m3)
        tx, ty, tz = model[3], model[7], model[11]
        for (i0, i1, i2) in mesh.indices:
            stats["triangles_total"] += 1
            clip = []
            for k in (i0, i1, i2):
                p = mesh.vertices[k]
                n = mesh.normals[k]
                uv = mesh.uvs[k]
                c = vec.m4_mul_v4(mvp, (p[0], p[1], p[2], 1.0))
                nw = vec.m3_mul_v3(nmat, n)
                wp = vec.m3_mul_v3(m3, p)
                clip.append((c[0], c[1], c[2], c[3], uv[0], uv[1],
                             nw[0], nw[1], nw[2],
                             wp[0] + tx, wp[1] + ty, wp[2] + tz))
            poly = clip_near(clip)
            if any(v not in clip for v in poly):
                stats["triangles_clipped"] += 1
            if len(poly) < 3:
                continue
            screen = [to_screen(v, width, height) for v in poly]
            for t in range(1, len(screen) - 1):
                a = screen[0]
                b = screen[t]
                c = screen[t + 1]
                area = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
                if area == 0.0:
                    continue
                if area > 0.0 and not obj.get("double_sided", False):
                    stats["triangles_culled"] += 1
                    continue
                stats["pixels_shaded"] += rasterize(fb, zbuf, width, height,
                                                    a, b, c, mat, light, eye)
    return fb, zbuf, stats


def encode_ppm(fb, width, height):
    """线性帧缓冲 → 8 位 sRGB P6 字节串。"""
    out = bytearray()
    out.extend(("P6\n%d %d\n255\n" % (width, height)).encode("ascii"))
    for (r, g, b) in fb:
        out.append(quantize8(r))
        out.append(quantize8(g))
        out.append(quantize8(b))
    return bytes(out)


def render_to_dir(scene_path, out_dir):
    with open(scene_path, "r", encoding="utf-8") as fh:
        scene = json.load(fh)
    base_dir = os.path.dirname(os.path.abspath(scene_path))
    width = int(scene["width"])
    height = int(scene["height"])
    fb, _zbuf, stats = render_scene(scene, base_dir)
    ppm = encode_ppm(fb, width, height)
    name = scene.get("name") or os.path.splitext(os.path.basename(scene_path))[0]
    if not os.path.isdir(out_dir):
        os.makedirs(out_dir)
    ppm_path = os.path.join(out_dir, name + ".ppm")
    with open(ppm_path, "wb") as fh:
        fh.write(ppm)
    meta = {"scene": name, "width": width, "height": height,
            "ppm_sha256": hashlib.sha256(ppm).hexdigest(),
            "triangles_total": stats["triangles_total"],
            "triangles_clipped": stats["triangles_clipped"],
            "triangles_culled": stats["triangles_culled"],
            "pixels_shaded": stats["pixels_shaded"]}
    with open(os.path.join(out_dir, name + ".json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, ensure_ascii=False, indent=2, sort_keys=True)
    return meta
