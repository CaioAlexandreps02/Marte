"""Itens de mundo das 23 matérias-primas (design/materiais): o que cai no chão ao descartar, o que o
jogador recolhe e o que fica em cima das bancadas. Um objeto = uma pilha do inventário.

Uso (da raiz do repo; blender = "C:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe"):
    blender -b --python ferramentas/blender/materiais.py                    # monta tudo, salva os .blend
    blender -b --python ferramentas/blender/materiais.py -- fbx             # + FBX em Unity/Assets/Art/Materiais
    blender -b --python ferramentas/blender/materiais.py -- ice co2 fbx     # só alguns
    blender -b --python ferramentas/blender/materiais.py -- render v1       # renders rápidos (GPU, poucas amostras)
    blender -b --python ferramentas/blender/materiais.py -- render v1 final # renders finais
Depois do FBX: preparar_texturas.py -- <ids> (UV0/UV1 + máscaras), como as outras peças.

Convenções: metros, +Z pra cima, origem no centro da base, apoiado em z = 0, frente = −Y.
Pedras são cascas convexas de pontos sorteados com random.Random(crc32(id)) → sempre iguais.
"""
import math
import os
import random
import sys
import zlib

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit_comum as K  # noqa: E402
from kit_comum import MB, UP, bar, box, circle, frame, lathe, lin, prism, ring  # noqa: E402

FBX_DIR = os.path.join(K.ROOT, "Unity", "Assets", "Art", "Materiais")
BLEND_DIR = os.path.join(K.SAIDA, "materiais")
OUT = os.path.join(K.ROOT, "design", "materiais", "modelos")
NATURAL = set()  # itens cortados no chão (z = 0) e com sombreamento facetado


def rng(key):
    return random.Random(zlib.crc32(key.encode()))


# ---------------------------------------------------------------- materiais
# nome: (cor, rugosidade, extras)
SPEC = {
    "M_martian_soil": ("A24A24", 0.95, dict(noise=0.18)),
    "M_iron_ore": ("5A2A24", 0.6, dict(metal=0.35, noise=0.15)),
    "M_iron_ore_nodule": ("2C2A2B", 0.3, dict(metal=0.7)),
    "M_silica": ("F4F7F8", 0.2, dict(transm=0.35, noise=0.04, ao=0.2)),
    "M_basalt": ("38383A", 0.9, dict(noise=0.15)),
    "M_ice": ("A2E6F7", 0.12, dict(transm=0.92, ior=1.31, noise=0.0, ao=0.0)),
    "M_gypsum": ("DCC9AC", 0.8, dict(noise=0.1)),
    "M_gypsum_crystal": ("F6F2EA", 0.15, dict(transm=0.45, noise=0.0, ao=0.0)),
    "M_white_stone": ("ECE9E3", 0.95, dict(noise=0.05, ao=0.4)),
    "M_olivine": ("3A3735", 0.85, dict(noise=0.12)),
    "M_olivine_crystal": ("8DB21E", 0.18, dict(transm=0.35, noise=0.05)),
    "M_serpentine": ("4F7E2C", 0.5, dict(noise=0.15)),
    "M_serpentine_dark": ("2C4A1E", 0.55, dict(noise=0.12)),
    "M_carbonate": ("B8733E", 0.9, dict(noise=0.1)),
    "M_carbonate_light": ("E6C49A", 0.9, dict(noise=0.08)),
    "M_apatite": ("8C8A86", 0.9, dict(noise=0.15)),
    "M_apatite_crystal": ("7ED4BE", 0.12, dict(transm=0.6, noise=0.0, ao=0.0)),
    "M_apatite_tip": ("E8D670", 0.15, dict(transm=0.4, noise=0.0, ao=0.0)),
    "M_heavy_sand": ("1C1B1D", 0.45, dict(metal=0.45, noise=0.3)),
    "M_fluorite_purple": ("8A3CC6", 0.08, dict(transm=0.85, noise=0.0, ao=0.0)),
    "M_fluorite_green": ("3CC98C", 0.08, dict(transm=0.85, noise=0.0, ao=0.0)),
    "M_iron_nickel": ("6A3520", 0.85, dict(noise=0.2)),
    "M_iron_nickel_cut": ("D0D4D8", 0.32, dict(metal=1.0, noise=0.03, ao=0.2)),
    "M_iron_nickel_lamella": ("6A6F76", 0.45, dict(metal=1.0, noise=0.03, ao=0.2)),
    "M_copper_ore": ("3B3532", 0.85, dict(noise=0.15)),                          # D40: rocha escura
    "M_copper_malachite": ("37A673", 0.4, dict(noise=0.12)),                    # manchas verdes
    "M_copper_native": ("A0522D", 0.32, dict(metal=0.9, noise=0.05, ao=0.3)),   # veios avermelhados
    "M_cable_jacket": ("1E2226", 0.55, dict(noise=0.04, ao=0.4)),              # capa do cabo de energia
    "M_martian_brick": ("A84A22", 0.95, dict(noise=0.22, ao=0.45)),
    "M_martian_brick_core": ("D69A52", 0.9, dict(noise=0.18, ao=0.3)),
    # peças fabricadas (compartilhadas)
    "M_Titanium": ("A9ADB2", 0.3, dict(metal=1.0, brushed=True, ao=0.3)),
    "M_Aluminium": ("D2D5D8", 0.32, dict(metal=0.85, noise=0.03, ao=0.3)),
    "M_DarkMetal": ("3C3E42", 0.45, dict(metal=0.7, ao=0.4)),
    "M_Steel": ("C4C8CC", 0.15, dict(metal=1.0, noise=0.02, ao=0.2)),
    "M_iron_part": ("8E9196", 0.38, dict(metal=0.9, noise=0.05, ao=0.3)),   # placa/viga impressas no Fabricador
    "M_case_white": ("E4E0D8", 0.45, dict(noise=0.05, ao=0.4)),             # estojos/equipamentos (estilo da base)
    "M_Copper": ("B8693A", 0.35, dict(metal=1.0, ao=0.3)),
    "M_Brass": ("C9A040", 0.3, dict(metal=1.0, ao=0.3)),
    "M_Glass": ("EEF6F8", 0.04, dict(transm=1.0, noise=0.0, ao=0.0)),
    "M_GaugeFace": ("F2F2EE", 0.4, dict(noise=0.0, ao=0.0)),
    "M_Black": ("1A1A1C", 0.6, dict(noise=0.03)),
    "M_Orange": ("E8781E", 0.4, dict(noise=0.05, ao=0.4)),
    "M_Hazard": ("E8B21C", 0.45, dict(noise=0.05, ao=0.4)),
    "M_StatusCyan": ("0E3A44", 0.2, dict(emis="5FE6F0", es=4.0)),
    # gases: mesmo cilindro, muda a faixa (DECISOES: CO₂ ocre, N₂ azul, H₂ vermelho)
    "M_co2_band": ("D08A1E", 0.4, dict(noise=0.03)),
    "M_nitrogen_band": ("1F5FD6", 0.4, dict(noise=0.03)),
    "M_hydrogen_band": ("C42222", 0.4, dict(noise=0.03)),
    # da Terra
    "M_electronics_bag": ("C4C9D0", 0.22, dict(metal=0.7, alpha=0.45, noise=0.0, ao=0.0)),
    "M_electronics_pcb": ("1F6A3A", 0.45, dict(noise=0.05)),
    "M_electronics_chip": ("18181A", 0.35, dict(noise=0.02)),
    "M_catalyst_body": ("9EA2A7", 0.35, dict(metal=0.8, ao=0.4)),
    "M_catalyst_honeycomb": ("C9A46E", 0.8, dict(noise=0.1)),
    "M_seeds_tray": ("D9DBDD", 0.45, dict(noise=0.04, ao=0.4)),
    "M_seeds_accent": ("5A8A38", 0.5, dict(noise=0.05)),
    "M_seeds_led": ("1E3A12", 0.2, dict(emis="7CFF6A", es=5.0)),
    "M_seeds_fill": ("A57C46", 0.9, dict(noise=0.2)),
    "M_seeds_fill_green": ("6E8A3A", 0.9, dict(noise=0.2)),
    "M_seeds_gel": ("6BB83A", 0.3, dict(noise=0.15)),
    "M_nuclear_body": ("9A9FA4", 0.3, dict(metal=0.9, brushed=True, ao=0.4)),
    "M_polymers_film": ("DCE6EE", 0.08, dict(metal=0.15, alpha=0.6, noise=0.0, ao=0.0)),
    "M_polymers_core": ("B88E5E", 0.85, dict(noise=0.1)),
    "M_polymers_pellets": ("F0F0EC", 0.4, dict(noise=0.06)),
}


