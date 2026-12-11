"""Móveis modulares do interior dos módulos (D21) — 1º lote, 100% por script.

Uso (da raiz do repo):
    blender -b --python ferramentas/blender/moveis.py            # só os .blend (rodadas intermediárias)
    blender -b --python ferramentas/blender/moveis.py -- fbx     # versão final: também exporta os FBX

Gera ferramentas/blender/saida/moveis/<id>.blend e (com "fbx") Unity/Assets/Art/Base/Moveis/<id>.fbx.
Padrão de fatias e convenções: moveis_comum.py e design/bases/modelos/moveis/README.md.
"""
import math
import os
import random
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import moveis_comum as C  # noqa: E402
from moveis_comum import MB, backer, box, cbox, cyl, guarded, ico, pipe  # noqa: E402


# ---------------------------------------------------------------- detalhes pequenos
def seam_v(mb, x, y, z0, z1, w=0.012):
    box(mb, x - w / 2, y + 0.002, z0, x + w / 2, y - 0.004, z1, "M_Joint")


def seam_h(mb, x0, x1, y, z, w=0.012):
    box(mb, x0, y + 0.002, z - w / 2, x1, y - 0.004, z + w / 2, "M_Joint")


def handle_h(mb, x, y, z, w=0.16):
    box(mb, x - w / 2, y, z - 0.012, x + w / 2, y - 0.025, z + 0.012, "M_Trim")


def handle_v(mb, x, y, z, h=0.22):
    box(mb, x - 0.012, y, z - h / 2, x + 0.012, y - 0.025, z + h / 2, "M_Trim")


def louvers(mb, x0, x1, y, z0, n=5, step=0.04):
    for i in range(n):
        z = z0 + i * step
        box(mb, x0, y + 0.002, z, x1, y - 0.012, z + 0.012, "M_Joint")


def led(mb, x, y, z, w=0.05):
    box(mb, x - w / 2, y + 0.002, z - 0.008, x + w / 2, y - 0.006, z + 0.008, "M_Screen")


def cap_top(mb, W, z, extra, mat="M_Joint", t=0.03):
    """Tampa escura por cima do painel de costas (mesmo contorno curvo)."""
    backer(mb, W, z, z + t, extra, mat)


# ---------------------------------------------------------------- 1. beliche (2 setores)
def beliche():
    mb = MB()
    W = 3.1
    yf = backer(mb, W, 0, 1.92, 0.03)
    cap_top(mb, W, 1.92, 0.03)
    D = 0.95
    x0, x1 = -1.52, 0.58
    yb = yf - D
    # postes + cantoneiras
    for x in (x0 + 0.035, x1 - 0.035):
        for y in (yf - 0.035, yb + 0.035):
            cbox(mb, x, y, 0.95, 0.07, 0.07, 1.9, "M_Joint")
            for z0, z1 in ((0, 0.09), (1.82, 1.93)):
                cbox(mb, x, y, (z0 + z1) / 2, 0.094, 0.094, z1 - z0, "M_Trim")
    # gaveteiro de baixo (2 gavetas)
    yfr = yb + 0.01
    box(mb, x0 + 0.07, yf, 0.06, x1 - 0.07, yfr, 0.38, "M_Panel")
    box(mb, x0 + 0.08, yf, 0.0, x1 - 0.08, yfr + 0.04, 0.06, "M_Joint")
    xm = (x0 + x1) / 2
    seam_v(mb, xm, yfr, 0.08, 0.36)
    for xc in ((x0 + xm) / 2, (xm + x1) / 2):
        handle_h(mb, xc, yfr, 0.29, 0.22)
        box(mb, xc - 0.42, yfr + 0.002, 0.08, xc + 0.42, yfr - 0.003, 0.1, "M_Joint")
    # dois leitos
    for zb in (0.38, 1.05):
        box(mb, x0 + 0.035, yf - 0.01, zb, x1 - 0.035, yb + 0.01, zb + 0.07, "M_Joint")      # estrado
        box(mb, x0 + 0.08, yf - 0.03, zb + 0.07, x1 - 0.08, yb + 0.03, zb + 0.23, "M_Cushion")  # colchão
        box(mb, x0 + 0.62, yf - 0.02, zb + 0.12, x1 - 0.06, yb + 0.01, zb + 0.26, "M_Fabric")   # cobertor
        box(mb, x0 + 0.62, yb + 0.03, zb + 0.02, x1 - 0.06, yb + 0.01, zb + 0.14, "M_Fabric")   # aba caída
        box(mb, x0 + 0.12, yf - 0.1, zb + 0.23, x0 + 0.52, yb + 0.14, zb + 0.34, "M_Cushion")  # travesseiro
    # fundo do leito de cima + luz de leitura
    box(mb, x0 + 0.07, yf - 0.01, 1.0, x1 - 0.07, yb + 0.01, 1.05, "M_Panel")
    box(mb, x0 + 0.15, yf - 0.12, 0.985, x0 + 1.2, yf - 0.2, 1.0, "M_Light")
    # grades (tubos)
    r = 0.022
    cyl(mb, (x0 + 0.035, yb + 0.035, 1.62), (x1 - 0.5, yb + 0.035, 1.62), r, "M_Metal")
    cyl(mb, (x1 - 0.5, yb + 0.035, 1.62), (x1 - 0.5, yb + 0.035, 1.12), r, "M_Metal")
    for x in (x0 + 0.035, x1 - 0.035):
        for z in (0.82, 1.62):
            cyl(mb, (x, yf - 0.035, z), (x, yb + 0.035, z), r, "M_Metal")
    # escada na frente, perto dos pés
    yl = yb - 0.03
    for x in (x1 - 0.42, x1 - 0.08):
        cyl(mb, (x, yl, 0.0), (x, yl, 1.66), 0.02, "M_Trim")
    for i in range(5):
        z = 0.3 + i * 0.3
        cyl(mb, (x1 - 0.42, yl, z), (x1 - 0.08, yl, z), 0.016, "M_Metal")
    # torre de guarda-volumes ao lado
    tx0, tx1, ty = 0.62, 1.52, yf - 0.62
    guarded(mb, tx0, yf, 0.06, tx1, ty, 1.88)
    box(mb, tx0 + 0.02, yf, 0.0, tx1 - 0.02, ty + 0.03, 0.06, "M_Joint")
    box(mb, tx0, yf, 1.88, tx1, ty - 0.005, 1.92, "M_Joint")
    for z in (0.46, 0.86):
        seam_h(mb, tx0 + 0.03, tx1 - 0.03, ty, z)
    for z in (0.26, 0.66):
        handle_h(mb, (tx0 + tx1) / 2, ty, z)
    seam_v(mb, (tx0 + tx1) / 2, ty, 0.88, 1.84)
    for xc in (tx0 + 0.22, tx1 - 0.22):
        louvers(mb, xc - 0.15, xc + 0.15, ty, 1.5, 5, 0.045)
    handle_v(mb, (tx0 + tx1) / 2 - 0.06, ty, 1.25, 0.18)
    handle_v(mb, (tx0 + tx1) / 2 + 0.06, ty, 1.25, 0.18)
    led(mb, tx1 - 0.12, ty, 1.8)
    return mb, dict(sectors=2, slot="wall", layer="cheio", width=W, back_z=(0, 1.95))


