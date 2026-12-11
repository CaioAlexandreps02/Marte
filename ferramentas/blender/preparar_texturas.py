"""Prepara TODAS as peças do kit para textura (D25, ROADMAP 6a): UVs + bake das máscaras + FBX.

Uso (da raiz do repo; blender = "C:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe"):
    blender -b --python ferramentas/blender/preparar_texturas.py                       # tudo + renders de conferência
    blender -b --python ferramentas/blender/preparar_texturas.py -- hub_T beliche      # só algumas peças
    blender -b --python ferramentas/blender/preparar_texturas.py -- --sem-render       # sem os renders
    blender -b --python ferramentas/blender/preparar_texturas.py -- --so-render        # só os renders

Para cada peça: monta pelo gerador do repo (domo_pequeno/corredores/moveis/fabrica/veiculos/materiais), e então
- UV0 ("UVMap"): projeção em caixa em escala de mundo, 1 unidade de UV = 1 m (materiais repetíveis do Unity);
- UV1 ("UV1"): atlas único sem sobreposição da peça inteira (Smart UV + pack com margem) — máscaras/lightmap;
- bake na GPU (Cycles) de uma PNG RGBA: R = oclusão, G = quinas convexas (desgaste), B = cavidades (sujeira), A = 1;
- reexporta o FBX com as MESMAS opções dos geradores e confere contra o FBX do HEAD do Git
  (nomes, hierarquia, matrizes dos empties, triângulos, hash dos vértices e da topologia, slots de material);
  peça que ainda não existe no HEAD (ex.: itens de Materiais novos) é só exportada ("NOVO").
Os .blend de ferramentas/blender/saida/ não são regravados.
"""
import hashlib
import math
import os
import subprocess
import sys
import tempfile

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit_comum as K  # noqa: E402

ART = os.path.join(K.ROOT, "Unity", "Assets", "Art")
OUT_DESIGN = os.path.join(K.ROOT, "design", "texturas")
HEAD_DIR = os.path.join(tempfile.gettempdir(), "marte_fbx_head")


# ---------------------------------------------------------------- catálogo de peças
def catalog():
    """[(pasta em Art, id, função que monta a cena, use_custom_props do FBX)] — igual aos geradores."""
    import corredores as CO
    import domo_pequeno as DP
    import fabrica as FB
    import garagem as GA
    import materiais as MA
    import moveis as MV
    import moveis_comum as MC
    import veiculos as VE

    def moveis_reset():
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.context.scene.unit_settings.system = "METRIC"
        MC.make_materials()

    L = [("Base", "domo_pequeno", lambda: (K.reset_scene(), DP.build()), False)]
    L += [("Base", n, lambda n=n: (K.reset_scene(light=True), CO.build(n)), False) for n in CO.PIECES]
    L += [("Base", "garagem", lambda: (K.reset_scene(light=True), GA.build()), False)]
    L += [("Base/Moveis", n, lambda n=n: (moveis_reset(), MV.make_item(n)), True) for n in MV.ITEMS]
    L += [("Fabrica", n, lambda n=n: (FB.reset_scene(), FB.build(n)), False) for n in FB.PIECES]
    L += [("Veiculos", n, lambda n=n: (VE.reset_scene(), VE.build(n)), False) for n in VE.PIECES]
    L += [("Materiais", n, lambda n=n: (MA.reset_scene(), MA.build(n)), False) for n in MA.ITEMS]
    # geradores novos (11/12/2026): cada um expõe PIECES (id → função), ART_GROUP (id → pasta em Art),
    # reset_scene() e build(id); enquanto o módulo não existir, fica de fora
    import importlib
    for mod in ("depositos", "pouso", "robos", "logistica"):
        try:
            M = importlib.import_module(mod)
        except ModuleNotFoundError as e:
            if e.name != mod:
                raise
            continue
        L += [(M.ART_GROUP[n], n, lambda n=n, M=M: (M.reset_scene(), M.build(n)), False) for n in M.PIECES]
    return L


