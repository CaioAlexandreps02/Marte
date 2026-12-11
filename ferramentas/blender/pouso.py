"""Pouso (D30): cápsula de suprimentos pousada e pad de pouso com pilar de controle — modelagem procedural.

Uso (da raiz do repo; blender = "C:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe"):
    blender -b --python ferramentas/blender/pouso.py                          # as duas peças, só .blend
    blender -b --python ferramentas/blender/pouso.py -- render v1             # renders rápidos (GPU, poucas amostras)
    blender -b --python ferramentas/blender/pouso.py -- render v4 final       # renders finais
    blender -b --python ferramentas/blender/pouso.py -- render foguete v1     # renders do foguete de carga
Versão final (FBX + máscaras): preparar_texturas.py -- capsula_suprimentos pad_pouso foguete_carga (usa PIECES/ART_GROUP).

Conceitos: design/veiculos/foguete-v1/fog_04..07 (cápsula, aprovada) e foguete-v2/fog2_04_pad_controle.jpg (pad).
Convenções (iguais aos veículos): metros, +Z pra cima, frente = −Y, esquerda = +X, origem no chão.
- Cápsula: objetos Body, Door_L (+X) / Door_R (−X) com pivô na dobradiça, eixo Z local ao longo dela
  (ângulo POSITIVO abre as duas pra fora), Crate_1..4 (caixas da carga, pivô no centro da base; sumir ao
  descarregar). Empty Socket_Unload no chão em frente à porta (+Z pra fora, −Y).
- Pad: Body (laje octogonal 24 m entre faces = 6 células de 4 m, topo a PAD_TOP), Lights (luzes ciano da borda),
  ControlPillar (console, pivô na base, frente local −Y) com o empty Socket_Console na tela (+Z pra fora).
  Socket_Power (D40): tomada de energia na lateral do pilar (caixinha faz parte do ControlPillar), +Z pra fora.
  Empty Socket_Land no centro do topo (+Z pra cima): onde o foguete apoia.
  Suporte de serviço na borda −Y: entradas In_1 / Out_1 / Fuel_In (1,0 m acima do topo, viradas pra −Y), dutos e o
  braço Umbilical_Arm (pivô na dobradiça, + recolhe ≈ 40°) com Dock_In/Dock_Out/Dock_Fuel (filhos do braço) sobre os
  engates do foguete pousado.
"""
import math
import os
import sys
from types import SimpleNamespace

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fabrica as FB  # noqa: E402
import kit_comum as K  # noqa: E402
import veiculos as V  # noqa: E402
from fabrica import F, bblk, beam, blk, cyl  # noqa: E402
from kit_comum import MATS, MB, UP, circle, frame, lathe, lin, principled, prism, ring, tri_report  # noqa: E402

SAIDA = os.path.join(K.SAIDA, "pouso")
FBX_DIR = os.path.join(K.ROOT, "Unity", "Assets", "Art", "Pouso")
OUT = os.path.join(K.ROOT, "design", "veiculos", "modelos")
T = Matrix.Translation
OCT = math.pi / 8          # fase do octógono: faces viradas para ±X/±Y
COS = math.cos(OCT)        # apótema / raio


def reset_scene():
    V.reset_scene()
    MATS["M_Concrete"] = principled("M_Concrete", lin("55555A"), 0.9, noise=0.12, ao=0.5)
    MATS["M_PortFuel"] = principled("M_PortFuel", lin("5E8F32"), 0.4, metal=0.2, noise=0.05)   # engate de metano
    return MATS


def ring_pts(r, z):
    return [Vector((x, y, z)) for x, y in circle(r, 8, OCT)]


def face_frame(r, z, k):
    """Frame no centro da face k (face entre os vértices k e k+1, centrada em 45°·(k+1)) do octógono r na altura z."""
    a = math.radians(45 * (k + 1))
    d = Vector((math.cos(a), math.sin(a), 0))
    return F(*(d * r * COS + Vector((0, 0, z))), d)


# ---------------------------------------------------------------- cápsula
CAP_RINGS = [(1.40, 0.50, "M_Dark"), (1.86, 0.70, "M_Dark"), (1.95, 0.80, "M_Dark"), (1.95, 1.12, "M_Panel"),
             (1.62, 2.60, "M_Panel"), (0.98, 3.08, "M_Trim"), (0.80, 3.14, None)]
DOOR_BAND = 3              # faixa bege (anel 3 → 4); face da frente = k 5 (−Y)
FRONT = 5
S0, S1, T0, T1 = 0.08, 0.92, 0.02, 0.88   # vão da porta em coordenadas da face (s ao longo, t pra cima)
BAY_Y = -0.35               # fundo do compartimento de carga


