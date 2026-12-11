"""Depósitos de recurso v4 (D29, conceito design/materiais/depositos-v4/) — gerador único por mineral.

Um depósito = laje baixa de rocha do próprio mineral (~6,5 m, 30–50 cm, rachada em placas, bordas quebradas, veios
nas rachaduras com grãos), um aglomerado mais alto no centro (coletável à mão, some quando quebra) e pedras soltas.

Uso (da raiz do repo; blender = "C:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe"):
    blender -b --python ferramentas/blender/depositos.py                       # monta tudo, salva os .blend
    blender -b --python ferramentas/blender/depositos.py -- iron_ore basalt    # só alguns
    blender -b --python ferramentas/blender/depositos.py -- render v1          # folha + closes + ciclo (GPU, rápido)
    blender -b --python ferramentas/blender/depositos.py -- render v4 final    # renders finais
Versão final (FBX + UV0/UV1 + máscara): preparar_texturas.py -- <ids> (Unity/Assets/Art/Depositos/<id>.fbx).

Convenções: metros, +Z pra cima, origem no centro do depósito no chão (z = 0); a laje afunda até z = −0,12 pra
assentar no terreno irregular. Empty raiz <id> > objetos:
- Shelf   — a laje (placas + chão das rachaduras com veios/grãos + funil escuro no centro, onde entra a broca);
- Outcrop — o aglomerado do centro (coleta à mão; no jogo some quando o estoque acaba, D29);
- Debris  — pedras soltas em volta;
- Socket_Extractor (empty) — centro da fenda na altura média do topo da laje, +Z pra cima: onde o extrator assenta.
Determinístico: random.Random(crc32(id)).
"""
import math
import os
import random
import sys
import zlib

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit_comum as K  # noqa: E402
import materiais as MA  # noqa: E402
from kit_comum import MB  # noqa: E402

BLEND_DIR = os.path.join(K.SAIDA, "depositos")
OUT = os.path.join(K.ROOT, "design", "materiais", "modelos", "depositos")
TOP_Z = 0.4          # altura média do topo das placas (Socket_Extractor)
PIT_R = 1.0          # raio da fenda central
OUT_XY, OUT_Z = 1.45, 1.2   # escala do aglomerado (as formas são desenhadas em ~1 m de raio)