# ---------------------------------------------------------------- 2. armário pessoal (1 setor)
def armario_pessoal():
    mb = MB()
    W = 1.24
    yf = backer(mb, W, 0, 1.96, 0.015, "M_Joint")
    y1 = yf - 0.55
    guarded(mb, -0.6, yf, 0.06, 0.6, y1, 1.96)
    box(mb, -0.57, yf, 0, 0.57, y1 + 0.03, 0.06, "M_Joint")
    # moldura escura da frente
    for x in (-0.6, 0.6):
        box(mb, x - 0.02, y1 + 0.002, 0.08, x + 0.02, y1 - 0.008, 1.88, "M_Joint")
    box(mb, -0.015, y1 + 0.002, 0.08, 0.015, y1 - 0.012, 1.9, "M_Joint")
    for z in (0.09, 1.91):
        box(mb, -0.58, y1 + 0.002, z - 0.015, 0.58, y1 - 0.008, z + 0.015, "M_Joint")
    for s in (-1, 1):
        xa, xb = sorted((s * 0.03, s * 0.575))
        box(mb, xa, y1, 0.12, xb, y1 - 0.012, 1.88, "M_Panel")  # porta
        xc = (xa + xb) / 2
        louvers(mb, xc - 0.17, xc + 0.17, y1 - 0.012, 1.58, 5, 0.045)
        louvers(mb, xc - 0.17, xc + 0.17, y1 - 0.012, 0.22, 4, 0.045)
        handle_v(mb, s * 0.09, y1 - 0.012, 1.05, 0.26)
        led(mb, s * 0.45, y1 - 0.012, 1.82, 0.06)
        for z in (0.35, 1.6):
            cbox(mb, s * 0.575, y1 - 0.015, z, 0.03, 0.03, 0.1, "M_Joint")  # dobradiças
        box(mb, xc - 0.1, y1 - 0.012, 1.35, xc + 0.1, y1 - 0.016, 1.42, "M_Trim")  # placa de nome
    return mb, dict(sectors=1, slot="wall", layer="cheio", width=W, back_z=(0, 1.96))


