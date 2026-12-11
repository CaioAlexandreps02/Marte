"""Preview do cenario no Blender (headless, Cycles GPU): relevo do mapa (20 m) + fundo (100 m) montados por
ferramentas/terreno/preview_cenario.py, material de mesas estratificadas com nevoa de poeira por distancia/altura,
ceu caramelo com sol enevoado e nuvens altas, pedras espalhadas perto da camera. Imita o que o Unity faz
(Marte/Mountains + Marte/Sky Gradient + fog), para comparar com design/prototipos/hud-barra/hud_B.jpg.

Uso (chamado pelo preview_cenario.py):  blender -b --factory-startup -P preview_cenario.py -- params.json
"""
import json, math, random, sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

P = json.loads(Path(sys.argv[sys.argv.index("--") + 1]).read_text(encoding="utf-8"))
PASTA = Path(P["pasta"])
EX, REF = P["exagero"], P["ref_m"]

# ---- aparencia (mesmos papeis dos parametros do Unity: Marte/Mountains, MarsLook) ----
SKY_TOP, SKY_MID, SKY_HORIZON = (0.70, 0.47, 0.42), (0.83, 0.55, 0.44), (0.97, 0.69, 0.50)   # hud_B: #BD7F6E #D38C70 #F8AF7F
HAZE = (0.86, 0.53, 0.40)           # poeira: um pouco abaixo do horizonte do ceu
HAZE_DENSITY = 1 / 26000.0          # 1/m: ~32% de nevoa a 10 km (no chao)
HAZE_HEIGHT = 900.0                 # m: a poeira rareia acima da camera
STRATA_FINE, STRATA_COARSE = 16.0, 62.0   # m (altura no jogo) das camadas finas e grossas
ROCK_A, ROCK_B, ROCK_C = (0.46, 0.21, 0.13), (0.64, 0.33, 0.21), (0.78, 0.50, 0.36)  # ferrugem, ocre, creme
SUN_COLOR, SUN_STRENGTH = (1.0, 0.84, 0.68), 5.0
SUN_ELEV = 30.0   # azimute: --sol-az, padrao = 50 graus a esquerda da camera (luz de frente-lado, como na referencia)


def lin(c):
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c) + (1.0,)


