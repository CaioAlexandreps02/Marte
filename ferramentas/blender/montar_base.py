"""Monta uma base de teste encaixando as peças pelos sockets (e valida o encaixe).

Uso (da raiz do repo):
    blender -b --python ferramentas/blender/montar_base.py

Monta: módulo 1 -tubo_longo- hub_T -tubo_janelas- módulo 2 (+ câmara de ar com escada);
ramal hub_T -tubo_rampa- tubo_curto- módulo 3 num terreno mais baixo; anteparas abertas.
Cada peça é posicionada SÓ pelo socket: M_peça = M_socket_alvo · Rot_Y(180°) · M_socket_local⁻¹
(+Z dos dois sockets opostos, +Y iguais). Depois confere todos os pares de sockets próximos
(distância, ângulo) e se as pernas tocam o chão. Salva ferramentas/blender/saida/montagem_base.blend.
"""
import math
import os
import random
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import corredores  # noqa: E402
import domo_pequeno  # noqa: E402
from kit_comum import SAIDA, mars_ground_mat, reset_scene  # noqa: E402

FLIP = Matrix.Rotation(math.pi, 4, "Y")


def base_name(o):
    return o.name.split(".")[0]


def child(root, name):
    for o in root.children:
        if base_name(o) == name:
            return o
    raise KeyError(f"{root.name}: {name}")


def snap(root, sock, target_root, target_sock, links):
    """Posiciona `root` pra que o socket `sock` encaixe em target_sock."""
    bpy.context.view_layer.update()
    s = child(root, sock)
    t = child(target_root, target_sock)
    local = root.matrix_world.inverted() @ s.matrix_world
    root.matrix_world = t.matrix_world @ FLIP @ local.inverted()
    bpy.context.view_layer.update()
    links.append((root, sock, target_root, target_sock))
    for r, sn in ((root, sock), (target_root, target_sock)):
        h = "Hatch_" + sn.split("_", 1)[1]
        for o in r.children:
            if base_name(o) == h:
                o.hide_render = True
                o.hide_viewport = True


def piece(name):
    root = domo_pequeno.build() if name == "domo_pequeno" else corredores.build(name)
    return root


def antepara(target_root, target_sock, aberta=True):
    a = corredores.build("antepara")
    bpy.context.view_layer.update()
    a.matrix_world = child(target_root, target_sock).matrix_world
    for o in a.children:
        if base_name(o) == ("Antepara_Fechada" if aberta else "Antepara_Aberta"):
            o.hide_render = o.hide_viewport = True
    return a


# ---------------------------------------------------------------- terreno
class Ground:
    """Planalto em z=0 com uma bacia mais baixa (z=-drop) num retângulo."""

    def __init__(self, drop, x0, x1, y_edge, soft=1.4):
        self.drop, self.x0, self.x1, self.y_edge, self.soft = drop, x0, x1, y_edge, soft

    @staticmethod
    def S(t):
        t = max(0.0, min(1.0, t))
        return t * t * (3 - 2 * t)

    def h(self, x, y):
        k = self.soft
        m = (self.S((self.y_edge - y) / k + 0.5) * self.S((y - self.y_edge + 22.0) / k + 0.5)
             * self.S((x - self.x0) / k + 0.5) * self.S((self.x1 - x) / k + 0.5))
        return -self.drop * m

    def build(self, cx, cy, size=140.0, step=0.5):
        n = int(size / step)
        verts, faces = [], []
        for j in range(n + 1):
            for i in range(n + 1):
                x, y = cx - size / 2 + i * step, cy - size / 2 + j * step
                verts.append((x, y, self.h(x, y) - 0.02))
        for j in range(n):
            for i in range(n):
                a = j * (n + 1) + i
                faces.append([a, a + 1, a + n + 2, a + n + 1])
        me = bpy.data.meshes.new("_ground")
        me.from_pydata(verts, [], faces)
        for p in me.polygons:
            p.use_smooth = True
        ob = bpy.data.objects.new("_ground", me)
        bpy.context.scene.collection.objects.link(ob)
        ob.data.materials.append(mars_ground_mat())
        return ob


def rocks(ground, avoid, n=70, seed=7, cx=0, cy=0, spread=45):
    rnd = random.Random(seed)
    mat = mars_ground_mat("_rock")
    mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (0.32, 0.14, 0.06, 1)
    placed = 0
    while placed < n:
        x, y = cx + rnd.uniform(-spread, spread), cy + rnd.uniform(-spread, spread)
        if any((Vector((x, y)) - a).length < r for a, r in avoid):
            continue
        s = rnd.uniform(0.2, 1.1) * (1.6 if rnd.random() < 0.15 else 1.0)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=s, location=(x, y, ground.h(x, y) + s * 0.15))
        o = bpy.context.active_object
        o.name = "_rock"
        o.scale = (rnd.uniform(0.8, 1.6), rnd.uniform(0.7, 1.3), rnd.uniform(0.4, 0.8))
        o.rotation_euler = (rnd.random(), rnd.random(), rnd.random() * 6)
        o.data.materials.append(mat)
        placed += 1