# ---------------------------------------------------------------- 3. bancada de laboratório (2 setores)
def bancada_lab():
    mb = MB()
    W = 3.0
    yf = backer(mb, W, 0, 1.2, 0.03)
    cap_top(mb, W, 1.2, 0.03)
    box(mb, -1.3, yf, 1.12, 1.3, yf - 0.04, 1.16, "M_Light")
    box(mb, -1.32, yf, 1.16, 1.32, yf - 0.06, 1.19, "M_Joint")
    D = 0.72
    yb = yf - D
    # tampo com borda amarela
    box(mb, -1.5, yf, 0.88, 1.5, yb, 0.93, "M_Panel")
    box(mb, -1.5, yb, 0.875, 1.5, yb - 0.012, 0.935, "M_Trim")
    # gaveteiros
    for xa, xb in ((-1.46, -0.66), (0.66, 1.46)):
        guarded(mb, xa, yf - 0.02, 0.06, xb, yb + 0.03, 0.88, top=False)
        box(mb, xa + 0.02, yf - 0.02, 0, xb - 0.02, yb + 0.06, 0.06, "M_Joint")
        yfr = yb + 0.03
        for z in (0.34, 0.61):
            seam_h(mb, xa + 0.03, xb - 0.03, yfr, z)
        for z in (0.2, 0.48, 0.75):
            handle_h(mb, (xa + xb) / 2, yfr, z, 0.2)
    # vão das pernas: fundo + gaveta rasa
    box(mb, -0.66, yf, 0.06, 0.66, yf - 0.05, 0.88, "M_Joint")
    box(mb, -0.66, yf - 0.02, 0.74, 0.66, yb + 0.04, 0.88, "M_Panel")
    handle_h(mb, 0, yb + 0.04, 0.81, 0.3)
    zt = 0.93
    # microscópio
    mx, my = -0.95, yf - 0.32
    box(mb, mx - 0.12, my - 0.13, zt, mx + 0.12, my + 0.13, zt + 0.05, "M_Panel")
    box(mb, mx - 0.04, my + 0.05, zt + 0.05, mx + 0.04, my + 0.13, zt + 0.36, "M_Joint")
    box(mb, mx - 0.09, my - 0.08, zt + 0.15, mx + 0.09, my + 0.07, zt + 0.17, "M_Joint")
    box(mb, mx - 0.05, my - 0.08, zt + 0.3, mx + 0.05, my + 0.12, zt + 0.37, "M_Panel")
    cyl(mb, (mx, my - 0.04, zt + 0.3), (mx, my - 0.04, zt + 0.21), 0.022, "M_Metal")
    for dx in (-0.025, 0.025):
        cyl(mb, (mx + dx, my + 0.02, zt + 0.36), (mx + dx * 1.6, my - 0.1, zt + 0.47), 0.016, "M_Joint")
    cyl(mb, (mx + 0.04, my + 0.09, zt + 0.12), (mx + 0.1, my + 0.09, zt + 0.12), 0.03, "M_Trim")  # foco
    # bandeja de amostras (pedras)
    rnd = random.Random(7)
    tx, ty = -0.2, yf - 0.36
    box(mb, tx - 0.27, ty - 0.17, zt, tx + 0.27, ty + 0.17, zt + 0.025, "M_Joint")
    box(mb, tx - 0.27, ty - 0.17, zt + 0.025, tx + 0.27, ty - 0.155, zt + 0.045, "M_Trim")
    for i in range(3):
        for j in range(2):
            c = (tx - 0.17 + i * 0.17, ty - 0.07 + j * 0.14, zt + 0.05)
            s = (rnd.uniform(0.9, 1.4), rnd.uniform(0.8, 1.2), rnd.uniform(0.6, 0.9))
            ico(mb, c, 0.04, ["M_Fruit", "M_Panel", "M_Joint", "M_Metal"][(i + j) % 4], 1, s)
    # suporte de frascos
    vx, vy = 0.35, yf - 0.25
    box(mb, vx - 0.14, vy - 0.04, zt, vx + 0.14, vy + 0.04, zt + 0.08, "M_Joint")
    for k in range(5):
        x = vx - 0.1 + k * 0.05
        cyl(mb, (x, vy, zt + 0.02), (x, vy, zt + 0.16), 0.013, "M_Cushion", 6)
        cyl(mb, (x, vy, zt + 0.16), (x, vy, zt + 0.18), 0.015, "M_Trim", 6)
    # analisador com tela
    ax, ay = 0.98, yf - 0.3
    guarded(mb, ax - 0.22, ay + 0.18, zt, ax + 0.22, ay - 0.18, zt + 0.32, g=0.05, t=0.008)
    box(mb, ax - 0.15, ay - 0.18, zt + 0.1, ax + 0.15, ay - 0.186, zt + 0.27, "M_Joint")
    box(mb, ax - 0.13, ay - 0.186, zt + 0.12, ax + 0.13, ay - 0.19, zt + 0.25, "M_Screen")
    box(mb, ax - 0.18, ay - 0.18, zt + 0.03, ax + 0.18, ay - 0.19, zt + 0.06, "M_Joint")
    return mb, dict(sectors=2, slot="wall", layer="baixo", width=W, back_z=(0, 1.23))


