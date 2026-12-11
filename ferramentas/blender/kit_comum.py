"""Código comum do kit modular da base (D21): malha, materiais, parafusos, anéis,
pernas, sockets, export FBX e o rig de render.

Usado por domo_pequeno.py, corredores.py, montar_base.py e render_*.py.
Convenções: metros, Blender +Z pra cima, origem da peça no plano de apoio dos pés.
Sockets: empty no centro da face da flange, +Z local pra fora, +Y local pra cima.
FBX sem "bake space transform" (perde a rotação dos sockets); no Unity marcar
"Bake Axis Conversion".
"""
import math
import os

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SAIDA = os.path.join(ROOT, "ferramentas", "blender", "saida")
FBX_DIR = os.path.join(ROOT, "Unity", "Assets", "Art", "Base")

UP = Vector((0, 0, 1))
MATS = {}  # preenchido por reset_scene()/make_materials(); MB.build usa este dict

# medidas compartilhadas entre módulos e corredores
PORT_OD = 2.5             # diâmetro externo do corredor-tubo / colar das portas
PORT_Z = 1.85             # altura do eixo do tubo (e dos sockets) acima do chão
FLANGE_R = PORT_OD / 2 + 0.13   # raio externo da flange amarela da face


# ---------------------------------------------------------------- malha
class MB:
    """Acumula vértices/faces/material por face e vira um objeto."""

    def __init__(self):
        self.v, self.f, self.m = [], [], []

    def add(self, verts, faces, mat):
        o = len(self.v)
        self.v += [Vector(p) for p in verts]
        self.f += [[i + o for i in f] for f in faces]
        self.m += [mat] * len(faces)

    def build(self, name, merge=True):
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(p) for p in self.v], [], self.f)
        names = list(dict.fromkeys(self.m))
        for n in names:
            me.materials.append(MATS[n])
        for poly, mn in zip(me.polygons, self.m):
            poly.material_index = names.index(mn)
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        if merge:
            bm = bmesh.new()
            bm.from_mesh(me)
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
            bm.to_mesh(me)
            bm.free()
        return ob


def circle(r, n, phase=0.0):
    return [(r * math.cos(phase + 2 * math.pi * i / n), r * math.sin(phase + 2 * math.pi * i / n)) for i in range(n)]


def rect(w, h):
    return [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]


def frame(origin, z, y_hint=UP):
    z = Vector(z).normalized()
    if abs(z.dot(y_hint)) > 0.99:
        y_hint = Vector((0, 1, 0))
    x = y_hint.cross(z).normalized()
    y = z.cross(x)
    m = Matrix.Identity(4)
    for i in range(3):
        m[i][0], m[i][1], m[i][2], m[i][3] = x[i], y[i], z[i], origin[i]
    return m


def radial(theta_deg, r, z):
    t = math.radians(theta_deg)
    d = Vector((math.cos(t), math.sin(t), 0))
    return frame(Vector((r * d.x, r * d.y, z)), d)


