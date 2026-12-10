"""Base comum dos móveis modulares (D21 — encaixe em fatias).

Cópia independente das utilidades de domo_pequeno.py (MB, materiais) pra não depender do
estado em andamento dos scripts do módulo/corredores. Só usa bpy/bmesh/mathutils.

Padrão de fatias (módulo pequeno) — ver design/bases/modelos/moveis/README.md:
  - R_IN = 3,88 m: raio interno da parede (DIAMETER/2 − WALL_THICK de domo_pequeno.py).
  - 8 setores de 45°, setor k centrado em k·45° (0° = +X = porta E). Portas nos setores pares.
  - Costas dos itens de parede = arco de raio R_BACK (4 mm de folga: a parede é um polígono de 5°).
  - Largura máxima de um item de n setores com profundidade d: 2·((R_IN − d)·tan(n·22,5°) − MARGIN).
  - Espaço local do item: origem no piso, no centro das costas; frente = −Y; X ao longo da parede.
"""
import math
import os

import bmesh
import bpy
from mathutils import Matrix, Vector

# ---------------------------------------------------------------- padrão de fatias
R_IN = 4.0 - 0.12          # domo_pequeno.py: DIAMETER/2 − WALL_THICK
R_BACK = R_IN - 0.004      # folga p/ o polígono da parede (sagita de 5° = 3,7 mm)
SECTORS = 8
SECTOR_DEG = 360.0 / SECTORS
MARGIN = 0.03              # folga lateral até a linha do setor
WALL_H = 2.0               # parede vertical acima do piso; acima disso o forro do domo fecha
MAX_WALL_ITEM_H = 1.98
CENTER_R = 1.15            # spot central: até o anel amarelo do piso (Ø 2,3 m)
RING_R = 2.25              # spots do anel interno (centro do item)
RING_ANGLES = [22.5 + 45.0 * k for k in range(8)]
FLOOR_Z = 0.8              # piso do módulo acima do chão (só p/ montar as cenas de render)

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BLEND_DIR = os.path.join(ROOT, "ferramentas", "blender", "saida", "moveis")
FBX_DIR = os.path.join(ROOT, "Unity", "Assets", "Art", "Base", "Moveis")

UP = Vector((0, 0, 1))
MATS = {}


def max_width(n_sectors, depth):
    return 2 * ((R_IN - depth) * math.tan(math.radians(n_sectors * SECTOR_DEG / 2)) - MARGIN)


def arc_y(x):
    """Y local das costas curvas na posição x (0 no centro, negativo nas pontas)."""
    return -R_BACK + math.sqrt(R_BACK * R_BACK - x * x)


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

    def extend(self, other, mat4=None):
        o = len(self.v)
        self.v += [(mat4 @ p) if mat4 else p.copy() for p in other.v]
        self.f += [[i + o for i in f] for f in other.f]
        self.m += list(other.m)

    def build(self, name):
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(p) for p in self.v], [], self.f)
        names = list(dict.fromkeys(self.m))
        for n in names:
            me.materials.append(MATS[n])
        for poly, mn in zip(me.polygons, self.m):
            poly.material_index = names.index(mn)
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob


def circle(r, n, phase=0.0):
    return [(r * math.cos(phase + 2 * math.pi * i / n), r * math.sin(phase + 2 * math.pi * i / n)) for i in range(n)]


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