# ---------------------------------------------------------------- 4. estante de hidroponia (1 setor)
def estante_hidroponia():
    mb = MB()
    W = 1.56
    yf = backer(mb, W, 0, 1.94, 0.02)
    cap_top(mb, W, 1.94, 0.02)
    xa, xb = -0.74, 0.74
    yb = yf - 0.55
    for x in (xa + 0.03, xb - 0.03):
        for y in (yf - 0.03, yb + 0.03):
            cbox(mb, x, y, 0.97, 0.06, 0.06, 1.94, "M_Joint")
            for z0, z1 in ((0, 0.08), (1.86, 1.95)):
                cbox(mb, x, y, (z0 + z1) / 2, 0.084, 0.084, z1 - z0, "M_Trim")
    # base com gaveta
    box(mb, xa + 0.06, yf - 0.01, 0.04, xb - 0.06, yb + 0.02, 0.26, "M_Panel")
    handle_h(mb, 0, yb + 0.02, 0.17, 0.3)
    box(mb, xa, yf, 1.9, xb, yb, 1.94, "M_Joint")
    rnd = random.Random(3)
    levels = (0.3, 0.9, 1.5)
    for li, s in enumerate(levels):
        box(mb, xa, yf - 0.01, s - 0.03, xb, yb + 0.01, s, "M_Joint")             # prateleira
        box(mb, xa + 0.06, yf - 0.04, s, xb - 0.06, yb + 0.04, s + 0.13, "M_Panel")  # calha
        box(mb, xa + 0.06, yb + 0.04, s + 0.03, xb - 0.06, yb + 0.03, s + 0.07, "M_Trim")
        for k in range(4):
            cbox(mb, xa + 0.25 + k * 0.33, yb + 0.03, s + 0.1, 0.05, 0.008, 0.03, "M_Joint")
        # luz de cultivo na prateleira de cima
        zl = (levels[li + 1] if li + 1 < len(levels) else 1.9) - 0.03
        box(mb, xa + 0.1, yf - 0.18, zl - 0.025, xb - 0.1, yf - 0.32, zl, "M_Joint")
        box(mb, xa + 0.12, yf - 0.19, zl - 0.035, xb - 0.12, yf - 0.31, zl - 0.025, "M_Light")
        # plantas: tomateiro embaixo, folhas nas outras
        for row in range(2):
            for k in range(5):
                x = xa + 0.2 + k * 0.27 + rnd.uniform(-0.03, 0.03)
                y = yf - 0.17 - row * 0.22
                if li == 0:
                    ico(mb, (x, y, s + 0.24), 0.11, "M_Plant", 2, (1, 1, 1.4))
                    for f in range(2):
                        a = rnd.uniform(0, 6.28)
                        ico(mb, (x + 0.09 * math.cos(a), y + 0.09 * math.sin(a), s + 0.18 + 0.08 * f), 0.028, "M_Fruit", 1)
                else:
                    r = rnd.uniform(0.1, 0.125)
                    cx, cy = x + rnd.uniform(-0.03, 0.03), y + rnd.uniform(-0.02, 0.02)
                    ico(mb, (cx, cy, s + 0.16), r, "M_Plant2" if (k + row) % 2 else "M_Plant", 2, (1.15, 1.05, 0.6))
                    ico(mb, (cx, cy, s + 0.2), r * 0.45, "M_Plant", 1, (1, 1, 0.9))  # miolo
    # mangueira de rega pelo poste direito
    px, py = xb + 0.03, yf - 0.1
    pipe(mb, [(px, py, 0.1), (px, py, 1.6)], 0.018, "M_Metal")
    for s in levels:
        cyl(mb, (px, py, s + 0.1), (xb - 0.06, py, s + 0.1), 0.014, "M_Metal", 6)
    return mb, dict(sectors=1, slot="wall", layer="cheio", width=W, back_z=(0, 1.97))


