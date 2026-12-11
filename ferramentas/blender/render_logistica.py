"""Renders de conferência de logistica.py (canos, tanque de fluido, conector do tubo). Sempre na GPU (kit_comum).

Uso (da raiz do repo):
    blender -b --python ferramentas/blender/render_logistica.py -- v1                  # tudo, rápido
    blender -b --python ferramentas/blender/render_logistica.py -- v3 final            # qualidade final
    blender -b --python ferramentas/blender/render_logistica.py -- v2 pecas cano_t     # só partes (pecas|folha|tanques|conector)
Saída (JPEG): design/fabrica/modelos/logistica/{v}_<peça>.jpg, {v}_folha.jpg, {v}_tanques.jpg, {v}_conector_com_tubos.jpg.
As faixas M_FluidBand são tingidas aqui como o Unity fará: azul água, branco O₂, verde metano.
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fabrica as FB  # noqa: E402
import kit_comum as K  # noqa: E402
import logistica as LG  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["v1"]
VER = ARGS[0]
FINAL = "final" in ARGS
SAMPLES = 128 if FINAL else 24
RES = (1920, 1080) if FINAL else (1280, 720)
REST = [a for a in ARGS[1:] if a != "final"]
WHAT = set(a for a in REST if a not in LG.PIECES) or {"pecas", "folha", "tanques", "conector"}
ONLY = [a for a in REST if a in LG.PIECES] or list(LG.PIECES)
OUT = os.path.join(K.ROOT, "design", "fabrica", "modelos", "logistica")
FLUIDS = {"agua": "2A7FE0", "o2": "F2F4F5", "metano": "3DBA3A"}
T = Matrix.Translation


def setup(res=RES):
    sc = K.setup_render(res, SAMPLES)
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 90
    return sc


def shot(name):
    os.makedirs(OUT, exist_ok=True)
    K.render(os.path.join(OUT, f"{VER}_{name}.jpg"))


def bbox(roots):
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for r in roots for o in [r] + list(r.children_recursive)
           if o.type == "MESH" for c in o.bound_box]
    return (Vector([min(p[i] for p in pts) for i in range(3)]), Vector([max(p[i] for p in pts) for i in range(3)]))


def tint(root, fluid):
    """Troca M_FluidBand pela cor do fluido (o que o Unity faz por rede)."""
    name = "M_FluidBand_" + fluid
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = K.principled(name, K.lin(FLUIDS[fluid]), 0.4, noise=0.03, ao=0.6)
    for o in [root] + list(root.children_recursive):
        if o.type == "MESH":
            for i, m in enumerate(o.data.materials):
                if m and m.name.startswith("M_FluidBand"):
                    o.data.materials[i] = mat


def get(root, n):
    return next(o for o in root.children_recursive if o.name.split(".")[0] == n)


def snap(piece, sock, target_mw):
    bpy.context.view_layer.update()
    piece.matrix_world = target_mw @ Matrix.Rotation(math.pi, 4, "Y") @ (piece.matrix_world.inverted() @ get(piece, sock).matrix_world).inverted()


def render_pieces():
    for name in ONLY:
        LG.reset_scene()
        setup()
        r = LG.build(name)
        tint(r, "agua")
        if name == "tanque_fluido":
            get(r, "FluidLevel").scale.z = 0.6
        lo, hi = bbox([r])
        K.studio()
        K.camera((lo + hi) / 2, -58, 22, max((hi - lo).length * 1.5, 2.2), lens=35)
        shot(name)


def render_sheet():
    """Kit inteiro nas 3 cores (linhas), como fluidos-v1/flu_01_kit."""
    LG.reset_scene()
    setup()
    roots = []
    kit = (("cano_reto", 0.0, 0.5), ("cano_curva", 3.0, 0.0), ("cano_t", 4.4, 0.0), ("cano_valvula", 5.6, 0.0),
           ("cano_suporte", 6.6, 0.0), ("cano_parede", 7.4, 0.0))
    for row, fluid in enumerate(FLUIDS):
        y = row * 1.6
        for name, x, sc in kit:
            r = LG.build(name)
            if name == "cano_reto":
                r.scale = (sc, 1, 1)
            r.location = (x - 1.0, y, 0)
            tint(r, fluid)
            roots.append(r)
    lo, hi = bbox(roots)
    K.studio(200)
    K.camera((lo + hi) / 2 + Vector((0, 0, -0.3)), -78, 30, 11.5, lens=35)
    shot("folha")


def render_tanks():
    LG.reset_scene()
    setup()
    roots = []
    for i, (fluid, lvl) in enumerate(zip(FLUIDS, (0.8, 0.45, 0.65))):
        r = LG.build("tanque_fluido")
        r.location = (2.6 * (i - 1), 0, 0)
        tint(r, fluid)
        get(r, "FluidLevel").scale.z = lvl
        for sock, d in (("Pipe_In_1", -1), ("Pipe_Out_1", 1)):
            p = LG.build("cano_valvula")
            tint(p, fluid)
            snap(p, "Socket_A" if d > 0 else "Socket_B", get(r, sock).matrix_world)
            roots.append(p)
        roots.append(r)
    lo, hi = bbox(roots)
    K.studio(200)
    K.camera((lo + hi) / 2, -90, 12, 9.0, lens=35)
    shot("tanques")


def render_connector():
    """Conector com 4 tubos de cápsulas encaixados (regra de socket) + a peça sozinha de perto."""
    LG.reset_scene()
    setup()
    c = LG.build("tubo_transporte_conector")
    roots = [c]
    for s in ("Socket_A", "Socket_B", "Socket_C", "Socket_D"):
        t = FB.build("tubo_transporte_reto")
        snap(t, "Socket_B" if s == "Socket_A" else "Socket_A", get(c, s).matrix_world)
        roots.append(t)
    lo, hi = bbox(roots)
    K.studio(200)
    K.camera(Vector((0, 0, 0.9)), -55, 28, 7.5, lens=35)
    shot("conector_com_tubos")


def render_moisture():
    """Extrator de umidade v2 (domo) em 3/4 e de perto, e lado a lado com o v1 (brocas) — fabrica.py."""
    D = os.path.join(K.ROOT, "design", "fabrica", "modelos", "extrator_umidade_domo")
    for name, az, el, dist, tgt in (("34", -58, 24, 7.5, None), ("perto", -40, 14, 4.2, Vector((0.2, -0.3, 0.9)))):
        LG.reset_scene()
        setup()
        r = FB.build("extrator_umidade_domo")
        get(r, "WaterLevel").scale.z = 0.6
        lo, hi = bbox([r])
        K.studio()
        K.camera(tgt or (lo + hi) / 2, az, el, dist, lens=35)
        os.makedirs(D, exist_ok=True)
        K.render(os.path.join(D, f"{VER}_{name}.jpg"))
    LG.reset_scene()
    setup()
    a = FB.build("extrator_umidade")
    a.location = (-2.6, 0, 0)
    b = FB.build("extrator_umidade_domo")
    b.location = (2.6, 0, 0)
    lo, hi = bbox([a, b])
    K.studio(200)
    K.camera((lo + hi) / 2, -70, 22, 13.0, lens=35)
    K.render(os.path.join(D, f"{VER}_lado_a_lado_v1_v2.jpg"))


if "umidade" in WHAT:
    render_moisture()
if "pecas" in WHAT:
    render_pieces()
if "folha" in WHAT:
    render_sheet()
if "tanques" in WHAT:
    render_tanks()
if "conector" in WHAT:
    render_connector()
