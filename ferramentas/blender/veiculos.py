"""Veículos da colônia (D23) — modelagem procedural no Blender. Todos elétricos (sem escapamento).

Uso (da raiz do repo):
    blender -b --python ferramentas/blender/veiculos.py                      # todas as peças, só .blend
    blender -b --python ferramentas/blender/veiculos.py -- rover_aberto      # só algumas
    blender -b --python ferramentas/blender/veiculos.py -- --fbx             # versão final: também FBX no Unity

Gera ferramentas/blender/saida/veiculos/<peca>.blend (+ Unity/Assets/Art/Veiculos/<peca>.fbx com --fbx).

Convenções (iguais às máquinas): metros, +Z pra cima, FRENTE = −Y. Esquerda do motorista = +X.
- Origem = chão (plano de contato das rodas/esteiras), no meio entre os eixos.
- Rodas: objetos Wheel_FL/FR/ML/MR/RL/RR (L = +X), pivô no centro do cubo, eixos locais = do veículo
  (girar em X local; esterçar em Z local). Esteiras: Track_L/Track_R (rolar a UV).
- Partes animadas separadas, pivô na junta: Arm_* / DrillHead (minerador), Blade (trator),
  CableArm (poste), Container_1..3 (caminhão), Suspension_* (rover aberto).
- Luzes: Headlights (M_Head, branco emissivo), TailLights (M_Tail, vermelho — permitido em veículo).
- Empties: Driver / Seat_N (posição do quadril, orientação do veículo); Socket_Charge (tomada de recarga,
  +Z pra fora); Socket_Plug (ponta do cabo do poste). Rover pressurizado: sem colar/Socket_Dock (D27, entra na
  garagem); porta traseira Door_Rear (pivô na dobradiça, gira em Z local).
"""
import math
import os
import random
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fabrica as FB  # noqa: E402
import kit_comum as K  # noqa: E402
from fabrica import F, bblk, beam, blk, cham, cyl, plain  # noqa: E402
from kit_comum import (MATS, MB, UP, bolt, box, circle, finish, frame, join,  # noqa: E402
                       lathe, lin, principled, prism, rect, ring, root_empty, tri_report)

SAIDA = os.path.join(K.SAIDA, "veiculos")
FBX_DIR = os.path.join(K.ROOT, "Unity", "Assets", "Art", "Veiculos")
T = Matrix.Translation
X = Vector((1, 0, 0))
Y = Vector((0, 1, 0))
SIDES = (("L", 1), ("R", -1))


def rotx(deg):
    return Matrix.Rotation(math.radians(deg), 4, "X")


# ---------------------------------------------------------------- materiais
def reset_scene():
    """Materiais do kit + fábrica + os dos veículos (kit_comum/fabrica não mudam)."""
    FB.reset_scene()
    bpy.data.materials.remove(MATS.pop("M_Solar"))   # a fábrica também tem M_Solar; o do veículo fica com o nome limpo
    MATS.update({
        "M_Tyre": principled("M_Tyre", lin("2F2C29"), 0.9, noise=0.12, ao=0.45),
        "M_Solar": plain("M_Solar", lin("16224A"), 0.34, metal=0.3),
        "M_Window": plain("M_Window", lin("0B2228"), 0.06, emis=lin("2E9CAA"), es=0.45),
        "M_Head": plain("M_Head", lin("FFF6E8"), 0.2, emis=lin("FFF1DC"), es=14.0),
        "M_Tail": plain("M_Tail", lin("B01010"), 0.3, emis=lin("FF2418"), es=8.0),
        "M_Visor": plain("M_Visor", lin("C8963A"), 0.08, metal=1.0),
        "M_Bristle": principled("M_Bristle", lin("3B3129"), 0.95, noise=0.15),
        "M_Seat": principled("M_Seat", lin("5A4536"), 0.8, noise=0.08, ao=0.5),
    })
    return MATS


# ---------------------------------------------------------------- peça
class Veh(FB.Mach):
    """Igual a fabrica.Mach, mas a parte pode ter pivô com rotação (Matrix) e as luzes viram objetos."""

    def __init__(self, name):
        super().__init__(name)
        self.lights = {"M_Head": MB(), "M_Tail": MB()}

    def part(self, name, mb, pivot, parent=None):
        M = pivot.copy() if isinstance(pivot, Matrix) else T(Vector(pivot))
        self.parts.append((name, mb, M, parent))

    def emp(self, name, pos, n=None):
        self.sockets.append((name, F(*pos, n) if n else T(Vector(pos))))

    def done(self, body_name="Body"):
        for mat, nm in (("M_Head", "Headlights"), ("M_Tail", "TailLights")):
            mb = self.lights[mat]
            if mb.v:
                c = sum(mb.v, Vector()) / len(mb.v)
                self.part(nm, mb, c)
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
        for name, mb, M, parent in self.parts:
            ob = mb.build(name, merge=False)
            ob.data.transform(M.inverted())
            finish(ob, 35, recalc=True)
            P = made[parent][1] if parent else Matrix.Identity(4)
            ob.parent = made[parent][0] if parent else root
            ob.matrix_basis = P.inverted() @ M
            made[name] = (ob, M)
        for n, mt in self.sockets:
            K.empty(n, mt, root)
        return root

    # --- elementos comuns
    def lamp(self, pos, n, w, h, mat="M_Head", c=0.03):
        fr = F(*pos, n)
        prism(self.body, fr, cham(w + 0.06, h + 0.06, c + 0.02), -0.03, 0.015, "M_Joint")
        prism(self.lights[mat], fr, cham(w, h, c), 0.0, 0.03, mat)

    def strip(self, pos, n, w, h, d=0.02):
        prism(self.body, F(*pos, n), rect(w, h), -0.01, d, "M_Glass")


# ---------------------------------------------------------------- geometria
def loft3(mb, rings, mat, caps=True):
    """Liga anéis (mesmo nº de pontos) com quads; tampa as pontas."""
    n = len(rings[0])
    verts = [Vector(p) for r in rings for p in r]
    faces = []
    for i in range(len(rings) - 1):
        for k in range(n):
            a, b = i * n + k, i * n + (k + 1) % n
            faces.append([a, b, b + n, a + n])
    if caps:
        faces.append(list(range(n - 1, -1, -1)))
        e = (len(rings) - 1) * n
        faces.append(list(range(e, e + n)))
    mb.add(verts, faces, mat)


def loftY(mb, secs, mat, caps=True):
    """Casco: seções (y, [(x, z)...]) ao longo de Y."""
    loft3(mb, [[(x, y, z) for x, z in pts] for y, pts in secs], mat, caps)


def cs(w, z0, z1, cb, ct):
    """Seção retangular chanfrada (x, z): cb = chanfro de baixo, ct = de cima."""
    h = w / 2
    return [(-h + cb, z0), (h - cb, z0), (h, z0 + cb), (h, z1 - ct), (h - ct, z1), (-h + ct, z1), (-h, z1 - ct),
            (-h, z0 + cb)]


