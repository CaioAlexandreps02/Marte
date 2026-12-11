"""Logística da D35/D36: kit de canos de fluido, tanque de fluido e conector do tubo de cápsulas.

Uso (da raiz do repo; blender = "C:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe"):
    blender -b --python ferramentas/blender/logistica.py                  # todas as peças, só .blend (+ conferência das portas)
    blender -b --python ferramentas/blender/logistica.py -- tanque_fluido # só algumas
    blender -b --python ferramentas/blender/render_logistica.py -- v1     # renders (GPU)
Versão final (FBX + máscara): preparar_texturas.py -- cano_reto cano_curva cano_t cano_valvula cano_suporte
    cano_parede tanque_fluido tubo_transporte_conector

Convenções de fabrica.py (metros, +Z pra cima, frente = −Y, origem no plano de apoio). Conceito: design/fabrica/fluidos-v1/.
- Canos: Ø 0,25 m (capa isolante bege), eixo a 1,0 m do apoio (= TUBE_Z, a altura das portas Pipe_* das máquinas).
  Faixas e setas de fluxo em M_FluidBand (branco): o Unity tinge pela rede — azul água, branco O₂, verde metano.
  Sockets nas pontas: Socket_A (−X, entrada da seta), Socket_B (+X ou +Y), Socket_C (T: −Y); +Z pra fora, +Y pra cima.
  cano_reto 4 m; cano_curva 90° (raio 0,6 m no eixo; A −X, B +Y); cano_t (A −X, B +X, C −Y a 0,5 m do centro);
  cano_valvula 1 m (Handwheel: volante, gira em Z local, pivô no eixo da haste); cano_suporte (Socket_Pipe no eixo,
  +Z ao longo do cano); cano_parede (placa de 1,0 × 1,5 m em X = 0, cano de −0,4 a +0,4).
- tanque_fluido: tanque vertical 1,5 × 1,5 m, 2,3 m; visor de nível na frente: FluidLevel (pivô na base da coluna,
  escalar em Z de 0 a 1; M_FluidBand); portas Pipe_In_1 (−X, anel azul) e Pipe_Out_1 (+X, laranja) a 1,0 m;
  StatusLight em cima.
- tubo_transporte_conector (tube_connector): junção do tubo de cápsulas, 1 entrada + 3 saídas. Socket_A (−X, anel azul),
  Socket_B (+X), Socket_C (−Y), Socket_D (+Y) (anéis laranja), a 0,5 m do centro, eixo a 1,0 m — batem com as "ports"
  do tube_connector em Data/buildings.json pela regra Blender (x, y, z) → Unity (−x, z, −y) (conferido em check_ports()).
"""
import json
import math
import os
import re
import sys

from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fabrica as FB  # noqa: E402
import kit_comum as K  # noqa: E402
from fabrica import F, Mach, bblk, blk, cham, cyl, sweep_tube  # noqa: E402
from kit_comum import MATS, MB, UP, bolt, box, circle, frame, lin, principled, prism, rect, ring, tri_report  # noqa: E402

SAIDA = os.path.join(K.SAIDA, "logistica")
T = Matrix.Translation
X, Y = Vector((1, 0, 0)), Vector((0, 1, 0))
Z = FB.TUBE_Z         # eixo dos canos e do tubo acima do apoio
PR, PRI = 0.125, 0.07  # raio da capa do cano / furo
FL = 0.165            # raio da flange das pontas
ARROW = [(-0.018, -0.09), (0.018, -0.09), (0.018, 0.02), (0.045, 0.02), (0.0, 0.09), (-0.045, 0.02), (-0.018, 0.02)]


def reset_scene():
    FB.reset_scene()
    MATS["M_FluidBand"] = principled("M_FluidBand", lin("EDEDED"), 0.4, noise=0.03, ao=0.6)
    return MATS


# ---------------------------------------------------------------- peças do cano
def pipe_end(m, fr):
    """Flange da ponta: face em s = 0 do frame (+Z pra fora)."""
    ring(m.body, fr, PRI, FL, -0.045, 0.0, "M_Joint", segs=16)
    ring(m.body, fr, PR - 0.004, PR + 0.012, -0.09, -0.045, "M_Metal", segs=16)
    for q in circle(0.145, 6, math.pi / 6):
        bolt(m.bolts, fr @ Vector((q[0], q[1], 0.0)), fr.col[2].xyz, r=0.012, h=0.008)


