"""3D 数学：Vec3 与 4x4 矩阵（行主序 16 元素，m[r * 4 + c]）。"""
import math


def v3_add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def v3_sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def v3_scale(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)


def v3_dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def v3_cross(a, b):
    return (a[1] * b[2] - a[2] * b[1],
            a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0])


def v3_len(a):
    return math.sqrt(v3_dot(a, a))


def v3_norm(a):
    n = v3_len(a)
    if n == 0.0:
        return (0.0, 0.0, 0.0)
    return (a[0] / n, a[1] / n, a[2] / n)


def v3_lerp(a, b, t):
    return (a[0] + (b[0] - a[0]) * t,
            a[1] + (b[1] - a[1]) * t,
            a[2] + (b[2] - a[2]) * t)


def m4_identity():
    return [1.0, 0.0, 0.0, 0.0,
            0.0, 1.0, 0.0, 0.0,
            0.0, 0.0, 1.0, 0.0,
            0.0, 0.0, 0.0, 1.0]


def m4_mul(a, b):
    """返回 a · b（先施加 b，再施加 a）。"""
    out = [0.0] * 16
    for r in range(4):
        a0, a1, a2, a3 = a[r * 4], a[r * 4 + 1], a[r * 4 + 2], a[r * 4 + 3]
        for c in range(4):
            out[r * 4 + c] = a0 * b[c] + a1 * b[4 + c] + a2 * b[8 + c] + a3 * b[12 + c]
    return out


def m4_mul_v4(m, v):
    x, y, z, w = v
    return (m[0] * x + m[1] * y + m[2] * z + m[3] * w,
            m[4] * x + m[5] * y + m[6] * z + m[7] * w,
            m[8] * x + m[9] * y + m[10] * z + m[11] * w,
            m[12] * x + m[13] * y + m[14] * z + m[15] * w)


def m4_translate(t):
    return [1.0, 0.0, 0.0, t[0],
            0.0, 1.0, 0.0, t[1],
            0.0, 0.0, 1.0, t[2],
            0.0, 0.0, 0.0, 1.0]


def m4_scale(s):
    return [s[0], 0.0, 0.0, 0.0,
            0.0, s[1], 0.0, 0.0,
            0.0, 0.0, s[2], 0.0,
            0.0, 0.0, 0.0, 1.0]


def m4_rotate_x(deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return [1.0, 0.0, 0.0, 0.0,
            0.0, c, -s, 0.0,
            0.0, s, c, 0.0,
            0.0, 0.0, 0.0, 1.0]


def m4_rotate_y(deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return [c, 0.0, s, 0.0,
            0.0, 1.0, 0.0, 0.0,
            -s, 0.0, c, 0.0,
            0.0, 0.0, 0.0, 1.0]


def m4_perspective(fovy_deg, aspect, near, far):
    """OpenGL 风格右手透视投影：视图空间看向 -Z，裁剪空间 w_clip = -z_view。"""
    f = 1.0 / math.tan(math.radians(fovy_deg) / 2.0)
    nf = 1.0 / (near - far)
    return [f / aspect, 0.0, 0.0, 0.0,
            0.0, f, 0.0, 0.0,
            0.0, 0.0, (far + near) * nf, 2.0 * far * near * nf,
            0.0, 0.0, -1.0, 0.0]


def m4_look_at(eye, target, up):
    f = v3_norm(v3_sub(target, eye))
    s = v3_norm(v3_cross(f, up))
    u = v3_cross(s, f)
    return [s[0], s[1], s[2], -v3_dot(s, eye),
            u[0], u[1], u[2], -v3_dot(u, eye),
            -f[0], -f[1], -f[2], v3_dot(f, eye),
            0.0, 0.0, 0.0, 1.0]


def m3_from_m4(m):
    return [m[0], m[1], m[2],
            m[4], m[5], m[6],
            m[8], m[9], m[10]]


def m3_mul_v3(m, v):
    x, y, z = v
    return (m[0] * x + m[1] * y + m[2] * z,
            m[3] * x + m[4] * y + m[5] * z,
            m[6] * x + m[7] * y + m[8] * z)


def m3_det(m):
    return (m[0] * (m[4] * m[8] - m[5] * m[7])
            - m[1] * (m[3] * m[8] - m[5] * m[6])
            + m[2] * (m[3] * m[7] - m[4] * m[6]))


def m3_inverse_transpose(m):
    """法线矩阵 = (M^-1)^T：非均匀缩放/错切下法线才不变形。"""
    d = m3_det(m)
    if d == 0.0:
        return [1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0]
    inv = [0.0] * 9
    inv[0] = (m[4] * m[8] - m[5] * m[7]) / d
    inv[1] = (m[2] * m[7] - m[1] * m[8]) / d
    inv[2] = (m[1] * m[5] - m[2] * m[4]) / d
    inv[3] = (m[5] * m[6] - m[3] * m[8]) / d
    inv[4] = (m[0] * m[8] - m[2] * m[6]) / d
    inv[5] = (m[2] * m[3] - m[0] * m[5]) / d
    inv[6] = (m[3] * m[7] - m[4] * m[6]) / d
    inv[7] = (m[1] * m[6] - m[0] * m[7]) / d
    inv[8] = (m[0] * m[4] - m[1] * m[3]) / d
    # 转置
    return [inv[0], inv[3], inv[6],
            inv[1], inv[4], inv[7],
            inv[2], inv[5], inv[8]]