# ---------------------------------------------------------------- paletas
# id: base/alt (placas), vein (chão das rachaduras), grain (grãos nos veios), acc (faces do aglomerado),
#     acc2 (2ª cor de cristal), out (forma do aglomerado), grains (quantos grãos), frac (faces de acc)
# cada cor: (hex, rugosidade, extras de materiais.material)
SPEC = {
    "iron_ore": dict(base=("8C3B26", 0.85), alt=("74301F", 0.85), vein=("3C3A3B", 0.5, dict(metal=0.4)),
                     grain=("55565A", 0.25, dict(metal=0.85)), acc=("A9A5A2", 0.35, dict(metal=0.6)),
                     out="block", grains=40, frac=0.15),
    "basalt": dict(base=("403D3A", 0.92), alt=("33312F", 0.92), vein=("57524C", 0.9), grain=("6A645C", 0.9),
                   acc=("2A2826", 0.95), out="column", grains=18, frac=0.0),
    "silica": dict(base=("E6DCC8", 0.6), alt=("D6C9B0", 0.65), vein=("C8B89A", 0.7),
                   grain=("F4F0E6", 0.25, dict(transm=0.3)), acc=("F6F3EC", 0.2, dict(transm=0.35, ao=0.2)),
                   out="round", grains=26, frac=0.0),
    "olivine": dict(base=("44403B", 0.88), alt=("36332F", 0.88), vein=("5E6B2A", 0.7),
                    grain=("9DBF26", 0.2, dict(transm=0.3)), acc=("8DB21E", 0.18, dict(transm=0.35)),
                    out="crystal_block", grains=30, frac=0.2),
    "gypsum": dict(base=("D8C3A2", 0.8), alt=("C8AE88", 0.8), vein=("B89870", 0.85),
                   grain=("F4EEE2", 0.2, dict(transm=0.4)), acc=("F6F2EA", 0.15, dict(transm=0.45, ao=0.0)),
                   out="blades", grains=16, frac=0.0),
    "white_stone": dict(base=("E4DFD6", 0.95), alt=("D2CBBE", 0.95), vein=("BDB3A2", 0.95),
                        grain=("F2F0EA", 0.9), acc=("ECE9E3", 0.95), out="round", grains=18, frac=0.0),
    "carbonate": dict(base=("B8733E", 0.9), alt=("D9A66C", 0.9), vein=("8A5530", 0.9), grain=("E6C49A", 0.9),
                      acc=("E6C49A", 0.9), out="strata", grains=14, frac=0.0),
    "serpentine": dict(base=("5A7F48", 0.55), alt=("4A6C3A", 0.6), vein=("2C4A1E", 0.55),
                       grain=("8DB08A", 0.4), acc=("9CC49A", 0.4), out="round_dark", grains=16, frac=0.3),
    "apatite": dict(base=("7E7C78", 0.9), alt=("6C6A66", 0.9), vein=("4E5652", 0.8),
                    grain=("7ED4BE", 0.15, dict(transm=0.5)), acc=("7ED4BE", 0.12, dict(transm=0.6, ao=0.0)),
                    acc2=("E8D670", 0.15, dict(transm=0.4, ao=0.0)), out="prisms", grains=22, frac=0.0),
    "heavy_sand": dict(base=("3A3634", 0.85), alt=("2E2B29", 0.85), vein=("1C1B1D", 0.45, dict(metal=0.4)),
                       grain=("141315", 0.4, dict(metal=0.5)), acc=("1C1B1D", 0.45, dict(metal=0.45, noise=0.3)),
                       out="heap", grains=20, frac=0.0),
    "fluorite": dict(base=("5E5560", 0.85), alt=("4E4752", 0.85), vein=("6A4A8A", 0.4),
                     grain=("3CC98C", 0.1, dict(transm=0.8, ao=0.0)),
                     acc=("8A3CC6", 0.08, dict(transm=0.85, ao=0.0)),
                     acc2=("3CC98C", 0.08, dict(transm=0.85, ao=0.0)), out="cubes", grains=20, frac=0.0),
    "ice": dict(base=("C9E2E8", 0.35), alt=("B4D6DF", 0.35), vein=("8CC8DA", 0.2, dict(transm=0.4)),
                grain=("E8F6FA", 0.15, dict(transm=0.6)), acc=("A2E6F7", 0.1, dict(transm=0.9, ior=1.31, ao=0.0)),
                out="shards", grains=16, frac=0.0),
    "iron_nickel": dict(base=("6A3A26", 0.88), alt=("5A2E1E", 0.88), vein=("4A4644", 0.5, dict(metal=0.5)),
                        grain=("8E9296", 0.3, dict(metal=1.0)), acc=("C8CCD0", 0.3, dict(metal=1.0, ao=0.2)),
                        out="meteor", grains=16, frac=0.0),
    # D40: rocha escura com manchas verdes de malaquita (faces do aglomerado, grãos) e veios de cobre
    # avermelhado-metálico no chão das rachaduras; acc2 = cobre nativo (cristais no aglomerado).
    "copper_ore": dict(base=("3B3532", 0.88), alt=("2E2926", 0.9), vein=("A0522D", 0.32, dict(metal=0.9)),
                       grain=("2F9B6A", 0.35), acc=("37A673", 0.4), acc2=("B8693A", 0.3, dict(metal=1.0)),
                       out="crystal_block", grains=26, frac=0.12),
}
IDS = list(SPEC)
PIECES = {i: (lambda i=i: build(i)) for i in IDS}
ART_GROUP = {i: "Depositos" for i in IDS}


def rng(key):
    return random.Random(zlib.crc32(key.encode()))


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    K.MATS.clear()
    return K.MATS


def mats(did):
    """Cria (se faltar) os materiais do depósito em K.MATS e devolve {papel: nome}."""
    s = SPEC[did]
    names = {}
    roles = ["base", "alt", "vein", "grain", "acc"] + (["acc2"] if "acc2" in s else [])
    for role in roles:
        c = s[role]
        n = f"M_dep_{did}_{role}"
        if n not in K.MATS:
            K.MATS[n] = MA.material(n, c[0], c[1], **(c[2] if len(c) > 2 else {}))
        names[role] = n
    if "M_dep_pit" not in K.MATS:
        K.MATS["M_dep_pit"] = MA.material("M_dep_pit", "1E1A18", 0.95, noise=0.1)
    names["pit"] = "M_dep_pit"
    return names