# ---------------------------------------------------------------- 5. estação do traje (1 setor)
def estacao_traje():
    mb = MB()
    W = 1.36
    yf = backer(mb, W, 0, 1.96, 0.02)
    cap_top(mb, W, 1.94, 0.02)
    # plataforma com grade
    px0, px1, py = -0.62, 0.32, yf - 0.78
    box(mb, px0, yf, 0, px1, py, 0.1, "M_Joint")
    for i in range(9):
        y = yf - 0.08 - i * 0.075
        box(mb, px0 + 0.06, y, 0.1, px1 - 0.06, y - 0.035, 0.12, "M_Metal")
    box(mb, px0, py, 0.02, px1, py - 0.012, 0.08, "M_Trim")
    for x in (px0, px1):
        cbox(mb, x, py + 0.04, 0.06, 0.09, 0.09, 0.13, "M_Trim")
    # pórtico
    cy = yf - 0.12
    for x in (px0 + 0.05, px1 - 0.05):
        box(mb, x - 0.05, cy, 0.1, x + 0.05, cy - 0.14, 1.86, "M_Joint")
        box(mb, x - 0.012, cy - 0.14, 1.0, x + 0.012, cy - 0.15, 1.6, "M_Screen")
        cbox(mb, x, cy - 0.07, 0.17, 0.12, 0.16, 0.14, "M_Trim")
    box(mb, px0, cy + 0.01, 1.78, px1, cy - 0.15, 1.92, "M_Joint")
    box(mb, -0.3, cy - 0.15, 1.83, 0.0, cy - 0.16, 1.87, "M_Screen")
    for x in (px0 + 0.02, px1 - 0.02):
        cbox(mb, x, cy - 0.07, 1.86, 0.1, 0.17, 0.1, "M_Trim")
    # unidade de recarga
    ux0, ux1, uy = 0.36, 0.66, yf - 0.46
    guarded(mb, ux0, yf, 0.0, ux1, uy, 1.1, g=0.06)
    box(mb, ux0 + 0.05, uy, 0.72, ux1 - 0.05, uy - 0.006, 0.96, "M_Joint")
    box(mb, ux0 + 0.07, uy - 0.006, 0.75, ux1 - 0.07, uy - 0.01, 0.93, "M_Screen")
    louvers(mb, ux0 + 0.05, ux1 - 0.05, uy, 0.2, 6, 0.05)
    box(mb, ux0 + 0.04, yf, 1.1, ux1 - 0.04, uy + 0.04, 1.16, "M_Joint")
    # mangueiras até a mochila do traje
    sx, sy = -0.15, yf - 0.4
    pipe(mb, [(0.5, uy + 0.12, 1.12), (0.5, uy + 0.12, 1.42), (0.2, sy + 0.25, 1.48), (sx + 0.1, sy + 0.2, 1.3)], 0.03, "M_Metal")
    pipe(mb, [(0.58, uy + 0.2, 1.12), (0.58, uy + 0.2, 1.3), (0.25, sy + 0.28, 1.26), (sx + 0.12, sy + 0.2, 1.1)], 0.024, "M_Joint")
    # traje (silhueta simples)
    z0 = 0.12
    for s in (-1, 1):
        box(mb, sx + s * 0.1 - 0.065, sy - 0.12, z0, sx + s * 0.1 + 0.065, sy + 0.08, z0 + 0.1, "M_Joint")      # bota
        cyl(mb, (sx + s * 0.1, sy, z0 + 0.1), (sx + s * 0.1, sy, z0 + 0.78), 0.075, "M_Cushion", 8)            # perna
        cbox(mb, sx + s * 0.1, sy - 0.07, z0 + 0.42, 0.1, 0.03, 0.1, "M_Trim")                                  # joelheira
        cyl(mb, (sx + s * 0.22, sy, z0 + 1.32), (sx + s * 0.28, sy - 0.04, z0 + 0.86), 0.06, "M_Cushion", 8)   # braço
        cbox(mb, sx + s * 0.285, sy - 0.045, z0 + 0.82, 0.08, 0.08, 0.1, "M_Joint")                             # luva
        cbox(mb, sx + s * 0.235, sy - 0.015, z0 + 1.15, 0.13, 0.13, 0.04, "M_Trim")                             # punho
    box(mb, sx - 0.2, sy - 0.13, z0 + 0.74, sx + 0.2, sy + 0.12, z0 + 1.38, "M_Cushion")                    # tronco
    box(mb, sx - 0.21, sy - 0.135, z0 + 0.78, sx + 0.21, sy + 0.125, z0 + 0.84, "M_Joint")                  # cinto
    box(mb, sx - 0.1, sy - 0.14, z0 + 1.05, sx + 0.1, sy - 0.13, z0 + 1.25, "M_Joint")                      # painel
    led(mb, sx + 0.05, sy - 0.14, z0 + 1.2, 0.04)
    box(mb, sx - 0.17, sy + 0.12, z0 + 0.82, sx + 0.17, sy + 0.3, z0 + 1.36, "M_Panel")                     # mochila
    ico(mb, (sx, sy - 0.01, z0 + 1.53), 0.155, "M_Cushion", 2)                                              # capacete
    ico(mb, (sx, sy - 0.07, z0 + 1.53), 0.12, "M_Joint", 2, (1, 0.85, 0.9))                                 # visor
    cyl(mb, (sx, sy, z0 + 1.36), (sx, sy, z0 + 1.42), 0.13, "M_Trim", 12)                                   # colar
    return mb, dict(sectors=1, slot="wall", layer="cheio", width=W, back_z=(0, 1.96))


# ---------------------------------------------------------------- 6. mesa de refeição (centro)
def mesa_refeicao():
    mb = MB()
    cyl(mb, (0, 0, 0.72), (0, 0, 0.765), 0.52, "M_Panel", 28)
    cyl(mb, (0, 0, 0.71), (0, 0, 0.745), 0.535, "M_Trim", 28)
    cyl(mb, (0, 0, 0.06), (0, 0, 0.72), 0.15, "M_Panel", 12)
    for z0, z1 in ((0.14, 0.19), (0.62, 0.66)):
        cyl(mb, (0, 0, z0), (0, 0, z1), 0.165, "M_Trim", 12)
    cyl(mb, (0, 0, 0), (0, 0, 0.06), 0.36, "M_Joint", 16)
    # lampião + canecas
    cyl(mb, (0, 0, 0.765), (0, 0, 0.79), 0.055, "M_Joint", 8)
    cyl(mb, (0, 0, 0.79), (0, 0, 0.9), 0.042, "M_Light", 8)
    cyl(mb, (0, 0, 0.9), (0, 0, 0.925), 0.058, "M_Joint", 8)
    for p in circle_pts(0.03, 4):
        cyl(mb, (p[0], p[1], 0.79), (p[0], p[1], 0.9), 0.006, "M_Joint", 4)
    for a in (0.6, 2.4):
        x, y = 0.2 * math.cos(a), 0.2 * math.sin(a)
        cyl(mb, (x, y, 0.765), (x, y, 0.85), 0.035, "M_Metal", 10)
    # 4 banquetas
    for k in range(4):
        st = MB()
        guarded(st, -0.2, -0.2, 0, 0.2, 0.2, 0.42, g=0.06, t=0.01)
        box(st, -0.19, -0.19, 0.42, 0.19, 0.19, 0.48, "M_Fabric")
        seam_h(st, -0.18, 0.18, -0.2, 0.33)
        handle_h(st, 0, -0.2, 0.2, 0.12)
        a = math.radians(45 + 90 * k)
        m4 = Matrix.Translation((0.8 * math.cos(a), 0.8 * math.sin(a), 0)) @ Matrix.Rotation(a + math.pi / 2, 4, "Z")
        mb.extend(st, m4)
    return mb, dict(sectors=0, slot="center", layer="cheio", width=2.12)