def fbx_path(group, pid):
    return os.path.join(ART, *group.split("/"), pid + ".fbx")


def mask_path(group, pid):
    return os.path.join(ART, *group.split("/"), "Masks", pid + "_mask.png")


# ---------------------------------------------------------------- UVs
def uv_box(ob):
    """UV0: projeção em caixa por face, coordenadas locais × escala do objeto, 1 UV = 1 m."""
    me = ob.data
    nv, npoly, nl = len(me.vertices), len(me.polygons), len(me.loops)
    co = np.empty(nv * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3) * np.array(ob.matrix_world.to_scale())
    pn = np.empty(npoly * 3)
    me.polygons.foreach_get("normal", pn)
    pn = pn.reshape(-1, 3)
    start, tot = np.empty(npoly, int), np.empty(npoly, int)
    me.polygons.foreach_get("loop_start", start)
    me.polygons.foreach_get("loop_total", tot)
    poly = np.empty(nl, int)
    for p, (s, t) in enumerate(zip(start, tot)):
        poly[s:s + t] = p
    lv = np.empty(nl, int)
    me.loops.foreach_get("vertex_index", lv)
    p, n = co[lv], pn[poly]
    ax = np.abs(n).argmax(1)
    sg = np.where(n[np.arange(nl), ax] < 0, -1.0, 1.0)
    u = np.where(ax == 0, p[:, 1] * sg, np.where(ax == 1, -p[:, 0] * sg, p[:, 0]))
    v = np.where(ax == 2, p[:, 1] * sg, p[:, 2])
    me.uv_layers[0].data.foreach_set("uv", np.column_stack([u, v]).ravel())


def mesh_objs():
    return [o for o in bpy.context.scene.objects if o.type == "MESH"]


def make_uvs(meshes):
    """UVMap (índice 0) vira projeção em caixa; UV1 = as mesmas ilhas (uma por lado da caixa, sem dobra:
    toda face da ilha olha pro mesmo lado) empacotadas num atlas único da peça inteira, com margem."""
    for ob in meshes:
        me = ob.data
        if not me.uv_layers:
            me.uv_layers.new(name="UVMap")
        me.uv_layers.active = me.uv_layers[0]
        uv_box(ob)
        me.uv_layers.active = me.uv_layers.new(name="UV1", do_init=True)
    bpy.ops.object.select_all(action="DESELECT")
    for ob in meshes:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    # margem entre ilhas = 1/128 do atlas (≥ 2× a margem do bake, res/256 px de cada lado)
    # o pack "CONCAVE" às vezes desiste em peças com milhares de ilhas (domo): aí refaz por retângulos
    for shape in ("CONCAVE", "AABB"):
        bpy.ops.uv.pack_islands(rotate=True, margin_method="FRACTION", margin=1.0 / 128, shape_method=shape)
        bpy.ops.object.mode_set(mode="OBJECT")
        lo, hi = uv1_range(meshes)
        if lo >= 0.0 and hi <= 1.0:
            return
        print(f"[texturas] pack {shape} saiu de 0..1 (UV1 em {lo:.2f}..{hi:.2f})")
        if shape == "CONCAVE":
            bpy.ops.object.mode_set(mode="EDIT")
    # último recurso: encolhe o atlas inteiro por igual pra caber (margem diminui na mesma proporção)
    k = 1.0 / (hi - lo)
    for ob in meshes:
        a = np.empty(len(ob.data.loops) * 2)
        lay = ob.data.uv_layers["UV1"].data
        lay.foreach_get("uv", a)
        lay.foreach_set("uv", (a - lo) * k)
    print(f"[texturas] UV1 reescalada ×{k:.3f} pra caber em 0..1")


def uv1_range(meshes):
    vals = []
    for ob in meshes:
        a = np.empty(len(ob.data.loops) * 2)
        ob.data.uv_layers["UV1"].data.foreach_get("uv", a)
        vals.append(a)
    a = np.concatenate(vals)
    return a.min(), a.max()