def band(m, fr, w=0.07):
    ring(m.body, fr, PR - 0.003, PR + 0.006, -w / 2, w / 2, "M_FluidBand", segs=16)


def seam(m, fr):
    ring(m.body, fr, PR - 0.003, PR + 0.004, -0.008, 0.008, "M_Joint", segs=16)


def arrow(m, pos, along, normal, k=1.0):
    """Seta de fluxo deitada na capa (M_FluidBand), apontando para `along`."""
    fr = frame(Vector(pos), Vector(normal), Vector(along))
    prism(m.body, fr, [(x * k, y * k) for x, y in ARROW], -0.004, 0.004, "M_FluidBand")


def arrows(m, c, along):
    """Setas em cima, na frente e atrás de um ponto do eixo."""
    c, along = Vector(c), Vector(along)
    for n in (UP, -Y if abs(along.y) < 0.5 else -X, Y if abs(along.y) < 0.5 else X):
        arrow(m, c + n * (PR + 0.003), along, n)


def straight(m, x0, x1):
    fr = frame(Vector((0, 0, Z)), X)
    sweep_tube(m.body, [fr @ T((0, 0, x0 + 0.09)), fr @ T((0, 0, x1 - 0.09))], PR, PRI, 16)


def build_reto(L=4.0):
    m = Mach("cano_reto")
    h = L / 2
    straight(m, -h, h)
    for s, d in ((-h, -1), (h, 1)):
        pipe_end(m, frame(Vector((s, 0, Z)), X * d))
        band(m, frame(Vector((s - d * 0.3, 0, Z)), X))
    for s in (-1.0, 0.0, 1.0):
        seam(m, frame(Vector((s, 0, Z)), X))
    for s in (-1.5, 0.5):
        arrows(m, (s, 0, Z), X)
    m.sockets += [("Socket_A", frame(Vector((-h, 0, Z)), -X)), ("Socket_B", frame(Vector((h, 0, Z)), X))]
    return m.done("Pipe")


def build_curva(R=0.6, cuff=0.15, n_arc=10):
    m = Mach("cano_curva")
    C = Vector((0, R, Z))

    def fr_at(phi):
        return frame(C + Vector((R * math.sin(phi), -R * math.cos(phi), 0)), Vector((math.cos(phi), math.sin(phi), 0)))
    frames = [frame(Vector((-cuff + 0.09, 0, Z)), X)] + [fr_at(math.pi / 2 * i / n_arc) for i in range(n_arc + 1)]
    frames.append(frame(Vector((R, R + cuff - 0.09, Z)), Y))
    sweep_tube(m.body, frames, PR, PRI, 16)
    pipe_end(m, frame(Vector((-cuff, 0, Z)), -X))
    pipe_end(m, frame(Vector((R, R + cuff, Z)), Y))
    band(m, fr_at(math.pi / 2 * 0.15))
    band(m, fr_at(math.pi / 2 * 0.85))
    f = fr_at(math.pi / 4)
    arrow(m, f.translation + UP * (PR + 0.003), f.col[2].xyz, UP)
    m.sockets += [("Socket_A", frame(Vector((-cuff, 0, Z)), -X)), ("Socket_B", frame(Vector((R, R + cuff, Z)), Y))]
    return m.done("Pipe")


def build_t(a=0.5):
    m = Mach("cano_t")
    straight(m, -a, a)
    fr = frame(Vector((0, 0, Z)), -Y)
    sweep_tube(m.body, [fr @ T((0, 0, 0.0)), fr @ T((0, 0, a - 0.09))], PR, PRI, 16)
    cyl(m.body, (-0.19, 0, Z), (0.19, 0, Z), 0.15, "M_Metal", n=16)          # luva do T
    cyl(m.body, (0, 0, Z), (0, -0.19, Z), 0.15, "M_Metal", n=16)
    for x in (-0.19, 0.19):
        ring(m.body, frame(Vector((x, 0, Z)), X), 0.14, 0.165, -0.02, 0.02, "M_Joint", segs=16)
    ring(m.body, frame(Vector((0, -0.19, Z)), Y), 0.14, 0.165, -0.02, 0.02, "M_Joint", segs=16)
    ends = (("Socket_A", Vector((-a, 0, Z)), -X), ("Socket_B", Vector((a, 0, Z)), X), ("Socket_C", Vector((0, -a, Z)), -Y))
    for n, p, d in ends:
        pipe_end(m, frame(p, d))
        band(m, frame(p - d * 0.13, d), 0.045)
        m.sockets.append((n, frame(p, d)))
    for p, d in (((-0.29, 0, Z), X), ((0.29, 0, Z), X), ((0, -0.29, Z), -Y)):
        arrow(m, Vector(p) + UP * (PR + 0.003), d, UP, k=0.6)
    return m.done("Pipe")