# ---------------------------------------------------------------- laje
def wave(r):
    """Função suave do ângulo (soma de senos com fase sorteada) — contornos irregulares."""
    p = [r.uniform(0, 2 * math.pi) for _ in range(4)]
    return lambda t: (0.55 * math.sin(2 * t + p[0]) + 0.3 * math.sin(3 * t + p[1]) + 0.2 * math.sin(5 * t + p[2])
                      + 0.12 * math.sin(7 * t + p[3]))


def clip(poly, n, d):
    """Recorta o polígono convexo pelo semiplano n·p <= d (Sutherland–Hodgman)."""
    out = []
    for i, p in enumerate(poly):
        q = poly[(i + 1) % len(poly)]
        dp, dq = n.dot(p) - d, n.dot(q) - d
        if dp <= 0:
            out.append(p)
        if dp * dq < 0:
            out.append(p.lerp(q, dp / (dp - dq)))
    return out


def shelf(mb, r, M):
    """Placas = células de Voronoi num anel entre a fenda e o contorno, recortadas radialmente pelos dois."""
    wo, wp = wave(r), wave(r)
    ex = r.uniform(0.85, 0.95)                       # elipse (Y mais curto)
    rot = r.uniform(0, 2 * math.pi)

    def ro(t):  # raio externo
        e = 1.0 / math.sqrt(math.cos(t - rot) ** 2 + (math.sin(t - rot) / ex) ** 2)
        return 3.3 * e * (1 + 0.08 * wo(t))

    def rp(t):  # raio da fenda
        return PIT_R * (1 + 0.1 * wp(t))

    def P(t, f):
        rr = rp(t) + (ro(t) - rp(t)) * f
        return Vector((rr * math.cos(t), rr * math.sin(t), 0))

    seeds = []
    for _ in range(4000):    # sementes espalhadas (distância mínima), nenhuma dentro da fenda
        t, f = r.uniform(0, 2 * math.pi), r.uniform(0.08, 0.97) ** 0.8
        q = P(t, f)
        if all((q - o).length > 0.85 for o in seeds):
            seeds.append(q)
        if len(seeds) == 23:
            break
    cracks = []
    big = [Vector((-5, -5, 0)), Vector((5, -5, 0)), Vector((5, 5, 0)), Vector((-5, 5, 0))]
    hole = Vector((0, 0, 0))   # semente virtual na fenda: nenhuma placa cobre o centro
    for sd in seeds:
        cell = big
        for o in seeds + [hole]:
            if o is not sd:
                n = o - sd
                cell = clip(cell, n, n.dot((o + sd) / 2))
        # densifica as arestas e prende o raio entre a fenda e o contorno
        pts, edge = [], []
        for i, p in enumerate(cell):
            q = cell[(i + 1) % len(cell)]
            k = max(1, int((q - p).length / 0.45))
            for j in range(k):
                pts.append(p.lerp(q, j / k))
        poly = []
        for p in pts:
            t = math.atan2(p.y, p.x)
            rr = max(rp(t), min(ro(t), p.length))
            poly.append(Vector((rr * math.cos(t), rr * math.sin(t), 0)))
            edge.append(rr >= ro(t) - 1e-6)
        poly2, edge2 = [], []   # tira pontos repetidos (vários presos no mesmo ponto do contorno)
        for p, e in zip(poly, edge):
            if not poly2 or (p - poly2[-1]).length > 0.04:
                poly2.append(p)
                edge2.append(e)
        if len(poly2) > 3 and (poly2[0] - poly2[-1]).length < 0.04:
            poly2.pop()
            edge2.pop()
        if len(poly2) < 3:
            continue
        poly, edge = poly2, edge2
        c = sum(poly, Vector()) / len(poly)
        poly = [p + (c - p).normalized() * min(0.045, (c - p).length * 0.3) for p in poly]
        tilt = Vector((r.uniform(-0.05, 0.05), r.uniform(-0.05, 0.05), 0))
        outer = c.length > 2.2
        zc = (0.36 if outer else 0.42) + r.uniform(-0.07, 0.07)
        top, bot = [], []
        for p, e in zip(poly, edge):
            z = zc + tilt.dot(p - c) + r.uniform(-0.015, 0.015)
            bq = Vector(p)
            if e:   # borda quebrada: degrau irregular e base que se espalha
                z -= r.uniform(0.02, 0.13)
                bq = bq * (1 + r.uniform(0.0, 0.04))
            top.append(Vector((p.x, p.y, z)))
            bot.append(Vector((bq.x, bq.y, -0.12)))
        nv = len(poly)
        faces = [list(range(nv))]
        faces += [[nv + k, nv + (k + 1) % nv, (k + 1) % nv, k] for k in range(nv)]
        mb.add(top + bot, faces, M["alt"] if r.random() < 0.4 else M["base"])
        for i in range(nv):   # arestas internas viram rachaduras (pros grãos)
            if not (edge[i] and edge[(i + 1) % nv]) and r.random() < 0.35:
                cracks.append((poly[i], poly[(i + 1) % nv]))
    # chão das rachaduras (veio) e funil escuro da fenda
    N = 36
    ang = [2 * math.pi * i / N for i in range(N)]
    zf = 0.18
    outer = [P(t, 1.0) * 0.95 + Vector((0, 0, zf)) for t in ang]
    inner = [P(t, 0.0) * 1.0 + Vector((0, 0, zf + 0.06)) for t in ang]
    mb.add(outer + inner, [[i, (i + 1) % N, N + (i + 1) % N, N + i] for i in range(N)], M["vein"])
    n2 = 14
    a2 = [2 * math.pi * i / n2 for i in range(n2)]
    rim = [P(t, 0.0) * 1.0 + Vector((0, 0, zf + 0.06)) for t in a2]
    mid = [P(t, 0.0) * 0.45 + Vector((0, 0, 0.06)) for t in a2]   # funil raso, acima do chão (o terreno não fura)
    v = rim + mid + [Vector((0, 0, 0.02))]
    f = [[i, (i + 1) % n2, n2 + (i + 1) % n2, n2 + i] for i in range(n2)]
    f += [[n2 + i, n2 + (i + 1) % n2, 2 * n2] for i in range(n2)]
    mb.add(v, f, M["pit"])
    return cracks, ro