# ---------------------------------------------------------------- validação
def socket_list(roots):
    out = []
    for r in roots:
        for o in r.children:
            if o.type == "EMPTY" and base_name(o).startswith("Socket_") and base_name(o) != "Socket_Floor":
                out.append((r, o))
    return out


def validate(roots, links, ground):
    bpy.context.view_layer.update()
    print("\n[montar_base] validação dos encaixes")
    worst_d, worst_a = 0.0, 0.0
    socks = socket_list(roots)
    used = set()
    pairs = []
    for i, (ra, a) in enumerate(socks):
        for rb, b in socks[i + 1:]:
            if ra is rb:
                continue
            d = (a.matrix_world.translation - b.matrix_world.translation).length
            if d < 0.5:
                za, zb = a.matrix_world.col[2].xyz, b.matrix_world.col[2].xyz
                ya, yb = a.matrix_world.col[1].xyz, b.matrix_world.col[1].xyz
                ang_z = math.degrees(math.acos(max(-1, min(1, -za.dot(zb)))))
                ang_y = math.degrees(math.acos(max(-1, min(1, ya.dot(yb)))))
                pairs.append((ra.name, base_name(a), rb.name, base_name(b), d, ang_z, ang_y))
                used.add(a.name)
                used.add(b.name)
                worst_d, worst_a = max(worst_d, d), max(worst_a, ang_z, ang_y)
    for p in pairs:
        print(f"   {p[0]:16s}.{p[1]:9s} <-> {p[2]:16s}.{p[3]:9s}  dist={p[4] * 1000:7.3f} mm  "
              f"eixo={p[5]:6.3f}°  cima={p[6]:6.3f}°")
    expected = {(id(a), sa, id(b), sb) for a, sa, b, sb in links}
    print(f"   pares encaixados: {len(pairs)} (esperados {len(expected)}); "
          f"pior distância {worst_d * 1000:.3f} mm, pior ângulo {worst_a:.3f}°")
    free = [f"{r.name}.{base_name(o)}" for r, o in socks if o.name not in used]
    print("   sockets livres:", ", ".join(free))
    print("[montar_base] pés x chão (pernas devem tocar o terreno)")
    worst_g = 0.0
    for r in roots:
        legs = [o for o in r.children if base_name(o) == "Legs"]
        if not legs:
            continue
        mw = legs[0].matrix_world
        zs = [mw @ v.co for v in legs[0].data.vertices]
        zmin = min(p.z for p in zs)
        feet = [p for p in zs if p.z < zmin + 0.005]
        gap = max(abs(p.z - ground.h(p.x, p.y)) for p in feet)
        worst_g = max(worst_g, gap)
        print(f"   {r.name:16s} origem z={r.matrix_world.translation.z:+.3f}  pé mais baixo z={zmin:+.3f}  "
              f"maior folga pé/chão={gap * 100:5.1f} cm")
    return pairs, worst_d, worst_a, worst_g


def montar():
    reset_scene(light=True)
    links = []
    m1 = piece("domo_pequeno")
    longo = piece("tubo_longo")
    snap(longo, "Socket_A", m1, "Socket_E", links)
    hub = piece("hub_T")
    snap(hub, "Socket_A", longo, "Socket_B", links)       # hub virado: B aponta pra -Y (ramal)
    jan = piece("tubo_janelas")
    snap(jan, "Socket_A", hub, "Socket_C", links)
    m2 = piece("domo_pequeno")
    snap(m2, "Socket_W", jan, "Socket_B", links)
    ramp = piece("tubo_rampa")
    snap(ramp, "Socket_A", hub, "Socket_B", links)
    curto = piece("tubo_curto")
    snap(curto, "Socket_A", ramp, "Socket_B", links)
    m3 = piece("domo_pequeno")
    snap(m3, "Socket_N", curto, "Socket_B", links)
    ar = piece("camara_de_ar")
    snap(ar, "Socket_A", m2, "Socket_S", links)
    roots = [m1, longo, hub, jan, m2, ramp, curto, m3, ar]
    anteparas = [antepara(longo, "Socket_B"), antepara(jan, "Socket_A"), antepara(ramp, "Socket_A"),
                 antepara(ar, "Socket_A", aberta=False)]
    # terreno: bacia mais baixa sob a rampa e o módulo 3
    hub_p = hub.matrix_world.translation
    drop = -m3.matrix_world.translation.z
    ground = Ground(drop, hub_p.x - 7.5, hub_p.x + 7.5, hub_p.y - 3.0)
    validate(roots, links, ground)
    return dict(roots=roots, anteparas=anteparas, ground=ground, hub=hub, longo=longo, m1=m1, m2=m2, m3=m3)


if __name__ == "__main__":
    info = montar()
    g = info["ground"]
    hp = info["hub"].matrix_world.translation
    g.build(hp.x, hp.y - 6)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SAIDA, "montagem_base.blend"))
