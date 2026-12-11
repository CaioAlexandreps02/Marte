"""Miniaturas das construções para a aba Construção do PAD (Caio 11/12/2026).

Para cada "model" de Data/buildings.json, importa Unity/Assets/Art/<model>.fbx e renderiza uma imagem 3/4 com fundo
transparente em Unity/Assets/Resources/BuildThumbs/<model>.png (o PAD carrega por Resources.Load).
Uso: blender -b -P ferramentas/blender/miniaturas.py [-- Base/garagem ...]
Rodar de novo quando um modelo ou o catálogo mudar. Render na GPU (CLAUDE.md).
"""
import json, math, re, sys
from pathlib import Path
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / "Unity/Assets/Art"
OUT = ROOT / "Unity/Assets/Resources/BuildThumbs"
SIZE = 256

text = (ROOT / "Data/buildings.json").read_text(encoding="utf-8")
catalog = json.loads(re.sub(r"^\s*//.*$", "", text, flags=re.M))
models = sorted({b["model"] for b in catalog if b.get("model")})
only = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []   # ex.: -- Base/garagem (só essas)
models = [m for m in models if not only or m in only]


def setup_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = kind
            prefs.get_devices()
            if any(d.type == kind for d in prefs.devices):
                for d in prefs.devices:
                    d.use = d.type == kind
                sc.cycles.device = "GPU"
                print(f"[miniaturas] Cycles {kind} GPU")
                break
        except TypeError:
            continue
    sc.cycles.samples = 32
    sc.cycles.use_denoising = True
    sc.render.film_transparent = True
    sc.render.resolution_x = sc.render.resolution_y = SIZE
    sc.view_settings.view_transform = "AgX"
    world = bpy.data.worlds.new("W")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.6, 0.66, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.8
    sc.world = world
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 3.5
    sun.rotation_euler = (math.radians(50), 0, math.radians(35))
    sc.collection.objects.link(sun)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    cam.data.lens = 50
    sc.collection.objects.link(cam)
    sc.camera = cam
    return sc, cam


for model in models:
    fbx = ART / f"{model}.fbx"
    if not fbx.exists():
        print(f"[miniaturas] sem FBX: {model}")
        continue
    sc, cam = setup_scene()
    bpy.ops.import_scene.fbx(filepath=str(fbx))
    meshes = [o for o in sc.objects if o.type == "MESH"]
    pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    center, radius = (lo + hi) / 2, (hi - lo).length / 2
    direction = Vector((1.0, -1.25, 0.8)).normalized()   # 3/4, de cima, como os renders de estúdio
    cam.location = center + direction * radius / math.sin(math.radians(18)) * 1.05
    cam.rotation_euler = (center - cam.location).to_track_quat("-Z", "Y").to_euler()
    out = OUT / f"{model}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    sc.render.filepath = str(out)
    bpy.ops.render.render(write_still=True)
    print(f"[miniaturas] {model}")