def build_valvula(L=1.0):
    m = Mach("cano_valvula")
    h = L / 2
    straight(m, -h, h)
    bblk(m.body, -0.14, 0.14, -0.16, 0.16, Z - 0.16, Z + 0.16, "M_Metal", 0.035)
    for sx in (-1, 1):
        cyl(m.body, (sx * 0.14, 0, Z), (sx * 0.19, 0, Z), 0.17, "M_Joint", n=16)
        for q in circle(0.145, 6, math.pi / 6):
            bolt(m.bolts, Vector((sx * 0.19, q[0], Z + q[1])), X * sx, r=0.012, h=0.008)
        pipe_end(m, frame(Vector((sx * h, 0, Z)), X * sx))
        band(m, frame(Vector((sx * 0.32, 0, Z)), X), 0.06)
    arrow(m, (0, -0.163, Z), X, -Y)
    arrow(m, (0, 0.163, Z), X, Y)
    cyl(m.body, (0, 0, Z + 0.16), (0, 0, Z + 0.3), 0.065, "M_Joint", n=12)
    cyl(m.body, (0, 0, Z + 0.3), (0, 0, Z + 0.4), 0.018, "M_Metal", n=8)
    hw = MB()   # volante
    hz = Z + 0.38
    ring(hw, T((0, 0, hz)), 0.115, 0.14, -0.015, 0.015, "M_Trim", segs=20)
    cyl(hw, (0, 0, hz - 0.02), (0, 0, hz + 0.025), 0.03, "M_Trim", n=10)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        FB.beam(hw, (0, 0, hz), (0.12 * math.cos(a), 0.12 * math.sin(a), hz), 0.022, 0.018, "M_Trim")
    m.part("Handwheel", hw, (0, 0, hz))
    m.sockets += [("Socket_A", frame(Vector((-h, 0, Z)), -X)), ("Socket_B", frame(Vector((h, 0, Z)), X))]
    return m.done("Pipe")


def build_suporte():
    m = Mach("cano_suporte")
    mb = m.body
    bblk(mb, -0.17, 0.17, -0.17, 0.17, 0.0, 0.04, "M_Metal", 0.012)
    for x in (-0.12, 0.12):
        for y in (-0.12, 0.12):
            bolt(m.bolts, Vector((x, y, 0.04)), UP, r=0.016, h=0.012)
    top = Z - PR - 0.04
    bblk(mb, -0.05, 0.05, -0.05, 0.05, 0.04, top, "M_Joint", 0.012)
    blk(mb, -0.055, 0.055, -0.055, 0.055, 0.3, 0.36, "M_Trim")
    for y in (-1, 1):
        FB.beam(mb, (0, y * 0.15, 0.04), (0, y * 0.05, 0.26), 0.035, 0.025, "M_Joint", up=X)
    bblk(mb, -0.07, 0.07, -0.2, 0.2, top - 0.02, top + 0.02, "M_Metal", 0.01)
    fr = frame(Vector((0, 0, Z)), X)
    ring(mb, fr, PR + 0.004, PR + 0.035, -0.045, 0.045, "M_Joint", segs=16, a0=180, a1=360)
    ring(mb, fr, PR + 0.004, PR + 0.025, -0.03, 0.03, "M_Joint", segs=16, a0=0, a1=180)
    ring(mb, fr, PR + 0.025, PR + 0.032, -0.012, 0.012, "M_FluidBand", segs=16, a0=0, a1=180)
    for s in (-1, 1):
        blk(mb, -0.03, 0.03, *sorted((s * (PR + 0.01), s * (PR + 0.07))), Z - 0.03, Z + 0.01, "M_Joint")
        bolt(m.bolts, Vector((0, s * (PR + 0.045), Z + 0.01)), UP, r=0.014, h=0.014)
    m.sockets.append(("Socket_Pipe", frame(Vector((0, 0, Z)), X)))
    return m.done()


