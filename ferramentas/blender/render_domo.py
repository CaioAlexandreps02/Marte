"""Renders de conferência do domo pequeno.

Uso (da raiz do repo):
    blender -b ferramentas/blender/saida/domo_pequeno.blend --python ferramentas/blender/render_domo.py -- v1

Gera design/bases/modelos/domo_pequeno/{v}_estudio.png, {v}_marte.png, {v}_lateral.png
"""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit_comum import (ROOT, clear_scene_extras, mars_ground_mat, node_mat, plane, setup_render,  # noqa: E402
                       studio, sun, world)
import kit_comum  # noqa: E402

VER = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "v1"
OUT = os.path.join(ROOT, "design", "bases", "modelos", "domo_pequeno")
TARGET = Vector((0, 0, 2.6))
sc = setup_render((1600, 900), 96)


def camera(az_deg, el_deg, dist, lens=50, ortho=None):
    return kit_comum.camera(TARGET, az_deg, el_deg, dist, lens, ortho)


def render(name):
    kit_comum.render(os.path.join(OUT, f"{VER}_{name}.png"))


os.makedirs(OUT, exist_ok=True)

# (a) estúdio cinza claro, ângulo da folha do kit
clear_scene_extras()
studio(200)
camera(-45, 28, 30, lens=55)
render("estudio")

# (b) Marte: chão ocre, céu caramelo, sol quente
clear_scene_extras()
world((0.42, 0.2, 0.09), (0.98, 0.58, 0.3), 0.9)
mm = mars_ground_mat()
g = plane("_ground", 3000, mm)
sun(4.0, (1, 0.85, 0.66), (55, 0, 35), angle=2)
camera(-50, 10, 30, lens=45)
render("marte")

# (c) lateral ortográfica com grade de 1 m
clear_scene_extras()
world((0.9, 0.9, 0.9), (0.9, 0.9, 0.9), 1.0)
gm = bpy.data.materials.new("_grid")
nt = gm.node_tree
b = nt.nodes.get("Principled BSDF")
nt.nodes.remove(b)
outn = nt.nodes.get("Material Output")
em = nt.nodes.new("ShaderNodeEmission")
tc = nt.nodes.new("ShaderNodeTexCoord")
sep = nt.nodes.new("ShaderNodeSeparateXYZ")
nt.links.new(tc.outputs["Object"], sep.inputs[0])


def line_mask(sock, width):
    fr = nt.nodes.new("ShaderNodeMath")
    fr.operation = "PINGPONG"  # distância à linha inteira mais próxima
    fr.inputs[1].default_value = 0.5
    nt.links.new(sock, fr.inputs[0])
    lt = nt.nodes.new("ShaderNodeMath")
    lt.operation = "LESS_THAN"
    lt.inputs[1].default_value = width
    nt.links.new(fr.outputs[0], lt.inputs[0])
    return lt.outputs[0]


mx = nt.nodes.new("ShaderNodeMath")
mx.operation = "MAXIMUM"
nt.links.new(line_mask(sep.outputs["X"], 0.012), mx.inputs[0])
nt.links.new(line_mask(sep.outputs["Y"], 0.012), mx.inputs[1])
mix = nt.nodes.new("ShaderNodeMix")
mix.data_type = "RGBA"
rgba_in = [s for s in mix.inputs if s.type == "RGBA"]
nt.links.new(mx.outputs[0], mix.inputs[0])
rgba_in[0].default_value = (0.92, 0.92, 0.92, 1)
rgba_in[1].default_value = (0.45, 0.6, 0.75, 1)
nt.links.new([s for s in mix.outputs if s.type == "RGBA"][0], em.inputs["Color"])
nt.links.new(em.outputs[0], outn.inputs["Surface"])
gp = plane("_grid", 40, gm, loc=(0, 8, 0), rot=(math.radians(90), 0, 0))
# a grade usa coordenadas do objeto: plano em pé -> X local = X mundo, Y local = Z mundo
gp.location = (0, 8, 0)
gnd = plane("_ground", 40, node_mat("_gline", (0.25, 0.25, 0.25)), loc=(0, 0, -0.005))
gnd.scale = (1, 0.01, 1)
gnd.location = (0, -6, -0.02)
# rótulos de altura
for z in range(0, 9):
    bpy.ops.object.text_add(location=(-7.4, 6, z - 0.12), rotation=(math.radians(90), 0, 0))
    t = bpy.context.active_object
    t.name = f"_lbl{z}"
    t.data.body = f"{z} m"
    t.data.size = 0.28
    t.data.materials.append(node_mat(f"_txt{z}", (0.1, 0.1, 0.1)))
for x in range(-6, 7, 2):
    bpy.ops.object.text_add(location=(x - 0.15, 6, -0.45), rotation=(math.radians(90), 0, 0))
    t = bpy.context.active_object
    t.name = f"_lblx{x}"
    t.data.body = f"{x}"
    t.data.size = 0.25
    t.data.materials.append(node_mat(f"_txtx{x}", (0.1, 0.1, 0.1)))
sun(3.5, (1, 1, 1), (70, 0, 0), angle=10)
TARGET = Vector((0, 0, 3.6))
camera(-90, 0, 30, ortho=16)
sc.camera.location.z = 3.6
render("lateral")