def grains(mb, r, M, did, cracks, n):
    """Grãos/nódulos dentro das rachaduras (pedrinhas de 8 pontos, sem subdivisão) + alguns soltos em cima das
    placas perto do aglomerado."""
    style = SPEC[did]["out"]
    for _ in range(n // 4):
        a, d = r.uniform(0, 2 * math.pi), r.uniform(1.1, 2.2)
        s = r.uniform(0.05, 0.09)
        MA.rock(mb, r, (d * math.cos(a), d * math.sin(a), 0.4), (s, s * 0.9, s * 0.85), M["grain"], n=8, jit=0.08,
                sub=False, sink=0.35)
    n -= n // 4
    segs = list(cracks)
    r.shuffle(segs)
    placed = 0
    for p0, p1 in segs:
        L = (p1 - p0).length
        k = max(1, int(L / 0.17))
        for i in range(k):
            if placed >= n:
                return
            p = p0.lerp(p1, (i + r.uniform(0.2, 0.8)) / k)
            s = r.uniform(0.05, 0.1)
            if style == "cubes":
                MA.cube(mb, (p.x, p.y, 0.2 + s * 0.3), s * 1.6, M["grain"], (r.random(), r.random(), r.random()))
            else:
                MA.rock(mb, r, (p.x, p.y, 0.26), (s, s * 0.9, s * 0.85), M["grain"], n=8, jit=0.08, sub=False,
                        sink=0.3)
            placed += 1


# ---------------------------------------------------------------- aglomerado
def fm_frac(M, frac, r):
    """Manchas de `acc` nas faces viradas pra um lado sorteado (lascas/cristais), não confete."""
    d = Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(0.2, 1))).normalized()
    lim = 1 - 2.2 * frac
    return lambda p, n, rr: M["acc"] if n.dot(d) > lim + rr.uniform(-0.15, 0.15) else M["base"]


