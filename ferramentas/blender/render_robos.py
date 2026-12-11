"""Renders de conferência: robô único + estação de recarga + fundação de parede (robos.py); e, do lote anterior,
computador de comando (moveis.py) e tijolo marciano (materiais.py). Sempre na GPU (kit_comum.setup_render).

Uso (da raiz do repo):
    blender -b --python ferramentas/blender/render_robos.py -- v1                 # robô/estação, rápido
    blender -b --python ferramentas/blender/render_robos.py -- v3 final           # qualidade final
    blender -b --python ferramentas/blender/render_robos.py -- v2 pecas robo      # só partes (pecas|folha|ferramentas|doca|comp|tijolo)
Saída (JPEG): design/veiculos/modelos/robo_unico/{v}_<peça>_<vista>.jpg, {v}_folha/ferramentas/doca*.jpg,
design/bases/modelos/moveis/computador_comando/{v}_*.jpg, design/materiais/modelos/tijolo_marciano/{v}_*.jpg.
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit_comum as K  # noqa: E402
import robos as RB  # noqa: E402
import veiculos as V  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["v1"]
VER = ARGS[0]
FINAL = "final" in ARGS
SAMPLES = 128 if FINAL else 24
RES = (1920, 1080) if FINAL else (1280, 720)
REST = [a for a in ARGS[1:] if a != "final"]
WHAT = set(a for a in REST if a not in RB.PIECES) or {"pecas", "folha", "ferramentas", "doca"}
ONLY = [a for a in REST if a in RB.PIECES] or list(RB.PIECES)
D_ROB = os.path.join(K.ROOT, "design", "veiculos", "modelos", "robo_unico")
D_COMP = os.path.join(K.ROOT, "design", "bases", "modelos", "moveis", "computador_comando")
D_TIJ = os.path.join(K.ROOT, "design", "materiais", "modelos", "tijolo_marciano")
ASTRO = os.path.join(K.ROOT, "Unity", "Assets", "Art", "Characters", "Astronaut", "Astronaut.fbx")


def setup(res=RES):
    sc = K.setup_render(res, SAMPLES)
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 90
    return sc


def shot(d, name):
    os.makedirs(d, exist_ok=True)
    K.render(os.path.join(d, f"{VER}_{name}.jpg"))


def bbox(roots):
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for r in roots for o in [r] + list(r.children_recursive)
           if o.type == "MESH" for c in o.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    return lo, hi


def astronaut(at, yaw=0.0):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=ASTRO)
    new = [o for o in bpy.data.objects if o not in before]
    roots = [o for o in new if o.parent is None]
    lo, hi = bbox(roots)
    k = 1.8 / (hi.z - lo.z)
    for r in roots:
        r.scale *= k
        r.rotation_euler.z += math.radians(yaw)
        r.location = Vector((at[0], at[1], 0)) - Vector((0, 0, lo.z * k))
    return roots


def tool(root, keep):
    """Deixa só a ferramenta `keep` da mão direita visível no render (no jogo o Unity alterna)."""
    for o in root.children_recursive:
        n = o.name.split(".")[0]
        if n.startswith("Tool_"):
            o.hide_render = n != keep
            for c in o.children_recursive:
                c.hide_render = n != keep


def get(root, n):
    return next(o for o in root.children_recursive if o.name.split(".")[0] == n)


def render_pieces():
    views = {"robo": (("34", -58, 14), ("frente", -90, 6), ("lado", 0, 6), ("tras", 120, 16)),
             "estacao_robos": (("34", -58, 18),), "fundacao_parede": (("34", -58, 22),)}
    for name in ONLY:
        for view, az, el in views[name]:
            RB.reset_scene()
            setup()
            r = RB.build(name)
            if name == "robo":
                tool(r, "Tool_Gripper")
            lo, hi = bbox([r])
            K.studio()
            K.camera((lo + hi) / 2, az, el, (hi - lo).length * 1.6, lens=35)
            shot(D_ROB, f"{name}_{view}")


def render_tools():
    """Close da mão direita com as 3 ferramentas (cada uma num robô) + o robô carregando no Carry_Point."""
    RB.reset_scene()
    setup()
    roots = []
    for i, keep in enumerate(("Tool_Gripper", "Tool_Welder", "Tool_Brush")):
        r = RB.build("robo")
        r.location = (1.15 * i, 0, 0)
        tool(r, keep)
        roots.append(r)
    rb = RB.build("robo")
    rb.location = (-1.3, 0.0, 0)
    tool(rb, "Tool_Gripper")
    bpy.context.view_layer.update()
    cp = get(rb, "Carry_Point").matrix_world.translation
    bpy.ops.mesh.primitive_cube_add(size=1, location=cp)
    c = bpy.context.active_object
    c.scale = (0.62, 0.36, 0.3)
    c.data.materials.append(K.MATS["M_Trim"])
    K.studio(200)
    K.camera(Vector((0.4, -0.3, 0.8)), -105, 14, 4.4, lens=35)
    shot(D_ROB, "ferramentas")


def render_dock():
    """Fundação de parede + estação no Socket_Face (regra de encaixe) + robô docado (Socket_Dock)."""
    RB.reset_scene()
    setup()
    wall = RB.build("fundacao_parede")
    st = RB.build("estacao_robos")
    rb = RB.build("robo")
    tool(rb, "Tool_Gripper")
    bpy.context.view_layer.update()
    st.matrix_world = get(wall, "Socket_Face").matrix_world @ Matrix.Rotation(math.pi, 4, "Y") @ get(st, "Socket_Mount").matrix_world.inverted()
    st.location.x -= 1.0
    bpy.context.view_layer.update()
    rb.matrix_world = get(st, "Socket_Dock").matrix_world @ K.frame(Vector(), Vector((0, -1, 0))).inverted()
    lo, hi = bbox([wall, st, rb])
    K.studio(200)
    for name, az, el, dist, tgt in (("doca", -62, 14, 4.6, Vector((-0.8, -0.8, 1.0))),
                                    ("doca_perto", -20, 12, 2.4, Vector((-1.0, -0.6, 1.15)))):
        K.camera(tgt, az, el, dist, lens=35)
        shot(D_ROB, name)


def render_sheet():
    RB.reset_scene()
    setup()
    roots = []
    for at, yaw in (((-1.0, 0.0), 0), ((0.0, 0.0), 90), ((1.0, 0.0), 180)):
        r = RB.build("robo")
        tool(r, "Tool_Gripper")
        r.matrix_world = T(Vector((at[0], at[1], 0))) @ Matrix.Rotation(math.radians(yaw), 4, "Z")
        roots.append(r)
    try:
        astronaut((2.1, 0.0), 0)
    except Exception as e:  # sem o FBX do astronauta: segue sem
        print("[render] astronauta:", e)
    lo, hi = bbox(roots)
    K.studio(200)
    K.camera(Vector((0.55, 0, 0.9)), -90, 4, 6.2, lens=35)
    shot(D_ROB, "folha")


def render_comp():
    import moveis as MV
    import moveis_comum as MC
    for view, az, el, dist in (("34", -62, 16, 4.2), ("frente", -90, 8, 3.2)):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        MC.make_materials()
        root, ob, meta = MV.make_item("computador_comando")
        sc = setup()
        sc.view_settings.view_transform = "AgX"
        K.world((0.62, 0.62, 0.63), (0.55, 0.55, 0.56), 0.8)
        K.plane("_ground", 60, K.node_mat("_grey", (0.5, 0.5, 0.52), 0.9))
        back = K.plane("_wall", 8, K.node_mat("_wallm", (0.7, 0.66, 0.6), 0.8), loc=(0, 0.03, 2), rot=(math.pi / 2, 0, 0))
        back.visible_shadow = True
        K.sun(2.5, (1, 0.96, 0.9), (55, 0, -25), angle=8)
        K.camera((0, -0.4, 1.0), az, el, dist, lens=35)
        shot(D_COMP, view)


def render_brick():
    import materiais as MA
    for view, az, el in (("34", -60, 28), ("lado", 30, 18)):
        MA.reset_scene()
        sc = setup((1280, 960) if not FINAL else (1600, 1200))
        K.world((0.62, 0.6, 0.6), (0.5, 0.5, 0.52), 0.9)
        K.plane("_ground", 20, K.node_mat("_bench", (0.62, 0.62, 0.64), 0.4))
        K.sun(3.0, (1, 0.96, 0.9), (50, 0, 30), angle=6)
        ob = MA.build("martian_brick")
        K.camera((0, -0.02, 0.06), az, el, 0.85, lens=50)
        shot(D_TIJ, view)


T = Matrix.Translation
if "pecas" in WHAT:
    render_pieces()
if "folha" in WHAT:
    render_sheet()
if "ferramentas" in WHAT:
    render_tools()
if "doca" in WHAT:
    render_dock()
if "comp" in WHAT:
    render_comp()
if "tijolo" in WHAT:
    render_brick()
