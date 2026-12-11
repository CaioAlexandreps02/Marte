"""Máquinas da fábrica do MVP (D22) — modelagem procedural no Blender.

Uso (da raiz do repo):
    blender -b --python ferramentas/blender/fabrica.py                     # todas as peças, só .blend
    blender -b --python ferramentas/blender/fabrica.py -- forno_reducao    # só algumas
    blender -b --python ferramentas/blender/fabrica.py -- --fbx            # versão final: também FBX no Unity

Gera ferramentas/blender/saida/fabrica/<peca>.blend (+ Unity/Assets/Art/Fabrica/<peca>.fbx com --fbx).

Convenções (iguais ao kit da base): metros, +Z pra cima, frente da máquina = −Y, fluxo −X → +X.
- Origem da máquina = centro da pegada, no plano de apoio (topo da fundação). Pegada em múltiplos de
  4 m (1×1 = 4×4, 1×2 = 8 em X × 4 em Y, 2×2 = 8×8); a fundação NÃO faz parte da máquina.
  Exceção: o minerador fica direto no nó (tem skid e pernas próprios, topo do skid = topo da fundação).
- Portas na borda da pegada: empties In_N / Out_N (sólidos, tubo Ø 0,8 m a 1,0 m do apoio) e
  Pipe_In_N / Pipe_Out_N (fluidos); +Z local pra fora, +Y pra cima; anel azul = entrada, laranja = saída.
- Fundação: origem no chão (pé das pernas), topo a FOUND_TOP; Socket_N/S/E/W no meio de cada borda
  (no topo), Socket_Top no centro do topo (origem da grade das máquinas).
- Tubo: Socket_A/Socket_B nas faces das pontas; eixo a TUBE_Z acima da origem.
"""
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit_comum as K  # noqa: E402
from kit_comum import (MATS, MB, UP, bar, bolt, box, circle, export, finish, frame, join, lathe,  # noqa: E402
                       lin, principled, prism, rect, ring, root_empty, tri_report)

SAIDA = os.path.join(K.SAIDA, "fabrica")
FBX_DIR = os.path.join(K.ROOT, "Unity", "Assets", "Art", "Fabrica")

FOUND = 4.0          # lado da fundação
FOUND_TOP = 0.65     # topo da fundação acima do chão (pernas 0,25 + laje 0,4)
TUBE_Z = 1.0         # eixo do tubo acima do plano de apoio
TUBE_R, TUBE_RI = 0.4, 0.36   # Ø externo 0,8 m
PIPE_R = 0.09        # cano de fluido (Ø 0,18 m)
TUBE_L = 4.0
BEND_R = 1.2         # raio da curva (no eixo)
CUFF = 0.25          # trecho reto nas pontas da curva
T = Matrix.Translation
X, Y = Vector((1, 0, 0)), Vector((0, 1, 0))


# ---------------------------------------------------------------- materiais
def plain(name, color, rough, metal=0.0, alpha=1.0, emis=None, es=0.0):
    m = bpy.data.materials.new(name)
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Alpha"].default_value = alpha
    if alpha < 0.5:
        b.inputs["Specular IOR Level"].default_value = 0.12
    if emis:
        b.inputs["Emission Color"].default_value = (*emis, 1)
        b.inputs["Emission Strength"].default_value = es
    return m


def reset_scene():
    """Cena vazia + materiais do kit (com M_Light) + os da fábrica."""
    K.reset_scene(light=True)
    MATS.update({
        "M_PortIn": principled("M_PortIn", lin("1E5FD8"), 0.4, metal=0.2, noise=0.05),
        "M_PortOut": principled("M_PortOut", lin("F26A12"), 0.4, metal=0.2, noise=0.05),
        "M_Dark": principled("M_Dark", lin("4A4642"), 0.5, metal=0.25, ao=0.5),
        "M_White": principled("M_White", lin("E4E0D8"), 0.42, noise=0.05),
        "M_Ore": principled("M_Ore", lin("6E3A22"), 0.92, noise=0.2),
        "M_Brick": principled("M_Brick", lin("A8683C"), 0.85, noise=0.12),
        "M_Hot": plain("M_Hot", lin("FF4A00"), 0.4, emis=lin("FF4A00"), es=3.5),
        "M_Status": plain("M_Status", lin("20C040"), 0.3, emis=lin("40FF70"), es=10.0),
        "M_Holo": plain("M_Holo", lin("1A8090"), 0.2, alpha=0.35, emis=lin("5FE6F0"), es=2.0),
        "M_HoloBar": plain("M_HoloBar", lin("5FE6F0"), 0.2, alpha=0.9, emis=lin("7FF2FF"), es=5.0),
        "M_ViewGlass": plain("M_ViewGlass", lin("8FC8D0"), 0.03, alpha=0.05),
        "M_Solar": principled("M_Solar", lin("152A5C"), 0.12, metal=0.35, noise=0.04, ao=0.6),
        "M_Charge": plain("M_Charge", lin("1AB8C8"), 0.25, emis=lin("5FF0FF"), es=6.0),
        # serpentina do reator: cobre; o brilho (laranja) é aceso pelo Unity quando a máquina trabalha
        "M_Coil": plain("M_Coil", lin("B8703A"), 0.35, metal=0.85, emis=lin("FF5A10"), es=0.0),
    })
    return MATS


# ---------------------------------------------------------------- malha (atalhos)
def blk(mb, x0, x1, y0, y1, z0, z1, mat):
    box(mb, T(((x0 + x1) / 2, (y0 + y1) / 2, 0)), x1 - x0, y1 - y0, z0, z1, mat)


