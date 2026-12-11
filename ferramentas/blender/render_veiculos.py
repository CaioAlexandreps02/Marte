"""Renders de conferência dos veículos (D23). Sempre na GPU (kit_comum.setup_render: OptiX, senão CUDA).

Uso (da raiz do repo):
    blender -b --python ferramentas/blender/render_veiculos.py -- v1                    # tudo, rápido (poucas amostras)
    blender -b --python ferramentas/blender/render_veiculos.py -- v1 final              # qualidade final
    blender -b --python ferramentas/blender/render_veiculos.py -- v1 folha doca expedicao pecas rover_aberto

Gera em design/veiculos/modelos/: {v}_<peca>.png (estúdio 3/4), {v}_folha.png (frota, como vei_01),
{v}_doca.png (rover pressurizado acoplado pelo Socket_Dock), {v}_expedicao.png (rover aberto em Marte).
Rover pressurizado v2 (só quando pedido): ... -- v1 rover2 [final] → design/veiculos/modelos/rover_pressurizado_v2/
{v}_34_frente.jpg, {v}_34_traseira.jpg, {v}_interior.jpg e {v}_folha.jpg (frente, lado, topo e traseira, como rov_04).
"""
import math
import os
import random
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import corredores  # noqa: E402
import domo_pequeno  # noqa: E402
import kit_comum as K  # noqa: E402
import montar_base as MBASE  # noqa: E402
import montar_doca as MD  # noqa: E402
import veiculos as V  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["v1"]
VER = ARGS[0]
FINAL = "final" in ARGS
ARGS = [a for a in ARGS if a != "final"]
SAMPLES = 128 if FINAL else 24
RES = (1920, 1080) if FINAL else (1280, 720)
WHAT = set(a for a in ARGS[1:] if a not in V.PIECES) or {"pecas", "folha", "doca", "expedicao"}
ROV2 = os.path.join(K.ROOT, "design", "veiculos", "modelos", "rover_pressurizado_v2")
ONLY = [a for a in ARGS[1:] if a in V.PIECES]
OUT = os.path.join(K.ROOT, "design", "veiculos", "modelos")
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


def place(name, at, yaw=0.0):
    r = V.build(name)
    r.matrix_world = T(Vector((at[0], at[1], 0))) @ Matrix.Rotation(math.radians(yaw), 4, "Z")
    return r


def render_pieces():
    for name in ONLY or list(V.PIECES):
        V.reset_scene()
        K.setup_render(RES, SAMPLES)
        r = V.build(name)
        lo, hi = bbox([r])
        c = (lo + hi) / 2
        rad = (hi - lo).length / 2
        K.studio()
        az = {"rover_pressurizado": 38, "poste_recarga": -70}.get(name, -58)
        el = 20
        K.camera(c, az, el, rad * 2.9, lens=35)
        K.render(out(name))


SHEET = (("rover_aberto", (-11.5, 8)), ("rover_minerador", (-1.5, 9)), ("rover_pressurizado", (10, 9)),
         ("caminhao_carga", (-0.5, 0.5)),
         ("trator_terraplanagem", (1.5, -6.5)), ("poste_recarga", (9.5, -5.5)))


def render_sheet():
    V.reset_scene()
    K.setup_render(RES, SAMPLES)
    roots = [place(n, at, yaw=-55 if n != "poste_recarga" else 20) for n, at in SHEET]
    lo, hi = bbox(roots)
    K.studio(800)
    K.camera((lo + hi) / 2 + Vector((0, 0.6, -1.5)), -90, 34, 41, lens=50)
    K.render(out("folha"))


def mars_sky():
    K.world((0.26, 0.1, 0.035), (0.6, 0.25, 0.085), 1.0)   # horizonte caramelo, zênite mais escuro