def circle_pts(r, n):
    return [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n)) for i in range(n)]


# ---------------------------------------------------------------- 7. terminal de parede (1 setor, alto)
def terminal_parede():
    """Camada 'alto' (z >= 1,26 m): divide o setor com um item 'baixo' (ex.: a bancada)."""
    mb = MB()
    W = 1.0
    yf = backer(mb, W, 1.27, 1.96, 0.015, "M_Joint")
    y = yf - 0.07
    zc = 1.62
    box(mb, -0.48, yf, zc - 0.31, 0.48, y, zc + 0.31, "M_Trim")
    box(mb, -0.43, y, zc - 0.26, 0.43, y - 0.004, zc + 0.26, "M_Joint")
    ys = y - 0.006
    # conteúdo da tela: domo em hexágono, barras e linhas (ciano)
    hx, hz = -0.2, zc + 0.03
    for i in range(6):
        a0, a1 = math.radians(60 * i + 30), math.radians(60 * i + 90)
        p0 = Vector((hx + 0.13 * math.cos(a0), ys, hz + 0.13 * math.sin(a0)))
        p1 = Vector((hx + 0.13 * math.cos(a1), ys, hz + 0.13 * math.sin(a1)))
        cyl(mb, p0, p1, 0.008, "M_Screen", 4)
    for dz in (-0.04, 0.02):
        cbox(mb, hx, ys, hz + dz, 0.2, 0.004, 0.01, "M_Screen")
    cbox(mb, hx, ys, hz, 0.01, 0.004, 0.22, "M_Screen")
    for k, h in enumerate((0.05, 0.09, 0.07, 0.12, 0.1)):
        box(mb, -0.38 + k * 0.05, ys, zc - 0.22, -0.35 + k * 0.05, ys - 0.004, zc - 0.22 + h, "M_Screen")
    for k, w in enumerate((0.26, 0.2, 0.24, 0.14)):
        box(mb, 0.1, ys, zc + 0.16 - k * 0.07, 0.1 + w, ys - 0.004, zc + 0.175 - k * 0.07, "M_Screen")
    box(mb, 0.1, ys, zc - 0.2, 0.36, ys - 0.004, zc - 0.1, "M_Screen")
    box(mb, -0.08, y, zc + 0.275, 0.08, y - 0.008, zc + 0.295, "M_Screen")       # LED de status
    for x in (-0.45, 0.45):
        for z in (zc - 0.28, zc + 0.28):
            cbox(mb, x, y - 0.006, z, 0.025, 0.012, 0.025, "M_Joint")
    pipe(mb, [(0.36, yf - 0.03, zc + 0.31), (0.36, yf - 0.03, 1.97)], 0.02, "M_Metal")
    return mb, dict(sectors=1, slot="wall", layer="alto", width=W, back_z=(1.27, 1.96))


# ---------------------------------------------------------------- 8. caixa de armazenamento (anel)
def caixa_armazenamento():
    mb = MB()
    a, b, h = 0.45, 0.3, 0.5
    guarded(mb, -a, -b, 0.04, a, b, h, g=0.08, t=0.012)
    box(mb, -a + 0.03, -b + 0.03, 0, a - 0.03, b - 0.03, 0.04, "M_Joint")
    box(mb, -a - 0.01, -b - 0.01, h, a + 0.01, b + 0.01, h + 0.06, "M_Panel")  # tampa
    seam_h(mb, -a, a, -b, h - 0.005)
    for z in (0.14, 0.4):
        box(mb, -a - 0.005, -b - 0.005, z - 0.015, a + 0.005, b + 0.005, z + 0.015, "M_Joint")  # cintas
    for x in (-0.22, 0.22):
        box(mb, x - 0.035, -b - 0.012, h - 0.1, x + 0.035, -b, h + 0.03, "M_Trim")             # travas
        box(mb, x - 0.02, -b - 0.006, h + 0.06, x + 0.02, b + 0.006, h + 0.075, "M_Joint")      # cinta da tampa
    for s in (-1, 1):
        box(mb, s * a, -0.1, 0.3, s * (a + 0.03), 0.1, 0.33, "M_Trim")                          # alças
    led(mb, 0, -b, 0.27, 0.05)
    return mb, dict(sectors=0, slot="ring", layer="cheio", width=2 * a)


