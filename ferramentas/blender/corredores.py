"""Kit de corredores da base modular (D21) — modelagem procedural no Blender.

Uso (da raiz do repo):
    blender -b --python ferramentas/blender/corredores.py                  # todas as peças, só .blend
    blender -b --python ferramentas/blender/corredores.py -- hub_T         # só algumas
    blender -b --python ferramentas/blender/corredores.py -- --fbx         # versão final: também FBX no Unity

Gera, por peça:
    ferramentas/blender/saida/<peca>.blend
    Unity/Assets/Art/Base/<peca>.fbx

Convenções (iguais ao domo_pequeno): metros, +Z pra cima, origem no plano de apoio
dos pés; eixo dos tubos ao longo de X a PORT_Z (1,85 m); sockets Socket_A/B/... no
centro da face da flange, +Z local pra fora, +Y local pra cima.
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit_comum import power_socket  # noqa: E402
from kit_comum import (FBX_DIR, FLANGE_R, MB, PORT_OD, PORT_Z, SAIDA, UP, bar, bolt, boolean, box,  # noqa: E402
                       circle, empty, export, finish, frame, hatch, join, lathe, piston_leg, prism, radial,
                       reset_scene, ring, root_empty, socket_frame, tri_report)

# ---------------------------------------------------------------- parâmetros
R_OUT = PORT_OD / 2       # 1,25: crista da corrugação / casco liso
R_VALLEY = 1.205          # vale da corrugação
R_IN = 1.12               # forro interno
R_OPEN = 1.11             # vão livre nas faces (igual ao colar do módulo)
CORR_PITCH = 0.18         # passo da corrugação
WALK_Y = -0.95            # piso de grade, relativo ao eixo -> 0,90 m do chão
FL_DEPTH = 0.62           # profundidade da flange (face -> anel traseiro)
SEGS = 32
SHORT_L, LONG_L = 3.0, 6.0
RAMP_L, RAMP_DEG, RAMP_COLLAR = 6.4, 12.0, 0.85
HUB_R = 1.8               # raio do tambor do hub (Ø 3,6 m)
HUB_Z0, HUB_Z1 = 0.55, 3.3
HUB_FACE = 2.4            # distância centro -> face da flange do hub
HUB_PORTS = {"hub_L": [0, 90], "hub_T": [0, 90, 180], "hub_X": [0, 90, 180, 270]}
AIRLOCK_L = 3.0
X_AXIS = Vector((1, 0, 0))
T = Matrix.Translation


def tube_frame(origin, direction=X_AXIS):
    """Frame do tubo: Z local = eixo, X local = lado (+Y mundo), Y local = cima."""
    return frame(Vector(origin), direction)


def at(fr, x, y, s):
    return fr @ Vector((x, y, s))


# ---------------------------------------------------------------- partes de tubo
def shell_tube(mb, fr, s0, s1, corrugated=True):
    """Casco fechado (forro + externo) entre s0 e s1. Ordem do perfil = normais pra fora
    do sólido (o boolean EXACT depende disso)."""
    if corrugated:
        n = max(2, 2 * round((s1 - s0) / CORR_PITCH))
        outer = [(R_OUT if i % 2 == 0 else R_VALLEY, s0 + (s1 - s0) * i / n) for i in range(n + 1)]
    else:
        outer = [(R_OUT, s0), (R_OUT, s1)]
    prof = [(R_IN, s0), (R_IN, s1)] + outer[::-1]
    out_mat = "M_Panel" if not corrugated else "M_Metal"
    # forro bege (painéis), fora metal corrugado ou painel
    mats = ["M_Panel", "M_Joint"] + [out_mat] * (len(outer) - 1) + ["M_Joint"]
    lathe(mb, prof, out_mat, segs=SEGS, closed=True, fr=fr, seg_mats=mats)


def radial_frame(fr, ang_deg, r, s):
    """Frame na superfície do tubo: Z = radial pra fora, Y = ao longo do eixo."""
    a = math.radians(ang_deg)
    p = at(fr, r * math.cos(a), r * math.sin(a), s)
    n = fr.to_3x3() @ Vector((math.cos(a), math.sin(a), 0))
    return frame(p, n, fr.col[2].xyz)


def flange(sh, inner, bolts, fr, s_face, dirn):
    """Flange da ponta: placa amarela na face (casa com a do módulo), colar metálico,
    anel traseiro, presilhas, parafusos, luz ciano no topo; por dentro anel e luz."""
    def S(d):
        return s_face - dirn * d

    def rg(mb, r0, r1, d0, d1, mat, **kw):
        a, b = sorted((S(d0), S(d1)))
        ring(mb, fr, r0, r1, a, b, mat, **kw)

    rg(sh, R_OPEN, FLANGE_R, 0.0, 0.12, "M_Trim")
    rg(sh, R_OPEN, 1.31, 0.12, 0.50, "M_Metal")
    rg(sh, 1.30, 1.335, 0.26, 0.36, "M_Joint")
    rg(sh, R_OPEN, 1.37, 0.50, FL_DEPTH, "M_Trim")
    for k in range(8):
        f2 = radial_frame(fr, 22.5 + 45 * k, 1.30, S(0.31))
        box(sh, f2, 0.17, 0.60, 0.0, 0.09, "M_Joint")
        bolt(bolts, f2 @ Vector((0, 0.18, 0.09)), f2.col[2].xyz, r=0.025, h=0.02)
    # parafusos na traseira da placa da face e no anel traseiro
    for p in circle(1.345, 12, math.pi / 12):
        bolt(bolts, at(fr, p[0], p[1], S(0.12)), fr.col[2].xyz * -dirn, r=0.022, h=0.016)
    for p in circle(1.30, 12):
        bolt(bolts, at(fr, p[0], p[1], S(FL_DEPTH)), fr.col[2].xyz * -dirn, r=0.022, h=0.016)
    # luz ciano no topo do colar
    box(sh, radial_frame(fr, 90, 1.30, S(0.31)), 0.12, 0.34, 0.0, 0.035, "M_Glass")
    # por dentro: arco amarelo e faixa de luz (abertos embaixo, acima do piso)
    rg(inner, 1.02, 1.105, 0.52, FL_DEPTH, "M_Trim", a0=-55, a1=235, segs=20)
    rg(inner, 1.075, 1.105, 0.30, 0.40, "M_Light", a0=-45, a1=225, segs=20)


def mid_ring(sh, bolts, fr, s):
    ring(sh, fr, 1.19, 1.30, s - 0.12, s + 0.12, "M_Trim")
    ring(sh, fr, 1.29, 1.315, s - 0.04, s + 0.04, "M_Joint")
    for k in range(12):
        for ds in (-0.08 if k % 2 else 0.08,):
            f2 = radial_frame(fr, 15 + 30 * k, 1.30, s + ds)
            bolt(bolts, f2.translation, f2.col[2].xyz, r=0.02, h=0.015)
    box(sh, radial_frame(fr, 90, 1.30, s), 0.1, 0.16, 0.0, 0.03, "M_Glass")


def walkway(inner, fr, s0, s1):
    """Piso de grade: chapa escura + barras, rodapés com filetes de luz."""
    y = WALK_Y
    box(inner, fr @ T((0, y - 0.05, 0)), 1.2, 0.1, s0, s1, "M_Joint")
    for i in range(9):
        x = -0.48 + i * 0.12
        box(inner, fr @ T((x, y + 0.012, 0)), 0.022, 0.024, s0, s1, "M_Metal")
    n = max(1, int((s1 - s0) / 0.22))
    for i in range(n + 1):
        s = s0 + (s1 - s0) * i / n
        box(inner, fr @ T((0, y + 0.008, 0)), 1.06, 0.016, s - 0.014, s + 0.014, "M_Metal")
    for side in (-1, 1):
        box(inner, fr @ T((side * 0.58, y + 0.05, 0)), 0.06, 0.12, s0, s1, "M_Joint")
        k = int((s1 - s0) / 0.9)
        for i in range(k):
            s = s0 + (s1 - s0) * (i + 0.5) / k
            box(inner, fr @ T((side * 0.545, y + 0.06, 0)), 0.012, 0.03, s - 0.2, s + 0.2, "M_Light")


def rails(inner, fr, s0, s1):
    for side in (-1, 1):
        x, y = side * 0.97, -0.05
        bar(inner, at(fr, x, y, s0), at(fr, x, y, s1), 0.032, "M_Trim", n=8)
        n = max(1, round((s1 - s0) / 1.2))
        for i in range(n + 1):
            s = s0 + (s1 - s0) * i / n
            bar(inner, at(fr, x, y, s), at(fr, side * 1.08, y - 0.12, s), 0.018, "M_Trim", n=6)
            box(inner, fr @ T((side * 1.1, y - 0.14, 0)), 0.04, 0.14, s - 0.05, s + 0.05, "M_Joint")


def ceiling(inner, fr, s0, s1):
    """Canos/cabos no teto, presilhas e painéis de luz."""
    for side in (-1, 1):
        for ang, r, rr, mat in ((36, 1.075, 0.028, "M_Metal"), (43, 1.08, 0.02, "M_Joint"), (50, 1.075, 0.024, "M_Metal")):
            a = math.radians(90 - side * ang)
            bar(inner, at(fr, r * math.cos(a), r * math.sin(a), s0), at(fr, r * math.cos(a), r * math.sin(a), s1), rr, mat, n=8)
        n = max(1, round((s1 - s0) / 1.2))
        for i in range(n + 1):
            s = s0 + (s1 - s0) * i / n
            a0, a1 = (90 - 64, 90 - 32) if side > 0 else (90 + 32, 90 + 64)
            ring(inner, fr, 1.03, 1.115, s - 0.03, s + 0.03, "M_Joint", segs=4, a0=a0, a1=a1)
    n = max(1, round((s1 - s0) / 1.5))
    for i in range(n):
        s = s0 + (s1 - s0) * (i + 0.5) / n
        box(inner, fr @ T((0, 1.09, 0)), 0.24, 0.05, s - 0.34, s + 0.34, "M_Trim")
        box(inner, fr @ T((0, 1.062, 0)), 0.17, 0.012, s - 0.3, s + 0.3, "M_Light")


# faixas angulares das janelas laterais (tubo com janelas): as costuras do forro não passam na frente delas
WINDOW_GAPS = ((-10.0, 26.0), (154.0, 190.0))


def liner_seams(inner, fr, s0, s1, step=1.0, windows=False):
    n = max(1, round((s1 - s0) / step))
    arcs = [(-55.0, 235.0)]
    if windows:
        arcs = [(-55.0, WINDOW_GAPS[0][0]), (WINDOW_GAPS[0][1], WINDOW_GAPS[1][0]), (WINDOW_GAPS[1][1], 235.0)]
    for i in range(1, n):
        s = s0 + (s1 - s0) * i / n
        for a0, a1 in arcs:
            ring(inner, fr, 1.095, 1.118, s - 0.015, s + 0.015, "M_Joint", segs=max(3, round((a1 - a0) / 12)), a0=a0, a1=a1)


def wall_panels(inner, fr, s0, s1):
    """Costuras longitudinais do forro e grelhas de ventilação baixas (como corr_03)."""
    for ang in (22, 158, -28, 208):
        f2 = radial_frame(fr, ang, R_IN, (s0 + s1) / 2)
        box(inner, f2, 0.03, s1 - s0 - 0.1, -0.014, 0.0, "M_Joint")
    n = max(1, round((s1 - s0) / 2.0))
    for i in range(n):
        s = s0 + (s1 - s0) * (i + 0.5) / n
        for ang in (-40, 220):
            f2 = radial_frame(fr, ang, R_IN, s)
            box(inner, f2, 0.26, 0.36, -0.03, 0.0, "M_Joint")
            for k in range(5):
                box(inner, f2 @ T((0, -0.14 + k * 0.07, 0)), 0.22, 0.02, -0.045, -0.025, "M_Metal")


def tube_interior(inner, fr, s0, s1, windows=False):
    wall_panels(inner, fr, s0 + 0.6, s1 - 0.6)
    walkway(inner, fr, s0, s1)
    rails(inner, fr, s0 + 0.15, s1 - 0.15)
    ceiling(inner, fr, s0, s1)
    liner_seams(inner, fr, s0, s1, windows=windows)


def tube_leg(mb, fr, s, ground_z=0.0):
    """Cavalete: berço sob o tubo + dois pistões abertos pros lados, até ground_z."""
    c = at(fr, 0, -R_OUT, s)
    ax = fr.col[2].xyz
    side = fr.col[0].xyz
    box(mb, frame(c, UP, ax), 1.0, 0.36, -0.16, 0.05, "M_Joint")
    box(mb, frame(c, UP, ax), 1.04, 0.08, -0.12, 0.0, "M_Trim")
    for sg in (-1, 1):
        top = c + side * sg * 0.4 - UP * 0.1
        foot = Vector((top.x, top.y, ground_z + 0.22)) + side * sg * 0.32
        piston_leg(mb, top, foot, side * sg)


# ---------------------------------------------------------------- peças
class Piece:
    """Acumuladores de malha de uma peça + finalização padrão."""

    def __init__(self, name):
        self.name = name
        self.sh, self.inner, self.bolts, self.glass, self.legs = MB(), MB(), MB(), MB(), MB()
        self.body = MB()     # sólido único que recebe os recortes (tubo de painéis / tambor do hub)
        self.extra = []      # objetos já prontos (tampas, portas)
        self.sockets = []    # (nome, matriz)
        self.cuts = None     # MB de recortes (boolean) do casco

    def done(self, shell_angle=35):
        sh = self.sh.build("Shell")
        parts = [sh, self.bolts.build("Bolts", merge=False)]
        if self.body.v:
            body = self.body.build("Body")
            if self.cuts is not None:
                boolean(body, self.cuts)
            parts.append(body)
        sh = join(parts, "Shell")
        objs = [(sh, shell_angle), (self.inner.build("Interior", merge=False), 35),
                (self.legs.build("Legs", merge=False), 35)]
        if self.glass.v:
            objs.append((self.glass.build("Windows", merge=False), 35))
        objs += [(o, 35) for o in self.extra]
        root = root_empty(self.name)
        for o, ang in objs:
            finish(o, ang, recalc=True)
            o.parent = root
        for n, m in self.sockets:
            empty(n, m, root)
        empty("Socket_Floor", Matrix.Identity(4), root)
        return root


def build_tube(name, L, windows=False):
    p = Piece(name)
    fr = tube_frame((0, 0, PORT_Z))
    h = L / 2
    shell_tube(p.body if windows else p.sh, fr, -h + 0.3, h - 0.3, corrugated=not windows)
    for dirn in (-1, 1):
        flange(p.sh, p.inner, p.bolts, fr, dirn * h, dirn)
    tube_interior(p.inner, fr, -h + 0.05, h - 0.05, windows=windows)
    legs_s = [-0.85, 0.85] if L <= 3.5 else [-1.6, 1.6]
    for s in legs_s:
        if not windows:
            mid_ring(p.sh, p.bolts, fr, s)
        tube_leg(p.legs, fr, s)
    if windows:
        window_band(p, fr, L)
    p.sockets = [("Socket_A", socket_frame(fr, -h, -1)), ("Socket_B", socket_frame(fr, h, 1))]
    return p.done(35)


def octagon(w, h, c):
    return [(-w / 2 + c, -h / 2), (w / 2 - c, -h / 2), (w / 2, -h / 2 + c), (w / 2, h / 2 - c),
            (w / 2 - c, h / 2), (-w / 2 + c, h / 2), (-w / 2, h / 2 - c), (-w / 2, -h / 2 + c)]


def window_band(p, fr, L):
    """Tubo de painéis: costuras, faixas horizontais, 5 janelas de cada lado."""
    n_win, w, hgt, yc = 5, 0.62, 0.44, 0.15
    usable = L - 2 * 0.85
    ss = [-usable / 2 + usable * (i + 0.5) / n_win for i in range(n_win)]
    p.cuts = MB()
    for s in ss:
        prism(p.cuts, frame(at(fr, 0, yc, s), fr.col[0].xyz, fr.col[1].xyz), octagon(w, hgt, 0.11), -1.6, 1.6, "M_Joint")
        for side in (-1, 1):
            f2 = frame(at(fr, side * 1.15, yc, s), fr.col[0].xyz * side, fr.col[1].xyz)
            prism(p.sh, f2, octagon(w + 0.18, hgt + 0.18, 0.15), 0.0, 0.16, "M_Joint", inner=octagon(w, hgt, 0.11))
            prism(p.glass, f2, octagon(w, hgt, 0.11), 0.02, 0.035, "M_Glass")
            prism(p.inner, frame(at(fr, side * 1.04, yc, s), fr.col[0].xyz * side, fr.col[1].xyz),
                  octagon(w + 0.14, hgt + 0.14, 0.14), 0.0, 0.1, "M_Trim", inner=octagon(w, hgt, 0.11))
            for q in octagon(w + 0.1, hgt + 0.1, 0.13)[::2]:
                bolt(p.bolts, f2 @ Vector((q[0], q[1], 0.16)), f2.col[2].xyz, r=0.018, h=0.012)
    # costuras verticais (anéis) entre janelas e faixas horizontais
    seams = [-L / 2 + 0.75] + [(a + b) / 2 for a, b in zip(ss, ss[1:])] + [L / 2 - 0.75]
    for s in seams:
        ring(p.sh, fr, 1.24, 1.262, s - 0.025, s + 0.025, "M_Joint")
        for k in range(16):
            f2 = radial_frame(fr, k * 22.5 + 11.25, 1.262, s)
            bolt(p.bolts, f2.translation, f2.col[2].xyz, r=0.018, h=0.012)
    for ang in (31, -17, 149, 197, 90, 270):
        f2 = radial_frame(fr, ang, 1.248, 0)
        box(p.sh, f2, 0.05, L - 1.3, 0.0, 0.014, "M_Joint")
    # faixa amarela fina no topo (como as presilhas do módulo)
    for s in seams[1:-1]:
        box(p.sh, radial_frame(fr, 90, 1.25, s), 0.5, 0.16, 0.0, 0.03, "M_Trim")


def build_ramp():
    p = Piece("tubo_rampa")
    h, c = RAMP_L / 2, RAMP_COLLAR
    rise = (RAMP_L - 2 * c) * math.tan(math.radians(RAMP_DEG))
    zA, zB = PORT_Z + rise, PORT_Z           # A = ponta alta (-X), B = ponta baixa (+X)
    fA, fB = tube_frame((0, 0, zA)), tube_frame((0, 0, zB))
    K1, K2 = Vector((-h + c, 0, zA)), Vector((h - c, 0, zB))
    d = (K2 - K1).normalized()
    Ls = (K2 - K1).length
    fI = tube_frame((K1 + K2) / 2, d)
    # colares retos (sockets horizontais) + trecho inclinado
    shell_tube(p.sh, fA, -h + 0.3, -h + c + 0.12)
    shell_tube(p.sh, fB, h - c - 0.12, h - 0.3)
    shell_tube(p.sh, fI, -Ls / 2 - 0.05, Ls / 2 + 0.05)
    flange(p.sh, p.inner, p.bolts, fA, -h, -1)
    flange(p.sh, p.inner, p.bolts, fB, h, 1)
    # joelhos: anel na bissetriz cobre a emenda reta/inclinada
    for K, dd in ((K1, (X_AXIS + d).normalized()), (K2, (X_AXIS + d).normalized())):
        fk = tube_frame(K, dd)
        ring(p.sh, fk, 1.17, 1.33, -0.17, 0.17, "M_Trim")
        ring(p.sh, fk, 1.32, 1.35, -0.05, 0.05, "M_Joint")
        for q in circle(1.33, 14):
            n = fk.to_3x3() @ Vector((q[0], q[1], 0)).normalized()
            bolt(p.bolts, at(fk, q[0], q[1], 0.1), n, r=0.02, h=0.015)
        box(p.sh, radial_frame(fk, 90, 1.33, 0), 0.1, 0.16, 0.0, 0.03, "M_Glass")
    # interior: piso reto nos colares, inclinado no meio
    tube_interior(p.inner, fA, -h + 0.05, -h + c + 0.08)
    tube_interior(p.inner, fB, h - c - 0.08, h - 0.05)
    walkway(p.inner, fI, -Ls / 2 + 0.02, Ls / 2 - 0.02)
    rails(p.inner, fI, -Ls / 2 + 0.1, Ls / 2 - 0.1)
    ceiling(p.inner, fI, -Ls / 2, Ls / 2)
    liner_seams(p.inner, fI, -Ls / 2, Ls / 2)
    # pernas até o chão baixo (z = 0): a do lado alto é mais comprida
    for s in (-Ls * 0.3, Ls * 0.3):
        tube_leg(p.legs, fI, s)
    p.sockets = [("Socket_A", socket_frame(fA, -h, -1)), ("Socket_B", socket_frame(fB, h, 1))]
    root = p.done(35)
    root["rise"] = rise
    return root


PORT_GAP_DEG = 46.0        # meia-abertura angular do colar no tambor (asin(R_OUT / HUB_R) + folga)


def ang_dist(a, b):
    return abs((a - b + 180.0) % 360.0 - 180.0)


def near_port(th, ports, gap):
    return any(ang_dist(th, q) < gap for q in ports)


def arcs_between(ports, gap):
    """Arcos (a0, a1) em graus que contornam o tambor sem passar pelas portas."""
    ps = sorted(ports)
    arcs = []
    for i, q in enumerate(ps):
        nxt = ps[(i + 1) % len(ps)] + (360.0 if i + 1 == len(ps) else 0.0)
        if nxt - q > 2 * gap:
            arcs.append((q + gap, nxt - gap))
    return arcs


def build_hub(name):
    p = Piece(name)
    ports = HUB_PORTS[name]
    up = frame(Vector((0, 0, 0)), UP)
    ri = HUB_R - 0.12
    # tambor (anel fechado) com furos das portas
    lathe(p.body, [(ri, HUB_Z0), (ri, HUB_Z1), (HUB_R, HUB_Z1), (HUB_R, HUB_Z0)], "M_Panel", segs=32, closed=True)
    p.cuts = MB()
    for th in ports:
        prism(p.cuts, radial(th, 0.6, PORT_Z), circle(R_OPEN + 0.005, SEGS), 0, 1.6, "M_Joint")
    # colares das portas (cortados por dentro do tambor) + flanges
    collars = MB()
    for th in ports:
        fr = radial(th, 0, PORT_Z)
        prism(collars, fr, circle(R_OUT, SEGS), 1.1, HUB_FACE - 0.1, "M_Panel", inner=circle(R_OPEN, SEGS))
        flange(p.sh, p.inner, p.bolts, fr, HUB_FACE, 1)
        p.sockets.append(("Socket_" + "ABCD"[ports.index(th)], socket_frame(fr, HUB_FACE, 1)))
        p.extra.append(hatch(fr, HUB_FACE, "Hatch_" + "ABCD"[ports.index(th)], segs=24))
    co = collars.build("Collars")
    inside = MB()
    prism(inside, up, circle(ri, 32), HUB_Z0 - 0.5, HUB_Z1 + 0.5, "M_Joint")
    boolean(co, inside, self_inter=True)
    # faixas: amarela no topo, escura + amarela segmentada na base, emendas verticais
    ring(p.sh, up, HUB_R - 0.02, HUB_R + 0.06, HUB_Z1 - 0.2, HUB_Z1 - 0.04, "M_Trim", segs=32)
    ring(p.sh, up, HUB_R - 0.03, HUB_R + 0.05, HUB_Z1 - 0.04, HUB_Z1 + 0.06, "M_Joint", segs=32)
    ring(p.sh, up, HUB_R - 0.03, HUB_R + 0.06, HUB_Z0, HUB_Z0 + 0.14, "M_Trim", segs=32)
    ring(p.sh, up, HUB_R - 0.4, HUB_R - 0.1, HUB_Z0 - 0.15, HUB_Z0, "M_Joint", segs=32)
    # emenda horizontal: só entre as portas (cruzava o vão e aparecia por dentro como uma moldura)
    for a0, a1 in arcs_between(ports, PORT_GAP_DEG):
        ring(p.sh, up, HUB_R - 0.01, HUB_R + 0.012, HUB_Z1 - 0.75, HUB_Z1 - 0.72, "M_Joint", segs=12, a0=a0, a1=a1)
    for k in range(16):
        th = k * 22.5 + 11.25
        f2 = radial(th, HUB_R + 0.06, HUB_Z1 - 0.12)
        box(p.sh, f2, 0.22, 0.05, 0.0, 0.02, "M_Glass" if k % 2 == 0 else "M_Joint")
    for th in range(0, 360, 90):
        f2 = radial(th + 45, HUB_R, (HUB_Z0 + HUB_Z1) / 2)
        box(p.sh, f2, 0.16, HUB_Z1 - HUB_Z0 - 0.4, -0.02, 0.05, "M_Joint")
        for i in range(6):
            zz = HUB_Z0 + 0.4 + i * (HUB_Z1 - HUB_Z0 - 0.8) / 5
            g = radial(th + 45, HUB_R + 0.05, zz)
            bolt(p.bolts, g.translation, g.col[2].xyz, r=0.022)
        for dth in (-22, 22):  # emendas finas dos painéis (fora do vão das portas)
            if near_port(th + 45 + dth, ports, PORT_GAP_DEG):
                continue
            box(p.sh, radial(th + 45 + dth, HUB_R, (HUB_Z0 + HUB_Z1) / 2 + 0.25), 0.035, HUB_Z1 - HUB_Z0 - 0.9, -0.01, 0.012, "M_Joint")
    for k in range(48):
        g = radial(k * 7.5 + 3.75, HUB_R + 0.06, HUB_Z1 - 0.12)
        if k % 4 == 1:
            bolt(p.bolts, g.translation, g.col[2].xyz, r=0.018, h=0.012)
    # telhado: cone baixo + claraboia com anel amarelo e vidro
    z1 = HUB_Z1 + 0.06
    lathe(p.sh, [(HUB_R + 0.02, z1), (0.98, z1 + 0.28), (0.98, z1 + 0.2), (ri, z1 - 0.06)], "M_Panel", segs=32, closed=True)
    ring(p.sh, up, 0.72, 1.0, z1 + 0.24, z1 + 0.4, "M_Trim", segs=32)
    ring(p.sh, up, 0.7, 0.76, z1 + 0.4, z1 + 0.46, "M_Joint", segs=32)
    lathe(p.glass, [(0.0, z1 + 0.64), (0.32, z1 + 0.62), (0.58, z1 + 0.54), (0.72, z1 + 0.42), (0.72, z1 + 0.3), (0.0, z1 + 0.3)],
          "M_Glass", segs=32, closed=True)
    for k in range(8):
        a = math.radians(k * 45)
        p0 = Vector((0.7 * math.cos(a), 0.7 * math.sin(a), z1 + 0.45))
        p1 = Vector((0.0, 0.0, z1 + 0.66))
        bar(p.sh, p0, p1, 0.022, "M_Joint", n=6)
    for q in circle(0.86, 16, math.pi / 16):
        bolt(p.bolts, Vector((q[0], q[1], z1 + 0.4)), UP, r=0.02, h=0.015)
    # base: chapa inferior
    prism(p.sh, up, circle(HUB_R - 0.1, 32), HUB_Z0 - 0.2, HUB_Z0 - 0.15, "M_Joint")
    # interior: piso de grade (0,90 m), anel amarelo, forro do teto com luz
    prism(p.inner, up, circle(ri, 32), PORT_Z + WALK_Y - 0.12, PORT_Z + WALK_Y - 0.02, "M_Joint")
    zf = PORT_Z + WALK_Y
    for r0 in (0.35, 0.7, 1.05, 1.4):
        ring(p.inner, up, r0, r0 + 0.025, zf - 0.03, zf, "M_Metal", segs=24)
    for k in range(12):
        a = math.radians(k * 30)
        box(p.inner, frame(Vector((0.95 * math.cos(a), 0.95 * math.sin(a), zf - 0.015)), UP,
                           Vector((math.cos(a), math.sin(a), 0))), 0.02, 1.3, -0.015, 0.0, "M_Metal")
    ring(p.inner, up, 0.86, 0.96, zf, zf + 0.004, "M_Trim", segs=32)
    ring(p.inner, up, 0.76, ri, HUB_Z1 - 0.1, HUB_Z1 - 0.06, "M_Panel", segs=32)
    ring(p.inner, up, 1.15, 1.25, HUB_Z1 - 0.12, HUB_Z1 - 0.1, "M_Light", segs=32)
    ring(p.inner, up, 0.72, 0.78, HUB_Z1 - 0.12, z1 + 0.3, "M_Trim", segs=32)
    # luzes ciano verticais nas paredes internas, entre as portas
    for th in range(45, 360, 90):
        box(p.inner, radial(th + 180, -ri + 0.01, PORT_Z), 0.08, 0.5, 0.0, 0.03, "M_Glass")
    # pernas (entre as portas)
    for k in range(4):
        th = 45 + 90 * k
        t = math.radians(th)
        d = Vector((math.cos(t), math.sin(t), 0))
        box(p.legs, radial(th, HUB_R - 0.25, HUB_Z0 - 0.1), 0.34, 0.36, 0, 0.3, "M_Joint")
        box(p.legs, radial(th, HUB_R - 0.25, HUB_Z0 - 0.1), 0.36, 0.08, 0.05, 0.32, "M_Trim")
        piston_leg(p.legs, d * (HUB_R - 0.05) + Vector((0, 0, HUB_Z0 - 0.12)), d * (HUB_R + 0.8) + Vector((0, 0, 0.22)), d)
    root = p.done(35)
    co.parent = None
    shell = [o for o in root.children if o.name.startswith("Shell")][0]
    finish(co, 35, recalc=True)
    join([shell, co], shell.name)
    return root


def hazard_ring(mb, fr, r0, r1, z0, z1, n=24, skew=8.0):
    for k in range(n):
        a0 = 360.0 * k / n
        a1 = a0 + 360.0 / n
        pts = []
        for r, a in ((r0, a0), (r1, a0 + skew), (r1, a1 + skew), (r0, a1)):
            t = math.radians(a)
            pts.append((r * math.cos(t), r * math.sin(t)))
        prism(mb, fr, pts, z0, z1, "M_Trim" if k % 2 == 0 else "M_Joint")


DOOR_R, HINGE_X = 0.82, 0.72


def door_mesh(mb, fr):
    """Folha da antepara (no frame da porta fechada)."""
    prism(mb, fr, circle(DOOR_R, 40), -0.13, -0.05, "M_Panel", inner=circle(0.2, 40))  # mesmo nº de vértices
    for z0, z1 in ((-0.145, -0.13), (-0.05, -0.035)):  # nervuras e aros nas duas faces
        for k in range(8):
            a = k * math.pi / 4
            f2 = fr @ Matrix.Rotation(a, 4, "Z")
            box(mb, f2 @ T((0.52, 0, 0)), 0.56, 0.05, z0, z1, "M_Joint")
        prism(mb, fr, circle(DOOR_R - 0.02, 40), z0, z1, "M_Joint", inner=circle(DOOR_R - 0.07, 40))
    prism(mb, fr, circle(0.26, 8, math.pi / 8), -0.16, -0.02, "M_Joint", inner=circle(0.17, 8, math.pi / 8))
    prism(mb, fr, circle(0.18, 8, math.pi / 8), -0.1, -0.08, "M_Glass")
    for x in (-0.5, 0.5):
        for z in (-0.16, -0.02):
            box(mb, fr @ T((x, 0, 0)), 0.05, 0.3, z - 0.02, z + 0.02, "M_Trim")
    for y in (-0.5, 0.5):  # dobradiças da folha
        box(mb, fr @ T((HINGE_X - 0.02, y, 0)), 0.1, 0.16, -0.12, -0.06, "M_Joint")


def build_antepara():
    """Antepara: moldura listrada + folha em 2 estados. Origem = socket onde encaixa
    (+Z = pra fora da peça dona; a porta fica atrás da face, dentro da flange)."""
    root = root_empty("antepara")
    I = Matrix.Identity(4)
    mold = MB()
    hazard_ring(mold, I, 0.88, 1.06, -0.16, -0.02)
    ring(mold, I, 0.84, 0.88, -0.17, -0.01, "M_Joint", segs=48)
    ring(mold, I, 1.06, R_OPEN - 0.003, -0.17, -0.01, "M_Joint", segs=48)
    for zf, n in ((-0.175, -1), (-0.005, 1)):
        for x in (-0.97, 0.97):
            box(mold, frame(Vector((x, 0, zf)), Vector((0, 0, n))), 0.05, 0.34, 0.0, 0.02, "M_Glass")
        box(mold, frame(Vector((0, 0.97, zf)), Vector((0, 0, n))), 0.34, 0.05, 0.0, 0.02, "M_Glass")
    for q in circle(0.97, 12, math.pi / 12):
        for zf, n in ((-0.17, -1), (-0.01, 1)):
            bolt(mold, Vector((q[0], q[1], zf)), Vector((0, 0, n)), r=0.018, h=0.012)
    for y in (-0.5, 0.5):  # dobradiças fixas
        box(mold, T((HINGE_X + 0.075, y, 0)), 0.05, 0.2, -0.165, -0.025, "M_Joint")
    dc, do = MB(), MB()
    door_mesh(dc, I)
    hinge = T((HINGE_X, 0, -0.09))
    door_mesh(do, hinge @ Matrix.Rotation(math.radians(-92), 4, "Y") @ hinge.inverted())
    objs = [mold.build("Antepara_Moldura"), dc.build("Antepara_Fechada"), do.build("Antepara_Aberta")]
    for o in objs:
        finish(o, 35, recalc=True)
        o.parent = root
    return root


def build_airlock():
    p = Piece("camara_de_ar")
    fr = tube_frame((0, 0, PORT_Z))
    h = AIRLOCK_L / 2
    shell_tube(p.sh, fr, -h + 0.3, h - 0.25, corrugated=False)
    flange(p.sh, p.inner, p.bolts, fr, -h, -1)
    # ponta externa: anel amarelo + tampa com vão de porta
    ring(p.sh, fr, R_IN, 1.36, h - 0.38, h - 0.26, "M_Trim")
    ring(p.sh, fr, R_IN, 1.30, h - 0.26, h - 0.12, "M_Metal")
    for q in circle(1.33, 16):
        bolt(p.bolts, at(fr, q[0], q[1], h - 0.38), -fr.col[2].xyz, r=0.022, h=0.016)
    cap = MB()
    prism(cap, fr, circle(R_OUT, SEGS), h - 0.14, h, "M_Panel")
    cap_ob = cap.build("Cap")
    dw, dh = 1.0, 1.85
    yc = WALK_Y + dh / 2
    cut = MB()
    box(cut, fr @ T((0, yc, 0)), dw, dh, h - 1.0, h + 0.5, "M_Joint")
    boolean(cap_ob, cut)
    # moldura amarela da porta + luzes ciano
    fo = fr @ T((0, yc, 0))
    for x in (-1, 1):
        box(p.sh, fo @ T((x * (dw / 2 + 0.07), 0, 0)), 0.14, dh + 0.28, h - 0.02, h + 0.1, "M_Trim")
        box(p.sh, fo @ T((x * (dw / 2 + 0.24), 0.1, 0)), 0.07, 0.8, h - 0.01, h + 0.03, "M_Glass")
    box(p.sh, fo @ T((0, dh / 2 + 0.07, 0)), dw + 0.28, 0.14, h - 0.02, h + 0.1, "M_Trim")
    box(p.sh, fo @ T((0, dh / 2 + 0.22, 0)), 0.5, 0.07, h - 0.01, h + 0.03, "M_Glass")
    door = MB()
    box(door, fo, dw, dh, h - 0.09, h - 0.04, "M_Metal")
    for i in range(3):
        box(door, fo @ T((0, -dh / 2 + 0.35 + i * 0.6, 0)), dw - 0.12, 0.05, h - 0.04, h - 0.02, "M_Joint")
    box(door, fo @ T((0, 0.45, 0)), 0.3, 0.42, h - 0.045, h - 0.035, "M_Glass")
    box(door, fo @ T((0.38, -0.05, 0)), 0.06, 0.3, h - 0.04, h + 0.0, "M_Trim")
    box(door, fo @ T((0, -dh / 2 + 0.06, 0)), dw - 0.04, 0.1, h - 0.04, h - 0.03, "M_Trim")
    p.extra.append(door.build("Porta_Externa", merge=False))
    # costuras do casco
    for s in (-0.25, 0.45):
        ring(p.sh, fr, 1.24, 1.262, s - 0.025, s + 0.025, "M_Joint")
    for ang in (31, 149, 90):
        box(p.sh, radial_frame(fr, ang, 1.248, 0.1), 0.05, 1.5, 0.0, 0.014, "M_Joint")
    tube_interior(p.inner, fr, -h + 0.05, h - 0.15)
    tube_leg(p.legs, fr, -0.2)
    # tomada de energia (D40) na lateral +Y, ~1,5 m do chão
    p.sockets.append(("Socket_Power", power_socket(p.sh, (0, 1.194, 1.5), (0, 1.194, 1.5 - PORT_Z))))
    # plataforma (topo no nível do piso, 0,90 m)
    x0, x1, yw = h, h + 2.4, 1.4
    zt = PORT_Z + WALK_Y
    gfr = frame(Vector((0, 0, 0)), UP)
    box(p.legs, T(((x0 + x1) / 2, 0, 0)), x1 - x0, 2 * yw, zt - 0.1, zt - 0.03, "M_Metal")
    for i in range(int((x1 - x0) / 0.12)):
        x = x0 + 0.06 + i * 0.12
        box(p.legs, T((x, 0, 0)), 0.02, 2 * yw - 0.1, zt - 0.03, zt, "M_Metal")
    for y in (-yw, yw):
        box(p.legs, T(((x0 + x1) / 2, y, 0)), x1 - x0, 0.08, zt - 0.22, zt, "M_Joint")
    box(p.legs, T((x1, 0, 0)), 0.08, 2 * yw, zt - 0.22, zt, "M_Joint")
    for x in (x0 + 0.15, x1 - 0.1):
        for y in (-yw + 0.1, yw - 0.1):
            box(p.legs, T((x, y, 0)), 0.14, 0.14, 0.1, zt - 0.2, "M_Joint")
            box(p.legs, T((x, y, 0)), 0.42, 0.42, 0.0, 0.1, "M_Metal")
    for y in (-yw + 0.1, yw - 0.1):
        bar(p.legs, (x0 + 0.15, y, 0.15), (x1 - 0.1, y, zt - 0.25), 0.03, "M_Metal", n=6)
        bar(p.legs, (x0 + 0.15, y, zt - 0.25), (x1 - 0.1, y, 0.15), 0.03, "M_Metal", n=6)
    # guarda-corpo amarelo (laterais + frente, vão da escada)
    rail_h = 1.0
    gap = 0.6
    runs = [((x0 + 0.1, -yw + 0.04), (x1 - 0.04, -yw + 0.04)), ((x0 + 0.1, yw - 0.04), (x1 - 0.04, yw - 0.04)),
            ((x1 - 0.04, -yw + 0.04), (x1 - 0.04, -gap)), ((x1 - 0.04, gap), (x1 - 0.04, yw - 0.04))]
    for (ax, ay), (bx, by) in runs:
        for zz in (zt + rail_h, zt + rail_h * 0.5):
            bar(p.legs, (ax, ay, zz), (bx, by, zz), 0.03, "M_Trim", n=8)
        L = math.hypot(bx - ax, by - ay)
        n = max(1, round(L / 1.0))
        for i in range(n + 1):
            t = i / n
            bar(p.legs, (ax + (bx - ax) * t, ay + (by - ay) * t, zt), (ax + (bx - ax) * t, ay + (by - ay) * t, zt + rail_h),
                0.03, "M_Trim", n=8)
    # escada descendo pra frente (+X)
    steps, rise_s, run = 5, zt / 5, 0.28
    for i in range(steps):
        z = zt - rise_s * (i + 1)
        x = x1 + run * i
        box(p.legs, T((x + run / 2 + 0.02, 0, 0)), run + 0.02, 2 * gap - 0.1, z - 0.04, z, "M_Metal")
        box(p.legs, T((x + run - 0.02, 0, 0)), 0.04, 2 * gap - 0.1, z - 0.005, z + 0.002, "M_Trim")
    xs = x1 + run * steps
    for y in (-gap + 0.02, gap - 0.02):
        a, b = Vector((x1, y, zt)), Vector((xs + 0.05, y, 0.235))  # base da longarina toca o chão
        prism(p.legs, frame(a, b - a, UP), [(-0.03, -0.2), (0.03, -0.2), (0.03, 0.0), (-0.03, 0.0)], 0, (b - a).length, "M_Joint")
        bar(p.legs, (x1 - 0.04, y, zt + rail_h), (xs, y, rail_h + 0.05), 0.03, "M_Trim", n=8)
        bar(p.legs, (xs, y, 0.0), (xs, y, rail_h + 0.05), 0.03, "M_Trim", n=8)
        bar(p.legs, (x1 - 0.04, y, zt + 0.5), (xs, y, 0.5), 0.025, "M_Trim", n=8)
    p.sockets.insert(0, ("Socket_A", socket_frame(fr, -h, -1)))
    root = p.done(35)
    shell = [o for o in root.children if o.name.startswith("Shell")][0]
    finish(cap_ob, 35, recalc=True)
    join([shell, cap_ob], shell.name)
    return root


PIECES = {
    "tubo_curto": lambda: build_tube("tubo_curto", SHORT_L),
    "tubo_longo": lambda: build_tube("tubo_longo", LONG_L),
    "tubo_janelas": lambda: build_tube("tubo_janelas", LONG_L, windows=True),
    "tubo_rampa": build_ramp,
    "hub_L": lambda: build_hub("hub_L"),
    "hub_T": lambda: build_hub("hub_T"),
    "hub_X": lambda: build_hub("hub_X"),
    "antepara": build_antepara,
    "camara_de_ar": build_airlock,
}


def build(name):
    """Monta a peça na cena atual (materiais já criados, com M_Light)."""
    return PIECES[name]()


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    fbx = "--fbx" in args  # FBX no Unity só na versão final aprovada
    names = [a for a in args if a != "--fbx"] or list(PIECES)
    summary = {}
    for name in names:
        reset_scene(light=True)
        root = build(name)
        tris, per = tri_report(name)
        root["triangles"] = tris
        summary[name] = (tris, per)
        for o in root.children:
            if o.type == "EMPTY":
                m = o.matrix_world
                print(f"   {o.name:12s} pos={tuple(round(v, 3) for v in m.translation)} "
                      f"+Z={tuple(round(v, 3) for v in m.col[2].xyz)} +Y={tuple(round(v, 3) for v in m.col[1].xyz)}")
        export(os.path.join(SAIDA, name + ".blend"), os.path.join(FBX_DIR, name + ".fbx") if fbx else None)
    print("\n[corredores] resumo de triângulos")
    for n, (t, per) in summary.items():
        print(f"   {n:14s} {t:6d}   " + "  ".join(f"{k}={v}" for k, v in sorted(per.items())))


if __name__ == "__main__":
    main()