def mesas(seed=5, n=12, r0=330, r1=420, a0=40, a1=140):
    """Mesas bem distantes no horizonte (caixas achatadas e chanfradas)."""
    rnd = random.Random(seed)
    mat = K.mars_ground_mat("_mesa")
    mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (0.36, 0.17, 0.07, 1)
    for i in range(n):
        a = math.radians(a0 + (a1 - a0) * (i + rnd.random() * 0.6) / n)
        d = rnd.uniform(r0, r1)
        bpy.ops.mesh.primitive_cylinder_add(vertices=9, radius=1, depth=1,
                                            location=(d * math.cos(a), d * math.sin(a), 0))
        o = bpy.context.active_object
        o.name = "_mesa"
        h = rnd.uniform(14, 34)
        o.scale = (rnd.uniform(40, 90), rnd.uniform(20, 40), h)
        o.location.z = h / 2 - 1
        o.rotation_euler.z = rnd.uniform(0, 6)
        bev = o.modifiers.new("b", "BEVEL")
        bev.width, bev.segments = 0.15, 2
        o.data.materials.append(mat)


def ground(cx, cy, size=900):
    g = MBASE.Ground(0.0, 0, 0, 0)
    g.build(cx, cy, size=size, step=4.0)
    return g


def background_base(at, rot=0.0):
    links = []
    m1 = domo_pequeno.build()
    m1.matrix_world = T(Vector(at)) @ Matrix.Rotation(math.radians(rot), 4, "Z")
    lg = corredores.build("tubo_longo")
    MBASE.snap(lg, "Socket_A", m1, "Socket_E", links)
    m2 = domo_pequeno.build()
    MBASE.snap(m2, "Socket_W", lg, "Socket_B", links)
    return [m1, lg, m2]


def render_dock():
    info = MD.montar()
    K.setup_render(RES, SAMPLES)
    rp = info["rover"].matrix_world.translation
    g = ground(rp.x - 4, rp.y + 10)
    MBASE.rocks(g, [(Vector((4, 0)), 14.0), (Vector((rp.x, rp.y)), 7.0), (Vector((-16, 22)), 14)], n=90,
                cx=rp.x - 4, cy=rp.y + 4, spread=40)
    background_base((-16, 24, 0), rot=15)
    mesas(a0=50, a1=130)
    mars_sky()
    K.sun(4.0, (1, 0.86, 0.68), (55, 0, -35), angle=2)
    K.camera((rp.x - 1.8, rp.y, 1.9), -78, 8, 22.5, lens=35)
    K.render(out("doca"))


def render_expedition():
    V.reset_scene()
    K.setup_render(RES, SAMPLES)
    rover = place("rover_aberto", (0, 0), yaw=200)     # frente (−Y local) virada pra base (+Y)
    for o in rover.children:
        if o.name.startswith("Wheel_F"):
            o.rotation_euler.z = math.radians(-12)
    g = ground(0, 40)
    MBASE.rocks(g, [(Vector((0, 0)), 3.5), (Vector((14, 48)), 22)], n=160, cx=0, cy=30, spread=60)
    background_base((6, 48, 0), rot=-8)
    background_base((26, 58, 0), rot=25)
    mesas(a0=30, a1=150)
    mars_sky()
    K.sun(3.6, (1, 0.8, 0.58), (72, 0, 150), angle=1.5)
    K.camera((0.0, 3.0, 1.2), -122, 12, 11.5, lens=32)
    K.render(out("expedicao"))


def see_through():
    """Só no render: o vidro M_Window fica transparente (no Unity o StructureViews faz o mesmo com o objeto Glass)."""
    b = bpy.data.materials["M_Window"].node_tree.nodes.get("Principled BSDF")
    b.inputs["Emission Strength"].default_value = 0.0
    b.inputs["Base Color"].default_value = (0.75, 0.85, 0.9, 1)
    b.inputs["Roughness"].default_value = 0.02
    b.inputs["Transmission Weight"].default_value = 1.0
    b.inputs["IOR"].default_value = 1.05