# ---------------------------------------------------------------- 9. computador de comando (2 setores, D30)
def screen_panel(mb, x, y, zc, w, h, ang=0.0, content="globo"):
    """Monitor em pé: moldura laranja + tela escura + desenho ciano. Gira `ang` (rad) em torno do eixo Z em x."""
    m4 = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(ang, 4, "Z")
    box(mb, -w / 2 - 0.03, 0.0, zc - h / 2 - 0.03, w / 2 + 0.03, 0.05, zc + h / 2 + 0.03, "M_Trim", m4)
    box(mb, -w / 2, -0.004, zc - h / 2, w / 2, 0.0, zc + h / 2, "M_Joint", m4)
    s = -0.008
    if content == "globo":  # Terra (disco) + órbita tracejada + cápsula/foguete — pedidos e pouso
        r = h * 0.3
        gx = -w * 0.2
        C.prism(mb, m4 @ Matrix.Translation((gx, -0.0042, zc)) @ Matrix.Rotation(math.pi / 2, 4, "X"),
              circle_pts(r, 16), 0.0, 0.0015, "M_Glass")
        for i in range(16):
            a0, a1 = 2 * math.pi * i / 16, 2 * math.pi * (i + 1) / 16
            p0 = Vector((gx + r * math.cos(a0), s, zc + r * math.sin(a0)))
            p1 = Vector((gx + r * math.cos(a1), s, zc + r * math.sin(a1)))
            cyl(mb, m4 @ p0, m4 @ p1, 0.007, "M_Screen", 4)
        for i in range(0, 24, 2):
            a = 2 * math.pi * i / 24
            cbox(mb, gx + 1.65 * r * math.cos(a), s, zc + 0.7 * r * math.sin(a), 0.035, 0.004, 0.016, "M_Screen", m4)
        cbox(mb, gx + 1.65 * r, s - 0.002, zc, 0.05, 0.004, 0.05, "M_Fruit", m4)
        for k, f in enumerate((0.34, 0.26, 0.3, 0.18, 0.28)):
            box(mb, w * 0.1, s, zc + h * 0.3 - k * 0.075, w * (0.1 + f), s - 0.004,
                zc + h * 0.3 - k * 0.075 + 0.02, "M_Screen", m4)
    elif content == "barras":
        for k, hh in enumerate((0.3, 0.5, 0.42, 0.7, 0.55)):
            x0 = -w * 0.38 + k * w * 0.15
            box(mb, x0, s, zc - h * 0.38, x0 + w * 0.09, s - 0.004, zc - h * 0.38 + hh * h * 0.7, "M_Screen", m4)
    else:  # lista
        for k in range(6):
            box(mb, -w * 0.4, s, zc + h * 0.35 - k * h * 0.13, w * (-0.1 + 0.18 * ((k * 7) % 3)), s - 0.004,
                zc + h * 0.35 - k * h * 0.13 + 0.016, "M_Screen", m4)


def computador_comando():
    """Console de comando (D30): único lugar para falar com a Terra — pedidos, pouso (foguete ↔ pad) e envios.
    Mesa de console com tampo inclinado de controles, 3 telas (a do meio maior) e luminária. Camada 'cheio'."""
    mb = MB()
    W = 2.6
    yf = backer(mb, W, 0, 1.9, 0.03)
    cap_top(mb, W, 1.9, 0.03)
    box(mb, -1.2, yf, 1.82, 1.2, yf - 0.05, 1.86, "M_Light")
    box(mb, -1.22, yf, 1.86, 1.22, yf - 0.08, 1.9, "M_Joint")
    D = 0.78
    yb = yf - D
    # corpo do console: dois gaveteiros + vão das pernas
    for xa, xb in ((-1.25, -0.45), (0.45, 1.25)):
        guarded(mb, xa, yf - 0.02, 0.06, xb, yb + 0.08, 0.76, top=False)
        box(mb, xa + 0.02, yf - 0.02, 0, xb - 0.02, yb + 0.12, 0.06, "M_Joint")
        louvers(mb, xa + 0.15, xb - 0.15, yb + 0.08, 0.16)
        seam_h(mb, xa + 0.03, xb - 0.03, yb + 0.08, 0.5)
        handle_h(mb, (xa + xb) / 2, yb + 0.08, 0.62, 0.24)
    box(mb, -0.45, yf, 0.06, 0.45, yf - 0.05, 0.76, "M_Joint")
    box(mb, -0.45, yf - 0.02, 0.62, 0.45, yb + 0.1, 0.76, "M_Panel")
    # tampo plano atrás + tampo inclinado de controles na frente (borda laranja)
    box(mb, -1.3, yf, 0.76, 1.3, yb + 0.36, 0.8, "M_Panel")
    tilt = Matrix.Translation((0, yb + 0.36, 0.8)) @ Matrix.Rotation(math.radians(14), 4, "X")
    box(mb, -1.3, -0.42, -0.06, 1.3, 0.0, 0.0, "M_Panel", tilt)
    box(mb, -1.3, -0.44, -0.07, 1.3, -0.42, 0.01, "M_Trim", tilt)
    box(mb, -1.0, -0.36, 0.0, 1.0, -0.06, 0.008, "M_Joint", tilt)               # painel escuro de teclas
    for i in range(22):
        for j in range(3):
            if (i + j) % 5 == 0:
                mat = "M_Fruit"
            elif (i * 3 + j) % 4 == 0:
                mat = "M_Screen"
            else:
                mat = "M_Metal"
            cbox(mb, -0.82 + i * 0.078, -0.3 + j * 0.08, 0.016, 0.05, 0.05, 0.016, mat, tilt)
    for x in (-0.82, 0.82):  # manches/joysticks
        p = tilt @ Vector((x * 1.12, -0.2, 0.0))
        cyl(mb, p, p + Vector((0, 0, 0.05)), 0.05, "M_Joint", 10)
        cyl(mb, p + Vector((0, 0, 0.05)), p + Vector((0, -0.02, 0.17)), 0.018, "M_Metal", 6)
        ico(mb, p + Vector((0, -0.02, 0.19)), 0.03, "M_Trim", 1)
    # 3 telas: a do meio grande (Terra/órbita), as laterais anguladas
    ys = yf - 0.12
    box(mb, -0.08, yf, 0.8, 0.08, ys + 0.02, 1.0, "M_Joint")
    screen_panel(mb, 0.0, ys, 1.32, 1.0, 0.6, 0.0, "globo")
    for sg, cont in ((-1, "barras"), (1, "lista")):
        x = sg * 0.86
        box(mb, x - 0.05, yf, 0.8, x + 0.05, ys + 0.06, 1.0, "M_Joint")
        screen_panel(mb, x, ys + 0.05, 1.28, 0.62, 0.48, -sg * math.radians(22), cont)
    # microfone de pescoço flexível (canal com a Terra)
    mp = [Vector((0.6, yb + 0.42, 0.8)), Vector((0.6, yb + 0.4, 0.9)), Vector((0.56, yb + 0.33, 0.98))]
    cyl(mb, mp[0] - Vector((0, 0, 0.01)), mp[0] + Vector((0, 0, 0.02)), 0.04, "M_Joint", 8)
    pipe(mb, mp, 0.008, "M_Metal", 6)
    ico(mb, mp[-1], 0.022, "M_Joint", 1, (1, 1.6, 1))
    # LEDs de status + canaleta de cabos até o teto
    for x in (-0.3, 0.0, 0.3):
        led(mb, x, ys - 0.01, 1.7, 0.06)
    pipe(mb, [(1.18, yf - 0.03, 0.8), (1.18, yf - 0.03, 1.82)], 0.022, "M_Metal")
    pipe(mb, [(-1.18, yf - 0.03, 0.8), (-1.18, yf - 0.03, 1.82)], 0.022, "M_Metal")
    return mb, dict(sectors=2, slot="wall", layer="cheio", width=W, back_z=(0, 1.93))