def material(name, hexc, rough, metal=0.0, noise=0.08, ao=0.5, transm=0.0, ior=1.45, alpha=1.0,
             emis=None, es=0.0, brushed=False):
    m = K.principled(name, lin(hexc), rough, metal, emis=lin(emis) if emis else None, emis_str=es,
                     noise=noise, ao=ao, brushed=brushed)
    b = m.node_tree.nodes.get("Principled BSDF")
    if transm:
        b.inputs["Transmission Weight"].default_value = transm
        b.inputs["IOR"].default_value = ior
    if alpha < 1.0:
        b.inputs["Alpha"].default_value = alpha
    m.diffuse_color = (*lin(hexc), alpha)
    return m


def pores(m, scale=220.0, strength=0.9):
    """Superfície porosa (só no render do Blender; no Unity vale a máscara/material): bump de Voronoi fino."""
    nt = m.node_tree
    vo = nt.nodes.new("ShaderNodeTexVoronoi")
    vo.inputs["Scale"].default_value = scale
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = strength
    bump.invert = True
    nt.links.new(vo.outputs["Distance"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], nt.nodes.get("Principled BSDF").inputs["Normal"])


def make_materials():
    K.MATS.clear()
    for n, (c, r, kw) in SPEC.items():
        K.MATS[n] = material(n, c, r, **kw)
    for n in ("M_martian_brick", "M_martian_brick_core"):
        pores(K.MATS[n])
    return K.MATS


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 1.0
    return make_materials()


# ---------------------------------------------------------------- geometria
def add_bm(mb, bm, mats, M=Matrix.Identity(4)):
    """Copia um bmesh pro MB; `mats` = nome ou lista (um por face, na ordem de bm.faces)."""
    o = len(mb.v)
    bm.verts.index_update()
    mb.v += [M @ v.co for v in bm.verts]
    mb.f += [[v.index + o for v in f.verts] for f in bm.faces]
    mb.m += [mats] * len(bm.faces) if isinstance(mats, str) else list(mats)


def merge(mb, sub, M):
    o = len(mb.v)
    mb.v += [M @ p for p in sub.v]
    mb.f += [[i + o for i in f] for f in sub.f]
    mb.m += sub.m


def rock(mb, rnd, c, s, mat, n=22, jit=0.18, sub=True, bump=0.11, sink=0.25, tilt=12.0, facemat=None):
    """Pedra facetada: casca convexa de n pontos num elipsoide s=(sx,sy,sz) (semi-eixos), subdividida
    e amassada. Base afundada `sink`×altura abaixo de c.z (o corte no chão faz a face de apoio).
    facemat(p, n, rnd) → material por face (p = centro, n = normal, no espaço unitário da pedra)."""
    bm = bmesh.new()
    for _ in range(n):
        v = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized()
        bm.verts.new(v * (1 + rnd.uniform(-jit, jit)))
    bmesh.ops.convex_hull(bm, input=bm.verts[:])
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    if sub:
        old = set(bm.verts)
        bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True)
        for v in bm.verts:
            if v not in old:
                v.co *= 1 + rnd.uniform(-bump * 0.6, bump)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.normal_update()
    mats = [facemat(f.calc_center_median(), f.normal, rnd) for f in bm.faces] if facemat else mat
    M = (Matrix.Rotation(rnd.uniform(0, 2 * math.pi), 4, "Z")
         @ Matrix.Rotation(math.radians(rnd.uniform(-tilt, tilt)), 4, "X")
         @ Matrix.Rotation(math.radians(rnd.uniform(-tilt, tilt)), 4, "Y")
         @ Matrix.Diagonal((*s, 1)))
    zs = [(M @ v.co).z for v in bm.verts]
    lo, hi = min(zs), max(zs)
    M = Matrix.Translation((c[0], c[1], c[2] - lo - sink * (hi - lo))) @ M
    add_bm(mb, bm, mats, M)
    bm.free()


def heap(mb, rnd, c, R, H, mat, rings=5, seg=22, wob=0.14):
    """Monte de pó/areia: cone irregular facetado com base plana em c.z."""
    ph = [rnd.uniform(0, 2 * math.pi) for _ in range(3)]
    cx, cy, cz = c
    v = [(cx + rnd.uniform(-0.01, 0.01), cy + rnd.uniform(-0.01, 0.01), cz + H)]
    for k in range(1, rings + 1):
        f = k / rings
        for i in range(seg):
            t = 2 * math.pi * (i + 0.5 * (k % 2)) / seg
            w = 1 + wob * (0.6 * math.sin(2 * t + ph[0]) + 0.4 * math.sin(3 * t + ph[1]) + 0.3 * math.sin(5 * t + ph[2]))
            r = R * f * w * (1 + rnd.uniform(-0.04, 0.04))
            h = H * (1 - f ** 1.4) * (1 + rnd.uniform(-0.08, 0.08)) if k < rings else 0.0
            v.append((cx + r * math.cos(t), cy + r * math.sin(t), cz + h))
    faces = [[0, 1 + i, 1 + (i + 1) % seg] for i in range(seg)]
    for k in range(rings - 1):
        a, b = 1 + k * seg, 1 + (k + 1) * seg
        for i in range(seg):
            j = (i + 1) % seg
            faces += [[a + i, b + i, b + j], [a + i, b + j, a + j]]
    o = 1 + (rings - 1) * seg
    faces.append([o + i for i in range(seg - 1, -1, -1)])
    mb.add(v, faces, mat)


def crystal(mb, p0, d, r, L, tip, mat, tipmat=None, sides=6, rot=0.0):
    """Prisma hexagonal com ponta piramidal, da base p0 na direção d."""
    fr = frame(Vector(p0), Vector(d)) @ Matrix.Rotation(rot, 4, "Z")
    rg = circle(r, sides)
    v = [fr @ Vector((x, y, 0)) for x, y in rg] + [fr @ Vector((x, y, L)) for x, y in rg] + [fr @ Vector((0, 0, L + tip))]
    n = sides
    mb.add(v, [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)] + [list(range(n - 1, -1, -1))], mat)
    mb.add(v, [[n + i, n + (i + 1) % n, 2 * n] for i in range(n)], tipmat or mat)


def octa(mb, c, r, mat, rot=(0, 0, 0)):
    M = Matrix.Translation(c) @ Matrix.Rotation(rot[2], 4, "Z") @ Matrix.Rotation(rot[0], 4, "X") @ Matrix.Rotation(rot[1], 4, "Y")
    v = [M @ Vector(p) for p in ((r, 0, 0), (-r, 0, 0), (0, r, 0), (0, -r, 0), (0, 0, r * 1.15), (0, 0, -r * 1.15))]
    f = [[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]]
    mb.add(v, f, mat)


def cube(mb, c, s, mat, rot=(0, 0, 0)):
    M = Matrix.Translation(c) @ Matrix.Rotation(rot[2], 4, "Z") @ Matrix.Rotation(rot[0], 4, "X") @ Matrix.Rotation(rot[1], 4, "Y")
    box(mb, M, s, s, -s / 2, s / 2, mat)


def ico(mb, c, r, mat, sub=1, scale=(1, 1, 1)):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    add_bm(mb, bm, mat, Matrix.Translation(c) @ Matrix.Diagonal((*scale, 1)))
    bm.free()


def cyl(mb, p0, p1, r, mat, n=16, caps=True):
    bar(mb, p0, p1, r, mat, n=n, caps=caps)


def disc(mb, c, normal, r, t, mat, n=16):
    """Disco fino (tampa, mostrador) de espessura t saindo de c na direção da normal."""
    prism(mb, frame(Vector(c), Vector(normal)), circle(r, n), 0, t, mat)