def build_capsula():
    m = V.Veh("capsula_suprimentos")
    mb = m.body
    rings = [ring_pts(r, z) for r, z, _ in CAP_RINGS]
    a, b = rings[DOOR_BAND], rings[DOOR_BAND + 1]

    def P(s, t):
        return a[FRONT].lerp(a[FRONT + 1], s).lerp(b[FRONT].lerp(b[FRONT + 1], s), t)

    # casco: faixas do perfil; a face da frente da faixa bege vira uma moldura 3×3 sem o meio (vão da porta)
    for i in range(len(rings) - 1):
        mat = CAP_RINGS[i][2]
        for k in range(8):
            j = (k + 1) % 8
            if i == DOOR_BAND and k == FRONT:
                S, Tt = (0, S0, S1, 1), (0, T0, T1, 1)
                for u in range(3):
                    for v in range(3):
                        if (u, v) != (1, 1):
                            mb.add([P(S[u], Tt[v]), P(S[u + 1], Tt[v]), P(S[u + 1], Tt[v + 1]), P(S[u], Tt[v + 1])],
                                   [[0, 1, 2, 3]], mat)
                continue
            mb.add([rings[i][k], rings[i][j], rings[i + 1][j], rings[i + 1][k]], [[0, 1, 2, 3]], mat)
    mb.add(rings[0], [list(range(7, -1, -1))], "M_Dark")
    mb.add(rings[-1], [list(range(8))], "M_Joint")
    # compartimento de carga: túnel do vão até o fundo (normais pra dentro do compartimento)
    c00, c10, c11, c01 = P(S0, T0), P(S1, T0), P(S1, T1), P(S0, T1)
    bk = [Vector((p.x, BAY_Y, p.z)) for p in (c00, c10, c11, c01)]
    b00, b10, b11, b01 = bk
    for quad in ((c00, c10, b10, b00), (c10, c11, b11, b10), (c11, c01, b01, b11), (c01, c00, b00, b01),
                 (b00, b10, b11, b01)):
        mb.add(list(quad), [[0, 1, 2, 3]], "M_Joint")
    n = (c10 - c00).cross(c01 - c00).normalized()       # normal da face da frente (pra fora, −Y)
    if n.y > 0:
        n = -n
    # moldura escura + laranja em volta do vão
    for p, q in ((c00, c10), (c10, c11), (c11, c01), (c01, c00)):
        d = (q - p).normalized()
        beam(mb, p - d * 0.08, q + d * 0.08, 0.14, 0.05, "M_Joint", up=n)
    # prateleira e piso do compartimento
    zf = c00.z
    zs = zf + 0.55
    tz = (zs - c00.z) / (c01.z - c00.z)
    xs = c10.lerp(c11, tz).x - 0.02
    ys = c00.lerp(c01, tz).y + 0.05
    blk(mb, -xs, xs, ys, BAY_Y, zs - 0.04, zs, "M_Metal")
    for sx in (-1, 1):
        blk(mb, sx * xs - 0.03 * sx - 0.02, sx * xs - 0.03 * sx + 0.02, BAY_Y - 0.06, BAY_Y, zf, zs, "M_Trim")
    m.strip((0, BAY_Y - 0.005, zs + 0.5), (0, -1, 0), 0.5, 0.03)
    zc_ = c01.z - 0.005                                  # luminária no teto do compartimento
    blk(mb, -0.3, 0.3, c01.y + 0.15, BAY_Y - 0.1, zc_ - 0.03, zc_, "M_Light")
    # caixas (pivô no centro da base)
    crates = [(-0.28, zf + 0.002, 0.46, 0.42), (0.28, zf + 0.002, 0.46, 0.42), (-0.22, zs, 0.36, 0.36), (0.22, zs, 0.36, 0.36)]
    for i, (x, z, w, h) in enumerate(crates, 1):
        cm = MB()
        y = BAY_Y - 0.06 - 0.24
        V.crate(cm, (x, y, z), w, 0.42, h)
        FB.screen(cm, F(x, y - 0.212, z + h * 0.62, (0, -1, 0)), w * 0.4, 0.04)
        m.part(f"Crate_{i}", cm, (x, y, z))
    # portas (2 folhas; pivô na dobradiça, Z local ao longo dela: a do −X aponta pra baixo → as duas abrem com +)
    gap = 0.008
    for name, s_in, s_hinge, p0, p1 in (("Door_L", 0.5 + gap, S1, c10, c11), ("Door_R", 0.5 - gap, S0, c01, c00)):
        dm = MB()
        pts = [P(s_in, T0 + 0.004), P(s_hinge, T0 + 0.004), P(s_hinge, T1 - 0.004), P(s_in, T1 - 0.004)]
        V.loft3(dm, [[p - n * 0.05 for p in pts], [p + n * 0.025 for p in pts]], "M_Panel")
        c = sum(pts, Vector()) / 4
        up = (pts[3] - pts[0]).normalized()
        side = (pts[1] - pts[0]).normalized()
        fr = frame(c + n * 0.025, n, up)
        # vinco, divisas laranja (os "chevrons" do conceito), puxador e grade pequena
        sg = 1 if name == "Door_L" else -1
        for dz in (-0.18, 0.18):
            prism(dm, fr @ T((sg * 0.08, dz, 0)) @ Matrix.Rotation(math.radians(sg * 25 * (1 if dz > 0 else -1)), 4, "Z"),
                  FB.cham(0.3, 0.07, 0.02), 0.0, 0.012, "M_Trim")
        prism(dm, fr @ T((0, -0.45, 0)), FB.cham(0.3, 0.12, 0.03), 0.0, 0.01, "M_Joint")
        cyl(dm, c + n * 0.03 - side * 0.17 + up * 0.05, c + n * 0.03 - side * 0.17 - up * 0.15, 0.018, "M_Metal", n=6)
        piv = frame(p0, p1 - p0, n)
        m.part(name, dm, piv)
        # dobradiças no casco
        for t in (0.2, 0.8):
            h = p0.lerp(p1, t)
            cyl(mb, h - (p1 - p0).normalized() * 0.07, h + (p1 - p0).normalized() * 0.07, 0.035, "M_Metal", n=8)
    # cintas laranja nas 8 arestas das 2 faixas bege e anel laranja no pé delas
    for k, (p, q) in ((k, pq) for k in range(8) for pq in ((a[k], b[k]), (b[k], rings[DOOR_BAND + 2][k]))):
        out = Vector((p.x, p.y, 0)).normalized()
        beam(mb, p + out * 0.02, q + out * 0.02, 0.2, 0.07, "M_Trim", up=out)
        FB.bolt_line(m.bolts, p + out * 0.06 + (q - p) * 0.05, q + out * 0.06 - (q - p) * 0.05, 5, out, r=0.018)
    rz = Matrix.Rotation(OCT, 4, "Z")
    lathe(mb, [(1.93, 1.08), (2.0, 1.08), (2.0, 1.16), (1.93, 1.16)], "M_Trim", segs=8, closed=True, fr=rz)
    lathe(mb, [(1.9, 0.78), (1.97, 0.78), (1.97, 0.84), (1.9, 0.84)], "M_Joint", segs=8, closed=True, fr=rz)
    # faixas ciano: acima da porta, nas faces laterais e diagonais
    zc = 2.62
    tc = (zc - a[0].z) / (b[0].z - a[0].z)
    m.strip(P(0.5, tc) + n * 0.005, n, 0.6, 0.06)
    for k in (0, 2, 4, 6, 3, 7):
        rr = 1.95 + (1.62 - 1.95) * 0.6
        z = 1.12 + (2.6 - 1.12) * 0.6
        fr = face_frame(rr, z, k)
        if k in (3, 7):
            m.strip(fr.translation, fr.col[2].xyz, 0.5, 0.06)
        else:
            m.strip(fr.translation, fr.col[2].xyz, 0.06, 0.32)
    # grades nas faces de trás/lados da saia escura e da faixa bege
    for k in range(8):
        if k == FRONT:
            continue
        FB.louver(mb, face_frame(1.95, 0.97, k), 0.62, 0.16, 3)
        if k in (1, 3, 7):
            fr = face_frame(1.95 + (1.62 - 1.95) * 0.2, 1.12 + 1.48 * 0.2, k)
            FB.louver(mb, fr, 0.45, 0.14, 3)
        FB.bolt_line(m.bolts, *(face_frame(1.97, 0.9, k) @ Vector((x, 0, 0)) for x in (-0.6, 0.6)), 4,
                     face_frame(1.97, 0.9, k).col[2].xyz, r=0.018)
    # topo: tambor escuro com grades, anel laranja, tampa e 2 antenas
    lathe(mb, [(0.62, 3.1), (0.62, 3.36)], "M_Joint", segs=8, fr=rz)
    lathe(mb, [(0.62, 3.36), (0.68, 3.36), (0.68, 3.42), (0.5, 3.46), (0.3, 3.5), (0.0, 3.51)], "M_Dark", segs=8, fr=rz)
    for k in range(0, 8, 2):
        FB.louver(mb, face_frame(0.62, 3.23, k), 0.22, 0.1, 2)
    for k in (1, 3, 5, 7):  # olhais de içamento (paraquedas)
        a_ = math.radians(45 * k + 22.5)
        p = Vector((0.68 * math.cos(a_), 0.68 * math.sin(a_), 3.05))
        bblk(mb, p.x - 0.06, p.x + 0.06, p.y - 0.06, p.y + 0.06, 3.05, 3.44, "M_Trim", 0.015)
    V.antenna(mb, (-0.25, 0.2, 3.48), 0.35, r=0.012)
    V.antenna(mb, (0.25, 0.2, 3.48), 0.28, r=0.012)
    # bocais de frenagem (diagonais) e 4 pernas com sapata (cardeais)
    for k in range(4):
        ad = math.radians(45 + 90 * k)
        p = Vector((1.15 * math.cos(ad), 1.15 * math.sin(ad), 0.5))
        lathe(mb, [(0.1, 0.02), (0.13, -0.04), (0.2, -0.2), (0.17, -0.2), (0.08, -0.03)], "M_Metal", segs=12, closed=True,
              fr=T(p))
        cyl(mb, p + Vector((0, 0, -0.04)), p + Vector((0, 0, 0.05)), 0.14, "M_Joint", n=12)
    for k in range(4):
        ad = math.radians(90 * k)
        d = Vector((math.cos(ad), math.sin(ad), 0))
        top, foot = d * 1.42 + Vector((0, 0, 0.68)), d * 1.82 + Vector((0, 0, 0.2))
        ax = foot - top
        cyl(mb, top - ax * 0.12, top + ax * 0.5, 0.13, "M_Joint", n=10)
        ring(mb, frame(top + ax * 0.42, ax), 0.12, 0.145, -0.04, 0.04, "M_Trim", segs=10)
        cyl(mb, top + ax * 0.5, foot, 0.075, "M_Metal", n=10)
        cyl(mb, d * 1.25 + Vector((0, 0, 0.5)), foot + Vector((0, 0, 0.05)) - d * 0.05, 0.045, "M_Metal", n=8)
        lathe(mb, [(0.0, 0.0), (0.34, 0.0), (0.34, 0.08), (0.24, 0.13), (0.1, 0.16), (0.0, 0.16)], "M_Metal", segs=14,
              fr=T(Vector((foot.x, foot.y, 0))))
        cyl(mb, Vector((foot.x, foot.y, 0.12)), foot + Vector((0, 0, 0.05)), 0.09, "M_Joint", n=10)
    m.emp("Socket_Unload", (0, -2.7, 0), (0, -1, 0))
    return m.done()