def build_parede(a=0.4):
    m = Mach("cano_parede")
    mb = m.body
    bblk(mb, -0.03, 0.03, -0.5, 0.5, 0.0, 1.5, "M_Panel", 0.012)
    for y in (-0.42, 0.42):
        for z in (0.08, 1.42):
            for sx in (-1, 1):
                bolt(m.bolts, Vector((sx * 0.03, y, z)), X * sx, r=0.016, h=0.01)
    straight(m, -a, a)
    for sx in (-1, 1):
        fr = F(sx * 0.03, 0, Z, (sx, 0, 0))
        prism(mb, fr, cham(0.36, 0.36, 0.05), 0.0, 0.04, "M_Trim", inner=circle(PR + 0.01, 8, math.pi / 8))
        for q in cham(0.29, 0.29, 0.06)[::2]:
            bolt(m.bolts, fr @ Vector((q[0], q[1], 0.04)), X * sx, r=0.014, h=0.01)
        ring(mb, frame(Vector((sx * 0.07, 0, Z)), X), PR - 0.004, PR + 0.03, -0.015, 0.015, "M_Joint", segs=16)
        pipe_end(m, frame(Vector((sx * a, 0, Z)), X * sx))
        band(m, frame(Vector((sx * 0.2, 0, Z)), X), 0.05)
    m.sockets += [("Socket_A", frame(Vector((-a, 0, Z)), -X)), ("Socket_B", frame(Vector((a, 0, Z)), X))]
    return m.done()


# ---------------------------------------------------------------- tanque de fluido
def build_tanque():
    m = Mach("tanque_fluido")
    mb = m.body
    Rt = 0.55
    # skid com pés e cantoneiras
    bblk(mb, -0.75, 0.75, -0.75, 0.75, 0.06, 0.2, "M_Joint", 0.02)
    prism(mb, T((0, 0, 0)), rect(1.5, 1.5), 0.2, 0.22, "M_Metal", inner=rect(1.3, 1.3))
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * 0.75, sy * 0.75
            blk(mb, *sorted((x, x - sx * 0.25)), *sorted((y, y + sy * 0.012)), 0.08, 0.18, "M_Trim")
            blk(mb, *sorted((x, x + sx * 0.012)), *sorted((y, y - sy * 0.25)), 0.08, 0.18, "M_Trim")
            FB.leveling_foot(mb, m.bolts, x - sx * 0.12, y - sy * 0.12)
    FB.louver(mb, F(0, -0.75, 0.13, (0, -1, 0)), 0.5, 0.07, 2)
    # casco: cilindro com tampos abaulados, base, cintas e faixas de cor
    cyl(mb, (0, 0, 0.22), (0, 0, 0.32), 0.5, "M_Joint", n=24)
    K.lathe(mb, [(0.0, 0.3), (Rt - 0.05, 0.3), (Rt, 0.36), (Rt, 2.0), (Rt - 0.05, 2.12), (0.36, 2.2), (0.0, 2.24)],
            "M_Panel", segs=28)
    for ang in (245, 295, 65, 115):
        a = math.radians(ang)
        n = Vector((math.cos(a), math.sin(a), 0))
        box(mb, frame(n * Rt + Vector((0, 0, 1.18)), n, UP), 0.06, 1.62, -0.006, 0.022, "M_Joint")
        for z in (0.45, 1.18, 1.9):
            bolt(m.bolts, n * (Rt + 0.022) + Vector((0, 0, z)), n, r=0.014, h=0.008)
    for z in (0.62, 1.78):
        ring(mb, T((0, 0, 0)), Rt - 0.004, Rt + 0.016, z - 0.06, z + 0.06, "M_FluidBand", segs=28)
    for z in (0.4, 1.95):
        ring(mb, T((0, 0, 0)), Rt - 0.004, Rt + 0.01, z - 0.012, z + 0.012, "M_Joint", segs=28)
    # visor de nível (frente): moldura, fundo escuro, coluna FluidLevel, vidro e marcas
    z0, z1, yf = 0.82, 1.6, -0.6
    bblk(mb, -0.15, 0.15, yf, -0.45, z0 - 0.06, z1 + 0.06, "M_Joint", 0.02)
    fr = F(0, yf, (z0 + z1) / 2, (0, -1, 0))
    prism(mb, fr, cham(0.3, z1 - z0 + 0.12, 0.04), 0.0, 0.03, "M_Joint", inner=cham(0.2, z1 - z0 + 0.02, 0.03))
    prism(mb, fr, rect(0.2, z1 - z0 + 0.02), -0.002, 0.0, "M_Dark")
    for i in range(1, 8):
        z = z0 + (z1 - z0) * i / 8
        prism(mb, F(0.125, yf - 0.03, z, (0, -1, 0)), rect(0.03 if i % 2 else 0.045, 0.01), 0.0, 0.004, "M_Glass")
    fl = MB()
    bblk(fl, -0.09, 0.09, yf - 0.016, yf - 0.004, z0, z1, "M_FluidBand", 0.004)
    m.part("FluidLevel", fl, (0, yf - 0.01, z0))
    prism(m.glass, fr, rect(0.2, z1 - z0 + 0.02), 0.022, 0.026, "M_ViewGlass")
    # topo: alça, respiro e luz de estado
    for x in (-0.14, 0.14):
        cyl(mb, (x, 0.05, 2.2), (x, 0.05, 2.36), 0.018, "M_Joint", n=6)
    cyl(mb, (-0.15, 0.05, 2.36), (0.15, 0.05, 2.36), 0.02, "M_Trim", n=8)
    cyl(mb, (-0.25, -0.2, 2.14), (-0.25, -0.2, 2.26), 0.035, "M_Metal", n=8)
    cyl(mb, (-0.25, -0.2, 2.26), (-0.25, -0.2, 2.29), 0.05, "M_Trim", n=8)
    m.status((0.26, -0.18, 2.16), k=0.7)
    # portas de cano + apoio dos tocos
    for name, sx in (("Pipe_In_1", -1), ("Pipe_Out_1", 1)):
        m.port(name, (sx * 0.95, 0, Z), (sx, 0, 0), stub=0.42)
        cyl(mb, (sx * 0.8, 0, 0.22), (sx * 0.8, 0, Z - 0.09), 0.025, "M_Joint", n=8)
        blk(mb, *sorted((sx * 0.74, sx * 0.86)), -0.06, 0.06, Z - 0.1, Z - 0.08, "M_Joint")
        ring(mb, frame(Vector((sx * 0.68, 0, Z)), X), FB.PIPE_R - 0.002, FB.PIPE_R + 0.008, -0.025, 0.025, "M_FluidBand", segs=12)
    return m.done("Tank")