def pillow(mb, W, D, H, mat, nx=10, ny=8, rnd=None, z0=0.0, edge=0.003, M=Matrix.Identity(4)):
    """Saco plano estufado: topo em grade com bojo, fundo plano em z0."""
    v = []
    for j in range(ny + 1):
        for i in range(nx + 1):
            x, y = -W / 2 + W * i / nx, -D / 2 + D * j / ny
            b = (1 - (2 * x / W) ** 2) * (1 - (2 * y / D) ** 2)
            dz = rnd.uniform(-0.12, 0.12) * H * b if rnd else 0.0
            v.append((x, y, z0 + edge + H * b ** 0.7 + dz))
    idx = lambda i, j: j * (nx + 1) + i
    f = [[idx(i, j), idx(i + 1, j), idx(i + 1, j + 1), idx(i, j + 1)] for j in range(ny) for i in range(nx)]
    loop = ([idx(i, 0) for i in range(nx + 1)] + [idx(nx, j) for j in range(1, ny + 1)]
            + [idx(i, ny) for i in range(nx - 1, -1, -1)] + [idx(0, j) for j in range(ny - 1, 0, -1)])
    nv = len(v)
    v += [(v[k][0], v[k][1], z0) for k in loop]
    n = len(loop)
    f += [[loop[k], nv + k, nv + (k + 1) % n, loop[(k + 1) % n]] for k in range(n)]
    f.append([nv + k for k in range(n - 1, -1, -1)])
    mb.add([M @ Vector(p) for p in v], f, mat)