# ---------------------------------------------------------------- pad
PAD_A = 12.0               # apótema: 24 m entre faces (6 células de 4 m)
PAD_TOP = 0.3
PORT_Z_PAD = 1.0           # entradas do suporte: 1,0 m acima do topo do pad (= TUBE_Z das máquinas)


def oct_span(c, A):
    """Meia-largura do octógono de apótema A na linha x = c (ou y = c)."""
    return min(A, A * math.sqrt(2) - abs(c))


def build_pad():
    m = V.Veh("pad_pouso")
    mb = m.body
    R = PAD_A / COS
    # laje: borda chanfrada enterrando 0,2 m (encosta em terreno irregular)
    secs = [(R + 0.45, -0.2), (R + 0.3, 0.0), (R + 0.12, PAD_TOP - 0.06), (R, PAD_TOP)]
    V.loft3(mb, [ring_pts(r, z) for r, z in secs], "M_Concrete")
    # placas: juntas escuras a cada 4 m
    zj = PAD_TOP + 0.004
    for c in (-8, -4, 0, 4, 8):
        h = oct_span(c, PAD_A) - 0.15
        blk(mb, c - 0.04, c + 0.04, -h, h, PAD_TOP - 0.01, zj, "M_Joint")
        blk(mb, -h, h, c - 0.04, c + 0.04, PAD_TOP - 0.01, zj, "M_Joint")
    # faixa escura da borda + parafusos nos cruzamentos
    rz = Matrix.Rotation(OCT, 4, "Z")
    lathe(mb, [(R - 0.75, zj), (R - 0.55, zj)], "M_Joint", segs=8, fr=rz)
    for x in (-8, -4, 0, 4, 8):
        for y in (-8, -4, 0, 4, 8):
            if abs(x) + abs(y) < PAD_A * math.sqrt(2) - 1.0 and max(abs(x), abs(y)) < PAD_A - 1:
                for dx, dy in ((0.25, 0.25), (-0.25, -0.25)):
                    K.bolt(m.bolts, Vector((x + dx, y + dy, PAD_TOP)), UP, r=0.06, h=0.03, mat="M_Metal")
    # marcações laranja tracejadas: octógono interno (apótema 8,6 m) com cantos em L
    Ai = 8.6
    pi_ = ring_pts(Ai / COS, PAD_TOP)
    for k in range(8):
        p, q = pi_[k], pi_[(k + 1) % 8]
        L = (q - p).length
        d = (q - p).normalized()
        nd = 5
        for i in range(nd):
            t0, t1 = (i + 0.2) / nd, (i + 0.8) / nd
            beam(mb, p + d * L * t0, p + d * L * t1, 0.3, 0.025, "M_Trim", up=UP)
    # alvo central: anel laranja fino + cruz
    ring(mb, Matrix.Identity(4), 2.6, 2.85, PAD_TOP - 0.01, PAD_TOP + 0.012, "M_Trim", segs=32)
    for d in ((1, 0), (0, 1)):
        dv = Vector((*d, 0))
        for s in (-1, 1):
            beam(mb, dv * s * 3.2 + Vector((0, 0, PAD_TOP)), dv * s * 4.4 + Vector((0, 0, PAD_TOP)), 0.3, 0.024, "M_Trim", up=UP)
    # luzes ciano embutidas na borda (2 por face) + nicho escuro
    lm = MB()
    po = ring_pts(R - 0.32, PAD_TOP)
    for k in range(8):
        p, q = po[k], po[(k + 1) % 8]
        for t in (0.17, 0.5, 0.83):
            c = p.lerp(q, t)
            d = (q - p).normalized()
            beam(mb, c - d * 0.42, c + d * 0.42, 0.26, 0.03, "M_Joint", up=UP)
            beam(lm, c - d * 0.32, c + d * 0.32, 0.12, 0.045, "M_Glass", up=UP)
    m.part("Lights", lm, (0, 0, PAD_TOP))
    # pilar de controle: na borda da diagonal frente-direita, tela virada pra fora do pad
    ang = math.radians(-45)
    out = Vector((math.cos(ang), math.sin(ang), 0))
    base = out * (PAD_A - 1.25) + Vector((0, 0, PAD_TOP))
    Mp = T(base) @ Matrix.Rotation(ang + math.pi / 2, 4, "Z")   # −Y local = out (tela pra fora)
    pm = MB()
    bblk(pm, -0.45, 0.45, -0.35, 0.35, 0.0, 0.1, "M_Joint", 0.03)
    FB.cabinet(SimpleNamespace(body=pm, bolts=pm), -0.32, 0.32, -0.24, 0.24, 0.1, 1.15)
    # cabeça inclinada com a tela
    bblk(pm, -0.36, 0.36, -0.36, 0.26, 1.1, 1.22, "M_Panel", 0.03)
    tilt = Matrix.Rotation(math.radians(30), 4, "X")
    hf = T((0, -0.1, 1.24)) @ tilt
    bblk(pm, -0.36, 0.36, -0.28, 0.28, -0.02, 0.06, "M_Panel", 0.02, fr=hf)
    FB.screen(pm, hf @ T((0, 0.02, 0.06)), 0.5, 0.3)
    for sx in (-1, 1):
        prism(pm, F(sx * 0.2, -0.245, 0.65, (0, -1, 0)), K.rect(0.04, 0.6), -0.01, 0.02, "M_Glass")
        blk(pm, sx * 0.33 - 0.03, sx * 0.33 + 0.03, -0.26, 0.26, 1.05, 1.1, "M_Trim")
    # 3 alavancas na frente da cabeça
    for i, x in enumerate((-0.16, 0.0, 0.16)):
        p0 = Vector((x, -0.34, 1.0))
        cyl(pm, p0 - Vector((0, 0.0, 0.03)), p0 + Vector((0, -0.05, 0.03)), 0.035, "M_Joint", n=8)
        tip = p0 + Vector((0, -0.08, 0.2 + 0.03 * i))
        cyl(pm, p0, tip, 0.014, "M_Metal", n=6)
        cyl(pm, tip, tip + Vector((0, 0, 0.06)), 0.03, "M_Trim", n=8)
    FB.louver(pm, F(0, -0.245, 0.35, (0, -1, 0)), 0.36, 0.2, 3)
    V.antenna(pm, (0.22, 0.14, 1.2), 0.55, r=0.015)
    pwr = K.power_socket(pm, (0.32, 0.0, 0.85), (1, 0, 0))   # tomada da rede (D40) na lateral do pilar
    pm.v = [Mp @ v for v in pm.v]
    m.part("ControlPillar", pm, Mp)
    m.sockets.append(("Socket_Power", Mp @ pwr))
    scr = Mp @ hf @ T((0, 0.02, 0.1))
    m.sockets.append(("Socket_Console", scr))
    m.sockets.append(("Socket_Land", T((0, 0, PAD_TOP))))
    service_tower(m)
    root = m.done()
    # Dock_* seguem o braço: reparenta mantendo a posição de mundo
    bpy.context.view_layer.update()
    arm = next(o for o in root.children if o.name == "Umbilical_Arm")
    for e in [o for o in root.children if o.name.startswith("Dock_")]:
        mw = e.matrix_world.copy()
        e.parent = arm
        e.matrix_basis = arm.matrix_world.inverted() @ mw
    return root