def prism(mb, fr, outer, z0, z1, mat, caps=True):
    """Extrusão de um contorno 2D convexo (CCW) ao longo do Z local do frame."""
    n = len(outer)
    P = lambda p, z: fr @ Vector((p[0], p[1], z))
    verts = [P(p, z0) for p in outer] + [P(p, z1) for p in outer]
    faces = [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
    if caps:
        faces.append(list(range(n - 1, -1, -1)))
        faces.append(list(range(n, 2 * n)))
    mb.add(verts, faces, mat)


def box(mb, x0, y0, z0, x1, y1, z1, mat, m4=None):
    """Caixa alinhada aos eixos entre dois cantos (12 tris)."""
    xa, xb = sorted((x0, x1))
    ya, yb = sorted((y0, y1))
    za, zb = sorted((z0, z1))
    v = [(xa, ya, za), (xb, ya, za), (xb, yb, za), (xa, yb, za),
         (xa, ya, zb), (xb, ya, zb), (xb, yb, zb), (xa, yb, zb)]
    if m4:
        v = [m4 @ Vector(p) for p in v]
    f = [[3, 2, 1, 0], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
    mb.add(v, f, mat)


def cbox(mb, cx, cy, cz, sx, sy, sz, mat, m4=None):
    box(mb, cx - sx / 2, cy - sy / 2, cz - sz / 2, cx + sx / 2, cy + sy / 2, cz + sz / 2, mat, m4)


def cyl(mb, p0, p1, r, mat, n=8, caps=True):
    p0, p1 = Vector(p0), Vector(p1)
    prism(mb, frame(p0, p1 - p0), circle(r, n, math.pi / n), 0, (p1 - p0).length, mat, caps)


def pipe(mb, pts, r, mat, n=8):
    for a, b in zip(pts, pts[1:]):
        cyl(mb, a, b, r, mat, n, caps=False)
    for p in pts[1:-1]:
        ico(mb, p, r, mat, sub=1)


def ico(mb, c, r, mat, sub=1, scale=(1, 1, 1)):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    v = [Vector(c) + Vector((p.co.x * scale[0], p.co.y * scale[1], p.co.z * scale[2])) for p in bm.verts]
    f = [[vv.index for vv in face.verts] for face in bm.faces]
    bm.free()
    mb.add(v, f, mat)


def guarded(mb, x0, y0, z0, x1, y1, z1, mat="M_Panel", g=0.07, t=0.012, top=True, bottom=True):
    """Caixa com cantoneiras amarelas nas 4 quinas verticais (topo/base) — o 'visual' do conceito."""
    box(mb, x0, y0, z0, x1, y1, z1, mat)
    xa, xb = sorted((x0, x1))
    ya, yb = sorted((y0, y1))
    za, zb = sorted((z0, z1))
    zs = ([(zb - g, zb + t)] if top else []) + ([(za, za + g)] if bottom else [])
    e = min(0.035, (xb - xa) / 6)
    for x, sx in ((xa, 1), (xb, -1)):
        for y, sy in ((ya, 1), (yb, -1)):
            box(mb, x - 0.004 * sx, y - 0.004 * sy, za, x + e * sx, y + e * sy, zb, "M_Joint")  # quina escura
            for c0, c1 in zs:
                box(mb, x - t * sx, y - t * sy, c0, x + g * sx, y + g * sy, c1, "M_Trim")


def backer(mb, W, z0, z1, extra=0.03, mat="M_Panel", segs=None):
    """Painel de costas curvo: atrás = arco R_BACK (encosta na parede), frente = plano.
    Devolve o Y da face da frente (onde o corpo reto do item começa)."""
    yf = arc_y(W / 2) - extra
    n = segs or max(4, int(math.degrees(2 * math.asin(W / 2 / R_BACK)) / 2.5))
    arc = []
    for i in range(n + 1):
        x = W / 2 - W * i / n
        arc.append((x, arc_y(x)))
    # contorno CCW: frente-esq, frente-dir, arco dir->esq
    outline = [(-W / 2, yf), (W / 2, yf)] + arc
    prism(mb, Matrix.Identity(4), outline, z0, z1, mat)
    return yf


def back_points(W, n=24):
    """Pontos de amostra das costas curvas (espaço local, z=0) — pro teste de encaixe."""
    return [Vector((W / 2 - W * i / n, arc_y(W / 2 - W * i / n), 0)) for i in range(n + 1)]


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
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 6.0
    nz.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    if brushed:
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (1, 1, 60)
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    aon = nt.nodes.new("ShaderNodeAmbientOcclusion")
    aon.inputs["Distance"].default_value = 0.08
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
    rr.inputs["To Min"].default_value = max(0.0, rough - 0.12)
    rr.inputs["To Max"].default_value = rough + 0.12
    nt.links.new(nz.outputs["Fac"], rr.inputs["Value"])
    nt.links.new(rr.outputs["Result"], bsdf.inputs["Roughness"])
    return m


def lin(hexs):
    c = [int(hexs[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def make_materials():
    """Mesma paleta do módulo (M_Panel/M_Joint/M_Trim/M_Glass/M_Metal) + extras dos móveis."""
    global MATS
    MATS.clear()
    MATS.update({
        "M_Panel": principled("M_Panel", lin("CFB79C"), 0.55, noise=0.06, ao=0.55),
        "M_Joint": principled("M_Joint", lin("3A3D40"), 0.45, metal=0.6, ao=0.5),
        "M_Trim": principled("M_Trim", lin("E0A030"), 0.42, noise=0.06, ao=0.5),
        "M_Glass": principled("M_Glass", lin("0E3A44"), 0.05, emis=lin("5FE6F0"), emis_str=1.2),
        "M_Metal": principled("M_Metal", lin("8E9296"), 0.32, metal=1.0, ao=0.4, brushed=True),
        # extras (só nos móveis)
        "M_Fabric": principled("M_Fabric", lin("C98A2E"), 0.9, noise=0.05, ao=0.4),     # cobertor/almofada ocre
        "M_Cushion": principled("M_Cushion", lin("DCD6CC"), 0.85, noise=0.04, ao=0.4),  # colchão/travesseiro
        "M_Plant": principled("M_Plant", lin("5E9E32"), 0.6, noise=0.15, ao=0.5),
        "M_Plant2": principled("M_Plant2", lin("9CCB4A"), 0.6, noise=0.15, ao=0.5),
        "M_Fruit": principled("M_Fruit", lin("E8742A"), 0.35, noise=0.05, ao=0.3),      # laranja, nunca vermelho
        "M_Light": principled("M_Light", lin("FFE2B0"), 0.3, emis=lin("FFD49A"), emis_str=6.0),
        "M_Screen": principled("M_Screen", lin("0B2C34"), 0.1, emis=lin("4FE3F0"), emis_str=2.5),
    })
    return MATS


# ---------------------------------------------------------------- objeto final
def finish_mesh(ob, angle=50):  # 50°: caixas ficam duras, cilindros/plantas suaves
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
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
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.005)
    bpy.ops.object.mode_set(mode="OBJECT")


def tri_count(ob):
    ob.data.calc_loop_triangles()
    return len(ob.data.loop_triangles)


def setup_gpu(scene):
    """Cycles na GPU (OPTIX, senão CUDA); CPU se não houver. Imprime o dispositivo usado."""
    scene.render.engine = "CYCLES"
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for kind in ("OPTIX", "CUDA"):
            try:
                prefs.compute_device_type = kind
                prefs.get_devices()
            except Exception:
                continue
            gpus = [d for d in prefs.devices if d.type == kind]
            if gpus:
                for d in prefs.devices:
                    d.use = d.type == kind
                scene.cycles.device = "GPU"
                print(f"[render] dispositivo: GPU {kind} — {', '.join(d.name for d in gpus)}")
                return "GPU"
    except Exception as e:
        print("[render] GPU indisponível:", e)
    scene.cycles.device = "CPU"
    print("[render] dispositivo: CPU")
    return "CPU"