def astronaut(at, yaw=0.0):
    """Astronauta do jogo (FBX do Unity) com 1,8 m, de pé em `at` (escala)."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=os.path.join(K.ROOT, "Unity", "Assets", "Art", "Characters", "Astronaut", "Astronaut.fbx"))
    new = [o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in new if o.type == "MESH" for c in o.bound_box]
    h = max(p.z for p in pts) - min(p.z for p in pts)
    piv = bpy.data.objects.new("Astro", None)
    bpy.context.scene.collection.objects.link(piv)
    for o in new:
        if o.parent is None:
            o.parent = piv
    piv.scale = (1.8 / h,) * 3
    piv.rotation_euler.z = math.radians(yaw)
    piv.location = (at[0], at[1], -min(p.z for p in pts) * 1.8 / h)


def jpg_render(path):
    sc = bpy.context.scene
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 90
    K.render(path)


def render_rover2():
    import numpy as np
    os.makedirs(ROV2, exist_ok=True)
    V.reset_scene()
    sc = K.setup_render(RES, SAMPLES)
    r = V.build("rover_pressurizado")
    see_through()
    lo, hi = bbox([r])
    c = (lo + hi) / 2
    K.studio()
    astronaut((2.4, -2.6), yaw=160)
    for tag, az, el in (("34_frente", -128, 14), ("34_traseira", 50, 16)):
        K.clear_scene_extras()
        K.plane("_ground", 400, K.node_mat("_grey", (0.55, 0.55, 0.56), 0.9))
        K.sun(3.0, (1, 0.98, 0.95), (50, 0, 20), angle=8)
        K.camera(c, az, el, 11.5, lens=35)
        jpg_render(os.path.join(ROV2, f"{VER}_{tag}.jpg"))
    K.clear_scene_extras()                      # cabine vista do banco do motorista
    K.sun(3.0, (1, 0.98, 0.95), (50, 0, 160), angle=8)
    cam = K.camera((0.3, -4.6, 2.2), 0, 0, 1, lens=16)
    cam.location = (0.5, -1.75, 2.13)          # olho do motorista (Driver + 0,75)
    cam.rotation_euler = (Vector((0.2, -4.6, 1.8)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    jpg_render(os.path.join(ROV2, f"{VER}_interior.jpg"))
    # folha: frente, lado (frente à esquerda), topo e traseira, em projeção ortográfica
    w, h = RES[0] // 2, RES[1] // 2
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.image_settings.file_format = "PNG"
    for o in bpy.data.objects:
        top = o
        while top.parent:
            top = top.parent
        if top.name == "Astro":
            o.hide_render = True
    tiles = []
    for az, el, sc_ in ((-90, 0, 7.6), (0, 0, 9.2), (0, 89.9, 9.2), (90, 0, 7.6)):
        K.clear_scene_extras()
        K.sun(3.0, (1, 0.98, 0.95), (50, 0, 20 if az != 90 else 160), angle=8)
        K.camera(c, az, el, 40, ortho=sc_)
        tmp = os.path.join(ROV2, "_tmp.png")
        K.render(tmp)
        im = bpy.data.images.load(tmp)
        a = np.empty(w * h * 4, np.float32)
        im.pixels.foreach_get(a)
        tiles.append(a.reshape(h, w, 4))
        bpy.data.images.remove(im)
        os.remove(tmp)
    grid = np.concatenate([np.concatenate(tiles[2:], axis=1), np.concatenate(tiles[:2], axis=1)], axis=0)
    grid[..., 3] = 1
    img = bpy.data.images.new("_sheet", w * 2, h * 2, alpha=False)
    img.pixels.foreach_set(grid.ravel())
    img.filepath_raw = os.path.join(ROV2, f"{VER}_folha.jpg")
    img.file_format = "JPEG"
    img.save()
    print("render:", img.filepath_raw)


if "rover2" in WHAT:
    render_rover2()
    WHAT = set()
if "pecas" in WHAT:
    render_pieces()
if "folha" in WHAT:
    render_sheet()
if "doca" in WHAT:
    render_dock()
if "expedicao" in WHAT:
    render_expedition()