# suporte de serviço na borda da frente (−Y) do pad, alinhado com a baía do foguete pousado (foguete = Socket_Land)
TW_Y0, TW_Y1 = -11.55, -10.2        # gabinete das entradas
TW_PORT_Y = -11.8                   # face das entradas (anel saliente 0,24 m)
TW_HINGE = (-10.4, 11.4)            # (y, z) da dobradiça do braço
TW_PORTS = (("In_1", -3.4, "M_PortIn", "Dock_In", -1), ("Out_1", 0.0, "M_PortOut", "Dock_Out", 0),
            ("Fuel_In", 3.4, "M_PortFuel", "Dock_Fuel", 1))   # Dock_* em x = ±PORT_DX, y = PORT_Y, z = PORT_Z


def solid_port(m, name, pos, d, mat):
    """Porta no padrão de fabrica.Mach.port (sólido), mas com o material do anel escolhido (verde do metano)."""
    fr = frame(Vector(pos), Vector(d))
    prism(m.body, fr, circle(0.6, 24), -0.24, -0.15, "M_Joint", inner=circle(0.3, 24))
    prism(m.body, fr, circle(0.56, 24), -0.15, 0.0, mat, inner=circle(0.31, 24))
    prism(m.body, fr, circle(0.32, 24), -0.15, -0.07, "M_Joint")
    for q in circle(0.47, 10, math.pi / 10):
        K.bolt(m.bolts, fr @ Vector((q[0], q[1], 0.0)), Vector(d), r=0.024, h=0.016)
    m.sockets.append((name, fr))


def service_tower(m):
    """Torre baixa de serviço: 3 entradas a 1,0 m do topo do pad (In_1 azul, Out_1 laranja, Fuel_In verde, viradas
    para fora do pad, −Y) → 3 dutos coloridos sobem → braço umbilical `Umbilical_Arm` (pivô na dobradiça, Z local = −X;
    ângulo POSITIVO recolhe, ≈ 40° = cabeça recuada ~2 m) com Dock_In/Dock_Out/Dock_Fuel na ponta, sobre os engates
    do foguete (+Z apontando para o foguete, +Y pra cima)."""
    mb = m.body
    z0 = PAD_TOP
    zp = z0 + PORT_Z_PAD
    yh, zh = TW_HINGE
    # gabinete bege com moldura escura, cinta laranja e luz ciano
    bblk(mb, -5.2, 5.2, TW_Y0, TW_Y1, z0, z0 + 2.5, "M_Panel", 0.08)
    bblk(mb, -5.3, 5.3, TW_Y0 - 0.05, TW_Y1 + 0.05, z0, z0 + 0.25, "M_Joint", 0.04)
    bblk(mb, -5.3, 5.3, TW_Y0 - 0.05, TW_Y1 + 0.05, z0 + 2.3, z0 + 2.6, "M_Trim", 0.04)
    m.strip((0, TW_Y0 - 0.01, z0 + 2.0), (0, -1, 0), 2.4, 0.16)
    for x in (-1.7, 1.7):
        FB.louver(mb, F(x, TW_Y0, z0 + 1.95, (0, -1, 0)), 0.9, 0.35, 2)
    # colunas, viga de cima e mãos-francesas da dobradiça
    for sx in (-1, 1):
        bblk(mb, sx * 4.75 - 0.3, sx * 4.75 + 0.3, -11.3, -10.7, z0 + 2.6, zh + 0.6, "M_Dark", 0.06)
        blk(mb, sx * 4.75 - 0.32, sx * 4.75 + 0.32, -11.32, -10.68, z0 + 4.6, z0 + 4.9, "M_Trim")
        m.strip((sx * 4.75, -11.31, z0 + 6.2), (0, -1, 0), 0.14, 1.4)
        bblk(mb, sx * 4.75 - 0.25, sx * 4.75 + 0.25, -10.9, yh + 0.1, zh - 0.35, zh + 0.35, "M_Joint", 0.05)
    bblk(mb, -5.1, 5.1, -11.35, -10.65, zh + 0.3, zh + 0.9, "M_Dark", 0.06)
    for x in (-4.4, 4.4):
        cyl(mb, Vector((x - 0.3, yh, zh)), Vector((x + 0.3, yh, zh)), 0.22, "M_Metal", n=12)
    # entradas + dutos verticais coloridos com braçadeiras
    for name, x, mat, _, _ in TW_PORTS:
        solid_port(m, name, (x, TW_PORT_Y, zp), (0, -1, 0), mat)
        top = Vector((x, -11.0, zh))
        cyl(mb, Vector((x, -11.0, z0 + 2.5)), top, 0.2, mat, n=12)
        cyl(mb, top, Vector((x, yh, zh)), 0.2, mat, n=12)
        for z in (z0 + 3.3, z0 + 5.0, z0 + 6.7, z0 + 8.4, z0 + 10.1):
            ring(mb, T((x, -11.0, 0)), 0.19, 0.27, z - 0.08, z + 0.08, "M_Joint", segs=12)
        ring(mb, T((x, -11.0, 0)), 0.19, 0.3, z0 + 2.5, z0 + 2.75, "M_Joint", segs=12)
    for x in (-4.75, 4.75):
        blk(mb, x - 0.32, x + 0.32, -11.32, -10.68, z0 + 8.2, z0 + 8.5, "M_Trim")
    # braço umbilical (estendido, encostando nos engates do foguete pousado: foguete na origem do Socket_Land)
    am = MB()
    hinge = Vector((0, yh, zh))
    zd = z0 + PORT_Z
    head_y0, head_y1 = PORT_Y - 0.9, PORT_Y - 0.28
    for sx in (-1, 1):
        x = sx * 4.0
        cyl(am, Vector((x - 0.3, yh, zh)), Vector((x + 0.3, yh, zh)), 0.3, "M_Joint", n=12)
        beam(am, Vector((x, yh, zh)), Vector((sx * 3.75, head_y0 + 0.1, zd + 0.4)), 0.4, 0.5, "M_Dark",
             up=Vector((0, 0.7, 0.7)))
        blk(am, x - 0.24, x + 0.24, -9.5, -9.2, zd + 1.0, zd + 1.7, "M_Trim")
    beam(am, Vector((-4.0, -9.35, zd + 1.35)), Vector((4.0, -9.35, zd + 1.35)), 0.25, 0.25, "M_Joint")
    bblk(am, -3.8, 3.8, head_y0, head_y1, zd - 0.7, zd + 0.7, "M_Panel", 0.08)
    bblk(am, -3.85, 3.85, head_y0 - 0.02, head_y1 + 0.02, zd + 0.5, zd + 0.68, "M_Trim", 0.03)
    prism(am, F(0, head_y0 + 0.3, zd + 0.69, (0, 0, 1)), K.rect(2.6, 0.12), 0.0, 0.02, "M_Glass")
    for name, x, mat, dock, sx in TW_PORTS:
        xd = sx * PORT_DX
        cyl(am, Vector((x, yh, zh)), Vector((xd, head_y0, zd + 0.1)), 0.18, mat, n=12)
        fr = frame(Vector((xd, PORT_Y, zd)), Vector((0, 1, 0)))
        prism(am, fr, circle(0.6, 24), -0.3, -0.06, mat)
        prism(am, fr, circle(0.64, 24), -0.06, 0.0, "M_Joint", inner=circle(0.4, 24))
        prism(am, fr, circle(0.4, 24), -0.08, -0.02, "M_Dark")
        m.sockets.append((dock, fr))
    m.part("Umbilical_Arm", am, frame(hinge, Vector((-1, 0, 0)), UP))