def prism(mb, fr, outer, z0, z1, mat, inner=None, caps=True):
    """Extrusão de um contorno 2D (CCW) ao longo do Z local do frame."""
    n = len(outer)
    P = lambda p, z: fr @ Vector((p[0], p[1], z))
    if inner is None:
        verts = [P(p, z0) for p in outer] + [P(p, z1) for p in outer]
        faces = [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
        if caps:
            faces.append(list(range(n - 1, -1, -1)))
            faces.append(list(range(n, 2 * n)))
    else:
        verts = ([P(p, z0) for p in outer] + [P(p, z1) for p in outer]
                 + [P(p, z0) for p in inner] + [P(p, z1) for p in inner])
        faces = []
        for i in range(n):
            j = (i + 1) % n
            faces.append([i, j, n + j, n + i])                       # externo
            faces.append([2 * n + j, 2 * n + i, 3 * n + i, 3 * n + j])  # interno
            faces.append([n + i, n + j, 3 * n + j, 3 * n + i])        # topo
            faces.append([j, i, 2 * n + i, 2 * n + j])                # base
    mb.add(verts, faces, mat)


def box(mb, fr, w, h, d0, d1, mat):
    prism(mb, fr, rect(w, h), d0, d1, mat)


def bar(mb, p0, p1, r, mat, n=8, caps=False):
    """Cilindro (cano, corrimão, haste) entre dois pontos."""
    p0, p1 = Vector(p0), Vector(p1)
    prism(mb, frame(p0, p1 - p0), circle(r, n), 0, (p1 - p0).length, mat, caps=caps)


def arc_band(mb, r0, r1, z0, z1, a0, a1, mat, seg_deg=5.0):
    """Setor anular (faixa) entre ângulos a0..a1 em graus; 360 = anel fechado."""
    full = abs(a1 - a0) >= 359.99
    n = max(2, int(abs(a1 - a0) / seg_deg))
    cnt = n if full else n + 1
    prof = [(r0, z0), (r1, z0), (r1, z1), (r0, z1)]
    verts = []
    for i in range(cnt):
        t = math.radians(a0 + (a1 - a0) * i / n)
        c, s = math.cos(t), math.sin(t)
        verts += [(r * c, r * s, z) for r, z in prof]
    faces = []
    for i in range(n):
        a, b = 4 * i, 4 * ((i + 1) % cnt)
        for k in range(4):
            k2 = (k + 1) % 4
            faces.append([a + k, a + k2, b + k2, b + k])
    if not full:
        faces.append([3, 2, 1, 0])
        e = 4 * n
        faces.append([e, e + 1, e + 2, e + 3])
    mb.add(verts, faces, mat)


def lathe(mb, prof, mat, segs=48, closed=False, fr=None, a0=0.0, a1=360.0, seg_mats=None):
    """Revolução de um perfil (r, z) em torno do Z (do mundo ou do frame `fr`).
    a0..a1 em graus; arco parcial não fecha a volta (sem tampas).
    seg_mats: material por trecho do perfil (opcional; senão `mat` em tudo)."""
    m = len(prof)
    full = abs(a1 - a0) >= 359.99
    cnt = segs if full else segs + 1
    verts = []
    for i in range(cnt):
        t = math.radians(a0) + math.radians(a1 - a0) * i / segs
        verts += [(r * math.cos(t), r * math.sin(t), z) for r, z in prof]
    if fr is not None:
        verts = [fr @ Vector(v) for v in verts]
    faces, fm = [], []
    rng = m if closed else m - 1
    for i in range(segs):
        a, b = m * i, m * ((i + 1) % cnt)
        for k in range(rng):
            k2 = (k + 1) % m
            faces.append([a + k, a + k2, b + k2, b + k])
            fm.append(seg_mats[k] if seg_mats else mat)
    if not seg_mats:
        mb.add(verts, faces, mat)
        return
    o = len(mb.v)
    mb.v += [Vector(p) for p in verts]
    mb.f += [[i + o for i in f] for f in faces]
    mb.m += fm


def ring(mb, fr, r0, r1, s0, s1, mat, segs=40, a0=0.0, a1=360.0):
    """Anel (seção retangular) em torno do Z local de `fr`, de s0 a s1."""
    lathe(mb, [(r0, s0), (r1, s0), (r1, s1), (r0, s1)], mat, segs=segs, closed=True, fr=fr, a0=a0, a1=a1)


def bolt(mb, pos, normal, r=0.028, h=0.022, mat="M_Joint"):
    prism(mb, frame(pos, normal), circle(r, 6), -0.01, h, mat, caps=False)
    mb.add([frame(pos, normal) @ Vector((*p, h)) for p in circle(r, 6)], [list(range(6))], mat)


def bolt_ring(mb, fr, r, s, n, normal_sign=1.0, phase=0.0, **kw):
    """n parafusos num círculo de raio r no plano s do frame, apontando ±Z local."""
    nz = fr.col[2].xyz * normal_sign
    for p in circle(r, n, phase):
        bolt(mb, fr @ Vector((p[0], p[1], s)), nz, **kw)


# ---------------------------------------------------------------- materiais
def principled(name, base, rough, metal=0.0, emis=None, emis_str=0.0, noise=0.08, ao=0.6, brushed=False):
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*base, 1)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if emis:
        bsdf.inputs["Emission Color"].default_value = (*emis, 1)
        bsdf.inputs["Emission Strength"].default_value = emis_str
        return m
    # variação procedural: ruído na cor/rugosidade + sujeira nas frestas (AO)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 2.5
    nz.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    if brushed:
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (1, 1, 60)
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    aon = nt.nodes.new("ShaderNodeAmbientOcclusion")
    aon.inputs["Distance"].default_value = 0.25
    dark = tuple(c * (1 - noise * 2) for c in base)

    def mix(fac_sock, a, b):
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type = "RGBA"
        ins = [s for s in mx.inputs if s.type == "RGBA"]
        outs = [s for s in mx.outputs if s.type == "RGBA"]
        nt.links.new(fac_sock, mx.inputs[0])
        for sock, val in ((ins[0], a), (ins[1], b)):
            if isinstance(val, tuple):
                sock.default_value = (*val, 1)
            else:
                nt.links.new(val, sock)
        return outs[0]

    c1 = mix(nz.outputs["Fac"], dark, tuple(min(1, c * (1 + noise)) for c in base))
    grime = tuple(c * (1 - ao) for c in base)
    ramp = nt.nodes.new("ShaderNodeMapRange")
    ramp.inputs["From Min"].default_value = 0.35
    ramp.inputs["From Max"].default_value = 1.0
    nt.links.new(aon.outputs["AO"], ramp.inputs["Value"])
    c2 = mix(ramp.outputs["Result"], grime, c1)
    nt.links.new(c2, bsdf.inputs["Base Color"])
    rr = nt.nodes.new("ShaderNodeMapRange")
    rr.inputs["To Min"].default_value = rough - 0.12
    rr.inputs["To Max"].default_value = rough + 0.12
    nt.links.new(nz.outputs["Fac"], rr.inputs["Value"])
    nt.links.new(rr.outputs["Result"], bsdf.inputs["Roughness"])
    return m