def outcrop(mb, r, M, did):
    s = SPEC[did]
    style = s["out"]
    base = M["base"]
    if style in ("block", "crystal_block"):
        for k, (sz, d) in enumerate((((0.75, 0.6, 0.72), 0.0), ((0.6, 0.48, 0.55), 0.62), ((0.55, 0.45, 0.5), 0.6),
                                     ((0.32, 0.28, 0.25), 0.85))):
            a = k * 2.1 + r.uniform(-0.3, 0.3)
            MA.rock(mb, r, (d * math.cos(a), d * math.sin(a), 0.25), sz, base, n=18, jit=0.12, sub=True, bump=0.07,
                    sink=0.25, tilt=18, facemat=fm_frac(M, s["frac"], r))
        if style == "crystal_block":
            for k in range(7):   # acc2 (cobre nativo): um em cada dois
                a, d = r.uniform(0, 2 * math.pi), r.uniform(0.2, 0.9)
                ss = r.uniform(0.07, 0.13)
                MA.rock(mb, r, (d * math.cos(a), d * math.sin(a), 0.6 + r.uniform(0, 0.3)), (ss, ss * 0.8, ss),
                        M.get("acc2", M["acc"]) if k % 2 else M["acc"], n=8, jit=0.05, sub=False, sink=0.4)
    elif style == "column":
        pts = [(0, 0)] + [(0.5 * math.cos(a), 0.5 * math.sin(a)) for a in [k * math.pi / 3 + 0.3 for k in range(6)]]
        pts += [(0.95 * math.cos(a), 0.95 * math.sin(a)) for a in (0.9, 2.6, 4.3)]
        for x, y in pts:
            d = math.hypot(x, y)
            h = 1.3 - 0.55 * d + r.uniform(-0.15, 0.1)
            dirv = Vector((x * 0.12 + r.uniform(-0.05, 0.05), y * 0.12 + r.uniform(-0.05, 0.05), 1))
            MA.crystal(mb, (x, y, 0.1), dirv, r.uniform(0.22, 0.29), h, r.uniform(0.02, 0.07), base, M["acc"],
                       sides=6, rot=r.uniform(0, 1))
        for _ in range(3):
            a, d = r.uniform(0, 2 * math.pi), r.uniform(1.0, 1.3)
            MA.rock(mb, r, (d * math.cos(a), d * math.sin(a), 0.3), (0.32, 0.24, 0.22), M["acc"], n=10,
                    jit=0.1, sub=False, sink=0.3, tilt=30)
    elif style in ("round", "round_dark"):
        for k, (sz, d) in enumerate((((0.72, 0.6, 0.6), 0.1), ((0.55, 0.48, 0.48), 0.7), ((0.5, 0.42, 0.42), 0.68))):
            a = k * 2.2 + r.uniform(-0.3, 0.3)
            MA.rock(mb, r, (d * math.cos(a), d * math.sin(a), 0.28), sz, M["acc"] if style == "round" else base,
                    n=16, jit=0.1, sub=True, bump=0.05, sink=0.2, tilt=10,
                    facemat=fm_frac(M, s["frac"], r) if s["frac"] else None)
        for _ in range(6):
            a, d = r.uniform(0, 2 * math.pi), r.uniform(0.6, 1.2)
            ss = r.uniform(0.1, 0.2)
            MA.rock(mb, r, (d * math.cos(a), d * math.sin(a), 0.36), (ss, ss, ss * 0.85), M["acc"], n=9,
                    jit=0.06, sub=False, sink=0.3)
    elif style == "blades":
        for k, (sz, d) in enumerate((((0.7, 0.55, 0.42), 0.15), ((0.5, 0.42, 0.35), 0.75))):
            a = k * 3.0 + r.uniform(-0.3, 0.3)
            MA.rock(mb, r, (d * math.cos(a), d * math.sin(a), 0.3), sz, base, n=14, jit=0.2, sub=True, bump=0.08,
                    sink=0.25, tilt=12)
        for k in range(9):  # lâminas de selenita em leque
            a = k * 0.7 + r.uniform(-0.2, 0.2)
            dv = Vector((math.cos(a) * 0.8, math.sin(a) * 0.8, r.uniform(0.5, 1.1)))
            p = Vector((math.cos(a) * 0.2, math.sin(a) * 0.2, 0.5))
            MA.crystal(mb, p, dv, r.uniform(0.07, 0.11), r.uniform(0.5, 0.85), 0.1, M["acc"], sides=4,
                       rot=r.uniform(0, 1))
    elif style == "strata":
        def fm(p, n, rr):  # estratos claros/escuros pela altura
            return M["acc"] if math.floor((p.z + 1) * 3.0) % 2 else base
        for k, (c, sz) in enumerate((((-0.1, 0.05, 0.25), (0.85, 0.65, 0.32)), ((0.0, 0.0, 0.62), (0.65, 0.48, 0.26)),
                                     ((0.7, -0.45, 0.25), (0.5, 0.4, 0.24)), ((-0.6, 0.6, 0.25), (0.45, 0.36, 0.22)),
                                     ((0.1, 0.05, 0.92), (0.38, 0.3, 0.2)))):
            MA.rock(mb, r, c, sz, base, n=16, jit=0.15, sub=True, bump=0.06, sink=0.2, tilt=8, facemat=fm)
    elif style == "prisms":
        MA.rock(mb, r, (0, 0, 0.25), (1.0, 0.85, 0.45), base, n=18, jit=0.2, sub=True, bump=0.1, sink=0.2, tilt=6)
        for k in range(9):
            a = k * 0.72 + r.uniform(-0.2, 0.2)
            dv = Vector((math.cos(a) * r.uniform(0.3, 0.8), math.sin(a) * r.uniform(0.3, 0.8), 1))
            p = Vector((math.cos(a) * 0.35, math.sin(a) * 0.3, 0.45))
            MA.crystal(mb, p, dv, r.uniform(0.07, 0.11), r.uniform(0.5, 0.9), 0.12, M["acc"], M["acc2"],
                       rot=r.uniform(0, 1))
    elif style == "heap":
        MA.heap(mb, r, (0, 0, 0.2), 1.45, 0.95, M["acc"], rings=5, seg=20, wob=0.12)
        for _ in range(4):
            a, d = r.uniform(0, 2 * math.pi), r.uniform(1.1, 1.4)
            MA.rock(mb, r, (d * math.cos(a), d * math.sin(a), 0.3), (0.22, 0.18, 0.16), base, n=10, jit=0.15,
                    sub=False, sink=0.3, tilt=25)
    elif style == "cubes":
        MA.rock(mb, r, (0, 0, 0.25), (0.9, 0.75, 0.35), base, n=16, jit=0.2, sub=True, bump=0.08, sink=0.2, tilt=6)
        P, G = M["acc"], M["acc2"]
        for c, sz, m, rt in (((0.0, 0.05, 0.75), 0.55, P, (0, 0, 0.3)), ((-0.5, 0.25, 0.62), 0.38, G, (0.15, 0, -0.2)),
                             ((0.45, -0.25, 0.6), 0.36, P, (0, 0.2, 0.6)), ((0.3, 0.45, 0.55), 0.28, G, (0.3, 0, 0.2)),
                             ((-0.3, -0.45, 0.52), 0.26, P, (0.1, 0.25, 1.0))):
            MA.cube(mb, c, sz, m, rt)
        for c, rr_, m in (((-0.1, -0.15, 1.12), 0.2, G), ((0.65, 0.2, 0.55), 0.18, P), ((-0.7, -0.15, 0.5), 0.16, G)):
            MA.octa(mb, c, rr_, m, (r.random(), r.random(), r.random()))
    elif style == "shards":
        for k, (sz, d) in enumerate((((0.6, 0.42, 0.62), 0.1), ((0.45, 0.35, 0.5), 0.68), ((0.42, 0.32, 0.4), 0.7))):
            a = k * 2.1 + r.uniform(-0.3, 0.3)
            MA.rock(mb, r, (d * math.cos(a), d * math.sin(a), 0.28), sz, M["acc"], n=12, jit=0.05, sub=False,
                    sink=0.25, tilt=15)
        for k in range(6):
            a = k * 1.05 + r.uniform(-0.2, 0.2)
            dv = Vector((math.cos(a) * 0.5, math.sin(a) * 0.5, 1))
            MA.crystal(mb, (math.cos(a) * 0.35, math.sin(a) * 0.35, 0.4), dv, r.uniform(0.08, 0.13),
                       r.uniform(0.45, 0.8), 0.15, M["acc"], sides=5, rot=r.uniform(0, 1))
    elif style == "meteor":
        cn = Vector((r.uniform(-1, 1), r.uniform(-1, 1), 0.5)).normalized()

        def fm(p, n, rr):  # faces polidas viradas pra um lado + manchas metálicas
            return M["acc"] if n.dot(cn) > 0.55 or rr.random() < 0.08 else base
        MA.rock(mb, r, (0, 0, 0.25), (0.95, 0.78, 0.68), base, n=26, jit=0.12, sub=True, bump=0.06, sink=0.25,
                tilt=12, facemat=fm)
        MA.rock(mb, r, (0.95, -0.4, 0.3), (0.35, 0.3, 0.26), base, n=12, jit=0.15, sub=False, sink=0.3, facemat=fm)