# ---------------------------------------------------------------- foguete de carga
# Conceito: design/veiculos/foguete-v4 (fog4_01_pad, fog4_03_lancamento, fog4_04_folha). Origem no chão (sapatas),
# frente = −Y (baía de carga), Ø 12,4 m no corpo bege, 45 m de altura.
FR = 6.2                   # raio do corpo bege
FH = 45.0                  # altura total (ponta do bico)
Z_BOT, Z_CH, Z_VT, Z_TAP = 5.0, 6.6, 12.0, 14.0   # fundo, fim do chanfro, fim da parte reta e topo da seção escura
R_DK = 7.2                 # raio da seção escura (16 faces, uma face virada para −Y)
Z_NOSE = 33.4              # base do bico (topo da cinta laranja)
# baía de carga baixa (decisão do Caio, 11/12): caixa saliente sob o casco, na frente dos motores, entre as pernas
# baía embutida (revisão 3 do Caio): na face da frente (−Y) da seção escura, achatada entre x = ±BAY_HW, acima dos
# quadris das pernas e na altura das aletas; o braço umbilical do suporte do pad acopla nos engates
BAY_AP = R_DK * math.cos(math.radians(11.25))       # apótema da face da frente (7,06 m)
BAY_HW = R_DK * math.cos(math.radians(56.25))       # meia-largura da face achatada (4,0 m)
PLATE_Z0, PLATE_Z1 = 7.0, 11.6                      # placa bege dos engates (tampas abertas deitam nela, acima)
PORT_Z = 8.6               # eixo dos engates acima do apoio (pousado: 8,6 m acima do topo do pad)
PORT_DX = 2.6              # engates em x = −2,6 / 0 / +2,6
PORT_Y = -BAY_AP - 0.12 - 0.2                       # face das flanges (−7,38 m)
LEG_HIP_R, LEG_HIP_Z, LEG_FOOT_R = 7.7, 6.4, 10.6
ENG_X = (-4.3, 0.0, 4.3)   # 3 motores em linha (X)
ENG_Z0, ENG_Z1 = 1.4, 4.6  # saída e garganta do sino


def ogive(n=14):
    """Perfil (r, z) do bico pontudo, da base (r = FR) à ponta: r = FR·(1 − t)^0,6 (ogiva com ponta fina);
    pontos mais juntos perto da ponta."""
    L = FH - Z_NOSE
    ts = [1 - (1 - i / n) ** 1.5 for i in range(n + 1)]
    return [(FR * (1 - t) ** 0.6, Z_NOSE + L * t) for t in ts]


def ogive_r(z):
    p = ogive(48)
    for (r0, z0), (r1, z1) in zip(p, p[1:]):
        if z0 <= z <= z1:
            return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    return 0.0


def radial_dir(deg):
    a = math.radians(deg)
    return Vector((math.cos(a), math.sin(a), 0))


def coupling(m, name, x, mat, fuel=False):
    """Engate da baía: flange colorida grande (azul = entrada, laranja = saída, verde = combustível) em volta de uma
    boca para o tubo de Ø 0,8 m (ou o cano grosso de metano). Empty `name` na face da flange (+Z pra fora, +Y pra cima),
    como fabrica.Mach.port. Devolve o frame da face."""
    fr = frame(Vector((x, PORT_Y, PORT_Z)), Vector((0, -1, 0)))
    mb = m.body
    prism(mb, fr, circle(0.8, 32), -0.2, 0.0, mat, inner=circle(0.5, 32))
    prism(mb, fr, circle(0.86, 32), -0.28, -0.16, "M_Joint", inner=circle(0.76, 32))
    prism(mb, fr, circle(0.52, 24), -0.45, -0.04, "M_Joint", inner=circle(0.42, 24))
    prism(mb, fr, circle(0.45, 24), -0.5, -0.42, "M_Dark")
    for q in circle(0.65, 10, math.pi / 10):
        K.bolt(m.bolts, fr @ Vector((q[0], q[1], 0.0)), Vector((0, -1, 0)), r=0.05, h=0.035)
    if fuel:   # cano grosso de metano saindo da boca
        prism(mb, fr, circle(0.3, 20), -0.45, 0.05, "M_Metal", inner=circle(0.23, 20))
        ring(mb, fr, 0.29, 0.37, -0.2, -0.06, "M_Joint", segs=20)
    m.sockets.append((name, fr))
    return fr