# ---------------------------------------------------------------- conector do tubo de cápsulas
CONNECTOR_PORTS = (("Socket_A", -X, "M_PortIn"), ("Socket_B", X, "M_PortOut"), ("Socket_C", -Y, "M_PortOut"),
                   ("Socket_D", Y, "M_PortOut"))


def build_conector(a=0.5):
    m = Mach("tubo_transporte_conector")
    mb = m.body
    h = 0.41
    # pé + caixa central (estilo gabinete do tubo: bege, colunas escuras, faixas)
    bblk(mb, -0.36, 0.36, -0.36, 0.36, 0.0, 0.05, "M_Metal", 0.015)
    bblk(mb, -0.26, 0.26, -0.26, 0.26, 0.05, Z - 0.5, "M_Joint", 0.02)
    for sx in (-1, 1):
        for sy in (-1, 1):
            bolt(m.bolts, Vector((sx * 0.3, sy * 0.3, 0.05)), UP, r=0.02, h=0.016)
    bblk(mb, -h, h, -h, h, Z - 0.5, Z + 0.62, "M_Panel", 0.05)
    for sx in (-1, 1):
        for sy in (-1, 1):
            bblk(mb, sx * h - 0.055, sx * h + 0.055, sy * h - 0.055, sy * h + 0.055, Z - 0.5, Z + 0.62, "M_Joint", 0.015)
            for zc in (Z - 0.46, Z + 0.44):
                blk(mb, *sorted((sx * (h + 0.01), sx * (h - 0.2))), *sorted((sy * h, sy * (h + 0.012))), zc, zc + 0.14, "M_Trim")
                blk(mb, *sorted((sx * h, sx * (h + 0.012))), *sorted((sy * (h + 0.01), sy * (h - 0.2))), zc, zc + 0.14, "M_Trim")
    prism(mb, T((0, 0, 0)), rect(2 * h + 0.04, 2 * h + 0.04), Z + 0.54, Z + 0.62, "M_Joint", inner=rect(2 * h - 0.01, 2 * h - 0.01))
    prism(mb, T((0, 0, 0)), rect(2 * h + 0.04, 2 * h + 0.04), Z - 0.5, Z - 0.42, "M_Joint", inner=rect(2 * h - 0.01, 2 * h - 0.01))
    # tampa: anel de luz ciano (trilho maglev) e cúpula escura
    bblk(mb, -0.26, 0.26, -0.26, 0.26, Z + 0.62, Z + 0.68, "M_Joint", 0.015)
    prism(mb, T((0, 0, 0)), rect(0.4, 0.4), Z + 0.68, Z + 0.695, "M_Glass", inner=rect(0.3, 0.3))
    # 4 bocas: colar escuro, anel azul (entrada) / laranja (saídas), fundo escuro, parafusos, luz por cima
    for name, d, mat in CONNECTOR_PORTS:
        p = Vector((0, 0, Z)) + d * a
        fr = frame(p, d)
        sq = [(0.37 * c / max(abs(c), abs(sn)), 0.37 * sn / max(abs(c), abs(sn))) for c, sn in circle(1.0, 24)]
        prism(mb, fr, sq, -(a - h) - 0.01, -(a - h) + 0.025, mat, inner=circle(0.3, 24))   # placa colorida na face
        ring(mb, fr, 0.3, 0.44, -0.04, 0.0, mat, segs=24)
        ring(mb, fr, 0.36, 0.4, -(a - h) + 0.02, -0.04, "M_Joint", segs=24)
        prism(mb, fr, circle(0.3, 24), -(a - h) - 0.02, -0.06, "M_Dark")
        ring(mb, fr, 0.29, 0.31, -0.06, -0.005, "M_Joint", segs=24)
        ring(mb, fr, 0.25, 0.29, -0.06, -0.03, "M_Glass", segs=12, a0=225, a1=315)   # trilho maglev
        for q in circle(0.37, 8, math.pi / 8):
            bolt(m.bolts, fr @ Vector((q[0], q[1], 0.0)), d, r=0.016, h=0.01)
        prism(mb, F(*(p - d * (a - h) + UP * 0.48), tuple(d)), rect(0.3, 0.03), 0.0, 0.008, "M_Glass")
        m.sockets.append((name, fr))
    return m.done()