def ground_cut(ob):
    """Corta tudo abaixo de z = 0 e fecha a base (face de apoio plana)."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-6,
                           plane_co=(0, 0, 0), plane_no=(0, 0, 1), clear_inner=True)
    edges = [e for e in bm.edges if e.is_boundary and all(abs(v.co.z) < 1e-5 for v in e.verts)]
    if edges:
        bmesh.ops.holes_fill(bm, edges=edges, sides=0)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bm.to_mesh(ob.data)
    bm.free()


# ---------------------------------------------------------------- itens: rochas e pós
def b_martian_soil(mb, r):
    heap(mb, r, (0, 0, 0), 0.19, 0.13, "M_martian_soil")
    for i in range(4):  # torrões
        a = r.uniform(0, 2 * math.pi)
        d = r.uniform(0.04, 0.13)
        s = r.uniform(0.022, 0.04)
        z = 0.13 * (1 - (d / 0.19) ** 1.4) - s * 0.6
        rock(mb, r, (d * math.cos(a), d * math.sin(a), z), (s * 1.3, s, s * 0.8), "M_martian_soil", n=12, jit=0.05, sub=False, sink=0.3)


def b_iron_ore(mb, r):
    for c, s in (((-0.07, 0.03, 0), (0.11, 0.08, 0.08)), ((0.08, 0.05, 0), (0.08, 0.07, 0.065)),
                 ((0.02, -0.08, 0), (0.07, 0.06, 0.055))):
        rock(mb, r, c, s, "M_iron_ore", n=16)
    for c in ((0.0, -0.01, 0.0), (-0.03, -0.11, 0), (0.15, -0.05, 0), (-0.15, -0.05, 0), (0.1, 0.14, 0)):
        ico(mb, (c[0], c[1], 0.012), 0.016, "M_iron_ore_nodule")


def b_silica(mb, r):
    for c, s in (((-0.05, 0.02, 0), (0.1, 0.08, 0.075)), ((0.09, 0.06, 0), (0.07, 0.06, 0.06)),
                 ((0.06, -0.09, 0), (0.07, 0.055, 0.05))):
        rock(mb, r, c, s, "M_silica", n=14, bump=0.05)


def b_basalt(mb, r):
    for c, s in (((-0.07, 0.04, 0), (0.11, 0.09, 0.09)), ((0.08, 0.07, 0), (0.09, 0.08, 0.085)),
                 ((0.04, -0.09, 0), (0.08, 0.06, 0.06)), ((-0.09, -0.08, 0), (0.05, 0.045, 0.04))):
        rock(mb, r, c, s, "M_basalt", n=16)


def b_ice(mb, r):
    for c, s in (((-0.07, 0.04, 0), (0.12, 0.1, 0.09)), ((0.1, 0.06, 0), (0.09, 0.08, 0.08)),
                 ((0.04, -0.09, 0), (0.1, 0.07, 0.065)), ((-0.1, -0.08, 0), (0.06, 0.05, 0.05))):
        rock(mb, r, c, s, "M_ice", n=12, jit=0.06, sub=False, sink=0.15, tilt=10)


def b_gypsum(mb, r):
    rock(mb, r, (0, 0, 0), (0.17, 0.12, 0.08), "M_gypsum", n=20, sink=0.2, tilt=5)
    for k in range(5):  # lâminas de selenita deitadas sobre a pedra
        a = r.uniform(-0.5, 0.5) + (0 if k % 2 else math.pi / 2)
        d = Vector((math.cos(a), math.sin(a), r.uniform(0.15, 0.4)))
        p = Vector((r.uniform(-0.07, 0.04), r.uniform(-0.05, 0.05), 0.08 + r.uniform(-0.015, 0.01)))
        crystal(mb, p - d * 0.07, d, r.uniform(0.018, 0.026), r.uniform(0.14, 0.2), 0.02, "M_gypsum_crystal",
                sides=4, rot=r.uniform(0, 1))


def b_white_stone(mb, r):
    for c, s in (((-0.07, 0.0, 0), (0.1, 0.08, 0.075)), ((0.07, 0.07, 0), (0.08, 0.07, 0.075)),
                 ((0.07, -0.07, 0), (0.07, 0.06, 0.055))):
        rock(mb, r, c, s, "M_white_stone", n=16, bump=0.05)
    for _ in range(5):
        a, d = r.uniform(0, 2 * math.pi), r.uniform(0.13, 0.17)
        rock(mb, r, (d * math.cos(a), d * math.sin(a), 0), (0.014, 0.012, 0.01), "M_white_stone", n=8, sub=False)


def b_olivine(mb, r):
    def fm(p, n, rr):  # facetas verdes (cristais de olivina) num dos lados da pedra basáltica
        return "M_olivine_crystal" if p.z > -0.4 and rr.random() < 0.3 else "M_olivine"
    rock(mb, r, (0, 0, 0), (0.17, 0.12, 0.1), "M_olivine", n=22, sink=0.2, tilt=8, facemat=fm)
    for _ in range(6):
        p = Vector((r.uniform(-0.12, 0.1), r.uniform(-0.08, 0.08), 0))
        p.z = 0.1 * (1 - min(1, (p.x / 0.17) ** 2 + (p.y / 0.12) ** 2)) ** 0.5 + 0.02
        rock(mb, r, (p.x, p.y, p.z), (0.022, 0.018, 0.014), "M_olivine_crystal", n=8, jit=0.05, sub=False, sink=0.5)


def b_copper_ore(mb, r):
    """Minério de cobre (D40): 3 pedras escuras com manchas verdes de malaquita e nódulos de cobre avermelhado."""
    def fm(p, n, rr):
        return "M_copper_malachite" if rr.random() < 0.22 else "M_copper_ore"
    for c, s in (((-0.07, 0.03, 0), (0.11, 0.085, 0.08)), ((0.08, 0.05, 0), (0.085, 0.07, 0.065)),
                 ((0.02, -0.08, 0), (0.075, 0.06, 0.055))):
        rock(mb, r, c, s, "M_copper_ore", n=16, facemat=fm)
    for c in ((0.0, -0.01, 0.0), (-0.12, -0.06, 0), (0.15, -0.04, 0), (0.09, 0.13, 0)):
        ico(mb, (c[0], c[1], 0.012), 0.016, "M_copper_native")


def b_serpentine(mb, r):
    def fm(p, n, rr):
        return "M_serpentine_dark" if rr.random() < 0.35 else "M_serpentine"
    rock(mb, r, (0, 0, 0), (0.18, 0.12, 0.1), "M_serpentine", n=22, sink=0.2, tilt=10, facemat=fm)


def b_carbonate(mb, r):
    def fm(p, n, rr):  # estratos claros/escuros pela altura
        return "M_carbonate_light" if math.floor((p.z + 1) * 2.5) % 2 else "M_carbonate"
    rock(mb, r, (-0.04, 0.03, 0), (0.16, 0.12, 0.06), "M_carbonate", n=20, sink=0.2, tilt=6, facemat=fm)
    rock(mb, r, (-0.03, 0.01, 0.075), (0.11, 0.08, 0.045), "M_carbonate", n=18, sink=0.3, tilt=15, facemat=fm)
    rock(mb, r, (0.13, -0.07, 0), (0.1, 0.08, 0.05), "M_carbonate", n=18, sink=0.2, tilt=10, facemat=fm)
    for _ in range(5):
        a, d = r.uniform(0, 2 * math.pi), r.uniform(0.13, 0.19)
        rock(mb, r, (d * math.cos(a), d * math.sin(a), 0), (0.016, 0.013, 0.01), "M_carbonate", n=8, sub=False)


def b_apatite(mb, r):
    rock(mb, r, (0, 0, 0), (0.16, 0.13, 0.06), "M_apatite", n=22, sink=0.15, tilt=4)
    for d, L, rr in (((0.05, -0.1, 1), 0.16, 0.026), ((-0.35, 0.15, 1), 0.13, 0.022), ((0.45, 0.25, 1), 0.11, 0.02),
                     ((-0.1, -0.6, 1), 0.08, 0.016), ((0.6, -0.4, 1), 0.07, 0.015)):
        dv = Vector(d).normalized()
        base = Vector((dv.x * 0.08, dv.y * 0.08, 0.035))
        crystal(mb, base, dv, rr, L, rr * 1.2, "M_apatite_crystal", "M_apatite_tip", rot=r.uniform(0, 1))


def b_heavy_sand(mb, r):
    heap(mb, r, (0, 0, 0), 0.19, 0.12, "M_heavy_sand", rings=6, seg=24, wob=0.08)


def b_fluorite(mb, r):
    P, G = "M_fluorite_purple", "M_fluorite_green"
    cube(mb, (0.0, 0.02, 0.07), 0.13, P, (0, 0, 0.3))
    cube(mb, (-0.11, 0.06, 0.04), 0.08, G, (0.1, 0.0, -0.2))
    cube(mb, (0.1, -0.06, 0.035), 0.07, P, (0.0, 0.15, 0.6))
    cube(mb, (0.03, -0.1, 0.025), 0.05, G, (0.2, 0.0, 0.2))
    octa(mb, (-0.08, -0.06, 0.055), 0.055, P, (0.0, 0.0, 0.4))
    octa(mb, (0.12, 0.08, 0.05), 0.05, G, (0.15, 0.1, 0.1))
    octa(mb, (-0.15, -0.01, 0.025), 0.028, G, (0.3, 0.0, 0.7))
    cube(mb, (0.03, 0.11, 0.025), 0.045, P, (0.0, 0.2, 1.0))


def b_iron_nickel(mb, r):
    """Meteorito: casca enferrujada com covas (regmaglyptos) + face serrada com lamelas (Widmanstätten)."""
    bm = bmesh.new()
    for _ in range(26):
        v = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized()
        bm.verts.new(v * (1 + r.uniform(-0.1, 0.1)))
    bmesh.ops.convex_hull(bm, input=bm.verts[:])
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    old = set(bm.verts)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True)
    for v in bm.verts:  # covas: vértices originais afundam, os do meio das arestas saltam
        v.co *= 0.93 if v in old else 1.02 + r.uniform(0, 0.03)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.transform(bm, matrix=Matrix.Diagonal((0.17, 0.12, 0.1, 1)), verts=bm.verts[:])
    # face serrada: plano inclinado pro lado +X/−Y (frente-direita)
    cn = Vector((0.75, -0.45, 0.35)).normalized()
    co = cn * 0.07
    res = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-6,
                                 plane_co=co, plane_no=cn, clear_outer=True)
    bnd = [e for e in res["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
    cap = bmesh.ops.holes_fill(bm, edges=bnd, sides=0)["faces"]
    rust = set(bm.faces) - set(cap)
    # lamelas: cortes em 3 direções a 60° no plano da face; faixas finas = lamela clara
    u = cn.cross(UP).normalized()
    w = cn.cross(u)
    cut_faces = list(cap)
    for k in range(3):
        a = math.radians(60 * k + 15)
        dvec = u * math.cos(a) + w * math.sin(a)
        for off in (-0.08, -0.045, -0.01, 0.025, 0.06):
            for o2 in (off, off + 0.008):
                g = cut_faces + list({e for f in cut_faces for e in f.edges}) + list({v for f in cut_faces for v in f.verts})
                bmesh.ops.bisect_plane(bm, geom=g, dist=1e-6, plane_co=co + dvec * o2, plane_no=dvec)
                cut_faces = [f for f in bm.faces if f not in rust]
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.normal_update()
    rset = {f for f in bm.faces if abs(f.normal.dot(cn)) < 0.999 or abs((f.calc_center_median() - co).dot(cn)) > 1e-4}

    def lamella(p):
        for k in range(3):
            a = math.radians(60 * k + 15)
            t = (p - co).dot(u * math.cos(a) + w * math.sin(a))
            if any(off < t < off + 0.008 for off in (-0.08, -0.045, -0.01, 0.025, 0.06)):
                return True
        return False
    mats = ["M_iron_nickel" if f in rset else ("M_iron_nickel_lamella" if lamella(f.calc_center_median()) else "M_iron_nickel_cut")
            for f in bm.faces]
    zs = [v.co.z for v in bm.verts]
    add_bm(mb, bm, mats, Matrix.Translation((0, 0, -min(zs) - 0.2 * (max(zs) - min(zs)))))
    bm.free()


# ---------------------------------------------------------------- itens fabricados
def brick(mb, r, c, rz, broken=False, L=0.2, W=0.1, H=0.065):
    """Tijolo sinterizado: caixa chanfrada com a superfície levemente irregular (porosa);
    `broken` = ponta +X quebrada na diagonal, miolo claro à mostra."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(L, W, H), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.006, segments=1, affect="EDGES", clamp_overlap=True)
    bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if e.calc_length() > 0.08], cuts=2, use_grid_fill=True)
    bm.normal_update()
    for v in bm.verts:
        v.co += v.normal * r.uniform(-0.0025, 0.0015)
    n = Vector((1.0, 0.35, 0.45)).normalized()
    co = Vector((L * 0.3, 0, 0))
    if broken:
        res = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-6,
                                     plane_co=co, plane_no=n, clear_outer=True)
        bnd = [e for e in res["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
        cap = bmesh.ops.holes_fill(bm, edges=bnd, sides=0)["faces"]
        cap = bmesh.ops.triangulate(bm, faces=cap)["faces"]
        old = set(bm.verts)
        bmesh.ops.subdivide_edges(bm, edges=list({e for f in cap for e in f.edges}), cuts=2, use_grid_fill=True)
        for v in bm.verts:
            if v not in old:
                v.co -= n * r.uniform(0.0, 0.018)   # fratura irregular, mordida pra dentro
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.normal_update()
    # miolo claro: faces da fratura (perto do plano de corte e viradas pra ele)
    mats = ["M_martian_brick_core" if broken and f.normal.dot(n) > 0.3 and (f.calc_center_median() - co).dot(n) > -0.03
            else "M_martian_brick" for f in bm.faces]
    M = Matrix.Translation((c[0], c[1], c[2] + H / 2)) @ Matrix.Rotation(rz, 4, "Z")
    add_bm(mb, bm, mats, M)
    bm.free()


def b_martian_brick(mb, r):
    """Pilha de 4 tijolos marcianos (solo sinterizado no Forno, D31): 2 embaixo, 1 cruzado em cima, 1 na frente
    com a ponta quebrada."""
    brick(mb, r, (-0.105, 0.05, 0.0), 0.03)
    brick(mb, r, (0.105, 0.045, 0.0), -0.02)
    brick(mb, r, (0.0, 0.05, 0.064), 0.06)
    brick(mb, r, (0.0, -0.08, 0.0), 0.12, broken=True)


def b_samples(mb, r):
    """Dois tubos selados de titânio com visor (amostra de solo dentro), deitados lado a lado."""
    prof = [(0, 0), (0.034, 0), (0.038, 0.006), (0.038, 0.04), (0.031, 0.044), (0.031, 0.08),
            (0.031, 0.18), (0.031, 0.216), (0.038, 0.22), (0.038, 0.254), (0.034, 0.26), (0, 0.26)]
    mats = ["M_Titanium", "M_Titanium", "M_Titanium", "M_Titanium", "M_Titanium",
            "M_Glass", "M_Titanium", "M_Titanium", "M_Titanium", "M_Titanium", "M_Titanium"]
    for y, rz in ((-0.045, -0.06), (0.045, 0.05)):
        sub = MB()
        lathe(sub, prof, None, segs=12, seg_mats=mats)
        for z in (0.05, 0.21):
            ring(sub, Matrix.Identity(4), 0.03, 0.035, z - 0.006, z + 0.006, "M_Copper", segs=12)
        prism(sub, Matrix.Identity(4), circle(0.025, 12), 0.08, 0.18, "M_martian_soil")
        prism(sub, Matrix.Identity(4), circle(0.031, 12), 0.078, 0.082, "M_DarkMetal", inner=circle(0.026, 12))
        prism(sub, Matrix.Identity(4), circle(0.031, 12), 0.178, 0.182, "M_DarkMetal", inner=circle(0.026, 12))
        M = Matrix.Translation((0, y, 0.038)) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "Y") @ Matrix.Translation((0, 0, -0.13))
        merge(mb, sub, M)


def gas_cylinder(mb, band):
    """Cilindro de gás (~0,6 m com a alça): corpo de alumínio, pé escuro, faixa colorida, válvula de latão,
    manômetro e alça de proteção. Os três gases usam esta mesma malha (só muda `band`)."""
    R = 0.095
    prof = [(0, 0.012), (0.085, 0.012), (R, 0.03), (R, 0.4), (0.09, 0.43), (0.075, 0.455),
            (0.05, 0.472), (0.026, 0.48), (0, 0.48)]
    lathe(mb, prof, "M_Aluminium", segs=24)
    I = Matrix.Identity(4)
    ring(mb, I, 0.08, R + 0.002, 0.0, 0.035, "M_DarkMetal", segs=24)
    ring(mb, I, R - 0.002, R + 0.0025, 0.355, 0.382, band, segs=24)
    prism(mb, I, circle(0.02, 12), 0.47, 0.515, "M_Brass")
    box(mb, I, 0.046, 0.034, 0.515, 0.56, "M_Brass")
    cyl(mb, (0.022, 0, 0.535), (0.05, 0, 0.535), 0.009, "M_Brass", n=8)
    prism(mb, I, circle(0.006, 6), 0.56, 0.572, "M_DarkMetal")
    prism(mb, I, circle(0.027, 12), 0.572, 0.582, "M_DarkMetal", inner=circle(0.02, 12))
    for a in range(3):  # raios do volante
        t = a * 2 * math.pi / 3
        cyl(mb, (0, 0, 0.577), (0.022 * math.cos(t), 0.022 * math.sin(t), 0.577), 0.003, "M_DarkMetal", n=4)
    # manômetro virado pra frente (−Y)
    cyl(mb, (-0.02, 0, 0.545), (-0.04, -0.01, 0.552), 0.006, "M_Brass", n=6)
    disc(mb, (-0.045, -0.012, 0.552), (0, -1, 0), 0.02, 0.012, "M_Brass")
    disc(mb, (-0.045, -0.024, 0.552), (0, -1, 0), 0.016, 0.002, "M_GaugeFace")
    cyl(mb, (-0.045, -0.0265, 0.552), (-0.035, -0.0265, 0.56), 0.0012, "M_Black", n=4, caps=False)
    # alça de proteção (dois montantes + travessa)
    for x in (-0.055, 0.055):
        cyl(mb, (x, 0.0, 0.452), (x, 0.0, 0.6), 0.007, "M_Titanium", n=6)
    cyl(mb, (-0.055, 0, 0.6), (0.055, 0, 0.6), 0.007, "M_Titanium", n=6)


def b_co2(mb, r):
    gas_cylinder(mb, "M_co2_band")


def b_nitrogen(mb, r):
    gas_cylinder(mb, "M_nitrogen_band")


def b_hydrogen(mb, r):
    gas_cylinder(mb, "M_hydrogen_band")


def b_electronics_kit(mb, r):
    """Módulo eletrônico dentro de saco antiestático metalizado (semitransparente)."""
    box(mb, Matrix.Identity(4), 0.32, 0.25, 0.0, 0.002, "M_electronics_bag")              # borda selada
    pillow(mb, 0.29, 0.22, 0.05, "M_electronics_bag", rnd=r, z0=0.002)
    I = Matrix.Identity(4)
    box(mb, Matrix.Translation((0, 0.015, 0)), 0.2, 0.13, 0.008, 0.014, "M_electronics_pcb")
    for x, y, w, d in ((-0.05, 0.03, 0.045, 0.045), (0.02, 0.04, 0.03, 0.03), (0.06, 0.0, 0.025, 0.04),
                       (-0.02, -0.01, 0.02, 0.02), (0.075, 0.055, 0.03, 0.02)):
        box(mb, Matrix.Translation((x, y, 0)), w, d, 0.014, 0.019, "M_electronics_chip")
    # caixa do conector na borda da frente + 2 conectores redondos
    box(mb, Matrix.Translation((0, -0.055, 0)), 0.15, 0.03, 0.008, 0.03, "M_DarkMetal")
    for x in (-0.045, 0.045):
        cyl(mb, (x, -0.07, 0.019), (x, -0.085, 0.019), 0.0085, "M_Steel", n=10)
    box(mb, Matrix.Translation((0, -0.071, 0)), 0.035, 0.004, 0.013, 0.025, "M_Brass")


def b_catalyst(mb, r):
    """Cartucho de catalisador: bases de metal, cilindro de vidro com blocos de colmeia e esferas, travas laranja."""
    I = Matrix.Identity(4)
    R = 0.125
    lathe(mb, [(0, 0), (R - 0.01, 0), (R, 0.01), (R, 0.05), (0, 0.05)], "M_catalyst_body", segs=24)
    lathe(mb, [(0, 0.2), (R, 0.2), (R, 0.24), (R - 0.012, 0.25), (0.06, 0.255), (0, 0.255)], "M_catalyst_body", segs=24)
    ring(mb, I, R - 0.003, R + 0.004, 0.034, 0.046, "M_Orange", segs=24)
    ring(mb, I, R - 0.003, R + 0.004, 0.204, 0.216, "M_Orange", segs=24)
    prism(mb, I, circle(0.112, 24), 0.05, 0.2, "M_Glass", caps=False)
    for k in range(4):  # montantes + travas
        a = math.radians(45 + 90 * k)
        M = Matrix.Rotation(a, 4, "Z") @ Matrix.Translation((R - 0.004, 0, 0))
        box(mb, M, 0.022, 0.03, 0.045, 0.205, "M_DarkMetal")
        box(mb, M @ Matrix.Translation((0.012, 0, 0)), 0.012, 0.022, 0.17, 0.215, "M_Orange")
        box(mb, M @ Matrix.Translation((0.012, 0, 0)), 0.012, 0.022, 0.04, 0.075, "M_Orange")
    # alça na tampa
    for x in (-0.04, 0.04):
        cyl(mb, (x, 0, 0.255), (x, 0, 0.285), 0.006, "M_DarkMetal", n=6)
    cyl(mb, (-0.04, 0, 0.285), (0.04, 0, 0.285), 0.006, "M_DarkMetal", n=6)
    # conteúdo
    for x, y, z, rz in ((-0.04, 0.01, 0.05, 0.3), (0.04, 0.03, 0.05, -0.2), (0.0, -0.02, 0.11, 0.8)):
        box(mb, Matrix.Translation((x, y, 0)) @ Matrix.Rotation(rz, 4, "Z"), 0.07, 0.06, z, z + 0.06, "M_catalyst_honeycomb")
    for k in range(8):
        a = k * 2.4 + 0.5
        d = 0.06 + 0.035 * (k % 2)
        ico(mb, (d * math.cos(a), d * math.sin(a), 0.068 + 0.035 * (k % 3)), 0.018, "M_Steel")


def b_seeds(mb, r):
    """Estojo de sementes: base com LED, 6 frascos (2×3) e uma placa de Petri com gel verde."""
    I = Matrix.Identity(4)
    box(mb, Matrix.Translation((-0.04, 0, 0)), 0.26, 0.18, 0.0, 0.035, "M_seeds_tray")
    box(mb, Matrix.Translation((-0.04, 0, 0)), 0.24, 0.16, 0.035, 0.04, "M_DarkMetal")
    box(mb, Matrix.Translation((-0.04, -0.0905, 0)), 0.262, 0.004, 0.024, 0.03, "M_seeds_accent")
    box(mb, Matrix.Translation((-0.04, -0.0905, 0)), 0.1, 0.002, 0.012, 0.02, "M_seeds_led")
    for i in range(3):
        for j in range(2):
            x, y = -0.12 + i * 0.08, -0.04 + j * 0.08
            fill = "M_seeds_fill_green" if (i + j) % 3 == 0 else "M_seeds_fill"
            prism(mb, Matrix.Translation((x, y, 0)), circle(0.024, 12), 0.04, 0.13, "M_Glass", caps=False)
            prism(mb, Matrix.Translation((x, y, 0)), circle(0.02, 12), 0.042, 0.105, fill)
            prism(mb, Matrix.Translation((x, y, 0)), circle(0.026, 12), 0.13, 0.148, "M_Steel")
    # placa de Petri ao lado
    prism(mb, Matrix.Translation((0.16, -0.03, 0)), circle(0.055, 20), 0.0, 0.016, "M_Glass")
    prism(mb, Matrix.Translation((0.16, -0.03, 0)), circle(0.05, 20), 0.002, 0.008, "M_seeds_gel")


def b_nuclear_fuel(mb, r):
    """Contêiner de combustível nuclear deitado sobre 2 berços: corpo nervurado, faixa amarela com o
    símbolo de radiação, faixas zebradas nas pontas, tampas aparafusadas e LED ciano de status."""
    sub = MB()
    I = Matrix.Identity(4)
    R, L = 0.11, 0.38
    lathe(sub, [(0, 0), (R, 0), (R, L), (0, L)], "M_nuclear_body", segs=24)
    for z in (0.06, 0.1, 0.28, 0.32):
        ring(sub, I, R - 0.002, R + 0.008, z - 0.008, z + 0.008, "M_nuclear_body", segs=24)
    ring(sub, I, R - 0.002, R + 0.006, 0.14, 0.24, "M_Hazard", segs=24)
    for z0, z1 in ((0.012, 0.045), (0.335, 0.368)):  # zebrado
        for k in range(16):
            sub_band = MB()
            K.arc_band(sub_band, R - 0.002, R + 0.005, z0, z1, k * 22.5, (k + 1) * 22.5,
                       "M_Hazard" if k % 2 else "M_Black", seg_deg=11.25)
            merge(sub, sub_band, I)
    for z, d in ((0.0, -1), (L, 1)):  # tampas
        prism(sub, I, circle(R + 0.012, 24), z - 0.02 * (d < 0), z + 0.02 * (d > 0), "M_DarkMetal")
        prism(sub, I, circle(0.05, 16), z + (0.02 if d > 0 else -0.032), z + (0.032 if d > 0 else -0.02), "M_nuclear_body")
        for p in circle(0.09, 8, 0.2):
            K.bolt(sub, Vector((p[0], p[1], z + 0.02 * d)), Vector((0, 0, d)), r=0.008, h=0.006, mat="M_Steel")
    disc(sub, (-0.07, 0.0, L + 0.02), (0, 0, 1), 0.008, 0.004, "M_StatusCyan", n=8)
    # símbolo de radiação na faixa, virado pra frente (−Y local = −Y do mundo)
    fr = frame(Vector((0, -(R + 0.006), 0.19)), Vector((0, -1, 0)), Vector((1, 0, 0)))
    for k in range(3):
        a0 = math.radians(k * 120 + 30)
        pts = [(0.011 * math.cos(a0 + t), 0.011 * math.sin(a0 + t)) for t in (math.radians(60), 0)]
        pts += [(0.038 * math.cos(a0 + t), 0.038 * math.sin(a0 + t)) for t in [math.radians(60 * i / 6) for i in range(7)]]
        prism(sub, fr, pts, 0, 0.0015, "M_Black")
    prism(sub, fr, circle(0.007, 10), 0, 0.0015, "M_Black")
    zc = 0.03 + R
    merge(mb, sub, Matrix.Translation((-L / 2, 0, zc)) @ Matrix.Rotation(math.pi / 2, 4, "Y"))
    for x in (-0.11, 0.11):  # berços
        box(mb, Matrix.Translation((x, 0, 0)), 0.05, 0.2, 0.0, 0.02, "M_DarkMetal")
        for s in (-1, 1):
            cyl(mb, (x, s * 0.08, 0.02), (x, s * 0.06, zc - 0.06), 0.013, "M_DarkMetal", n=6)
        box(mb, Matrix.Translation((x, 0, 0)), 0.04, 0.1, 0.015, zc - R + 0.01, "M_Hazard")


def b_polymers(mb, r):
    """Três rolos de filme plástico em pirâmide + saco de pellets ao lado."""
    Ro, Ri, Rc, L = 0.052, 0.02, 0.014, 0.17
    for y, z in ((-0.053, Ro), (0.053, Ro), (0.0, Ro + math.sqrt((2 * Ro) ** 2 - 0.053 ** 2))):
        fr = frame(Vector((-0.06 - L / 2, y, z)), Vector((1, 0, 0)))
        prism(mb, fr, circle(Ro, 20), 0, L, "M_polymers_film", inner=circle(Ri, 12))
        prism(mb, fr, circle(Ri, 12), -0.004, L + 0.004, "M_polymers_core", inner=circle(Rc, 12))
    M = Matrix.Translation((0.15, 0.0, 0)) @ Matrix.Rotation(1.4, 4, "Z")
    pillow(mb, 0.17, 0.13, 0.05, "M_polymers_film", nx=6, ny=5, rnd=r, M=M)
    pillow(mb, 0.15, 0.11, 0.043, "M_polymers_pellets", nx=8, ny=6, rnd=r, z0=0.003,
           M=M)


def b_iron_plate(mb, r):
    """Placa de ferro impressa no Fabricador: chapa chanfrada com nervura em cruz e 4 furos de fixação."""
    I = Matrix.Identity(4)
    box(mb, I, 0.40, 0.30, 0.0, 0.022, "M_iron_part")
    box(mb, I, 0.34, 0.04, 0.022, 0.032, "M_iron_part")       # nervuras
    box(mb, I, 0.04, 0.24, 0.022, 0.032, "M_iron_part")
    for x in (-0.16, 0.16):
        for y in (-0.11, 0.11):
            prism(mb, Matrix.Translation((x, y, 0)), circle(0.014, 10), 0.0005, 0.0225, "M_DarkMetal")


def b_iron_beam(mb, r):
    """Viga de ferro em I (60 cm) com furos de alívio pintados na alma."""
    h, b, tf, tw = 0.14, 0.12, 0.018, 0.012
    prof = [(-h / 2, -b / 2), (-h / 2, b / 2), (-h / 2 + tf, b / 2), (-h / 2 + tf, tw / 2), (h / 2 - tf, tw / 2),
            (h / 2 - tf, b / 2), (h / 2, b / 2), (h / 2, -b / 2), (h / 2 - tf, -b / 2), (h / 2 - tf, -tw / 2),
            (-h / 2 + tf, -tw / 2), (-h / 2 + tf, -b / 2)]
    R = Matrix.Rotation(math.pi / 2, 4, "Y")                    # perfil no plano YZ, comprimento em X
    prism(mb, R, prof, -0.3, 0.3, "M_iron_part")
    for x in (-0.18, 0.0, 0.18):
        for s in (-1, 1):
            fr = Matrix.Translation((x, s * (tw / 2 + 0.0005), 0)) @ Matrix.Rotation(-s * math.pi / 2, 4, "X")
            prism(mb, fr, circle(0.025, 12), 0.0, 0.001, "M_DarkMetal")


def b_copper_ingot(mb, r):
    """Lingote de cobre (D40): 2 barras trapezoidais empilhadas em cruz."""
    prof = [(-0.11, 0.0), (0.11, 0.0), (0.09, 0.045), (-0.09, 0.045)]   # seção (x, z), comprimento em Y
    R = Matrix.Rotation(math.pi / 2, 4, "X")
    for k, (dx, dz, rz) in enumerate(((-0.0, 0.0, 0.0), (0.0, 0.045, math.pi / 2))):
        fr = Matrix.Translation((dx, 0, dz)) @ Matrix.Rotation(rz, 4, "Z") @ R
        prism(mb, fr, [(x * 0.5, z) for x, z in prof], -0.12, 0.12, "M_Copper")


def b_power_cable(mb, r):
    """Rolo de cabo de energia (D40): carretel com o cabo preto enrolado e a ponta de cobre aparecendo."""
    for z0, z1 in ((0.0, 0.012), (0.108, 0.12)):
        ring(mb, Matrix.Identity(4), 0.03, 0.14, z0, z1, "M_DarkMetal", segs=24)
    ring(mb, Matrix.Identity(4), 0.03, 0.11, 0.012, 0.108, "M_cable_jacket", segs=24)
    ring(mb, Matrix.Identity(4), 0.025, 0.03, 0.0, 0.12, "M_Orange", segs=16)
    cyl(mb, (0.11, 0.0, 0.06), (0.2, -0.03, 0.06), 0.008, "M_cable_jacket", n=8)
    cyl(mb, (0.2, -0.03, 0.06), (0.225, -0.04, 0.06), 0.005, "M_Copper", n=8)


def b_upgrade_kit(mb, r):
    """Kit de melhoria (D37): estojo laranja e cinza aberto — tampa com chevron em relevo, dentro um motorzinho,
    uma placa de circuito e engrenagens usinadas."""
    I = Matrix.Identity(4)
    W, D, H = 0.36, 0.26, 0.09
    box(mb, I, W, D, 0.0, H, "M_Orange")
    box(mb, I, W - 0.03, D - 0.03, H - 0.012, H + 0.0005, "M_DarkMetal")               # forro (espuma)
    for x in (-W / 2 + 0.03, W / 2 - 0.03):
        box(mb, Matrix.Translation((x, 0, 0)), 0.02, D + 0.006, 0.02, 0.035, "M_DarkMetal")   # cintas
    # tampa aberta (dobradiça atrás, +Y), inclinada ~100°
    L = Matrix.Translation((0, D / 2, H)) @ Matrix.Rotation(math.radians(-100), 4, "X") @ Matrix.Translation((0, -D / 2, 0))
    box(mb, L, W, D, 0.0, 0.035, "M_Orange")
    for k, dy in enumerate((0.03, -0.02)):                                              # chevron ^ em relevo
        for s in (-1, 1):
            M = L @ Matrix.Translation((s * 0.035, dy, 0.035)) @ Matrix.Rotation(s * math.radians(-35), 4, "Z")
            box(mb, M, 0.09, 0.022, 0.0, 0.008, "M_case_white")
    # conteúdo
    cyl(mb, (-0.1, -0.03, H + 0.025), (-0.02, -0.03, H + 0.025), 0.03, "M_Steel", n=14)     # motor
    cyl(mb, (-0.02, -0.03, H + 0.025), (0.01, -0.03, H + 0.025), 0.006, "M_Steel", n=8)
    box(mb, Matrix.Translation((0.08, 0.04, 0)), 0.12, 0.08, H, H + 0.006, "M_electronics_pcb")
    box(mb, Matrix.Translation((0.07, 0.04, 0)), 0.03, 0.03, H + 0.006, H + 0.012, "M_electronics_chip")
    for x, y in ((0.07, -0.06), (0.12, -0.05)):
        prism(mb, Matrix.Translation((x, y, H)), circle(0.025, 12), 0.0, 0.01, "M_Steel")
        prism(mb, Matrix.Translation((x, y, H)), circle(0.008, 8), 0.0, 0.013, "M_DarkMetal")


def b_cargo_module(mb, r):
    """Módulo de carga do traje: mochila rígida branca com tampa laranja do compactador, travas e alças."""
    I = Matrix.Identity(4)
    box(mb, I, 0.34, 0.2, 0.0, 0.44, "M_case_white")
    box(mb, Matrix.Translation((0, -0.1, 0)), 0.28, 0.012, 0.06, 0.38, "M_Orange")         # tampa do compactador
    for z in (0.12, 0.3):
        box(mb, Matrix.Translation((0, -0.108, 0)), 0.2, 0.01, z, z + 0.02, "M_DarkMetal")    # frisos
    for x in (-0.12, 0.12):                                                              # travas rápidas
        box(mb, Matrix.Translation((x, -0.112, 0)), 0.04, 0.012, 0.39, 0.42, "M_Steel")
        box(mb, Matrix.Translation((x, 0.11, 0)), 0.05, 0.02, 0.04, 0.4, "M_DarkMetal")       # alças (costas)
    box(mb, I, 0.36, 0.22, 0.0, 0.03, "M_DarkMetal")                                     # base
    box(mb, I, 0.36, 0.22, 0.42, 0.44, "M_DarkMetal")
    cyl(mb, (0.17, 0.0, 0.32), (0.19, 0.0, 0.32), 0.03, "M_DarkMetal", n=12)            # engate do traje
    box(mb, Matrix.Translation((0.0, -0.107, 0)), 0.06, 0.008, 0.405, 0.415, "M_electronics_chip")


# ---------------------------------------------------------------- catálogo
# (id do jogo, nome nas imagens de design/materiais, função, natural?) — ordem da folha de ícones
ITEMS_LIST = [
    ("martian_soil", "solo_marciano", b_martian_soil, True),
    ("basalt", "basalto", b_basalt, True),
    ("iron_ore", "oxido_de_ferro", b_iron_ore, True),
    ("silica", "silica", b_silica, True),
    ("gypsum", "gipsita", b_gypsum, True),
    ("white_stone", "pedra_branca", b_white_stone, True),
    ("olivine", "olivina", b_olivine, True),
    ("serpentine", "serpentina", b_serpentine, True),
    ("carbonate", "carbonato", b_carbonate, True),
    ("apatite", "apatita", b_apatite, True),
    ("heavy_sand", "areia_pesada", b_heavy_sand, True),
    ("fluorite", "fluorita", b_fluorite, True),
    ("ice", "gelo", b_ice, True),
    ("iron_nickel", "ferro_niquel", b_iron_nickel, True),
    ("samples", "amostras", b_samples, False),
    ("co2", "co2", b_co2, False),
    ("nitrogen", "nitrogenio", b_nitrogen, False),
    ("hydrogen", "hidrogenio", b_hydrogen, False),
    ("electronics_kit", "eletronicos", b_electronics_kit, False),
    ("catalyst", "catalisador", b_catalyst, False),
    ("seeds", "sementes", b_seeds, False),
    ("nuclear_fuel", "combustivel_nuclear", b_nuclear_fuel, False),
    ("polymers", "polimeros", b_polymers, False),
    ("martian_brick", "tijolo_marciano", b_martian_brick, False),
    ("iron_plate", "placa_de_ferro", b_iron_plate, False),
    ("iron_beam", "viga_de_ferro", b_iron_beam, False),
    ("upgrade_kit", "kit_melhoria", b_upgrade_kit, False),
    ("cargo_module", "modulo_carga", b_cargo_module, False),
    ("copper_ore", "minerio_de_cobre", b_copper_ore, True),          # D40
    ("copper_ingot", "lingote_de_cobre", b_copper_ingot, False),
    ("power_cable", "cabo_de_energia", b_power_cable, False),
]
ITEMS = [i[0] for i in ITEMS_LIST]
PT = {i[0]: i[1] for i in ITEMS_LIST}


def build(item_id):
    """Monta o item na cena atual (materiais de reset_scene()/make_materials() já criados).
    Um único objeto de malha chamado <id>, origem no centro da base em z = 0."""
    _, _, fn, natural = next(i for i in ITEMS_LIST if i[0] == item_id)
    mb = MB()
    fn(mb, rng(item_id))
    ob = mb.build(item_id)
    if natural:
        ground_cut(ob)
    me = ob.data
    xs = [v.co.x for v in me.vertices]
    ys = [v.co.y for v in me.vertices]
    zs = [v.co.z for v in me.vertices]
    off = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, min(zs)))
    me.transform(Matrix.Translation(-off))
    K.finish(ob, angle=8 if natural else 35)
    me.calc_loop_triangles()
    ob["item_id"] = item_id
    return ob