def build_foguete():
    """Foguete de carga (D30). Partes animáveis (pivô com rotação, Z local = eixo):
    - Leg_1..4 (a 30°, 150°, 210°, 330° do +X): pivô no quadril, Z local tangente; ângulo POSITIVO recolhe (≈ 140° = encostada no casco).
    - Hatch_In / Hatch_Out / Hatch_Fuel: tampas dos engates, modeladas FECHADAS (lançamento); pivô na dobradiça de
      cima, Z local ao longo dela; ângulo POSITIVO abre pra fora/pra cima (180° = aberta, deitada na placa acima).
    Empties: In_1 (anel azul, carga para a Terra), Out_1 (anel laranja, suprimentos), Fuel_In (anel verde, metano) na
    face das flanges; Engine_FX_1..3 na saída de cada sino (+Z = direção da chama, pra baixo)."""
    m = V.Veh("foguete_carga")
    mb = m.body
    r16 = Matrix.Rotation(math.radians(11.25), 4, "Z")   # 16 faces com uma face centrada em −Y
    # --- seção escura: fundo, chanfro, parte reta (baía) e cone até a cinta
    # (16 faces; na frente, os vértices k = 10..13 das dobras vão pro plano y = −BAY_AP → face plana de 8 m pra baía)
    rows = []
    for j, (r, z) in enumerate([(4.6, Z_BOT), (R_DK, Z_CH), (R_DK, Z_VT), (6.35, Z_TAP), (6.0, Z_TAP + 0.4)]):
        row = [Vector((x, y, z)) for x, y in circle(r, 16, math.radians(11.25))]
        if j in (1, 2):
            for k in range(10, 14):
                row[k].y = -BAY_AP
        rows.append(row)
    V.loft3(mb, rows, "M_Dark")
    for z in (Z_CH, Z_VT):   # vincos das dobras
        lathe(mb, [(R_DK + 0.03, z - 0.06), (R_DK + 0.03, z + 0.06)], "M_Joint", segs=16, fr=r16)
    # --- corpo bege + cinta grande (com fivelas) + cinta do bico
    lathe(mb, [(FR, Z_TAP), (FR, Z_NOSE)], "M_Panel", segs=40)
    ring(mb, T((0, 0, 0)), FR - 0.05, FR + 0.25, Z_TAP - 0.2, Z_TAP + 1.4, "M_Trim", segs=40)
    ring(mb, T((0, 0, 0)), FR - 0.05, FR + 0.2, Z_NOSE - 1.0, Z_NOSE, "M_Trim", segs=40)
    for k in range(8):
        a = 22.5 + 45 * k
        d = radial_dir(a)
        fr = frame(d * (FR + 0.25) + Vector((0, 0, Z_TAP + 0.6)), d)
        bblk(mb, -0.5, 0.5, -1.25, 1.25, -0.05, 0.2, "M_Trim", 0.06, fr=fr)
        for sx in (-0.3, 0.3):
            for sy in (-0.95, 0.95):
                K.bolt(m.bolts, fr @ Vector((sx, sy, 0.2)), d, r=0.07, h=0.05)
    # costuras: verticais (16, com rebites) e anéis horizontais no corpo bege
    strips = (-62, -118, 62, 118)                     # rasgos escuros com luz ciano
    for k in range(16):
        a = 11.25 + 22.5 * k
        if any(abs((a - s + 180) % 360 - 180) < 8 for s in strips):
            continue
        d = radial_dir(a)
        p0, p1 = d * FR + Vector((0, 0, Z_TAP + 1.5)), d * FR + Vector((0, 0, Z_NOSE - 1.05))
        beam(mb, p0, p1, 0.09, 0.03, "M_Joint", up=d)
        if k % 2 == 0:
            FB.bolt_line(m.bolts, p0 + d * 0.03 + Vector((0, 0, 0.4)), p1 + d * 0.03, 14, d, r=0.045)
    for z in (19.5, 24.5, 29.5):
        ring(mb, T((0, 0, 0)), FR - 0.03, FR + 0.025, z - 0.05, z + 0.05, "M_Joint", segs=40)
    # rasgos verticais: painel escuro embutido, luz ciano em cima e grade embaixo
    for a in strips:
        d = radial_dir(a)
        fr = frame(d * FR + Vector((0, 0, 24.0)), d)
        bblk(mb, -0.5, 0.5, -5.2, 5.2, -0.06, 0.06, "M_Dark", 0.05, fr=fr)
        m.strip(fr @ Vector((0, 2.2, 0.06)), d, 0.2, 3.6)
        FB.louver(mb, fr @ T((0, -3.2, 0.06)), 0.55, 2.4, 8)
    # grades logo abaixo da cinta do bico (frente, trás e lados) e no corpo
    for a, z in ((-90, 31.6), (90, 31.6), (0, 31.6), (180, 31.6), (-90, 18.0), (90, 18.0)):
        d = radial_dir(a)
        FB.louver(mb, frame(d * (FR + 0.01) + Vector((0, 0, z)), d), 1.3, 0.9, 4)
    # --- bico em ogiva: metade +X escura (escudo térmico), costuras horizontais e ponta
    prof = ogive(12)
    lathe(mb, prof, "M_Dark", segs=18, a0=-20, a1=160)
    lathe(mb, prof, "M_Panel", segs=18, a0=160, a1=340)
    for z in (36.0, 38.8, 41.6):
        r = ogive_r(z)
        ring(mb, T((0, 0, 0)), r - 0.04, r + 0.03, z - 0.05, z + 0.05, "M_Joint", segs=32)
    for a in (-20, 160):   # divisa do escudo
        d = radial_dir(a)
        pts = [d * (r + 0.02) + Vector((0, 0, z)) for r, z in prof[:-2]]
        for p, q in zip(pts, pts[1:]):
            beam(mb, p, q, 0.12, 0.04, "M_Joint", up=d)
    # --- aletas: ±X e +Y (a frente fica livre para a baía)
    for a in (0, 90, 180):
        d = radial_dir(a)
        t = Vector((-d.y, d.x, 0))
        fr = frame(Vector((0, 0, 0)), -t)            # X local = radial, Y local = cima
        prism(mb, fr, [(6.6, 8.4), (10.0, 7.4), (10.0, 11.4), (6.0, 21.0)], -0.28, 0.28, "M_Dark")
        prism(mb, fr, [(9.95, 7.35), (10.15, 7.3), (10.15, 11.5), (9.95, 11.6)], -0.32, 0.32, "M_Joint")
        for s in (-1, 1):
            FB.bolt_line(m.bolts, fr @ Vector((7.0, 9.2, s * 0.28)), fr @ Vector((6.4, 19.5, s * 0.28)), 8, t * s,
                         r=0.05)
    # --- baía de carga embutida no casco inferior: face da frente (−Y) achatada da seção escura, acima dos quadris
    # das pernas e na altura das aletas; placa bege chanfrada rente, 3 engates a PORT_Z, luzes ciano embaixo
    pw, ph = 2 * BAY_HW - 0.3, PLATE_Z1 - PLATE_Z0
    pf = frame(Vector((0, -BAY_AP, (PLATE_Z0 + PLATE_Z1) / 2)), Vector((0, -1, 0)))
    prism(mb, pf, FB.cham(pw, ph, 0.45), -0.05, 0.12, "M_Panel")
    prism(mb, pf, FB.cham(pw + 0.25, ph + 0.25, 0.55), -0.05, 0.16, "M_Joint", inner=FB.cham(pw, ph, 0.45))
    FB.bolt_line(m.bolts, pf @ Vector((-3.3, ph / 2 - 0.18, 0.12)), pf @ Vector((3.3, ph / 2 - 0.18, 0.12)), 14,
                 Vector((0, -1, 0)), r=0.05)
    for x in (-pw / 2 + 0.18, pw / 2 - 0.18):
        FB.bolt_line(m.bolts, pf @ Vector((x, -ph / 2 + 0.4, 0.12)), pf @ Vector((x, ph / 2 - 0.4, 0.12)), 6,
                     Vector((0, -1, 0)), r=0.05)
    for x in (-1.3, 1.3):
        m.strip(Vector((x, -BAY_AP - 0.12, PLATE_Z0 + 0.35)), (0, -1, 0), 1.0, 0.18)
    ports = [("In_1", -PORT_DX, "M_PortIn", False, "Hatch_In"), ("Out_1", 0.0, "M_PortOut", False, "Hatch_Out"),
             ("Fuel_In", PORT_DX, "M_PortFuel", True, "Hatch_Fuel")]
    for pname, x, mat, fuel, hname in ports:
        fr = coupling(m, pname, x, mat, fuel)
        hm = MB()
        prism(hm, fr, circle(0.72, 32), 0.02, 0.14, "M_Panel")
        ring(hm, fr, 0.46, 0.55, 0.14, 0.17, mat, segs=32)
        prism(hm, fr, circle(0.2, 16), 0.14, 0.21, "M_Joint")
        hinge = fr @ Vector((0, 0.76, 0.08))
        for dx in (-0.3, 0.3):
            cyl(hm, hinge + Vector((dx - 0.13, 0, 0)), hinge + Vector((dx + 0.13, 0, 0)), 0.07, "M_Metal", n=10)
        m.part(hname, hm, frame(hinge, Vector((-1, 0, 0)), Vector((0, -1, 0))))
    for a in (-157.5, -22.5, 90 - 40, 90 + 40):
        d = radial_dir(a)
        FB.louver(mb, frame(d * (R_DK * 0.985) + Vector((0, 0, 9.0)), d), 1.4, 1.6, 5)
        m.strip(d * (R_DK * 0.985 + 0.01) + Vector((0, 0, 11.0)), d, 1.4, 0.22)
    # --- 3 motores em linha
    for i, x in enumerate(ENG_X, 1):
        c = Vector((x, 0, 0))
        cyl(mb, c + Vector((0, 0, ENG_Z1 - 0.1)), c + Vector((0, 0, Z_BOT + 0.05)), 1.15, "M_Joint", n=16)
        ring(mb, T(c), 1.1, 1.25, ENG_Z1 + 0.05, ENG_Z1 + 0.25, "M_Trim", segs=16)
        lathe(mb, [(1.0, ENG_Z1), (1.25, ENG_Z1 - 0.6), (1.75, ENG_Z1 - 1.8), (2.05, ENG_Z0), (1.93, ENG_Z0),
                   (1.63, ENG_Z1 - 1.8), (1.13, ENG_Z1 - 0.6), (0.88, ENG_Z1)], "M_Metal", segs=24, closed=True,
              fr=T(c), seg_mats=["M_Metal"] * 3 + ["M_Joint"] * 5)
        m.emp(f"Engine_FX_{i}", (x, 0, ENG_Z0), (0, 0, -1))
    # --- 4 pernas a ±30° do eixo X: livres das aletas, da baía e do pilar de controle do pad (diagonal −45°)
    for i, a in enumerate((30, 150, 210, 330)):
        d = radial_dir(a)
        hip = d * LEG_HIP_R + Vector((0, 0, LEG_HIP_Z))
        foot = d * LEG_FOOT_R
        # suporte do quadril no casco
        fr = frame(d * (R_DK * 0.98) + Vector((0, 0, LEG_HIP_Z + 0.2)), d)
        bblk(mb, -0.75, 0.75, -0.9, 0.9, -0.1, 0.55, "M_Joint", 0.08, fr=fr)
        lm = MB()
        ax = (foot + Vector((0, 0, 0.5))) - hip
        u = ax.normalized()
        hinge_ax = d.cross(UP)
        cyl(lm, hip - hinge_ax * 0.7, hip + hinge_ax * 0.7, 0.55, "M_Joint", n=12)
        cyl(lm, hip, hip + ax * 0.55, 0.52, "M_Dark", n=12)
        ring(lm, frame(hip + ax * 0.42, ax), 0.5, 0.62, -0.3, 0.3, "M_Trim", segs=12)
        ring(lm, frame(hip + ax * 0.55, ax), 0.48, 0.6, -0.1, 0.1, "M_Joint", segs=12)
        cyl(lm, hip + ax * 0.55, foot + Vector((0, 0, 0.5)), 0.36, "M_Metal", n=12)
        ring(lm, frame(hip + ax * 0.8, ax), 0.35, 0.48, -0.18, 0.18, "M_Trim", segs=12)
        cyl(lm, foot + Vector((0, 0, 0.25)), foot + Vector((0, 0, 0.8)) + u * 0.1, 0.42, "M_Joint", n=10)
        lathe(lm, [(0.0, 0.0), (1.25, 0.0), (1.25, 0.14), (0.95, 0.28), (0.45, 0.38), (0.0, 0.38)], "M_Metal", segs=16,
              fr=T(foot))
        bblk(lm, -0.6, 0.6, -0.6, 0.6, 0.0, 0.12, "M_Trim", 0.03, fr=frame(foot + Vector((0, 0, 0.38)), UP, d))
        m.part(f"Leg_{i + 1}", lm, frame(hip, hinge_ax, UP))
    return m.done()


