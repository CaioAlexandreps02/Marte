"""Renders de conferência das máquinas da fábrica (D22).

Uso (da raiz do repo):
    blender -b --python ferramentas/blender/render_fabrica.py -- v1                  # tudo, rápido (GPU, poucas amostras)
    blender -b --python ferramentas/blender/render_fabrica.py -- v1 final            # qualidade final
    blender -b --python ferramentas/blender/render_fabrica.py -- v1 folha patio noite pecas forno_reducao

Gera em design/fabrica/modelos/: {v}_<peca>.png (estúdio 3/4), {v}_folha.png, {v}_patio.png, {v}_forno_noite.png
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
import montar_base as MBASE  # noqa: E402
import montar_patio as MP  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["v1"]
VER = ARGS[0]
FINAL = "final" in ARGS
ARGS = [a for a in ARGS if a != "final"]
SAMPLES = 128 if FINAL else 24
RES = (1920, 1080) if FINAL else (1280, 720)
WHAT = set(a for a in ARGS[1:] if a not in FB.PIECES) or {"pecas", "folha", "patio", "noite"}
ONLY = [a for a in ARGS[1:] if a in FB.PIECES]
OUT = os.path.join(K.ROOT, "design", "fabrica", "modelos")
os.makedirs(OUT, exist_ok=True)
T = Matrix.Translation


def out(name):
    return os.path.join(OUT, f"{VER}_{name}.png")


def bbox(roots):
    bpy.context.view_layer.update()
    pts = []
    for r in roots:
        for o in [r] + list(r.children_recursive):
            if o.type == "MESH" and not o.hide_render:
                pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi


CELLS = {"sinterizadora": [(-2, 0), (2, 0)], "sabatier": [(-2, 0), (2, 0)],
         "forno_reducao": [(-2, -2), (2, -2), (-2, 2), (2, 2)], "montadora": [(-2, -2), (2, -2), (-2, 2), (2, 2)],
         "moxie": [(0, 0)], "extrator_umidade": [(0, 0)]}


def machine_on_foundations(name, at=(0, 0), rot=0.0):
    """Máquina sobre as suas fundações (como no conceito); minerador direto no chão; fabricador no piso."""
    base = T((at[0], at[1], 0)) @ Matrix.Rotation(math.radians(rot), 4, "Z")
    roots = []
    cells = CELLS.get(name, [])
    for c in cells:
        f = FB.build("fundacao_4x4")
        f.matrix_world = base @ T((c[0], c[1], 0))
        roots.append(f)
    m = FB.build(name)
    m.matrix_world = base @ T((0, 0, FB.FOUND_TOP if cells else 0))
    roots.append(m)
    return m, roots


def render_pieces():
    for name in ONLY or list(FB.PIECES):
        FB.reset_scene()
        K.setup_render(RES, SAMPLES)
        if name in FB.MACHINES:
            m, roots = machine_on_foundations(name)
        else:
            m = FB.build(name)
            roots = [m]
            rnd = random.Random(2)
            if name == "tubo_transporte_reto":
                MP.trays(m, "minerio", rnd)
                for s in (-1.0, 1.0):
                    sp = FB.build("tubo_transporte_suporte")
                    sp.matrix_world = T((s, 0, 0))
            elif name == "tubo_transporte_curva":
                MP.trays_curve(m, "minerio", rnd)
            elif name == "bandeja":
                MP.item("minerio", Matrix.Identity(4), rnd)
        lo, hi = bbox(roots)
        c = (lo + hi) / 2
        rad = (hi - lo).length / 2
        K.studio()
        az = {"tubo_transporte_reto": -70, "tubo_transporte_curva": -125, "poste_energia": -110}.get(name, -118)
        el = {"bandeja": 35, "tubo_transporte_reto": 14}.get(name, 22)
        K.camera(c, az, el, rad * (2.9 if name != "poste_energia" else 2.6), lens=35)
        K.render(out(name))


def render_sheet():
    FB.reset_scene()
    K.setup_render(RES, SAMPLES)
    roots, rnd = [], random.Random(5)
    for name, at in (("minerador", (-15, 15)), ("sinterizadora", (-3, 15)), ("forno_reducao", (11, 15)),
                     ("montadora", (-13, 1)), ("moxie", (-1, 1)), ("sabatier", (10, 1))):
        roots += machine_on_foundations(name, at)[1]
    f = FB.build("fundacao_4x4"); f.matrix_world = T((-16, -12, 0)); roots.append(f)
    p = FB.build("poste_energia"); p.matrix_world = T((-9.5, -12, 0)); roots.append(p)
    t = FB.build("tubo_transporte_reto"); t.matrix_world = T((-2.5, -12, 0)); roots.append(t)
    MP.trays(t, "minerio", rnd)
    for s in (-1.0, 1.0):
        sp = FB.build("tubo_transporte_suporte"); sp.matrix_world = T((-2.5 + s, -12, 0))
    cu = FB.build("tubo_transporte_curva"); cu.matrix_world = T((3.5, -13, 0)); roots.append(cu)
    MP.trays_curve(cu, "tijolo", rnd)
    sp = FB.build("tubo_transporte_suporte"); sp.matrix_world = T((7.2, -12.5, 0)); roots.append(sp)
    fab, _ = machine_on_foundations("fabricador", (11.5, -12))
    roots.append(fab)
    lo, hi = bbox(roots)
    K.studio(800)
    K.camera((lo + hi) / 2 + Vector((0, 0.5, -2.5)), -96, 36, 74, lens=50)
    K.render(out("folha"))


def mars_sky():
    K.world((0.55, 0.3, 0.16), (0.98, 0.62, 0.34), 1.0)


def mars_ground(cx, cy, size=260):
    g = MBASE.Ground(0.0, 0, 0, 0)
    g.build(cx, cy, size=size, step=1.0)
    return g


def background_base(at, rot=0.0):
    """Módulos opacos da base ao fundo: módulo — tubo longo — módulo (encaixados por socket)."""
    links = []
    m1 = MP.piece("domo_pequeno")
    m1.matrix_world = T(Vector(at)) @ Matrix.Rotation(math.radians(rot), 4, "Z")
    lg = MP.piece("tubo_longo")
    MP.snap(lg, "Socket_A", m1, "Socket_E", links)
    m2 = MP.piece("domo_pequeno")
    MP.snap(m2, "Socket_W", lg, "Socket_B", links)
    return [m1, lg, m2]


def node_rocks(at, n=14, seed=3, spread=1.8):
    rnd = random.Random(seed)
    mat = FB.MATS["M_Ore"]
    for _ in range(n):
        x, y = at[0] + rnd.uniform(-spread, spread), at[1] + rnd.uniform(-spread, spread)
        s = rnd.uniform(0.25, 0.7)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=s, location=(x, y, s * 0.2))
        o = bpy.context.active_object
        o.name = "_rock"
        o.scale = (rnd.uniform(0.9, 1.5), rnd.uniform(0.8, 1.3), rnd.uniform(0.4, 0.7))
        o.data.materials.append(mat)


def render_yard():
    info = MP.montar()
    K.setup_render(RES, SAMPLES)
    pl = MP.poles([(-11, 10.5, 0), (0, 11, 0), (11, 11, 0), (22, 10.5, 0)])
    MP.drop_cable(pl[1], "Cable_A", (1.0, 8.1, 0.42))
    MP.drop_cable(pl[2], "Cable_A", (9.0, 8.1, 0.42))
    background_base((-2, 30, 0))
    background_base((22, 34, 0), rot=-20)
    for m in info["mins"]:
        node_rocks(m.matrix_world.translation.xy, seed=int(m.matrix_world.translation.y) + 9)
    g = mars_ground(4, 10)
    avoid = [(Vector((4, 0)), 22.0), (Vector((-14, 1)), 4.0), (Vector((-2, 30)), 9.0), (Vector((6, 30)), 9.0),
             (Vector((14, 30)), 9.0), (Vector((22, 34)), 10.0), (Vector((30, 31)), 10.0), (Vector((22, 9)), 3)]
    MBASE.rocks(g, avoid, n=120, cx=4, cy=8, spread=46)
    mars_sky()
    K.sun(4.2, (1, 0.86, 0.68), (55, 0, 35), angle=2)
    K.camera((1.5, 2.0, 0.5), -110, 31, 47, lens=32)
    K.render(out("patio"))


def render_night():
    FB.reset_scene()
    K.setup_render(RES, SAMPLES * 2)
    links, rnd = [], random.Random(4)
    grid = MP.foundations(2, 2, (2, 2, 0), links)
    forno = MP.piece("forno_reducao")
    MP.on_top(forno, grid[(0, 0)], (2, 2))
    lin = MP.tube_line(forno, "In_1", ["reto", "reto"], links)
    lout = MP.tube_line(forno, "Out_1", ["reto", "reto", "reto"], links)
    for t in lin:
        MP.trays(t, "minerio", rnd)
    for t in lout:
        MP.trays(t, "lingote", rnd)
    # suportes fora das fundações: pedestal (só render) do chão até o plano de apoio do tubo
    for t in lin + lout:
        MP.support_under(t, 0.0)
        bpy.context.view_layer.update()
        p = t.matrix_world @ Vector((0, 0, FB.TUBE_Z))
        mb = FB.MB()
        FB.bblk(mb, p.x - 0.12, p.x + 0.12, p.y - 0.15, p.y + 0.15, 0.0, FB.FOUND_TOP, "M_Joint", 0.02)
        FB.bblk(mb, p.x - 0.3, p.x + 0.3, p.y - 0.32, p.y + 0.32, 0.0, 0.06, "M_Metal", 0.015)
        mb.build("_pedestal")
    background_base((-14, 24, 0), rot=10)
    mx = MP.piece("moxie")
    mx.matrix_world = T((-6, 13, 0))
    mars_ground(6, 10, size=200)
    # céu noturno + luz fraca azulada; luzes de trabalho nos postes do deck e nas fundações
    K.world((0.004, 0.007, 0.022), (0.06, 0.045, 0.06), 1.0)
    K.sun(0.25, (0.55, 0.65, 1.0), (60, 0, -30), angle=1)
    for p, e in (((2.4, 1.3, 7.6), 350), ((5.6, 1.3, 7.6), 350), ((11, -1.6, 3.2), 120), ((-4, -1.6, 3.2), 120)):
        L = bpy.data.lights.new("_spot", "SPOT")
        L.energy, L.color, L.spot_size = e, (1, 0.82, 0.6), math.radians(70)
        L.spot_blend = 0.6
        L.shadow_soft_size = 0.3
        o = bpy.data.objects.new("_spot", L)
        o.location = p
        o.rotation_euler = (math.radians(15), 0, 0)
        bpy.context.scene.collection.objects.link(o)
    L = bpy.data.lights.new("_fire", "POINT")
    L.energy, L.color, L.shadow_soft_size = 420, (1, 0.42, 0.1), 0.6
    o = bpy.data.objects.new("_fire", L)
    o.location = (4, 4 - 2.75, 0.65 + 1.95)
    bpy.context.scene.collection.objects.link(o)
    K.camera((4.6, 1.5, 2.9), -42, 9, 15.5, lens=28)
    K.render(out("forno_noite"))


if "pecas" in WHAT:
    render_pieces()
if "folha" in WHAT:
    render_sheet()
if "patio" in WHAT:
    render_yard()
if "noite" in WHAT:
    render_night()
