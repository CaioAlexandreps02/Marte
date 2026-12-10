"""Renders de conferência dos móveis + teste de encaixe nas fatias do domo pequeno.

Uso (da raiz do repo):
    blender -b --python ferramentas/blender/render_moveis.py -- v1

Gera design/bases/modelos/moveis/{v}_catalogo.png, {v}_planta.png, {v}_interior.png e imprime o
relatório de encaixe (folga entre as costas curvas e a parede real do domo_pequeno.blend).
O .blend do domo é copiado pra uma pasta temporária e só lido (nunca salvo).
"""
import math
import os
import shutil
import sys
import tempfile

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import moveis as M  # noqa: E402
import moveis_comum as C  # noqa: E402

VER = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "v1"
ONLY = sys.argv[sys.argv.index("--") + 2:] if "--" in sys.argv else []
FINAL = "final" in ONLY  # rodada final: mais amostras
ONLY = [a for a in ONLY if a != "final"]
OUT = os.path.join(C.ROOT, "design", "bases", "modelos", "moveis")
DOMO = os.path.join(C.ROOT, "ferramentas", "blender", "saida", "domo_pequeno.blend")
FZ = C.FLOOR_Z
PORTS = {"E": 0.0, "N": 90.0, "W": 180.0, "S": 270.0}
OPEN_PORTS = {"S"}  # portas com corredor; as outras recebem tampão interno (stand-in) no render

# layout de demonstração: (item, ângulo do centro em graus)
LAYOUT = [
    ("armario_pessoal", 0.0),        # setor 0 (porta E fechada)
    ("bancada_lab", 67.5),           # setores 1+2
    ("terminal_parede", 90.0),       # setor 2, camada alta (em cima da bancada)
    ("beliche", 157.5),              # setores 3+4
    ("estacao_traje", 225.0),        # setor 5
    ("estante_hidroponia", 315.0),   # setor 7 (setor 6 = porta S aberta)
    ("mesa_refeicao", None),         # centro
    ("caixa_armazenamento", 202.5),  # anel
    ("caixa_armazenamento", 337.5),  # anel
]

sc = bpy.context.scene


def setup_render(samples):
    C.setup_gpu(sc)
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.view_settings.view_transform = "AgX"


def flat_mat(name, color, rough=0.8, emis=0.0):
    m = bpy.data.materials.new(name)
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    if emis:
        b.inputs["Emission Color"].default_value = (*color, 1)
        b.inputs["Emission Strength"].default_value = emis
    return m


def world(color, strength):
    w = bpy.data.worlds.new("W")
    sc.world = w
    bg = w.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (*color, 1)
    bg.inputs["Strength"].default_value = strength


def sun(energy, color, rot_deg, angle=3.0):
    d = bpy.data.lights.new("Sun", "SUN")
    d.energy, d.color, d.angle = energy, color, math.radians(angle)
    o = bpy.data.objects.new("_Sun", d)
    o.rotation_euler = [math.radians(a) for a in rot_deg]
    sc.collection.objects.link(o)
    return o


def light(kind, loc, energy, color, size=0.5, rot=(0, 0, 0)):
    d = bpy.data.lights.new("L", kind)
    d.energy, d.color = energy, color
    if kind == "AREA":
        d.size = size
    else:
        d.shadow_soft_size = size
    o = bpy.data.objects.new("_L", d)
    o.location = loc
    o.rotation_euler = rot
    sc.collection.objects.link(o)
    return o


def camera(loc, target, lens=35, ortho=None, clip_start=0.05):
    c = bpy.data.cameras.new("Cam")
    c.lens = lens
    c.clip_start = clip_start
    c.clip_end = 500
    if ortho:
        c.type = "ORTHO"
        c.ortho_scale = ortho
    o = bpy.data.objects.new("_Cam", c)
    sc.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    sc.camera = o
    return o


def clear_extras():
    for o in list(sc.objects):
        if o.type in ("CAMERA", "LIGHT") or o.name.startswith("_"):
            bpy.data.objects.remove(o, do_unlink=True)


def render(name, rx, ry):
    sc.render.resolution_x, sc.render.resolution_y = rx, ry
    sc.render.filepath = os.path.join(OUT, f"{VER}_{name}.png")
    try:
        bpy.ops.render.render(write_still=True)
    except RuntimeError as e:  # GPU dividida com outro Blender: sem memória -> CPU
        print("[render] falhou na GPU, refazendo na CPU:", e)
        sc.cycles.device = "CPU"
        bpy.ops.render.render(write_still=True)
    print("render:", sc.render.filepath)