PIECES = {"capsula_suprimentos": build_capsula, "pad_pouso": build_pad, "foguete_carga": build_foguete}
ART_GROUP = {n: "Pouso" for n in PIECES}
BUDGET = {"capsula_suprimentos": 12000, "pad_pouso": 12000, "foguete_carga": 25000}


def build(name):
    return PIECES[name]()


def mesh_children(root):
    return [o for o in root.children_recursive if o.type == "MESH"]


# ---------------------------------------------------------------- renders
def scale_suit(at, facing):
    """Astronauta de escala (o traje do suitport do rover, ~1,7 m) em pé em `at`, de frente pra `facing`."""
    mb = MB()
    V.suit(mb, frame(Vector((at[0], at[1], -1.02)), Vector(facing)))
    return mb.build("_suit")


def jpg_out(sub, name):
    d = os.path.join(OUT, sub)
    os.makedirs(d, exist_ok=True)
    sc = bpy.context.scene
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 90
    return os.path.join(d, name + ".jpg")


def render(ver, final):
    smp, res = (128, (1920, 1080)) if final else (24, (1280, 720))
    # cápsula: fechada + aberta (portas 105°, sem 2 caixas) + astronauta
    reset_scene()
    K.setup_render(res, smp)
    K.studio()
    c1 = build_capsula()
    c1.location = (-2.4, 0, 0)
    c1.rotation_euler.z = math.radians(-20)
    c2 = build_capsula()
    c2.location = (2.6, 0.4, 0)
    c2.rotation_euler.z = math.radians(15)
    for o in c2.children:
        if o.name.startswith("Door_"):
            o.matrix_basis = o.matrix_basis @ Matrix.Rotation(math.radians(105), 4, "Z")
        if o.name.startswith("Crate_2"):
            o.hide_render = True
    scale_suit((0.3, -2.6, 0), (0.3, -1, 0))
    K.camera((0.2, 0, 1.6), -90, 12, 15.5, lens=40)
    K.render(jpg_out("capsula", f"{ver}_folha"))
    K.clear_scene_extras()
    K.sun(3.0, (1, 0.98, 0.95), (50, 0, 20), angle=8)
    K.camera((2.6, 0.4, 1.7), -70, 14, 6.2, lens=40)
    K.render(jpg_out("capsula", f"{ver}_aberta"))
    # pad em Marte + astronauta perto do pilar
    reset_scene()
    K.setup_render(res, smp)
    K.world((0.26, 0.1, 0.035), (0.6, 0.25, 0.085), 1.0)
    K.plane("_ground", 300, K.mars_ground_mat())
    K.sun(3.6, (1, 0.86, 0.68), (55, 0, -35), angle=2)
    build_pad()
    scale_suit((9.6, -7.0, 0.3), (-1, -0.4, 0))
    K.camera((1, -1, 0), -70, 30, 34, lens=35)
    K.render(jpg_out("pad_pouso", f"{ver}_pad"))
    K.clear_scene_extras()
    K.sun(3.6, (1, 0.86, 0.68), (55, 0, -35), angle=2)
    K.camera((8.2, -8.2, 1.0), -60, 14, 4.2, lens=40)
    K.render(jpg_out("pad_pouso", f"{ver}_pilar"))