def size_of(ob):
    vs = [v.co for v in ob.data.vertices]
    return tuple(round(max(v[i] for v in vs) - min(v[i] for v in vs), 3) for i in range(3))


def main_build(ids, fbx):
    rows = []
    for i in ids:
        reset_scene()
        ob = build(i)
        tris = len(ob.data.loop_triangles)
        rows.append((i, tris, size_of(ob)))
        K.export(os.path.join(BLEND_DIR, i + ".blend"), os.path.join(FBX_DIR, i + ".fbx") if fbx else None)
    print("\n[materiais] resumo (id, triângulos, tamanho x/y/z em m)")
    for i, t, s in rows:
        lim = 3000 if i in ("electronics_kit", "catalyst", "seeds", "nuclear_fuel", "polymers") else 1500
        print(f"   {i:16s} {t:5d} tris  {s[0]:.2f} × {s[1]:.2f} × {s[2]:.2f}  {'OK' if t <= lim else 'ACIMA DE ' + str(lim)}")


# ---------------------------------------------------------------- renders
def ochre_ground(size=40):
    m = K.node_mat("_ochre", lin("A8683A"), 0.95)
    nt = m.node_tree
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 3.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.15
    nt.links.new(nz.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], nt.nodes.get("Principled BSDF").inputs["Normal"])
    return K.plane("_ground", size, m)


