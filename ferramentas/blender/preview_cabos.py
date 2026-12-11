"""Prévia dos cabos de energia (D40): importa os FBX do Unity, gira cada peça para a tomada olhar o poste e desenha
catenárias entre os empties Socket_Power (a mesma curva do CableViews.cs: reta + parábola de flecha 0,1 + 4% do vão).

Uso (da raiz do repo, Cycles na GPU):
    blender -b --python ferramentas/blender/preview_cabos.py                 # geral + 2 closes
    blender -b --python ferramentas/blender/preview_cabos.py -- --amostras 32

Saída: design/energia/cabos-preview/v2_geral.png, v2_close_forno.png, v2_close_bateria.png.
Peça sem Socket_Power cai no topo dos bounds (como o fallback do Unity) e aparece no log.
"""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit_comum as K  # noqa: E402

ART = os.path.join(K.ROOT, "Unity", "Assets", "Art")
OUT = os.path.join(K.ROOT, "design", "energia", "cabos-preview")

# (fbx em Art, posição xy) — o poste fica na origem
PIECES = [
    ("Fabrica/painel_solar", (-9, 7)),
    ("Fabrica/painel_rastreador", (-13, -1)),
    ("Fabrica/bateria", (-7, -8)),
    ("Fabrica/minerador", (8, 8)),
    ("Fabrica/forno_reducao", (13, -1)),
    ("Fabrica/montadora", (8, -10)),
    ("Base/domo_pequeno", (-2, 18)),
]


def imp(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=os.path.join(ART, path + ".fbx"))
    new = [o for o in bpy.data.objects if o not in before]
    roots = [o for o in new if o.parent is None]
    bpy.context.view_layer.update()
    return new, roots


def socket(objs, name="Socket_Power"):
    """(posição, direção) do empty; sem ele, topo do centro dos bounds (fallback do CableViews)."""
    for o in objs:
        if o.name.split(".")[0] == name:
            return o.matrix_world.translation.copy(), o.matrix_world.col[2].xyz.normalized()
    pts = [o.matrix_world @ Vector(c) for o in objs if o.type == "MESH" for c in o.bound_box]
    print(f"[cabos] SEM {name}: usando topo dos bounds")
    c = sum(pts, Vector()) / len(pts)
    return Vector((c.x, c.y, max(p.z for p in pts))), Vector((0, 0, 1))


def place(path, xy, target=Vector((0, 0, 0))):
    """Importa na origem e gira em Z para a tomada apontar para `target`."""
    objs, roots = imp(path)
    p, d = socket(objs)
    want = math.atan2(target.y - xy[1], target.x - xy[0])
    yaw = want - math.atan2(d.y, d.x) if d.xy.length > 0.1 else 0.0
    for r in roots:
        r.rotation_euler[2] += yaw
        r.location = (xy[0], xy[1], 0)
    bpy.context.view_layer.update()
    return objs


def cable(a, b, mat, i):
    cu = bpy.data.curves.new(f"cabo{i}", "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = 0.03
    sp = cu.splines.new("POLY")
    n = 24
    sp.points.add(n - 1)
    sag = 0.1 + 0.04 * (b - a).length
    for k in range(n):
        t = k / (n - 1)
        p = a.lerp(b, t)
        p.z -= sag * 4 * t * (1 - t)
        sp.points[k].co = (p.x, p.y, p.z, 1)
    ob = bpy.data.objects.new(f"cabo{i}", cu)
    ob.data.materials.append(mat)
    bpy.context.scene.collection.objects.link(ob)


def shot(name, loc, tgt, lens=50):
    sc = bpy.context.scene
    cam = sc.camera
    cam.data.lens = lens
    cam.location = loc
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    K.render(os.path.join(OUT, name))


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    samples = int(args[args.index("--amostras") + 1]) if "--amostras" in args else 64
    bpy.ops.wm.read_factory_settings(use_empty=True)
    os.makedirs(OUT, exist_ok=True)
    pole = imp("Fabrica/poste_energia")[0]
    pa, _ = socket(pole, "Socket_Power")
    pb, _ = socket(pole, "Socket_Power_2")
    mat = K.node_mat("Cable", (0.03, 0.03, 0.035), 0.6)
    placed = {}
    for i, (path, xy) in enumerate(PIECES):
        objs = place(path, xy)
        s, d = socket(objs)
        placed[path] = (s, d)
        print(f"[cabos] {path}: Socket_Power em {tuple(round(v, 2) for v in s)}")
        cable(s, pa if xy[0] < 0 else pb, mat, i)
    # painel → bateria (ligação direta, sem passar pelo poste)
    cable(placed["Fabrica/painel_rastreador"][0], placed["Fabrica/bateria"][0], mat, 99)

    K.plane("_ground", 400, K.mars_ground_mat())
    K.world((0.85, 0.55, 0.38), (0.6, 0.38, 0.25), 0.8)
    K.sun(4.0, (1, 0.9, 0.8), (50, 0, -35))
    K.camera((0, 0, 0), 0, 0, 1)
    K.setup_render((1600, 900), samples)

    shot("v2_geral.png", (4, -40, 15), (0, 2, 2), lens=40)
    for name, path, side in (("v2_close_forno.png", "Fabrica/forno_reducao", 1), ("v2_close_bateria.png", "Fabrica/bateria", -1)):
        s, d = placed[path]
        lat = d.cross(Vector((0, 0, 1))).normalized() * side
        shot(name, s + d * 2.2 + lat * 1.3 + Vector((0, 0, 0.5)), s - Vector((0, 0, 0.15)), lens=45)


if __name__ == "__main__":
    main()