def set_hidden(objs, hidden):
    for o in objs:
        o.hide_render = hidden
        for ch in o.children_recursive:
            ch.hide_render = hidden


def plane(name, size, mat, loc):
    bpy.ops.mesh.primitive_plane_add(size=size, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(mat)
    return o


# ---------------------------------------------------------------- catálogo
def catalogo():
    rows = [["beliche", "armario_pessoal", "bancada_lab"],
            ["estante_hidroponia", "estacao_traje", "terminal_parede", "mesa_refeicao", "caixa_armazenamento"]]
    objs = []
    for ri, row in enumerate(rows):
        roots = [M.make_item(i) for i in row]
        widths = [m["width"] for _, _, m in roots]
        gap = 0.7
        total = sum(widths) + gap * (len(widths) - 1)
        x = -total / 2
        for (root, ob, meta), w in zip(roots, widths):
            root.location = (x + w / 2, ri * -3.2 + (0.0 if meta["slot"] == "wall" else -0.5), 0)
            x += w + gap  # noqa
            objs.append(root)
    return objs


# ---------------------------------------------------------------- módulo (domo real ou anel stand-in)
def load_domo():
    if not os.path.exists(DOMO):
        return None
    tmp = os.path.join(tempfile.mkdtemp(), "domo_ro.blend")
    shutil.copy2(DOMO, tmp)  # cópia: o arquivo do outro script nunca é aberto pra escrita
    with bpy.data.libraries.load(tmp, link=False) as (src, dst):
        dst.objects = list(src.objects)
    objs = {}
    for o in dst.objects:
        if o is not None:
            sc.collection.objects.link(o)
            objs[o.name] = o
    return objs


def arc_band(mb, r0, r1, z0, z1, a0, a1, mat, seg_deg=2.5):
    n = max(2, int(abs(a1 - a0) / seg_deg))
    prof = [(r0, z0), (r1, z0), (r1, z1), (r0, z1)]
    verts = []
    for i in range(n + 1):
        t = math.radians(a0 + (a1 - a0) * i / n)
        verts += [(r * math.cos(t), r * math.sin(t), z) for r, z in prof]
    faces = []
    for i in range(n):
        a, b = 4 * i, 4 * (i + 1)
        for k in range(4):
            k2 = (k + 1) % 4
            faces.append([a + k, a + k2, b + k2, b + k])
    faces.append([3, 2, 1, 0])
    e = 4 * n
    faces.append([e, e + 1, e + 2, e + 3])
    mb.add(verts, faces, mat)


def remove_door_trim(shell, th):
    """Apaga (só nesta cena) a moldura interna da porta fechada — 6 cm pra dentro da parede."""
    import bmesh
    me = shell.data
    bm = bmesh.new()
    bm.from_mesh(me)
    mw = shell.matrix_world
    d = Vector((math.cos(math.radians(th)), math.sin(math.radians(th)), 0))
    kill = []
    for f in bm.faces:
        ok = True
        for v in f.verts:
            p = mw @ v.co
            r = Vector((p.x, p.y, 0)).length
            lat = (Vector((p.x, p.y, 0)) - d * d.dot(Vector((p.x, p.y, 0)))).length
            if not (C.R_IN - 0.065 < r < C.R_IN + 0.002 and lat < 1.08 and p.z > FZ - 0.1):
                ok = False
                break
        if ok:
            kill.append(f)
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    bm.to_mesh(me)
    bm.free()
    return len(kill)


def build_module():
    domo = load_domo()
    plugs = C.MB()
    removed = {}
    if domo:
        shell = domo["Shell"]
        for name, th in PORTS.items():
            if name not in OPEN_PORTS:
                removed[name] = remove_door_trim(shell, th)
                h = math.degrees(math.asin(1.1 / C.R_IN))
                arc_band(plugs, C.R_IN, C.R_IN + 0.1, FZ, FZ + C.WALL_H, th - h, th + h, "M_Panel")
                arc_band(plugs, C.R_IN - 0.005, C.R_IN, FZ + 0.02, FZ + 0.06, th - h, th + h, "M_Joint")
        statics = [o for o in domo.values() if o.type == "MESH"]
    else:  # stand-in: anel de parede + piso
        mb = C.MB()
        arc_band(mb, C.R_IN, C.R_IN + 0.12, FZ, FZ + C.WALL_H, 0, 360, "M_Panel", 5)
        arc_band(mb, 0, C.R_IN, FZ - 0.15, FZ, 0, 360, "M_Joint", 5)
        statics = [mb.build("_Standin")]
    po = plugs.build("Tampoes_standin") if plugs.v else None
    if po:
        statics.append(po)
    print("[encaixe] moldura removida nas portas fechadas (faces):", removed)
    return domo, statics


def place(item_id, ang):
    root, ob, meta = M.make_item(item_id)
    if meta["slot"] == "center":
        root.location = (0, 0, FZ)
    elif meta["slot"] == "ring":
        t = math.radians(ang)
        root.location = (C.RING_R * math.cos(t), C.RING_R * math.sin(t), FZ)
        root.rotation_euler = (0, 0, t - math.pi / 2)
    else:  # parede: costas em R_BACK, frente (−Y local) pro centro
        t = math.radians(ang)
        root.location = (C.R_BACK * math.cos(t), C.R_BACK * math.sin(t), FZ)
        root.rotation_euler = (0, 0, t - math.pi / 2)
    return root, ob, meta


def flush_report(placed, statics):
    """Raio radial a partir de cada amostra das costas: distância até a 1ª superfície do módulo."""
    dg = bpy.context.evaluated_depsgraph_get()
    bvhs = []
    for o in statics:
        me = o.evaluated_get(dg).to_mesh()
        verts = [o.matrix_world @ v.co for v in me.vertices]
        bvhs.append((o.name, BVHTree.FromPolygons(verts, [list(p.vertices) for p in me.polygons])))
        o.evaluated_get(dg).to_mesh_clear()

    def cast(orig, d):
        best = None
        for name, b in bvhs:
            h = b.ray_cast(orig, d, 0.5)
            if h[0] is not None and (best is None or h[3] < best[1]):
                best = (name, h[3])
        return best

    lines = []
    for root, ob, meta, ang in placed:
        if meta["slot"] != "wall":
            continue
        z0, z1 = meta["back_z"]
        zs = [z0 + 0.05 + (z1 - z0 - 0.1) * i / 5 for i in range(6)]
        gaps, opens, other = [], 0, {}
        for p in C.back_points(meta["width"], 30):
            for z in zs:
                w = root.matrix_world @ Vector((p.x, p.y, z))
                d = Vector((w.x, w.y, 0)).normalized()
                hit = cast(w - d * 0.2, d)
                if hit is None or hit[1] > 0.2 + 0.05:
                    opens += 1
                    continue
                g = hit[1] - 0.2
                if -0.01 <= g <= 0.01:
                    gaps.append(g)
                else:  # algo do módulo na frente da parede (ou janela/vão logo atrás)
                    o = other.setdefault(hit[0], [0, g, z])
                    o[0] += 1
                    if g < o[1]:
                        o[1], o[2] = g, z
        mw = ob.matrix_world
        rmax = max(Vector(((mw @ v.co).x, (mw @ v.co).y)).length for v in ob.data.vertices
                   if (mw @ v.co).z < FZ + C.WALL_H)
        wmax = C.max_width(meta["sectors"], meta["depth"])
        n = len(gaps) + opens + sum(v[0] for v in other.values())
        g = f"parede: {min(gaps) * 1000:+.1f} a {max(gaps) * 1000:+.1f} mm ({len(gaps)}/{n})" if gaps else "sem parede"
        ext = "; ".join(f"{k}: {v[0]} amostras, pior {v[1] * 1000:+.0f} mm a z={v[2]:.2f} m do piso" for k, v in other.items())
        lines.append(f"[encaixe] {root.name.split('.')[0]:20s} {ang:6.1f}°  {g}  vão {opens}"
                     f"  r_max {rmax:.3f} (parede {C.R_IN:.2f})  largura {meta['width']:.2f}/{wmax:.2f} m"
                     + (f"  | fora da parede: {ext}" if ext else ""))
    print("\n".join(lines))
    return lines


def floor_marks():
    mb = C.MB()
    for k in range(8):
        a = math.radians(22.5 + 45 * k)
        d = Vector((math.cos(a), math.sin(a), 0))
        n = Vector((-d.y, d.x, 0)) * 0.012
        p0, p1 = d * C.CENTER_R, d * (C.R_IN - 0.01)
        z = FZ + 0.009
        mb.add([p0 - n + Vector((0, 0, z)), p1 - n + Vector((0, 0, z)), p1 + n + Vector((0, 0, z)),
                p0 + n + Vector((0, 0, z))], [[0, 1, 2, 3]], "_mark")
    for a in C.RING_ANGLES:
        t = math.radians(a)
        cx, cy = C.RING_R * math.cos(t), C.RING_R * math.sin(t)
        pts = C.circle(0.5, 24)
        pts2 = C.circle(0.47, 24)
        vs = [(cx + p[0], cy + p[1], FZ + 0.009) for p in pts] + [(cx + p[0], cy + p[1], FZ + 0.009) for p in pts2]
        mb.add(vs, [[i, (i + 1) % 24, 24 + (i + 1) % 24, 24 + i] for i in range(24)], "_mark")
    C.MATS["_mark"] = flat_mat("_mark", (0.95, 0.95, 0.95), 0.5, emis=0.6)
    o = mb.build("_Marks")
    txt = flat_mat("_txt", (0.95, 0.95, 0.95), 0.5, emis=1.0)
    for k in range(8):
        a = math.radians(45 * k)
        bpy.ops.object.text_add(location=(1.55 * math.cos(a), 1.55 * math.sin(a), FZ + 0.012))
        t = bpy.context.active_object
        t.name = f"_lbl{k}"
        t.data.body = f"S{k}"
        t.data.size = 0.22
        t.data.align_x = "CENTER"
        t.data.align_y = "CENTER"
        t.data.materials.append(txt)
    return o


def main():
    global sc
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    C.make_materials()
    setup_render(256 if FINAL else 48)
    os.makedirs(OUT, exist_ok=True)

    # (a) catálogo
    cat = catalogo()
    if not ONLY or "catalogo" in ONLY:
        world((0.58, 0.58, 0.6), 1.0)
        g = plane("_ground", 200, flat_mat("_grey", (0.55, 0.55, 0.57), 0.9), (0, 0, 0))
        sun(3.2, (1, 0.97, 0.92), (48, 0, -28), angle=10)
        camera((-6.0, -17.0, 8.0), (0.3, -1.7, 0.8), ortho=10.8)
        render("catalogo", 1600, 900)
        bpy.data.objects.remove(g, do_unlink=True)
    clear_extras()
    set_hidden(cat, True)

    # módulo + layout
    domo, statics = build_module()
    placed = []
    for item_id, ang in LAYOUT:
        root, ob, meta = place(item_id, ang)
        placed.append((root, ob, meta, ang if ang is not None else 0.0))
    bpy.context.view_layer.update()
    rep = flush_report(placed, statics)
    with open(os.path.join(OUT, f"{VER}_encaixe.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(rep) + "\n")

    # (b) planta em fatias (vista de cima, domo cortado pelo clip da câmera)
    if not ONLY or "planta" in ONLY:
        marks = floor_marks()
        world((0.62, 0.62, 0.64), 1.0)
        if domo:
            for o in domo.values():
                if o.type == "MESH":
                    o.visible_shadow = False
        g = plane("_ground", 200, flat_mat("_grey2", (0.62, 0.62, 0.64), 0.9), (0, 0, -0.01))
        sun(3.5, (1, 0.97, 0.92), (18, 0, 30), angle=12)
        top = FZ + C.WALL_H + 0.06
        camera((0, 0, 40), (0, 0, 0), ortho=10.2, clip_start=40 - top)
        render("planta", 1400, 1400)
        bpy.data.objects.remove(g, do_unlink=True)
        set_hidden([marks] + [o for o in sc.objects if o.name.startswith("_lbl")], True)
        if domo:
            for o in domo.values():
                if o.type == "MESH":
                    o.visible_shadow = True
        clear_extras()

    # (c) interior na altura dos olhos
    if not ONLY or "interior" in ONLY:
        world((0.9, 0.5, 0.25), 0.6)
        g = plane("_ground", 400, flat_mat("_mars", (0.45, 0.22, 0.1), 0.95), (0, 0, 0))
        sun(5.0, (1, 0.86, 0.68), (12, 0, 160), angle=2)
        for k in range(8):  # luminárias quentes no alto da parede
            a = math.radians(22.5 + 45 * k)
            r = C.R_IN - 0.35
            light("POINT", (r * math.cos(a), r * math.sin(a), FZ + 1.95), 22, (1, 0.8, 0.58), 0.7)
        light("POINT", (0, 0, FZ + 3.6), 250, (1, 0.83, 0.62), 0.6)
        sc.view_settings.exposure = 0.35
        camera((0.2, -2.3, FZ + 1.6), (0.5, 2.0, FZ + 1.0), lens=16)
        render("interior", 1600, 900)


main()