def area(name, energy, size, loc, target):
    d = bpy.data.lights.new(name, "AREA")
    d.energy, d.size = energy, size
    o = bpy.data.objects.new(name, d)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(o)
    return o


def render_sheet(ver, samples, res):
    reset_scene()
    sc = K.setup_render(res=res, samples=samples)
    print("[materiais] folha no dispositivo:", sc.cycles.device)
    K.world((0.62, 0.62, 0.63), (0.5, 0.5, 0.52), 0.9)
    ochre_ground()
    K.sun(3.0, (1, 0.97, 0.92), (48, 0, 30), angle=6)
    cols, sp = 6, 0.62
    for k, i in enumerate(ITEMS):
        ob = build(i)
        row, col = divmod(k, cols)
        ob.location = ((col - (cols - 1) / 2) * sp, (row - 1.5) * -sp * 1.25, 0)
    K.camera((0, -0.3, 0.1), -90, 52, 5.6, lens=50)
    jpg(sc)
    K.render(os.path.join(OUT, f"{ver}_folha.jpg"))


def render_items(ver, samples, size=360):
    """Uma foto 3/4 de estúdio por item, montadas numa folha 6×4 (mesma ordem da folha de ícones)."""
    import numpy as np
    reset_scene()
    sc = K.setup_render(res=(size, size), samples=samples)
    print("[materiais] fotos por item no dispositivo:", sc.cycles.device)
    K.world((0.09, 0.13, 0.17), (0.06, 0.08, 0.1), 1.0)
    K.plane("_ground", 40, K.node_mat("_grey", (0.3, 0.3, 0.31), 0.9))
    K.sun(3.5, (1, 0.97, 0.92), (50, 0, 30), angle=6)
    area("_fill", 40, 2.0, (-1.5, -1.0, 1.2), (0, 0, 0.1))
    obs = [build(i) for i in ITEMS]
    tiles = []
    for ob in obs:
        for o in obs:
            o.hide_render = o is not ob
        s = size_of(ob)
        ext = max(s[0], s[1], s[2] * 1.2)
        for o in list(bpy.data.objects):
            if o.type == "CAMERA":
                bpy.data.objects.remove(o, do_unlink=True)
        K.camera((0, 0, s[2] * 0.42), -62, 26, ext * 2.0 + 0.12, lens=50)
        p = os.path.join(OUT, f"_tmp_{ob.name}.png")
        K.render(p)
        im = bpy.data.images.load(p)
        a = np.empty(size * size * 4, np.float32)
        im.pixels.foreach_get(a)
        tiles.append(a.reshape(size, size, 4))
        bpy.data.images.remove(im)
        os.remove(p)
    cols, rows = 6, 4
    blank = np.zeros((size, size, 4), np.float32)
    blank[..., 3] = 1
    tiles += [blank] * (cols * rows - len(tiles))
    grid = np.concatenate([np.concatenate(tiles[r * cols:(r + 1) * cols], axis=1) for r in range(rows)][::-1], axis=0)
    grid[..., 3] = 1
    save_jpg(size * cols, size * rows, grid.ravel(), os.path.join(OUT, f"{ver}_itens.jpg"))


