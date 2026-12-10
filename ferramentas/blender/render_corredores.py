"""Renders de conferência do kit de corredores.

Uso (da raiz do repo):
    blender -b --python ferramentas/blender/render_corredores.py -- v1            # tudo
    blender -b --python ferramentas/blender/render_corredores.py -- v1 folha montagem interior pecas

Gera em design/bases/modelos/corredores/:
    {v}_<peca>.png (estúdio 3/4), {v}_folha_kit.png, {v}_montagem.png, {v}_interior.png
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import corredores  # noqa: E402
import kit_comum as K  # noqa: E402
import montar_base  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["v1"]
VER = ARGS[0]
FINAL = "final" in ARGS          # rodadas intermediárias: poucas amostras + denoise
ARGS = [a for a in ARGS if a != "final"]
SAMPLES = 128 if FINAL else 32
WHAT = set(a for a in ARGS[1:] if a not in corredores.PIECES) or {"pecas", "folha", "montagem", "interior"}
OUT = os.path.join(K.ROOT, "design", "bases", "modelos", "corredores")
os.makedirs(OUT, exist_ok=True)


def out(name):
    return os.path.join(OUT, f"{VER}_{name}.png")


def bbox(roots):
    bpy.context.view_layer.update()
    pts = []
    for r in roots:
        for o in r.children_recursive:
            if o.type == "MESH" and not o.hide_render:
                pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi


def place(root, x, y, rot_deg=0.0):
    root.matrix_world = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(rot_deg), 4, "Z")


def attach_antepara(root, sock, aberta):
    bpy.context.view_layer.update()
    a = corredores.build("antepara")
    a.matrix_world = montar_base.child(root, sock).matrix_world
    hide = "Antepara_Fechada" if aberta else "Antepara_Aberta"
    for o in a.children:
        if montar_base.base_name(o) == hide:
            o.hide_render = True
    return a


def render_pieces():
    for name in [n for n in corredores.PIECES if n in ARGS] or list(corredores.PIECES):
        K.reset_scene(light=True)
        K.setup_render((1600, 900), SAMPLES)
        root = corredores.build(name)
        roots = [root]
        if name == "antepara":
            # mostra as duas folhas lado a lado: fechada em cima do socket, aberta deslocada
            root.matrix_world = Matrix.Translation((0, 0, 1.85)) @ Matrix.Rotation(math.radians(90), 4, "X")
            b = corredores.build("antepara")
            b.matrix_world = Matrix.Translation((3.0, 0, 1.85)) @ Matrix.Rotation(math.radians(90), 4, "X")
            for o in root.children:
                if montar_base.base_name(o) == "Antepara_Aberta":
                    o.hide_render = True
            for o in b.children:
                if montar_base.base_name(o) == "Antepara_Fechada":
                    o.hide_render = True
            roots.append(b)
        lo, hi = bbox(roots)
        c = (lo + hi) / 2
        rad = (hi - lo).length / 2
        K.studio()
        az = {"antepara": -60, "camara_de_ar": -40}.get(name, -125)
        K.camera(c, az, 24, rad * (3.3 if name.startswith("hub") else 2.9), lens=50)
        K.render(out(name))


def render_sheet():
    K.reset_scene(light=True)
    K.setup_render((1920, 1080), SAMPLES)
    dx = 9.0
    roots = []
    row1 = ["tubo_curto", "tubo_longo", "tubo_janelas", "tubo_rampa"]
    row2 = ["hub_L", "hub_T", "hub_X", "camara_de_ar"]
    for i, n in enumerate(row1):
        r = corredores.build(n)
        place(r, (i - 1.5) * dx, 9.0, -12)
        roots.append(r)
    for i, n in enumerate(row2):
        r = corredores.build(n)
        rot = {"hub_L": 180, "hub_T": 180, "hub_X": 0, "camara_de_ar": -30}[n]
        place(r, (i - 1.5) * dx, 0.0, rot)
        roots.append(r)
        for o in r.children:
            if o.name.startswith("Hatch_"):
                o.hide_render = True
    # antepara aberta e fechada, encaixadas num tubo curto virado pra câmera
    for i, aberta in enumerate((True, False)):
        r = corredores.build("tubo_curto")
        place(r, (i - 1.5) * dx + 1.0, -8.0, 90)
        roots.append(r)
        roots.append(attach_antepara(r, "Socket_A", aberta))
    lo, hi = bbox(roots)
    c = (lo + hi) / 2
    K.studio(600)
    K.camera(c + Vector((0.8, 0.0, -1.0)), -94, 33, 61, lens=50)
    K.render(out("folha_kit"))


def mars_sky():
    K.world((0.55, 0.3, 0.16), (0.98, 0.62, 0.34), 1.0)


def render_assembly(info):
    K.setup_render((1920, 1080), SAMPLES)
    g = info["ground"]
    hp = info["hub"].matrix_world.translation
    g.build(hp.x, hp.y - 6, size=220, step=0.5)
    avoid = [(Vector((r.matrix_world.translation.x, r.matrix_world.translation.y)), 7.5) for r in info["roots"]]
    montar_base.rocks(g, avoid, n=90, cx=hp.x, cy=hp.y - 8, spread=40)
    mars_sky()
    K.sun(4.2, (1, 0.86, 0.68), (58, 0, 40), angle=2)
    K.camera(hp + Vector((0, -5.5, -1.0)), -104, 30, 52, lens=35)
    K.render(out("montagem"))


def render_interior(info):
    K.setup_render((1600, 900), SAMPLES * 2)
    longo = info["longo"]
    hp = info["hub"].matrix_world.translation
    a = montar_base.child(longo, "Socket_A").matrix_world.translation
    d = (hp - a)
    d.z = 0
    d.normalize()
    eye = a + d * 0.9 + Vector((0, 0, 0.6))
    tgt = Vector((hp.x, hp.y, eye.z - 0.15))
    cam = K.camera(tgt, 0, 0, 1, lens=22)
    cam.location = eye
    cam.rotation_euler = (tgt - eye).to_track_quat("-Z", "Y").to_euler()
    # luzes de trabalho (só no render): pontos no teto do tubo e no hub
    for t in (0.25, 0.55, 0.85):
        p = a + d * (6.0 * t) + Vector((0, 0, 0.95))
        L = bpy.data.lights.new("Pt", "POINT")
        L.energy, L.color, L.shadow_soft_size = 60, (1, 0.85, 0.65), 0.2
        o = bpy.data.objects.new("Pt", L)
        o.location = p
        bpy.context.scene.collection.objects.link(o)
    L = bpy.data.lights.new("PtH", "POINT")
    L.energy, L.color = 120, (1, 0.9, 0.75)
    o = bpy.data.objects.new("PtH", L)
    o.location = hp + Vector((0, 0, 2.9))
    bpy.context.scene.collection.objects.link(o)
    K.render(out("interior"))


if "pecas" in WHAT:
    render_pieces()
if "folha" in WHAT:
    render_sheet()
if "montagem" in WHAT or "interior" in WHAT:
    info = montar_base.montar()
    if "interior" in WHAT:
        K.clear_scene_extras()
        mars_sky()
        K.sun(4.2, (1, 0.86, 0.68), (58, 0, 40), angle=2)
        info["ground"].build(info["hub"].matrix_world.translation.x, info["hub"].matrix_world.translation.y - 6, size=120, step=1.0)
        render_interior(info)
    if "montagem" in WHAT:
        K.clear_scene_extras()
        render_assembly(info)