# ---------------------------------------------------------------- bake das máscaras
def node(nt, kind, **inputs):
    n = nt.nodes.new(kind)
    for k, v in inputs.items():
        n.inputs[k].default_value = v
    return n


def remap(nt, sock, a, b):
    """0..1 com clamp, de [a → 0, b → 1] (a > b inverte)."""
    m = node(nt, "ShaderNodeMapRange", **{"From Min": a, "From Max": b})
    m.clamp = True
    nt.links.new(sock, m.inputs["Value"])
    return m.outputs["Result"]


def bake_material(img):
    m = bpy.data.materials.new("_BakeMasks")
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = node(nt, "ShaderNodeEmission", Strength=1.0)
    geo = nt.nodes.new("ShaderNodeNewGeometry")

    def ao(dist, samples=16):
        a = node(nt, "ShaderNodeAmbientOcclusion", Distance=dist)
        a.samples = samples
        return a.outputs["AO"]

    r = remap(nt, ao(0.6), 0.15, 1.0)                                   # oclusão geral
    bev = node(nt, "ShaderNodeBevel", Radius=0.03)
    bev.samples = 8
    dot = node(nt, "ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    nt.links.new(bev.outputs["Normal"], dot.inputs[0])
    nt.links.new(geo.outputs["Normal"], dot.inputs[1])
    edge = remap(nt, dot.outputs["Value"], 0.99, 0.85)                 # 1 onde a normal "dobra" (qualquer quina)
    convex = remap(nt, ao(0.05), 0.75, 0.97)                            # quina côncava tem oclusão perto
    g = nt.nodes.new("ShaderNodeMath")
    g.operation = "MULTIPLY"
    nt.links.new(edge, g.inputs[0])
    nt.links.new(convex, g.inputs[1])
    b = remap(nt, ao(0.25), 0.92, 0.4)                                 # cavidades / frestas
    rgb = nt.nodes.new("ShaderNodeCombineColor")
    nt.links.new(r, rgb.inputs[0])
    nt.links.new(g.outputs[0], rgb.inputs[1])
    nt.links.new(b, rgb.inputs[2])
    nt.links.new(rgb.outputs[0], em.inputs["Color"])
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    nt.nodes.active = tex
    return m


def setup_gpu(samples):
    sc = K.setup_render(samples=samples)  # OptiX na GTX 1660, senão CUDA; imprime o dispositivo
    return sc.cycles.device


def resolution(meshes):
    pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    size = max(max(p[i] for p in pts) - min(p[i] for p in pts) for i in range(3))
    return (512 if size <= 3.2 else 1024 if size <= 9.0 else 2048), size


def bake_masks(meshes, res, path):
    sc = bpy.context.scene
    dev = setup_gpu(64)
    sc.render.bake.margin = res // 256 * 2
    sc.render.bake.margin_type = "EXTEND"
    img = bpy.data.images.new("_mask", res, res, alpha=True, float_buffer=False, is_data=True)
    img.generated_color = (1, 0, 0, 1)
    mat = bake_material(img)
    saved = {}
    for ob in meshes:
        me = ob.data
        saved[ob.name] = list(me.materials)
        for i in range(len(me.materials)):
            me.materials[i] = mat
        if not me.materials:
            me.materials.append(mat)
        me.uv_layers.active = me.uv_layers["UV1"]
        me.uv_layers["UV1"].active_render = True
    bpy.ops.object.select_all(action="DESELECT")
    for ob in meshes:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.bake(type="EMIT", margin=sc.render.bake.margin, margin_type="EXTEND", use_clear=False)
    for ob in meshes:  # volta materiais e UV ativa (UV0) exatamente como estavam
        me = ob.data
        if saved[ob.name]:
            for i, m in enumerate(saved[ob.name]):
                me.materials[i] = m
        else:
            me.materials.clear()
        me.uv_layers["UVMap"].active_render = True
        me.uv_layers.active = me.uv_layers["UVMap"]
    px = np.empty(res * res * 4, np.float32)
    img.pixels.foreach_get(px)
    px[3::4] = 1.0
    img.pixels.foreach_set(px)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.materials.remove(mat)
    bpy.data.images.remove(img)
    return dev


# ---------------------------------------------------------------- export (mesmas opções dos geradores)
def export_fbx(path, custom_props):
    bpy.ops.object.select_all(action="DESELECT")
    kw = dict(use_custom_props=True) if custom_props else {}
    bpy.ops.export_scene.fbx(
        filepath=path, use_selection=False, object_types={"EMPTY", "MESH"},
        apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL",
        axis_forward="-Z", axis_up="Y", bake_space_transform=False,
        use_mesh_modifiers=True, mesh_smooth_type="FACE", use_tspace=False,
        add_leaf_bones=False, bake_anim=False, path_mode="STRIP", **kw)


# ---------------------------------------------------------------- conferência contra o HEAD
def head_copy(group, pid):
    rel = os.path.relpath(fbx_path(group, pid), K.ROOT).replace("\\", "/")
    dst = os.path.join(HEAD_DIR, rel.replace("/", "__"))
    if not os.path.exists(dst):
        os.makedirs(HEAD_DIR, exist_ok=True)
        res = subprocess.run(["git", "-C", K.ROOT, "show", "HEAD:" + rel], capture_output=True)
        if res.returncode != 0:
            return None  # peça nova, ainda não commitada
        with open(dst, "wb") as f:
            f.write(res.stdout)
    return dst


def sha(a):
    return hashlib.sha1(np.ascontiguousarray(a).tobytes()).hexdigest()[:12]


def signature(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=path)
    sig = {}
    for o in bpy.data.objects:
        d = {"type": o.type, "parent": o.parent.name if o.parent else None,
             "matrix": tuple(round(x, 5) for row in o.matrix_world for x in row)}
        if o.type == "MESH":
            me = o.data
            me.calc_loop_triangles()
            co = np.empty(len(me.vertices) * 3)
            me.vertices.foreach_get("co", co)
            lv = np.empty(len(me.loops), np.int64)
            me.loops.foreach_get("vertex_index", lv)
            d.update(tris=len(me.loop_triangles), verts=sha(co), topo=sha(lv),
                     mats=tuple(s.material.name if s.material else None for s in o.material_slots))
            d["_uv"] = tuple(u.name for u in me.uv_layers)
        sig[o.name] = d
    return sig


def compare(old, new):
    probs = []
    if set(old) != set(new):
        probs.append(f"objetos: faltam {sorted(set(old) - set(new))}, sobram {sorted(set(new) - set(old))}")
    for n in sorted(set(old) & set(new)):
        for k in old[n]:
            if k != "_uv" and old[n][k] != new[n].get(k):
                probs.append(f"{n}.{k}: {old[n][k]} -> {new[n].get(k)}")
    return probs


# ---------------------------------------------------------------- pipeline
def process(group, pid, build, custom_props, report):
    build()
    meshes = mesh_objs()
    res, size = resolution(meshes)
    make_uvs(meshes)
    dev = bake_masks(meshes, res, mask_path(group, pid))
    for o in meshes:
        o.data.calc_loop_triangles()
    tris = sum(len(o.data.loop_triangles) for o in meshes)
    old_fbx = head_copy(group, pid)
    export_fbx(fbx_path(group, pid), custom_props)
    new = signature(fbx_path(group, pid))
    probs = compare(signature(old_fbx), new) if old_fbx else []
    uvs = sorted({v["_uv"] for v in new.values() if "_uv" in v})
    n_sock = sum(1 for v in new.values() if v["type"] == "EMPTY")
    report.append((group, pid, res, size, tris, len(new), n_sock, uvs, dev, probs))
    print(f"[texturas] {group}/{pid}: {res}px ({size:.1f} m), {tris} tris, {len(new)} objetos, "
          f"UVs {uvs}, {dev}, " + ("NOVO (sem FBX no HEAD)" if not old_fbx else "IDÊNTICO" if not probs else f"{len(probs)} DIFERENÇAS: {probs[:6]}"))


# ---------------------------------------------------------------- renders de conferência
RENDER_PIECES = [("Base", "hub_T"), ("Fabrica", "minerador"), ("Veiculos", "rover_pressurizado"),
                 ("Fabrica", "sabatier"), ("Base/Moveis", "beliche"), ("Veiculos", "robo")]
SHEET_PIECES = [("Base", "domo_pequeno"), ("Base", "hub_T"), ("Fabrica", "minerador"), ("Veiculos", "rover_pressurizado")]


def test_material(name, img):
    """Tinta clara escurecida pela oclusão (R), quinas gastas claras (G), sujeira marrom (B) — lidos pela UV1."""
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    uv = nt.nodes.new("ShaderNodeUVMap")
    uv.uv_map = "UV1"
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    nt.links.new(uv.outputs[0], tex.inputs[0])
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(tex.outputs["Color"], sep.inputs[0])

    def mix(fac, a, b):
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type = "RGBA"
        nt.links.new(fac, mx.inputs[0])
        for sock, val in ((mx.inputs[6], a), (mx.inputs[7], b)):
            if isinstance(val, tuple):
                sock.default_value = (*val, 1)
            else:
                nt.links.new(val, sock)
        return mx.outputs[2]

    def gain(sock, k):  # exagera a máscara só pra ficar visível na conferência
        g = nt.nodes.new("ShaderNodeMath")
        g.operation, g.use_clamp = "MULTIPLY", True
        g.inputs[1].default_value = k
        nt.links.new(sock, g.inputs[0])
        return g.outputs[0]

    paint, worn, dirt = K.lin("E0A030"), K.lin("F2F2F0"), K.lin("3A2414")
    c = mix(gain(sep.outputs[1], 2.0), paint, worn)
    c = mix(gain(sep.outputs[2], 1.2), c, dirt)
    shade = nt.nodes.new("ShaderNodeMix")
    shade.data_type = "RGBA"
    shade.blend_type = "MULTIPLY"
    shade.inputs[0].default_value = 1.0
    nt.links.new(c, shade.inputs[6])
    nt.links.new(sep.outputs[0], shade.inputs[7])
    nt.links.new(shade.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.6
    return m


def checker_material():
    m = bpy.data.materials.new("_checker")
    nt = m.node_tree
    uv = nt.nodes.new("ShaderNodeUVMap")
    uv.uv_map = "UVMap"
    ck = nt.nodes.new("ShaderNodeTexChecker")
    ck.inputs["Scale"].default_value = 4.0  # quadrados de 25 cm
    ck.inputs["Color1"].default_value = (0.8, 0.8, 0.8, 1)
    ck.inputs["Color2"].default_value = (0.1, 0.25, 0.45, 1)
    nt.links.new(uv.outputs[0], ck.inputs["Vector"])
    nt.links.new(ck.outputs["Color"], nt.nodes.get("Principled BSDF").inputs["Base Color"])
    return m


def save_jpg(w, h, px, path):
    img = bpy.data.images.new("_sheet", w, h, alpha=False)
    img.pixels.foreach_set(px)
    img.filepath_raw = path
    img.file_format = "JPEG"
    try:
        img.save(quality=88)
    except TypeError:
        img.save()
    print("[texturas] salvo:", path)


def render_check():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = K.setup_render(res=(2400, 760), samples=32)
    print("[texturas] render de conferência no dispositivo:", sc.cycles.device)
    sc.view_settings.view_transform = "Standard"
    K.studio()
    pieces, x = [], 0.0
    for group, pid in RENDER_PIECES:
        if not os.path.exists(mask_path(group, pid)):
            continue
        before = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=fbx_path(group, pid))
        new = [o for o in bpy.data.objects if o not in before]
        meshes = [o for o in new if o.type == "MESH"]
        bpy.context.view_layer.update()
        pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
        lo = Vector([min(p[i] for p in pts) for i in range(3)])
        hi = Vector([max(p[i] for p in pts) for i in range(3)])
        for r in [o for o in new if o.parent is None]:
            r.location += Vector((x - lo.x, -(lo.y + hi.y) / 2, -lo.z))
        x += (hi.x - lo.x) + 1.0
        img = bpy.data.images.load(mask_path(group, pid))
        img.colorspace_settings.name = "Non-Color"
        pieces.append((meshes, test_material("_t_" + pid, img)))
    width = x - 1.0
    height = max(max((o.matrix_world @ Vector(c)).z for c in o.bound_box) for m, _ in pieces for o in m)
    aspect = sc.render.resolution_x / sc.render.resolution_y
    K.camera((width / 2, 0, height * 0.45), -90, 12, 80, ortho=max(width * 1.04, height * 1.25 * aspect))
    ck = checker_material()
    rows = []
    for tag in ("mascaras", "checker"):
        for meshes, mt in pieces:
            for o in meshes:
                for i in range(len(o.data.materials)):
                    o.data.materials[i] = mt if tag == "mascaras" else ck
        p = os.path.join(tempfile.gettempdir(), f"marte_check_{tag}.png")
        K.render(p)
        rows.append(bpy.data.images.load(p))
    w, h = sc.render.resolution_x, sc.render.resolution_y
    px = []
    for im in reversed(rows):  # pixels começam por baixo: checker embaixo, máscaras em cima
        a = np.empty(w * h * 4, np.float32)
        im.pixels.foreach_get(a)
        px.append(a)
    os.makedirs(OUT_DESIGN, exist_ok=True)
    save_jpg(w, h * 2, np.concatenate(px), os.path.join(OUT_DESIGN, "verificacao_mascaras.jpg"))

    # folha das máscaras cruas: por peça, [RGB, R, G, B]
    t = 256
    tiles = []
    sheet_pieces = [gp for gp in SHEET_PIECES if os.path.exists(mask_path(*gp))]
    for group, pid in reversed(sheet_pieces):
        im = bpy.data.images.load(mask_path(group, pid))
        im.scale(t, t)
        a = np.empty(t * t * 4, np.float32)
        im.pixels.foreach_get(a)
        a = a.reshape(t, t, 4)
        row = [a.copy()]
        for c in range(3):
            g = a.copy()
            g[..., 0] = g[..., 1] = g[..., 2] = a[..., c]
            row.append(g)
        tiles.append(np.concatenate(row, axis=1))
    sheet = np.concatenate(tiles, axis=0)
    sheet[..., 3] = 1.0
    save_jpg(t * 4, t * len(sheet_pieces), sheet.ravel(), os.path.join(OUT_DESIGN, "mascaras_cruas.jpg"))


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only = [a for a in args if not a.startswith("--")]
    report = []
    if "--so-render" not in args:
        for group, pid, build, cp in catalog():
            if only and pid not in only:
                continue
            process(group, pid, build, cp, report)
        print("\n[texturas] resumo")
        for group, pid, res, size, tris, nobj, nsock, uvs, dev, probs in report:
            print(f"   {group:12s} {pid:24s} {res:5d}px {size:5.1f} m {tris:6d} tris {nobj:3d} obj "
                  f"{nsock:3d} empties {dev} {'OK' if not probs else 'DIFERENTE: ' + '; '.join(probs[:4])}")
        bad = [r[1] for r in report if r[9]]
        print(f"[texturas] {len(report)} peças, {len(report) - len(bad)} idênticas ao HEAD, diferentes: {bad}")
    if "--sem-render" not in args:
        render_check()


if __name__ == "__main__":
    main()