def render_bench(ver, samples, res):
    import moveis as MV
    import moveis_comum as MC
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MC.make_materials()
    make_materials()
    root, bench, meta = MV.make_item("bancada_lab")
    bz = [(bench.matrix_world @ Vector(c)) for c in bench.bound_box]
    yb = min(v.y for v in bz) + 0.012  # frente do tampo
    zt = 0.93
    place = [("martian_soil", -0.62, yb + 0.2, 0.3), ("samples", -0.2, yb + 0.11, 0.0),
             ("nitrogen", 0.3, yb + 0.3, 0.0), ("fluorite", 0.6, yb + 0.22, 0.5),
             ("catalyst", 0.92, yb + 0.3, 0.3), ("ice", 1.25, yb + 0.24, 0.2)]
    for i, x, y, rz in place:
        ob = build(i)
        ob.location = (x, y, zt)
        ob.rotation_euler = (0, 0, rz)
    sc = K.setup_render(res=res, samples=samples)
    print("[materiais] bancada no dispositivo:", sc.cycles.device)
    K.world((0.75, 0.55, 0.42), (0.35, 0.3, 0.28), 0.7)
    floor = K.plane("_floor", 20, K.node_mat("_floorm", (0.35, 0.34, 0.33), 0.7))
    floor.location.y = -2
    K.sun(2.0, (1, 0.9, 0.8), (55, 0, -25), angle=8)
    area("_key", 150, 1.5, (0.5, -2.2, 2.4), (0.35, yb + 0.3, zt))
    area("_fill", 50, 2.0, (-1.5, -1.5, 1.6), (0.0, yb + 0.3, zt))
    K.camera((0.32, yb + 0.3, zt + 0.12), -80, 26, 3.1, lens=45)
    jpg(sc)
    K.render(os.path.join(OUT, f"{ver}_bancada.jpg"))


def save_jpg(w, h, px, path):
    img = bpy.data.images.new("_sheet", w, h, alpha=False)
    img.pixels.foreach_set(px)
    img.filepath_raw = path
    img.file_format = "JPEG"
    img.save()
    bpy.data.images.remove(img)
    print("[materiais] salvo:", path)


def jpg(sc):
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 90


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    os.makedirs(OUT, exist_ok=True)
    if "render" in args:
        rest = [a for a in args if a != "render"]
        ver = rest[0] if rest else "v1"
        final = "final" in rest
        what = set(rest[1:]) - {"final"} or {"folha", "itens", "bancada"}
        smp = 160 if final else 24
        if "itens" in what:
            render_items(ver, 96 if final else 16)
        if "folha" in what:
            render_sheet(ver, smp, (2400, 1500) if final else (1600, 1000))
        if "bancada" in what:
            render_bench(ver, smp, (1920, 1200) if final else (1280, 800))
        return
    ids = [a for a in args if a in ITEMS] or ITEMS
    main_build(ids, "fbx" in args)


if __name__ == "__main__":
    main()