# ---------------------------------------------------------------- pedras soltas
def debris(mb, r, M, did, ro):
    n = 16
    for i in range(n):
        t = 2 * math.pi * (i + r.uniform(-0.3, 0.3)) / n
        d = ro(t) + r.uniform(0.05, 0.9)
        s = r.uniform(0.1, 0.32)
        mat = M["alt"] if r.random() < 0.5 else M["base"]
        if SPEC[did]["out"] in ("cubes",) and i % 4 == 0:
            mat = M["acc"]
        MA.rock(mb, r, (d * math.cos(t), d * math.sin(t), 0.0), (s, s * 0.8, s * 0.6), mat, n=8, jit=0.15,
                sub=False, sink=0.25, tilt=25)
    for i in range(10):  # grãos soltos pelo chão
        t = r.uniform(0, 2 * math.pi)
        d = ro(t) + r.uniform(0.1, 1.2)
        s = r.uniform(0.04, 0.07)
        MA.rock(mb, r, (d * math.cos(t), d * math.sin(t), 0.0), (s, s, s * 0.85), M["grain"], n=8, jit=0.08,
                sub=False, sink=0.3)


# ---------------------------------------------------------------- montagem
def build(did):
    """Monta o depósito na cena atual: raiz <did> > Shelf, Outcrop, Debris, Socket_Extractor. Devolve a raiz."""
    r = rng(did)
    M = mats(did)
    root = K.root_empty(did)
    sb, ob, db = MB(), MB(), MB()
    cracks, ro = shelf(sb, r, M)
    grains(sb, r, M, did, cracks, SPEC[did]["grains"])
    outcrop(ob, r, M, did)
    ob.v = [Vector((v.x * OUT_XY, v.y * OUT_XY, v.z * OUT_Z)) for v in ob.v]   # aglomerado maior, como no conceito
    debris(db, r, M, did, ro)
    for name, mb in (("Shelf", sb), ("Outcrop", ob), ("Debris", db)):
        o = mb.build(name)
        if name != "Shelf":
            MA.ground_cut(o)  # pedras: face de apoio plana em z = 0
        K.finish(o, angle=30)
        o.parent = root
    K.empty("Socket_Extractor", Matrix.Translation((0, 0, TOP_Z)), root)
    root["item_id"] = did
    return root