def wheel(m, name, c, R, W, side, segs=24, lugs=None, rim="M_Trim"):
    """Pneu de garra (chevron) + roda prato laranja + cubo e parafusos. Pivô no centro do cubo."""
    c = Vector(c)
    fr = frame(c, X * side)            # +Z local = pra fora do veículo
    mb = MB()
    ri = 0.64 * R
    hl = 0.07 * R                      # altura da garra: o topo das garras fica no raio R (pisa no chão)
    R -= hl
    lathe(mb, [(ri, -W / 2 + 0.02), (0.9 * R, -W / 2), (R, -0.36 * W), (R, 0.36 * W), (0.9 * R, W / 2),
               (ri, W / 2 - 0.02)], "M_Tyre", segs=segs, fr=fr)
    n = lugs or segs
    rot = fr.to_3x3()
    ax = fr.col[2].xyz
    for i in range(n):
        a = 2 * math.pi * (i + 0.5) / n
        d = rot @ Vector((math.cos(a), math.sin(a), 0))
        t = rot @ Vector((-math.sin(a), math.cos(a), 0))
        lw = 0.45 * 2 * math.pi * R / n
        for s in (-1, 1):
            zc = s * 0.24 * W
            off = (0.18 if (i % 2) ^ (s > 0) else -0.18) * lw
            lf = frame(c + d * (R - 0.01) + ax * zc + t * off, d, ax)
            box(mb, lf, lw, 0.44 * W, 0.0, hl + 0.01, "M_Tyre")
    lathe(mb, [(ri, -W / 2 + 0.03), (ri, 0.3 * W)], "M_Joint", segs=segs, fr=fr)
    lathe(mb, [(ri + 0.005, 0.3 * W), (ri * 0.9, 0.36 * W), (ri * 0.6, 0.26 * W), (ri * 0.45, 0.24 * W)], rim,
          segs=segs, fr=fr)
    lathe(mb, [(ri * 0.45, 0.24 * W), (ri * 0.3, 0.27 * W), (ri * 0.28, 0.36 * W), (0.0, 0.38 * W)], "M_Joint",
          segs=max(8, segs // 2), fr=fr)
    lathe(mb, [(ri, -0.3 * W), (0.0, -0.3 * W)], "M_Joint", segs=max(8, segs // 2), fr=fr)
    for q in circle(ri * 0.37, 6 if R < 0.3 else 8):
        bolt(mb, fr @ Vector((q[0], q[1], 0.25 * W)), ax, r=0.045 * R, h=0.03 * R, mat="M_Metal")
    m.part(name, mb, T(c))


def wheels(m, axles, x, R, W, **kw):
    """axles: [(letra, y)] — cria Wheel_<letra>L (+X) e Wheel_<letra>R (−X)."""
    for k, y in axles:
        for s, sg in SIDES:
            wheel(m, f"Wheel_{k}{s}", (sg * x, y, R), R, W, sg, **kw)


def solar(mb, c, w, d, tilt=0.0, nx=4, ny=2, k=1.0):
    """Painel solar com moldura; k escala a moldura (robôs: k < 1)."""
    fr = T(Vector(c)) @ rotx(tilt)
    e = 0.1 * k
    box(mb, fr, w + e, d + e, -0.05 * k, 0.0, "M_Metal")
    prism(mb, fr, rect(w + e, d + e), 0.0, 0.045 * k, "M_Metal", inner=rect(w, d))
    box(mb, fr, w, d, 0.0, 0.03, "M_Solar")
    for i in range(1, nx):
        box(mb, fr @ T((-w / 2 + w * i / nx, 0, 0)), 0.025 * k, d, 0.03, 0.036, "M_Metal")
    for j in range(1, ny):
        box(mb, fr @ T((0, -d / 2 + d * j / ny, 0)), w, 0.025 * k, 0.03, 0.036, "M_Metal")
    return fr


def antenna(mb, base, h, r=0.022, beacon=True):
    base = Vector(base)
    cyl(mb, base, base + Vector((0, 0, 0.12)), r * 3, "M_Joint", n=10)
    cyl(mb, base, base + Vector((0, 0, h)), r, "M_Metal", n=8)
    if beacon:
        top = base + Vector((0, 0, h))
        cyl(mb, top - Vector((0, 0, 0.02)), top + Vector((0, 0, 0.03)), r * 2.6, "M_Joint", n=10)
        lathe(mb, [(r * 2.4, 0.0), (r * 2.4, 0.05), (r * 1.6, 0.09), (0.0, 0.1)], "M_Glass", segs=10, fr=T(top + Vector((0, 0, 0.03))))


def dish(mb, c, r, aim):
    """Antena parabólica (scanner) apontada para `aim`."""
    fr = frame(Vector(c), Vector(aim))
    lathe(mb, [(0.0, 0.0), (r * 0.5, r * 0.06), (r, r * 0.25), (r * 1.04, r * 0.28)], "M_White", segs=16, fr=fr)
    cyl(mb, fr @ Vector((0, 0, 0.02)), fr @ Vector((0, 0, r * 0.6)), 0.012, "M_Metal", n=6)
    cyl(mb, fr @ Vector((0, 0, -0.12)), fr @ Vector((0, 0, 0.01)), 0.05, "M_Joint", n=8)


def crate(mb, c, w, d, h, mat="M_Panel"):
    """Caixa de carga com cantoneiras laranja (estilo do conceito)."""
    x, y, z = c
    bblk(mb, x - w / 2, x + w / 2, y - d / 2, y + d / 2, z, z + h, mat, 0.03)
    t, L = 0.03, min(w, d, h) * 0.22
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx, cy = x + sx * w / 2, y + sy * d / 2
            for zz in (z, z + h - L):
                blk(mb, cx - t if sx > 0 else cx - 0.005, cx + 0.005 if sx > 0 else cx + t, cy - L if sy > 0 else cy,
                    cy if sy > 0 else cy + L, zz, zz + L, "M_Trim")
                blk(mb, cx - L if sx > 0 else cx, cx if sx > 0 else cx + L, cy - t if sy > 0 else cy - 0.005,
                    cy + 0.005 if sy > 0 else cy + t, zz, zz + L, "M_Trim")
    for sy in (-1, 1):  # alça/placa nas faces ±Y
        yy = y + sy * d / 2
        blk(mb, x - w * 0.3, x + w * 0.3, *sorted((yy, yy + sy * 0.012)), z + h * 0.35, z + h * 0.65, "M_Joint")


def side_bolts(m, x, y0, y1, z, n, sgn):
    FB.bolt_line(m.bolts, (x, y0, z), (x, y1, z), n, (sgn, 0, 0))


# ---------------------------------------------------------------- 2. rover aberto
def build_rover_aberto():
    m = Veh("rover_aberto")
    mb = m.body
    R, W, TX = 0.5, 0.42, 1.0
    YF, YR = -1.3, 1.15
    wheels(m, [("F", YF), ("R", YR)], TX, R, W)
    # suspensão (braço duplo + amortecedor laranja), separada, pivô no chassi
    for k, y in (("F", YF), ("R", YR)):
        for s, sg in SIDES:
            sm = MB()
            hub = Vector((sg * (TX - 0.2), y, R))
            for z0, z1 in ((0.42, R - 0.08), (0.78, R + 0.12)):
                for dy in (-0.14, 0.14):
                    beam(sm, (sg * 0.55, y + dy, z0), hub + Vector((0, 0, z1 - R)), 0.05, 0.05, "M_Trim", up=Y)
            cyl(sm, hub - Vector((0, 0, 0.15)), hub + Vector((0, 0, 0.18)), 0.07, "M_Joint", n=10)
            top, bot = Vector((sg * 0.5, y, 1.25)), hub + Vector((-sg * 0.04, 0, 0.06))
            cyl(sm, top, top.lerp(bot, 0.45), 0.055, "M_Joint", n=10)
            cyl(sm, top.lerp(bot, 0.45), bot, 0.03, "M_Metal", n=8)
            d = (bot - top).normalized()
            for i in range(6):  # mola
                p = top.lerp(bot, 0.15 + 0.12 * i)
                ring(sm, frame(p, d), 0.06, 0.085, -0.018, 0.018, "M_Trim", segs=10)
            m.part(f"Suspension_{k}{s}", sm, (sg * 0.55, y, 0.6))
    # chassi / capô / banheira
    blk(mb, -0.5, 0.5, -1.9, 1.75, 0.38, 0.55, "M_Joint")
    loftY(mb, [(-2.02, cs(1.2, 0.62, 0.96, 0.1, 0.12)), (-1.78, cs(1.42, 0.55, 1.1, 0.1, 0.14)),
               (-1.05, cs(1.44, 0.55, 1.16, 0.1, 0.14)), (-0.98, cs(1.44, 0.55, 1.1, 0.1, 0.12))], "M_Panel")
    for sg in (1, -1):
        loftY(mb, [(-1.85, [(sg * 0.7, 0.62), (sg * 0.73, 0.62), (sg * 0.73, 0.95), (sg * 0.7, 0.95)]),
                   (-1.0, [(sg * 0.72, 0.62), (sg * 0.75, 0.62), (sg * 0.75, 1.02), (sg * 0.72, 1.02)])], "M_Trim")
    bblk(mb, -0.72, 0.72, -1.0, 1.85, 0.55, 0.9, "M_Panel", 0.04)                  # banheira
    for sg in (1, -1):
        bblk(mb, sg * 0.72 - 0.06, sg * 0.72 + 0.03, -1.0, 0.75, 0.88, 1.12, "M_Trim", 0.02)   # soleira alta
        side_bolts(m, sg * 0.755, -0.9, 0.7, 1.0, 6, sg)
        blk(mb, sg * 0.725 - 0.01, sg * 0.725 + 0.01, -0.9, 1.7, 0.62, 0.66, "M_Joint")
    blk(mb, -0.62, 0.62, -2.1, -2.0, 0.5, 0.64, "M_Trim")                         # para-choque
    for sg in (1, -1):
        cyl(mb, (sg * 0.45, -2.1, 0.57), (sg * 0.45, -2.22, 0.57), 0.045, "M_Joint", n=8)
    m.strip((0, -2.025, 0.8), (0, -1, 0), 0.42, 0.06)
    for sg in (1, -1):
        m.lamp((sg * 0.42, -2.02, 0.8), (0, -1, 0), 0.16, 0.08)
        m.lamp((sg * 0.55, 1.855, 0.78), (0, 1, 0), 0.14, 0.06, "M_Tail")
    m.strip((0, 1.855, 0.78), (0, 1, 0), 0.3, 0.04)
    # painel, volante, bancos
    bblk(mb, -0.66, 0.66, -1.12, -0.88, 0.9, 1.22, "M_Joint", 0.03)
    prism(mb, F(0.0, -0.88, 1.12, (0, 1, 0)) @ rotx(-25), rect(0.5, 0.14), 0.0, 0.012, "M_Glass")
    col0, col1 = Vector((0.36, -0.95, 1.12)), Vector((0.36, -0.62, 1.34))
    cyl(mb, col0, col1, 0.025, "M_Metal", n=8)
    ring(mb, frame(col1, col1 - col0), 0.15, 0.18, -0.02, 0.02, "M_Dark", segs=16)
    for sg in (1, -1):
        x = sg * 0.36
        bblk(mb, x - 0.24, x + 0.24, -0.35, 0.18, 0.9, 1.04, "M_Dark", 0.04)
        bk = T((x, 0.2, 1.0)) @ rotx(-14)
        bblk(mb, -0.24, 0.24, -0.04, 0.08, 0.0, 0.72, "M_Dark", 0.04, fr=bk)
        bblk(mb, -0.25, 0.25, -0.05, 0.09, 0.28, 0.38, "M_Trim", 0.02, fr=bk)
        bblk(mb, -0.12, 0.12, -0.03, 0.07, 0.76, 0.92, "M_Dark", 0.03, fr=bk)
    m.emp("Driver", (0.36, -0.12, 1.05))
    m.emp("Seat_1", (-0.36, -0.12, 1.05))
    # estribo do motorista (+X): onde o clipe Enter_Open pisa (sola a 0,55 m, entre as rodas)
    bblk(mb, 0.7, 0.98, -0.32, 0.12, 0.5, 0.55, "M_Metal", 0.015)
    for y in (-0.26, 0.06):
        blk(mb, 0.62, 0.74, y - 0.03, y + 0.03, 0.5, 0.62, "M_Joint")          # mão-francesa até a banheira
    # gaiola
    cr = 0.045
    posts = {}
    for sg in (1, -1):
        a0, a1 = Vector((sg * 0.68, -0.95, 1.1)), Vector((sg * 0.64, -0.45, 2.0))
        b0, b1 = Vector((sg * 0.68, 0.55, 1.1)), Vector((sg * 0.64, 0.55, 2.0))
        c0, c1 = Vector((sg * 0.68, 1.8, 0.92)), Vector((sg * 0.64, 1.1, 1.55))
        cyl(mb, a0, a1, cr, "M_Joint", n=8)
        cyl(mb, b0, b1, cr, "M_Joint", n=8)
        cyl(mb, a1, b1, cr, "M_Joint", n=8)
        cyl(mb, b1, c1, cr, "M_Joint", n=8)
        cyl(mb, c1, c0, cr, "M_Joint", n=8)
        cyl(mb, b0 + Vector((0, 0, 0.45)), b1 - Vector((0, 0.2, 0.25)), cr * 0.8, "M_Joint", n=8)
        posts[sg] = (a1, b1)
    for i in (0, 1):
        cyl(mb, posts[1][i], posts[-1][i], cr, "M_Joint", n=8)
    # painel solar do teto (escorado) + scanner + farol de teto
    # painel alto (2,40 m): o capacete do astronauta sentado chega a ~2,15 m
    fr = solar(mb, (0, 0.05, 2.40), 2.0, 1.55, tilt=-4, nx=4, ny=3)
    for sg in (1, -1):
        for y in (-0.45, 0.55):
            cyl(mb, (sg * 0.62, y, 2.0), (sg * 0.62, y, 2.38), 0.035, "M_Joint", n=8)
    blk(mb, -0.45, 0.45, -0.5, -0.4, 1.98, 2.06, "M_Joint")
    for x in (-0.3, 0.0, 0.3):
        m.lamp((x, -0.505, 2.02), (0, -1, 0), 0.14, 0.05)
    cyl(mb, (-0.64, 0.55, 2.0), (-0.64, 0.55, 2.55), 0.03, "M_Metal", n=8)
    dish(mb, (-0.64, 0.55, 2.6), 0.22, (-0.4, -0.6, 0.7))
    antenna(mb, (0.64, 0.6, 2.0), 0.6)
    # bagageiro traseiro com caixas
    blk(mb, -0.72, 0.72, 0.95, 1.85, 0.9, 0.95, "M_Metal")
    rp = [(-0.7, 1.0), (-0.7, 1.83), (0.7, 1.83), (0.7, 1.0)]
    FB.railing(mb, rp, 0.95, h=0.36)
    crate(mb, (0.3, 1.4, 0.95), 0.5, 0.62, 0.38)
    crate(mb, (-0.3, 1.4, 0.95), 0.5, 0.62, 0.32)
    m.emp("Socket_Charge", (0.75, 0.3, 0.75), (1, 0, 0))
    return m.done()


# ---------------------------------------------------------------- 3. rover minerador
def drill_head(m, wrist, direction, parent):
    d = Vector(direction).normalized()
    M = frame(Vector(wrist), d, X)
    dm = MB()
    cyl(dm, (0, 0, -0.05), (0, 0, 0.42), 0.36, "M_Joint", n=20)
    for z in (0.08, 0.32):
        ring(dm, Matrix.Identity(4), 0.35, 0.42, z, z + 0.08, "M_Trim", segs=20)
    for q in circle(0.425, 10):
        bolt(dm, Vector((q[0], q[1], 0.2)), Vector((q[0], q[1], 0)).normalized(), r=0.025, h=0.02, mat="M_Metal")
    lathe(dm, [(0.3, 0.42), (0.27, 0.6), (0.18, 1.1), (0.08, 1.45), (0.0, 1.6)], "M_Metal", segs=16)
    pts = []
    for i in range(41):
        t = i / 40
        a = 2 * math.pi * 2.75 * t
        r = 0.42 - 0.3 * t
        pts.append(Vector((r * math.cos(a), r * math.sin(a), 0.5 + 0.95 * t)))
    for a, b in zip(pts, pts[1:]):
        cyl(dm, a, b, 0.045, "M_Trim", n=6)
    for i in range(0, 41, 3):
        p = pts[i]
        box(dm, frame(p, Vector((p.x, p.y, 0)).normalized()), 0.07, 0.07, 0.0, 0.08, "M_Metal")
    dm.v = [M @ v for v in dm.v]
    m.part("DrillHead", dm, M, parent=parent)


def build_rover_minerador():
    m = Veh("rover_minerador")
    mb = m.body
    R, W, TX = 0.66, 0.52, 1.44
    wheels(m, [("F", -1.85), ("M", 0.0), ("R", 1.85)], TX, R, W)
    # chassi
    blk(mb, -0.85, 0.85, -2.75, 2.85, 0.62, 1.12, "M_Joint")
    for y in (-1.85, 0.0, 1.85):
        cyl(mb, (-TX + 0.25, y, R), (TX - 0.25, y, R), 0.11, "M_Joint", n=10)
        for sg in (1, -1):
            bblk(mb, sg * 0.86 - 0.08, sg * 0.86 + 0.08, y - 0.35, y + 0.35, R - 0.08, 1.1, "M_Trim", 0.03)
            cyl(mb, (sg * 0.7, y + 0.2, 1.12), (sg * 1.0, y + 0.05, R + 0.05), 0.05, "M_Trim", n=8)   # amortecedor
    for sg in (1, -1):  # longarina laranja (as rodas começam em |x| = 1,18)
        bblk(mb, *sorted((sg * 0.85, sg * 1.13)), -2.8, 2.9, 1.08, 1.3, "M_Trim", 0.03)
    # cabine (laranja) à esquerda na frente, caixa de equipamento no meio, ore bed atrás
    loftY(mb, [(y, [(x + 0.55, z) for x, z in sec]) for y, sec in (
        (-2.85, cs(1.1, 1.3, 2.65, 0.05, 0.16)), (-2.55, cs(1.2, 1.3, 3.0, 0.05, 0.18)),
        (-1.35, cs(1.2, 1.3, 3.0, 0.05, 0.18)))], "M_Trim")      # teto 3,0 m: capacete sentado ~2,85 m
    gl = m.glass
    prism(mb, F(0.55, -2.85, 2.05, (0, -1, 0)), cham(0.98, 0.7, 0.08), -0.01, 0.015, "M_Joint")
    prism(gl, F(0.55, -2.85, 2.05, (0, -1, 0)), cham(0.88, 0.6, 0.06), 0.0, 0.025, "M_Window")
    prism(gl, F(1.155, -1.95, 2.3, (1, 0, 0)), cham(0.85, 0.6, 0.06), 0.0, 0.02, "M_Window")
    bblk(mb, -1.12, 1.12, -1.35, 0.25, 1.3, 2.5, "M_Panel", 0.05)
    FB.louver(mb, F(1.125, -0.55, 1.85, (1, 0, 0)), 0.6, 0.45, 5)
    FB.louver(mb, F(-1.125, -0.55, 1.85, (-1, 0, 0)), 0.6, 0.45, 5)
    for sg in (1, -1):
        blk(mb, sg * 1.125 - 0.012, sg * 1.125 + 0.012, -1.3, 0.2, 2.32, 2.4, "M_Joint")
        side_bolts(m, sg * 1.14, -1.3, 0.2, 1.42, 5, sg)
        m.strip((sg * 1.13, -0.1, 1.5), (sg, 0, 0), 0.3, 0.05)
    solar(mb, (0, -0.55, 2.62), 2.1, 1.45, tilt=0, nx=4, ny=3)
    for x in (-0.8, 0.8):
        for y in (-1.1, 0.0):
            cyl(mb, (x, y, 2.5), (x, y, 2.58), 0.04, "M_Joint", n=8)
    antenna(mb, (0.95, 0.1, 2.5), 0.9)
    # caçamba
    y0, y1, zb = 0.4, 2.85, 1.3
    blk(mb, -1.2, 1.2, y0, y1, zb, zb + 0.1, "M_Joint")
    for sg in (1, -1):
        loftY(mb, [(y0, [(sg * 1.12, zb), (sg * 1.2, zb), (sg * 1.32, zb + 1.05), (sg * 1.24, zb + 1.05)]),
                   (y1, [(sg * 1.12, zb), (sg * 1.2, zb), (sg * 1.32, zb + 1.05), (sg * 1.24, zb + 1.05)])], "M_Panel")
        for i in range(6):
            y = y0 + 0.15 + i * (y1 - y0 - 0.3) / 5
            beam(mb, (sg * 1.21, y, zb + 0.02), (sg * 1.33, y, zb + 1.05), 0.06, 0.04, "M_Joint", up=X)
        blk(mb, sg * 1.2 - 0.02, sg * 1.2 + 0.05, y0, y1, zb, zb + 0.28, "M_Trim")
    for y, yy in ((y0, y0 + 0.08), (y1 - 0.08, y1)):
        blk(mb, -1.25, 1.25, y, yy, zb, zb + 1.0, "M_Panel")
    blk(mb, -1.28, 1.28, y1, y1 + 0.03, zb + 0.15, zb + 0.4, "M_Trim")
    for sg in (1, -1):
        m.lamp((sg * 0.95, y1 + 0.03, zb + 0.6), (0, 1, 0), 0.16, 0.08, "M_Tail")
    ore = MB()
    rnd = random.Random(11)
    for i in range(34):
        p = Vector((rnd.uniform(-0.95, 0.95), rnd.uniform(y0 + 0.25, y1 - 0.25), zb + 0.65 + rnd.uniform(0.0, 0.35)))
        s = rnd.uniform(0.14, 0.26)
        rot = Matrix.Rotation(rnd.uniform(0, 6), 4, Vector((rnd.random(), rnd.random(), rnd.random())).normalized())
        bblk(ore, -s, s, -s * 0.8, s * 0.8, -s * 0.6, s * 0.6, "M_Ore", 0.06, fr=T(p) @ rot)
    blk(ore, -1.12, 1.12, y0 + 0.1, y1 - 0.1, zb + 0.1, zb + 0.75, "M_Ore")
    m.part("OreLoad", ore, (0, (y0 + y1) / 2, zb + 0.1))
    # frente: para-choque, faróis
    blk(mb, -1.0, 1.0, -2.95, -2.82, 0.8, 1.1, "M_Joint")
    for sg in (1, -1):
        m.lamp((sg * 0.75, -2.955, 0.98), (0, -1, 0), 0.18, 0.1)
    m.strip((0.55, -2.86, 1.45), (0, -1, 0), 0.6, 0.04)
    # braço articulado (direita da frente): base gira em Z, lança/braço em X, broca no próprio eixo
    xa, ya = -0.55, -2.05
    S, E, Wr = Vector((xa, ya - 0.1, 1.75)), Vector((xa, -3.15, 3.3)), Vector((xa, -4.25, 2.05))
    bm_ = MB()
    cyl(bm_, (xa, ya, 1.12), (xa, ya, 1.32), 0.42, "M_Joint", n=18)
    bblk(bm_, xa - 0.3, xa + 0.3, ya - 0.35, ya + 0.3, 1.3, 1.95, "M_Trim", 0.05)
    cyl(bm_, S - X * 0.36, S + X * 0.36, 0.2, "M_Joint", n=14)
    m.part("Arm_Base", bm_, (xa, ya, 1.12))
    um = MB()
    beam(um, S, E, 0.4, 0.46, "M_Trim", up=X)
    beam(um, S.lerp(E, 0.2), S.lerp(E, 0.8), 0.42, 0.3, "M_Joint", up=X)        # faixa escura da lança
    cyl(um, E - X * 0.3, E + X * 0.3, 0.22, "M_Joint", n=14)
    for sg in (1, -1):
        cyl(um, E + X * sg * 0.3, E + X * sg * 0.34, 0.15, "M_Trim", n=14)
    hp0, hp1 = S + Vector((0, 0.05, -0.05)) + (E - S) * 0.1, S + (E - S) * 0.75
    off = (E - S).cross(X).normalized() * 0.28
    cyl(um, hp0 + off, hp0.lerp(hp1, 0.55) + off, 0.08, "M_Joint", n=10)
    cyl(um, hp0.lerp(hp1, 0.55) + off, hp1 + off, 0.045, "M_Metal", n=8)
    m.part("Arm_Boom", um, S, parent="Arm_Base")
    fm = MB()
    beam(fm, E, Wr, 0.34, 0.38, "M_Trim", up=X)
    cyl(fm, Wr - X * 0.24, Wr + X * 0.24, 0.17, "M_Joint", n=12)
    off2 = (Wr - E).cross(X).normalized() * -0.24
    cyl(fm, E + off2 + (Wr - E) * 0.1, E + off2 + (Wr - E) * 0.55, 0.07, "M_Joint", n=10)
    cyl(fm, E + off2 + (Wr - E) * 0.55, E + off2 + (Wr - E) * 0.85, 0.04, "M_Metal", n=8)
    m.part("Arm_Stick", fm, E, parent="Arm_Boom")
    drill_head(m, Wr, (0, -0.25, -1), "Arm_Stick")
    m.emp("Driver", (0.55, -2.0, 1.75))
    m.emp("Socket_Charge", (1.25, 1.0, 1.2), (1, 0, 0))
    return m.done()


# ---------------------------------------------------------------- 4. rover pressurizado
def suit(mb, Fs):
    """Traje acoplado ao suitport (costas no casco). Fs: +Z pra fora, +Y pra cima, origem no chão."""
    def P(a, h, o):
        return Fs @ Vector((a, h, o))

    def bb(a0, a1, h0, h1, o0, o1, mat, b=0.04):
        bblk(mb, a0, a1, h0, h1, o0, o1, mat, b, fr=Fs)

    bb(-0.34, 0.34, 0.96, 1.02, 0.0, 0.62, "M_Metal", 0.01)               # degrau
    bb(-0.26, 0.26, 1.75, 2.48, 0.04, 0.26, "M_White")                    # mochila (no suitport)
    bb(-0.24, 0.24, 1.55, 2.32, 0.24, 0.56, "M_White", 0.08)              # tronco
    bb(-0.25, 0.25, 1.55, 1.65, 0.23, 0.57, "M_Trim", 0.02)               # cinto
    bb(-0.12, 0.12, 1.98, 2.18, 0.55, 0.59, "M_Joint", 0.01)              # painel do peito
    hc = P(0, 2.5, 0.42)
    lathe(mb, [(0.0, -0.19), (0.13, -0.15), (0.19, 0.0), (0.13, 0.15), (0.0, 0.19)], "M_White", segs=14, fr=T(hc))
    vis = frame(P(0, 2.5, 0.5), Fs.col[2].xyz)
    lathe(mb, [(0.0, 0.135), (0.1, 0.1), (0.15, 0.03), (0.16, -0.04)], "M_Visor", segs=14, fr=vis)
    ring(mb, frame(P(0, 2.33, 0.42), Fs.col[1].xyz), 0.15, 0.2, -0.03, 0.03, "M_Trim", segs=14)
    for s in (-1, 1):
        sh, el, hd = P(s * 0.3, 2.24, 0.42), P(s * 0.36, 1.95, 0.5), P(s * 0.34, 1.68, 0.56)
        cyl(mb, sh, el, 0.075, "M_White", n=8)
        cyl(mb, el, hd, 0.068, "M_White", n=8)
        cyl(mb, hd, hd + (hd - el).normalized() * 0.1, 0.06, "M_Joint", n=8)
        ring(mb, frame(el, hd - sh), 0.07, 0.085, -0.03, 0.03, "M_Trim", segs=8)
        hp, kn, an = P(s * 0.12, 1.58, 0.4), P(s * 0.13, 1.3, 0.47), P(s * 0.13, 1.1, 0.42)
        cyl(mb, hp, kn, 0.095, "M_White", n=8)
        cyl(mb, kn, an, 0.085, "M_White", n=8)
        ring(mb, frame(kn, an - hp), 0.09, 0.105, -0.03, 0.03, "M_Trim", segs=8)
        bb(s * 0.13 - 0.08, s * 0.13 + 0.08, 1.02, 1.12, 0.3, 0.58, "M_Joint", 0.03)


def build_rover_pressurizado():
    """Rover pressurizado v2 (D32, conceito design/veiculos/rover-pressurizado-v2/): ~6,6 m, casco facetado OCO
    (dá pra ver a cabine pelas janelas), para-brisa grande dividido em dois envolvendo a frente, janelas octogonais,
    suspensão e para-choques laranja, 6 rodas, painel solar e caixas no teto, porta traseira octogonal + 2 suitports.
    O casco tem uma "banheira" estreita entre as rodas: o piso da cabine fica baixo e o casco largo começa logo
    acima dos pneus (proporção do conceito)."""
    m = Veh("rover_pressurizado")
    mb, gl = m.body, m.glass
    R, W, TX = 0.7, 0.55, 1.25
    ZB, ZT, HW = 1.5, 2.85, 1.5         # fundo do casco largo, teto, meia largura
    TW, TZ = 0.93, 0.85                 # banheira: meia largura e fundo
    YF, YR = -3.75, 2.85                # frente (−Y) e traseira
    WALL = 0.08
    FL = TZ + WALL                      # piso da cabine
    AX = [("F", -1.6), ("M", 0.0), ("R", 1.6)]
    wheels(m, AX, TX, R, W)

    def sec(h, zb, zt, cb, ct, tw=TW, tz=TZ):
        """Seção (x, z): banheira (tw, tz) + casco largo chanfrado; 12 pontos, mesma ordem que cs()."""
        return [(-tw, tz), (tw, tz), (tw, zb), (h - cb, zb), (h, zb + cb), (h, zt - ct), (h - ct, zt), (-h + ct, zt),
                (-h, zt - ct), (-h, zb + cb), (-h + cb, zb), (-tw, zb)]

    def inner(h, zb, zt, cb, ct):
        return sec(h - WALL, zb + WALL, zt - WALL, cb - 0.03, ct - 0.03, TW - WALL, TZ + WALL)
    MAIN = sec(HW, ZB, ZT, 0.15, 0.38)
    N0, N1, N2 = (YF, sec(1.15, ZB, 1.85, 0.1, 0.1)), (YF + 0.13, sec(1.3, ZB, 1.92, 0.12, 0.14)), (-2.95, MAIN)
    # --- casco: loft fechado − cavidade, depois − (janelas + porta)
    hull, cav, cut = MB(), MB(), MB()
    solid = lambda mb_, secs: loftY(mb_, [(y, pts[::-1]) for y, pts in secs], "M_Panel")   # loftY sai do avesso; o boolean precisa de volume positivo
    solid(hull, [N0, N1, N2, (YR, MAIN)])
    solid(cav, [(YF + 0.22, inner(1.28, ZB, 1.98, 0.13, 0.13)), (N2[0] + 0.07, inner(HW, ZB, ZT, 0.15, 0.38)),
                (YR - WALL, inner(HW, ZB, ZT, 0.15, 0.38))])
    axis_c = lambda c: Vector((0, c.y, 2.1))

    def win(fr, hole, outer, strip=True):
        prism(cut, fr, hole, -0.3, 0.3, "M_Panel")
        prism(gl, fr, hole, -0.05, -0.03, "M_Window")
        prism(mb, fr, outer, -0.004, 0.03, "M_Joint", inner=hole)
        if strip:   # luz ciano em cima da janela (como no conceito)
            top = max(p[1] for p in outer)
            prism(mb, fr @ T((0, top - 0.035, 0)), rect(min(0.5, (max(p[0] for p in hole) - min(p[0] for p in hole)) * 0.45),
                                                        0.025), 0.03, 0.04, "M_Glass")

    # para-brisa: faces do nariz entre N1 e N2 (lados, chanfros de cima e topo dividido no meio)
    s1, s2 = N1[1], N2[1]
    P = lambda sec_, y, k: Vector((sec_[k][0], y, sec_[k][1]))
    for a, b in ((4, 5), (5, 6), (7, 8), (8, 9)):
        quad = [P(s1, N1[0], a), P(s1, N1[0], b), P(s2, N2[0], b), P(s2, N2[0], a)]
        fr, p2 = facet(quad, axis_c)
        win(fr, inset2d(p2, 0.05), inset2d(p2, 0.0), strip=False)
    quad = [P(s1, N1[0], 6), P(s1, N1[0], 7), P(s2, N2[0], 7), P(s2, N2[0], 6)]
    fr, p2 = facet(quad, axis_c)
    for sg in (1, -1):                  # metade de cada lado do pilar central (u = 0)
        lo, hi = sorted((p for p in p2 if p[0] * sg > 0), key=lambda p: p[1])
        poly = ccw([(0.0, lo[1]), lo, hi, (0.0, hi[1])])
        win(fr, inset2d(poly, 0.05), inset2d(poly, 0.0), strip=True)
    prism(mb, fr, rect(0.1, max(p[1] for p in p2) - min(p[1] for p in p2)), -0.004, 0.035, "M_Joint")   # pilar central
    # janelas laterais octogonais (cabine e meio)
    ZW = (ZB + 0.15 + ZT - 0.38) / 2
    for sg in (1, -1):
        for y, w in ((-1.7, 1.3), (0.0, 1.1)):
            fr = F(sg * HW, y, ZW, (sg, 0, 0))
            win(fr, cham(w, 0.68, 0.2), cham(w + 0.14, 0.8, 0.25))
    # porta traseira (abertura octogonal) — a porta é o objeto Door_Rear
    ZD = 2.05
    fdr = F(0, YR, ZD, (0, 1, 0))
    prism(cut, fdr, cham(0.86, 1.3, 0.26), -0.3, 0.3, "M_Panel")
    hob = hull.build("Hull")
    K.boolean(hob, cav)
    K.boolean(hob, cut, self_inter=True)
    absorb(mb, hob)
    # --- costuras de painel (anéis escuros) + rebites
    SEAMS = (-2.93, -0.78, 0.82, 1.9, YR - 0.05)
    for y in SEAMS:
        loftY(mb, [(y - 0.018, grow(MAIN, 0.012)), (y + 0.018, grow(MAIN, 0.012))], "M_Joint", caps=False)
    for k in (4, 5, 6, 7, 8, 9):          # rebites ao longo das arestas do casco
        x, z = MAIN[k]
        n = Vector((x, 0, z - 2.1)).normalized()
        for y0, y1 in zip(SEAMS, SEAMS[1:]):
            FB.bolt_line(m.bolts, (x + n.x * 0.004, y0 + 0.08, z + n.z * 0.004), (x + n.x * 0.004, y1 - 0.08, z + n.z * 0.004),
                         max(2, int((y1 - y0) / 0.3)), n, r=0.02)
    for y in SEAMS[1:-1]:                  # rebites dos anéis (lados e teto)
        for k in (4, 5, 6, 7, 8):
            a, b = Vector((MAIN[k][0], y, MAIN[k][1])), Vector((MAIN[k + 1][0], y, MAIN[k + 1][1]))
            n = Vector(((a + b).x, 0, (a + b).z - 4.2)).normalized()
            off = Vector((0, 0.035, 0))
            FB.bolt_line(m.bolts, a + n * 0.012 + off, b + n * 0.012 + off, max(2, int((b - a).length / 0.28)), n, r=0.02)
    # --- frente: faixas ciano, para-choque laranja com faróis, grade e ganchos
    for sg in (1, -1):
        m.strip((sg * 0.62, YF - 0.005, 1.68), (0, -1, 0), 0.42, 0.05)
    bblk(mb, -1.32, 1.32, YF - 0.2, YF + 0.05, 0.86, ZB - 0.02, "M_Trim", 0.04)
    FB.louver(mb, F(0, YF - 0.2, 1.17, (0, -1, 0)), 0.5, 0.16, 3)
    for sg in (1, -1):
        for dx in (-0.12, 0.12):
            m.lamp((sg * 0.86 + dx, YF - 0.205, 1.17), (0, -1, 0), 0.16, 0.13, c=0.03)
        for x in (sg * 0.42, sg * 0.58):
            cyl(mb, (x, YF - 0.2, 0.94), (x, YF - 0.32, 0.94), 0.025, "M_Trim", n=6)
        cyl(mb, (sg * 0.42, YF - 0.32, 0.94), (sg * 0.58, YF - 0.32, 0.94), 0.025, "M_Trim", n=6)
    # --- chassi, saias laranja e suspensão (juntas laranja entre as rodas, braços por dentro)
    blk(mb, -0.8, 0.8, YF + 0.3, YR - 0.3, 0.6, TZ + 0.01, "M_Dark")
    for _, y in AX:
        cyl(mb, (-TX + 0.3, y, R), (TX - 0.3, y, R), 0.1, "M_Joint", n=10)
    for sg in (1, -1):
        bblk(mb, *sorted((sg * 0.9, sg * 1.42)), YF + 0.05, -2.42, 1.0, ZB + 0.01, "M_Trim", 0.03)   # saia da frente
        bblk(mb, *sorted((sg * 0.9, sg * 1.42)), 2.42, YR - 0.02, 1.0, ZB + 0.01, "M_Trim", 0.03)     # saia de trás
        band = [(sg * 1.3, ZB - 0.03), (sg * 1.4, ZB - 0.03), (sg * 1.54, ZB + 0.18), (sg * 1.48, ZB + 0.22)]
        loftY(mb, [(-2.45, band), (2.45, band)], "M_Trim")                 # faixa laranja sobre as rodas
        for _, yw in AX:                                                   # arcos laranja sobre cada roda (conceito)
            ro, n = R + 0.14, 7
            for i in range(n):
                a0, a1 = (math.radians(18 + (144 / n) * (i + k)) for k in (-0.08, 1.08))
                p0, p1 = (Vector((sg * TX, yw + ro * math.cos(a), R + ro * math.sin(a))) for a in (a0, a1))
                beam(mb, p0, p1, W + 0.08, 0.1, "M_Trim", up=Vector((0, (p0 + p1).y / 2 - yw, (p0 + p1).z / 2 - R)))
        for y in (-0.8, 0.8):
            m.strip((sg * 1.515, y, ZB + 0.1), (sg, 0, 0), 0.3, 0.035)
        for y in (-2.4, -0.8, 0.8, 2.4):                                   # juntas e braços da suspensão
            j = Vector((sg * 1.25, y, 1.33))
            cyl(mb, j - X * sg * 0.32, j + X * sg * 0.3, 0.085, "M_Trim", n=12)
            cyl(mb, j + X * sg * 0.3, j + X * sg * 0.33, 0.055, "M_Joint", n=10)
            for dy in ((-0.45,) if y > 2 else (0.45,) if y < -2 else (-0.45, 0.45)):
                low = Vector((sg * 0.96, y + dy, R + 0.05))
                beam(mb, j - X * sg * 0.28, low, 0.09, 0.1, "M_Trim", up=Vector((sg, 0, 0)))
        FB.louver(mb, F(sg * HW, 1.35, ZW, (sg, 0, 0)), 0.5, 0.3, 4)
        m.strip((sg * (HW + 0.004), 2.4, ZW + 0.12), (sg, 0, 0), 0.04, 0.36)
    # --- teto: painel solar (3 × 2), 2 caixas de equipamento, antena, alças laranja
    solar(mb, (0, 0.55, ZT + 0.2), 1.75, 3.6, tilt=0, nx=2, ny=3)
    for sg in (1, -1):
        for y in (-1.0, 0.55, 2.1):
            bblk(mb, sg * 0.86 - 0.05, sg * 0.86 + 0.05, y - 0.06, y + 0.06, ZT - 0.01, ZT + 0.16, "M_Trim", 0.015)
        for y in (-1.6, 2.6):              # alças (pega-mão) no teto
            for dy in (-0.14, 0.14):
                cyl(mb, (sg * 0.6, y + dy, ZT - 0.02), (sg * 0.6, y + dy, ZT + 0.07), 0.022, "M_Trim", n=6)
            cyl(mb, (sg * 0.6, y - 0.14, ZT + 0.07), (sg * 0.6, y + 0.14, ZT + 0.07), 0.022, "M_Trim", n=6)
    for sg in (1, -1):
        x = sg * 0.4
        bblk(mb, x - 0.3, x + 0.3, -2.6, -2.05, ZT - 0.02, ZT + 0.32, "M_Panel", 0.04)
        FB.louver(mb, F(x, -2.6, ZT + 0.17, (0, -1, 0)), 0.42, 0.13, 3)
        m.strip((x, -2.605, ZT + 0.05), (0, -1, 0), 0.22, 0.025)
        FB.louver(mb, F(x + sg * 0.3, -2.32, ZT + 0.15, (sg, 0, 0)), 0.3, 0.12, 2)
    antenna(mb, (-0.95, -2.75, ZT - 0.04), 0.95)
    # --- traseira: moldura laranja da porta, 2 suitports com traje, para-choque com luzes e degraus
    prism(mb, fdr, cham(1.14, 1.58, 0.36), -0.004, 0.1, "M_Trim", inner=cham(0.86, 1.3, 0.26))
    for q in cham(1.0, 1.44, 0.31):
        bolt(m.bolts, fdr @ Vector((q[0], q[1], 0.1)), Vector((0, 1, 0)), r=0.022, h=0.014)
    for sg in (-1, 1):
        m.strip((sg * 0.5, YR + 0.004, ZD), (0, 1, 0), 0.035, 0.4)
    m.strip((0, YR + 0.1, ZD + 0.72), (0, 1, 0), 0.3, 0.03)
    dm = MB()
    prism(dm, fdr, cham(0.84, 1.28, 0.25), -0.06, 0.04, "M_Panel")
    prism(dm, fdr @ T((0, 0.22, 0)), cham(0.44, 0.44, 0.13), 0.04, 0.08, "M_Trim", inner=cham(0.3, 0.3, 0.09))
    prism(dm, fdr @ T((0, 0.22, 0)), cham(0.3, 0.3, 0.09), 0.0, 0.05, "M_Window")   # vigia (fica opaca no Unity)
    prism(dm, fdr @ T((0, -0.3, 0)), rect(0.5, 0.035), 0.04, 0.05, "M_Joint")
    cyl(dm, fdr @ Vector((0.3, -0.25, 0.05)), fdr @ Vector((0.3, -0.25, 0.11)), 0.015, "M_Metal", n=6)
    cyl(dm, fdr @ Vector((0.3, -0.05, 0.05)), fdr @ Vector((0.3, -0.05, 0.11)), 0.015, "M_Metal", n=6)
    cyl(dm, fdr @ Vector((0.3, -0.27, 0.11)), fdr @ Vector((0.3, -0.03, 0.11)), 0.018, "M_Metal", n=6)   # alça
    m.part("Door_Rear", dm, (-0.43, YR, ZD))     # pivô na dobradiça (lado −X); abre girando em Z local
    ZF = 1.2                                     # pés dos trajes (degrau em cima do para-choque)
    for sg in (1, -1):
        xs = sg * 1.02
        fs = F(xs, YR, 2.17, (0, 1, 0))
        prism(mb, fs, cham(0.8, 1.06, 0.25), -0.004, 0.08, "M_Trim", inner=cham(0.62, 0.9, 0.2))
        prism(mb, fs, cham(0.62, 0.9, 0.2), -0.004, 0.02, "M_Dark")                       # nicho do suitport
        suit(mb, frame(Vector((xs, YR, 0)), Y) @ T((0, ZF - 1.02, 0)))
        bblk(mb, xs - 0.38, xs + 0.38, YR, YR + 0.5, ZF - 0.07, ZF - 0.01, "M_Trim", 0.015)    # degrau laranja
        m.strip((sg * 1.44, YR + 0.004, 2.0), (0, 1, 0), 0.035, 0.45)
    bblk(mb, -1.4, 1.4, YR - 0.05, YR + 0.22, 0.86, ZF - 0.07, "M_Trim", 0.04)
    FB.louver(mb, F(0, YR + 0.22, 1.0, (0, 1, 0)), 0.5, 0.14, 3)
    for sg in (1, -1):
        m.lamp((sg * 0.9, YR + 0.225, 1.0), (0, 1, 0), 0.24, 0.1, "M_Tail", c=0.03)
        for x in (sg * 0.42, sg * 0.58):
            cyl(mb, (x, YR + 0.22, 0.9), (x, YR + 0.34, 0.9), 0.025, "M_Trim", n=6)
        cyl(mb, (sg * 0.42, YR + 0.34, 0.9), (sg * 0.58, YR + 0.34, 0.9), 0.025, "M_Trim", n=6)
    # --- cabine: piso, 2 bancos, painel com manche e telas, console, armários e caixas no fundo
    blk(mb, -TW + WALL, TW - WALL, YF + 0.3, YR - 0.1, FL, FL + 0.02, "M_Dark")
    zs = FL + 0.45                       # assento (= empty Driver; o capacete chega a ~zs + 1,1)
    for sg in (1, -1):
        x = sg * 0.5
        bblk(mb, x - 0.2, x + 0.2, -2.0, -1.62, FL, zs - 0.1, "M_Dark", 0.03)                  # base
        bblk(mb, x - 0.26, x + 0.26, -2.32, -1.62, zs - 0.12, zs, "M_Seat", 0.05)              # almofada
        bk = T((x, -1.62, zs - 0.05)) @ rotx(-12)
        bblk(mb, -0.26, 0.26, -0.02, 0.14, 0.0, 0.68, "M_Seat", 0.05, fr=bk)                   # encosto
        bblk(mb, -0.14, 0.14, 0.0, 0.12, 0.72, 0.92, "M_Seat", 0.04, fr=bk)                    # apoio de cabeça
        bblk(mb, -0.28, -0.24, -0.05, 0.16, 0.3, 0.42, "M_Trim", 0.01, fr=bk)
        bblk(mb, 0.24, 0.28, -0.05, 0.16, 0.3, 0.42, "M_Trim", 0.01, fr=bk)
    ZDB = 1.72                                                                                 # topo do painel
    bblk(mb, -TW + WALL, TW - WALL, -3.45, -2.82, FL, ZDB, "M_Panel", 0.05)                    # painel
    for sg in (1, -1):
        bblk(mb, *sorted((sg * 0.82, sg * 1.2)), -3.42, -2.82, ZB + WALL, ZDB, "M_Panel", 0.04)
    ft = T((0, -2.95, ZDB + 0.03)) @ rotx(-28)                                                 # tampo inclinado
    bblk(mb, -1.18, 1.18, -0.28, 0.08, -0.06, 0.02, "M_Dark", 0.02, fr=ft)
    for x, w in ((-0.05, 0.42), (-0.55, 0.3), (1.0, 0.16)):                                    # telas do painel
        FB.screen(mb, F(x, -2.84, ZDB + 0.09, (0, 1, 0.6)), w, 0.15)
    col0, col1 = Vector((0.5, -2.9, ZDB - 0.05)), Vector((0.5, -2.6, ZDB + 0.15))
    bblk(mb, 0.42, 0.58, -2.95, -2.8, ZDB - 0.25, ZDB + 0.02, "M_Dark", 0.02)
    cyl(mb, col0, col1, 0.04, "M_Metal", n=8)
    yk = frame(col1, col1 - col0)
    prism(mb, yk, cham(0.24, 0.17, 0.05), 0.0, 0.06, "M_Dark")                               # cubo do manche
    prism(mb, yk, rect(0.12, 0.07), 0.06, 0.065, "M_Glass")                                    # telinha
    for s in (-1, 1):                                                                          # alças do manche
        cyl(mb, yk @ Vector((s * 0.12, 0.0, 0.03)), yk @ Vector((s * 0.2, -0.04, 0.03)), 0.03, "M_Dark", n=8)
        cyl(mb, yk @ Vector((s * 0.2, -0.04, 0.03)), yk @ Vector((s * 0.21, -0.2, 0.03)), 0.032, "M_Dark", n=8)
    bblk(mb, -0.18, 0.18, -2.82, -1.85, FL, zs + 0.05, "M_Panel", 0.03)                        # console central
    prism(mb, F(0, -2.3, zs + 0.055, (0, 0, 1)), rect(0.22, 0.3), 0.0, 0.006, "M_Glass")
    for sg in (1, -1):                                                                         # armários na prateleira
        x0, x1 = sorted((sg * 1.4, sg * 0.88))
        bblk(mb, x0, x1, 0.95, 2.7, ZB + WALL, 2.38, "M_Panel", 0.03)
        for y in (1.4, 2.25):
            blk(mb, *sorted((sg * 0.87, sg * 0.89)), y - 0.06, y + 0.06, 2.0, 2.05, "M_Trim")
    crate(mb, (0.42, 0.45, FL), 0.5, 0.5, 0.42)
    crate(mb, (0.42, 0.45, FL + 0.42), 0.44, 0.44, 0.34)
    crate(mb, (-0.45, 0.6, FL), 0.55, 0.6, 0.45)
    blk(mb, -0.7, 0.7, -2.2, 2.4, ZT - WALL - 0.03, ZT - WALL, "M_Light")                       # luz do teto
    # --- recarga e empties
    prism(mb, F(HW, 2.4, ZW - 0.2, (1, 0, 0)), circle(0.1, 12), -0.01, 0.03, "M_Joint")         # tomada de recarga
    prism(mb, F(HW, 2.4, ZW - 0.2, (1, 0, 0)), circle(0.07, 12), 0.03, 0.045, "M_Charge", inner=circle(0.045, 12))
    m.emp("Socket_Charge", (HW + 0.045, 2.4, ZW - 0.2), (1, 0, 0))
    m.emp("Driver", (0.5, -1.98, zs))
    m.emp("Seat_1", (-0.5, -1.98, zs))
    return m.done()


def facet(pts, axis_c):
    """Frame no plano de um polígono convexo 3D (+Z pra fora do eixo do casco) e os pontos 2D (CCW, sem repetidos)."""
    pts = [Vector(p) for p in pts]
    pts = [p for i, p in enumerate(pts) if (p - pts[i - 1]).length > 1e-6]
    c = sum(pts, Vector()) / len(pts)
    n = Vector()
    for a, b in zip(pts, pts[1:] + pts[:1]):
        n += a.cross(b)
    n.normalize()
    if n.dot(c - axis_c(c)) < 0:
        n = -n
    fr = frame(c, n)
    inv = fr.inverted()
    return fr, ccw([tuple((inv @ p).xy) for p in pts])


def ccw(poly):
    a = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]))
    return poly if a > 0 else poly[::-1]


def inset2d(poly, m):
    """Contorno convexo CCW recuado m pra dentro (m < 0 = pra fora), mesmo nº de pontos."""
    n = len(poly)
    lines = []
    for i in range(n):
        a, b = Vector(poly[i]), Vector(poly[(i + 1) % n])
        d = (b - a).normalized()
        nin = Vector((-d.y, d.x))
        lines.append((a + nin * m, d))
    out = []
    for i in range(n):
        (p0, d0), (p1, d1) = lines[i - 1], lines[i]
        den = d0.x * d1.y - d0.y * d1.x
        if abs(den) < 1e-9:
            out.append(tuple(p1))
            continue
        t = ((p1.x - p0.x) * d1.y - (p1.y - p0.y) * d1.x) / den
        out.append(tuple(p0 + d0 * t))
    return out


def grow(sec, d):
    """Seção (x, z) do casco inflada d (pro anel de costura ficar por fora)."""
    cx, cz = 0.0, sum(z for _, z in sec) / len(sec)
    return [(x + math.copysign(d, x), z + (d if z > cz else -d)) for x, z in sec]


def absorb(mb, ob):
    """Copia um objeto pronto (ex.: resultado de boolean) pro MB e apaga o objeto."""
    me = ob.data
    names = [s.material.name for s in ob.material_slots]
    o = len(mb.v)
    mb.v += [ob.matrix_world @ v.co for v in me.vertices]
    for p in me.polygons:
        mb.f.append([o + i for i in p.vertices])
        mb.m.append(names[p.material_index] if names else "M_Panel")
    bpy.data.objects.remove(ob, do_unlink=True)


# ---------------------------------------------------------------- 5. caminhão de carga
def build_caminhao():
    m = Veh("caminhao_carga")
    mb, gl = m.body, m.glass
    R, W, TX = 0.68, 0.52, 1.2
    AX = (-3.75, 2.3, 3.75)
    wheels(m, [("F", AX[0]), ("M", AX[1]), ("R", AX[2])], TX, R, W)
    blk(mb, -0.75, 0.75, -4.7, 4.8, 0.55, 1.38, "M_Joint")
    for y in AX:
        cyl(mb, (-TX + 0.25, y, R), (TX - 0.25, y, R), 0.11, "M_Joint", n=10)
    # cabine baixa em cunha (autônoma, com visor); fundo acima das rodas da frente
    zc = 1.4
    zr = 2.95     # teto: capacete sentado ~2,85 m (era 2,15–2,2)
    loftY(mb, [(-5.25, cs(2.2, 0.8, 1.45, 0.12, 0.2)), (-4.55, cs(2.55, zc, zr, 0.12, 0.32)),
               (-2.85, cs(2.55, zc, zr + 0.05, 0.12, 0.3))], "M_Panel")
    for sg in (1, -1):
        band = [(sg * 1.27, zc + 0.08), (sg * 1.31, zc + 0.08), (sg * 1.31, zc + 0.36), (sg * 1.27, zc + 0.36)]
        loftY(mb, [(-4.55, band), (-2.85, band)], "M_Trim")
        side_bolts(m, sg * 1.32, -4.4, -3.0, zc + 0.22, 6, sg)
        prism(gl, F(sg * 1.275, -3.7, 2.3, (sg, 0, 0)), cham(1.1, 0.45, 0.06), 0.0, 0.02, "M_Window")
        for y in AX:
            ring(mb, frame(Vector((sg * TX, y, R)), X), R + 0.07, R + 0.17, -W / 2 - 0.04, W / 2 + 0.04, "M_Trim",
                 segs=14, a0=0, a1=180)
    a, b = Vector((0, -5.25, 1.45)), Vector((0, -4.55, zr))   # linha central da face inclinada
    n = (b - a).cross(X).normalized()
    n = -n if n.y > 0 else n
    fw = frame((a + b) / 2 + n * 0.005, n)
    prism(mb, fw, cham(1.75, (b - a).length * 0.86, 0.1), -0.02, 0.015, "M_Joint")
    prism(gl, fw, cham(1.6, (b - a).length * 0.6, 0.08), 0.0, 0.025, "M_Window")
    prism(gl, fw @ T((0, -(b - a).length * 0.36, 0)), rect(1.5, 0.05), 0.0, 0.03, "M_Glass")
    blk(mb, -1.15, 1.15, -5.42, -5.22, 0.62, 1.05, "M_Trim")
    for sg in (1, -1):
        m.lamp((sg * 0.75, -5.255, 1.05), (0, -1, 0), 0.34, 0.1)
        cyl(mb, (sg * 0.55, -5.42, 0.75), (sg * 0.55, -5.55, 0.75), 0.05, "M_Joint", n=8)
    m.strip((0, -5.255, 1.05), (0, -1, 0), 0.7, 0.05)
    solar(mb, (0, -3.7, zr + 0.17), 1.9, 1.4, nx=3, ny=2)
    for x in (-0.8, 0.8):
        cyl(mb, (x, -3.7, zr + 0.03), (x, -3.7, zr + 0.13), 0.04, "M_Joint", n=8)
    antenna(mb, (1.0, -3.0, zr), 0.7)
    # plataforma
    zd = 1.55
    blk(mb, -1.3, 1.3, -2.8, 4.85, 1.38, zd, "M_Dark")
    for sg in (1, -1):
        blk(mb, *sorted((sg * 1.22, sg * 1.32)), -2.8, 4.85, 1.32, zd + 0.06, "M_Trim")
        side_bolts(m, sg * 1.33, -2.7, 4.7, 1.42, 14, sg)
        for y in (-1.35, 0.95, 3.3):
            m.strip((sg * 1.325, y, 1.5), (sg, 0, 0), 0.4, 0.04)
        for y in (-2.0, 0.0, 1.7, 4.5):   # postes da grade lateral
            cyl(mb, (sg * 1.27, y, zd), (sg * 1.27, y, zd + 0.35), 0.03, "M_Trim", n=6)
        cyl(mb, (sg * 1.27, -2.0, zd + 0.35), (sg * 1.27, 4.5, zd + 0.35), 0.03, "M_Trim", n=6)
    for y in [-2.65 + 0.5 * i for i in range(15)]:
        blk(mb, -1.25, 1.25, y - 0.02, y + 0.02, zd, zd + 0.015, "M_Metal")
    blk(mb, -1.32, 1.32, 4.85, 4.95, 1.25, zd + 0.06, "M_Trim")
    for sg in (1, -1):
        m.lamp((sg * 1.0, 4.955, 1.42), (0, 1, 0), 0.22, 0.08, "M_Tail")
    # mastro de sensores
    ym = -2.6
    cyl(mb, (0.0, ym, zd), (0.0, ym, 3.3), 0.07, "M_Metal", n=10)
    cyl(mb, (0.0, ym, zd), (0.0, ym, 1.9), 0.14, "M_Joint", n=12)
    cyl(mb, (0.0, ym, 3.25), (0.0, ym, 3.58), 0.17, "M_Panel", n=14)
    ring(mb, T((0, ym, 0)), 0.165, 0.18, 3.38, 3.45, "M_Glass", segs=14)
    antenna(mb, (0.0, ym, 3.58), 0.25)
    # 3 contêineres removíveis (pivô no centro da base)
    for i, y in enumerate((-1.35, 0.95, 3.3), 1):
        cm = MB()
        crate(cm, (0, y, zd), 2.1, 2.05, 1.5)
        m.part(f"Container_{i}", cm, (0, y, zd))
    m.emp("Driver", (0.6, -3.7, 1.75))
    m.emp("Socket_Charge", (1.31, -3.0, zc + 0.5), (1, 0, 0))
    return m.done()


# ---------------------------------------------------------------- 6. trator de terraplanagem
def track(m, name, xc, y0, y1, r, w):
    """Esteira em estádio (rolar a UV no Unity) + rodas internas. Pivô no centro."""
    tm = MB()
    pts = []
    lift = 0.06                  # altura das garras: o topo delas pisa em z = 0
    L = y1 - y0
    per = 2 * L + 2 * math.pi * r
    N = 56
    for i in range(N):
        s = per * i / N
        if s < L:
            p, nrm = Vector((0, y0 + s, 0)), Vector((0, 0, -1))
        elif s < L + math.pi * r:
            a = (s - L) / r
            p, nrm = Vector((0, y1 + r * math.sin(a), r - r * math.cos(a))), Vector((0, math.sin(a), -math.cos(a)))
        elif s < 2 * L + math.pi * r:
            p, nrm = Vector((0, y1 - (s - L - math.pi * r), 2 * r)), Vector((0, 0, 1))
        else:
            a = (s - 2 * L - math.pi * r) / r
            p, nrm = Vector((0, y0 - r * math.sin(a), r + r * math.cos(a))), Vector((0, -math.sin(a), math.cos(a)))
        pts.append((p + Vector((xc, 0, lift)), nrm))
    rings_ = []
    for p, nrm in pts:
        q = p + nrm * 0.0
        rings_.append([q + X * (-w / 2), q + X * (w / 2), q + X * (w / 2) - nrm * 0.1, q + X * (-w / 2) - nrm * 0.1])
    n = 4
    verts = [v for r_ in rings_ for v in r_]
    faces = []
    for i in range(N):
        j = (i + 1) % N
        for k in range(n):
            faces.append([i * n + k, i * n + (k + 1) % n, j * n + (k + 1) % n, j * n + k])
    tm.add(verts, faces, "M_Tyre")
    for p, nrm in pts:
        box(tm, frame(p, nrm, X), 0.08, w + 0.02, -0.01, 0.06, "M_Joint")
    for y, rr in ((y0, r - 0.12), (y1, r - 0.12)):
        cyl(tm, (xc - w * 0.4, y, r + lift), (xc + w * 0.4, y, r + lift), rr, "M_Trim", n=16)
        cyl(tm, (xc - w * 0.42, y, r + lift), (xc + w * 0.42, y, r + lift), rr * 0.35, "M_Joint", n=10)
    for i in range(4):
        y = y0 + L * (i + 0.5) / 4
        cyl(tm, (xc - w * 0.4, y, 0.26 + lift), (xc + w * 0.4, y, 0.26 + lift), 0.16, "M_Trim", n=12)
    blk(tm, xc - w * 0.12, xc + w * 0.12, y0, y1, 0.3 + lift, 2 * r - 0.25 + lift, "M_Joint")
    m.part(name, tm, (xc, (y0 + y1) / 2, r + lift))


def build_trator():
    m = Veh("trator_terraplanagem")
    mb, gl = m.body, m.glass
    TXc, TW, TR = 1.2, 0.7, 0.45
    for s, sg in SIDES:
        track(m, f"Track_{s}", sg * TXc, -1.9, 1.9, TR, TW)
    blk(mb, -0.84, 0.84, -2.0, 2.1, 0.3, 1.05, "M_Joint")
    HW = 1.15                     # meia largura do casco (as esteiras ficam à mostra por fora)
    loftY(mb, [(-2.1, cs(2 * HW - 0.3, 1.05, 1.75, 0.05, 0.2)), (-1.8, cs(2 * HW, 1.02, 2.0, 0.05, 0.28)),
               (1.95, cs(2 * HW, 1.02, 2.0, 0.05, 0.28)), (2.2, cs(2 * HW - 0.3, 1.05, 1.85, 0.05, 0.2))], "M_Panel")
    for sg in (1, -1):
        blk(mb, *sorted((sg * 0.84, sg * 1.62)), -2.4, 2.4, 1.03, 1.08, "M_Trim")             # para-lama da esteira
        band = [(sg * HW, 1.04), (sg * (HW + 0.04), 1.04), (sg * (HW + 0.04), 1.4), (sg * HW, 1.4)]
        loftY(mb, [(-1.8, band), (1.95, band)], "M_Trim")
        side_bolts(m, sg * (HW + 0.05), -1.7, 1.85, 1.22, 10, sg)
        FB.louver(mb, F(sg * HW, 0.9, 1.7, (sg, 0, 0)), 0.9, 0.36, 5)
        m.strip((sg * (HW + 0.01), -0.9, 1.7), (sg, 0, 0), 0.5, 0.05)
        blk(mb, *sorted((sg * 1.6, sg * 1.82)), -1.1, -0.7, 0.6, 1.04, "M_Joint")   # suporte da articulação
    # casa de máquinas + solar + barra de sensores
    bblk(mb, -0.85, 0.85, -1.1, 1.75, 1.98, 2.55, "M_Panel", 0.05)
    FB.louver(mb, F(0, 1.755, 2.27, (0, 1, 0)), 1.2, 0.35, 4)
    solar(mb, (0, 0.3, 2.68), 1.8, 1.7, nx=3, ny=3)
    for x in (-0.8, 0.8):
        for y in (-0.4, 1.0):
            cyl(mb, (x, y, 2.55), (x, y, 2.64), 0.04, "M_Joint", n=8)
    cyl(mb, (0, -1.45, 2.0), (0, -1.45, 2.55), 0.09, "M_Joint", n=10)
    bblk(mb, -0.75, 0.75, -1.65, -1.3, 2.55, 2.85, "M_Panel", 0.04)
    blk(mb, -0.78, 0.78, -1.66, -1.6, 2.55, 2.6, "M_Trim")
    m.strip((0, -1.655, 2.72), (0, -1, 0), 1.1, 0.1)
    antenna(mb, (0.75, 1.5, 2.55), 0.8)
    for sg in (1, -1):
        m.lamp((sg * 0.72, -2.105, 1.45), (0, -1, 0), 0.24, 0.11)
        m.lamp((sg * 0.72, 2.205, 1.45), (0, 1, 0), 0.22, 0.08, "M_Tail")
    m.strip((0, -2.105, 1.45), (0, -1, 0), 0.8, 0.05)
    # lâmina (pivô na articulação dos braços, gira em X)
    bm_ = MB()
    hy, hz, bw = -0.9, 0.72, 3.5
    prof = []
    for i in range(9):
        t = i / 8
        prof.append((-3.0 + 0.3 * math.sin(math.pi * t) + 0.12 * t, 0.02 + 1.05 * t))
    back = [(y + 0.1, z) for y, z in reversed(prof)]
    sec = prof + back
    loft3(bm_, [[(x, y, z) for y, z in sec] for x in (-bw / 2, bw / 2)], "M_Metal")
    for x in (-bw / 2 - 0.04, bw / 2):
        loft3(bm_, [[(xx, y + 0.02, z) for y, z in sec] for xx in (x, x + 0.04)], "M_Joint")
    blk(bm_, -bw / 2, bw / 2, -3.06, -2.9, 0.0, 0.14, "M_Joint")
    blk(bm_, -bw / 2, bw / 2, -2.8, -2.68, 0.95, 1.07, "M_Trim")
    for x in (-1.15, 0.0, 1.15):
        beam(bm_, (x, -2.72, 0.1), (x, -2.72, 1.0), 0.12, 0.14, "M_Trim", up=Y)
    for sg in (1, -1):
        beam(bm_, (sg * 1.7, -2.7, 0.4), (sg * 1.7, hy, hz), 0.14, 0.18, "M_Trim", up=X)
        cyl(bm_, (sg * 1.6, hy, hz), (sg * 1.82, hy, hz), 0.12, "M_Joint", n=12)
        top = Vector((sg * 0.6, -2.0, 1.55))
        bot = Vector((sg * 0.6, -2.72, 0.85))
        cyl(bm_, top, top.lerp(bot, 0.5), 0.08, "M_Joint", n=10)
        cyl(bm_, top.lerp(bot, 0.5), bot, 0.045, "M_Metal", n=8)
    m.part("Blade", bm_, (0, hy, hz))
    m.emp("Socket_Charge", (1.645, 0.0, 1.2), (1, 0, 0))
    return m.done()


# ---------------------------------------------------------------- 7. poste de recarga
def build_poste_recarga():
    m = Veh("poste_recarga")
    mb = m.body
    bblk(mb, -0.6, 0.6, -0.5, 0.5, 0.0, 0.16, "M_Panel", 0.03)
    blk(mb, -0.61, 0.61, -0.51, 0.51, 0.04, 0.08, "M_Trim")
    FB.cabinet(m, -0.34, 0.34, -0.26, 0.26, 0.16, 2.45, mat="M_Panel")
    for sg in (1, -1):
        m.strip((sg * 0.2, -0.265, 1.3), (0, -1, 0), 0.05, 0.8)
    FB.louver(mb, F(0, -0.265, 0.7, (0, -1, 0)), 0.36, 0.4, 5)
    FB.screen(mb, F(0, -0.265, 1.75, (0, -1, 0)), 0.32, 0.2)
    blk(mb, -0.36, 0.36, -0.28, 0.28, 2.45, 2.55, "M_Joint")
    # braço do cabo (gira em Z no topo) + cabo + plugue
    am = MB()
    piv = Vector((0, 0, 2.55))
    cyl(am, piv, piv + Vector((0, 0, 0.18)), 0.2, "M_Joint", n=14)
    bblk(am, -0.16, 0.16, -0.18, 0.18, 2.7, 3.05, "M_Trim", 0.04)
    beam(am, (0, 0.0, 2.92), (0, -1.15, 2.92), 0.2, 0.22, "M_Trim", up=UP)
    bblk(am, -0.13, 0.13, -1.3, -1.05, 2.72, 3.02, "M_Trim", 0.03)
    prism(am, F(0.105, -0.6, 2.92, (1, 0, 0)), rect(0.6, 0.05), -0.01, 0.015, "M_Glass")
    pts = []
    tip = Vector((0, -1.18, 2.72))
    plug = Vector((0, -1.12, 1.12))
    for i in range(13):
        t = i / 12
        p = tip.lerp(plug, t)
        p.y -= 0.32 * math.sin(math.pi * t)
        p.z -= 0.35 * math.sin(math.pi * t) ** 2
        pts.append(p)
    for a, b in zip(pts, pts[1:]):
        cyl(am, a, b, 0.035, "M_Tyre", n=8)
    cyl(am, plug, plug - Vector((0, 0, 0.18)), 0.07, "M_Joint", n=12)
    ring(am, T(plug), 0.07, 0.085, -0.12, -0.08, "M_Glass", segs=12)
    cyl(am, plug - Vector((0, 0, 0.18)), plug - Vector((0, 0, 0.28)), 0.05, "M_Trim", n=12)
    m.part("CableArm", am, piv)
    m.sockets.append(("Socket_Plug", frame(plug - Vector((0, 0, 0.28)), Vector((0, 0, -1)))))
    antenna(mb, (0.2, 0.15, 2.55), 0.25)
    m.power((0.0, 0.26, 1.5), (0, 1, 0))      # tomada da rede atrás, ~1,5 m (D40); o braço do cabo fica na frente
    return m.done()


PIECES = {
    "rover_aberto": build_rover_aberto,
    "rover_minerador": build_rover_minerador,
    "rover_pressurizado": build_rover_pressurizado,
    "caminhao_carga": build_caminhao,
    "trator_terraplanagem": build_trator,
    "poste_recarga": build_poste_recarga,
}
BUDGET = {"rover_aberto": 25000,
          "rover_minerador": 25000, "rover_pressurizado": 25000, "caminhao_carga": 25000,
          "trator_terraplanagem": 20000, "poste_recarga": 3000}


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
                print(f"   {o.name:14s} pos={tuple(round(v, 3) for v in mt.translation)} "
                      f"+Z={tuple(round(v, 3) for v in mt.col[2].xyz)} +Y={tuple(round(v, 3) for v in mt.col[1].xyz)}")
        export(name, root, fbx)
    print("\n[veiculos] resumo de triângulos")
    for n, (t, per) in summary.items():
        flag = "OK" if t <= BUDGET[n] else f"ACIMA DA META {BUDGET[n]}"
        print(f"   {n:24s} {t:6d} ({flag})   " + "  ".join(f"{k}={v}" for k, v in sorted(per.items())))


def export(name, root, fbx):
    K.export(os.path.join(SAIDA, name + ".blend"), os.path.join(FBX_DIR, name + ".fbx") if fbx else None)


if __name__ == "__main__":
    main()