def lin(hexs):
    c = [int(hexs[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def make_materials(light=False):
    """Cria os materiais do kit em MATS. `light` acrescenta M_Light (luz interna quente)."""
    MATS.clear()
    MATS.update({
        "M_Panel": principled("M_Panel", lin("CFB79C"), 0.55, noise=0.06, ao=0.55),
        "M_Joint": principled("M_Joint", lin("3A3D40"), 0.45, metal=0.6, ao=0.5),
        "M_Trim": principled("M_Trim", lin("E0A030"), 0.42, noise=0.06, ao=0.5),
        "M_Glass": principled("M_Glass", lin("0E3A44"), 0.05, emis=lin("5FE6F0"), emis_str=1.2),
        "M_Metal": principled("M_Metal", lin("8E9296"), 0.32, metal=1.0, ao=0.4, brushed=True),
    })
    if light:
        MATS["M_Light"] = principled("M_Light", lin("FFE2B0"), 0.3, emis=lin("FFD9A0"), emis_str=6.0)
    return MATS


def reset_scene(light=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 1.0
    return make_materials(light)


# ---------------------------------------------------------------- objetos
def apply_mods(ob):
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    for m in list(ob.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)


def boolean(ob, cutter_mb, op="DIFFERENCE", self_inter=False):
    """Aplica um boolean EXACT de `ob` com a malha acumulada em cutter_mb."""
    cutter = cutter_mb.build("Cutter")
    mod = ob.modifiers.new("cut", "BOOLEAN")
    mod.operation = op
    mod.solver = "EXACT"
    mod.object = cutter
    if self_inter:
        mod.use_self = True
    apply_mods(ob)
    bpy.data.objects.remove(cutter, do_unlink=True)
    return ob


def finish(ob, angle=35, recalc=None):
    """Smooth + arestas duras por ângulo, normais pra fora (exceto Interior) e Smart UV."""
    if recalc is None:
        recalc = ob.name not in ("Interior",)
    me = ob.data
    for p in me.polygons:
        p.use_smooth = True
    try:
        me.set_sharp_from_angle(angle=math.radians(angle))
    except Exception:
        pass
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.normals_make_consistent(inside=False) if recalc else None
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.005)
    bpy.ops.object.mode_set(mode="OBJECT")


def join(obs, name):
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.join()
    obs[0].name = name
    obs[0].data.name = name
    return obs[0]


def empty(name, mat, parent):
    e = bpy.data.objects.new(name, None)
    e.empty_display_type = "ARROWS"
    e.empty_display_size = 0.6
    e.matrix_world = mat
    e.parent = parent
    bpy.context.scene.collection.objects.link(e)
    return e


def root_empty(name):
    root = bpy.data.objects.new(name, None)
    root.empty_display_type = "PLAIN_AXES"
    bpy.context.scene.collection.objects.link(root)
    return root


# ---------------------------------------------------------------- peças comuns
def piston_leg(mb, top, foot, d):
    """Perna de pouso: pistão (camisa + anel amarelo + haste + pivô) e pé com sapata.
    `d` = direção horizontal da sapata."""
    axis = foot - top
    L = axis.length
    fr = frame(top, axis, d.cross(UP))
    prism(mb, fr, circle(0.13, 10), 0, L * 0.58, "M_Joint")          # camisa do pistão
    prism(mb, fr, circle(0.145, 10), L * 0.38, L * 0.5, "M_Trim")  # anel amarelo
    prism(mb, fr, circle(0.075, 10), L * 0.5, L, "M_Metal")          # haste
    prism(mb, fr, circle(0.12, 10), -0.08, 0.06, "M_Metal")         # pivô superior
    # pé: articulação + sapata
    box(mb, frame(foot - Vector((0, 0, 0.1)), UP, d), 0.18, 0.22, 0, 0.18, "M_Joint")
    box(mb, frame(Vector((foot.x, foot.y, foot.z - 0.22)), UP, d), 0.72, 0.72, 0, 0.12, "M_Metal")
    box(mb, frame(Vector((foot.x, foot.y, foot.z - 0.12)), UP, d), 0.54, 0.54, 0.02, 0.06, "M_Joint")
    box(mb, frame(Vector((foot.x, foot.y, foot.z - 0.12)), UP, d), 0.5, 0.08, 0, 0.06, "M_Trim")


def hatch(fr, face, name, ro=PORT_OD / 2, segs=48):
    """Tampa (escotilha fechada) de uma porta sem conexão; esconder quando encaixar."""
    hb = MB()
    prism(hb, fr, circle(ro - 0.14, segs), face - 0.2, face - 0.12, "M_Metal")
    prism(hb, fr, circle(0.55, 24), face - 0.12, face - 0.07, "M_Joint", inner=circle(0.42, 24))
    prism(hb, fr, circle(0.12, 12), face - 0.12, face - 0.02, "M_Trim")
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        sub = fr @ Matrix.Rotation(a, 4, "Z")
        box(hb, sub @ Matrix.Translation((0.3, 0, 0)), 0.36, 0.06, face - 0.12, face - 0.05, "M_Joint")
    for p in circle(ro - 0.2, 12):
        bolt(hb, fr @ Vector((p[0], p[1], face - 0.12)), fr.col[2].xyz, r=0.02, h=0.015)
    return hb.build(name)


def power_socket(mb, pos, normal, w=0.28, h=0.3):
    """Tomada de energia (D40): caixinha cinza-escura (w × h, 0,14 de fundo) com faixa amarela-laranja em cima,
    4 parafusos e uma bucha/isolador saindo da frente. `pos` = centro da caixa na superfície, `normal` = pra fora
    (o fundo entra 0,05 m na peça, cobre superfícies curvas). Devolve a matriz do empty Socket_Power: ponta da
    bucha, +Z pra fora, +Y pra cima (onde o cabo prende; CableViews.cs)."""
    n = Vector(normal).normalized()
    fr = frame(Vector(pos), n)
    box(mb, fr, w, h, -0.05, 0.14, "M_Joint")
    box(mb, fr @ Matrix.Translation((0, h / 2 - 0.05, 0)), w + 0.01, 0.06, -0.05, 0.145, "M_Trim")
    for sx in (-1, 1):
        for sy in (-1, 1):
            bolt(mb, fr @ Vector((sx * (w / 2 - 0.035), sy * (h / 2 - 0.035) - (0.03 if sy > 0 else 0), 0.14)), n,
                 r=0.012, h=0.008)
    b = fr @ Matrix.Translation((0, -0.03, 0))
    lathe(mb, [(0.03, 0.14), (0.055, 0.14), (0.055, 0.17), (0.03, 0.17)], "M_Metal", segs=12, fr=b)   # flange
    lathe(mb, [(0.03, 0.17), (0.065, 0.185), (0.065, 0.195), (0.03, 0.205), (0.06, 0.22), (0.06, 0.23),
               (0.03, 0.24), (0.025, 0.25)], "M_Panel", segs=12, fr=b)                                   # isolador
    lathe(mb, [(0.025, 0.25), (0.018, 0.25), (0.018, 0.29), (0.008, 0.3)], "M_Metal", segs=8, fr=b)       # terminal
    return frame(b @ Vector((0, 0, 0.3)), n)


def power_post(mb, x, y, normal, z=1.4):
    """Tomada num poste curto (peças sem parede livre a ~1,5 m: domo do extrator, painel fixo): sapata + tubo do
    chão até um pouco acima da caixa. Devolve a matriz do Socket_Power (ver power_socket)."""
    n = Vector(normal).normalized()
    box(mb, frame(Vector((x, y, 0)), UP, n), 0.24, 0.24, 0.0, 0.04, "M_Metal")
    prism(mb, frame(Vector((x, y, 0)), UP), circle(0.05, 10), 0.04, z + 0.22, "M_Joint")
    return power_socket(mb, Vector((x, y, z)) + n * 0.05, n)


def socket_frame(fr, s_face, dirn):
    """Matriz do socket na face de uma ponta de tubo: origem no centro da face,
    +Z = pra fora (dirn·eixo do frame), +Y = pra cima."""
    ax = fr.col[2].xyz * dirn
    return frame(fr @ Vector((0, 0, s_face)), ax)


# ---------------------------------------------------------------- estatística / export
def tri_report(tag, objs=None):
    objs = objs if objs is not None else [o for o in bpy.data.objects if o.type == "MESH"]
    per = {}
    for o in objs:
        o.data.calc_loop_triangles()
        per[o.name] = len(o.data.loop_triangles)
    total = sum(per.values())
    print(f"[{tag}] triângulos: {total}")
    for n in sorted(per):
        print(f"   {n:18s} {per[n]:6d} tris")
    return total, per


def export(blend_path, fbx_path, objects=None):
    """Salva o .blend (sem .blend1) e exporta o FBX (sem bake de eixos); fbx_path=None só salva o .blend."""
    os.makedirs(os.path.dirname(blend_path), exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0  # sem .blend1
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    if fbx_path is None:
        return
    os.makedirs(os.path.dirname(fbx_path), exist_ok=True)
    sel = objects is not None
    if sel:
        bpy.ops.object.select_all(action="DESELECT")
        for o in objects:
            o.select_set(True)
    bpy.ops.export_scene.fbx(
        filepath=fbx_path, use_selection=sel, object_types={"EMPTY", "MESH"},
        apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL",
        axis_forward="-Z", axis_up="Y", bake_space_transform=False,
        use_mesh_modifiers=True, mesh_smooth_type="FACE", use_tspace=False,
        add_leaf_bones=False, bake_anim=False, path_mode="STRIP")


# ---------------------------------------------------------------- rig de render
def setup_render(res=(1600, 900), samples=96):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.device = "CPU"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    # GTX 1660: OPTIX se o driver aceitar, senão CUDA. MARTE_GPU=CUDA força CUDA (no PC Xeon a OptiX do Blender 5.2
    # não compila os kernels: "unimplemented PTX intrinsics").
    kinds = [os.environ["MARTE_GPU"]] if os.environ.get("MARTE_GPU") else ["OPTIX", "CUDA"]
    for kind in kinds:
        try:
            prefs.compute_device_type = kind
            prefs.get_devices()
            gpus = [d for d in prefs.devices if d.type == kind]
            if not gpus:
                continue
            for d in prefs.devices:
                d.use = d.type == kind
            sc.cycles.device = "GPU"
            print(f"[render] Cycles {kind} GPU: {', '.join(d.name for d in gpus)} ({samples} amostras)")
            break
        except Exception as e:
            print(f"[render] {kind} indisponível: {e}")
    if sc.cycles.device == "CPU":
        print(f"[render] Cycles CPU ({samples} amostras)")
    sc.view_settings.view_transform = "AgX"
    return sc


def node_mat(name, color, rough=0.8):
    m = bpy.data.materials.new(name)
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    return m


def plane(name, size, mat, loc=(0, 0, 0), rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_plane_add(size=size, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(mat)
    return o


def world(top, bottom, strength=1.0):
    sc = bpy.context.scene
    w = bpy.data.worlds.new("W")
    sc.world = w
    nt = w.node_tree
    bg = nt.nodes.get("Background")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (*bottom, 1)
    ramp.color_ramp.elements[1].position = 0.35
    ramp.color_ramp.elements[1].color = (*top, 1)
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = strength


def sun(energy, color, rot_deg, angle=3.0):
    sc = bpy.context.scene
    d = bpy.data.lights.new("Sun", "SUN")
    d.energy, d.color, d.angle = energy, color, math.radians(angle)
    o = bpy.data.objects.new("Sun", d)
    o.rotation_euler = [math.radians(a) for a in rot_deg]
    sc.collection.objects.link(o)
    return o


def camera(target, az_deg, el_deg, dist, lens=50, ortho=None):
    sc = bpy.context.scene
    target = Vector(target)
    c = bpy.data.cameras.new("Cam")
    c.lens = lens
    c.clip_start = 0.05
    c.clip_end = 1000
    if ortho:
        c.type = "ORTHO"
        c.ortho_scale = ortho
    o = bpy.data.objects.new("Cam", c)
    sc.collection.objects.link(o)
    a, e = math.radians(az_deg), math.radians(el_deg)
    o.location = target + Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e))) * dist
    o.rotation_euler = (target - o.location).to_track_quat("-Z", "Y").to_euler()
    sc.camera = o
    return o


def clear_scene_extras():
    for o in list(bpy.context.scene.objects):
        if o.type in ("CAMERA", "LIGHT") or o.name.startswith("_"):
            bpy.data.objects.remove(o, do_unlink=True)


def mars_ground_mat(name="_mars"):
    mm = node_mat(name, (0.42, 0.2, 0.08), 0.95)
    nt = mm.node_tree
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 0.6
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.3
    nt.links.new(nz.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], nt.nodes.get("Principled BSDF").inputs["Normal"])
    return mm


def studio(ground_size=400):
    """Estúdio cinza claro (folhas do kit)."""
    world((0.62, 0.62, 0.63), (0.55, 0.55, 0.56), 1.0)
    plane("_ground", ground_size, node_mat("_grey", (0.55, 0.55, 0.56), 0.9))
    sun(3.0, (1, 0.98, 0.95), (50, 0, 20), angle=8)


def render(path):
    sc = bpy.context.scene
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("render:", path)