def tris(root):
    out = {}
    for o in root.children:
        if o.type == "MESH":
            o.data.calc_loop_triangles()
            out[o.name] = len(o.data.loop_triangles)
    return out


def size_of(root):
    pts = [o.matrix_world @ Vector(c) for o in root.children if o.type == "MESH" for c in o.bound_box]
    return tuple(round(max(p[i] for p in pts) - min(p[i] for p in pts), 2) for i in range(3))


def main_build(ids):
    os.makedirs(BLEND_DIR, exist_ok=True)
    rows = []
    for i in ids:
        reset_scene()
        root = build(i)
        bpy.context.view_layer.update()
        oc = next(o for o in root.children if o.name == "Outcrop")
        rows.append((i, tris(root), size_of(root) + (round(max((oc.matrix_world @ v.co).z for v in oc.data.vertices), 2),)))
        K.export(os.path.join(BLEND_DIR, i + ".blend"), None)
    print("\n[depositos] id              Shelf Outcrop Debris  total  tamanho (x × y × z)")
    for i, t, s in rows:
        tot = sum(t.values())
        print(f"[depositos] {i:14s} {t['Shelf']:6d} {t['Outcrop']:7d} {t['Debris']:6d} {tot:6d}  "
              f"{s[0]:.2f} × {s[1]:.2f} × {s[2]:.2f}  aglomerado {s[3]:.2f} m  {'OK' if tot <= 2600 else 'ACIMA DA META'}")
    assert all(sum(t.values()) <= 3000 for _, t, _ in rows), "depósito acima de 3.000 tris"


