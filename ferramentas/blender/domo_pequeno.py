"""Domo pequeno (habitat modular, D21) — modelagem procedural no Blender.

Uso (da raiz do repo):
    blender -b --python ferramentas/blender/domo_pequeno.py

Gera:
    ferramentas/blender/saida/domo_pequeno.blend
    Unity/Assets/Art/Base/domo_pequeno.fbx

FBX sem "bake space transform" (ele perde a rotação dos sockets); no Unity,
marcar "Bake Axis Conversion" no import do modelo.
Medidas em metros reais. Blender: +Z pra cima. Origem = centro, no plano de
apoio dos pés (chão). Renders: ferramentas/blender/render_domo.py.
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit_comum import (MB, ROOT, UP, apply_mods, arc_band, bolt, box, circle, empty, export,  # noqa: E402
                       finish, frame, hatch, join, lathe, piston_leg, power_socket, prism, radial, reset_scene,
                       root_empty, tri_report)

# ---------------------------------------------------------------- parâmetros
DIAMETER = 8.0            # diâmetro externo da parede
WALL_HEIGHT = 2.0         # parede vertical (do piso ao topo da faixa)
WALL_THICK = 0.12
DOME_HEIGHT = 2.6         # altura da calota acima da parede
DOME_FREQ = 3             # frequência geodésica (3 -> painéis hex/pent médios)
FLOOR_Z = 0.8             # piso elevado acima do chão
WINDOW_ANGLES = [45.0, 135.0, 315.0]   # graus (0 = +X); 2-3 janelas hexagonais
WINDOW_RADIUS = 0.42      # raio circunscrito do hexágono (vidro)
PORT_OD = 2.5             # diâmetro externo do corredor-tubo
PORT_DOOR_D = 1.9         # vão da porta na parede
PORT_ANGLES = {"E": 0.0, "N": 90.0, "W": 180.0, "S": 270.0}
LEG_COUNT = 6
LEG_ANGLE_OFFSET = 15.0   # tira as pernas da frente das portas
STRIP_ANGLES = [22.5 + 45.0 * k for k in range(8)]  # emendas escuras + presilhas

R = DIAMETER / 2
WALL_TOP = FLOOR_Z + WALL_HEIGHT
PORT_Z = FLOOR_Z + 1.05   # centro do tubo (piso do corredor alinhado ao do domo)

BLEND_OUT = os.path.join(ROOT, "ferramentas", "blender", "saida", "domo_pequeno.blend")
FBX_OUT = os.path.join(ROOT, "Unity", "Assets", "Art", "Base", "domo_pequeno.fbx")


# ---------------------------------------------------------------- domo geodésico
def geodesic(freq):
    """Vértices e faces de uma esfera geodésica (icosaedro subdividido), polo em +Z."""
    p = (1 + 5 ** 0.5) / 2
    ico_v = [Vector(v).normalized() for v in [
        (-1, p, 0), (1, p, 0), (-1, -p, 0), (1, -p, 0), (0, -1, p), (0, 1, p),
        (0, -1, -p), (0, 1, -p), (p, 0, -1), (p, 0, 1), (-p, 0, -1), (-p, 0, 1)]]
    ico_f = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4),
             (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8),
             (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    rot = ico_v[5].rotation_difference(UP).to_matrix()
    ico_v = [rot @ v for v in ico_v]
    verts, key, faces = [], {}, []

    def vid(v):
        v = v.normalized()
        k = (round(v.x, 5), round(v.y, 5), round(v.z, 5))
        if k not in key:
            key[k] = len(verts)
            verts.append(v)
        return key[k]

    for a, b, c in ico_f:
        A, B, C = ico_v[a], ico_v[b], ico_v[c]
        idx = {}
        for i in range(freq + 1):
            for j in range(freq + 1 - i):
                idx[i, j] = vid(A + (B - A) * (i / freq) + (C - A) * (j / freq))
        for i in range(freq):
            for j in range(freq - i):
                faces.append((idx[i, j], idx[i + 1, j], idx[i, j + 1]))
                if i + j < freq - 1:
                    faces.append((idx[i + 1, j], idx[i + 1, j + 1], idx[i, j + 1]))
    return verts, faces


def dome_params():
    a, h = R - 0.06, DOME_HEIGHT
    Rs = (a * a + h * h) / (2 * h)
    zc = WALL_TOP + h - Rs
    alpha = math.asin(a / Rs)
    return Rs, zc, alpha


def cap_point(d, off=0.0):
    """Direção unitária da hemisfera -> ponto na calota (polar comprimido)."""
    Rs, zc, alpha = dome_params()
    th = math.acos(max(-1, min(1, d.z)))
    th = min(th, math.pi / 2) * alpha / (math.pi / 2)
    ph = math.atan2(d.y, d.x)
    n = Vector((math.sin(th) * math.cos(ph), math.sin(th) * math.sin(ph), math.cos(th)))
    return Vector((0, 0, zc)) + n * (Rs + off), n


def build_dome(shell, inner, bolts_mb, top_hole_deg):
    verts, faces = geodesic(DOME_FREQ)
    around = {i: [] for i in range(len(verts))}
    cent = []
    for fi, f in enumerate(faces):
        cent.append(sum((verts[i] for i in f), Vector()).normalized())
        for i in f:
            around[i].append(fi)
    panels = 0
    seen = set()
    for vi, v in enumerate(verts):
        th = math.degrees(math.acos(v.z))
        if th < top_hole_deg:
            continue  # vira a claraboia
        fl = around[vi]
        x = (Vector((0, 0, 1)) if abs(v.z) < 0.9 else Vector((1, 0, 0))).cross(v).normalized()
        y = v.cross(x)
        fl.sort(key=lambda fi: math.atan2(cent[fi].dot(y), cent[fi].dot(x)))
        corners = [cent[fi] for fi in fl]
        if min(math.degrees(math.acos(c.z)) for c in corners) >= 89.5:
            continue
        panels += 1
        bev = 0.03  # largura relativa do chanfro da emenda (vira linha escura)
        Pp = [cap_point(c, -0.035)[0] for c in corners]
        Qd = [(c + (v - c) * bev).normalized() for c in corners]
        Qp = [cap_point(q, 0.0)[0] for q in Qd]
        Cp, n = cap_point(v, 0.11)
        k = len(corners)
        vv = Pp + Qp + [Cp]
        shell.add(vv, [[i, (i + 1) % k, k + (i + 1) % k, k + i] for i in range(k)], "M_Joint")
        shell.add(vv, [[k + i, k + (i + 1) % k, 2 * k] for i in range(k)], "M_Panel")
        # forro interno (uma face, normal pra dentro)
        Ip = [cap_point(c, -0.16)[0] for c in corners]
        Ic = cap_point(v, -0.16)[0]
        inner.add(Ip + [Ic], [[k, (i + 1) % k, i] for i in range(k)], "M_Panel")
        # parafusos nas emendas: cantos e meio das arestas (sem repetir)
        for i in range(k):
            c0, c1 = corners[i], corners[(i + 1) % k]
            for d in (c0, (c0 + c1).normalized()):
                if math.degrees(math.acos(max(-1, min(1, d.z)))) > 88.0:
                    continue
                kk = (round(d.x, 3), round(d.y, 3), round(d.z, 3))
                if kk in seen:
                    continue
                seen.add(kk)
                bp, bn = cap_point(d, -0.005)
                bolt(bolts_mb, bp, bn, r=0.035, h=0.04)
    return panels


# ---------------------------------------------------------------- parede
def build_wall():
    """Anel de parede sólido (manifold) com sulcos de emenda; recebe furos por boolean."""
    mb = MB()
    groove_w, groove_d = 0.6, 0.025  # graus / metros
    grooves = STRIP_ANGLES + [a + d for a in (0, 45, 90, 135, 180, 225, 270, 315) for d in (-14.0, 14.0)]
    angs = set()
    for i in range(72):
        angs.add(round(i * 5.0, 4))
    for g in grooves:
        for d in (-groove_w, 0, groove_w):
            angs.add(round((g + d) % 360, 4))
    angs = sorted(angs)
    zh = FLOOR_Z + WALL_HEIGHT * 0.52
    zs = [FLOOR_Z, zh - 0.02, zh, zh + 0.02, WALL_TOP]

    def gdepth(a):
        d = 0.0
        for g in grooves:
            if abs(((a - g + 180) % 360) - 180) < 0.01:
                d = groove_d
        return d

    na, nz = len(angs), len(zs)
    verts = []
    for a in angs:
        t = math.radians(a)
        c, s = math.cos(t), math.sin(t)
        for zi, z in enumerate(zs):
            r = R - gdepth(a) - (groove_d if zi == 2 else 0.0)
            verts.append((r * c, r * s, z))
        ri = R - WALL_THICK
        verts += [(ri * c, ri * s, FLOOR_Z), (ri * c, ri * s, WALL_TOP)]
    st = nz + 2
    faces = []
    for i in range(na):
        a, b = st * i, st * ((i + 1) % na)
        for k in range(nz - 1):
            faces.append([a + k, b + k, b + k + 1, a + k + 1])
        faces.append([a + nz + 1, b + nz + 1, b + nz, a + nz])          # interna
        faces.append([a + nz - 1, b + nz - 1, b + nz + 1, a + nz + 1])  # topo
        faces.append([a + nz, b + nz, b, a])                           # base
    mb.add(verts, faces, "M_Panel")
    wall = mb.build("Wall", merge=False)

    cut = MB()
    for th in PORT_ANGLES.values():
        prism(cut, radial(th, R - 0.5, PORT_Z), circle(PORT_DOOR_D / 2, 32), 0, 1.0, "M_Joint")
    for th in WINDOW_ANGLES:
        prism(cut, radial(th, R - 0.5, FLOOR_Z + 1.25), circle(WINDOW_RADIUS, 6, math.pi / 2), 0, 1.0, "M_Joint")
    cutter = cut.build("Cutter")
    mod = wall.modifiers.new("cut", "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.solver = "EXACT"
    mod.object = cutter
    apply_mods(wall)
    bpy.data.objects.remove(cutter, do_unlink=True)
    return wall


# ---------------------------------------------------------------- peças
def build_trims(mb, bolts):
    # faixa amarela no topo e na base da parede, junta escura entre parede e domo
    arc_band(mb, R - 0.02, R + 0.06, WALL_TOP - 0.16, WALL_TOP - 0.02, 0, 360, "M_Trim")
    arc_band(mb, R - 0.04, R + 0.05, WALL_TOP - 0.02, WALL_TOP + 0.09, 0, 360, "M_Joint")
    # aba da base do domo (esconde o recorte dos painéis da última fileira)
    arc_band(mb, R - 0.2, R + 0.03, WALL_TOP + 0.09, WALL_TOP + 0.3, 0, 360, "M_Panel")
    arc_band(mb, R - 0.2, R + 0.045, WALL_TOP + 0.3, WALL_TOP + 0.34, 0, 360, "M_Joint")
    # faixa da base em segmentos (amarelo / escuro)
    for k in range(16):
        a0 = k * 22.5
        arc_band(mb, R - 0.02, R + 0.06, FLOOR_Z, FLOOR_Z + 0.14, a0 + 1.5, a0 + 21.0, "M_Trim")
    arc_band(mb, R - 0.06, R + 0.03, FLOOR_Z - 0.02, FLOOR_Z + 0.16, 0, 360, "M_Joint")
    # saia escura do deck
    arc_band(mb, R - 0.35, R - 0.12, FLOOR_Z - 0.38, FLOOR_Z, 0, 360, "M_Joint")
    arc_band(mb, R - 0.13, R - 0.07, FLOOR_Z - 0.30, FLOOR_Z - 0.22, 0, 360, "M_Trim")
    for th in STRIP_ANGLES:
        # emenda vertical escura
        box(mb, radial(th, R, (FLOOR_Z + WALL_TOP) / 2), 0.16, WALL_HEIGHT - 0.1, -0.02, 0.05, "M_Joint")
        # presilhas amarelas (topo pega a borda do domo; base pega a saia)
        box(mb, radial(th, R, WALL_TOP - 0.02), 0.3, 0.5, -0.02, 0.11, "M_Trim")
        box(mb, radial(th, R, FLOOR_Z + 0.08), 0.3, 0.34, -0.02, 0.11, "M_Trim")
        for zz in (WALL_TOP - 0.12, WALL_TOP + 0.1, FLOOR_Z + 0.02, FLOOR_Z + 0.16):
            for dx in (-0.09, 0.09):
                fr = radial(th, R + 0.11, zz)
                bolt(bolts, fr @ Vector((dx, 0, 0)), fr.col[2].xyz)
        for i in range(5):
            zz = FLOOR_Z + 0.4 + i * (WALL_HEIGHT - 0.8) / 4
            fr = radial(th, R + 0.05, zz)
            bolt(bolts, fr @ Vector((0, 0, 0)), fr.col[2].xyz, r=0.022)
    # parafusos ao longo das faixas
    for k in range(72):
        th = k * 5 + 2.5
        for zz in (WALL_TOP - 0.09, FLOOR_Z + 0.07):
            fr = radial(th, R + 0.06, zz)
            bolt(bolts, fr.translation, fr.col[2].xyz, r=0.02, h=0.015)
    # parafusos nas emendas secundárias
    for a in (0, 45, 90, 135, 180, 225, 270, 315):
        for d in (-14.0, 14.0):
            for i in range(4):
                zz = FLOOR_Z + 0.35 + i * 0.45
                fr = radial(a + d + 1.2, R, zz)
                bolt(bolts, fr.translation, fr.col[2].xyz, r=0.02, h=0.015)


def build_windows(mb, glass_mb, bolts):
    z = FLOOR_Z + 1.25
    for th in WINDOW_ANGLES:
        fr = radial(th, R - 0.06, z)
        rot = math.pi / 2  # ponta pra cima, como no conceito
        prism(mb, fr, circle(WINDOW_RADIUS + 0.12, 6, rot), 0, 0.13, "M_Joint",
              inner=circle(WINDOW_RADIUS - 0.02, 6, rot))
        prism(mb, fr, circle(WINDOW_RADIUS + 0.17, 6, rot), 0.02, 0.09, "M_Joint",
              inner=circle(WINDOW_RADIUS + 0.11, 6, rot))
        prism(glass_mb, fr, circle(WINDOW_RADIUS, 6, rot), -0.02, 0.0, "M_Glass")
        for p in circle(WINDOW_RADIUS + 0.06, 6, rot + math.pi / 6):
            bolt(bolts, fr @ Vector((p[0], p[1], 0.13)), fr.col[2].xyz, r=0.018, h=0.012)


def build_ports(mb, bolts, hatches):
    ro = PORT_OD / 2
    face = R + 0.48
    for name, th in PORT_ANGLES.items():
        fr = radial(th, 0, PORT_Z)
        # colar (tubo curto) saindo da parede
        prism(mb, fr, circle(ro, 48), R - 0.3, face - 0.12, "M_Panel", inner=circle(ro - 0.14, 48))
        # flange amarela e anel escuro de vedação
        prism(mb, fr, circle(ro + 0.13, 48), face - 0.12, face, "M_Trim", inner=circle(ro - 0.16, 48))
        prism(mb, fr, circle(ro + 0.06, 48), face - 0.42, face - 0.26, "M_Trim", inner=circle(ro - 0.02, 48))
        prism(mb, fr, circle(ro - 0.14, 48), face - 0.05, face - 0.01, "M_Joint", inner=circle(ro - 0.24, 48))
        # moldura interna da porta (lado de dentro da parede)
        prism(mb, fr, circle(PORT_DOOR_D / 2 + 0.12, 32), R - WALL_THICK - 0.06, R - WALL_THICK, "M_Trim",
              inner=circle(PORT_DOOR_D / 2, 32))
        for p in circle(ro + 0.065, 16, math.pi / 16):
            bolt(bolts, fr @ Vector((p[0], p[1], face)), fr.col[2].xyz, r=0.025, h=0.018)
        # tampa (escotilha fechada) — objeto separado pra esconder quando conectar
        hatches.append(hatch(fr, face, "Hatch_" + name, ro))


def build_skylight(mb, glass_mb):
    Rs, zc, alpha = dome_params()
    rr = 0.8
    z0 = zc + math.sqrt(Rs * Rs - rr * rr) - 0.12
    arc_band(mb, 0.62, rr + 0.12, z0, z0 + 0.14, 0, 360, "M_Trim", seg_deg=10)
    arc_band(mb, 0.6, 0.8, z0 + 0.14, z0 + 0.2, 0, 360, "M_Joint", seg_deg=10)
    zb, zt = z0 + 0.2, z0 + 0.44
    arc_band(glass_mb, 0.66, 0.68, zb, zt, 0, 360, "M_Glass", seg_deg=10)
    for k in range(12):
        fr = radial(k * 30, 0.7, (zb + zt) / 2)
        box(mb, fr, 0.08, zt - zb, -0.04, 0.05, "M_Joint")
    lathe(mb, [(0.78, zt), (0.78, zt + 0.05), (0.62, zt + 0.12), (0.3, zt + 0.17), (0.0, zt + 0.18)], "M_Panel", segs=48)
    lathe(mb, [(0.0, zt), (0.78, zt)], "M_Joint", segs=48)
    prism(mb, frame(Vector((0, 0, zt + 0.17)), UP), circle(0.2, 16), 0, 0.05, "M_Joint")
    return z0


def dome_surface(r_xy, th_deg):
    Rs, zc, alpha = dome_params()
    z = zc + math.sqrt(Rs * Rs - r_xy * r_xy)
    t = math.radians(th_deg)
    p = Vector((r_xy * math.cos(t), r_xy * math.sin(t), z))
    return p, (p - Vector((0, 0, zc))).normalized()


def build_roof_details(mb, glass_mb):
    # antena principal com base amarela
    p, n = dome_surface(1.25, 30)
    box(mb, frame(p - n * 0.05, UP, Vector((0, 1, 0))), 0.42, 0.42, 0, 0.22, "M_Trim")
    box(mb, frame(p + Vector((0, 0, 0.17)), UP, Vector((0, 1, 0))), 0.3, 0.3, 0, 0.1, "M_Joint")
    base = p + Vector((0, 0, 0.27))
    prism(mb, frame(base, UP), circle(0.06, 8), 0, 0.5, "M_Joint")
    prism(mb, frame(base, UP), circle(0.035, 8), 0.5, 1.7, "M_Metal")
    prism(mb, frame(base, UP), circle(0.07, 8), 0.75, 0.85, "M_Trim")
    prism(glass_mb, frame(base, UP), circle(0.045, 8), 1.7, 1.78, "M_Glass")
    # antena secundária
    p2, n2 = dome_surface(1.05, 75)
    b2 = p2 + Vector((0, 0, 0.05))
    prism(mb, frame(p2 - n2 * 0.05, UP), circle(0.12, 8), 0, 0.12, "M_Joint")
    prism(mb, frame(b2, UP), circle(0.025, 8), 0, 1.1, "M_Metal")
    box(mb, frame(b2 + Vector((0, 0, 0.8)), UP, Vector((0, 1, 0))), 0.25, 0.04, 0, 0.04, "M_Metal")
    prism(glass_mb, frame(b2, UP), circle(0.035, 8), 1.1, 1.16, "M_Glass")
    # caixa de ventilação
    p3, n3 = dome_surface(1.5, 200)
    fr = frame(p3 - n3 * 0.1, UP, Vector((1, 0, 0)))
    box(mb, fr, 0.5, 0.35, 0, 0.3, "M_Metal")
    for i in range(4):
        box(mb, fr @ Matrix.Translation((0, -0.18, 0.06 + i * 0.06)), 0.42, 0.03, -0.01, 0.025, "M_Joint")


def build_wall_details(mb, bolts):
    # grelhas de ventilação
    for th, z in ((67.0, FLOOR_Z + 1.2), (113.0, FLOOR_Z + 1.2), (248.0, FLOOR_Z + 1.1), (338.0, FLOOR_Z + 0.9)):
        fr = radial(th, R - 0.01, z)
        box(mb, fr, 0.4, 0.5, 0, 0.05, "M_Joint")
        for i in range(6):
            box(mb, fr @ Matrix.Translation((0, -0.2 + i * 0.08, 0)), 0.34, 0.025, 0.04, 0.07, "M_Metal")
    # caixa utilitária + tubos
    fr = radial(205.0, R, FLOOR_Z + 0.75)
    box(mb, fr, 0.55, 0.7, -0.02, 0.22, "M_Metal")
    box(mb, fr @ Matrix.Translation((0, 0.25, 0)), 0.58, 0.08, 0.0, 0.24, "M_Trim")
    box(mb, fr @ Matrix.Translation((0.12, -0.12, 0)), 0.14, 0.14, 0.2, 0.25, "M_Joint")
    for zz, rr in ((FLOOR_Z + 0.32, 0.045), (FLOOR_Z + 0.44, 0.035)):
        n = 14
        a0, a1 = 152.0, 238.0
        for i in range(n):
            t0 = a0 + (a1 - a0) * i / n
            t1 = a0 + (a1 - a0) * (i + 1) / n
            p0 = Vector((math.cos(math.radians(t0)), math.sin(math.radians(t0)), 0)) * (R + 0.09)
            p1 = Vector((math.cos(math.radians(t1)), math.sin(math.radians(t1)), 0)) * (R + 0.09)
            p0.z = p1.z = zz
            fr2 = frame(p0, p1 - p0)
            prism(mb, fr2, circle(rr, 8), 0, (p1 - p0).length, "M_Metal", caps=False)
        for t in (160.0, 190.0, 220.0):
            box(mb, radial(t, R, zz), 0.06, 0.12, -0.01, 0.15, "M_Joint")
    # tubo vertical subindo até a faixa
    p = radial(238.0, R + 0.09, 0).translation
    prism(mb, frame(Vector((p.x, p.y, FLOOR_Z + 0.32)), UP), circle(0.045, 8), 0, WALL_HEIGHT - 0.5, "M_Metal")


def build_interior(mb):
    ri = R - WALL_THICK
    prism(mb, frame(Vector((0, 0, FLOOR_Z - 0.15)), UP), circle(ri + 0.01, 64), 0, 0.15, "M_Joint")
    arc_band(mb, 1.0, 1.15, FLOOR_Z, FLOOR_Z + 0.006, 0, 360, "M_Trim")
    arc_band(mb, ri - 0.5, ri - 0.35, FLOOR_Z, FLOOR_Z + 0.006, 0, 360, "M_Metal")


def build_legs(mb):
    for k in range(LEG_COUNT):
        th = LEG_ANGLE_OFFSET + k * 360 / LEG_COUNT
        t = math.radians(th)
        d = Vector((math.cos(t), math.sin(t), 0))
        top = d * (R - 0.02) + Vector((0, 0, FLOOR_Z - 0.05))
        foot = d * (R + 0.95) + Vector((0, 0, 0.22))
        # suporte no casco
        box(mb, radial(th, R - 0.28, FLOOR_Z - 0.08), 0.34, 0.36, 0, 0.32, "M_Joint")
        box(mb, radial(th, R - 0.28, FLOOR_Z - 0.08), 0.36, 0.08, 0.05, 0.34, "M_Trim")
        piston_leg(mb, top, foot, d)
        # pilar curto sob o deck
        pc = d * (R - 1.3)
        box(mb, frame(Vector((pc.x, pc.y, 0)), UP, d), 0.4, 0.4, 0, 0.06, "M_Metal")
        prism(mb, frame(Vector((pc.x, pc.y, 0.06)), UP), circle(0.09, 8), 0, FLOOR_Z - 0.2, "M_Joint")
        prism(mb, frame(Vector((pc.x, pc.y, 0.25)), UP), circle(0.1, 8), 0, 0.08, "M_Trim")


# ---------------------------------------------------------------- montagem
def build():
    """Monta o módulo na cena atual (materiais já criados). Retorna o empty raiz."""
    shell, inner, bolts, glass, legs, details = MB(), MB(), MB(), MB(), MB(), MB()
    top_hole = 10.0
    panels = build_dome(shell, inner, bolts, top_hole)
    build_trims(details, bolts)
    build_windows(details, glass, bolts)
    hatches = []
    build_ports(details, bolts, hatches)
    build_skylight(details, glass)
    build_roof_details(details, glass)
    build_wall_details(details, bolts)
    interior = MB()
    build_interior(interior)
    build_legs(legs)

    # tomada de energia (D40): caixa externa na parede baixa, a 225° (entre as portas S e W, longe de janelas)
    t = math.radians(225.0)
    d = Vector((math.cos(t), math.sin(t), 0))
    power = power_socket(details, d * R + Vector((0, 0, 1.5)), d)
    wall = build_wall()
    o_shell = shell.build("Dome")
    o_det = details.build("Details", merge=False)
    o_bolts = bolts.build("Bolts", merge=False)
    body = join([wall, o_shell, o_det, o_bolts], "Shell")
    o_glass = glass.build("Windows", merge=False)
    o_int = inner.build("InteriorDome")
    o_floor = interior.build("Floor", merge=False)
    o_interior = join([o_floor, o_int], "Interior")
    o_legs = legs.build("Legs", merge=False)

    root = root_empty("domo_pequeno")
    for o in [body, o_glass, o_interior, o_legs] + hatches:
        finish(o, 8 if o is body else 35, recalc=o is not o_interior)  # 8°: facetas do domo marcadas
        o.parent = root
    # sockets: +Z local aponta pra fora, +Y local pra cima
    face = R + 0.48
    for name, th in PORT_ANGLES.items():
        empty("Socket_" + name, radial(th, face, PORT_Z), root)
    empty("Socket_Floor", Matrix.Identity(4), root)
    empty("Socket_Power", power, root)
    root["panels"] = panels
    return root


def main():
    reset_scene()
    root = build()
    tris, _ = tri_report("domo_pequeno")
    print(f"[domo_pequeno] painéis do domo: {root['panels']}")
    root["triangles"] = tris
    export(BLEND_OUT, FBX_OUT)
    print("[domo_pequeno] salvo:", BLEND_OUT, FBX_OUT)


if __name__ == "__main__":
    main()