ITEMS = {
    "beliche": beliche,
    "armario_pessoal": armario_pessoal,
    "bancada_lab": bancada_lab,
    "estante_hidroponia": estante_hidroponia,
    "estacao_traje": estacao_traje,
    "mesa_refeicao": mesa_refeicao,
    "terminal_parede": terminal_parede,
    "caixa_armazenamento": caixa_armazenamento,
    "computador_comando": computador_comando,
}


def make_item(item_id):
    """Cria <id> (empty raiz com as propriedades) > <id>_Mesh + Socket_Mount. Devolve (raiz, malha, meta)."""
    mb, meta = ITEMS[item_id]()
    ob = mb.build(item_id + "_Mesh")
    C.finish_mesh(ob)
    root = bpy.data.objects.new(item_id, None)
    root.empty_display_type = "PLAIN_AXES"
    bpy.context.scene.collection.objects.link(root)
    ob.parent = root
    sock = bpy.data.objects.new("Socket_Mount", None)
    sock.empty_display_type = "ARROWS"
    sock.empty_display_size = 0.3
    sock.parent = root
    bpy.context.scene.collection.objects.link(sock)
    bb = [Vector(c) for c in ob.bound_box]
    meta.update(depth=round(-min(v.y for v in bb), 3), height=round(max(v.z for v in bb), 3), triangles=C.tri_count(ob))
    for k in ("sectors", "slot", "layer"):
        root[k] = meta[k]
        ob[k] = meta[k]
    root["item_id"] = item_id
    if meta["slot"] == "wall":
        root["r_back"] = round(C.R_BACK, 4)
    return root, ob, meta


def export_all(fbx=False):
    os.makedirs(C.BLEND_DIR, exist_ok=True)
    os.makedirs(C.FBX_DIR, exist_ok=True)
    rows = []
    for item_id in ITEMS:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.context.scene.unit_settings.system = "METRIC"
        C.make_materials()
        root, ob, meta = make_item(item_id)
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(C.BLEND_DIR, item_id + ".blend"))
        if fbx:
            bpy.ops.export_scene.fbx(
                filepath=os.path.join(C.FBX_DIR, item_id + ".fbx"), use_selection=False,
                object_types={"EMPTY", "MESH"}, use_custom_props=True,
                apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL",
                axis_forward="-Z", axis_up="Y", bake_space_transform=False,
                use_mesh_modifiers=True, mesh_smooth_type="FACE", use_tspace=False,
                add_leaf_bones=False, bake_anim=False, path_mode="STRIP")
        rows.append((item_id, meta))
    print("\n[moveis] item                 tris  setores slot    camada  larg  prof  alt")
    for item_id, m in rows:
        print(f"[moveis] {item_id:20s} {m['triangles']:5d}  {m['sectors']:7d} {m['slot']:7s} {m['layer']:6s}"
              f" {m['width']:5.2f} {m['depth']:5.2f} {m['height']:5.2f}")
        assert m["triangles"] <= 4000, item_id
        if m["slot"] == "wall":
            assert m["height"] <= C.MAX_WALL_ITEM_H + 1e-6, item_id


if __name__ == "__main__":
    export_all(fbx="--" in sys.argv and "fbx" in sys.argv[sys.argv.index("--"):])
