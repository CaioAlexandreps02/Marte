"""Módulo de garagem de veículos (D27) — modelagem procedural no Blender, kit da base (D21).

Uso (da raiz do repo; blender = "C:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe"):
    blender -b --python ferramentas/blender/garagem.py                       # só o .blend
    blender -b --python ferramentas/blender/garagem.py -- --render v1        # .blend + renders da rodada v1
    blender -b --python ferramentas/blender/garagem.py -- --render v3 --final --fbx   # versão final (amostras altas + FBX)

Gera ferramentas/blender/saida/garagem.blend (+ Unity/Assets/Art/Base/garagem.fbx com --fbx) e os renders em
design/veiculos/modelos/garagem/<v>_*.jpg.

Convenções (iguais ao kit): metros do Blender, +Z pra cima, origem no plano de apoio dos pés. No jogo a peça entra
com scale 1,6 como as outras da base (Data/buildings.json), então as medidas internas foram tiradas dos veículos
reais ÷ 1,6. Eixo comprido = Y: porta de veículos em +Y, fundo em −Y. Os veículos estacionam de frente pro fundo
(frente do veículo = −Y, como no veiculos.py).
- Socket_A: no fundo, à direita (+X), mesmo colar/flange/altura (PORT_Z) dos corredores; Hatch_A fecha a porta solta.
- VehicleDoor (empty) com VehicleDoor_L (+X) e VehicleDoor_R (−X): abrir = deslizar cada folha DOOR_SLIDE m pro
  lado dela (±X local), por dentro da parede da frente.
- ChargeArm_L (+X) / ChargeArm_R (−X): pivô no suporte da parede; ChargePlug_L/R = ponta do plugue.
- Bay_L / Bay_R (vagas pequenas) e Bay_Large (vaga única): onde fica a origem do veículo (no piso, frente = −Y).
- Glass: vidros da cabine de controle (M_Glass; o Unity deixa transparente).
- MechanicBench: bancada de mecânico (D39) no fundo; o Unity abre a tela de vida dos veículos ao mirar nela + E.
  Renders só da bancada: `-- --render-bancada v1` (design/veiculos/modelos/garagem/bancada_<v>_*.jpg).
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit_comum as K  # noqa: E402
from kit_comum import (FBX_DIR, MB, PORT_OD, PORT_Z, ROOT, SAIDA, UP, bar, bolt, boolean, box, circle,  # noqa: E402
                       empty, export, finish, frame, hatch, join, piston_leg, prism, reset_scene, root_empty,
                       tri_report)

# ---------------------------------------------------------------- parâmetros (metros do Blender; ×1,6 no jogo)
SCALE_GAME = 1.6
FLOOR_Z = 0.8                     # piso interno (igual ao domo)
BASE_Z = 0.55                     # pé das paredes / topo da saia
HALF = [(4.25, BASE_Z), (4.25, 2.6), (3.75, 3.95), (2.75, 4.75), (1.0, 5.1)]   # perfil facetado (metade +X)
OUT = HALF + [(-x, z) for x, z in reversed(HALF)]                               # anti-horário, fecha embaixo
SHELL_T = 0.18                    # espessura do casco
Y_END = 5.6                       # faces externas da frente (+) e do fundo (−)
Y_FRAME = 5.0                     # início dos aros das pontas
Y_WALL = 5.3                      # face interna das paredes das pontas (= fim do piso)
STRAPS = (-2.8, 0.0, 2.8)         # cintas laranja
DOOR_W, DOOR_TOP, DOOR_CH = 3.6, 4.25, 0.7       # vão da porta de veículos (largura, topo, chanfro)
DOOR_SLIDE = 1.8
HATCH_X = 2.0                     # porta de pedestre (Socket_A) no fundo
PORT_DOOR_D = 1.9                 # vão da porta na parede (igual ao domo)
BOOTH = (-4.0, -1.7, -Y_WALL, -3.2, 2.9)        # cabine: x0, x1, y0, y1, topo
BAY_X, BAY_Y = 1.6, 1.0           # centro das vagas pequenas (±X) e de todas em Y
BAY_W, BAY_Y0, BAY_Y1 = 2.9, -2.6, 4.7
RAIL_X = (0.95, 2.25)             # trilhos (bitola dos pequenos; o par interno serve o grande)
ARM_Y, ARM_Z = 0.9, 2.5
JET_Y = (-0.9, 2.7)
RAMP_L = 3.2
BENCH_X = -0.35                   # centro da bancada de mecânico (D39) no fundo, entre a cabine e o patamar
LEG_Y = (-4.3, -1.45, 1.45, 4.3)
T = Matrix.Translation
TRI_BUDGET = 40000

OUT_DIR = os.path.join(ROOT, "design", "veiculos", "modelos", "garagem")
VEH_DIR = os.path.join(SAIDA, "veiculos")


# ---------------------------------------------------------------- utilidades
def offset(pts, d, d_bottom=0.0):
    """Desloca o polígono convexo anti-horário `pts` (x, z) d pra fora (d < 0 = pra dentro); a aresta de baixo
    (última) desloca d_bottom."""
    n = len(pts)
    lines = []
    for i in range(n):
        a, b = Vector(pts[i]), Vector(pts[(i + 1) % n])
        t = (b - a).normalized()
        nrm = Vector((t.y, -t.x))
        lines.append((a + nrm * (d_bottom if i == n - 1 else d), t))
    res = []
    for i in range(n):
        (p1, t1), (p2, t2) = lines[i - 1], lines[i]
        den = t1.x * t2.y - t1.y * t2.x
        s = ((p2.x - p1.x) * t2.y - (p2.y - p1.y) * t2.x) / den
        q = p1 + t1 * s
        res.append((q.x, q.y))
    return res


def profile_z(x, d=0.0):
    """Altura do perfil (deslocado d) na abscissa x (parte de cima)."""
    pts = offset(OUT, d)
    x = abs(x)
    half = pts[:len(HALF)]
    for (x0, z0), (x1, z1) in zip(half, half[1:]):
        if min(x0, x1) - 1e-6 <= x <= max(x0, x1) + 1e-6 and abs(x1 - x0) > 1e-6:
            return z0 + (z1 - z0) * (x - x0) / (x1 - x0)
    return half[-1][1]


def blk(mb, x0, x1, y0, y1, z0, z1, mat):
    box(mb, T(((x0 + x1) / 2, (y0 + y1) / 2, 0)), abs(x1 - x0), abs(y1 - y0), min(z0, z1), max(z0, z1), mat)


def face_frame(y, sgn):
    """Frame numa face de ponta: x local = X do mundo (sgn=−1) ou −X (sgn=+1), y local = Z, z local = sgn·Y."""
    return frame(Vector((0, y, 0)), Vector((0, sgn, 0)))


def ring_section(mb, y0, y1, d, thick, mat_out, mat_in="M_Panel", mat_cap="M_Joint"):
    """Trecho do casco: o perfil OUT deslocado d (fora) até d−thick (dentro), extrudado de y0 a y1 (sólido)."""
    O, I = offset(OUT, d), offset(OUT, d - thick)
    n = len(O)
    v = [(x, y0, z) for x, z in O] + [(x, y1, z) for x, z in O] + [(x, y0, z) for x, z in I] + [(x, y1, z) for x, z in I]
    mb.add(v, [[i, i + 1, n + i + 1, n + i] for i in range(n - 1)], mat_out)
    mb.add(v, [[2 * n + i + 1, 2 * n + i, 3 * n + i, 3 * n + i + 1] for i in range(n - 1)], mat_in)
    caps = [[i + 1, i, 2 * n + i, 2 * n + i + 1] for i in range(n - 1)]
    caps += [[n + i, n + i + 1, 3 * n + i + 1, 3 * n + i] for i in range(n - 1)]
    caps += [[k, 2 * n + k, 3 * n + k, n + k] for k in (0, n - 1)]
    mb.add(v, caps, mat_cap)


def facet_points(d, frac):
    """Pontos ao longo do perfil (sem a aresta de baixo) em cada fração `frac` de cada faceta."""
    O = offset(OUT, d)
    res = []
    for a, b in zip(O, O[1:]):
        for f in frac:
            res.append((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, b[0] - a[0], b[1] - a[1]))
    return res


def hazard(mb, x0, x1, z0, z1, y, sgn, h=0.2, depth=0.02):
    """Faixa zebrada amarelo/preto numa face de ponta (normal sgn·Y)."""
    fr = face_frame(y, sgn)
    k = -sgn
    blk(mb, x0, x1, y, y + sgn * depth * 0.6, z0, z1, "M_Joint")
    skew = (x1 - x0) * 0.7
    za = z0
    while za + h + skew <= z1 + 1e-6:
        pts = [(k * x0, za), (k * x1, za + skew), (k * x1, za + skew + h), (k * x0, za + h)]
        prism(mb, fr, pts, 0, depth, "M_Trim")
        za += 2 * h


def as_part(mb, name, pivot):
    """Objeto com a origem no pivô (para animar)."""
    ob = mb.build(name, merge=False)
    ob.data.transform(T(-Vector(pivot)))
    ob.location = pivot
    return ob


# ---------------------------------------------------------------- casco
def build_shell(sh, bolts):
    # trechos de painéis entre as cintas + aros grossos nas pontas
    edges = [-Y_FRAME] + list(STRAPS) + [Y_FRAME]
    for a, b in zip(edges, edges[1:]):
        ring_section(sh, a + 0.03, b - 0.03, 0.0, SHELL_T, "M_Panel")
        ring_section(sh, a - 0.05, a + 0.05, -0.03, SHELL_T - 0.05, "M_Joint", "M_Panel")   # costura (fundo)
        mid = (a + b) / 2
        ring_section(sh, mid - 0.02, mid + 0.02, 0.012, 0.03, "M_Joint", "M_Joint")         # costura do meio
    ring_section(sh, Y_FRAME - 0.05, Y_FRAME + 0.05, -0.03, SHELL_T - 0.05, "M_Joint", "M_Panel")
    for s in (-1, 1):
        y0, y1 = sorted((s * Y_FRAME, s * Y_END))
        ring_section(sh, y0, y1, 0.14, 0.42, "M_Panel")
        yb = s * (Y_FRAME + 0.12)
        ring_section(sh, yb - 0.07, yb + 0.07, 0.17, 0.1, "M_Trim", "M_Trim")              # filete amarelo
        ye = s * (Y_END - 0.03)
        ring_section(sh, ye - 0.03, ye + 0.03, 0.155, 0.06, "M_Joint", "M_Joint")         # borda escura
    # costuras longitudinais (vértices e meio das facetas)
    for i, (x, z, dx, dz) in enumerate(facet_points(0.0, (0.0, 0.5))):
        if z < BASE_Z + 0.1 or (i % 2 == 1 and i // 2 not in (3, 4, 5)):
            continue
        bar(sh, (x, -Y_FRAME + 0.05, z), (x, Y_FRAME - 0.05, z), 0.022, "M_Joint", n=6)
    # cintas laranja com suportes e parafusos
    for y in STRAPS:
        ring_section(sh, y - 0.2, y + 0.2, 0.08, 0.14, "M_Trim", "M_Trim")
        ring_section(sh, y - 0.04, y + 0.04, 0.095, 0.03, "M_Joint", "M_Joint")
        for x, z, dx, dz in facet_points(0.08, (0.25, 0.75)):
            if z < BASE_Z + 0.2:
                continue
            nrm = Vector((dz, 0, -dx)).normalized()
            for yy in (y - 0.13, y + 0.13):
                bolt(bolts, Vector((x, yy, z)), nrm, r=0.03, h=0.02)
        for s in (-1, 1):
            blk(sh, s * 4.2, s * 4.48, y - 0.28, y + 0.28, 0.3, 1.05, "M_Trim")
            blk(sh, s * 4.46, s * 4.5, y - 0.18, y + 0.18, 0.4, 0.95, "M_Joint")
        zt = profile_z(0.0, 0.08)
        blk(sh, -0.1, 0.1, y - 0.12, y + 0.12, zt, zt + 0.035, "M_Glass")                   # luz ciano no topo
    # saia da base: faixa escura + segmentos amarelos
    for s in (-1, 1):
        blk(sh, s * 4.22, s * 4.31, -Y_END, Y_END, BASE_Z - 0.05, BASE_Z + 0.14, "M_Joint")
        for k in range(8):
            y0 = -Y_FRAME + k * 1.25 + 0.08
            blk(sh, s * 4.25, s * 4.32, y0, y0 + 1.05, BASE_Z + 0.02, BASE_Z + 0.12, "M_Trim")
    blk(sh, -4.2, 4.2, -Y_END + 0.05, Y_END - 0.05, BASE_Z - 0.2, BASE_Z, "M_Joint")      # chapa de baixo
    # luzes ciano e grelhas nas laterais
    for s in (-1, 1):
        for y in (-3.9, -1.4, 1.4, 3.9):
            blk(sh, s * 4.25, s * 4.29, y - 0.35, y + 0.35, 1.72, 1.78, "M_Glass")
        for y in (-4.1, 4.1):
            blk(sh, s * 4.25, s * 4.31, y - 0.3, y + 0.3, 0.9, 1.35, "M_Joint")
            for i in range(5):
                blk(sh, s * 4.3, s * 4.34, y - 0.26, y + 0.26, 0.96 + i * 0.08, 0.99 + i * 0.08, "M_Metal")
    # telhado: dutos de ventilação e antena
    for y, x in ((-3.9, -0.5), (1.4, 0.5)):
        zt = profile_z(x)
        blk(sh, x - 0.35, x + 0.35, y - 0.45, y + 0.45, zt - 0.05, zt + 0.28, "M_Metal")
        for i in range(4):
            blk(sh, x - 0.36, x + 0.36, y - 0.42 + i * 0.25, y - 0.32 + i * 0.25, zt + 0.28, zt + 0.31, "M_Joint")
    zt = profile_z(1.6)
    p = Vector((1.6, -1.4, zt))
    prism(sh, frame(p - Vector((0, 0, 0.05)), UP), circle(0.14, 8), 0, 0.2, "M_Trim")
    prism(sh, frame(p + Vector((0, 0, 0.15)), UP), circle(0.035, 8), 0, 1.3, "M_Metal")
    prism(sh, frame(p + Vector((0, 0, 1.45)), UP), circle(0.05, 8), 0, 0.08, "M_Glass")


def door_poly(w, top, ch, bottom=FLOOR_Z):
    h = w / 2
    return [(-h, bottom), (h, bottom), (h, top - ch), (h - ch, top), (-h + ch, top), (-h, top - ch)]


def build_walls(p):
    """Paredes das pontas (com os vãos), portal da porta de veículos, colar do Socket_A."""
    wall_poly = offset(OUT, -SHELL_T - 0.04)
    front = MB()
    prism(front, face_frame(Y_END - 0.12, -1), wall_poly, 0, Y_END - 0.12 - Y_WALL, "M_Panel")
    fo = front.build("FrontWall", merge=False)
    cut = MB()
    prism(cut, face_frame(Y_END + 0.3, -1), door_poly(DOOR_W, DOOR_TOP, DOOR_CH), 0, 1.0, "M_Joint")
    boolean(fo, cut)
    rear = MB()
    prism(rear, face_frame(-Y_WALL, -1), wall_poly, 0, Y_END - 0.12 - Y_WALL, "M_Panel")
    ro = rear.build("RearWall", merge=False)
    cut = MB()
    prism(cut, face_frame(-Y_WALL + 0.3, -1), [(HATCH_X + q[0], PORT_Z + q[1]) for q in circle(PORT_DOOR_D / 2, 32)],
          0, 1.0, "M_Joint")
    boolean(ro, cut)
    p.extra_shell += [fo, ro]

    sh, bolts = p.sh, p.bolts
    # portal da porta (moldura escura com zebrado, luzes ciano)
    yf = Y_END - 0.12
    inner = door_poly(DOOR_W, DOOR_TOP, DOOR_CH)
    outer = offset(inner, 0.55, d_bottom=0.25)
    prism(sh, face_frame(yf, 1), [(-x, z) for x, z in outer], 0, 0.3, "M_Joint", inner=[(-x, z) for x, z in inner])
    hw = DOOR_W / 2
    for s in (-1, 1):
        hazard(sh, s * (hw + 0.05), s * (hw + 0.45), FLOOR_Z + 0.05, DOOR_TOP - DOOR_CH - 0.05, yf + 0.3, 1)
        blk(sh, s * (hw + 0.62), s * (hw + 0.7), yf + 0.0, yf + 0.06, FLOOR_Z + 0.4, FLOOR_Z + 2.6, "M_Glass")
        for z in (FLOOR_Z + 0.3, FLOOR_Z + 1.6, DOOR_TOP - DOOR_CH - 0.3):
            bolt(bolts, Vector((s * (hw + 0.5), yf + 0.3, z)), Vector((0, 1, 0)), r=0.03, h=0.02)
        # zebrado por dentro, atrás das folhas
        hazard(p.inner, s * (hw + 0.05), s * (hw + 0.4), FLOOR_Z + 0.05, DOOR_TOP - DOOR_CH - 0.1, Y_WALL, -1)
    blk(sh, -0.9, 0.9, yf + 0.3, yf + 0.34, DOOR_TOP + 0.2, DOOR_TOP + 0.28, "M_Glass")
    blk(sh, -1.0, 1.0, yf + 0.28, yf + 0.32, DOOR_TOP + 0.16, DOOR_TOP + 0.32, "M_Trim")
    # colar + flange + tampa no fundo (mesmo desenho das portas do domo)
    ro_ = PORT_OD / 2
    fr = frame(Vector((HATCH_X, -(Y_END - 0.12), PORT_Z)), Vector((0, -1, 0)))
    face = 0.6
    prism(sh, fr, circle(ro_, 48), -0.1, face - 0.12, "M_Panel", inner=circle(ro_ - 0.14, 48))
    prism(sh, fr, circle(ro_ + 0.13, 48), face - 0.12, face, "M_Trim", inner=circle(ro_ - 0.16, 48))
    prism(sh, fr, circle(ro_ + 0.06, 48), face - 0.42, face - 0.26, "M_Trim", inner=circle(ro_ - 0.02, 48))
    prism(sh, fr, circle(ro_ - 0.14, 48), face - 0.05, face - 0.01, "M_Joint", inner=circle(ro_ - 0.24, 48))
    for q in circle(ro_ + 0.065, 16, math.pi / 16):
        bolt(bolts, fr @ Vector((q[0], q[1], face)), fr.col[2].xyz, r=0.025, h=0.018)
    box(sh, fr @ T((0, ro_ + 0.02, 0)), 0.12, 0.05, 0.05, 0.4, "M_Glass")
    p.extra.append(hatch(fr, face, "Hatch_A", ro_))
    p.sockets.append(("Socket_A", frame(fr @ Vector((0, 0, face)), fr.col[2].xyz)))
    # piso dentro do colar (no nível do corredor, 0,90 m)
    blk(p.inner, HATCH_X - 0.6, HATCH_X + 0.6, -(Y_END - 0.12) - face + 0.02, -Y_WALL, PORT_Z - 0.99, PORT_Z - 0.95, "M_Metal")
    # moldura da porta por dentro
    prism(p.inner, frame(Vector((HATCH_X, -Y_WALL, PORT_Z)), Vector((0, 1, 0))), circle(1.12, 32), 0, 0.06, "M_Trim",
          inner=circle(PORT_DOOR_D / 2, 32))
    for q in circle(1.04, 12, math.pi / 12):
        bolt(p.bolts, Vector((HATCH_X + q[0], -Y_WALL + 0.06, PORT_Z + q[1])), Vector((0, 1, 0)), r=0.02, h=0.015)


def build_door(p):
    """Duas folhas deslizantes (por dentro da parede da frente), cada uma objeto próprio."""
    yc = Y_WALL - 0.12
    hw = DOOR_W / 2
    door = root_empty("VehicleDoor")
    door.location = (0, yc, FLOOR_Z)
    leaves = []
    for name, s in (("VehicleDoor_L", 1), ("VehicleDoor_R", -1)):
        mb = MB()
        ov = 0.08                                    # folga de sobreposição com o batente
        pts = [(0, FLOOR_Z), (s * (hw + ov), FLOOR_Z), (s * (hw + ov), DOOR_TOP - DOOR_CH + ov),
               (s * (hw - DOOR_CH), DOOR_TOP + ov), (0, DOOR_TOP + ov)]
        if s < 0:
            pts = pts[::-1]
        prism(mb, face_frame(yc - 0.06, 1), [(-x, z) for x, z in pts], 0, 0.12, "M_Panel")
        # painéis, faixas laranja em chevron, visor de luz, puxador
        xm = s * hw / 2
        for z in (FLOOR_Z + 1.1, FLOOR_Z + 2.3):
            blk(mb, 0.02 * s, s * (hw - 0.05), yc + 0.06, yc + 0.075, z - 0.02, z + 0.02, "M_Joint")
        blk(mb, s * 0.02, s * 0.06, yc + 0.06, yc + 0.08, FLOOR_Z, DOOR_TOP, "M_Joint")
        for i, z in enumerate((FLOOR_Z + 1.55, FLOOR_Z + 1.85)):
            a = Vector((s * 0.25, yc + 0.08, z))
            b = Vector((s * (hw - 0.3), yc + 0.08, z + 0.35))
            prism(mb, frame(a, b - a, Vector((0, 1, 0))), [(-0.05, -0.01), (0.05, -0.01), (0.05, 0.015), (-0.05, 0.015)],
                  0, (b - a).length, "M_Trim")
        blk(mb, xm - 0.3, xm + 0.3, yc + 0.06, yc + 0.085, DOOR_TOP - 0.45, DOOR_TOP - 0.38, "M_Glass")
        blk(mb, s * 0.15, s * 0.22, yc + 0.06, yc + 0.11, FLOOR_Z + 1.0, FLOOR_Z + 1.6, "M_Metal")
        blk(mb, 0.0, s * (hw + ov), yc + 0.06, yc + 0.07, FLOOR_Z, FLOOR_Z + 0.15, "M_Trim")
        # lado de dentro: nervuras
        for z in (FLOOR_Z + 0.8, FLOOR_Z + 2.0, FLOOR_Z + 3.0):
            blk(mb, 0.05 * s, s * (hw - 0.05), yc - 0.06, yc - 0.075, z - 0.04, z + 0.04, "M_Joint")
        pivot = Vector((s * hw / 2, yc, FLOOR_Z))
        ob = as_part(mb, name, pivot)
        ob.parent = door
        ob.location = pivot - Vector(door.location)
        leaves.append(ob)
    # trilhos das folhas (em cima e embaixo, fixos)
    for z in (FLOOR_Z - 0.02, DOOR_TOP + 0.12):
        blk(p.inner, -hw - DOOR_SLIDE - 0.1, hw + DOOR_SLIDE + 0.1, yc - 0.1, yc + 0.1, z, z + 0.06, "M_Metal")
    p.door = (door, leaves)


# ---------------------------------------------------------------- interior
def build_interior(inner, glass, bolts):
    xi = 4.25 - SHELL_T
    # piso: chapa metálica com emendas; vagas, trilhos, garras, luzes-guia
    blk(inner, -xi - 0.02, xi + 0.02, -Y_WALL, Y_WALL, FLOOR_Z - 0.15, FLOOR_Z, "M_Metal")
    for y in [-Y_WALL + 1.0 + i * 1.4 for i in range(8)]:
        blk(inner, -xi, xi, y - 0.015, y + 0.015, FLOOR_Z, FLOOR_Z + 0.004, "M_Joint")
    for x in (-3.4, 3.4):
        blk(inner, x - 0.015, x + 0.015, -Y_WALL, Y_WALL, FLOOR_Z, FLOOR_Z + 0.004, "M_Joint")
    for s in (-1, 1):
        cx = s * BAY_X
        x0, x1 = cx - BAY_W / 2, cx + BAY_W / 2
        lw = 0.08
        blk(inner, x0, x0 + lw, BAY_Y0, BAY_Y1, FLOOR_Z, FLOOR_Z + 0.008, "M_Trim")
        blk(inner, x1 - lw, x1, BAY_Y0, BAY_Y1, FLOOR_Z, FLOOR_Z + 0.008, "M_Trim")
        blk(inner, x0, x1, BAY_Y0, BAY_Y0 + lw, FLOOR_Z, FLOOR_Z + 0.008, "M_Trim")
        for rx in RAIL_X:
            x = s * rx
            blk(inner, x - 0.16, x + 0.16, BAY_Y0 + 0.4, BAY_Y1 - 0.5, FLOOR_Z, FLOOR_Z + 0.02, "M_Joint")
            for dx in (-0.1, 0.1):
                blk(inner, x + dx - 0.025, x + dx + 0.025, BAY_Y0 + 0.4, BAY_Y1 - 0.5, FLOOR_Z, FLOOR_Z + 0.06, "M_Metal")
            for y in (-1.0, 0.9, 2.8):          # garras de alinhamento
                blk(inner, x - 0.22, x + 0.22, y - 0.12, y + 0.12, FLOOR_Z + 0.02, FLOOR_Z + 0.1, "M_Trim")
                blk(inner, x - 0.24, x + 0.24, y - 0.04, y + 0.04, FLOOR_Z + 0.1, FLOOR_Z + 0.16, "M_Joint")
    for i in range(9):                          # linha central de luzes ciano (vagas juntas = vaga grande)
        y = BAY_Y0 + 0.3 + i * 0.85
        blk(inner, -0.04, 0.04, y - 0.18, y + 0.18, FLOOR_Z, FLOOR_Z + 0.012, "M_Glass")
    for s in (-1, 1):                           # grelhas de drenagem da poeira perto da porta
        blk(inner, s * 0.3, s * 3.2, Y_WALL - 0.75, Y_WALL - 0.35, FLOOR_Z, FLOOR_Z + 0.01, "M_Joint")
        for i in range(10):
            x = s * (0.4 + i * 0.28)
            blk(inner, x - 0.02, x + 0.02, Y_WALL - 0.72, Y_WALL - 0.38, FLOOR_Z + 0.01, FLOOR_Z + 0.02, "M_Metal")
    # costelas por dentro (escuras com arco laranja), nas cintas
    for y in STRAPS:
        ring_section(inner, y - 0.16, y + 0.16, -SHELL_T + 0.01, 0.14, "M_Joint", "M_Joint", "M_Joint")
        ring_section(inner, y - 0.08, y + 0.08, -SHELL_T - 0.12, 0.04, "M_Trim", "M_Trim", "M_Trim")
    # dutos de ar no teto e jatos (2 barras transversais, uma caixa de bicos por vaga)
    for s in (-1, 1):
        x = s * 2.35
        z = profile_z(x, -SHELL_T) - 0.3
        bar(inner, (x, -Y_WALL, z), (x, Y_WALL - 0.3, z), 0.2, "M_Metal", n=12)
        x2 = s * 3.25
        z2 = profile_z(x2, -SHELL_T) - 0.22
        bar(inner, (x2, -Y_WALL, z2), (x2, Y_WALL - 0.3, z2), 0.1, "M_Metal", n=10)
        for y in (-4.8, -2.3, 0.4, 2.3, 4.6):
            ring_y = Vector((x, y, z))
            K.ring(inner, frame(ring_y, Vector((0, 1, 0))), 0.19, 0.23, -0.06, 0.06, "M_Joint", segs=12)
        for y in (-4.0, -1.6, 1.2, 3.6):
            blk(inner, x - 0.15, x + 0.15, y - 0.05, y + 0.05, z, z + 0.4, "M_Joint")
    for yj in JET_Y:
        zj = 4.2
        bar(inner, (-2.9, yj, zj), (2.9, yj, zj), 0.09, "M_Metal", n=8)
        for x in (-2.9, 2.9):
            blk(inner, x - 0.06, x + 0.06, yj - 0.06, yj + 0.06, zj, profile_z(x, -SHELL_T) + 0.05, "M_Joint")
        for s in (-1, 1):
            cx = s * BAY_X
            blk(inner, cx - 0.55, cx + 0.55, yj - 0.35, yj + 0.35, zj - 0.22, zj - 0.06, "M_Panel")
            blk(inner, cx - 0.57, cx + 0.57, yj - 0.37, yj + 0.37, zj - 0.25, zj - 0.21, "M_Trim")
            for i in range(3):
                for j in range(2):
                    q = Vector((cx - 0.34 + i * 0.34, yj - 0.15 + j * 0.3, zj - 0.25))
                    prism(inner, frame(q, Vector((0, 0, -1))), circle(0.06, 8), 0, 0.08, "M_Joint")
                    prism(inner, frame(q - Vector((0, 0, 0.08)), Vector((0, 0, -1))), circle(0.035, 8), 0, 0.05, "M_Metal")
    # luzes do teto
    for y in (-4.1, -2.0, 0.9, 3.8):
        for s in (-1, 1):
            x = s * 0.7
            z = profile_z(x, -SHELL_T)
            blk(inner, x - 0.18, x + 0.18, y - 0.6, y + 0.6, z - 0.07, z, "M_Joint")
            blk(inner, x - 0.13, x + 0.13, y - 0.55, y + 0.55, z - 0.08, z - 0.06, "M_Light")
    # paredes laterais: canos baixos, luzes ciano, grelhas
    for s in (-1, 1):
        for z, r in ((1.1, 0.06), (1.26, 0.045)):
            bar(inner, (s * (xi - 0.1), -Y_WALL, z), (s * (xi - 0.1), Y_WALL - 0.4, z), r, "M_Metal", n=8)
        for y in (-4.4, -1.6, 1.6, 4.2):
            blk(inner, s * xi, s * (xi - 0.05), y - 0.05, y + 0.05, 0.95, 1.4, "M_Joint")
        for y in (-1.6, 1.6, 4.0):
            blk(inner, s * xi, s * (xi - 0.03), y - 0.04, y + 0.04, 1.8, 2.5, "M_Glass")
        for y in (-0.7, 2.4):
            blk(inner, s * xi, s * (xi - 0.04), y - 0.35, y + 0.35, 1.55, 1.95, "M_Joint")
            for i in range(5):
                blk(inner, s * (xi - 0.03), s * (xi - 0.06), y - 0.32, y + 0.32, 1.59 + i * 0.075, 1.61 + i * 0.075, "M_Metal")
        blk(inner, s * xi, s * (xi - 0.12), ARM_Y - 0.9, ARM_Y - 0.5, 1.5, 2.1, "M_Panel")      # caixa do carregador
        blk(inner, s * (xi - 0.12), s * (xi - 0.13), ARM_Y - 0.85, ARM_Y - 0.55, 1.85, 2.0, "M_Glass")
    # fundo: patamar da porta de pedestre, painel, canos
    blk(inner, HATCH_X - 1.0, HATCH_X + 1.0, -Y_WALL, -Y_WALL + 0.9, FLOOR_Z, PORT_Z - 0.95, "M_Metal")
    blk(inner, HATCH_X - 1.0, HATCH_X + 1.0, -Y_WALL + 0.86, -Y_WALL + 0.9, FLOOR_Z, PORT_Z - 0.94, "M_Trim")
    blk(inner, HATCH_X + 1.25, HATCH_X + 1.7, -Y_WALL, -Y_WALL + 0.08, 1.4, 2.0, "M_Joint")
    blk(inner, HATCH_X + 1.3, HATCH_X + 1.65, -Y_WALL + 0.08, -Y_WALL + 0.09, 1.55, 1.9, "M_Glass")
    for z in (3.2, 3.35):
        bar(inner, (-xi, -Y_WALL + 0.12, z), (xi, -Y_WALL + 0.12, z), 0.05, "M_Metal", n=8)
    # cabine de controle (canto fundo/esquerdo), visitável
    bx0, bx1, by0, by1, bz = BOOTH
    t = 0.1
    wy0, wy1, wz0, wz1 = -3.75, -2.05, 1.75, 2.6     # janela da frente (x)
    blk(inner, bx0, bx1, by1 - t, by1, FLOOR_Z, wz0, "M_Panel")
    blk(inner, bx0, bx1, by1 - t, by1, wz1, bz, "M_Panel")
    blk(inner, bx0, wy0, by1 - t, by1, wz0, wz1, "M_Panel")
    blk(inner, wy1, bx1, by1 - t, by1, wz0, wz1, "M_Panel")
    dy0, dy1 = -4.95, -4.05                          # porta (lado +X)
    sy0, sy1 = -3.95, -3.35                          # janelinha lateral
    blk(inner, bx1 - t, bx1, by0, dy0, FLOOR_Z, bz, "M_Panel")
    blk(inner, bx1 - t, bx1, dy1, by1, FLOOR_Z, wz0, "M_Panel")
    blk(inner, bx1 - t, bx1, dy1, by1, wz1, bz, "M_Panel")
    blk(inner, bx1 - t, bx1, dy1, sy0, wz0, wz1, "M_Panel")
    blk(inner, bx1 - t, bx1, sy1, by1, wz0, wz1, "M_Panel")
    blk(inner, bx1 - t, bx1, dy0, dy1, FLOOR_Z + 2.05, bz, "M_Panel")
    blk(inner, bx0, bx1, by0, by1, bz, bz + 0.1, "M_Panel")
    blk(inner, bx0 - 0.02, bx1 + 0.02, by0, by1 + 0.02, bz + 0.1, bz + 0.16, "M_Trim")
    # molduras escuras das aberturas e luzes
    for (a0, a1) in ((wy0, wy1),):
        blk(inner, a0 - 0.06, a1 + 0.06, by1, by1 + 0.04, wz0 - 0.06, wz0, "M_Joint")
        blk(inner, a0 - 0.06, a1 + 0.06, by1, by1 + 0.04, wz1, wz1 + 0.06, "M_Joint")
        for a in (a0 - 0.06, a1):
            blk(inner, a, a + 0.06, by1, by1 + 0.04, wz0, wz1, "M_Joint")
    for a in (dy0 - 0.06, dy1):
        blk(inner, bx1, bx1 + 0.04, a, a + 0.06, FLOOR_Z, FLOOR_Z + 2.05, "M_Trim")
    blk(inner, bx1, bx1 + 0.04, dy0 - 0.06, dy1 + 0.06, FLOOR_Z + 2.05, FLOOR_Z + 2.11, "M_Trim")
    blk(inner, bx1, bx1 + 0.03, dy1 + 0.1, dy1 + 0.25, FLOOR_Z + 1.2, FLOOR_Z + 1.45, "M_Glass")
    blk(inner, bx0 + 0.3, bx1 - 0.3, by1 + 0.0, by1 + 0.03, bz - 0.12, bz - 0.06, "M_Glass")
    # vidros (objeto Glass)
    blk(glass, wy0, wy1, by1 - 0.06, by1 - 0.04, wz0, wz1, "M_Glass")
    blk(glass, bx1 - 0.06, bx1 - 0.04, sy0, sy1, wz0, wz1, "M_Glass")
    # console com telas, cadeira, luz
    blk(inner, bx0 + 0.15, bx1 - 0.25, by1 - 0.75, by1 - 0.12, FLOOR_Z, FLOOR_Z + 0.85, "M_Joint")
    blk(inner, bx0 + 0.12, bx1 - 0.22, by1 - 0.78, by1 - 0.1, FLOOR_Z + 0.85, FLOOR_Z + 0.9, "M_Trim")
    for i in range(3):
        x = bx0 + 0.45 + i * 0.6
        a = Vector((x, by1 - 0.35, FLOOR_Z + 0.95))
        prism(inner, frame(a, Vector((0, -1, 0.5))), [(-0.25, 0), (0.25, 0), (0.25, 0.32), (-0.25, 0.32)], 0, 0.04, "M_Joint")
        prism(inner, frame(a, Vector((0, -1, 0.5))), [(-0.22, 0.03), (0.22, 0.03), (0.22, 0.29), (-0.22, 0.29)], 0.04, 0.05, "M_Glass")
    cx, cy = (bx0 + bx1) / 2, by1 - 1.3
    prism(inner, frame(Vector((cx, cy, FLOOR_Z)), UP), circle(0.18, 8), 0, 0.05, "M_Joint")
    prism(inner, frame(Vector((cx, cy, FLOOR_Z)), UP), circle(0.04, 8), 0, 0.45, "M_Metal")
    blk(inner, cx - 0.25, cx + 0.25, cy - 0.25, cy + 0.25, FLOOR_Z + 0.45, FLOOR_Z + 0.55, "M_Trim")
    blk(inner, cx - 0.25, cx + 0.25, cy - 0.3, cy - 0.22, FLOOR_Z + 0.55, FLOOR_Z + 1.15, "M_Trim")
    blk(inner, cx - 0.4, cx + 0.4, -4.6, -4.4, bz - 0.04, bz, "M_Light")
    # chão da cabine: tapete escuro
    blk(inner, bx0 + 0.05, bx1 - 0.1, by0 + 0.05, by1 - 0.1, FLOOR_Z, FLOOR_Z + 0.01, "M_Joint")


def build_bench(mb):
    """Bancada de mecânico (D39) no fundo, entre a cabine e o patamar da porta de pedestre: tampo com borda laranja,
    gaveteiro, painel de ferramentas, tela ciano na parede (vida dos veículos) e caixa de peças ao lado. Medidas reais
    em metros ÷ 1,6 (a garagem entra com scale 1,6). Objeto próprio `MechanicBench`: o Unity reconhece a mira nele."""
    S = 1 / SCALE_GAME
    y0 = -Y_WALL

    def b(lx0, lx1, d0, d1, h0, h1, mat):   # lx ao longo da parede (+X), d saindo da parede, h acima do piso
        blk(mb, BENCH_X + lx0 * S, BENCH_X + lx1 * S, y0 + d0 * S, y0 + d1 * S, FLOOR_Z + h0 * S, FLOOR_Z + h1 * S, mat)

    def rod(p0, p1, r, mat, n=8):
        P = lambda p: (BENCH_X + p[0] * S, y0 + p[1] * S, FLOOR_Z + p[2] * S)
        bar(mb, P(p0), P(p1), r * S, mat, n=n, caps=True)

    W, D, TOP = 1.0, 0.75, 0.92                     # meia largura, fundo, altura do tampo (m reais)
    # estrutura: pés, travessas, prateleira de baixo
    for lx in (-W + 0.05, W - 0.05):
        for d in (0.08, D - 0.06):
            b(lx - 0.03, lx + 0.03, d - 0.03, d + 0.03, 0.0, TOP - 0.05, "M_Joint")
            b(lx - 0.05, lx + 0.05, d - 0.05, d + 0.05, 0.0, 0.03, "M_Metal")
    b(-W + 0.05, W - 0.05, 0.08, D - 0.06, 0.16, 0.2, "M_Metal")
    # gaveteiro (lado direito) com puxadores laranja
    b(0.15, W - 0.08, 0.1, D - 0.05, 0.2, TOP - 0.05, "M_Joint")
    for h in (0.33, 0.52, 0.71):
        b(0.18, W - 0.11, D - 0.05, D - 0.04, h - 0.075, h + 0.075, "M_Panel")
        b(0.42, 0.62, D - 0.04, D - 0.01, h + 0.02, h + 0.04, "M_Trim")
    # tampo com borda
    b(-W, W, 0.0, D, TOP - 0.05, TOP, "M_Panel")
    b(-W, W, D, D + 0.02, TOP - 0.06, TOP + 0.01, "M_Trim")
    # torno de bancada (canto esquerdo) e caixa de ferramentas laranja (direita)
    b(-W + 0.12, -W + 0.32, D - 0.25, D - 0.05, TOP, TOP + 0.06, "M_Joint")
    b(-W + 0.14, -W + 0.30, D - 0.12, D - 0.02, TOP + 0.06, TOP + 0.16, "M_Metal")
    rod((-W + 0.22, D + 0.02, TOP + 0.1), (-W + 0.22, D + 0.12, TOP + 0.1), 0.012, "M_Metal")
    b(0.35, 0.8, 0.12, 0.4, TOP, TOP + 0.18, "M_Trim")
    b(0.33, 0.82, 0.1, 0.42, TOP + 0.18, TOP + 0.21, "M_Joint")
    rod((0.48, 0.26, TOP + 0.24), (0.67, 0.26, TOP + 0.24), 0.012, "M_Metal")
    # peças soltas em cima: chave, engrenagem, cubo de roda
    rod((-0.35, 0.45, TOP + 0.01), (0.0, 0.55, TOP + 0.01), 0.012, "M_Metal")
    prism(mb, frame(Vector((BENCH_X - 0.45 * S, y0 + 0.3 * S, FLOOR_Z + TOP * S)), UP),
          [(r * S * math.cos(math.pi * i / 8), r * S * math.sin(math.pi * i / 8)) for i, r in
           zip(range(16), [0.1, 0.075] * 8)], 0, 0.03 * S, "M_Metal")
    prism(mb, frame(Vector((BENCH_X + 0.05 * S, y0 + 0.25 * S, FLOOR_Z + TOP * S)), UP), circle(0.13 * S, 12), 0, 0.07 * S,
          "M_Joint", inner=circle(0.05 * S, 12))
    # parede: painel de ferramentas (direita) e tela ciano com moldura (esquerda), luz em cima
    b(0.0, W, 0.0, 0.03, 1.05, 1.85, "M_Joint")
    for lx, h0, h1 in ((0.12, 1.25, 1.65), (0.22, 1.3, 1.62), (0.32, 1.35, 1.6)):   # chaves penduradas
        rod((lx, 0.05, h0), (lx, 0.05, h1), 0.012, "M_Metal")
        b(lx - 0.03, lx + 0.03, 0.03, 0.06, h1 - 0.02, h1 + 0.03, "M_Metal")
    b(0.48, 0.52, 0.03, 0.06, 1.2, 1.6, "M_Trim")                                     # martelo
    b(0.43, 0.57, 0.03, 0.08, 1.6, 1.67, "M_Metal")
    for lx in (0.68, 0.76, 0.84):                                                     # chaves de fenda
        b(lx - 0.015, lx + 0.015, 0.03, 0.06, 1.35, 1.5, "M_Trim")
        rod((lx, 0.045, 1.2), (lx, 0.045, 1.35), 0.006, "M_Metal", n=6)
    b(-0.95, -0.05, 0.0, 0.05, 1.08, 1.72, "M_Joint")
    b(-0.91, -0.09, 0.05, 0.06, 1.12, 1.68, "M_Glass")
    for i, w in enumerate((0.55, 0.35, 0.15)):            # barras de vida na tela (alinhadas à esquerda de quem olha)
        h = 1.55 - i * 0.12
        b(-0.16 - w, -0.16, 0.06, 0.065, h, h + 0.04, "M_Trim")
    b(-W, W, 0.0, 0.22, 1.95, 2.0, "M_Joint")                                         # marquise com luz
    b(-W + 0.05, W - 0.05, 0.03, 0.19, 1.94, 1.95, "M_Light")
    # caixa de peças ao lado (aberta, com peças dentro)
    cx0, cx1 = W + 0.12, W + 0.75
    b(cx0, cx1, 0.05, 0.6, 0.0, 0.04, "M_Joint")
    for (a0, a1, d0, d1) in ((cx0, cx1, 0.05, 0.09), (cx0, cx1, 0.56, 0.6), (cx0, cx0 + 0.04, 0.05, 0.6), (cx1 - 0.04, cx1, 0.05, 0.6)):
        b(a0, a1, d0, d1, 0.04, 0.55, "M_Panel")
    for h in (0.12, 0.45):
        b(cx0 - 0.01, cx1 + 0.01, 0.04, 0.61, h, h + 0.04, "M_Trim")
    for (lx, d, h) in ((cx0 + 0.15, 0.22, 0.5), (cx0 + 0.4, 0.4, 0.48), (cx0 + 0.3, 0.2, 0.52)):
        b(lx - 0.08, lx + 0.08, d - 0.06, d + 0.06, h, h + 0.08, "M_Metal")
    rod((cx0 + 0.1, 0.45, 0.5), (cx1 - 0.08, 0.3, 0.62), 0.025, "M_Joint")


def build_arm(name, s):
    """Braço de recarga na parede lateral (s = +1 lado +X). Pivô no suporte; devolve (objeto, matriz do plugue)."""
    mb = MB()
    xw = s * (4.25 - SHELL_T)
    y = ARM_Y
    mount = Vector((xw, y, ARM_Z))
    blk(mb, xw, xw - s * 0.08, y - 0.3, y + 0.3, ARM_Z - 0.35, ARM_Z + 0.35, "M_Joint")
    blk(mb, xw - s * 0.08, xw - s * 0.1, y - 0.2, y + 0.2, ARM_Z + 0.15, ARM_Z + 0.25, "M_Trim")
    sh0 = Vector((xw - s * 0.08, y, ARM_Z))
    sh1 = Vector((xw - s * 0.3, y, ARM_Z))
    bar(mb, sh0, sh1, 0.15, "M_Joint", n=12, caps=True)
    bar(mb, sh1 + Vector((0, -0.18, 0)), sh1 + Vector((0, 0.18, 0)), 0.17, "M_Trim", n=12, caps=True)
    elbow = Vector((xw - s * 1.0, y, ARM_Z - 0.45))
    bar(mb, sh1, elbow, 0.1, "M_Trim", n=10, caps=True)
    bar(mb, sh1 + Vector((0, 0.12, 0.05)), elbow + Vector((0, 0.12, 0.05)), 0.03, "M_Joint", n=6, caps=True)  # pistão
    bar(mb, elbow + Vector((0, -0.14, 0)), elbow + Vector((0, 0.14, 0)), 0.12, "M_Joint", n=10, caps=True)
    wrist = Vector((xw - s * 1.45, y, ARM_Z - 1.05))
    bar(mb, elbow, wrist, 0.075, "M_Trim", n=10, caps=True)
    bar(mb, wrist + Vector((0, -0.1, 0)), wrist + Vector((0, 0.1, 0)), 0.09, "M_Joint", n=10, caps=True)
    tip = wrist + Vector((-s * 0.3, 0, -0.05))
    bar(mb, wrist, tip, 0.085, "M_Joint", n=10, caps=True)
    K.ring(mb, frame(tip - Vector((-s * 0.08, 0, 0)), Vector((-s, 0, 0))), 0.085, 0.1, 0.0, 0.05, "M_Glass", segs=10)
    bar(mb, tip, tip + Vector((-s * 0.06, 0, 0)), 0.05, "M_Metal", n=8, caps=True)
    # cabo
    pts = [sh0 + Vector((0, -0.22, -0.2)), sh1 + Vector((0, -0.24, -0.35)), elbow + Vector((0, -0.2, -0.3)),
           wrist + Vector((s * 0.05, -0.15, -0.15)), wrist + Vector((-s * 0.1, -0.1, -0.08))]
    for a, b in zip(pts, pts[1:]):
        bar(mb, a, b, 0.03, "M_Joint", n=6)
    ob = as_part(mb, name, mount)
    plug = frame(tip + Vector((-s * 0.06, 0, 0)), Vector((-s, 0, 0)))
    return ob, plug


def build_legs(legs):
    for s in (-1, 1):
        d = Vector((s, 0, 0))
        for y in LEG_Y:
            blk(legs, s * 3.9, s * 4.24, y - 0.18, y + 0.18, BASE_Z - 0.3, BASE_Z - 0.02, "M_Joint")
            blk(legs, s * 3.88, s * 4.26, y - 0.04, y + 0.04, BASE_Z - 0.28, BASE_Z - 0.0, "M_Trim")
            piston_leg(legs, Vector((s * 4.1, y, BASE_Z - 0.2)), Vector((s * 5.05, y, 0.22)), d)
        for y in (-3.0, 0.0, 3.0):               # pilares sob o piso
            x = s * 2.2
            blk(legs, x - 0.2, x + 0.2, y - 0.2, y + 0.2, 0.0, 0.06, "M_Metal")
            prism(legs, frame(Vector((x, y, 0.06)), UP), circle(0.09, 8), 0, BASE_Z - 0.26, "M_Joint")
            prism(legs, frame(Vector((x, y, 0.2)), UP), circle(0.1, 8), 0, 0.08, "M_Trim")
    # rampa da porta de veículos (do piso ao chão) com luzes-guia
    y0, y1 = Y_END - 0.2, Y_END + 0.18 + RAMP_L
    w = DOOR_W / 2 + 0.5
    fr = frame(Vector((-w, 0, 0)), Vector((1, 0, 0)))
    yt = Y_END + 0.18
    prism(legs, fr, [(y0, 0.0), (y1, 0.0), (yt, FLOOR_Z), (y0, FLOOR_Z)], 0, 2 * w, "M_Metal")
    slope = Vector((0, y1 - yt, -FLOOR_Z)).normalized()
    nrm = Vector((0, FLOOR_Z, y1 - yt)).normalized()
    L = (y1 - yt) / slope.y
    for i in range(1, 9):                        # degraus antiderrapantes
        p = Vector((0, yt, FLOOR_Z)) + slope * (L * i / 9.5)
        box(legs, frame(p, nrm, slope), 2 * w - 0.4, 0.06, 0, 0.02, "M_Joint")
    for s in (-1, 1):
        box(legs, frame(Vector((s * (w - 0.06), yt, FLOOR_Z)) + slope * L / 2, nrm, slope), 0.12, L, 0, 0.03, "M_Trim")
        for i in range(4):
            p = Vector((s * (w - 0.35), yt, FLOOR_Z)) + slope * (L * (i + 0.6) / 4.5)
            box(legs, frame(p, nrm, slope), 0.08, 0.25, 0, 0.025, "M_Glass")
        # luzes-guia no chão, além da rampa
        for i in range(3):
            y = y1 + 0.5 + i * 0.9
            blk(legs, s * (w - 0.39), s * (w - 0.31), y - 0.15, y + 0.15, 0.0, 0.03, "M_Glass")
            blk(legs, s * (w - 0.45), s * (w - 0.25), y - 0.2, y + 0.2, -0.02, 0.015, "M_Joint")


# ---------------------------------------------------------------- montagem
class Parts:
    def __init__(self):
        self.sh, self.inner, self.bolts, self.glass, self.legs = MB(), MB(), MB(), MB(), MB()
        self.bench = MB()
        self.extra_shell, self.extra, self.sockets = [], [], []
        self.door = None


def build():
    """Monta a garagem na cena atual (materiais do kit com M_Light). Devolve o empty raiz."""
    p = Parts()
    build_shell(p.sh, p.bolts)
    build_walls(p)
    build_door(p)
    build_interior(p.inner, p.glass, p.bolts)
    build_legs(p.legs)
    build_bench(p.bench)
    # tomada de energia (D40): caixa externa na parede +X, perto dos fundos, ~1,5 m do chão
    p.sockets.append(("Socket_Power", K.power_socket(p.sh, (4.25, -2.0, 1.5), (1, 0, 0))))
    shell = join([p.sh.build("Shell"), p.bolts.build("Bolts", merge=False)] + p.extra_shell, "Shell")
    objs = [shell, p.inner.build("Interior", merge=False), p.glass.build("Glass", merge=False),
            p.legs.build("Legs", merge=False), p.bench.build("MechanicBench", merge=False)] + p.extra
    root = root_empty("garagem")
    for o in objs:
        finish(o, 35, recalc=True)
        o.parent = root
    door, leaves = p.door
    door.parent = root
    for o in leaves:
        finish(o, 35, recalc=True)
    for name, s in (("ChargeArm_L", 1), ("ChargeArm_R", -1)):
        arm, plug = build_arm(name, s)
        finish(arm, 35, recalc=True)
        arm.parent = root
        empty("ChargePlug_" + name[-1], T(-arm.location) @ plug, arm)  # braço sem rotação, raiz = identidade
    for n, m in p.sockets:
        empty(n, m, root)
    empty("Socket_Floor", Matrix.Identity(4), root)
    for n, x in (("Bay_L", BAY_X), ("Bay_R", -BAY_X), ("Bay_Large", 0.0)):
        empty(n, T((x, BAY_Y, FLOOR_Z)), root)
    return root


# ---------------------------------------------------------------- renders de conferência
def add_vehicle(name, loc, rot_deg=0.0):
    path = os.path.join(VEH_DIR, name + ".blend")
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        dst.objects = list(src.objects)
    objs = [o for o in dst.objects if o is not None]
    for o in objs:
        bpy.context.scene.collection.objects.link(o)
    root = [o for o in objs if o.parent is None and o.type == "EMPTY"][0]
    root.matrix_world = T(loc) @ Matrix.Rotation(math.radians(rot_deg), 4, "Z") @ Matrix.Scale(1 / SCALE_GAME, 4)
    return objs


def add_piece(blend, sock, target, other=None):
    """Append de uma peça do kit (.blend da saída) encaixando o socket `sock` dela no `target` (matriz de mundo)."""
    with bpy.data.libraries.load(blend, link=False) as (src, dst):
        dst.objects = list(src.objects)
    objs = [o for o in dst.objects if o is not None]
    for o in objs:
        bpy.context.scene.collection.objects.link(o)
    root = [o for o in objs if o.parent is None and o.type == "EMPTY"][0]
    bpy.context.view_layer.update()
    rel = root.matrix_world.inverted() @ [o for o in objs if o.name.split(".")[0] == sock][0].matrix_world
    root.matrix_world = target @ Matrix.Rotation(math.pi, 4, "Y") @ rel.inverted()
    bpy.context.view_layer.update()
    for o in objs:   # escotilha da porta encaixada some (como no jogo)
        if o.name.split(".")[0] == "Hatch_" + sock[7:]:
            o.hide_render = True
    return objs, {o.name.split(".")[0]: o.matrix_world.copy() for o in objs if o.type == "EMPTY"}


def remove(objs):
    for o in objs:
        bpy.data.objects.remove(o, do_unlink=True)


def interior_lights():
    sc = bpy.context.scene
    obs = []
    for y in (-3.5, 0.0, 3.5):
        d = bpy.data.lights.new("_Area", "AREA")
        d.energy, d.size, d.color = 700, 2.5, (1, 0.93, 0.82)
        o = bpy.data.objects.new("_Area", d)
        o.location = (0, y, 4.3)
        sc.collection.objects.link(o)
        obs.append(o)
    return obs


def cut_view(objs, co, no):
    for ob in objs:
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, clear_outer=True)
        bm.to_mesh(ob.data)
        bm.free()


def renders(ver, final):
    os.makedirs(OUT_DIR, exist_ok=True)
    samples = 192 if final else 48
    sc = K.setup_render((1600, 900), samples)
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 90

    def shot(view):
        K.render(os.path.join(OUT_DIR, f"{ver}_{view}.jpg"))

    def mars():
        K.clear_scene_extras()
        K.world((0.42, 0.2, 0.09), (0.98, 0.58, 0.3), 0.9)
        K.plane("_ground", 600, K.mars_ground_mat())
        K.sun(4.0, (1, 0.85, 0.66), (55, 0, 140), angle=2)

    # (1) externa 3/4 ligada à base (corredor longo + domo) com o rover pressurizado chegando
    mars()
    bpy.data.objects["Hatch_A"].hide_render = True
    tube, ts = add_piece(os.path.join(SAIDA, "tubo_longo.blend"), "Socket_A", bpy.data.objects["Socket_A"].matrix_world)
    dome, _ = add_piece(os.path.join(SAIDA, "domo_pequeno.blend"), "Socket_N", ts["Socket_B"])
    veh = add_vehicle("rover_pressurizado", (0.6, 15.0, 0), 8)
    K.camera((0.0, 0.0, 2.0), 50, 16, 36, lens=35)
    shot("externa")
    K.camera((0.0, -6.0, 2.0), -35, 20, 34, lens=35)
    shot("externa_fundo")
    remove(veh + tube + dome)
    bpy.data.objects["Hatch_A"].hide_render = False
    # (2) interior com o rover pressurizado (vaga grande), olhando do fundo pra porta
    mars()
    lights = interior_lights()
    veh = add_vehicle("rover_pressurizado", (0, BAY_Y, FLOOR_Z))
    K.camera((-0.2, 3.0, 2.0), 95, 4, 8.0, lens=16)
    sc.camera.location = (0.9, -4.75, 2.35)
    sc.camera.rotation_euler = (Vector((-0.1, 3.0, 1.9)) - sc.camera.location).to_track_quat("-Z", "Y").to_euler()
    shot("interior_grande")
    remove(veh)
    # (3) interior com os 2 pequenos (rover aberto + rover minerador)
    veh = add_vehicle("rover_aberto", (BAY_X, BAY_Y, FLOOR_Z)) + add_vehicle("rover_minerador", (-BAY_X, BAY_Y, FLOOR_Z))
    shot("interior_pequenos")
    # (4) da porta pro fundo: cabine, porta de pedestre, braços
    sc.camera.location = (0.4, 4.9, 2.6)
    sc.camera.rotation_euler = (Vector((0.0, -4.0, 1.7)) - sc.camera.location).to_track_quat("-Z", "Y").to_euler()
    shot("interior_fundo")
    remove(veh + lights)
    # (5) corte em estúdio: tira o lado +X e o alto, porta aberta
    K.clear_scene_extras()
    K.studio(300)
    door = bpy.data.objects["VehicleDoor"]
    for leaf in door.children:
        leaf.location.x += DOOR_SLIDE * (1 if leaf.name.endswith("_L") else -1)
    cut_view([bpy.data.objects[n] for n in ("Shell", "Interior", "Glass")], Vector((2.0, 0, 3.4)), Vector((1, 0, 1.3)).normalized())
    veh = add_vehicle("rover_aberto", (-BAY_X, BAY_Y, FLOOR_Z))
    K.camera((0.0, 0.5, 1.6), 28, 38, 27, lens=40)
    shot("corte")
    remove(veh)


def renders_bench(ver, final):
    """Bancada de mecânico (D39): vista de dentro da garagem e vista de estúdio só da bancada."""
    os.makedirs(OUT_DIR, exist_ok=True)
    sc = K.setup_render((1600, 900), 160 if final else 32)
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 90
    K.clear_scene_extras()
    K.world((0.42, 0.2, 0.09), (0.98, 0.58, 0.3), 0.9)
    lights = interior_lights()
    focus = Vector((BENCH_X + 0.2, -Y_WALL + 0.3, FLOOR_Z + 0.75))
    for name, loc in (("interior", (1.6, -2.2, 2.0)), ("perto", (0.5, -3.7, 1.75))):
        K.camera(focus, 0, 0, 1, lens=24 if name == "interior" else 30)
        sc.camera.location = loc
        sc.camera.rotation_euler = (focus - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        K.render(os.path.join(OUT_DIR, f"bancada_{ver}_{name}.jpg"))
    remove(lights)
    K.clear_scene_extras()
    K.studio(300)
    bench = bpy.data.objects["MechanicBench"]
    for o in bpy.data.objects:
        if o.type == "MESH" and o is not bench and not o.name.startswith("_"):
            o.hide_render = True
    K.camera(focus, 70, 18, 3.4, lens=50)
    K.render(os.path.join(OUT_DIR, f"bancada_{ver}_estudio.jpg"))


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    reset_scene(light=True)
    root = build()
    tris, per = tri_report("garagem")
    root["triangles"] = tris
    for o in root.children_recursive:
        if o.type == "EMPTY":
            m = o.matrix_world
            print(f"   {o.name:14s} pos={tuple(round(v, 3) for v in m.translation)} "
                  f"+Z={tuple(round(v, 3) for v in m.col[2].xyz)} +Y={tuple(round(v, 3) for v in m.col[1].xyz)}")
    pts = [o.matrix_world @ Vector(c) for o in bpy.data.objects if o.type == "MESH" for c in o.bound_box]
    lo = [min(q[i] for q in pts) for i in range(3)]
    hi = [max(q[i] for q in pts) for i in range(3)]
    print(f"[garagem] caixa: {[round(v, 2) for v in lo]} .. {[round(v, 2) for v in hi]} "
          f"({TRI_BUDGET} de meta: {'OK' if tris <= TRI_BUDGET else 'ACIMA'})")
    export(os.path.join(SAIDA, "garagem.blend"), os.path.join(FBX_DIR, "garagem.fbx") if "--fbx" in args else None)
    if "--render" in args:
        renders(args[args.index("--render") + 1], "--final" in args)
    if "--render-bancada" in args:
        renders_bench(args[args.index("--render-bancada") + 1], "--final" in args)


if __name__ == "__main__":
    main()