def bblk(mb, x0, x1, y0, y1, z0, z1, mat, b=0.035, fr=None):
    """Caixa com todas as arestas chanfradas (bevel de 1 segmento)."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    s = Vector((x1 - x0, y1 - y0, z1 - z0))
    c = Vector(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    for v in bm.verts:
        v.co = Vector((v.co.x * s.x, v.co.y * s.y, v.co.z * s.z)) + c
    b = min(b, s.x / 2.2, s.y / 2.2, s.z / 2.2)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=b, segments=1, affect="EDGES", clamp_overlap=True)
    bm.verts.index_update()
    vs = [v.co.copy() for v in bm.verts]
    if fr is not None:
        vs = [fr @ v for v in vs]
    mb.add(vs, [[v.index for v in f.verts] for f in bm.faces], mat)
    bm.free()


def beam(mb, p0, p1, w, h, mat, up=UP):
    p0, p1 = Vector(p0), Vector(p1)
    box(mb, frame(p0, p1 - p0, up), w, h, 0, (p1 - p0).length, mat)


def F(x, y, z, n):
    """Frame numa face: +Z = normal pra fora, +Y ~ cima."""
    return frame(Vector((x, y, z)), Vector(n))


def cham(w, h, c):
    return [(-w / 2 + c, -h / 2), (w / 2 - c, -h / 2), (w / 2, -h / 2 + c), (w / 2, h / 2 - c),
            (w / 2 - c, h / 2), (-w / 2 + c, h / 2), (-w / 2, h / 2 - c), (-w / 2, -h / 2 + c)]


def cyl(mb, p0, p1, r, mat, n=16):
    bar(mb, p0, p1, r, mat, n=n, caps=True)


def pipe(mb, pts, r=PIPE_R, mat="M_Metal", collar=True):
    pts = [Vector(p) for p in pts]
    for a, b in zip(pts, pts[1:]):
        bar(mb, a, b, r, mat, n=10)
    if collar:
        for i in range(1, len(pts) - 1):
            d = (pts[i + 1] - pts[i]).normalized()
            prism(mb, frame(pts[i], d), circle(r * 1.35, 10), -r * 1.4, r * 1.4, "M_Joint")


def helix(mb, c, axis, r, pitch, turns, rr, mat, seg=14):
    axis = Vector(axis).normalized()
    u = axis.orthogonal().normalized()
    v = axis.cross(u)
    pts = []
    for i in range(int(turns * seg) + 1):
        t = 2 * math.pi * i / seg
        pts.append(Vector(c) + axis * (pitch * t / (2 * math.pi)) + (u * math.cos(t) + v * math.sin(t)) * r)
    for a, b in zip(pts, pts[1:]):
        bar(mb, a, b, rr, mat, n=6)
    return pts


def tank(mb, c, r, h, mat="M_White", segs=24):
    """Tanque vertical com tampos elípticos; c = centro da base."""
    cx, cy, z0 = c
    cap = r * 0.45
    prof = [(0.0, z0)]
    for i in range(1, 5):
        a = math.pi / 2 * i / 4
        prof.append((r * math.sin(a), z0 + cap * (1 - math.cos(a))))
    for i in range(0, 4):
        a = math.pi / 2 * i / 4
        prof.append((r * math.cos(a), z0 + h - cap + cap * math.sin(a)))
    prof.append((0.0, z0 + h))
    lathe(mb, prof, mat, segs=segs, fr=T((cx, cy, 0)))


def railing(mb, pts, z, h=1.0, closed=False):
    segs = list(zip(pts, pts[1:])) + ([(pts[-1], pts[0])] if closed else [])
    for a, b in segs:
        a3, b3 = Vector((a[0], a[1], z)), Vector((b[0], b[1], z))
        n = max(1, round((b3 - a3).length / 1.1))
        for i in range(n + 1):
            p = a3.lerp(b3, i / n)
            bar(mb, p, p + Vector((0, 0, h)), 0.024, "M_Trim", n=6)
        for zz in (h, h * 0.5):
            bar(mb, a3 + Vector((0, 0, zz)), b3 + Vector((0, 0, zz)), 0.022, "M_Trim", n=6)


def ladder(mb, p0, p1, out, w=0.5, cage=True):
    """Escada de marinheiro de p0 a p1 (pés dos montantes no meio), `out` = pra fora da parede."""
    p0, p1, out = Vector(p0), Vector(p1), Vector(out).normalized()
    d = (p1 - p0)
    side = d.cross(out).normalized()
    for s in (-1, 1):
        bar(mb, p0 + side * s * w / 2, p1 + side * s * w / 2 + d.normalized() * 1.0, 0.025, "M_Trim", n=6)
    n = int(d.length / 0.3)
    for i in range(1, n + 1):
        p = p0 + d * (i / (n + 0.5))
        bar(mb, p - side * w / 2, p + side * w / 2, 0.018, "M_Trim", n=6)
    if cage:
        for i in range(3, n + 2, 4):
            p = p0 + d * min(1.0, i / n)
            ring(mb, frame(p + out * 0.32, d, out), 0.36, 0.385, -0.02, 0.02, "M_Trim", segs=12, a0=-15, a1=195)


def louver(mb, fr, w, h, n, mat="M_Joint"):
    prism(mb, fr, rect(w + 0.12, h + 0.12), 0.0, 0.035, mat, inner=rect(w, h))
    prism(mb, fr, rect(w + 0.02, h + 0.02), -0.03, 0.0, mat)
    for i in range(n):
        y = -h / 2 + h * (i + 0.5) / n
        box(mb, fr @ T((0, y, 0.0)) @ Matrix.Rotation(math.radians(-35), 4, "X"), w, h / n * 1.1, -0.006, 0.006, "M_Metal")


def screen(mb, fr, w, h):
    prism(mb, fr, cham(w + 0.08, h + 0.08, 0.04), 0.0, 0.03, "M_Joint")
    prism(mb, fr, rect(w, h), 0.03, 0.036, "M_Glass")


def bolt_line(mb, p0, p1, n, normal, r=0.022):
    p0, p1 = Vector(p0), Vector(p1)
    for i in range(n):
        bolt(mb, p0.lerp(p1, (i + 0.5) / n), Vector(normal), r=r, h=0.014)


def cabinet(m, x0, x1, y0, y1, z0, z1, mat="M_Panel", corners=True, seams=True, bolts=True, bands=True):
    """Gabinete estilo do conceito: painel claro, colunas escuras nos cantos, faixas escuras em cima/embaixo,
    cantoneiras amarelas, emendas e parafusos."""
    mb = m.body
    bblk(mb, x0, x1, y0, y1, z0, z1, mat)
    w, d, cx, cy = x1 - x0, y1 - y0, (x0 + x1) / 2, (y0 + y1) / 2
    for x in (x0, x1):
        for y in (y0, y1):
            bblk(mb, x - 0.055, x + 0.055, y - 0.055, y + 0.055, z0, z1, "M_Joint", 0.015)
    if bands:
        prism(mb, T((cx, cy, 0)), rect(w + 0.05, d + 0.05), z1 - 0.09, z1, "M_Joint", inner=rect(w - 0.01, d - 0.01))
        prism(mb, T((cx, cy, 0)), rect(w + 0.05, d + 0.05), z0, z0 + 0.1, "M_Joint", inner=rect(w - 0.01, d - 0.01))
    hgt = z1 - z0
    if corners and hgt > 0.9:
        L, t = min(0.32, w / 4, d / 4), 0.035
        for zc0, zc1 in ((z0 + 0.1, z0 + 0.42), (z1 - 0.4, z1 - 0.09)):
            for sx, x in ((1, x0), (-1, x1)):
                for sy, y in ((1, y0), (-1, y1)):
                    xa, xb = sorted((x + sx * 0.055, x + sx * (0.055 + L)))
                    ya, yb = sorted((y - sy * t, y))
                    blk(mb, xa, xb, ya, yb, zc0, zc1, "M_Trim")
                    xa, xb = sorted((x - sx * t, x))
                    ya, yb = sorted((y + sy * 0.055, y + sy * (0.055 + L)))
                    blk(mb, xa, xb, ya, yb, zc0, zc1, "M_Trim")
    if seams:
        for (a0, a1, fixed, axis, sgn) in ((x0, x1, y0, "x", -1), (x0, x1, y1, "x", 1), (y0, y1, x0, "y", -1), (y0, y1, x1, "y", 1)):
            span = a1 - a0
            k = int(span / 1.3)
            for i in range(1, k + 1):
                a = a0 + span * i / (k + 1)
                if axis == "x":
                    blk(mb, a - 0.02, a + 0.02, fixed - 0.012 if sgn < 0 else fixed, fixed if sgn < 0 else fixed + 0.012,
                        z0 + 0.1, z1 - 0.09, "M_Joint")
                else:
                    blk(mb, fixed - 0.012 if sgn < 0 else fixed, fixed if sgn < 0 else fixed + 0.012, a - 0.02, a + 0.02,
                        z0 + 0.1, z1 - 0.09, "M_Joint")
    if bolts and bands:
        for zz in (z1 - 0.045, z0 + 0.05):
            for (pa, pb, nrm, L) in (((x0, y0 - 0.025), (x1, y0 - 0.025), (0, -1, 0), w), ((x0, y1 + 0.025), (x1, y1 + 0.025), (0, 1, 0), w),
                                     ((x0 - 0.025, y0), (x0 - 0.025, y1), (-1, 0, 0), d), ((x1 + 0.025, y0), (x1 + 0.025, y1), (1, 0, 0), d)):
                bolt_line(m.bolts, (*pa, zz), (*pb, zz), max(2, int(L / 0.55)), nrm)


# ---------------------------------------------------------------- peça (máquina / genérica)
class Mach:
    def __init__(self, name):
        self.name = name
        self.body, self.bolts, self.glass = MB(), MB(), MB()
        self.parts = []      # (nome, MB, pivô, pai)
        self.ready = []      # objetos prontos (nome-pai None)
        self.sockets = []    # (nome, matriz)
        self.power_req = []  # tomadas de energia: resolvidas no done(), no teto da peça

    def part(self, name, mb, pivot, parent=None):
        self.parts.append((name, mb, Vector(pivot), parent))

    def done(self, body_name="Body"):
        self._place_power()
        root = root_empty(self.name)
        objs = []
        if self.body.v:
            body = self.body.build(body_name)
            if self.bolts.v:
                body = join([body, self.bolts.build("Bolts", merge=False)], body_name)
            objs.append(body)
        if self.glass.v:
            objs.append(self.glass.build("Glass", merge=False))
        for o in objs + self.ready:
            finish(o, 35, recalc=True)
            o.parent = root
        made = {}
        for name, mb, pv, parent in self.parts:
            ob = mb.build(name, merge=False)
            ob.data.transform(T(-pv))
            finish(ob, 35, recalc=True)
            if parent:
                pob, ppv = made[parent]
                ob.parent = pob
                ob.location = pv - ppv
            else:
                ob.parent = root
                ob.location = pv
            made[name] = (ob, pv)
        for n, mt in self.sockets:
            K.empty(n, mt, root)
        return root

    # --- elementos padrão das máquinas
    def port(self, name, pos, d, stub=0.0):
        """Porta na borda da pegada. name: In_N/Out_N (sólido) ou Pipe_In_N/Pipe_Out_N (fluido)."""
        pos, d = Vector(pos), Vector(d).normalized()
        fr = frame(pos, d)
        mat = "M_PortIn" if "In_" in name else "M_PortOut"
        if name.startswith("Pipe_"):
            if stub > 0:
                prism(self.body, fr, circle(PIPE_R, 12), -stub, -0.06, "M_Metal")
            prism(self.body, fr, circle(0.2, 16), -0.08, 0.0, mat, inner=circle(0.06, 16))
            prism(self.body, fr, circle(0.06, 12), -0.08, -0.03, "M_Joint")
            prism(self.body, fr, circle(0.14, 12), -0.16, -0.08, "M_Joint")
            for q in circle(0.15, 6, math.pi / 6):
                bolt(self.bolts, fr @ Vector((q[0], q[1], 0.0)), d, r=0.016, h=0.012)
        else:
            if stub > 0:
                prism(self.body, fr, circle(TUBE_R, 24), -stub, -0.16, "M_Panel")
                if stub > 0.7:
                    ring(self.body, fr, TUBE_R - 0.01, TUBE_R + 0.035, -stub / 2 - 0.06, -stub / 2 + 0.06, "M_Trim", segs=24)
                    for q in circle(TUBE_R + 0.035, 8, math.pi / 8):
                        bolt(self.bolts, fr @ Vector((q[0], q[1], -stub / 2)), fr.to_3x3() @ Vector((q[0], q[1], 0)).normalized(), r=0.018, h=0.01)
            prism(self.body, fr, circle(0.6, 24), -0.24, -0.15, "M_Joint", inner=circle(0.3, 24))
            prism(self.body, fr, circle(0.56, 24), -0.15, 0.0, mat, inner=circle(0.31, 24))
            prism(self.body, fr, circle(0.32, 24), -0.15, -0.07, "M_Joint")
            for q in circle(0.47, 10, math.pi / 10):
                bolt(self.bolts, fr @ Vector((q[0], q[1], 0.0)), d, r=0.024, h=0.016)
        self.sockets.append((name, fr))

    def power(self, pos, n, post=False):
        """Tomada de energia (D40): caixinha + empty Socket_Power. Sempre NO TETO da peça (Caio 11/12/2026: os fios
        chegam por cima, nunca por baixo): `pos`/`n` dizem de que lado fica; no done() a tomada recua 0,4 m pra dentro
        e sobe até a superfície mais alta do corpo naquele ponto, virada pra cima."""
        self.power_req.append((Vector(pos), Vector(n)))

    def _place_power(self):
        for pos, n in self.power_req:
            side = Vector((n.x, n.y))
            side = side.normalized() if side.length > 1e-6 else Vector((0, 0))
            c = Vector((pos.x, pos.y)) - side * 0.4
            top = None
            for r in (0.3, 0.6, 1.2):
                zs = [v.z for v in self.body.v if (Vector((v.x, v.y)) - c).length < r]
                if zs:
                    top = max(zs)
                    break
            if top is None:
                top = max(v.z for v in self.body.v)
            fr = K.power_socket(self.body, (c.x, c.y, top + 0.04), (0, 0, 1))
            self.sockets.append(("Socket_Power", fr))

    def status(self, pos, n=(0, 0, 1), k=1.0):
        fr = frame(Vector(pos), Vector(n)) @ Matrix.Scale(k, 4)
        prism(self.body, fr, circle(0.11, 12), -0.06, 0.05, "M_Joint")
        lm = MB()
        lathe(lm, [(0.075, 0.05), (0.075, 0.1), (0.06, 0.135), (0.03, 0.155), (0.0, 0.16)], "M_Status", segs=12, fr=fr)
        ring(lm, fr, 0.074, 0.085, 0.045, 0.075, "M_Joint", segs=12)
        self.part("StatusLight", lm, fr @ Vector((0, 0, 0.1)))

    def rate_panel(self, c, w=1.0, h=0.52):
        c = Vector(c)
        pm = MB()
        fr = F(c.x, c.y, c.z, (0, -1, 0))
        prism(pm, fr, cham(w, h, 0.06), -0.006, 0.006, "M_Holo")
        prism(pm, fr, cham(w + 0.03, h + 0.03, 0.07), -0.004, 0.004, "M_HoloBar", inner=cham(w - 0.01, h - 0.01, 0.06))
        for i in range(5):
            bh = 0.08 + 0.06 * i
            box(pm, fr @ T((-0.3 + 0.12 * i, -h / 2 + 0.08 + bh / 2, 0)), 0.08, bh, 0.006, 0.012, "M_HoloBar")
        box(pm, fr @ T((0.33, 0.12, 0)), 0.22, 0.035, 0.006, 0.012, "M_HoloBar")
        box(pm, fr @ T((0.33, 0.04, 0)), 0.16, 0.035, 0.006, 0.012, "M_HoloBar")
        self.part("RatePanel", pm, c)


# ---------------------------------------------------------------- fundação 4×4
def platform(m, legs, size=FOUND, top=FOUND_TOP, hole=None, lamps=True):
    """Laje de 0,4 m com grade, faixas amarelas na borda, conduítes de cabo nas laterais; pernas em `legs`."""
    mb = m.body
    h = size / 2
    z0, zt = top - 0.4, top
    if hole is None:
        bblk(mb, -h, h, -h, h, z0, zt - 0.05, "M_Joint", 0.03)
    else:
        hx0, hx1, hy0, hy1 = hole
        for (a, b, c, d) in ((-h, hx0, -h, h), (hx1, h, -h, h), (hx0, hx1, -h, hy0), (hx0, hx1, hy1, h)):
            bblk(mb, a, b, c, d, z0, zt - 0.05, "M_Joint", 0.02)
        prism(mb, T(((hx0 + hx1) / 2, (hy0 + hy1) / 2, 0)), rect(hx1 - hx0 + 0.16, hy1 - hy0 + 0.16), zt - 0.05, zt + 0.02, "M_Trim",
              inner=rect(hx1 - hx0, hy1 - hy0))
    # borda: lábio escuro + faixa amarela no topo
    prism(mb, T((0, 0, 0)), rect(size, size), zt - 0.05, zt + 0.012, "M_Metal", inner=rect(size - 0.08, size - 0.08))
    prism(mb, T((0, 0, 0)), rect(size - 0.08, size - 0.08), zt - 0.05, zt, "M_Trim", inner=rect(size - 0.26, size - 0.26))
    # 4 placas de grade (2×2) separadas por vigas escuras
    q = (size - 0.26) / 2
    blk(mb, -0.05, 0.05, -h + 0.13, h - 0.13, zt - 0.05, zt + 0.004, "M_Metal")
    blk(mb, -h + 0.13, h - 0.13, -0.05, 0.05, zt - 0.05, zt + 0.004, "M_Metal")
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx, cy = sx * (0.05 + (q - 0.05) / 2), sy * (0.05 + (q - 0.05) / 2)
            wq = q - 0.05
            if hole is not None:
                hx0, hx1, hy0, hy1 = hole
                if not (cx + wq / 2 <= hx0 or cx - wq / 2 >= hx1 or cy + wq / 2 <= hy0 or cy - wq / 2 >= hy1):
                    continue
            blk(mb, cx - wq / 2, cx + wq / 2, cy - wq / 2, cy + wq / 2, zt - 0.05, zt - 0.025, "M_Dark")
            nb = 11
            for i in range(nb):
                x = cx - wq / 2 + wq * (i + 0.5) / nb
                blk(mb, x - 0.018, x + 0.018, cy - wq / 2, cy + wq / 2, zt - 0.025, zt - 0.004, "M_Metal")
            for k in (-1, 1):
                blk(mb, cx - wq / 2, cx + wq / 2, cy + k * wq / 6 - 0.012, cy + k * wq / 6 + 0.012, zt - 0.025, zt - 0.002, "M_Metal")
    # laterais: emendas, luzes e conduíte de cabos (energia pelas fundações)
    for k in range(4):
        rot = Matrix.Rotation(k * math.pi / 2, 4, "Z")
        for x in (-1.0, 0.0, 1.0):
            box(mb, rot @ F(x, -h - 0.006, (z0 + zt) / 2, (0, -1, 0)), 0.04, 0.3, 0.0, 0.012, "M_Metal")
        for x in (-1.35, 0.65):
            bar(mb, rot @ Vector((x, -h - 0.05, z0 + 0.12)), rot @ Vector((x + 0.7, -h - 0.05, z0 + 0.12)), 0.03, "M_Trim", n=6)
            bar(mb, rot @ Vector((x, -h - 0.05, z0 + 0.2)), rot @ Vector((x + 0.7, -h - 0.05, z0 + 0.2)), 0.025, "M_Dark", n=6)
            box(mb, rot @ F(x + 0.35, -h, z0 + 0.17, (0, -1, 0)), 0.2, 0.2, 0.0, 0.09, "M_Metal")
        if lamps:
            for x in (-0.5, 0.5):
                box(mb, rot @ F(x * 2.6, -h, z0 + 0.08, (0, -1, 0)), 0.22, 0.045, 0.0, 0.02, "M_Light")
        for x in (-1.7, -0.6, 0.6, 1.7):
            bolt(m.bolts, rot @ Vector((x, -h - 0.002, zt - 0.08)), rot.to_3x3() @ Vector((0, -1, 0)), r=0.02)
    # pernas auto-niveladoras (objeto separado): cantos + meio das bordas
    pts = [(sx * (h - 0.25), sy * (h - 0.25)) for sx in (-1, 1) for sy in (-1, 1)]
    pts += [(0, -(h - 0.25)), (0, h - 0.25), (-(h - 0.25), 0), (h - 0.25, 0)]
    if hole is not None:
        pts = pts[:4]
    for x, y in pts:
        blk(legs, x - 0.14, x + 0.14, y - 0.14, y + 0.14, z0 - 0.04, z0, "M_Joint")
        prism(legs, T((x, y, 0)), circle(0.1, 10), 0.1, z0 - 0.04, "M_Joint")
        prism(legs, T((x, y, 0)), circle(0.115, 10), 0.13, 0.19, "M_Trim")
        prism(legs, T((x, y, 0)), circle(0.05, 8), 0.04, 0.1, "M_Metal")
        prism(legs, T((x, y, 0)), circle(0.17, 10), 0.0, 0.04, "M_Metal")


def build_fundacao():
    m = Mach("fundacao_4x4")
    legs = MB()
    platform(m, legs)
    m.ready.append(legs.build("Legs", merge=False))
    h = FOUND / 2
    for n, p, d in (("Socket_N", (0, h, FOUND_TOP), (0, 1, 0)), ("Socket_S", (0, -h, FOUND_TOP), (0, -1, 0)),
                    ("Socket_E", (h, 0, FOUND_TOP), (1, 0, 0)), ("Socket_W", (-h, 0, FOUND_TOP), (-1, 0, 0))):
        m.sockets.append((n, frame(Vector(p), Vector(d))))
    m.sockets.append(("Socket_Top", frame(Vector((0, 0, FOUND_TOP)), UP)))
    return m.done("Platform")


# ---------------------------------------------------------------- poste de energia
def build_poste():
    m = Mach("poste_energia")
    mb = m.body
    H = 6.2
    bblk(mb, -0.45, 0.45, -0.45, 0.45, 0.0, 0.25, "M_Panel", 0.04)
    blk(mb, -0.47, 0.47, -0.47, 0.47, 0.18, 0.22, "M_Trim")
    for x in (-0.33, 0.33):
        for y in (-0.33, 0.33):
            bolt(m.bolts, Vector((x, y, 0.25)), UP, r=0.03, h=0.03)
    w0, w1 = 0.26, 0.16
    cs = [Vector((sx * w0, sy * w0, 0.25)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    ct = [Vector((sx * w1, sy * w1, H)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for a, b in zip(cs, ct):
        beam(mb, a, b, 0.06, 0.06, "M_Metal")
    nlev = 10
    for k in range(4):
        a0, a1, b0, b1 = cs[k], cs[(k + 1) % 4], ct[k], ct[(k + 1) % 4]
        for i in range(nlev):
            t0, t1 = i / nlev, (i + 1) / nlev
            p = a0.lerp(b0, t0)
            q = a1.lerp(b1, t1) if i % 2 == 0 else a1.lerp(b1, t0)
            p2 = a1.lerp(b1, t0) if i % 2 == 0 else a0.lerp(b0, t1)
            bar(mb, p, q, 0.018, "M_Metal", n=4)
            bar(mb, p, a1.lerp(b1, t0), 0.016, "M_Metal", n=4)
            if i % 2:
                bar(mb, p2, a1.lerp(b1, t1), 0.016, "M_Metal", n=4)
    # caixa de junção com faixa amarela
    bblk(mb, -0.2, 0.2, -0.32, -0.12, 1.2, 1.7, "M_Panel", 0.02)
    blk(mb, -0.21, 0.21, -0.33, -0.11, 1.6, 1.66, "M_Trim")
    bar(mb, (0, -0.22, 0.25), (0, -0.22, 1.2), 0.03, "M_Dark", n=6)
    # topo: chapa, braço cruzado, isoladores, farol
    bblk(mb, -0.28, 0.28, -0.28, 0.28, H, H + 0.12, "M_Panel", 0.03)
    bblk(mb, -1.15, 1.15, -0.09, 0.09, H - 0.35, H - 0.15, "M_Joint", 0.02)
    blk(mb, -0.3, 0.3, -0.1, 0.1, H - 0.37, H - 0.13, "M_Trim")
    for sx in (-1, 1):
        beam(mb, (sx * 0.2, 0, H - 0.9), (sx * 0.95, 0, H - 0.35), 0.06, 0.06, "M_Metal")
        x = sx * 1.0
        prism(mb, T((x, 0, 0)), circle(0.035, 8), H - 0.5, H - 0.35, "M_Metal")
        for i in range(4):
            z = H - 0.52 - i * 0.09
            lathe(mb, [(0.03, z - 0.03), (0.11, z - 0.01), (0.11, z + 0.0), (0.03, z + 0.02)], "M_White", segs=12, closed=True,
                  fr=T((x, 0, 0)))
        prism(mb, T((x, 0, 0)), circle(0.03, 8), H - 0.9, H - 0.5, "M_Metal")
        blk(mb, x - 0.05, x + 0.05, -0.05, 0.05, H - 0.98, H - 0.9, "M_Dark")
        m.sockets.append(("Cable_A" if sx < 0 else "Cable_B", frame(Vector((x, 0, H - 0.95)), Vector((sx, 0, 0)))))
        # borne do cabo (D40): grampo saindo do pé do isolador; Socket_Power (A) / Socket_Power_2 (B) na ponta
        d = Vector((sx, 0, 0))
        cyl(mb, (x + sx * 0.05, 0, H - 0.94), (x + sx * 0.16, 0, H - 0.94), 0.025, "M_Metal", n=8)
        ring(mb, frame(Vector((x + sx * 0.1, 0, H - 0.94)), d), 0.025, 0.045, -0.02, 0.02, "M_Trim", segs=8)
        m.sockets.append(("Socket_Power" if sx < 0 else "Socket_Power_2", frame(Vector((x + sx * 0.16, 0, H - 0.94)), d)))
    prism(mb, T((0, 0, 0)), circle(0.14, 12), H + 0.12, H + 0.3, "M_Joint")
    lm = MB()
    lathe(lm, [(0.15, H + 0.3), (0.15, H + 0.45), (0.1, H + 0.5), (0.0, H + 0.52)], "M_Light", segs=12)
    ring(lm, T((0, 0, 0)), 0.15, 0.17, H + 0.29, H + 0.33, "M_Trim", segs=12)
    m.part("Lamp", lm, (0, 0, H + 0.4))
    return m.done()


# ---------------------------------------------------------------- tubo de transporte
def sweep_tube(mb, frames, r_out, r_in, n, mat_out="M_Panel", mat_in="M_Dark"):
    """Parede de tubo fechada (sólido) varrida por uma lista de frames (Z local = tangente)."""
    co = circle(r_out, n)
    ci = circle(r_in, n)
    verts, faces, mats = [], [], []
    m = len(frames)
    for f in frames:
        verts += [f @ Vector((x, y, 0)) for x, y in co] + [f @ Vector((x, y, 0)) for x, y in ci]
    for k in range(m - 1):
        a, b = 2 * n * k, 2 * n * (k + 1)
        for i in range(n):
            j = (i + 1) % n
            faces.append([a + i, a + j, b + j, b + i]); mats.append(mat_out)
            faces.append([a + n + j, a + n + i, b + n + i, b + n + j]); mats.append(mat_in)
    for k, sgn in ((0, -1), (m - 1, 1)):
        a = 2 * n * k
        for i in range(n):
            j = (i + 1) % n
            f = [a + i, a + n + i, a + n + j, a + j]
            faces.append(f if sgn < 0 else f[::-1]); mats.append("M_Joint")
    o = len(mb.v)
    mb.v += verts
    mb.f += [[i + o for i in f] for f in faces]
    mb.m += mats


def tube_window(m, cuts, fr, ww=0.42, wh=0.32):
    """Janela pequena: recorte passante + moldura chanfrada + vidro nos dois lados. fr: Z = normal lateral."""
    prism(cuts, fr, cham(ww, wh, 0.05), -0.7, 0.7, "M_Joint")
    for s in (-1, 1):
        f2 = fr @ Matrix.Rotation(math.pi if s < 0 else 0, 4, "Y")
        prism(m.body, f2, cham(ww + 0.09, wh + 0.09, 0.07), TUBE_R - 0.05, TUBE_R + 0.022, "M_Joint", inner=cham(ww, wh, 0.05))
        prism(m.glass, f2, cham(ww, wh, 0.05), TUBE_R - 0.012, TUBE_R - 0.006, "M_ViewGlass")
        for q in cham(ww + 0.05, wh + 0.05, 0.06)[::2]:
            bolt(m.bolts, f2 @ Vector((q[0], q[1], TUBE_R + 0.022)), f2.col[2].xyz, r=0.014, h=0.01)


def tube_ring(m, fr, mat="M_Trim", w=0.1, nb=8):
    ring(m.body, fr, TUBE_R - 0.01, TUBE_R + 0.035, -w / 2, w / 2, mat, segs=24)
    for q in circle(TUBE_R + 0.035, nb, math.pi / nb):
        bolt(m.bolts, fr @ Vector((q[0], q[1], 0)), fr.to_3x3() @ Vector((q[0], q[1], 0)).normalized(), r=0.018, h=0.012)


def tube_end(m, fr, dirn):
    """Flange da ponta (face em s=0 do frame, +Z do frame = pra fora)."""
    ring(m.body, fr, TUBE_RI, 0.47, -0.08, 0.0, "M_Joint", segs=24)
    ring(m.body, fr, TUBE_R - 0.01, 0.44, -0.2, -0.08, "M_Trim", segs=24)
    for q in circle(0.42, 10, math.pi / 10):
        bolt(m.bolts, fr @ Vector((q[0], q[1], 0.0)), fr.col[2].xyz, r=0.018, h=0.012)


def tube_inside(m, frames):
    """Trilho maglev ciano no fundo + faixa de luz no teto, por dentro."""
    for a, b in zip(frames, frames[1:]):
        pa, pb = a.translation, b.translation
        for (y, w, mat) in ((-TUBE_RI + 0.012, 0.08, "M_Glass"), (TUBE_RI - 0.012, 0.07, "M_Light")):
            up_a, up_b = a.col[1].xyz, b.col[1].xyz
            beam(m.body, pa + up_a * y, pb + up_b * y, w, 0.012, mat, up=up_a)


def build_tubo_reto():
    m = Mach("tubo_transporte_reto")
    h = TUBE_L / 2
    fr = frame(Vector((0, 0, TUBE_Z)), X)            # Z = eixo (+X), Y = cima
    body = MB()
    sweep_tube(body, [fr @ T((0, 0, -h + 0.08)), fr @ T((0, 0, h - 0.08))], TUBE_R, TUBE_RI, 24)
    cuts = MB()
    for s in (-1.33, 0.0, 1.33):
        tube_window(m, cuts, frame(Vector((s, 0, TUBE_Z)), Y))
    for s in (-0.67, 0.67):
        tube_ring(m, fr @ T((0, 0, s)))
    for s, d in ((-h, -1), (h, 1)):
        tube_end(m, frame(Vector((s, 0, TUBE_Z)), X * d), d)
    # emendas: longarinas escuras em cima/embaixo, costuras finas
    for ang in (90, 270):
        a = math.radians(ang)
        n = Vector((0, math.cos(a), math.sin(a)))
        box(m.body, frame(Vector((0, 0, TUBE_Z)) + n * (TUBE_R - 0.004), n, X), 0.05, TUBE_L - 0.5, 0.0, 0.014, "M_Joint")
    for s in (-1.0, -0.33, 0.33, 1.0):
        ring(m.body, fr @ T((0, 0, s)), TUBE_R - 0.004, TUBE_R + 0.008, -0.012, 0.012, "M_Joint", segs=24)
    tube_inside(m, [fr @ T((0, 0, -h + 0.1)), fr @ T((0, 0, h - 0.1))])
    ob = body.build("Shell")
    K.boolean(ob, cuts)
    m.ready.append(ob)
    m.sockets += [("Socket_A", frame(Vector((-h, 0, TUBE_Z)), -X)), ("Socket_B", frame(Vector((h, 0, TUBE_Z)), X))]
    return m.done("Trim")


def build_tubo_curva():
    m = Mach("tubo_transporte_curva")
    R, n_arc = BEND_R, 14
    C = Vector((0, R, TUBE_Z))

    def fr_at(phi):
        p = C + Vector((R * math.sin(phi), -R * math.cos(phi), 0))
        return frame(p, Vector((math.cos(phi), math.sin(phi), 0)))

    frames = [frame(Vector((-CUFF + 0.08, 0, TUBE_Z)), X)]
    frames += [fr_at(math.pi / 2 * i / n_arc) for i in range(n_arc + 1)]
    frames.append(frame(Vector((R, R + CUFF - 0.08, TUBE_Z)), Y))
    body = MB()
    sweep_tube(body, frames, TUBE_R, TUBE_RI, 24)
    cuts = MB()
    f45 = fr_at(math.pi / 4)
    radial = (f45.translation - C).normalized()
    tube_window(m, cuts, frame(f45.translation, radial), ww=0.36)
    for phi in (math.pi / 2 * 0.2, math.pi / 2 * 0.8):
        tube_ring(m, fr_at(phi))
    tube_end(m, frame(Vector((-CUFF, 0, TUBE_Z)), -X), -1)
    tube_end(m, frame(Vector((R, R + CUFF, TUBE_Z)), Y), 1)
    for ang in (90, 270):
        a = math.radians(ang)
        pts = []
        for f in frames[1:-1]:
            pts.append(f @ Vector((0, math.sin(a) * (TUBE_R + 0.004), 0)))
        for p, q in zip(pts, pts[1:]):
            beam(m.body, p, q, 0.05, 0.014, "M_Joint", up=Vector((0, 0, math.sin(a))))
    tube_inside(m, frames[1:-1])
    ob = body.build("Shell")
    K.boolean(ob, cuts)
    m.ready.append(ob)
    m.sockets += [("Socket_A", frame(Vector((-CUFF, 0, TUBE_Z)), -X)), ("Socket_B", frame(Vector((R, R + CUFF, TUBE_Z)), Y))]
    return m.done("Trim")


def build_suporte():
    m = Mach("tubo_transporte_suporte")
    mb = m.body
    bblk(mb, -0.3, 0.3, -0.32, 0.32, 0.0, 0.06, "M_Metal", 0.015)
    for x in (-0.22, 0.22):
        for y in (-0.24, 0.24):
            bolt(m.bolts, Vector((x, y, 0.06)), UP, r=0.024, h=0.02)
    ztop = TUBE_Z - TUBE_R - 0.06
    bblk(mb, -0.12, 0.12, -0.15, 0.15, 0.06, ztop - 0.06, "M_Joint", 0.02)
    blk(mb, -0.125, 0.125, -0.155, 0.155, 0.22, 0.3, "M_Trim")
    for y in (-1, 1):
        beam(mb, (0, y * 0.27, 0.06), (0, y * 0.12, 0.34), 0.05, 0.03, "M_Joint", up=X)
    bblk(mb, -0.15, 0.15, -0.44, 0.44, ztop - 0.08, ztop + 0.02, "M_Metal", 0.02)
    fr = frame(Vector((0, 0, TUBE_Z)), X)
    ring(mb, fr, TUBE_R + 0.005, TUBE_R + 0.07, -0.08, 0.08, "M_Joint", segs=24, a0=180, a1=360)
    ring(mb, fr, TUBE_R + 0.005, TUBE_R + 0.03, -0.05, 0.05, "M_Trim", segs=24, a0=0, a1=180)
    for s in (-1, 1):
        blk(mb, -0.06, 0.06, s * (TUBE_R + 0.0) - 0.04, s * (TUBE_R + 0.09) + 0.04 * (1 if s > 0 else -1), TUBE_Z - 0.06, TUBE_Z + 0.02, "M_Joint")
        bolt(m.bolts, Vector((0, s * (TUBE_R + 0.06), TUBE_Z + 0.02)), UP, r=0.02, h=0.02)
    m.sockets.append(("Socket_Tube", frame(Vector((0, 0, TUBE_Z)), X)))
    return m.done()


def bandeja_mesh(mb, fr=Matrix.Identity(4)):
    bblk(mb, -0.2, 0.2, -0.15, 0.15, -0.032, -0.008, "M_Dark", 0.008, fr=fr)
    prism(mb, fr, cham(0.43, 0.33, 0.04), -0.036, -0.014, "M_Glass", inner=cham(0.39, 0.29, 0.03))
    for x in (-0.12, 0.12):
        box(mb, fr @ T((x, 0, 0)), 0.1, 0.22, -0.05, -0.034, "M_Glass")


def build_bandeja():
    m = Mach("bandeja")
    bandeja_mesh(m.body)
    return m.done("Bandeja")


# ---------------------------------------------------------------- máquinas
def build_minerador():
    m = Mach("minerador")
    mb = m.body
    legs = MB()
    dx = -0.55                             # eixo da broca
    platform(m, legs, size=FOUND - 0.1, hole=(dx - 0.55, dx + 0.55, -0.55, 0.55), lamps=False)
    m.ready.append(legs.build("Legs", merge=False))
    z0 = FOUND_TOP
    # pórtico em A (dois cavaletes) + travessa
    for y in (-1.25, 1.25):
        for xf in (-1.75, 0.55):
            a, b = Vector((xf, y, z0)), Vector((dx + (0.4 if xf > dx else -0.4), y * 0.7, 4.25))
            beam(mb, a, b, 0.3, 0.36, "M_Panel", up=Vector((0, 0, 1)))
            beam(mb, a + Vector((0, 0, 0.0)), a.lerp(b, 0.16), 0.34, 0.4, "M_Joint")
            blk(mb, xf - 0.22, xf + 0.22, y - 0.22, y + 0.22, z0, z0 + 0.08, "M_Trim")
        beam(mb, (-1.5, y, 1.9), (0.3, y, 1.9), 0.14, 0.14, "M_Joint")
    cabinet(m, dx - 0.6, dx + 0.6, -1.1, 1.1, 4.1, 4.7, corners=False, seams=False)
    # coluna da broca (motor + guias)
    cabinet(m, dx - 0.45, dx + 0.45, -0.45, 0.45, 2.4, 5.6, seams=False)
    for z in (2.85, 3.35):
        blk(mb, dx - 0.48, dx + 0.48, -0.48, 0.48, z, z + 0.1, "M_Trim")
    cyl(mb, (dx, 0, 5.6), (dx, 0, 6.05), 0.36, "M_Dark", n=16)
    ring(mb, T((dx, 0, 0)), 0.36, 0.39, 5.78, 5.86, "M_Trim", segs=16)
    for k in range(8):
        a = k * math.pi / 4
        blk(mb, dx + 0.37 * math.cos(a) - 0.025, dx + 0.37 * math.cos(a) + 0.025, 0.37 * math.sin(a) - 0.025,
            0.37 * math.sin(a) + 0.025, 5.62, 6.03, "M_Metal")
    for s in (-1, 1):  # mangueiras do motor pra caixa
        pts = [Vector((dx + 0.1, s * 0.2, 6.05)), Vector((dx + 0.1, s * 0.2, 6.35)), Vector((dx + 0.9, s * 0.28, 6.35)),
               Vector((1.1, s * 0.35, 5.1)), Vector((1.25, s * 0.4, 3.4))]
        pipe(mb, pts, r=0.06, mat="M_Dark", collar=False)
    # guia/bucha no chão em volta do poço
    ring(mb, T((dx, 0, 0)), 0.3, 0.45, z0 - 0.02, z0 + 0.22, "M_Joint", segs=20)
    ring(mb, T((dx, 0, 0)), 0.42, 0.47, z0 + 0.1, z0 + 0.18, "M_Trim", segs=20)
    # broca (animada): eixo + rosca + ponta, pivô no topo
    dm = MB()
    cyl(dm, (dx, 0, 2.4), (dx, 0, -0.6), 0.11, "M_Metal", n=12)
    ring(dm, T((dx, 0, 0)), 0.09, 0.16, 1.9, 2.15, "M_Joint", segs=12)
    seg = 16
    turns = 3.2
    pr = []
    for i in range(int(turns * seg) + 1):
        t = 2 * math.pi * i / seg
        z = 1.05 - 0.5 * t / (2 * math.pi)
        c, s = math.cos(t), math.sin(t)
        pr.append([Vector((dx + r * c, r * s, z + dz)) for r, dz in ((0.08, 0.0), (0.34, 0.0), (0.34, 0.03), (0.08, 0.03))])
    for a, b in zip(pr, pr[1:]):
        for k in range(4):
            k2 = (k + 1) % 4
            dm.add([a[k], a[k2], b[k2], b[k]], [[0, 1, 2, 3]], "M_Metal")
    lathe(dm, [(0.0, -1.05), (0.12, -0.75), (0.16, -0.6), (0.09, -0.55)], "M_Joint", segs=12, fr=T((dx, 0, 0)))
    m.part("DrillHead", dm, (dx, 0, 2.4))
    # caixa do transportador (saída) + calha baixa
    cabinet(m, 0.4, 1.9, -1.3, 1.3, z0, 3.4)
    louver(mb, F(1.15, -1.3, 1.8, (0, -1, 0)), 0.9, 0.6, 6)
    screen(mb, F(1.91, 0.65, 2.5, (1, 0, 0)), 0.36, 0.26)
    cabinet(m, dx + 0.5, 0.45, -0.4, 0.4, z0, z0 + 0.5, corners=False, seams=False, bolts=False)
    for i in range(3):
        blk(mb, 1.91, 1.95, -0.3 + i * 0.3 - 0.1, -0.3 + i * 0.3 + 0.1, 2.95, 3.1, "M_Trim")
    m.port("Out_1", (FOUND / 2, 0, z0 + TUBE_Z), X, stub=0.15)
    # guarda-corpo na frente e à esquerda
    e = FOUND / 2 - 0.1
    railing(mb, [(-0.4, -e), (-e, -e), (-e, e), (-0.4, e)], z0, h=1.0)
    m.status((1.55, -1.0, 3.4))
    m.rate_panel((1.15, -0.5, 4.15))
    m.power((1.2, 1.3, 1.5), (0, 1, 0))                 # tomada atrás (D40)
    return m.done()


def build_sinterizadora():
    m = Mach("sinterizadora")
    mb = m.body
    # elevador de canecas (recebe o tubo e sobe até a moega)
    cabinet(m, -2.7, -1.75, -0.6, 0.6, 0.0, 4.1)
    cabinet(m, -2.7, -0.9, -0.5, 0.5, 4.1, 4.5, corners=False, seams=False)
    louver(mb, F(-2.225, -0.6, 2.6, (0, -1, 0)), 0.6, 0.8, 5)
    m.port("In_1", (-4, 0, TUBE_Z), -X, stub=1.3)
    # prensa: corpo com câmara aberta na frente
    x0, x1, y0, y1 = -1.75, 1.6, -1.5, 1.5
    cabinet(m, x0, x1, -0.55, y1, 0.0, 2.6)
    cabinet(m, x0, x1, y0, -0.55, 0.0, 0.6, corners=False)
    cabinet(m, x0, x1, y0, -0.55, 1.65, 2.6, corners=False)
    for xa, xb in ((x0, x0 + 0.55), (x1 - 0.55, x1)):
        cabinet(m, xa, xb, y0, -0.55, 0.6, 1.65, corners=False, seams=False, bands=False)
    for x in (x0 + 0.55, x1 - 0.55):
        blk(mb, x - 0.05, x + 0.05, y0 - 0.06, y0 + 0.02, 0.55, 1.7, "M_Trim")
    blk(mb, x0 + 0.5, x1 - 0.5, y0 - 0.06, y0 + 0.02, 1.62, 1.72, "M_Trim")
    blk(mb, x0 + 0.5, x1 - 0.5, y0 - 0.06, y0 + 0.02, 0.53, 0.63, "M_Trim")
    # câmara: fundo escuro, resistências e prato quentes, tijolos
    blk(mb, x0 + 0.55, x1 - 0.55, -0.6, -0.55, 0.6, 1.65, "M_Dark")
    for z in (1.5, 1.35):
        blk(mb, x0 + 0.65, x1 - 0.65, -0.62, -0.5, z - 0.03, z + 0.03, "M_Hot")
    blk(mb, x0 + 0.6, x1 - 0.6, -1.4, -0.55, 0.6, 0.66, "M_Hot")
    blk(mb, x0 + 0.62, x1 - 0.62, -1.38, -0.6, 0.66, 0.7, "M_Dark")
    for i in range(3):
        bblk(mb, -0.75 + i * 0.5, -0.4 + i * 0.5, -1.15, -0.85, 0.7, 0.88, "M_Brick", 0.012)
    prism(m.glass, F(-0.075, y0 + 0.01, 1.125, (0, -1, 0)), rect(x1 - x0 - 1.1, 1.02), 0.0, 0.01, "M_ViewGlass")
    # pistões da prensa em cima
    for x in (-0.8, 0.65):
        cyl(mb, (x, 0.3, 2.6), (x, 0.3, 3.05), 0.26, "M_Joint", n=16)
        ring(mb, T((x, 0.3, 0)), 0.26, 0.29, 2.85, 2.93, "M_Trim", segs=16)
        cyl(mb, (x, 0.3, 3.05), (x, 0.3, 3.25), 0.14, "M_Metal", n=12)
    # moega (tremonha) com minério
    zb, zt = 3.05, 4.25
    bx, by, tx, ty = 0.65, 0.55, 1.35, 1.15
    cx = -0.1
    corners_b = [(cx - bx, -by), (cx + bx, -by), (cx + bx, by), (cx - bx, by)]
    corners_t = [(cx - tx, -ty), (cx + tx, -ty), (cx + tx, ty), (cx - tx, ty)]
    vs = [(x, y, zb) for x, y in corners_b] + [(x, y, zt) for x, y in corners_t]
    vs += [(x * 0.94 + cx * 0.06, y * 0.94, zt) for x, y in corners_t] + [(x * 0.9 + cx * 0.1, y * 0.9, zb + 0.15) for x, y in corners_b]
    fs = [[i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i] for i in range(4)] + [[3, 2, 1, 0]]
    fs += [[4 + i, 4 + (i + 1) % 4, 8 + (i + 1) % 4, 8 + i] for i in range(4)]
    fs += [[8 + i, 8 + (i + 1) % 4, 12 + (i + 1) % 4, 12 + i] for i in range(4)]
    mb.add(vs, fs, "M_Panel")
    prism(mb, T((cx, 0, 0)), rect(2 * tx + 0.1, 2 * ty + 0.1), zt - 0.14, zt + 0.02, "M_Trim", inner=rect(2 * tx - 0.04, 2 * ty - 0.04))
    for (x, y), (xt, yt) in zip(corners_b, corners_t):
        beam(mb, (x, y, zb), (xt, yt, zt), 0.1, 0.1, "M_Joint")
        beam(mb, (x, y, zb), (x * 1.0, y * 1.5, 2.6), 0.12, 0.12, "M_Joint")
    rnd = random.Random(3)
    n = 7
    ore = []
    for j in range(n + 1):
        for i in range(n + 1):
            u, v = i / n, j / n
            ore.append((cx + (u - 0.5) * 2 * tx * 0.92, (v - 0.5) * 2 * ty * 0.92,
                        zt - 0.2 + 0.18 * math.sin(math.pi * u) * math.sin(math.pi * v) + rnd.uniform(-0.04, 0.05)))
    mb.add(ore, [[j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i] for j in range(n) for i in range(n)], "M_Ore")
    pipe(mb, [(-2.2, 0, 4.5), (-2.2, 0, 4.7), (-1.0, 0, 4.7), (-0.75, 0, 4.35)], r=0.16, mat="M_Panel")
    # unidade de acionamento/resfriamento + saída
    cabinet(m, x1, 2.85, -1.2, 1.2, 0.0, 2.1)
    louver(mb, F(2.225, -1.2, 1.25, (0, -1, 0)), 0.8, 0.7, 6)
    screen(mb, F(2.225, -1.2, 1.78, (0, -1, 0)), 0.5, 0.2)
    m.port("Out_1", (4, 0, TUBE_Z), X, stub=1.15)
    m.status((2.5, -0.85, 2.1))
    m.rate_panel((2.2, -0.6, 2.85))
    return m.done()


def build_forno():
    m = Mach("forno_reducao")
    mb = m.body
    a0 = 22.5
    cosk = math.cos(math.radians(22.5))
    # pedestal octogonal
    lathe(mb, [(0.0, 0.0), (2.95, 0.0), (2.95, 0.82), (2.75, 0.92), (0.0, 0.92)], "M_Joint", segs=8, a0=a0, a1=a0 + 360)
    lathe(mb, [(2.93, 0.72), (2.99, 0.72), (2.99, 0.84), (2.93, 0.84)], "M_Trim", segs=8, a0=a0, a1=a0 + 360, closed=True)
    # corpo: trecho vertical + tronco de pirâmide octogonal
    zs, zm, zt = 0.92, 2.45, 5.35
    Rb, Rt = 2.55, 1.7

    def rz(z):
        return Rb if z <= zm else Rb + (Rt - Rb) * (z - zm) / (zt - zm)
    lathe(mb, [(0.0, zs), (Rb, zs), (Rb, zm), (Rt, zt), (0.0, zt)], "M_Panel", segs=8, a0=a0, a1=a0 + 360)
    for z0, z1, mat in ((zm - 0.12, zm + 0.04, "M_Trim"), (3.85, 3.97, "M_Joint"), (zt - 0.16, zt, "M_Joint"), (zs, zs + 0.12, "M_Joint"),
                        (1.6, 1.64, "M_Joint")):
        lathe(mb, [(rz(z0) - 0.02, z0), (rz(z0) + 0.035, z0), (rz(z1) + 0.035, z1), (rz(z1) - 0.02, z1)], mat, segs=8, a0=a0, a1=a0 + 360,
              closed=True)
    for k in range(8):  # nervuras escuras nas arestas
        th = math.radians(a0 + 45 * k)
        d = Vector((math.cos(th), math.sin(th), 0))
        bar(mb, d * (Rb + 0.02) + Vector((0, 0, zs)), d * (Rb + 0.02) + Vector((0, 0, zm)), 0.09, "M_Joint", n=4)
        bar(mb, d * (Rb + 0.02) + Vector((0, 0, zm)), d * (Rt + 0.02) + Vector((0, 0, zt)), 0.09, "M_Joint", n=4)
    for k in range(8):  # emenda central + parafusos nas faces
        th = math.radians(45 * k)
        nrm = Vector((math.cos(th), math.sin(th), 0))
        tg = Vector((-math.sin(th), math.cos(th), 0))
        for z in (zm - 0.04, 3.91, zt - 0.08, zs + 0.06):
            ap = rz(z) * cosk + 0.04
            for t in (-0.6, -0.2, 0.2, 0.6):
                bolt(m.bolts, nrm * ap + tg * t * rz(z) * 0.7 + Vector((0, 0, z)), nrm, r=0.026)
        if k != 6:
            p0 = nrm * (Rb * cosk + 0.005) + Vector((0, 0, zs + 0.15))
            p1 = nrm * (Rt * cosk + 0.005) + Vector((0, 0, zt - 0.2))
            beam(mb, p0, nrm * (Rb * cosk + 0.005) + Vector((0, 0, zm - 0.15)), 0.05, 0.014, "M_Joint", up=nrm)
            beam(mb, nrm * (Rb * cosk + 0.005) + Vector((0, 0, zm + 0.1)), p1, 0.05, 0.014, "M_Joint", up=nrm)
    # visor de fogo (frente, −Y)
    ap = Rb * cosk
    fw = F(0, -ap, 1.95, (0, -1, 0))
    prism(mb, fw, cham(1.85, 0.95, 0.16), 0.0, 0.1, "M_Joint", inner=cham(1.55, 0.68, 0.12))
    gm = MB()   # metal derretido (animado: MachineAnimator pulsa a emissão)
    prism(gm, fw, cham(1.6, 0.72, 0.12), -0.02, 0.0, "M_Hot")
    m.part("Glow", gm, fw @ Vector((0, 0, -0.01)))
    for x in (-0.4, 0.0, 0.4):
        box(mb, fw @ T((x, 0, 0)), 0.03, 0.7, 0.0, 0.03, "M_Dark")
    for q in cham(1.72, 0.84, 0.14):
        bolt(m.bolts, fw @ Vector((q[0], q[1], 0.1)), Vector((0, -1, 0)), r=0.024)
    # topo: deck com grade, guarda-corpo, chaminé, postes de luz
    lathe(mb, [(0.0, zt), (2.3, zt), (2.3, zt + 0.14), (0.0, zt + 0.14)], "M_Metal", segs=8, a0=a0, a1=a0 + 360)
    lathe(mb, [(2.28, zt - 0.02), (2.34, zt - 0.02), (2.34, zt + 0.16), (2.28, zt + 0.16)], "M_Trim", segs=8, a0=a0, a1=a0 + 360, closed=True)
    rp = [(2.2 * math.cos(math.radians(a0 + 45 * k)), 2.2 * math.sin(math.radians(a0 + 45 * k))) for k in range(8)]
    railing(mb, rp, zt + 0.14, h=1.0, closed=True)
    cyl(mb, (0, 0.2, zt + 0.14), (0, 0.2, 7.4), 0.5, "M_Metal", n=20)
    for z in (6.0, 6.9):
        ring(mb, T((0, 0.2, 0)), 0.5, 0.56, z, z + 0.1, "M_Joint", segs=20)
    ring(mb, T((0, 0.2, 0)), 0.42, 0.6, 7.4, 7.55, "M_Trim", segs=20)
    m.sockets.append(("Smoke_Point", frame(Vector((0, 0.2, 7.55)), UP)))   # boca da chaminé (fumaça/calor)
    for x in (-0.9, 0.9):
        cyl(mb, (x, 0.6, zt + 0.14), (x, 0.6, 6.6), 0.13, "M_Metal", n=10)
        ring(mb, T((x, 0.6, 0)), 0.12, 0.17, 6.6, 6.7, "M_Joint", segs=10)
    bblk(mb, -0.9, 0.9, -1.2, -0.4, zt + 0.14, zt + 0.75, "M_Panel", 0.03)
    for (x, y) in (rp[5], rp[6]):
        bar(mb, (x, y, zt + 0.14), (x, y, zt + 1.6), 0.04, "M_Dark", n=8)
        bblk(mb, x - 0.22, x + 0.22, y - 0.12, y + 0.12, zt + 1.6, zt + 1.7, "M_Dark", 0.02)
        blk(mb, x - 0.19, x + 0.19, y - 0.1, y + 0.1, zt + 1.585, zt + 1.6, "M_Light")
    # escada de marinheiro (frente-direita)
    th = math.radians(-45)
    d = Vector((math.cos(th), math.sin(th), 0))
    ladder(mb, d * (Rb * cosk + 0.55) + Vector((0, 0, 0.92)), d * (2.25) + Vector((0, 0, zt + 0.14)), d)
    for z in (1.6, 3.2, 4.6):
        ap = rz(z) * cosk
        beam(mb, d * ap + Vector((0, 0, z)), d * (ap + 0.5 - (z - 0.92) * 0.07) + Vector((0, 0, z)), 0.05, 0.05, "M_Joint")
    # armário de controle (trás-direita)
    cabinet(m, 2.3, 3.6, 1.3, 2.9, 0.0, 2.1)
    screen(mb, F(3.6, 2.1, 1.5, (1, 0, 0)), 0.8, 0.45)
    louver(mb, F(2.95, 2.9, 0.8, (0, 1, 0)), 0.7, 0.6, 5)
    # portas: minério entra (−X), ferro sai (+X), H₂ entra e vapor d'água sai pelos canos
    m.port("In_1", (-4, 0, TUBE_Z), -X, stub=1.6)
    m.port("Out_1", (4, 0, TUBE_Z), X, stub=1.6)
    m.port("Pipe_In_1", (-4, 2.6, TUBE_Z), -X, stub=0.4)
    m.port("Pipe_Out_1", (4, -2.6, TUBE_Z), X, stub=0.4)
    pipe(mb, [(-3.65, 2.6, TUBE_Z), (-3.1, 2.6, TUBE_Z), (-3.1, 2.6, 3.4), (-1.55, 1.3, 3.4)])
    pipe(mb, [(3.65, -2.6, TUBE_Z), (3.1, -2.6, TUBE_Z), (3.1, -2.6, 2.9), (1.7, -1.42, 2.9)])
    for x, y in ((-3.1, 2.6), (3.1, -2.6)):
        bblk(mb, x - 0.15, x + 0.15, y - 0.15, y + 0.15, 0.0, 0.08, "M_Metal", 0.01)
        bar(mb, (x, y, 0.08), (x, y, TUBE_Z - 0.1), 0.05, "M_Dark", n=6)
    m.status((0.0, -Rb * cosk - 0.06, 3.05), (0, -1, 0))
    m.rate_panel((0.0, -Rb * cosk - 0.2, 3.55))
    m.power((0.0, 2.368, 1.5), (0, 1, 0))               # tomada atrás, longe da chaminé (D40)
    return m.done()


def robot_arm(m, i, base, reach_dir, lean=35, k=1.0):
    """Braço robótico de 3 partes (base girante, braço, antebraço+garra) com pivôs nas juntas."""
    base = Vector(base)
    rd = Vector(reach_dir).normalized()
    bm_, um, fm = MB(), MB(), MB()
    cyl(bm_, base, base + Vector((0, 0, 0.12)), 0.26, "M_Joint", n=16)
    cyl(bm_, base + Vector((0, 0, 0.12)), base + Vector((0, 0, 0.38)), 0.19, "M_Trim", n=16)
    sh = base + Vector((0, 0, 0.48))
    side = rd.cross(UP).normalized()
    bblk(bm_, -0.14, 0.14, -0.14, 0.14, 0.36, 0.52, "M_Trim", 0.03, fr=T(base) @ Matrix.Rotation(math.atan2(rd.y, rd.x), 4, "Z"))
    cyl(um, sh - side * 0.17, sh + side * 0.17, 0.12, "M_Joint", n=14)
    el = sh + (rd * math.sin(math.radians(lean)) + UP * math.cos(math.radians(lean))) * 0.75
    beam(um, sh, el, 0.17, 0.2, "M_Trim", up=side)
    cyl(fm, el - side * 0.13, el + side * 0.13, 0.1, "M_Joint", n=14)
    wr = el + (rd * 0.95 + UP * -0.35).normalized() * 0.62
    beam(fm, el, wr, 0.13, 0.14, "M_Trim", up=side)
    cyl(fm, wr, wr + (wr - el).normalized() * 0.1, 0.075, "M_Joint", n=12)
    g = wr + (wr - el).normalized() * 0.1
    tool = g + Vector((0, 0, -0.18))
    cyl(fm, g, tool, 0.04, "M_Metal", n=8)
    for s in (-1, 1):
        beam(fm, tool + side * s * 0.05, tool + side * s * 0.05 + Vector((0, 0, -0.12)), 0.03, 0.05, "M_Dark", up=rd)
    for mm in (bm_, um, fm):  # escala em torno da base
        mm.v = [base + (v - base) * k for v in mm.v]
    sh, el = base + (sh - base) * k, base + (el - base) * k
    m.part(f"RobotArm_{i}", bm_, base)
    m.part(f"RobotArm_{i}_Upper", um, sh, parent=f"RobotArm_{i}")
    m.part(f"RobotArm_{i}_Fore", fm, el, parent=f"RobotArm_{i}_Upper")


def build_montadora():
    m = Mach("montadora")
    mb = m.body
    x0, x1, y0, y1 = -3.5, 3.5, -2.0, 2.0
    zb, zr, ztop = 0.9, 2.65, 3.25
    cabinet(m, x0 + 0.85, x1 - 0.85, y0, y1, 0.0, zb, corners=False)
    for xa, xb in ((x0, x0 + 0.85), (x1 - 0.85, x1)):
        cabinet(m, xa, xb, y0, y1, 0.0, ztop)
    cabinet(m, x0 + 0.85, x1 - 0.85, y0, y1, zr, ztop, corners=False)
    bblk(mb, x0 + 0.85, x1 - 0.85, y1 - 0.18, y1, zb, zr, "M_Panel")
    for i in range(1, 5):
        x = x0 + 0.85 + (x1 - x0 - 1.7) * i / 5
        blk(mb, x - 0.02, x + 0.02, y1 - 0.2, y1 - 0.18, zb, zr, "M_Joint")
        blk(mb, x - 0.3, x + 0.3, y1 - 0.2, y1 - 0.18, zr - 0.25, zr - 0.2, "M_Light")
    # janelão frontal com moldura chanfrada amarela
    ww, wh = x1 - x0 - 1.7, zr - zb
    fw = F(0, y0, (zb + zr) / 2, (0, -1, 0))
    prism(mb, fw, cham(ww + 0.04, wh + 0.04, 0.3), -0.04, 0.08, "M_Joint", inner=cham(ww - 0.16, wh - 0.16, 0.24))
    prism(mb, fw, cham(ww - 0.12, wh - 0.12, 0.25), 0.04, 0.1, "M_Trim", inner=cham(ww - 0.22, wh - 0.22, 0.22))
    for x in (-ww / 6, ww / 6):
        box(mb, fw @ T((x, 0, 0)), 0.08, wh - 0.18, -0.02, 0.07, "M_Joint")
    prism(m.glass, fw, cham(ww - 0.16, wh - 0.16, 0.24), -0.02, -0.01, "M_ViewGlass")
    for q in cham(ww - 0.06, wh - 0.06, 0.27):
        bolt(m.bolts, fw @ Vector((q[0], q[1], 0.08)), Vector((0, -1, 0)), r=0.024)
    # interior: piso, esteira, peças, luz
    blk(mb, x0 + 0.85, x1 - 0.85, y0 + 0.1, y1 - 0.18, zb - 0.02, zb, "M_Dark")
    bblk(mb, x0 + 0.85, x1 - 0.85, -0.95, -0.35, zb, zb + 0.32, "M_Joint", 0.02)
    blk(mb, x0 + 0.85, x1 - 0.85, -0.9, -0.4, zb + 0.32, zb + 0.34, "M_Metal")
    for x in (-1.6, 0.0, 1.6):
        bblk(mb, x - 0.3, x + 0.3, -0.85, -0.45, zb + 0.34, zb + 0.4, "M_Glass", 0.01)
        bblk(mb, x - 0.22, x + 0.22, -0.8, -0.5, zb + 0.4, zb + 0.6, "M_Metal", 0.03)
        bblk(mb, x - 0.1, x + 0.1, -0.75, -0.55, zb + 0.6, zb + 0.7, "M_Metal", 0.02)
    blk(mb, x0 + 0.9, x1 - 0.9, -0.4, 0.4, zr - 0.04, zr, "M_Light")
    robot_arm(m, 1, (-1.3, 0.5, zb), (-0.25, -1, 0), lean=50, k=1.4)
    robot_arm(m, 2, (1.3, 0.5, zb), (0.25, -1, 0), lean=42, k=1.4)
    # teto: ar-condicionado, canos, grades
    cabinet(m, -2.6, -1.0, 0.0, 1.5, ztop, ztop + 0.6, corners=False, seams=False)
    louver(mb, F(-1.8, -0.0, ztop + 0.3, (0, -1, 0)), 1.2, 0.4, 4)
    pipe(mb, [(0.3, 1.2, ztop), (0.3, 1.2, ztop + 0.7), (1.5, 1.2, ztop + 0.7), (1.5, 1.2, ztop)], r=0.12)
    for x in (0.6, 1.9):
        louver(mb, F(x, -1.0, ztop + 0.005, (0, 0, 1)), 0.7, 0.5, 4)
    railing(mb, [(x0 + 0.1, y1 - 0.1), (x0 + 0.1, y0 + 0.1), (-2.8, y0 + 0.1)], ztop, h=0.9)
    railing(mb, [(2.8, y0 + 0.1), (x1 - 0.1, y0 + 0.1), (x1 - 0.1, y1 - 0.1)], ztop, h=0.9)
    louver(mb, F(x0 + 0.425, y0, 1.5, (0, -1, 0)), 0.5, 1.4, 8)
    screen(mb, F(x1 - 0.425, y0, 1.7, (0, -1, 0)), 0.5, 0.36)
    m.port("In_1", (-4, 0, TUBE_Z), -X, stub=0.5)
    m.port("In_2", (-4, -1.4, TUBE_Z), -X, stub=0.5)
    m.port("Out_1", (4, 0, TUBE_Z), X, stub=0.5)
    m.status((x1 - 0.42, y0 + 0.3, ztop))
    m.rate_panel((x1 - 1.4, y0 + 0.3, ztop + 0.9))
    m.power((2.5, 2.0, 1.5), (0, 1, 0))                 # tomada atrás (D40)
    return m.done()


def build_moxie():
    m = Mach("moxie")
    mb = m.body
    cabinet(m, -1.8, 0.75, -1.45, 1.45, 0.0, 2.6)
    # ventoinha atrás da grade (frente): moldura com furo redondo, fundo escuro, motor fixo, grade na frente
    fc = F(-0.525, -1.45, 1.3, (0, -1, 0))
    rf, n = 0.82, 32
    sq = [(min(1.0 / max(abs(math.cos(a)), 1e-6), 0.95 / max(abs(math.sin(a)), 1e-6)) * math.cos(a),
           min(1.0 / max(abs(math.cos(a)), 1e-6), 0.95 / max(abs(math.sin(a)), 1e-6)) * math.sin(a))
          for a in (2 * math.pi * i / n for i in range(n))]
    prism(mb, fc, sq, 0.0, 0.05, "M_Joint", inner=circle(rf, n))
    prism(mb, fc, circle(rf, n), -0.01, 0.004, "M_Dark")
    ring(mb, fc, rf, rf + 0.06, 0.0, 0.17, "M_Trim", segs=n)
    prism(mb, fc, circle(0.2, 16), 0.0, 0.05, "M_Joint")
    for i in range(-4, 5):
        y = i * 0.17
        hx = math.sqrt(max(rf * rf - y * y, 0.0))
        bar(mb, fc @ Vector((-hx, y, 0.16)), fc @ Vector((hx, y, 0.16)), 0.012, "M_Metal", n=6)
    ring(mb, fc, 0.42, 0.45, 0.15, 0.17, "M_Metal", segs=24)
    for q in circle(rf + 0.03, 12, math.pi / 12):
        bolt(m.bolts, fc @ Vector((q[0], q[1], 0.17)), Vector((0, -1, 0)), r=0.016, h=0.01)
    fm = MB()   # pás (animadas: giram no eixo da moldura, −Y)
    prism(fm, fc, circle(0.15, 16), 0.05, 0.12, "M_Joint")
    lathe(fm, [(0.1, 0.12), (0.06, 0.14), (0.0, 0.15)], "M_Metal", segs=16, fr=fc)
    for k in range(6):
        a = 2 * math.pi * k / 6
        box(fm, fc @ Matrix.Rotation(a, 4, "Z") @ T((0.46, 0, 0.085)) @ Matrix.Rotation(math.radians(28), 4, "X"),
            0.62, 0.2, -0.008, 0.008, "M_Metal")
    m.part("Fan", fm, fc @ Vector((0, 0, 0.085)))
    louver(mb, F(-1.8, 0.0, 1.3, (-1, 0, 0)), 2.1, 1.9, 12)
    # pilha (eletrólise de óxido sólido) + coletor
    sx, sy = -0.55, 0.35
    cyl(mb, (sx, sy, 2.6), (sx, sy, 4.25), 0.58, "M_Panel", n=20)
    for z in (2.85, 3.4, 3.95):
        ring(mb, T((sx, sy, 0)), 0.58, 0.64, z, z + 0.1, "M_Joint" if z != 3.4 else "M_Trim", segs=20)
    for k in range(8):
        a = math.radians(22.5 + 45 * k)
        beam(mb, (sx + 0.585 * math.cos(a), sy + 0.585 * math.sin(a), 2.65), (sx + 0.585 * math.cos(a), sy + 0.585 * math.sin(a), 4.2),
             0.035, 0.012, "M_Joint", up=Vector((math.cos(a), math.sin(a), 0)))
    gm = MB()   # faixa ciano na pilha (animada: "respira")
    ring(gm, T((sx, sy, 0)), 0.58, 0.61, 3.12, 3.24, "M_Charge", segs=20)
    m.part("Glow", gm, (sx, sy, 3.18))
    lathe(mb, [(0.62, 4.25), (0.64, 4.33), (0.38, 4.55), (0.0, 4.6)], "M_Metal", segs=20, fr=T((sx, sy, 0)))
    cyl(mb, (sx, sy, 4.55), (sx, sy, 4.9), 0.12, "M_Dark", n=10)
    pipe(mb, [(sx + 0.55, sy, 3.7), (0.55, sy, 3.7), (0.55, sy, 3.2), (1.3, -0.3, 3.2), (1.35, -0.4, 2.85)], r=0.09)
    pipe(mb, [(sx - 0.55, sy, 3.2), (-1.6, sy, 3.2), (-1.6, sy, 2.6)], r=0.08)
    bblk(mb, -1.6, -0.9, -1.2, -0.5, 2.6, 2.95, "M_Panel", 0.03)
    louver(mb, F(-1.25, -1.2, 2.775, (0, -1, 0)), 0.55, 0.22, 3)
    # tanque de O₂ (branco, faixas) num berço
    tx, ty = 1.35, -0.4
    tank(mb, (tx, ty, 0.4), 0.56, 2.45)
    for z in (0.85, 2.3):
        ring(mb, T((tx, ty, 0)), 0.555, 0.59, z, z + 0.1, "M_Joint", segs=24)
    ring(mb, T((tx, ty, 0)), 0.555, 0.58, 1.45, 1.7, "M_Trim", segs=24)
    bblk(mb, tx - 0.58, tx + 0.58, ty - 0.58, ty + 0.58, 0.0, 0.45, "M_Joint", 0.03)
    blk(mb, tx - 0.6, tx + 0.6, ty - 0.6, ty + 0.6, 0.32, 0.37, "M_Trim")
    m.port("Pipe_Out_1", (2.0, 0.6, TUBE_Z), X, stub=0.3)
    pipe(mb, [(tx + 0.3, ty + 0.45, TUBE_Z), (tx + 0.3, 0.6, TUBE_Z), (1.7, 0.6, TUBE_Z)], r=PIPE_R)
    # painel lateral (tela) e caixa elétrica
    cabinet(m, 0.75, 1.35, 0.55, 1.35, 0.0, 1.9, corners=False, seams=False)
    screen(mb, F(1.05, 0.55, 1.4, (0, -1, 0)), 0.36, 0.26)
    m.status((0.45, -1.2, 2.6))
    m.rate_panel((-0.2, -1.1, 3.6))
    m.power((0.0, 1.45, 1.5), (0, 1, 0))                # tomada atrás (D40)
    return m.done()


def build_sabatier():
    m = Mach("sabatier")
    mb = m.body
    zt0, th = 0.55, 2.7
    for x in (-2.35, 2.35):
        tank(mb, (x, 0, zt0), 0.95, th, mat="M_White", segs=24)
        for z in (zt0 + 0.55, zt0 + th - 0.55):
            ring(mb, T((x, 0, 0)), 0.945, 0.985, z, z + 0.1, "M_Trim", segs=24)
        ring(mb, T((x, 0, 0)), 0.945, 0.97, zt0 + th / 2 - 0.02, zt0 + th / 2 + 0.02, "M_Joint", segs=24)
        for k in range(6):
            a = math.radians(30 + 60 * k)
            beam(mb, (x + 0.97 * math.cos(a), 0.97 * math.sin(a), zt0 + 0.6), (x + 0.97 * math.cos(a), 0.97 * math.sin(a), zt0 + th - 0.6),
                 0.04, 0.012, "M_Joint", up=Vector((math.cos(a), math.sin(a), 0)))
        for k in range(4):  # pés
            a = math.radians(45 + 90 * k)
            p = Vector((x + 0.7 * math.cos(a), 0.7 * math.sin(a), 0))
            beam(mb, p + Vector((0, 0, 0.0)), p * 1.0 + Vector((0, 0, zt0 + 0.35)), 0.14, 0.14, "M_Joint")
            blk(mb, p.x - 0.15, p.x + 0.15, p.y - 0.15, p.y + 0.15, 0.0, 0.06, "M_Metal")
        cyl(mb, (x, 0, zt0 + th - 0.05), (x, 0, zt0 + th + 0.25), 0.12, "M_Metal", n=10)
    # reator (serpentina) entre os tanques
    for k in range(5):
        y = -0.5 + 0.25 * k
        ring(mb, frame(Vector((0, y, 2.5)), Y), 0.34, 0.42, -0.06, 0.06, "M_Metal", segs=18)
    cm = MB()   # serpentina (animada: brilha)
    helix(cm, (-1.25, 0, 2.5), X, 0.38, 0.25, 10, 0.055, "M_Coil", seg=10)
    m.part("Coil", cm, (0, 0, 2.5))
    for x in (-1.3, 1.3):
        cyl(mb, (x, 0, 2.5), (x + (0.1 if x > 0 else -0.1), 0, 2.5), 0.2, "M_Joint", n=12)
    pipe(mb, [(-1.4, 0, 2.5), (-1.45, 0, 2.5)], r=0.12)
    # condensador (radiador aletado) embaixo
    cx0, cx1 = -1.05, 1.05
    blk(mb, cx0, cx1, -0.5, 0.5, 0.0, 0.15, "M_Joint")
    blk(mb, cx0, cx1, -0.5, 0.5, 1.55, 1.65, "M_Joint")
    for x in (cx0, cx1):
        for y in (-0.5, 0.5):
            blk(mb, x - 0.04, x + 0.04, y - 0.04, y + 0.04, 0.15, 1.55, "M_Joint")
    for i in range(18):
        x = cx0 + 0.1 + (cx1 - cx0 - 0.2) * i / 17
        blk(mb, x - 0.012, x + 0.012, -0.42, 0.42, 0.18, 1.52, "M_Metal")
    for z in (0.5, 1.2):
        bar(mb, (cx0, -0.46, z), (cx1, -0.46, z), 0.03, "M_Dark", n=6)
    pipe(mb, [(-1.45, -0.2, 2.2), (-1.0, -0.2, 2.2), (-0.8, -0.2, 1.65)], r=0.08)
    pipe(mb, [(0.8, 0.2, 1.65), (1.0, 0.2, 2.0), (1.45, 0.2, 2.0)], r=0.08)
    # portas de fluido: H₂ e CO₂ entram (−X), água e metano saem (+X)
    for nm, x, z, d in (("Pipe_In_1", -4, 1.0, -X), ("Pipe_In_2", -4, 1.8, -X), ("Pipe_Out_1", 4, 1.0, X), ("Pipe_Out_2", 4, 1.8, X)):
        m.port(nm, (x, 0, z), d, stub=0.3)
        sx = 1 if x > 0 else -1
        pipe(mb, [(sx * 3.7, 0, z), (sx * 3.25, 0, z)], r=PIPE_R)
        prism(mb, frame(Vector((sx * 3.25, 0, z)), -X * sx), circle(0.15, 12), -0.05, 0.05, "M_Joint")
    cabinet(m, -0.55, 0.55, -1.55, -0.95, 0.0, 1.3, corners=False, seams=False)
    screen(mb, F(0, -1.55, 0.95, (0, -1, 0)), 0.5, 0.3)
    bar(mb, (-0.3, -1.2, 1.3), (-0.3, -0.4, 1.6), 0.05, "M_Dark", n=6)
    # manômetro abaixo da tela: mostrador fixo + ponteiro (animado: oscila em torno do eixo −Y)
    fg = F(0, -1.55, 0.5, (0, -1, 0))
    prism(mb, fg, circle(0.2, 20), 0.0, 0.05, "M_Joint")
    prism(mb, fg, circle(0.165, 20), 0.05, 0.056, "M_White")
    for i in range(9):
        a = math.radians(225 - 270 * i / 8)
        mat = "M_PortOut" if i >= 7 else "M_Dark"
        box(mb, fg @ Matrix.Rotation(a - math.pi / 2, 4, "Z") @ T((0, 0.13, 0)), 0.012, 0.04, 0.056, 0.06, mat)
    nm = MB()
    box(nm, fg @ T((0, 0.055, 0)), 0.014, 0.13, 0.062, 0.068, "M_Dark")
    prism(nm, fg, circle(0.022, 10), 0.058, 0.072, "M_Trim")
    m.part("Gauge_Needle", nm, fg @ Vector((0, 0, 0.065)))
    # válvula de alívio no tanque da direita: corpo fixo + castelo (animado: sobe um pouco ao soltar vapor)
    vz = zt0 + th + 0.25
    cyl(mb, (2.35, 0, vz), (2.35, 0, vz + 0.12), 0.07, "M_Joint", n=12)
    cyl(mb, (2.35, 0, vz + 0.06), (2.5, 0, vz + 0.06), 0.035, "M_Metal", n=8)
    vm = MB()
    cyl(vm, (2.35, 0, vz + 0.12), (2.35, 0, vz + 0.2), 0.1, "M_Trim", n=14)
    cyl(vm, (2.35, 0, vz + 0.2), (2.35, 0, vz + 0.3), 0.025, "M_Metal", n=8)
    m.part("Valve", vm, (2.35, 0, vz + 0.12))
    m.sockets.append(("Steam_Point", frame(Vector((2.35, 0, vz + 0.32)), UP)))
    m.status((0.35, -1.25, 1.3))
    m.rate_panel((0.0, -1.0, 3.45))
    m.power((-2.5, 0.93, 1.5), (-0.13, 0.99, 0))         # tomada no vaso de trás (D40)
    return m.done()


def auger(mb, x, y, z_top, z_bot, r=0.26, turns=3.0):
    """Trado vertical: eixo, hélice (fita) e ponta quente."""
    cyl(mb, (x, y, z_top + 0.03), (x, y, z_bot + 0.12), 0.07, "M_Metal", n=12)
    ring(mb, T((x, y, 0)), 0.06, 0.12, z_top - 0.25, z_top - 0.08, "M_Joint", segs=12)
    seg = 16
    z0, z1 = z_top - 0.35, z_bot + 0.2
    pr = []
    for i in range(int(turns * seg) + 1):
        t = 2 * math.pi * i / seg
        z = z0 - (z0 - z1) * i / (turns * seg)
        c, s = math.cos(t), math.sin(t)
        pr.append([Vector((x + rr * c, y + rr * s, z + dz)) for rr, dz in ((0.06, 0.0), (r, 0.0), (r, 0.025), (0.06, 0.025))])
    for a, b in zip(pr, pr[1:]):
        for k in range(4):
            k2 = (k + 1) % 4
            mb.add([a[k], a[k2], b[k2], b[k]], [[0, 1, 2, 3]], "M_Metal")
    lathe(mb, [(0.0, z_bot), (0.1, z_bot + 0.16), (0.08, z_bot + 0.2)], "M_Hot", segs=12, fr=T((x, y, 0)))


def build_extrator_umidade():
    """Extrator de umidade (conceito design/fabrica/fluidos-v1/flu_02): 1×1 sobre a fundação; ponte com 3 trados
    aquecidos girando num leito de solo, coletor de vapor (tanque alto), condensador aletado e tanque de água com visor
    de nível; a água sai pelo cano Pipe_Out_1 (+X). Partes animadas: Auger_1..3 (giram em Z, pivô no topo do eixo),
    WaterLevel (escala em Z a partir da base do visor), Steam_Point (empty, vapor)."""
    m = Mach("extrator_umidade")
    mb = m.body
    zd = 0.18                                          # topo do skid (piso)
    bblk(mb, -1.95, 1.95, -1.95, 1.95, 0.0, zd, "M_Joint", 0.03)
    prism(mb, T((0, 0, 0)), rect(3.9, 3.9), zd - 0.05, zd + 0.01, "M_Trim", inner=rect(3.78, 3.78))
    for x in (-1.0, 0.0, 1.0):
        for y in (-1.95, 1.95):
            box(mb, F(x, y, zd / 2, (0, 1 if y > 0 else -1, 0)), 0.04, zd - 0.04, 0.0, 0.012, "M_Metal")
    # leito de solo aquecido (frente-esquerda)
    bx0, bx1, by0, by1 = -1.6, 0.5, -1.75, -0.25
    for (a, b, c, d) in ((bx0, bx1, by0, by0 + 0.08), (bx0, bx1, by1 - 0.08, by1), (bx0, bx0 + 0.08, by0, by1), (bx1 - 0.08, bx1, by0, by1)):
        bblk(mb, a, b, c, d, zd, 0.58, "M_Panel", 0.015)
    prism(mb, T(((bx0 + bx1) / 2, (by0 + by1) / 2, 0)), rect(bx1 - bx0 + 0.04, by1 - by0 + 0.04), 0.55, 0.6, "M_Trim",
          inner=rect(bx1 - bx0 - 0.16, by1 - by0 - 0.16))
    rnd = random.Random(7)
    n = 8
    soil = []
    for j in range(n + 1):
        for i in range(n + 1):
            u, v = i / n, j / n
            soil.append((bx0 + 0.08 + u * (bx1 - bx0 - 0.16), by0 + 0.08 + v * (by1 - by0 - 0.16),
                         0.42 + 0.05 * math.sin(math.pi * u) * math.sin(math.pi * v) + rnd.uniform(-0.025, 0.03)))
    mb.add(soil, [[j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i]
                  for j in range(n) for i in range(n)], "M_Ore")
    # ponte dos trados: travessa + duas colunas
    ay, ztop = -1.0, 1.95
    cabinet(m, -1.9, 0.8, -1.4, -0.6, 2.25, 2.85, corners=False, seams=False)
    for xa, xb in ((-1.9, -1.62), (0.52, 0.8)):
        cabinet(m, xa, xb, -1.3, -0.7, zd, 2.25, corners=False, seams=False, bands=False)
    for x in (-1.25, -0.55, 0.15):
        cyl(mb, (x, ay, 2.25), (x, ay, ztop), 0.2, "M_Panel", n=16)
        ring(mb, T((x, ay, 0)), 0.2, 0.22, ztop - 0.02, ztop + 0.06, "M_Trim", segs=16)
        box(mb, F(x, ay - 0.2, 2.1, (0, -1, 0)), 0.12, 0.05, 0.0, 0.02, "M_Charge")
    for i, x in enumerate((-1.25, -0.55, 0.15)):
        am = MB()
        auger(am, x, ay, ztop, 0.3)
        m.part(f"Auger_{i + 1}", am, (x, ay, ztop))
    # coletor de vapor (tanque alto, trás-esquerda) com janela ciano
    vx, vy = -1.1, 1.0
    tank(mb, (vx, vy, zd), 0.65, 3.3)
    for z in (0.75, 2.0, 3.0):
        ring(mb, T((vx, vy, 0)), 0.645, 0.68, z, z + 0.1, "M_Trim" if z == 2.0 else "M_Joint", segs=24)
    fv = F(vx, vy - 0.62, 1.4, (0, -1, 0))
    prism(mb, fv, cham(0.2, 0.9, 0.05), 0.0, 0.05, "M_Joint", inner=cham(0.12, 0.8, 0.04))
    prism(mb, fv, cham(0.12, 0.8, 0.04), -0.02, 0.03, "M_Charge")
    # condensador aletado (trás-meio)
    cabinet(m, -0.35, 0.85, 0.2, 1.8, zd, 2.9)
    louver(mb, F(0.25, 0.2, 1.7, (0, -1, 0)), 0.9, 1.6, 9)
    cyl(mb, (0.6, 1.5, 2.9), (0.6, 1.5, 3.35), 0.07, "M_Metal", n=10)          # respiro do vapor
    ring(mb, T((0.6, 1.5, 0)), 0.07, 0.11, 3.3, 3.38, "M_Trim", segs=10)
    m.sockets.append(("Steam_Point", frame(Vector((0.6, 1.5, 3.4)), UP)))
    # tanque de água (trás-direita) com visor de nível
    wx, wy, wr = 1.4, 0.9, 0.45
    tank(mb, (wx, wy, zd), wr, 2.5)
    for z in (0.5, 2.25):
        ring(mb, T((wx, wy, 0)), 0.445, 0.475, z, z + 0.08, "M_Joint", segs=24)
    vz0, vh = 0.75, 1.2
    fw = F(wx, wy - wr + 0.02, vz0 + vh / 2, (0, -1, 0))
    prism(mb, fw, cham(0.26, vh + 0.1, 0.05), 0.0, 0.05, "M_Joint", inner=cham(0.16, vh, 0.04))
    prism(mb, fw, rect(0.17, vh + 0.02), -0.06, 0.0, "M_Dark")
    for q in ((0, vh / 2 + 0.03), (0, -vh / 2 - 0.03)):
        bolt(m.bolts, fw @ Vector((q[0], q[1], 0.05)), Vector((0, -1, 0)), r=0.016, h=0.01)
    prism(m.glass, fw, rect(0.16, vh), 0.035, 0.04, "M_ViewGlass")
    wm = MB()
    box(wm, fw @ T((0, 0, 0)), 0.14, vh, 0.004, 0.02, "M_Charge")
    m.part("WaterLevel", wm, fw @ Vector((0, -vh / 2, 0.012)))
    for k in range(5):  # marcas de nível
        box(mb, fw @ T((0.1, -vh / 2 + vh * (k + 0.5) / 5, 0)), 0.04, 0.01, 0.05, 0.056, "M_Trim")
    # canos: ponte → coletor, coletor → condensador, condensador → tanque de água
    pipe(mb, [(-0.55, ay, 2.85), (-0.55, ay, 3.15), (-0.55, vy - 0.4, 3.15), (vx + 0.3, vy - 0.4, 3.15)], r=0.1)
    pipe(mb, [(vx, vy, 3.48), (vx, vy, 3.75), (0.25, vy, 3.75), (0.25, vy, 2.9)], r=0.12)
    pipe(mb, [(0.85, 1.35, 1.6), (wx, 1.32, 1.6)], r=0.09)
    m.port("Pipe_Out_1", (2.0, wy, TUBE_Z), X, stub=0.3)
    # guarda-corpo: lado esquerdo e frente-direita
    railing(mb, [(-1.88, -0.15), (-1.88, 1.88), (-1.85 + 1.0, 1.88)], zd, h=1.0)
    railing(mb, [(0.9, -1.88), (1.88, -1.88), (1.88, 0.35)], zd, h=1.0)
    m.status((0.55, -1.0, 2.85))
    m.rate_panel((-0.4, -0.2, 4.3))
    m.power((-1.9, -1.0, 1.5), (-1, 0, 0))               # tomada na lateral −X (D40)
    return m.done()


def build_extrator_umidade_domo():
    """Extrator de umidade v2, "domo coletor" (conceito design/fabrica/extrator-umidade-v2/umi_B; o v1 com brocas fica
    para comparar): 1×1 sobre a fundação. Domo de vidro baixo (M_ViewGlass) sobre base circular bege com faixas laranja e
    luzes âmbar; dentro, solo aquecido (Glow, M_Hot) com respiros; gotas no vidro (Drips, deslizam em −Z) caem numa
    canaleta que leva a água ao tanque lateral com visor (WaterLevel, escala em Z a partir da base); sai por Pipe_Out_1
    (+X). Steam_Point no respiro do topo."""
    m = Mach("extrator_umidade_domo")
    mb = m.body
    zd = 0.14
    C = Vector((-0.45, -0.25, 0))                       # centro do domo
    R, zb = 1.35, 0.52                                   # raio do vidro, topo da base circular
    # deck baixo
    bblk(mb, -1.95, 1.95, -1.95, 1.95, 0.0, zd, "M_Joint", 0.03)
    prism(mb, T((0, 0, 0)), rect(3.9, 3.9), zd - 0.04, zd + 0.01, "M_Trim", inner=rect(3.78, 3.78))
    prism(mb, T((1.0, 0.9, 0)), rect(1.6, 1.6), zd, zd + 0.02, "M_Metal", inner=rect(1.4, 1.4))
    # base circular: anel bege com faixa escura, presilhas laranja e luzes âmbar
    Tc = T(C)
    lathe(mb, [(R - 0.08, zd), (R + 0.16, zd), (R + 0.16, zb - 0.06), (R + 0.1, zb), (R - 0.08, zb)], "M_Panel",
          segs=40, closed=True, fr=Tc)
    ring(mb, Tc, R + 0.15, R + 0.19, zd, zd + 0.1, "M_Joint", segs=40)
    ring(mb, Tc, R + 0.1, R + 0.14, zb - 0.02, zb + 0.02, "M_Joint", segs=40)
    for k in range(8):
        a = math.radians(22.5 + 45 * k)
        n = Vector((math.cos(a), math.sin(a), 0))
        box(mb, frame(C + n * (R + 0.16) + Vector((0, 0, (zd + zb) / 2)), n, UP), 0.16, zb - zd + 0.04, 0.0, 0.04, "M_Trim")
        bolt(m.bolts, C + n * (R + 0.2) + Vector((0, 0, (zd + zb) / 2 + 0.08)), n, r=0.016, h=0.01)
    for k in range(8):
        a = math.radians(45 * k)
        n = Vector((math.cos(a), math.sin(a), 0))
        box(mb, frame(C + n * (R + 0.16) + Vector((0, 0, zd + 0.16)), n, UP), 0.3, 0.05, 0.0, 0.012, "M_Hot")
    # solo dentro (disco com relevo) + respiros
    rnd = random.Random(11)
    zs = zb - 0.06
    ns, nr = 24, 4
    verts = [C + Vector((0, 0, zs + 0.03))]
    for j in range(1, nr + 1):
        for i in range(ns):
            a = 2 * math.pi * i / ns
            rr = (R - 0.06) * j / nr
            verts.append(C + Vector((rr * math.cos(a), rr * math.sin(a), zs + (rnd.uniform(-0.02, 0.04) if j < nr else 0.0))))
    faces = [[0, 1 + (i + 1) % ns, 1 + i] for i in range(ns)]
    for j in range(nr - 1):
        a0, a1 = 1 + j * ns, 1 + (j + 1) * ns
        faces += [[a0 + i, a0 + (i + 1) % ns, a1 + (i + 1) % ns, a1 + i] for i in range(ns)]
    mb.add(verts, faces, "M_Ore")
    gm = MB()   # solo aquecido: fissuras e respiros brilhando (Glow)
    vents = [(-0.7, 0.35), (0.3, 0.5), (0.65, -0.35), (-0.15, -0.75), (-0.85, -0.45), (0.05, 0.0)]
    for vx, vy in vents:
        p = C + Vector((vx, vy, zs + 0.035))
        cyl(mb, p, p + Vector((0, 0, 0.06)), 0.07, "M_Joint", n=8)
        cyl(gm, p + Vector((0, 0, 0.06)), p + Vector((0, 0, 0.065)), 0.045, "M_Hot", n=8)
        for k in range(3):
            a = rnd.uniform(0, 2 * math.pi)
            q = p + Vector((math.cos(a), math.sin(a), 0)) * rnd.uniform(0.2, 0.32)
            beam(gm, p + Vector((0, 0, 0.005)), q + Vector((0, 0, 0.005)), 0.035, 0.02, "M_Hot")
    ring(gm, Tc, R - 0.2, R - 0.08, zs + 0.005, zs + 0.02, "M_Hot", segs=40)
    m.part("Glow", gm, C + Vector((0, 0, zs)))
    # domo de vidro (achatado) + aro do topo com respiro e luz de estado
    hd, rt = 0.85, 0.42
    prof = []
    for i in range(9):
        t = math.radians(90 * i / 8)
        r = R * math.cos(t)
        if r < rt:
            break
        prof.append((r, zb + hd * math.sin(t)))
    zt = prof[-1][1]
    lathe(m.glass, prof + [(prof[-1][0] - 0.01, zt)], "M_ViewGlass", segs=40, fr=Tc)
    # nervuras do domo (o vidro é quase invisível) + aro do meio
    for k in range(8):
        a = math.radians(22.5 + 45 * k)
        d = Vector((math.cos(a), math.sin(a), 0))
        pts = [C + d * (r + 0.012) + Vector((0, 0, z)) for r, z in prof]
        for p0, p1 in zip(pts, pts[1:]):
            beam(mb, p0, p1, 0.045, 0.03, "M_Joint")
    zm = prof[3][1]
    ring(mb, Tc, prof[3][0] - 0.005, prof[3][0] + 0.02, zm - 0.02, zm + 0.02, "M_Joint", segs=40)
    lathe(mb, [(rt - 0.02, zt - 0.06), (rt + 0.14, zt - 0.06), (rt + 0.14, zt + 0.03), (0.3, zt + 0.1), (0.0, zt + 0.1)],
          "M_Panel", segs=24, fr=Tc)
    for k in range(4):
        a = math.radians(45 + 90 * k)
        n = Vector((math.cos(a), math.sin(a), 0))
        box(mb, frame(C + n * (rt + 0.14) + Vector((0, 0, zt - 0.02)), n, UP), 0.14, 0.1, 0.0, 0.03, "M_Trim")
    cyl(mb, C + Vector((0, 0, zt + 0.1)), C + Vector((0, 0, zt + 0.26)), 0.22, "M_Joint", n=16)
    ring(mb, Tc, 0.22, 0.24, zt + 0.22, zt + 0.26, "M_Trim", segs=16)
    louver(mb, F(C.x, C.y - 0.22, zt + 0.18, (0, -1, 0)), 0.2, 0.08, 2)
    m.status((C.x, C.y, zt + 0.26), k=0.9)
    m.sockets.append(("Steam_Point", frame(C + Vector((0.16, 0.0, zt + 0.3)), UP)))
    # gotas no vidro (Drips: o Unity faz deslizar em −Z e volta)
    dm = MB()
    for i in range(26):
        t = math.radians(rnd.uniform(15, 60))
        a = rnd.uniform(-1.6, 1.9)
        n = Vector((math.cos(t) * math.cos(a), math.cos(t) * math.sin(a), math.sin(t)))
        p = C + Vector((R * math.cos(t) * math.cos(a), R * math.cos(t) * math.sin(a), zb + hd * math.sin(t))) - n * 0.02
        s = rnd.uniform(0.018, 0.035)
        lathe(dm, [(0.0, -s * 1.6), (s, -s * 0.2), (s * 0.6, s * 0.6), (0.0, s)], "M_Glass", segs=6,
              fr=frame(p, UP, Vector((1, 0, 0))))
    m.part("Drips", dm, C + Vector((0, 0, zb)))
    # canaleta por dentro do vidro (arco), com água, descendo até a saída para o tanque
    gr, a0, a1 = R - 0.12, -50.0, 35.0
    for k in range(12):
        t0 = math.radians(a0 + (a1 - a0) * k / 12)
        t1 = math.radians(a0 + (a1 - a0) * (k + 1) / 12)
        z0, z1 = 0.95 - 0.3 * k / 12, 0.95 - 0.3 * (k + 1) / 12
        p0 = C + Vector((gr * math.cos(t0), gr * math.sin(t0), z0))
        p1 = C + Vector((gr * math.cos(t1), gr * math.sin(t1), z1))
        beam(mb, p0, p1, 0.14, 0.03, "M_Metal")
        for sgn in (-1, 1):
            nrm = Vector((math.cos(t0), math.sin(t0), 0)) * sgn * 0.07
            beam(mb, p0 + nrm + Vector((0, 0, 0.02)), p1 + nrm + Vector((0, 0, 0.02)), 0.015, 0.05, "M_Metal")
        beam(mb, p0 + Vector((0, 0, 0.02)), p1 + Vector((0, 0, 0.02)), 0.1, 0.006, "M_Charge")
    for t in (a0, (a0 + a1) / 2):
        tr = math.radians(t)
        p = C + Vector((gr * math.cos(tr), gr * math.sin(tr), 0))
        cyl(mb, p + Vector((0, 0, zb)), p + Vector((0, 0, 0.95 - 0.3 * (t - a0) / (a1 - a0))), 0.02, "M_Metal", n=6)
    te = math.radians(a1)
    gend = C + Vector((gr * math.cos(te), gr * math.sin(te), 0.65))
    # tanque lateral com visor de água
    wx, wy, wr = 1.2, 0.75, 0.45
    cabinet(m, wx - 0.55, wx + 0.55, wy - 0.55, wy + 0.55, zd, 0.6, corners=False, seams=False)
    louver(mb, F(wx, wy - 0.55, 0.37, (0, -1, 0)), 0.5, 0.18, 3)
    tank(mb, (wx, wy, 0.6), wr, 1.25)
    for z in (0.75, 1.75):
        ring(mb, T((wx, wy, 0)), wr - 0.005, wr + 0.03, z, z + 0.08, "M_Trim", segs=24)
    for k in range(4):
        a = math.radians(45 + 90 * k)
        n = Vector((math.cos(a), math.sin(a), 0))
        box(mb, frame(Vector((wx, wy, 1.27)) + n * wr, n, UP), 0.05, 1.0, -0.005, 0.02, "M_Joint")
    vz0, vh = 0.85, 0.85
    fw = F(wx, wy - wr + 0.02, vz0 + vh / 2, (0, -1, 0))
    prism(mb, fw, cham(0.34, vh + 0.1, 0.05), 0.0, 0.05, "M_Joint", inner=cham(0.24, vh, 0.04))
    prism(mb, fw, rect(0.25, vh + 0.02), -0.06, 0.0, "M_Dark")
    prism(m.glass, fw, rect(0.24, vh), 0.035, 0.04, "M_ViewGlass")
    wm = MB()
    box(wm, fw, 0.22, vh, 0.004, 0.02, "M_Charge")
    m.part("WaterLevel", wm, fw @ Vector((0, -vh / 2, 0.012)))
    for k in range(5):
        box(mb, fw @ T((0.14, -vh / 2 + vh * (k + 0.5) / 5, 0)), 0.04, 0.01, 0.05, 0.056, "M_Trim")
    # canos: canaleta → tanque; topo do domo → topo do tanque (vapor); tanque → saída
    pipe(mb, [gend, Vector((gend.x + 0.25, gend.y, 0.65)), Vector((wx - wr - 0.02, wy, 0.65))], r=0.07)
    pipe(mb, [C + Vector((0.22, 0.0, zt + 0.18)), Vector((C.x + 0.6, C.y, zt + 0.18)), Vector((C.x + 0.6, C.y, 2.1)),
              Vector((wx, C.y, 2.1)), Vector((wx, wy, 2.1)), Vector((wx, wy, 1.8))], r=0.08)
    pipe(mb, [Vector((wx + wr - 0.02, wy, TUBE_Z)), Vector((1.7, wy, TUBE_Z))], r=PIPE_R)
    ring(mb, frame(Vector((1.55, wy, TUBE_Z)), X), PIPE_R, PIPE_R + 0.02, -0.04, 0.04, "M_PortIn", segs=12)
    m.port("Pipe_Out_1", (2.0, wy, TUBE_Z), X, stub=0.3)
    m.rate_panel((C.x, C.y, 2.55))
    m.power((-1.6, -1.6, 1.4), (-0.7071, -0.7071, 0), post=True)   # poste no canto: o domo não tem parede (D40)
    return m.done()


def build_fabricador():
    m = Mach("fabricador")
    mb = m.body
    x0, x1, y0, y1 = -1.0, 1.0, -0.72, 0.72
    zb, zw0, zw1, zt = 0.12, 0.5, 1.4, 1.62
    for x in (x0 + 0.15, x1 - 0.15):
        for y in (y0 + 0.15, y1 - 0.15):
            prism(mb, T((x, y, 0)), circle(0.07, 8), 0.0, 0.03, "M_Metal")
            prism(mb, T((x, y, 0)), circle(0.035, 8), 0.03, zb, "M_Metal")
    cabinet(m, x0, x1, y0, y1, zb, zw0, mat="M_Dark", corners=False, seams=False)
    louver(mb, F(-0.2, y0, 0.3, (0, -1, 0)), 0.9, 0.14, 3)
    cabinet(m, x0, x1, y0, y1, zw1, zt, mat="M_Dark", corners=False, seams=False)
    cabinet(m, x0, x0 + 0.18, y0, y1, zw0, zw1, mat="M_Dark", corners=False, seams=False, bands=False)
    cabinet(m, 0.55, x1, y0, y1, zw0, zw1, mat="M_Dark", corners=False, seams=False, bands=False)
    bblk(mb, x0 + 0.18, 0.55, y1 - 0.06, y1, zw0, zw1, "M_Dark", 0.01)
    # moldura amarela-laranja chanfrada do visor + cantoneiras
    ww, wh = 0.55 - (x0 + 0.18), zw1 - zw0
    cxw = (0.55 + x0 + 0.18) / 2
    fw = F(cxw, y0, (zw0 + zw1) / 2, (0, -1, 0))
    prism(mb, fw, cham(ww + 0.12, wh + 0.12, 0.12), 0.0, 0.05, "M_Trim", inner=cham(ww - 0.04, wh - 0.04, 0.08))
    prism(m.glass, fw, cham(ww - 0.03, wh - 0.03, 0.08), -0.01, -0.004, "M_ViewGlass")
    for x in (x0, x1):
        for z0_, z1_ in ((zb, zb + 0.18), (zt - 0.18, zt)):
            blk(mb, x - 0.04 if x == x0 else x - 0.2, x + 0.2 if x == x0 else x + 0.04, y0 - 0.04, y0 + 0.2, z0_, z1_, "M_Trim")
    blk(mb, -0.3, 0.3, y1 - 0.2, y1 + 0.02, zt, zt + 0.06, "M_Joint")
    bar(mb, (-0.25, y0 - 0.06, zt - 0.08), (0.25, y0 - 0.06, zt - 0.08), 0.02, "M_Trim", n=6)
    # interior: mesa de impressão, peça, colunas Z, trilhos Y
    ix0, ix1, iy0, iy1 = x0 + 0.2, 0.53, y0 + 0.08, y1 - 0.08
    gz = zw1 - 0.34
    blk(mb, ix0, ix1, iy0, iy1, zw0, zw0 + 0.02, "M_Joint")
    bblk(mb, ix0 + 0.08, ix1 - 0.08, iy0 + 0.1, iy1 - 0.1, zw0 + 0.02, zw0 + 0.07, "M_Metal", 0.01)
    # (a peça sendo impressa é animada no Unity: FabricatorView + shader Marte/Printing)
    for x in (ix0 + 0.03, ix1 - 0.03):
        for y in (iy0 + 0.03, iy1 - 0.03):
            bar(mb, (x, y, zw0), (x, y, zw1), 0.015, "M_Metal", n=6)
    for x in (ix0 + 0.05, ix1 - 0.05):
        blk(mb, x - 0.025, x + 0.025, iy0, iy1, gz - 0.02, gz + 0.02, "M_Metal")
    blk(mb, ix0, ix1, iy0, iy1, zw1 - 0.02, zw1, "M_Light")
    # pórtico (anda em Y) + cabeçote (anda em X, filho do pórtico)
    gm, hm = MB(), MB()
    bblk(gm, ix0 + 0.05, ix1 - 0.05, -0.04, 0.04, gz - 0.04, gz + 0.04, "M_Metal", 0.01)
    for x in (ix0 + 0.05, ix1 - 0.05):
        bblk(gm, x - 0.05, x + 0.05, -0.07, 0.07, gz - 0.06, gz + 0.06, "M_Trim", 0.01)
    bblk(hm, -0.18, -0.02, -0.1, 0.1, gz - 0.1, gz + 0.08, "M_Trim", 0.015)
    bblk(hm, -0.14, -0.06, -0.06, 0.06, gz - 0.2, gz - 0.1, "M_Dark", 0.01)
    lathe(hm, [(0.04, gz - 0.2), (0.012, gz - 0.27), (0.0, gz - 0.28)], "M_Metal", segs=10, fr=T((-0.1, 0, 0)))
    lathe(hm, [(0.008, gz - 0.27), (0.004, gz - 0.29), (0.0, gz - 0.3)], "M_Hot", segs=8, fr=T((-0.1, 0, 0)))
    m.part("Gantry", gm, ((ix0 + ix1) / 2, 0, gz))
    m.part("PrintHead", hm, (-0.1, 0, gz), parent="Gantry")
    m.sockets.append(("PrintBed", T(((ix0 + ix1) / 2, 0, zw0 + 0.07))))   # centro do topo da mesa (FabricatorView)
    # coluna de controle: tela, luz, botões
    screen(mb, F(0.775, y0, 1.0, (0, -1, 0)), 0.3, 0.22)
    for i, mat in enumerate(("M_Trim", "M_Glass", "M_Joint")):
        prism(mb, F(0.68 + i * 0.1, y0, 0.72, (0, -1, 0)), circle(0.03, 8), 0.0, 0.02, mat)
    louver(mb, F(x1, 0.2, 1.0, (1, 0, 0)), 0.5, 0.3, 4)
    # bandeja de saída (gaveta, +X) com peças prontas
    tm = MB()
    tz = 0.62
    blk(tm, x1, x1 + 0.7, -0.45, 0.45, tz - 0.04, tz, "M_Dark")
    prism(tm, T((x1 + 0.35, 0, 0)), rect(0.72, 0.92), tz - 0.05, tz - 0.01, "M_Glass", inner=rect(0.66, 0.86))
    for y in (-0.45, 0.45):
        blk(tm, x1, x1 + 0.7, y - 0.012, y + 0.012, tz, tz + 0.14, "M_ViewGlass")
    blk(tm, x1 + 0.69, x1 + 0.72, -0.45, 0.45, tz - 0.05, tz + 0.16, "M_Trim")
    bar(tm, (x1 + 0.76, -0.25, tz + 0.08), (x1 + 0.76, 0.25, tz + 0.08), 0.018, "M_Trim", n=6)
    for y in (-0.3, -0.05, 0.2):
        bblk(tm, x1 + 0.15, x1 + 0.5, y, y + 0.16, tz, tz + 0.1, "M_Metal", 0.01)
    m.part("OutputTray", tm, (x1, 0, tz))
    bblk(mb, x1 - 0.02, x1 + 0.06, -0.5, 0.5, tz - 0.1, tz + 0.22, "M_Trim", 0.01)
    # entrada de material (cano com anel azul, −X)
    m.port("Pipe_In_1", (x0 - 0.35, 0.25, 1.0), -X, stub=0.0)
    pipe(mb, [(x0 - 0.27, 0.25, 1.0), (x0, 0.25, 1.0)], r=0.1)
    pipe(mb, [(x0 - 0.2, 0.25, 0.92), (x0 - 0.2, 0.25, zb + 0.1), (x0, 0.25, zb + 0.1)], r=0.04, mat="M_Dark")
    m.status((0.85, y0 - 0.02, zt - 0.14), (0, -1, 0), k=0.6)
    m.rate_panel((0.0, -0.3, zt + 0.55), w=0.8, h=0.42)
    m.power((0.0, 0.72, 1.2), (0, 1, 0))                 # tomada atrás (máquina baixa) (D40)
    return m.done()


# ---------------------------------------------------------------- energia (D34, conceitos design/energia-v1)
def solar_surface(mb, fr, w, h, cols=6, rows=10):
    """Placa fotovoltaica centrada em `fr` (+Z = face que recebe o Sol, +Y = subida): costas escuras, células azuis,
    grade metálica fina e moldura clara com cantoneiras amarelas."""
    prism(mb, fr, rect(w, h), -0.07, -0.012, "M_Joint")
    prism(mb, fr, rect(w - 0.1, h - 0.1), -0.012, 0.0, "M_Solar")
    for i in range(1, cols):
        x = -w / 2 + 0.05 + (w - 0.1) * i / cols
        box(mb, fr @ T((x, 0, 0)), 0.018, h - 0.1, 0.0, 0.004, "M_Metal")
    for j in range(1, rows):
        y = -h / 2 + 0.05 + (h - 0.1) * j / rows
        box(mb, fr @ T((0, y, 0)), w - 0.1, 0.012, 0.0, 0.003, "M_Metal")
    prism(mb, fr, rect(w + 0.06, h + 0.06), -0.08, 0.018, "M_Panel", inner=rect(w - 0.1, h - 0.1))
    for sx in (-1, 1):
        for sy in (-1, 1):
            box(mb, fr @ T((sx * (w / 2 - 0.08), sy * (h / 2 - 0.08), 0)), 0.26, 0.26, -0.09, 0.03, "M_Trim")
    # longarinas nas costas
    for x in (-w / 3, 0.0, w / 3):
        box(mb, fr @ T((x, 0, 0)), 0.08, h - 0.2, -0.16, -0.07, "M_Metal")
    box(mb, fr @ T((0, 0, 0)), w - 0.3, 0.1, -0.2, -0.07, "M_Joint")


def junction_box(m, c, n=(0, -1, 0)):
    """Caixa de junção clara com luz de estado e o cabo descendo; empty Power = ponto de ligação na rede."""
    c, n = Vector(c), Vector(n).normalized()
    fr = frame(c, n)
    box(m.body, fr, 0.42, 0.5, -0.16, 0.0, "M_Panel")
    box(m.body, fr @ T((0, 0.16, 0)), 0.44, 0.05, -0.165, 0.005, "M_Trim")
    for q in ((-0.16, -0.19), (0.16, -0.19), (-0.16, 0.19), (0.16, 0.19)):
        bolt(m.bolts, fr @ Vector((q[0], q[1], 0.0)), n, r=0.014, h=0.01)
    m.status(fr @ Vector((0.1, -0.08, 0.0)), n, k=0.6)
    bar(m.body, fr @ Vector((-0.1, -0.25, -0.08)), Vector((c.x, c.y, 0.05)) + n * -0.08, 0.035, "M_Dark", n=6)
    m.sockets.append(("Power", frame(Vector((c.x, c.y, 0.05)), n)))


def leveling_foot(mb, bolts, x, y):
    prism(mb, T((x, y, 0)), circle(0.16, 10), 0.0, 0.05, "M_Metal")
    prism(mb, T((x, y, 0)), circle(0.06, 8), 0.05, 0.16, "M_Metal")
    prism(mb, T((x, y, 0)), circle(0.09, 10), 0.16, 0.26, "M_Trim")
    for q in circle(0.12, 4, math.pi / 4):
        bolt(bolts, Vector((x + q[0], y + q[1], 0.05)), UP, r=0.016, h=0.012)


def build_painel_solar():
    """Painel fixo (simples e barato): placa 3,6 × 2,6 m inclinada 30° num cavalete em A, pés niveladores.
    Face voltada para −Y (frente da peça). Cabe na fundação 4×4."""
    m = Mach("painel_solar")
    mb = m.body
    W, H, tilt = 3.6, 2.6, math.radians(30)
    cz = 1.55
    fr = T((0, 0.15, cz)) @ Matrix.Rotation(tilt, 4, "X")
    solar_surface(mb, fr, W, H)
    lo = fr @ Vector((0, -H / 2 + 0.2, -0.16))
    hi = fr @ Vector((0, H / 2 - 0.2, -0.16))
    for x in (-1.3, 1.3):
        fy, ry = -1.2, 1.35
        for y in (fy, ry):
            leveling_foot(mb, m.bolts, x, y)
        beam(mb, (x, fy, 0.26), (x, lo.y, lo.z), 0.1, 0.1, "M_Panel")
        beam(mb, (x, ry, 0.26), (x, hi.y, hi.z), 0.1, 0.1, "M_Panel")
        beam(mb, (x, fy, 0.45), (x, ry, 0.45), 0.08, 0.08, "M_Panel")
        beam(mb, (x, fy + 0.1, 0.45), (x, hi.y - 0.2, (hi.z + 0.45) / 2 + 0.2), 0.06, 0.06, "M_Metal")
        for p in ((x, lo.y, lo.z), (x, hi.y, hi.z)):
            box(mb, frame(Vector(p), Vector((1, 0, 0))), 0.22, 0.22, -0.07, 0.07, "M_Trim")
    beam(mb, (-1.3, 1.35, 0.45), (1.3, 1.35, 0.45), 0.07, 0.07, "M_Metal")
    beam(mb, (-1.3, 1.35, 0.45), (1.3, hi.y - 0.05, hi.z - 0.1), 0.05, 0.05, "M_Metal")
    junction_box(m, (1.3, 1.42, 1.0), (0, 1, 0))
    m.power((-1.75, 1.5, 1.4), (0, 1, 0), post=True)   # poste atrás, à esquerda (D40)
    return m.done()


def build_painel_rastreador():
    """Rastreador: mesma família do fixo, placa um pouco maior (4,0 × 2,9 m) num mastro com cabeça giratória.
    Partes animáveis: Head (gira em Z, seguindo o Sol) e Panel (filho do Head, inclina em X no eixo do suporte)."""
    m = Mach("painel_rastreador")
    mb = m.body
    # base aparafusada + mastro
    prism(mb, T((0, 0, 0)), circle(0.95, 24), 0.0, 0.12, "M_Metal")
    prism(mb, T((0, 0, 0)), circle(0.7, 24), 0.12, 0.22, "M_Joint")
    for q in circle(0.82, 12, math.pi / 12):
        bolt(m.bolts, Vector((q[0], q[1], 0.12)), UP, r=0.03, h=0.03)
    for k in range(6):
        a = math.radians(60 * k)
        beam(mb, (0.3 * math.cos(a), 0.3 * math.sin(a), 0.22), (0.7 * math.cos(a), 0.7 * math.sin(a), 0.22), 0.05, 0.35, "M_Panel",
             up=UP)
    cyl(mb, (0, 0, 0.2), (0, 0, 2.3), 0.27, "M_Metal", n=20)
    for z in (0.7, 1.6):
        ring(mb, T((0, 0, 0)), 0.27, 0.32, z, z + 0.1, "M_Trim", segs=20)
    ring(mb, T((0, 0, 0)), 0.27, 0.36, 2.15, 2.3, "M_Joint", segs=20)
    junction_box(m, (0, -0.28, 1.15))
    # cabeça giratória (coroa dentada + motor + garfo)
    hm = MB()
    prism(hm, T((0, 0, 0)), circle(0.48, 28), 2.3, 2.55, "M_Joint")
    for k in range(28):
        a = 2 * math.pi * k / 28
        box(hm, frame(Vector((0.5 * math.cos(a), 0.5 * math.sin(a), 2.42)), Vector((math.cos(a), math.sin(a), 0))), 0.06, 0.2, -0.03, 0.04, "M_Metal")
    prism(hm, T((0, 0, 0)), circle(0.42, 24), 2.55, 2.7, "M_Panel")
    ring(hm, T((0, 0, 0)), 0.42, 0.45, 2.6, 2.66, "M_Trim", segs=24)
    bblk(hm, 0.3, 0.75, -0.25, 0.25, 2.35, 2.85, "M_Panel", 0.03)       # motor
    cyl(hm, (0.75, 0, 2.6), (0.85, 0, 2.6), 0.15, "M_Joint", n=12)
    for x in (-0.55, 0.55):
        bblk(hm, x - 0.09, x + 0.09, -0.16, 0.16, 2.6, 3.2, "M_Panel", 0.03)
        cyl(hm, (x - 0.12, 0, 3.15), (x + 0.12, 0, 3.15), 0.13, "M_Trim", n=14)
    bblk(hm, -0.64, 0.64, -0.2, 0.2, 2.62, 2.78, "M_Joint", 0.03)
    m.part("Head", hm, (0, 0, 2.5))
    # placa (inclinada 30° por padrão, voltada para −Y) + atuador
    pm = MB()
    W, H, tilt = 4.0, 2.9, math.radians(30)
    axis = Vector((0, 0, 3.15))
    fr = T(axis) @ Matrix.Rotation(tilt, 4, "X") @ T((0, 0, 0.32))
    solar_surface(pm, fr, W, H, cols=7, rows=11)
    cyl(pm, (-0.48, 0, 3.15), (0.48, 0, 3.15), 0.09, "M_Metal", n=12)
    for x in (-0.4, 0.4):
        beam(pm, (x, 0, 3.15), fr @ Vector((x, 0, -0.18)), 0.1, 0.1, "M_Panel")
    a0 = Vector((0, 0.35, 2.75))
    a1 = fr @ Vector((0, H / 2 - 0.6, -0.2))
    mid = a0.lerp(a1, 0.55)
    cyl(pm, a0, mid, 0.07, "M_Joint", n=10)
    cyl(pm, mid, a1, 0.045, "M_Metal", n=10)
    ring(pm, frame(mid, a1 - a0), 0.07, 0.085, -0.06, 0.0, "M_Trim", segs=10)
    m.part("Panel", pm, axis, parent="Head")
    m.power((0.27, 0.0, 1.4), (1, 0, 0))                # tomada no mastro, abaixo do giro (D40)
    return m.done()


def build_bateria():
    """Bateria da rede (10 kWh, D34): gabinete 1,8 × 1,8 × 2,5 m com aletas, cantoneiras amarelas e uma faixa de
    5 segmentos de carga (Charge_1..5, de baixo para cima) que o Unity acende conforme o nível."""
    m = Mach("bateria")
    mb = m.body
    blk(mb, -0.85, 0.85, -0.85, 0.85, 0.0, 0.12, "M_Joint")                 # skid
    for x in (-0.6, 0.6):
        blk(mb, x - 0.12, x + 0.12, -0.95, 0.95, 0.0, 0.08, "M_Metal")
    cabinet(m, -0.9, 0.9, -0.9, 0.9, 0.12, 2.5)
    louver(mb, F(-0.9, 0.0, 1.35, (-1, 0, 0)), 1.2, 1.5, 10)
    louver(mb, F(0.9, -0.2, 1.35, (1, 0, 0)), 0.8, 1.5, 10)              # +X mais estreito: tomada ao lado
    louver(mb, F(-0.35, -0.9, 0.75, (0, -1, 0)), 0.8, 0.6, 5)
    # faixa de carga (frente, à direita)
    fr = F(0.42, -0.9, 1.35, (0, -1, 0))
    prism(mb, fr, cham(0.3, 1.55, 0.05), 0.0, 0.04, "M_Joint")
    prism(mb, fr, rect(0.2, 1.45), 0.04, 0.045, "M_Dark")
    for i in range(5):
        y = -0.58 + i * 0.29
        sm = MB()
        box(sm, fr @ T((0, y, 0)), 0.16, 0.22, 0.045, 0.07, "M_Charge")
        m.part(f"Charge_{i + 1}", sm, fr @ Vector((0, y, 0.05)))
    screen(mb, F(-0.35, -0.9, 1.75, (0, -1, 0)), 0.5, 0.3)
    # topo: grade do ventilador e olhais de içamento
    prism(mb, T((0, 0, 0)), circle(0.42, 20), 2.5, 2.58, "M_Joint", inner=circle(0.36, 20))
    for k in range(6):
        a = math.radians(30 * k)
        box(mb, frame(Vector((0, 0, 2.56)), UP, Vector((math.cos(a), math.sin(a), 0))), 0.03, 0.72, -0.02, 0.0, "M_Metal")
    for sx in (-1, 1):
        for sy in (-1, 1):
            ring(mb, frame(Vector((sx * 0.68, sy * 0.68, 2.62)), Vector((1, 0, 0))), 0.06, 0.1, -0.02, 0.02, "M_Trim", segs=12)
            blk(mb, sx * 0.68 - 0.05, sx * 0.68 + 0.05, sy * 0.68 - 0.05, sy * 0.68 + 0.05, 2.5, 2.55, "M_Joint")
    # portas de cabo embaixo (atrás) — ponto de ligação
    for x in (-0.35, 0.0, 0.35):
        cyl(mb, (x, 0.9, 0.35), (x, 1.05, 0.35), 0.07, "M_Dark", n=10)
        ring(mb, frame(Vector((x, 0.9, 0.35)), Vector((0, 1, 0))), 0.07, 0.1, 0.0, 0.05, "M_Trim", segs=10)
        cyl(mb, (x, 1.05, 0.35), (x, 1.05, 0.08), 0.06, "M_Dark", n=8)
    m.status((-0.75, -0.9, 2.3), (0, -1, 0), k=0.7)
    m.sockets.append(("Power", frame(Vector((0, 1.05, 0.05)), Vector((0, 1, 0)))))
    m.power((0.9, 0.5, 1.5), (1, 0, 0))                  # tomada na lateral +X (D40)
    return m.done()


# ---------------------------------------------------------------- D39 / faltantes (11/12/2026, conceitos em design/faltantes-v1)
def hcyl(mb, x0, x1, y, z, r, mat="M_Panel", segs=20):
    """Vaso horizontal ao longo de X com tampos abaulados."""
    fr = frame(Vector((x0, y, z)), X)
    L = x1 - x0
    cap = r * 0.4
    prof = [(0.0, -cap)]
    for i in range(1, 4):
        a = math.pi / 2 * i / 4
        prof.append((r * math.sin(a), -cap * math.cos(a)))
    prof += [(r, 0.0), (r, L)]
    for i in range(1, 4):
        a = math.pi / 2 * (4 - i) / 4
        prof.append((r * math.sin(a), L + cap * math.cos(a)))
    prof.append((0.0, L + cap))
    lathe(mb, prof, mat, segs=segs, fr=fr)
    return fr


def deck_ring(mb, c, r, z, segs=12):
    lathe(mb, [(r - 0.5, z - 0.08), (r, z - 0.08), (r, z), (r - 0.5, z)], "M_Metal", segs=segs, fr=T(c), closed=True)
    pts = [(c[0] + r * math.cos(2 * math.pi * k / segs), c[1] + r * math.sin(2 * math.pi * k / segs)) for k in range(segs)]
    railing(mb, pts, z, h=0.9, closed=True)


def build_reator_quimico():
    """Reator químico (D39, 8×4): duas colunas de reação, vaso horizontal com visor (Glow), trocador de calor,
    armário de controle. Tubo de itens −X → +X; canos de fluido (entra −X, sai +X)."""
    m = Mach("reator_quimico")
    mb = m.body
    for (x, y, r, h) in ((-2.4, 0.55, 0.78, 4.4), (-0.75, 0.75, 0.62, 3.8)):
        tank(mb, (x, y, 0.35), r, h, mat="M_Panel", segs=24)
        for z in (0.9, 0.35 + h * 0.5, 0.35 + h - 0.7):
            ring(mb, T((x, y, 0)), r - 0.005, r + 0.04, z, z + 0.1, "M_Trim", segs=24)
        prism(mb, F(x, y - r - 0.01, 0.35 + h * 0.68, (0, -1, 0)), cham(0.2, 0.75, 0.08), 0.0, 0.03, "M_Joint")
        prism(m.glass, F(x, y - r - 0.03, 0.35 + h * 0.68, (0, -1, 0)), cham(0.14, 0.66, 0.06), 0.0, 0.01, "M_Charge")
        for k in range(4):
            a = math.radians(45 + 90 * k)
            p = Vector((x + r * 0.8 * math.cos(a), y + r * 0.8 * math.sin(a), 0))
            beam(mb, p, p + Vector((0, 0, 0.6)), 0.12, 0.12, "M_Joint")
    deck_ring(mb, (-2.4, 0.55, 0), 1.25, 2.4)
    pipe(mb, [(-2.4, 0.55, 4.9), (-2.4, 0.55, 5.25), (-0.75, 0.75, 5.25), (-0.75, 0.75, 4.3)], r=0.13)
    # vaso horizontal com visor do líquido quente
    fr = hcyl(mb, -0.2, 2.2, -0.85, 1.25, 0.72)
    for t in (0.15, 1.2, 2.25):
        ring(mb, fr @ T((0, 0, t)), 0.715, 0.76, -0.06, 0.06, "M_Trim", segs=20)
    for x in (0.2, 1.8):
        blk(mb, x - 0.18, x + 0.18, -1.35, -0.35, 0.0, 0.6, "M_Joint")
    fw = F(1.0, -1.57, 1.25, (0, -1, 0))
    prism(mb, fw, cham(1.35, 0.55, 0.14), 0.0, 0.08, "M_Trim", inner=cham(1.15, 0.38, 0.1))
    gm = MB()
    prism(gm, fw, cham(1.18, 0.4, 0.1), -0.03, 0.0, "M_Hot")
    m.part("Glow", gm, fw @ Vector((0, 0, -0.02)))
    # trocador de calor (serpentina de tubos) + radiador
    for i in range(4):
        z = 2.2 + 0.38 * i
        bar(mb, (0.55, 0.75, z), (2.45, 0.75, z), 0.12, "M_Metal", n=12)
        xe = 2.45 if i % 2 == 0 else 0.55
        if i < 3:
            bar(mb, (xe, 0.75, z), (xe, 0.75, z + 0.38), 0.12, "M_Metal", n=12)
        for x in (0.9, 2.1):
            ring(mb, frame(Vector((x, 0.75, z)), X), 0.12, 0.16, -0.05, 0.05, "M_Trim", segs=10)
    for x in (0.7, 2.3):
        bar(mb, (x, 0.75, 0.0), (x, 0.75, 3.5), 0.06, "M_Joint", n=6)
    blk(mb, 1.0, 2.6, 0.2, 0.55, 0.3, 1.9, "M_Joint")
    for i in range(10):
        x = 1.08 + 1.44 * i / 9
        blk(mb, x - 0.02, x + 0.02, 0.15, 0.6, 0.38, 1.82, "M_Metal")
    cabinet(m, 2.75, 3.65, -0.9, 1.3, 0.0, 2.9)
    louver(mb, F(3.65, 0.6, 1.7, (1, 0, 0)), 0.8, 0.7, 5)
    screen(mb, F(3.2, -0.9, 1.9, (0, -1, 0)), 0.55, 0.35)
    m.port("In_1", (-4, 0, TUBE_Z), -X, stub=0.6)
    m.port("Out_1", (4, 0, TUBE_Z), X, stub=0.35)
    m.port("Pipe_In_1", (-4, -1.5, TUBE_Z), -X, stub=0.4)
    m.port("Pipe_Out_1", (4, -1.5, TUBE_Z), X, stub=0.4)
    pipe(mb, [(-3.65, -1.5, TUBE_Z), (-2.4, -1.5, TUBE_Z), (-2.4, -0.3, TUBE_Z)])
    pipe(mb, [(3.65, -1.5, TUBE_Z), (2.6, -1.5, TUBE_Z), (2.6, -0.85, 1.25)])
    railing(mb, [(-3.9, -1.95), (3.9, -1.95)], 0.0, h=1.0)
    m.status((3.2, 0.2, 2.9))
    m.rate_panel((0.0, -1.2, 5.6))
    return m.done()


def build_separador():
    """Separador (D39, 4×4): areia pesada sobe pelo elevador até a tremonha; tambor magnético (Drum, gira) à vista;
    saída 1 (+X) ilmenita, saída 2 (+Y) cromita."""
    m = Mach("separador")
    mb = m.body
    cabinet(m, -1.3, 1.3, -0.35, 1.1, 0.0, 2.3)                       # metade de trás (fechada)
    for (x0, x1, z0, z1) in ((-1.3, 1.3, 0.0, 0.55), (-1.3, 1.3, 1.95, 2.3), (-1.3, -0.98, 0.55, 1.95), (0.98, 1.3, 0.55, 1.95)):
        bblk(mb, x0, x1, -1.1, -0.35, z0, z1, "M_Panel", 0.02)      # moldura da frente em volta da câmara
    blk(mb, -0.98, 0.98, -1.1, -0.35, 1.93, 1.95, "M_Light")
    fw = F(0.0, -1.1, 1.25, (0, -1, 0))
    prism(mb, fw, cham(2.1, 1.35, 0.25), 0.0, 0.08, "M_Trim", inner=cham(1.85, 1.1, 0.2))
    prism(m.glass, fw, cham(1.9, 1.15, 0.2), -0.01, -0.004, "M_ViewGlass")
    blk(mb, -1.0, 1.0, -0.95, 0.9, 0.12, 0.6, "M_Dark")     # fundo da câmara
    for x, mat in ((-0.45, "M_Dark"), (0.45, "M_Ore")):    # montes: ilmenita (preta), cromita (marrom)
        lathe(mb, [(0.0, 0.6), (0.38, 0.6), (0.0, 0.85)], mat, segs=10, fr=T((x, -0.3, 0)))
    blk(mb, -0.04, 0.04, -0.9, 0.3, 0.6, 0.85, "M_Joint")
    dm = MB()   # tambor magnético (animado: gira em X)
    dfr = frame(Vector((-0.8, -0.3, 1.25)), X)
    prism(dm, dfr, circle(0.42, 20), 0.0, 1.6, "M_Metal")
    for t in (0.0, 0.4, 0.8, 1.2, 1.6):
        ring(dm, dfr @ T((0, 0, t)), 0.41, 0.46, -0.04, 0.04, "M_Trim", segs=20)
    m.part("Drum", dm, (0, -0.3, 1.25))
    for x in (-0.95, 0.95):
        cyl(mb, (x, -0.3, 1.25), (x * 1.3, -0.3, 1.25), 0.14, "M_Joint", n=12)
    # tremonha
    lathe(mb, [(0.55, 2.3), (1.1, 3.15), (1.15, 3.15), (1.15, 3.25), (0.0, 3.25)], "M_Panel", segs=4, a0=45, a1=405)
    lathe(mb, [(0.0, 3.1), (1.0, 3.1), (0.0, 3.32)], "M_Dark", segs=4, a0=45, a1=405)
    lathe(mb, [(1.12, 3.1), (1.2, 3.1), (1.2, 3.28), (1.12, 3.28)], "M_Trim", segs=4, a0=45, a1=405, closed=True)
    # elevador: do tubo (−X) sobe e despeja na tremonha
    m.port("In_1", (-2, 0, TUBE_Z), -X, stub=0.35)
    cyl(mb, (-1.65, 0, TUBE_Z), (-1.65, 0, 3.6 + TUBE_R * 0.7), TUBE_R * 0.8, "M_Panel", n=16)
    cyl(mb, (-1.65, 0, 3.6), (-0.4, 0, 3.6), TUBE_R * 0.7, "M_Panel", n=16)
    for z in (1.8, 2.7):
        ring(mb, T((-1.65, 0, 0)), TUBE_R * 0.8, TUBE_R * 0.8 + 0.05, z, z + 0.1, "M_Trim", segs=16)
    prism(mb, frame(Vector((-0.4, 0, 3.6)), -UP), circle(TUBE_R * 0.75, 16), -0.1, 0.3, "M_Trim")
    m.port("Out_1", (2, 0, TUBE_Z), X, stub=0.7)
    m.port("Out_2", (0, 2, TUBE_Z), Y, stub=0.9)
    railing(mb, [(-1.9, -1.9), (1.9, -1.9)], 0.0, h=1.0)
    m.status((0.9, -0.6, 2.3))
    m.rate_panel((0.0, 0.0, 4.2))
    return m.done()


def build_refinaria_eletrica():
    """Refinaria elétrica (D39, 8×4): 4 células de eletrólise com sal fundido à mostra (Glow), barramentos e cabos,
    3 ventiladores (Fan_1..3 giram), torre de gás. Pedra branca/olivina entram (−X), lingotes saem (+X)."""
    m = Mach("refinaria_eletrica")
    mb = m.body
    gm = MB()
    for i in range(4):
        x0 = -2.4 + 1.38 * i
        cabinet(m, x0, x0 + 1.28, -1.3, 0.9, 0.0, 2.2, seams=False)
        fw = F(x0 + 0.64, -1.3, 1.25, (0, -1, 0))
        prism(mb, fw, cham(1.0, 0.85, 0.14), 0.0, 0.07, "M_Joint", inner=cham(0.82, 0.68, 0.1))
        prism(gm, fw, cham(0.84, 0.7, 0.1), -0.02, 0.0, "M_Hot")
        box(mb, fw @ T((0, 0.52, 0)), 0.35, 0.05, 0.0, 0.03, "M_Charge")
        louver(mb, F(x0 + 0.64, -1.3, 0.35, (0, -1, 0)), 0.6, 0.22, 3)
        for dx in (0.2, 1.08):   # terminais dos barramentos
            bblk(mb, x0 + dx - 0.12, x0 + dx + 0.12, -0.6, -0.3, 2.2, 2.5, "M_Trim", 0.02)
    m.part("Glow", gm, (0.4, -1.32, 1.25))
    for y in (-0.5, -0.4):     # cabos grossos ao longo das células
        for z in (2.45, 2.6):
            bar(mb, (-2.5, y, z), (3.1, y, z), 0.06, "M_Dark", n=8)
    bar(mb, (-2.5, -0.45, 2.52), (-2.9, 0.6, 3.8), 0.1, "M_Dark", n=8)
    cabinet(m, -1.6, 3.0, 0.1, 1.2, 2.2, 3.5, seams=False)
    for k in range(3):
        cx = -0.75 + 1.4 * k
        ff = F(cx, 0.65, 3.5, (0, 0, 1))
        prism(mb, ff, circle(0.5, 20), 0.0, 0.06, "M_Joint", inner=circle(0.43, 20))
        prism(mb, ff, circle(0.44, 20), -0.15, -0.12, "M_Dark")
        fm = MB()
        for b in range(5):
            a = 2 * math.pi * b / 5
            box(fm, ff @ Matrix.Rotation(a, 4, "Z") @ T((0, 0.21, 0)), 0.12, 0.38, -0.04, -0.02, "M_Metal")
        prism(fm, ff, circle(0.1, 12), -0.05, 0.0, "M_Trim")
        m.part(f"Fan_{k + 1}", fm, ff @ Vector((0, 0, -0.03)))
        for q in (-0.3, 0.0, 0.3):
            box(mb, ff @ T((0, q, 0.05)), 0.86, 0.025, 0.0, 0.02, "M_Joint")
    # torre de gás (esquerda, atrás do tubo)
    tank(mb, (-3.3, 1.15, 0.0), 0.6, 4.2, mat="M_Panel", segs=20)
    for z in (1.2, 2.6, 3.6):
        ring(mb, T((-3.3, 1.15, 0)), 0.595, 0.64, z, z + 0.09, "M_Trim", segs=20)
    prism(m.glass, F(-3.3, 0.54, 2.9, (0, -1, 0)), cham(0.16, 0.6, 0.06), 0.0, 0.01, "M_Charge")
    pipe(mb, [(-3.3, 1.15, 4.4), (-3.3, 1.15, 4.7), (-2.4, 0.5, 4.7), (-2.4, 0.5, 3.5)], r=0.1)
    ladder(mb, (-2.0, 1.0, 0.0), (-2.0, 1.0, 3.5), (-1, 0, 0), cage=False)
    m.port("In_1", (-4, 0, TUBE_Z), -X, stub=1.4)
    m.port("Out_1", (4, 0, TUBE_Z), X, stub=0.8)
    m.status((-2.2, -0.9, 2.2))
    m.rate_panel((0.8, -0.6, 4.3))
    return m.done()


def build_aquecedor_metano():
    """Aquecedor de metano (fim do MVP, 4×4): base + torre octogonal com fogo à mostra e boca quente no topo
    (Glow), Smoke_Point para a pluma. Metano (Pipe_In_1) e oxigênio (Pipe_In_2) entram por −X."""
    m = Mach("aquecedor_metano")
    mb = m.body
    a0 = 22.5
    cabinet(m, -1.45, 1.45, -1.35, 1.35, 0.0, 1.9)
    zs, zt, Rb, Rt = 1.9, 5.4, 1.35, 0.72
    lathe(mb, [(0.0, zs), (Rb, zs), (Rb, zs + 0.9), (Rt, zt), (0.0, zt)], "M_Panel", segs=8, a0=a0, a1=a0 + 360)
    for z0, z1, mat in ((zs, zs + 0.1, "M_Joint"), (zs + 0.85, zs + 0.97, "M_Trim"), (4.1, 4.2, "M_Joint"), (zt - 0.12, zt, "M_Trim")):
        rz = lambda z: Rb if z <= zs + 0.9 else Rb + (Rt - Rb) * (z - zs - 0.9) / (zt - zs - 0.9)
        lathe(mb, [(rz(z0) - 0.02, z0), (rz(z0) + 0.035, z0), (rz(z1) + 0.035, z1), (rz(z1) - 0.02, z1)], mat, segs=8,
              a0=a0, a1=a0 + 360, closed=True)
    for k in range(8):
        th = math.radians(a0 + 45 * k)
        d = Vector((math.cos(th), math.sin(th), 0))
        bar(mb, d * (Rb + 0.02) + Vector((0, 0, zs)), d * (Rb + 0.02) + Vector((0, 0, zs + 0.9)), 0.07, "M_Joint", n=4)
        bar(mb, d * (Rb + 0.02) + Vector((0, 0, zs + 0.9)), d * (Rt + 0.02) + Vector((0, 0, zt)), 0.07, "M_Joint", n=4)
    gm = MB()
    # gaiola do queimador no topo: anel quente entre montantes
    lathe(gm, [(0.62, zt + 0.1), (0.62, zt + 0.75), (0.0, zt + 0.75)], "M_Hot", segs=16)
    for k in range(8):
        a = 2 * math.pi * k / 8
        bar(mb, (0.68 * math.cos(a), 0.68 * math.sin(a), zt), (0.68 * math.cos(a), 0.68 * math.sin(a), zt + 0.95), 0.05, "M_Joint", n=6)
    ring(mb, T((0, 0, 0)), 0.62, 0.78, zt + 0.85, zt + 0.98, "M_Trim", segs=16)
    ring(mb, T((0, 0, 0)), 0.6, 0.76, zt, zt + 0.1, "M_Joint", segs=16)
    # visor de fogo (frente)
    fw = F(0, -1.36, 1.05, (0, -1, 0))
    prism(mb, fw, cham(1.5, 0.95, 0.18), 0.0, 0.08, "M_Trim", inner=cham(1.25, 0.72, 0.14))
    prism(gm, fw, cham(1.28, 0.75, 0.14), -0.02, 0.0, "M_Hot")
    m.part("Glow", gm, (0, 0, zt + 0.4))
    m.sockets.append(("Smoke_Point", frame(Vector((0, 0, zt + 1.0)), UP)))
    deck_ring(mb, (0, 0, 0), 1.6, zs + 0.95, segs=8)
    ladder(mb, (-1.55, -0.9, 0.0), (-1.55, -0.9, zs + 0.95), (-1, 0, 0), cage=False)
    pipe(mb, [(1.2, 1.2, 1.9), (1.2, 1.2, 4.0), (0.6, 0.6, 4.0)], r=0.12)
    cabinet(m, 0.6, 1.7, -1.95, -1.4, 0.0, 1.3, corners=False, seams=False)
    screen(mb, F(1.15, -1.95, 0.95, (0, -1, 0)), 0.6, 0.35)
    for nm, y in (("Pipe_In_1", -0.5), ("Pipe_In_2", 0.5)):
        m.port(nm, (-2, y, TUBE_Z), -X, stub=0.3)
        pipe(mb, [(-1.7, y, TUBE_Z), (-1.45, y, TUBE_Z)])
    m.status((1.15, -1.7, 1.3))
    m.rate_panel((0.0, -0.2, zt + 1.7))
    return m.done()


def build_habitat_coberto():
    """Habitat coberto de solo (12×12): módulo enterrado sob anel de tijolos marcianos e monte de regolito; só a
    câmara de entrada (−Y), duas janelas e as luzes ficam de fora. Exterior apenas (interior = módulo da base)."""
    m = Mach("habitat_coberto")
    mb = m.body
    rnd = random.Random(39)
    R = 5.6
    # anel de tijolos (5 fiadas desencontradas)
    for row in range(5):
        n = 46
        for k in range(n):
            a = 2 * math.pi * (k + 0.5 * (row % 2)) / n
            if abs(math.degrees(a) - 270) < 13:
                continue  # abertura da entrada
            rr = R - row * 0.12
            c = Vector((rr * math.cos(a), rr * math.sin(a), 0))
            fr = Matrix.Translation(c) @ Matrix.Rotation(a + math.pi / 2, 4, "Z")
            box(mb, fr, 0.74 + rnd.uniform(-0.03, 0.03), 0.4, row * 0.3, row * 0.3 + 0.28, "M_Brick")
    # monte de regolito irregular
    prof = []
    for i in range(13):
        t = i / 12
        prof.append(((R - 0.55) * math.cos(t * math.pi / 2) ** 0.8, 1.35 + 3.4 * math.sin(t * math.pi / 2)))
    prof[-1] = (0.0, prof[-1][1])
    i0 = len(mb.v)
    lathe(mb, prof, "M_Ore", segs=40)
    for i in range(i0, len(mb.v)):
        v = mb.v[i]
        r2 = math.hypot(v[0], v[1])
        if r2 > 0.2:
            k = 1.0 + rnd.uniform(-0.05, 0.05)
            mb.v[i] = Vector((v[0] * k, v[1] * k, v[2] + rnd.uniform(-0.12, 0.12)))
    # câmara de entrada saindo do monte (−Y)
    efr = frame(Vector((0, -3.6, 1.75)), -Y)
    prism(mb, efr, cham(2.3, 2.6, 0.6), 0.0, 2.6, "M_Panel")
    for t in (0.3, 1.4, 2.5):
        prism(mb, efr @ T((0, 0, t)), cham(2.42, 2.72, 0.62), -0.06, 0.06, "M_Trim")
    df = efr @ T((0, 0, 2.6))
    prism(mb, df, cham(1.5, 2.0, 0.35), 0.0, 0.06, "M_Trim", inner=cham(1.2, 1.75, 0.3))
    prism(mb, df, cham(1.22, 1.78, 0.3), -0.02, 0.0, "M_Dark")
    for x in (-0.68, 0.68):
        box(mb, df @ T((x, 0, 0)), 0.06, 1.2, 0.0, 0.04, "M_Charge")
    box(mb, df @ T((0, 1.05, 0)), 0.6, 0.06, 0.0, 0.04, "M_Charge")
    # plataforma + escada
    blk(mb, -1.3, 1.3, -7.4, -6.2, 0.55, 0.65, "M_Metal")
    for i in range(4):
        y = -7.4 - 0.32 * (i + 1)
        blk(mb, -0.75, 0.75, y, y + 0.3, 0.55 - 0.14 * (i + 1), 0.6 - 0.14 * (i + 1), "M_Metal")
    for x in (-1.3, 1.3):
        for y in (-7.35, -6.25):
            bar(mb, (x, y, 0.0), (x, y, 0.55), 0.05, "M_Joint", n=6)
    railing(mb, [(-1.3, -6.2), (-1.3, -7.4), (-0.8, -7.4)], 0.65, h=1.0)
    railing(mb, [(1.3, -6.2), (1.3, -7.4), (0.8, -7.4)], 0.65, h=1.0)
    # janelas hexagonais na encosta
    for a in (215, 325):
        th = math.radians(a)
        n = Vector((math.cos(th), math.sin(th), 0.55)).normalized()
        c = Vector((4.25 * math.cos(th), 4.25 * math.sin(th), 3.3))
        wfr = frame(c, n)
        prism(mb, wfr, circle(0.42, 6), -0.4, 0.08, "M_Trim", inner=circle(0.32, 6))
        prism(mb, wfr, circle(0.33, 6), -0.4, 0.02, "M_Glass")
    cyl(mb, (0, 0, 4.6), (0, 0, 5.6), 0.06, "M_Metal", n=8)
    m.status((0.0, -3.6, 3.15))
    m.sockets.append(("Door", frame(Vector((0, -6.2, 0.65)), -Y)))
    return m.done()


PIECES = {
    "fundacao_4x4": build_fundacao,
    "poste_energia": build_poste,
    "tubo_transporte_reto": build_tubo_reto,
    "tubo_transporte_curva": build_tubo_curva,
    "tubo_transporte_suporte": build_suporte,
    "bandeja": build_bandeja,
    "minerador": build_minerador,
    "sinterizadora": build_sinterizadora,
    "forno_reducao": build_forno,
    "montadora": build_montadora,
    "moxie": build_moxie,
    "sabatier": build_sabatier,
    "extrator_umidade": build_extrator_umidade,
    "extrator_umidade_domo": build_extrator_umidade_domo,
    "fabricador": build_fabricador,
    "painel_solar": build_painel_solar,
    "painel_rastreador": build_painel_rastreador,
    "bateria": build_bateria,
    "reator_quimico": build_reator_quimico,
    "separador": build_separador,
    "refinaria_eletrica": build_refinaria_eletrica,
    "aquecedor_metano": build_aquecedor_metano,
    "habitat_coberto": build_habitat_coberto,
}
MACHINES = ["minerador", "sinterizadora", "forno_reducao", "montadora", "moxie", "sabatier", "extrator_umidade", "fabricador"]


def build(name):
    """Monta a peça na cena atual (materiais de reset_scene() já criados)."""
    return PIECES[name]()


def mesh_children(root):
    return [o for o in root.children_recursive if o.type == "MESH"]


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    fbx = "--fbx" in args
    names = [a for a in args if a != "--fbx"] or list(PIECES)
    summary = {}
    for name in names:
        reset_scene()
        root = build(name)
        tris, per = tri_report(name, mesh_children(root))
        root["triangles"] = tris
        summary[name] = (tris, per)
        for o in root.children_recursive:
            if o.type == "EMPTY":
                mt = o.matrix_world
                print(f"   {o.name:12s} pos={tuple(round(v, 3) for v in mt.translation)} "
                      f"+Z={tuple(round(v, 3) for v in mt.col[2].xyz)} +Y={tuple(round(v, 3) for v in mt.col[1].xyz)}")
        export(os.path.join(SAIDA, name + ".blend"), os.path.join(FBX_DIR, name + ".fbx") if fbx else None)
    print("\n[fabrica] resumo de triângulos")
    for n, (t, per) in summary.items():
        print(f"   {n:24s} {t:6d}   " + "  ".join(f"{k}={v}" for k, v in sorted(per.items())))


if __name__ == "__main__":
    main()
