"""Robô único (D39, conceito design/veiculos/robo-unico-v1/), estação de recarga de parede e fundação de parede (D29).

Uso (da raiz do repo; blender = "C:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe"):
    blender -b --python ferramentas/blender/robos.py                       # todas as peças, só .blend (+ conferência da doca)
    blender -b --python ferramentas/blender/robos.py -- robo               # só algumas
    blender -b --python ferramentas/blender/render_robos.py -- v1          # renders (GPU)
Versão final (FBX + máscara): preparar_texturas.py -- robo estacao_robos fundacao_parede

Peças (convenções de veiculos.py: metros, +Z pra cima, frente = −Y, esquerda = +X, origem no chão):
- robo (Veiculos, Art/Veiculos/robo.fbx): o robô que faz tudo (constrói, entrega, limpa, repara, carrega). ~1,73 m.
  Track_L/Track_R (esteiras, pivô no centro; rolar a UV de M_Tyre). Waist (cintura: gira em Z, pivô no topo do chassi;
  leva tronco, mochila e braços). Head (filho de Waist, pivô no pescoço: gira em Z e inclina em X).
  Arm_L/Arm_R (ombro, giram em X) → Fore_L/Fore_R (cotovelo, X) → Hand_L/Hand_R (punho, X). A garra da mão esquerda
  é fixa; na direita, Tool_Gripper / Tool_Welder / Tool_Brush (filhos de Hand_R, pivô no encaixe da ferramenta):
  mostrar só uma (o FBX sai com as 3 visíveis). Empties filhos de Waist: Socket_Charge (tomada da mochila, +Z pra
  fora) e Carry_Point (centro da carga entre as garras na pose de repouso; +Z = frente, +Y = cima).
- estacao_robos (Base): caixa de parede compacta + ChargeArm (braço do plugue, gira em X no cubo; dobra pra cima
  quando livre). Costas no plano Y = 0, frente −Y, origem no chão no centro das costas.
  Socket_Mount (origem; +Z = +Y, pra dentro da parede: casa com o Socket_Face da fundação de parede pela regra
  M_peça = M_alvo · RotY(180°) · M_socket⁻¹). Socket_Dock (no chão, origem do robô docado; +Z = frente do robô).
  Socket_Plug (ponta do plugue; com o robô em Socket_Dock, cai no Socket_Charge dele — conferido em check_dock()).
- fundacao_parede (Fabrica): fundação vertical 4 m × 3 m × 0,4 m; Legs separado (pés niveladores);
  Socket_W/E (meio das bordas laterais), Socket_Top (meio do topo), Socket_Face (meio da face −Y, no chão, +Z = −Y).
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fabrica as FB  # noqa: E402
import kit_comum as K  # noqa: E402
import veiculos as V  # noqa: E402
from fabrica import F, bblk, beam, blk, cyl  # noqa: E402
from kit_comum import MB, UP, bolt, box, circle, frame, prism, rect, ring, tri_report  # noqa: E402
from veiculos import Veh, loft3  # noqa: E402

SAIDA = os.path.join(K.SAIDA, "robos")
T = Matrix.Translation
X, Y = Vector((1, 0, 0)), Vector((0, 1, 0))
reset_scene = V.reset_scene

# ---------------------------------------------------------------- medidas do robô (usadas também pela estação)
WAIST_Z = 0.56                 # topo do chassi = pivô da cintura
CHARGE = Vector((0.0, 0.40, 1.16))   # tomada da mochila (Socket_Charge)
DOCK_Y = -1.0                  # Socket_Dock da estação: o robô fica 1 m à frente da parede
SHOULDER = Vector((0.37, 0.0, 1.27))


def octo(w, d, c, z, y=0.0):
    """Seção octogonal (cantos chanfrados) no plano XY, para os lofts do tronco/cabeça."""
    h, e = w / 2, d / 2
    return [(-h + c, y - e, z), (h - c, y - e, z), (h, y - e + c, z), (h, y + e - c, z),
            (h - c, y + e, z), (-h + c, y + e, z), (-h, y + e - c, z), (-h, y - e + c, z)]


def seg_box(mb, p0, p1, w, d, mat, b=0.02):
    """Caixa chanfrada ao longo do segmento p0→p1 (braços); w em X, d no outro eixo."""
    p0, p1 = Vector(p0), Vector(p1)
    bblk(mb, -d / 2, d / 2, -w / 2, w / 2, 0.0, (p1 - p0).length, mat, b, fr=frame(p0, p1 - p0, X))


def robot_track(m, name, xc, y0, y1, r, w):
    """Esteira pequena: correia (M_Tyre) + garras, rodas motrizes laranja e tampa lateral bege com cubos laranja."""
    tm = MB()
    L, lift, N = y1 - y0, 0.035, 44
    per = 2 * L + 2 * math.pi * r
    pts = []
    for i in range(N):
        s = per * i / N
        if s < L:
            p, n = Vector((0, y0 + s, 0)), Vector((0, 0, -1))
        elif s < L + math.pi * r:
            a = (s - L) / r
            p, n = Vector((0, y1 + r * math.sin(a), r - r * math.cos(a))), Vector((0, math.sin(a), -math.cos(a)))
        elif s < 2 * L + math.pi * r:
            p, n = Vector((0, y1 - (s - L - math.pi * r), 2 * r)), Vector((0, 0, 1))
        else:
            a = (s - 2 * L - math.pi * r) / r
            p, n = Vector((0, y0 - r * math.sin(a), r + r * math.cos(a))), Vector((0, -math.sin(a), math.cos(a)))
        pts.append((p + Vector((xc, 0, lift)), n))
    verts = []
    for p, n in pts:
        verts += [p - X * w / 2, p + X * w / 2, p + X * w / 2 - n * 0.04, p - X * w / 2 - n * 0.04]
    faces = [[i * 4 + k, i * 4 + (k + 1) % 4, ((i + 1) % N) * 4 + (k + 1) % 4, ((i + 1) % N) * 4 + k]
             for i in range(N) for k in range(4)]
    tm.add(verts, faces, "M_Tyre")
    for i, (p, n) in enumerate(pts):
        if i % 2 == 0:
            box(tm, frame(p, n, X), 0.05, w + 0.01, -0.005, lift, "M_Tyre")
    zc = r + lift
    for y in (y0, y1):   # rodas motrizes
        cyl(tm, (xc - w * 0.4, y, zc), (xc + w * 0.4, y, zc), r - 0.045, "M_Trim", n=16)
    for y in (y0 + L / 3, y0 + 2 * L / 3):   # roletes de baixo
        cyl(tm, (xc - w * 0.38, y, lift + 0.085), (xc + w * 0.38, y, lift + 0.085), 0.05, "M_Joint", n=10)
    sg = 1 if xc > 0 else -1
    xo = xc + sg * (w / 2 + 0.004)
    bblk(tm, *sorted((xo, xo + sg * 0.03)), y0 - 0.02, y1 + 0.02, lift + 0.08, lift + 2 * r - 0.06, "M_Panel", 0.012)
    for y in (y0, y1):   # cubos laranja das pontas
        cyl(tm, (xo + sg * 0.03, y, zc), (xo + sg * 0.055, y, zc), r * 0.62, "M_Trim", n=16)
        cyl(tm, (xo + sg * 0.055, y, zc), (xo + sg * 0.07, y, zc), r * 0.22, "M_Joint", n=10)
    m.part(name, tm, (xc, (y0 + y1) / 2, zc))


def gripper(mb, fr, k=1.0):
    """Garra de 2 dedos laranja (abre em X local), presa no Z = 0 do frame `fr` (Z = ao longo da mão)."""
    bblk(mb, -0.07 * k, 0.07 * k, -0.045 * k, 0.045 * k, -0.01 * k, 0.03 * k, "M_Joint", 0.01, fr=fr)
    for sx in (-1, 1):
        a = fr @ Vector((sx * 0.05 * k, 0, 0.0))
        cyl(mb, a - fr.col[1].xyz * 0.04 * k, a + fr.col[1].xyz * 0.04 * k, 0.026 * k, "M_Joint", n=10)
        pts = [fr @ Vector((sx * x * k, 0, z * k)) for x, z in ((0.05, 0.0), (0.1, 0.08), (0.095, 0.15), (0.05, 0.2))]
        for p, q in zip(pts, pts[1:]):
            seg_box(mb, p, q, 0.07 * k, 0.04 * k, "M_Trim", 0.012)
        seg_box(mb, pts[-1], fr @ Vector((sx * 0.022 * k, 0, 0.215 * k)), 0.06 * k, 0.03 * k, "M_Joint", 0.008)


def arm(m, sg, tools):
    """Braço completo de um lado (sg = +1 esquerda/+X, −1 direita/−X) na pose de repouso (garras à frente)."""
    s = "L" if sg > 0 else "R"
    sh = Vector((sg * SHOULDER.x, SHOULDER.y, SHOULDER.z))
    a1, a2 = math.radians(12), math.radians(42)
    d1 = Vector((0, -math.sin(a1), -math.cos(a1)))
    el = sh + d1 * 0.29
    d2 = Vector((0, -math.sin(a2), -math.cos(a2)))
    wr = el + d2 * 0.27
    # ombro + braço
    am = MB()
    cyl(am, sh - X * sg * 0.08, sh + X * sg * 0.02, 0.075, "M_Joint", n=14)
    bblk(am, *sorted((sh.x + sg * 0.01, sh.x + sg * 0.12)), -0.1, 0.1, sh.z - 0.07, sh.z + 0.1, "M_Trim", 0.035)
    bblk(am, *sorted((sh.x + sg * 0.0, sh.x + sg * 0.11)), -0.085, 0.085, sh.z - 0.12, sh.z - 0.06, "M_Panel", 0.02)
    cyl(am, sh + X * sg * 0.05, el + X * sg * 0.05, 0.04, "M_Joint", n=10)          # atuador
    seg_box(am, sh + d1 * 0.08 + X * sg * 0.05, sh + d1 * 0.25 + X * sg * 0.05, 0.15, 0.15, "M_Panel", 0.03)
    ring(am, frame(sh + d1 * 0.12 + X * sg * 0.05, d1), 0.072, 0.08, -0.012, 0.012, "M_Trim", segs=12)
    cyl(am, sh + d1 * 0.06 + X * sg * 0.0, el + X * sg * 0.0, 0.012, "M_Tyre", n=6)    # mangueira
    m.part(f"Arm_{s}", am, sh)
    # cotovelo + antebraço
    fm = MB()
    ex = el + X * sg * 0.05
    cyl(fm, ex - X * 0.075, ex + X * 0.075, 0.065, "M_Joint", n=14)
    seg_box(fm, ex + d2 * 0.05, ex + d2 * 0.2, 0.17, 0.17, "M_Panel", 0.035)
    seg_box(fm, ex + d2 * 0.19, ex + d2 * 0.25, 0.16, 0.16, "M_Trim", 0.015)
    prism(fm, frame(ex + d2 * 0.12 + Vector((0, -math.cos(a2), math.sin(a2))) * 0.086, Vector((0, -math.cos(a2), math.sin(a2))), d2),
          rect(0.05, 0.09), 0.0, 0.006, "M_Glass")
    m.part(f"Fore_{s}", fm, ex, parent=f"Arm_{s}")
    # punho + mão
    wx = wr + X * sg * 0.05
    hm = MB()
    fr = frame(wx, d2, X)          # Z = ao longo da mão
    cyl(hm, wx - d2 * 0.01, wx + d2 * 0.05, 0.05, "M_Joint", n=12)
    bblk(hm, -0.055, 0.055, -0.05, 0.05, 0.05, 0.12, "M_Joint", 0.015, fr=frame(wx, d2, UP))
    prism(hm, frame(wx + d2 * 0.085 + Vector((0, -math.cos(a2), math.sin(a2))) * 0.05, Vector((0, -math.cos(a2), math.sin(a2))), d2),
          rect(0.06, 0.018), 0.0, 0.006, "M_Glass")
    tool_at = wx + d2 * 0.12
    if not tools:
        gripper(hm, frame(tool_at, d2, UP))
    m.part(f"Hand_{s}", hm, wx, parent=f"Fore_{s}")
    if tools:
        tf = frame(tool_at, d2, UP)
        g = MB()
        gripper(g, tf)
        m.part("Tool_Gripper", g, tool_at, parent=f"Hand_{s}")
        w = MB()   # maçarico de solda
        prism(w, tf, circle(0.045, 12), 0.0, 0.05, "M_Panel")
        prism(w, tf, circle(0.05, 12), 0.04, 0.06, "M_Trim")
        prism(w, tf, circle(0.032, 10), 0.06, 0.13, "M_Joint")
        lathe_cone(w, tf, 0.13, 0.22, 0.026, 0.008, "M_Metal")
        prism(w, tf, circle(0.008, 6), 0.22, 0.25, "M_Trim")
        m.part("Tool_Welder", w, tool_at, parent=f"Hand_{s}")
        b = MB()   # escova chata (painéis solares)
        prism(b, tf, circle(0.035, 10), 0.0, 0.05, "M_Joint")
        bblk(b, -0.13, 0.13, -0.04, 0.04, 0.05, 0.1, "M_Panel", 0.012, fr=tf)
        bblk(b, -0.135, 0.135, -0.045, 0.045, 0.085, 0.105, "M_Trim", 0.006, fr=tf)
        for i in range(9):
            x = -0.115 + 0.23 * i / 8
            for yy in (-0.02, 0.02):
                prism(b, tf @ T((x, yy, 0.0)), circle(0.012, 5), 0.105, 0.17, "M_Bristle")
        m.part("Tool_Brush", b, tool_at, parent=f"Hand_{s}")
    return wr + d2 * 0.25


def lathe_cone(mb, fr, z0, z1, r0, r1, mat, n=12):
    K.lathe(mb, [(0.0, z0), (r0, z0), (r1, z1), (0.0, z1)], mat, segs=n, fr=fr)


# ---------------------------------------------------------------- 1. robô único
def build_robo():
    m = Veh("robo")
    mb = m.body
    # esteiras
    for s, sg in V.SIDES:
        robot_track(m, f"Track_{s}", sg * 0.27, -0.25, 0.25, 0.16, 0.15)
    # chassi (base baixa entre as esteiras) + para-lamas
    V.loftY(mb, [(-0.4, V.cs(0.34, 0.16, 0.46, 0.03, 0.07)), (-0.35, V.cs(0.38, 0.12, WAIST_Z, 0.03, 0.08)),
                 (0.32, V.cs(0.38, 0.12, WAIST_Z, 0.03, 0.08)), (0.37, V.cs(0.34, 0.16, 0.5, 0.03, 0.07))], "M_Panel")
    for sg in (1, -1):
        bblk(mb, *sorted((sg * 0.17, sg * 0.36)), -0.42, 0.4, 0.37, 0.43, "M_Panel", 0.015)
        blk(mb, *sorted((sg * 0.355, sg * 0.37)), -0.4, 0.38, 0.38, 0.42, "M_Trim")
        bblk(mb, *sorted((sg * 0.15, sg * 0.21)), -0.41, -0.36, 0.14, 0.5, "M_Trim", 0.01)   # cantoneiras da frente
        bblk(mb, *sorted((sg * 0.15, sg * 0.21)), 0.33, 0.38, 0.16, 0.5, "M_Trim", 0.01)
        V.side_bolts(m, sg * 0.36, -0.36, 0.34, 0.405, 3, sg)
    m.strip((0, -0.4, 0.42), (0, -1, 0), 0.2, 0.035)
    FB.louver(mb, F(0, -0.385, 0.27, (0, -1, 0)), 0.2, 0.1, 3)
    m.strip((0, 0.375, 0.44), (0, 1, 0), 0.16, 0.03)
    cyl(mb, (0, 0, WAIST_Z - 0.02), (0, 0, WAIST_Z + 0.01), 0.22, "M_Joint", n=20)
    # cintura + tronco + mochila (tudo em Waist)
    w = MB()
    cyl(w, (0, 0, WAIST_Z + 0.01), (0, 0, WAIST_Z + 0.07), 0.18, "M_Joint", n=20)
    ring(w, T((0, 0, 0)), 0.18, 0.19, WAIST_Z + 0.05, WAIST_Z + 0.07, "M_Trim", segs=20)
    cyl(w, (0, 0, WAIST_Z + 0.07), (0, 0, 0.86), 0.1, "M_Joint", n=14)
    for z in (0.66, 0.72, 0.78):
        ring(w, T((0, 0, 0)), 0.1, 0.122, z - 0.015, z + 0.015, "M_Metal", segs=14)
    for sg in (1, -1):   # mangueiras da cintura
        pts = [Vector((sg * 0.14, 0.04, WAIST_Z + 0.07)), Vector((sg * 0.19, 0.02, 0.7)), Vector((sg * 0.15, -0.02, 0.86))]
        for p, q in zip(pts, pts[1:]):
            cyl(w, p, q, 0.016, "M_Tyre", n=6)
    loft3(w, [octo(0.32, 0.24, 0.06, 0.82), octo(0.5, 0.34, 0.09, 0.9), octo(0.6, 0.38, 0.1, 1.2),
              octo(0.56, 0.34, 0.1, 1.34), octo(0.36, 0.26, 0.07, 1.4)], "M_Panel")
    hexa = [(-0.16, 0.0), (-0.1, -0.12), (0.1, -0.12), (0.16, 0.0), (0.1, 0.12), (-0.1, 0.12)]
    fr = F(0, -0.186, 1.06, (0, -1, 0))
    prism(w, fr, hexa, -0.01, 0.014, "M_Joint")
    prism(w, fr @ T((0, 0.07, 0)), rect(0.12, 0.022), 0.014, 0.02, "M_Glass")
    FB.louver(w, fr @ T((0, -0.04, 0.014)), 0.12, 0.07, 3)
    for sg in (1, -1):   # faixas laranja nas laterais do peito e colar
        prism(w, F(sg * 0.296, 0.0, 1.05, (sg, 0, 0)), rect(0.2, 0.24), -0.005, 0.01, "M_Trim")
        prism(w, F(sg * 0.3, 0.0, 1.05, (sg, 0, 0)), rect(0.12, 0.16), 0.01, 0.016, "M_Panel")
    ring(w, T((0, 0, 0)), 0.1, 0.16, 1.39, 1.42, "M_Trim", segs=16)
    cyl(w, (0, 0, 1.4), (0, 0, 1.5), 0.055, "M_Joint", n=10)
    # mochila: bateria + tomada de recarga + alça
    bblk(w, -0.19, 0.19, 0.16, CHARGE.y - 0.02, 0.92, 1.44, "M_Panel", 0.03)
    for sg in (1, -1):
        bblk(w, *sorted((sg * 0.185, sg * 0.2)), 0.24, 0.3, 0.96, 1.4, "M_Joint", 0.005)
        prism(w, F(sg * 0.19, 0.27, 1.18, (sg, 0, 0)), circle(0.04, 12), 0.008, 0.016, "M_Glass")
        bblk(w, *sorted((sg * 0.12, sg * 0.19)), CHARGE.y - 0.03, CHARGE.y - 0.005, 1.36, 1.43, "M_Trim", 0.008)
        bblk(w, *sorted((sg * 0.12, sg * 0.19)), CHARGE.y - 0.03, CHARGE.y - 0.005, 0.93, 1.0, "M_Trim", 0.008)
    for x in (-0.1, 0.1):
        cyl(w, (x, 0.28, 1.44), (x, 0.28, 1.5), 0.012, "M_Joint", n=6)
    cyl(w, (-0.1, 0.28, 1.5), (0.1, 0.28, 1.5), 0.014, "M_Trim", n=6)
    cf = F(*CHARGE, (0, 1, 0))
    prism(w, cf, circle(0.075, 16), -0.03, 0.0, "M_Joint")
    ring(w, cf, 0.06, 0.08, -0.005, 0.012, "M_Trim", segs=16)
    ring(w, cf, 0.035, 0.048, -0.002, 0.006, "M_Charge", segs=16)
    prism(w, cf, circle(0.03, 10), -0.01, 0.002, "M_Joint")
    for z in (1.0, 1.32):
        prism(w, F(0, CHARGE.y - 0.02, z, (0, 1, 0)), rect(0.18, 0.02), 0.0, 0.008, "M_Glass")
    for x in (-0.15, 0.15):
        for z in (0.97, 1.39):
            bolt(m.bolts, Vector((x, CHARGE.y - 0.02, z)), Y, r=0.012, h=0.008)
    m.part("Waist", w, (0, 0, WAIST_Z))
    # cabeça de sensores (visor ciano, sem rosto)
    hd = MB()
    nz = 1.46
    loft3(hd, [octo(0.32, 0.26, 0.06, 1.49, 0.0), octo(0.44, 0.32, 0.08, 1.52, -0.01), octo(0.46, 0.34, 0.1, 1.63, -0.01),
               octo(0.42, 0.3, 0.1, 1.7, 0.0), octo(0.28, 0.2, 0.07, 1.73, 0.01)], "M_Panel")
    cyl(hd, (0, 0, nz), (0, 0, 1.5), 0.07, "M_Joint", n=12)
    vf = F(0, -0.183, 1.6, (0, -1, 0))
    prism(hd, vf, FB.cham(0.4, 0.12, 0.05), -0.03, 0.01, "M_Window")
    prism(hd, vf @ T((-0.03, 0, 0)), rect(0.2, 0.018), 0.01, 0.014, "M_Glass")
    for x, z, r in ((0.15, 1.618, 0.024), (0.15, 1.572, 0.017)):   # lentes (dentro do visor, à esquerda do robô)
        cyl(hd, (x, -0.19, z), (x, -0.2, z), r + 0.007, "M_Joint", n=10)
        cyl(hd, (x, -0.2, z), (x, -0.203, z), r, "M_Glass", n=10)
    for sg in (1, -1):
        cyl(hd, (sg * 0.225, 0.0, 1.6), (sg * 0.24, 0.0, 1.6), 0.05, "M_Joint", n=12)
        cyl(hd, (sg * 0.24, 0.0, 1.6), (sg * 0.245, 0.0, 1.6), 0.025, "M_Trim", n=10)
    bblk(hd, -0.12, 0.12, -0.05, 0.12, 1.72, 1.745, "M_Joint", 0.008)
    m.part("Head", hd, (0, 0, nz), parent="Waist")
    # braços (filhos da cintura)
    tips = []
    for sg in (1, -1):
        tips.append(arm(m, sg, tools=sg < 0))
    # reparenta os braços na cintura (o arm() os cria soltos)
    m.parts = [(n, mbb, M, "Waist" if n in ("Arm_L", "Arm_R") else p) for n, mbb, M, p in m.parts]
    carry = (tips[0] + tips[1]) / 2
    m.emp("Socket_Charge", tuple(CHARGE), (0, 1, 0))
    m.emp("Carry_Point", tuple(carry), (0, -1, 0))
    root = m.done()
    bpy.context.view_layer.update()
    kids = {o.name.split(".")[0]: o for o in root.children_recursive}
    for n in ("Socket_Charge", "Carry_Point"):
        e = kids[n]
        mw = e.matrix_world.copy()
        e.parent = kids["Waist"]
        e.matrix_world = mw
    return root


# ---------------------------------------------------------------- 2. estação de recarga (parede)
def build_estacao():
    m = Veh("estacao_robos")
    mb = m.body
    z0, z1, zc = 0.86, 1.42, CHARGE.z
    plug_y = DOCK_Y + CHARGE.y          # onde fica a tomada do robô docado
    # placa de fixação clara + caixa escura com moldura laranja
    bblk(mb, -0.33, 0.33, -0.025, 0.0, z0 - 0.06, z1 + 0.06, "M_Panel", 0.01)
    bblk(mb, -0.27, 0.27, -0.2, -0.02, z0, z1, "M_Joint", 0.025)
    for sx in (-1, 1):
        for sz in (-1, 1):
            x, z = sx * 0.27, (z1 if sz > 0 else z0)
            bblk(mb, *sorted((x, x - sx * 0.1)), -0.215, -0.03, *sorted((z, z - sz * 0.035)), "M_Trim", 0.006)
            bblk(mb, *sorted((x, x - sx * 0.035)), -0.215, -0.03, *sorted((z, z - sz * 0.12)), "M_Trim", 0.006)
            bolt(m.bolts, Vector((sx * 0.3, -0.025, z + sz * 0.03)), -Y, r=0.014, h=0.008)
    for z in (z1 - 0.07, z1 - 0.11):   # luzes ciano
        m.strip((-0.06, -0.2, z), (0, -1, 0), 0.2, 0.018)
    m.strip((-0.205, -0.2, zc - 0.05), (0, -1, 0), 0.018, 0.2)
    FB.louver(mb, F(0.06, -0.2, z0 + 0.1, (0, -1, 0)), 0.22, 0.08, 3)
    FB.screen(mb, F(0.14, -0.2, z1 - 0.09, (0, -1, 0)), 0.09, 0.05)
    # cubo do braço (cilindro com anel ciano)
    cyl(mb, (0, -0.2, zc), (0, -0.25, zc), 0.085, "M_Metal", n=16)
    ring(mb, F(0, -0.2, zc, (0, -1, 0)), 0.09, 0.12, 0.0, 0.02, "M_Trim", segs=16)
    ring(mb, F(0, -0.25, zc, (0, -1, 0)), 0.07, 0.09, -0.004, 0.006, "M_Glass", segs=16)
    # conduítes até o chão (abraçadeiras laranja)
    for x in (-0.16, 0.16):
        cyl(mb, (x, -0.05, z0), (x, -0.05, 0.02), 0.025, "M_Joint", n=8)
        cyl(mb, (x, -0.05, 0.02), (x, -0.05, 0.0), 0.04, "M_Joint", n=8)
        for z in (0.25, 0.6):
            ring(mb, T((x, -0.05, 0)), 0.024, 0.034, z - 0.02, z + 0.02, "M_Trim", segs=8)
    # braço do plugue: telescópico, gira em X no cubo
    piv = Vector((0, -0.25, zc))
    am = MB()
    cyl(am, piv - X * 0.06, piv + X * 0.06, 0.05, "M_Joint", n=12)
    cyl(am, piv, Vector((0, -0.45, zc)), 0.045, "M_Metal", n=12)
    ring(am, F(0, -0.3, zc, (0, -1, 0)), 0.044, 0.056, -0.015, 0.015, "M_Glass", segs=12)
    ring(am, F(0, -0.38, zc, (0, -1, 0)), 0.039, 0.05, -0.02, 0.02, "M_Trim", segs=12)
    cyl(am, Vector((0, -0.45, zc)), Vector((0, plug_y + 0.05, zc)), 0.03, "M_Metal", n=12)
    cyl(am, Vector((0, plug_y + 0.06, zc)), Vector((0, plug_y + 0.012, zc)), 0.045, "M_Joint", n=12)
    ring(am, F(0, plug_y + 0.012, zc, (0, -1, 0)), 0.03, 0.045, -0.012, 0.0, "M_Charge", segs=12)
    cyl(am, Vector((0, plug_y + 0.012, zc)), Vector((0, plug_y, zc)), 0.026, "M_Metal", n=10)
    m.part("ChargeArm", am, piv)
    m.emp("Socket_Plug", (0, plug_y, zc), (0, -1, 0))
    m.emp("Socket_Mount", (0, 0, 0), (0, 1, 0))
    m.emp("Socket_Dock", (0, DOCK_Y, 0), (0, -1, 0))
    return m.done()


def check_dock():
    """Robô em Socket_Dock (frente = +Z do socket) → a tomada dele cai no Socket_Plug; estação no Socket_Face da
    fundação de parede (regra de encaixe) → costas na face, frente pra fora. Erro → AssertionError."""
    reset_scene()
    st, rb, wall = build_estacao(), build_robo(), build_fundacao_parede()
    bpy.context.view_layer.update()

    def get(root, n):
        return next(o for o in root.children_recursive if o.name.split(".")[0] == n)
    dock = get(st, "Socket_Dock").matrix_world
    rb.matrix_world = dock @ frame(Vector(), -Y).inverted()   # frente do robô (−Y local) = +Z do socket
    bpy.context.view_layer.update()
    d = (get(rb, "Socket_Charge").matrix_world.translation - get(st, "Socket_Plug").matrix_world.translation).length
    assert d < 0.01, f"plugue a {d:.3f} m da tomada"
    snap = get(wall, "Socket_Face").matrix_world @ Matrix.Rotation(math.pi, 4, "Y") @ get(st, "Socket_Mount").matrix_world.inverted()
    st.matrix_world = snap
    bpy.context.view_layer.update()
    fwd = (snap.to_3x3() @ Vector((0, -1, 0)))
    assert fwd.y < -0.99 and abs(snap.translation.y + 0.2) < 1e-4, f"estação na parede: frente {fwd}, {snap.translation}"
    print(f"[robos] doca OK: plugue a {d * 1000:.1f} mm da tomada; estação encaixa no Socket_Face de frente pra fora")


# ---------------------------------------------------------------- 4. fundação de parede
WALL_W, WALL_T, WALL_TOP, SILL_TOP = 4.0, 0.4, 3.0, 0.45


def build_fundacao_parede():
    m = Veh("fundacao_parede")
    mb = m.body
    h, t = WALL_W / 2, WALL_T / 2
    # soleira (sapata) larga + escoras diagonais atrás (+Y)
    bblk(mb, -h, h, -t, 0.7, 0.2, SILL_TOP, "M_Joint", 0.03)
    blk(mb, -h, h, t, 0.7, SILL_TOP - 0.04, SILL_TOP + 0.01, "M_Trim")
    # painel: miolo escuro, moldura clara e faixas laranja nas bordas
    bblk(mb, -h, h, -t, t, SILL_TOP, WALL_TOP, "M_Panel", 0.03)
    for sx in (-1, 1):
        blk(mb, sx * (h - 0.12) - 0.1, sx * (h - 0.12) + 0.1, -t - 0.012, t + 0.012, SILL_TOP, WALL_TOP, "M_Joint")
        blk(mb, *sorted((sx * h, sx * (h + 0.012))), -t + 0.04, t - 0.04, SILL_TOP + 0.1, WALL_TOP - 0.1, "M_Trim")
    blk(mb, -h, h, -t - 0.012, t + 0.012, WALL_TOP - 0.1, WALL_TOP, "M_Trim")
    for x in (-1.0, 0.0, 1.0):  # emendas verticais
        for sy in (-1, 1):
            blk(mb, x - 0.02, x + 0.02, *sorted((sy * t, sy * (t + 0.01))), SILL_TOP + 0.05, WALL_TOP - 0.1, "M_Joint")
    # face −Y: grade de pontos de fixação (placas aparafusadas) + faixa de luz no rodapé
    for x in (-1.5, -0.5, 0.5, 1.5):
        for z in (1.0, 1.8, 2.5):
            fr = F(x, -t, z, (0, -1, 0))
            prism(mb, fr, rect(0.3, 0.3), 0.0, 0.02, "M_Metal")
            for q in ((-0.1, -0.1), (0.1, -0.1), (0.1, 0.1), (-0.1, 0.1)):
                bolt(m.bolts, fr @ Vector((q[0], q[1], 0.02)), Vector((0, -1, 0)), r=0.02, h=0.012)
    for x in (-1.2, 1.2):
        box(mb, F(x, -t, 0.32, (0, -1, 0)), 0.5, 0.05, 0.0, 0.02, "M_Light")
    FB.bolt_line(m.bolts, (-h + 0.2, -t - 0.002, 0.4), (h - 0.2, -t - 0.002, 0.4), 8, (0, -1, 0))
    # escoras (+Y) da soleira até o meio da parede
    for x in (-1.4, 0.0, 1.4):
        beam(mb, (x, 0.66, SILL_TOP), (x, t, 1.9), 0.14, 0.12, "M_Trim", up=X)
        bblk(mb, x - 0.12, x + 0.12, t, t + 0.06, 1.75, 2.0, "M_Joint", 0.01)
    # conduíte de cabo na face de trás (energia segue pela parede, como nas fundações)
    cyl(mb, (-h + 0.1, t + 0.06, 2.75), (h - 0.1, t + 0.06, 2.75), 0.04, "M_Dark", n=8)
    # pés niveladores (objeto separado)
    legs = MB()
    for x in (-1.7, -0.6, 0.6, 1.7):
        for y in (-0.05, 0.5):
            blk(legs, x - 0.12, x + 0.12, y - 0.12, y + 0.12, 0.16, 0.2, "M_Joint")
            prism(legs, T((x, y, 0)), circle(0.08, 10), 0.08, 0.16, "M_Joint")
            prism(legs, T((x, y, 0)), circle(0.095, 10), 0.1, 0.14, "M_Trim")
            prism(legs, T((x, y, 0)), circle(0.14, 10), 0.0, 0.04, "M_Metal")
            prism(legs, T((x, y, 0)), circle(0.04, 8), 0.04, 0.08, "M_Metal")
    m.ready.append(legs.build("Legs", merge=False))
    zm = (SILL_TOP + WALL_TOP) / 2
    m.sockets += [("Socket_W", frame(Vector((-h, 0, zm)), -X)), ("Socket_E", frame(Vector((h, 0, zm)), X)),
                  ("Socket_Top", frame(Vector((0, 0, WALL_TOP)), UP, Y)),
                  ("Socket_Face", frame(Vector((0, -t, 0)), -Y))]   # no chão, rente à face: Socket_Mount da estação
    return m.done("Wall")


PIECES = {
    "robo": build_robo,
    "estacao_robos": build_estacao,
    "fundacao_parede": build_fundacao_parede,
}
ART_GROUP = {"robo": "Veiculos", "estacao_robos": "Base", "fundacao_parede": "Fabrica"}
BUDGET = {"robo": 12000, "estacao_robos": 3000, "fundacao_parede": 4000}


def build(name):
    return PIECES[name]()


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    names = [a for a in args if a in PIECES] or list(PIECES)
    rows = []
    for name in names:
        reset_scene()
        root = build(name)
        tris, per = tri_report(name, [o for o in root.children_recursive if o.type == "MESH"])
        rows.append((name, tris, per))
        K.export(os.path.join(SAIDA, name + ".blend"), None)
    print("\n[robos] resumo de triângulos")
    for n, t, per in rows:
        print(f"   {n:20s} {t:6d} ({'OK' if t <= BUDGET[n] else 'ACIMA DE ' + str(BUDGET[n])})  "
              + "  ".join(f"{k}={v}" for k, v in sorted(per.items())))
    if "robo" in names and "estacao_robos" in names:
        check_dock()


if __name__ == "__main__":
    main()