def grade(nome, H, d, x0, y0, abaixar=None):
    """Malha de grade: H[linha (sul->norte), coluna (oeste->leste)] em m reais."""
    nr, nc = H.shape
    xs, ys = x0 + np.arange(nc) * d, y0 + np.arange(nr) * d
    X, Y = np.meshgrid(xs, ys)
    Z = (H - REF) * EX
    if abaixar is not None:
        Z = np.where(abaixar(X, Y), Z - 60.0, Z)
    v = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1).astype(np.float32)
    i = np.arange(nr * nc).reshape(nr, nc)[:-1, :-1].ravel()
    f = np.stack([i, i + 1, i + nc + 1, i + nc], 1).astype(np.int32)
    me = bpy.data.meshes.new(nome)
    me.vertices.add(len(v)); me.vertices.foreach_set("co", v.ravel())
    me.loops.add(f.size); me.loops.foreach_set("vertex_index", f.ravel())
    me.polygons.add(len(f)); me.polygons.foreach_set("loop_start", np.arange(0, f.size, 4, dtype=np.int32))
    me.update(calc_edges=True); me.validate()
    me.shade_smooth()
    ob = bpy.data.objects.new(nome, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def node(nt, tipo, loc, **kw):
    n = nt.nodes.new(tipo); n.location = loc
    for k, v in kw.items():
        if k in n.inputs: n.inputs[k].default_value = v
        else: setattr(n, k, v)
    return n


def ramp(nt, loc, cores):
    r = node(nt, "ShaderNodeValToRGB", loc)
    el = r.color_ramp.elements
    for _ in range(len(cores) - 2): el.new(0.5)
    for e, (p, c) in zip(el, cores): e.position, e.color = p, lin(c)
    return r


def material_terreno(cam_z):
    m = bpy.data.materials.new("Mountains"); m.use_nodes = True
    nt, L = m.node_tree, m.node_tree.links
    nt.nodes.clear()
    out = node(nt, "ShaderNodeOutputMaterial", (1600, 0))
    geo = node(nt, "ShaderNodeNewGeometry", (-1400, 0))
    sep = node(nt, "ShaderNodeSeparateXYZ", (-1200, 200)); L.new(geo.outputs["Position"], sep.inputs[0])
    nrm = node(nt, "ShaderNodeSeparateXYZ", (-1200, -300)); L.new(geo.outputs["Normal"], nrm.inputs[0])
    # camadas: duas Wave (bandas em Z) com distorcao = ruido que faz as faixas ondularem
    def wave(esc, dist, y, fase):
        w = node(nt, "ShaderNodeTexWave", (-900, y), wave_type="BANDS", bands_direction="Z", wave_profile="SIN")
        w.inputs["Scale"].default_value = 1.0
        w.inputs["Distortion"].default_value = dist
        w.inputs["Detail"].default_value = 3.0
        w.inputs["Detail Scale"].default_value = 1.5
        w.inputs["Phase Offset"].default_value = fase
        mp = node(nt, "ShaderNodeMapping", (-1100, y)); mp.inputs["Scale"].default_value = (1 / 900, 1 / 900, 0.31416 / esc)  # Wave: periodo 2pi/20
        L.new(geo.outputs["Position"], mp.inputs[0]); L.new(mp.outputs[0], w.inputs["Vector"])
        return w
    fina, grossa = wave(STRATA_FINE, 2.5, 300, 0.0), wave(STRATA_COARSE, 1.5, 0, 1.3)
    mix = node(nt, "ShaderNodeMix", (-600, 200), data_type="FLOAT"); mix.inputs[0].default_value = 0.4
    L.new(grossa.outputs["Fac"], mix.inputs[2]); L.new(fina.outputs["Fac"], mix.inputs[3])
    cor = ramp(nt, (-400, 200), [(0.0, ROCK_A), (0.3, ROCK_B), (0.62, ROCK_B), (0.82, ROCK_C), (1.0, ROCK_B)])
    L.new(mix.outputs[0], cor.inputs[0])
    # inclinacao: faces ingremes mais escuras/ferrugem; topos planos com poeira clara
    ingreme = node(nt, "ShaderNodeMapRange", (-600, -300), clamp=True)
    ingreme.inputs[1].default_value, ingreme.inputs[2].default_value = 0.95, 0.55   # n.z 0.95 -> 0, 0.55 -> 1
    L.new(nrm.outputs[2], ingreme.inputs[0])
    plano = node(nt, "ShaderNodeMapRange", (-600, -500), clamp=True)
    plano.inputs[1].default_value, plano.inputs[2].default_value = 0.93, 0.99
    L.new(nrm.outputs[2], plano.inputs[0])
    # regolito da planicie: manchas grandes (poeira clara x cascalho escuro), como o chao da referencia
    mpc = node(nt, "ShaderNodeMapping", (-1100, -900)); mpc.inputs["Scale"].default_value = (1 / 120, 1 / 120, 0)
    L.new(geo.outputs["Position"], mpc.inputs[0])
    nchao = node(nt, "ShaderNodeTexNoise", (-900, -900)); nchao.inputs["Detail"].default_value = 6.0; nchao.inputs["Roughness"].default_value = 0.6
    L.new(mpc.outputs[0], nchao.inputs[0])
    chao = ramp(nt, (-650, -900), [(0.3, (0.48, 0.25, 0.15)), (0.7, (0.70, 0.44, 0.29))])
    L.new(nchao.outputs["Fac"], chao.inputs[0])
    m1 = node(nt, "ShaderNodeMix", (-150, 100), data_type="RGBA"); L.new(chao.outputs[0], m1.inputs[7])
    L.new(cor.outputs[0], m1.inputs[6])
    inv = node(nt, "ShaderNodeMath", (-400, -300), operation="POWER"); inv.inputs[1].default_value = 0.7
    L.new(ingreme.outputs[0], inv.inputs[0])
    um_menos = node(nt, "ShaderNodeMath", (-300, -100), operation="SUBTRACT"); um_menos.inputs[0].default_value = 1.0
    L.new(inv.outputs[0], um_menos.inputs[1]); L.new(um_menos.outputs[0], m1.inputs[0])   # plano -> chao, ingreme -> estratos
    # faces ingremes: mais escuras e com sulcos verticais de erosao (ruido esticado na vertical)
    mpe = node(nt, "ShaderNodeMapping", (-1100, -1150)); mpe.inputs["Scale"].default_value = (1 / 25, 1 / 25, 1 / 350)
    L.new(geo.outputs["Position"], mpe.inputs[0])
    ner = node(nt, "ShaderNodeTexNoise", (-900, -1150)); ner.inputs["Detail"].default_value = 4.0
    L.new(mpe.outputs[0], ner.inputs[0])
    sulco = ramp(nt, (-650, -1150), [(0.35, (0.62, 0.52, 0.50)), (0.65, (0.90, 0.82, 0.78))])
    L.new(ner.outputs["Fac"], sulco.inputs[0])
    escuro = node(nt, "ShaderNodeMix", (50, 100), data_type="RGBA", blend_type="MULTIPLY")
    L.new(sulco.outputs[0], escuro.inputs[7])
    L.new(m1.outputs[2], escuro.inputs[6]); L.new(ingreme.outputs[0], escuro.inputs[0])
    poeira = node(nt, "ShaderNodeMix", (250, 100), data_type="RGBA"); poeira.inputs[7].default_value = lin((0.80, 0.55, 0.40))
    alto = node(nt, "ShaderNodeMapRange", (-600, -700), clamp=True)     # poeira so nos topos altos
    alto.inputs[1].default_value, alto.inputs[2].default_value = 300.0, 700.0
    L.new(sep.outputs[2], alto.inputs[0])
    pm = node(nt, "ShaderNodeMath", (50, -400), operation="MULTIPLY"); L.new(plano.outputs[0], pm.inputs[0]); L.new(alto.outputs[0], pm.inputs[1])
    L.new(escuro.outputs[2], poeira.inputs[6]); L.new(pm.outputs[0], poeira.inputs[0])
    bsdf = node(nt, "ShaderNodeBsdfPrincipled", (500, 100)); bsdf.inputs["Roughness"].default_value = 0.95
    L.new(poeira.outputs[2], bsdf.inputs["Base Color"])
    # nevoa: 1 - exp(-dist * dens * exp(-(z - z_cam)/H))
    cam = node(nt, "ShaderNodeCameraData", (500, -400))
    dz = node(nt, "ShaderNodeMath", (500, -600), operation="SUBTRACT"); L.new(sep.outputs[2], dz.inputs[0]); dz.inputs[1].default_value = cam_z
    dzc = node(nt, "ShaderNodeMath", (650, -600), operation="MAXIMUM"); L.new(dz.outputs[0], dzc.inputs[0]); dzc.inputs[1].default_value = 0.0
    dzh = node(nt, "ShaderNodeMath", (800, -600), operation="MULTIPLY"); L.new(dzc.outputs[0], dzh.inputs[0]); dzh.inputs[1].default_value = -1 / HAZE_HEIGHT
    ef = node(nt, "ShaderNodeMath", (950, -600), operation="EXPONENT"); L.new(dzh.outputs[0], ef.inputs[0])
    dd = node(nt, "ShaderNodeMath", (800, -400), operation="MULTIPLY"); L.new(cam.outputs["View Distance"], dd.inputs[0]); dd.inputs[1].default_value = -HAZE_DENSITY
    de = node(nt, "ShaderNodeMath", (1100, -450), operation="MULTIPLY"); L.new(dd.outputs[0], de.inputs[0]); L.new(ef.outputs[0], de.inputs[1])
    tr = node(nt, "ShaderNodeMath", (1250, -450), operation="EXPONENT"); L.new(de.outputs[0], tr.inputs[0])
    fog = node(nt, "ShaderNodeMath", (1400, -450), operation="SUBTRACT"); fog.inputs[0].default_value = 1.0; L.new(tr.outputs[0], fog.inputs[1])
    emi = node(nt, "ShaderNodeEmission", (1100, -150)); emi.inputs["Color"].default_value = lin(HAZE); emi.inputs["Strength"].default_value = 1.0
    ms = node(nt, "ShaderNodeMixShader", (1400, 0))
    L.new(fog.outputs[0], ms.inputs[0]); L.new(bsdf.outputs[0], ms.inputs[1]); L.new(emi.outputs[0], ms.inputs[2])
    L.new(ms.outputs[0], out.inputs[0])
    return m


def mundo(sun_dir):
    w = bpy.data.worlds.new("MarsSky"); bpy.context.scene.world = w; w.use_nodes = True
    nt, L = w.node_tree, w.node_tree.links
    nt.nodes.clear()
    out = node(nt, "ShaderNodeOutputWorld", (1400, 0))
    tc = node(nt, "ShaderNodeTexCoord", (-1200, 0))
    sep = node(nt, "ShaderNodeSeparateXYZ", (-1000, 0)); L.new(tc.outputs["Generated"], sep.inputs[0])
    grad = ramp(nt, (-700, 200), [(0.0, SKY_HORIZON), (0.06, SKY_HORIZON), (0.22, SKY_MID), (0.65, SKY_TOP), (1.0, SKY_TOP)])
    L.new(sep.outputs[2], grad.inputs[0])
    # sol enevoado: halo largo + disco pequeno esbranquicado
    dp = node(nt, "ShaderNodeVectorMath", (-1000, -300), operation="DOT_PRODUCT"); dp.inputs[1].default_value = sun_dir
    L.new(tc.outputs["Generated"], dp.inputs[0])
    halo = node(nt, "ShaderNodeMath", (-800, -300), operation="POWER"); halo.inputs[1].default_value = 24.0
    cl = node(nt, "ShaderNodeMath", (-900, -450), operation="MAXIMUM"); cl.inputs[1].default_value = 0.0
    L.new(dp.outputs["Value"], cl.inputs[0]); L.new(cl.outputs[0], halo.inputs[0])
    disco = node(nt, "ShaderNodeMapRange", (-800, -500), clamp=True); disco.inputs[1].default_value, disco.inputs[2].default_value = 0.99985, 0.99995
    L.new(dp.outputs["Value"], disco.inputs[0])
    hm = node(nt, "ShaderNodeMix", (-450, 100), data_type="RGBA"); hm.inputs[7].default_value = lin((1.0, 0.90, 0.78))
    hk = node(nt, "ShaderNodeMath", (-600, -300), operation="MULTIPLY"); hk.inputs[1].default_value = 0.75
    L.new(halo.outputs[0], hk.inputs[0]); L.new(hk.outputs[0], hm.inputs[0]); L.new(grad.outputs[0], hm.inputs[6])
    # nuvens finas e altas: ruido esticado na direcao do vento, projetado num plano alto
    pl = node(nt, "ShaderNodeVectorMath", (-1000, 400), operation="DIVIDE"); L.new(tc.outputs["Generated"], pl.inputs[0])
    zz = node(nt, "ShaderNodeCombineXYZ", (-1150, 500)); L.new(sep.outputs[2], zz.inputs[0]); L.new(sep.outputs[2], zz.inputs[1]); L.new(sep.outputs[2], zz.inputs[2])
    L.new(zz.outputs[0], pl.inputs[1])
    mp = node(nt, "ShaderNodeMapping", (-850, 450)); mp.inputs["Scale"].default_value = (0.5, 4.0, 1.0)
    mp.inputs["Rotation"].default_value = (0, 0, math.radians(25))
    L.new(pl.outputs[0], mp.inputs[0])
    nz = node(nt, "ShaderNodeTexNoise", (-650, 450)); nz.inputs["Scale"].default_value = 1.4; nz.inputs["Detail"].default_value = 6.0
    nz.inputs["Roughness"].default_value = 0.62
    L.new(mp.outputs[0], nz.inputs[0])
    nuv = node(nt, "ShaderNodeMapRange", (-450, 450), clamp=True); nuv.inputs[1].default_value, nuv.inputs[2].default_value = 0.52, 0.78
    L.new(nz.outputs["Fac"], nuv.inputs[0])
    alt = node(nt, "ShaderNodeMapRange", (-450, 650), clamp=True); alt.inputs[1].default_value, alt.inputs[2].default_value = 0.03, 0.25
    L.new(sep.outputs[2], alt.inputs[0])
    nk = node(nt, "ShaderNodeMath", (-250, 550), operation="MULTIPLY"); L.new(nuv.outputs[0], nk.inputs[0]); L.new(alt.outputs[0], nk.inputs[1])
    nk2 = node(nt, "ShaderNodeMath", (-120, 550), operation="MULTIPLY"); nk2.inputs[1].default_value = 0.3; L.new(nk.outputs[0], nk2.inputs[0])
    nm = node(nt, "ShaderNodeMix", (-150, 100), data_type="RGBA"); nm.inputs[7].default_value = lin((0.99, 0.80, 0.66))
    L.new(nk2.outputs[0], nm.inputs[0]); L.new(hm.outputs[2], nm.inputs[6])
    soma = node(nt, "ShaderNodeMix", (100, 100), data_type="RGBA", blend_type="ADD"); soma.inputs[0].default_value = 1.0
    sd = node(nt, "ShaderNodeMath", (-100, -500), operation="MULTIPLY"); sd.inputs[1].default_value = 8.0; L.new(disco.outputs[0], sd.inputs[0])
    sdc = node(nt, "ShaderNodeCombineColor", (50, -500)); [L.new(sd.outputs[0], sdc.inputs[k]) for k in range(3)]
    L.new(nm.outputs[2], soma.inputs[6]); L.new(sdc.outputs[0], soma.inputs[7])
    # luz ambiente do ceu mais fraca que o fundo visto (o ceu de Marte e claro, mas a sombra fica quente e media)
    lp = node(nt, "ShaderNodeLightPath", (600, 300))
    bg_cam = node(nt, "ShaderNodeBackground", (600, 0)); L.new(soma.outputs[2], bg_cam.inputs[0])
    bg_amb = node(nt, "ShaderNodeBackground", (600, -150)); L.new(grad.outputs[0], bg_amb.inputs[0]); bg_amb.inputs[1].default_value = 0.35
    mx = node(nt, "ShaderNodeMixShader", (1000, 0)); L.new(lp.outputs["Is Camera Ray"], mx.inputs[0])
    L.new(bg_amb.outputs[0], mx.inputs[1]); L.new(bg_cam.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs[0])


def pedras(mapa, x0, y0, d, cam, yaw):
    """Pedras espalhadas no chao perto da camera (o Unity ainda nao tem: ver ROADMAP)."""
    random.seed(7)
    base = []
    for k in range(5):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1.0)
        ob = bpy.context.object; ob.name = f"pedra_{k}"
        for v in ob.data.vertices:
            v.co *= 0.75 + 0.5 * random.random()
            v.co.z *= 0.55
        ob.data.shade_smooth()
        base.append(ob); ob.hide_render = True
    mat = bpy.data.materials.new("Pedra"); mat.use_nodes = True
    b = mat.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = lin((0.45, 0.22, 0.13)); b.inputs["Roughness"].default_value = 0.9
    for ob in base: ob.data.materials.append(mat)
    fwd = math.radians(yaw)
    for _ in range(2200):
        r = 12 + 700 * random.random() ** 2
        a = fwd + math.radians(random.uniform(-55, 55))
        x, y = cam[0] + r * math.sin(a), cam[1] + r * math.cos(a)
        i, j = int(round((y - y0) / d)), int(round((x - x0) / d))
        if not (0 <= i < mapa.shape[0] and 0 <= j < mapa.shape[1]):
            continue
        s = (0.08 + 0.9 * random.random() ** 4) * (1 + r / 250)
        o = random.choice(base).copy(); o.hide_render = False
        o.location = (x, y, (mapa[i, j] - REF) * EX + s * 0.15)
        o.scale = (s, s * random.uniform(0.7, 1.3), s * random.uniform(0.6, 1.1))
        o.rotation_euler = (random.uniform(-0.3, 0.3), random.uniform(-0.3, 0.3), random.uniform(0, 6.28))
        bpy.context.scene.collection.objects.link(o)