PIECES = {
    "cano_reto": build_reto,
    "cano_curva": build_curva,
    "cano_t": build_t,
    "cano_valvula": build_valvula,
    "cano_suporte": build_suporte,
    "cano_parede": build_parede,
    "tanque_fluido": build_tanque,
    "tubo_transporte_conector": build_conector,
}
ART_GROUP = {n: "Fabrica" for n in PIECES}
BUDGET = {"tanque_fluido": 8000, "tubo_transporte_conector": 5500}   # canos: 2500


def build(name):
    return PIECES[name]()


def check_ports(root, building_id):
    """Empties do modelo × "ports" do catálogo (mm, Unity) pela regra Blender (x, y, z) → Unity (−x, z, −y)."""
    text = open(os.path.join(K.ROOT, "Data", "buildings.json"), encoding="utf-8").read()
    cat = json.loads(re.sub(r"^\s*//.*$", "", text, flags=re.M))
    ports = next(b for b in cat if b.get("id") == building_id)["ports"]
    emp = {o.name.split(".")[0]: o.matrix_world.translation for o in root.children_recursive if o.type == "EMPTY"}
    for p in ports:
        b = emp[p["name"]]
        u = Vector((-b.x, b.z, -b.y)) * 1000
        d = (u - Vector((p["x"], p["y"], p["z"]))).length
        assert d < 1.0, f"{building_id}.{p['name']}: modelo {tuple(round(v) for v in u)} × dados {p}"
    print(f"[logistica] {building_id}: {len(ports)} portas batem com Data/buildings.json")


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    names = [a for a in args if a in PIECES] or list(PIECES)
    rows = []
    for name in names:
        reset_scene()
        root = build(name)
        tris, per = tri_report(name, [o for o in root.children_recursive if o.type == "MESH"])
        rows.append((name, tris, per))
        if name == "tubo_transporte_conector":
            import bpy
            bpy.context.view_layer.update()
            check_ports(root, "tube_connector")
        K.export(os.path.join(SAIDA, name + ".blend"), None)
    print("\n[logistica] resumo de triângulos")
    for n, t, per in rows:
        b = BUDGET.get(n, 2500)
        print(f"   {n:16s} {t:6d} ({'OK' if t <= b else 'ACIMA DE ' + str(b)})  "
              + "  ".join(f"{k}={v}" for k, v in sorted(per.items())))


if __name__ == "__main__":
    main()