def pose_foguete(root, legs=0.0, hatches=0.0):
    """Pose de conferência: ângulo das pernas (+ recolhe) e das tampas (+ abre), em graus."""
    for o in root.children:
        ang = legs if o.name.startswith("Leg_") else hatches if o.name.startswith("Hatch_") else 0.0
        if ang:
            o.matrix_basis = o.matrix_basis @ Matrix.Rotation(math.radians(ang), 4, "Z")


def render_foguete(ver, final):
    smp, res = (128, (1920, 1080)) if final else (24, (1280, 720))
    # folha: frente e lado (ortográfica) + astronauta de escala
    reset_scene()
    K.setup_render(res, smp)
    K.studio()
    a = build_foguete()
    a.location = (-14, 0, 0)
    pose_foguete(a, hatches=180)
    b = build_foguete()
    b.location = (14, 0, 0)
    b.rotation_euler.z = math.radians(-90)          # mostra o lado +X (escudo térmico)
    scale_suit((0, -3, 0), (0, -1, 0))
    K.camera((0, 0, 22.5), -90, 1, 200, ortho=84)
    K.render(jpg_out("foguete", f"{ver}_folha"))
    # 3/4: pousado (tampas abertas) × lançamento (pernas recolhidas, tampas fechadas)
    K.clear_scene_extras()
    K.studio()
    pose_foguete(b, legs=140)
    b.rotation_euler.z = 0
    K.camera((0, 0, 20), -70, 12, 120, lens=40)
    K.render(jpg_out("foguete", f"{ver}_poses"))
    # detalhe dos engates
    K.clear_scene_extras()
    K.studio()
    K.camera((-14, -7.6, 7.0), -105, 8, 22, lens=40)
    scale_suit((-12.0, -9.8, 0), (0, 1, 0))
    K.render(jpg_out("foguete", f"{ver}_engates"))
    # sobre o pad em Marte: braço do suporte ESTENDIDO nos engates, tampas abertas
    reset_scene()
    K.setup_render(res, smp)
    K.world((0.26, 0.1, 0.035), (0.6, 0.25, 0.085), 1.0)
    K.plane("_ground", 400, K.mars_ground_mat())
    K.sun(3.6, (1, 0.86, 0.68), (55, 0, -35), angle=2)
    pad = build_pad()
    r = build_foguete()
    r.location.z = PAD_TOP
    pose_foguete(r, hatches=180)
    s = scale_suit((-1.6, -13.2, 0), (0, 1, 0))
    # tubo de transporte reto (fabrica) ligado na entrada azul do suporte: prova da altura (1,0 m acima do pad)
    bpy.context.view_layer.update()
    port = next(o for o in pad.children if o.name == "In_1").matrix_world
    tube = FB.build("tubo_transporte_reto")
    tube.rotation_euler.z = math.radians(90)              # eixo X do tubo → Y; ponta +Y encosta na entrada
    tube.location = (port.translation.x, port.translation.y - FB.TUBE_L / 2, port.translation.z - FB.TUBE_Z)
    K.camera((0, 0, 17), -62, 13, 90, lens=35)
    K.render(jpg_out("foguete", f"{ver}_pad"))
    K.camera((0, -9.0, 6.5), -20, 8, 30, lens=32)
    K.render(jpg_out("foguete", f"{ver}_suporte"))
    K.camera((-2.5, -12.5, 1.2), -60, 8, 9, lens=32)
    K.render(jpg_out("foguete", f"{ver}_pad_escala"))
    # lançamento: braço RECOLHIDO, tampas fechadas
    pose_foguete(r, hatches=-180)
    for o in pad.children:
        if o.name == "Umbilical_Arm":
            o.matrix_basis = o.matrix_basis @ Matrix.Rotation(math.radians(40), 4, "Z")
    K.camera((0, -9.0, 6.5), -20, 8, 30, lens=32)
    K.render(jpg_out("foguete", f"{ver}_lancamento"))


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "render" in args:
        rest = [a for a in args if a not in ("render", "final", "foguete")]
        (render_foguete if "foguete" in args else render)(rest[0] if rest else "v1", "final" in args)
        return
    for name in [a for a in args if a in PIECES] or list(PIECES):
        reset_scene()
        root = build(name)
        tris, per = tri_report(name, mesh_children(root))
        print(f"[pouso] {name}: {tris} tris ({'OK' if tris <= BUDGET[name] else 'ACIMA DA META'})")
        for o in root.children_recursive:
            if o.type == "EMPTY":
                mt = o.matrix_world
                print(f"   {o.name:14s} pos={tuple(round(v, 3) for v in mt.translation)} +Z={tuple(round(v, 3) for v in mt.col[2].xyz)}")
        K.export(os.path.join(SAIDA, name + ".blend"), None)


if __name__ == "__main__":
    main()