# ---------------------------------------------------------------- renders
def ground_scene(size=200):
    mm = K.mars_ground_mat("_ochre")
    mm.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (*K.lin("B0643A"), 1)
    K.plane("_ground", size, mm)
    K.world((0.75, 0.42, 0.24), (0.95, 0.62, 0.4), 1.1)
    K.sun(4.0, (1, 0.9, 0.78), (50, 0, 35), angle=3)


def person(at):
    """Escala: figura de 1,8 m (corpo branco, capacete)."""
    mb = MB()
    if "_suit" not in K.MATS:
        K.MATS["_suit"] = MA.material("_suit", "E8E4DC", 0.5)
        K.MATS["_visor"] = MA.material("_visor", "C8963A", 0.1, metal=1.0)
    x, y = at
    for s in (-1, 1):
        MA.cyl(mb, (x + s * 0.12, y, 0), (x + s * 0.12, y, 0.85), 0.09, "_suit", n=8)
    MA.cyl(mb, (x, y, 0.8), (x, y, 1.5), 0.22, "_suit", n=10)
    MA.ico(mb, (x, y, 1.66), 0.16, "_suit", sub=1)
    MA.ico(mb, (x, y - 0.06, 1.66), 0.13, "_visor", sub=1, scale=(1, 0.8, 0.9))
    mb.build("_person")


def jpg(sc):
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 90


def render_sheet(ver, smp, res):
    reset_scene()
    sc = K.setup_render(res, smp)
    jpg(sc)
    cols, sp = 5, 9.0
    for k, i in enumerate(IDS):
        root = build(i)
        row, col = divmod(k, cols)
        root.location = ((col - (cols - 1) / 2) * sp, -row * sp * 1.05, 0)
    person((19.5, -2.5))
    ground_scene()
    K.camera((0, -9.5, 0), -90, 40, 52, lens=40)
    K.render(os.path.join(OUT, f"{ver}_folha.jpg"))


def render_close(ver, smp, res, ids=("iron_ore", "basalt", "silica", "olivine")):
    import numpy as np
    w, h = res
    tiles = []
    for i in ids:
        reset_scene()
        sc = K.setup_render((w, h), smp)
        root = build(i)
        person((3.9, 1.2))
        ground_scene()
        K.camera((0, 0, 0.5), -68, 28, 11.5, lens=40)
        p = os.path.join(OUT, f"_tmp_{i}.png")
        K.render(p)
        im = bpy.data.images.load(p)
        a = np.empty(w * h * 4, np.float32)
        im.pixels.foreach_get(a)
        tiles.append(a.reshape(h, w, 4))
        bpy.data.images.remove(im)
        os.remove(p)
    grid = np.concatenate([np.concatenate(tiles[2:4], axis=1), np.concatenate(tiles[0:2], axis=1)], axis=0)
    grid[..., 3] = 1
    MA.save_jpg(w * 2, h * 2, grid.ravel(), os.path.join(OUT, f"{ver}_aprovados.jpg"))


def render_cycle(ver, smp, res):
    """Ciclo do conceito dep4_05: com o aglomerado (coleta à mão) / quebrou (Outcrop escondido)."""
    reset_scene()
    sc = K.setup_render(res, smp)
    jpg(sc)
    for x, hide in ((-4.6, False), (4.6, True)):
        root = build("iron_ore")
        root.location = (x, 0, 0)
        for o in root.children:
            if o.name.startswith("Outcrop"):
                o.hide_render = hide
    person((8.5, 2.0))
    ground_scene()
    K.camera((0, 0, 0.3), -90, 38, 20, lens=40)
    K.render(os.path.join(OUT, f"{ver}_ciclo.jpg"))


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "render" in args:
        os.makedirs(OUT, exist_ok=True)
        rest = [a for a in args if a != "render"]
        ver = rest[0] if rest else "v1"
        final = "final" in rest
        pick = tuple(a for a in rest if a in SPEC)
        what = set(rest[1:]) - {"final"} - set(pick) or {"folha", "perto", "ciclo"}
        smp = 128 if final else 20
        if "folha" in what:
            render_sheet(ver, smp, (2400, 1500) if final else (1600, 1000))
        if "perto" in what:
            render_close(ver, smp, (1200, 800) if final else (800, 533), *((pick,) if len(pick) == 4 else ()))
        if "ciclo" in what:
            render_cycle(ver, smp, (1920, 1080) if final else (1280, 720))
        return
    main_build([a for a in args if a in SPEC] or IDS)


if __name__ == "__main__":
    main()