def main():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    sc = bpy.context.scene
    mapa, fundo = np.load(PASTA / "mapa.npy"), np.load(PASTA / "fundo.npy")
    Lx, Lz, meia = P["Lx"], P["Lz"], P["meia"]
    mx0, my0 = -Lx / 2, -Lz / 2
    om = grade("Mapa", mapa, P["mapa_d"], mx0, my0)
    of = grade("Fundo", fundo, P["fundo_d"], -meia, -meia,
               abaixar=lambda X, Y: (np.abs(X) < Lx / 2 - 1) & (np.abs(Y) < Lz / 2 - 1))
    cx, cy = P["cam"]
    i, j = int(round((cy - my0) / P["mapa_d"])), int(round((cx - mx0) / P["mapa_d"]))
    cam_z = (float(mapa[i, j]) - REF) * EX + 1.75
    mat = material_terreno(cam_z)
    om.data.materials.append(mat); of.data.materials.append(mat)
    # agua (lago do jogo, -2560 m)
    bpy.ops.mesh.primitive_plane_add(size=2 * meia, location=(0, 0, (P["agua_m"] - REF) * EX))
    agua = bpy.data.materials.new("Agua"); agua.use_nodes = True
    ab = agua.node_tree.nodes["Principled BSDF"]; ab.inputs["Base Color"].default_value = lin((0.11, 0.40, 0.50)); ab.inputs["Roughness"].default_value = 0.15
    bpy.context.object.data.materials.append(agua)

    yaw, pitch = P["yaw"], P["pitch"]
    sun_az = P.get("sol_az") if P.get("sol_az") is not None else yaw - 50.0
    sd = Vector((math.sin(math.radians(sun_az)) * math.cos(math.radians(SUN_ELEV)),
                 math.cos(math.radians(sun_az)) * math.cos(math.radians(SUN_ELEV)), math.sin(math.radians(SUN_ELEV))))
    mundo(tuple(sd))
    bpy.ops.object.light_add(type="SUN")
    sol = bpy.context.object; sol.data.energy = SUN_STRENGTH; sol.data.color = SUN_COLOR; sol.data.angle = math.radians(1.5)
    sol.rotation_euler = sd.to_track_quat("Z", "Y").to_euler()
    pedras(mapa, mx0, my0, P["mapa_d"], (cx, cy), yaw)

    camd = bpy.data.cameras.new("Cam"); camd.sensor_fit = "HORIZONTAL"; camd.angle = math.radians(P["fov"])
    camd.clip_start, camd.clip_end = 0.3, 2.2 * meia
    cam = bpy.data.objects.new("Cam", camd); sc.collection.objects.link(cam); sc.camera = cam
    cam.location = (cx, cy, cam_z)
    cam.rotation_euler = (math.radians(90 + pitch), 0, math.radians(-yaw))

    sc.render.engine = "CYCLES"
    sc.render.resolution_x, sc.render.resolution_y = P["largura"], P["altura"]
    sc.cycles.samples = P["amostras"]; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 3
    sc.cycles.device = "CPU"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = kind; prefs.get_devices()
            gpus = [dv for dv in prefs.devices if dv.type == kind]
            if gpus:
                for dv in prefs.devices: dv.use = dv.type == kind
                sc.cycles.device = "GPU"; print(f"[render] {kind}: {gpus[0].name}"); break
        except Exception as e:
            print(f"[render] {kind}: {e}")
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.render.filepath = P["saida"]
    bpy.ops.render.render(write_still=True)
    print("render ->", P["saida"])


main()
