"""Monta um pátio de fábrica de teste encaixando as peças pelos sockets/portas (e valida o encaixe).

Uso (da raiz do repo):
    blender -b --python ferramentas/blender/montar_patio.py

Fundações 4×4 ladrilhadas SÓ por socket (Socket_E→Socket_W, Socket_N→Socket_S); máquinas no
Socket_Top; tubos encaixados porta→tubo→tubo→porta pela mesma regra do kit da base
(M_peça = M_alvo · RotY(180°) · M_socket⁻¹). A ponta final de cada linha de tubo tem que cair
exatamente na porta de entrada da máquina seguinte — é isso que a validação confere.
Salva ferramentas/blender/saida/fabrica/patio.blend.
"""
import math
import os
import random
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fabrica as FB  # noqa: E402
import montar_base as MBASE  # noqa: E402
from kit_comum import MATS, MB, bar  # noqa: E402

T = Matrix.Translation
child, base_name = MBASE.child, MBASE.base_name


def snap(root, sock, target_root, target_sock, links):
    MBASE.snap(root, sock, target_root, target_sock, links)


def piece(name):
    if name == "domo_pequeno":
        import domo_pequeno
        return domo_pequeno.build()
    if name in ("tubo_longo", "tubo_curto", "hub_T"):
        import corredores
        return corredores.build(name)
    return FB.build(name)


def top_of(f):
    bpy.context.view_layer.update()
    return child(f, "Socket_Top").matrix_world


def foundations(cols, rows, origin, links):
    """Grade cols×rows de fundações, a 1ª na posição `origin` (centro), o resto só por sockets."""
    grid = {}
    for j in range(rows):
        for i in range(cols):
            f = piece("fundacao_4x4")
            if i == 0 and j == 0:
                f.matrix_world = T(Vector(origin))
            elif i == 0:
                snap(f, "Socket_S", grid[(0, j - 1)], "Socket_N", links)
            else:
                snap(f, "Socket_W", grid[(i - 1, j)], "Socket_E", links)
            grid[(i, j)] = f
    return grid


def on_top(machine, f, offset=(0, 0), rot=0.0):
    machine.matrix_world = top_of(f) @ T((offset[0], offset[1], 0)) @ Matrix.Rotation(math.radians(rot), 4, "Z")
    bpy.context.view_layer.update()


def tube_line(start_root, start_port, kinds, links):
    """Encadeia tubos a partir de uma porta; devolve a lista de tubos."""
    out, prev, prev_s = [], start_root, start_port
    for k in kinds:
        t = piece("tubo_transporte_reto" if k == "reto" else "tubo_transporte_curva")
        snap(t, "Socket_A", prev, prev_s, links)
        out.append(t)
        prev, prev_s = t, "Socket_B"
    return out


def support_under(tube, s=0.0):
    sp = piece("tubo_transporte_suporte")
    bpy.context.view_layer.update()
    sp.matrix_world = tube.matrix_world @ T((s, 0, 0))
    return sp


# ---------------------------------------------------------------- itens (só render)
def item(kind, mw, rnd):
    mb = MB()
    if kind == "minerio":
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.1)
        o = bpy.context.active_object
        for v in o.data.vertices:
            v.co *= rnd.uniform(0.75, 1.2)
        o.scale = (1.25, 1.0, 0.85)
        o.rotation_euler = (0, 0, rnd.random() * 6)
        o.data.materials.append(MATS["M_Ore"])
        o.name = "_item"
        o.matrix_world = mw @ T((0, 0, 0.075)) @ o.matrix_basis
        return o
    if kind == "lingote":
        FB.prism(mb, Matrix.Identity(4), [(-0.16, -0.08), (0.16, -0.08), (0.16, 0.08), (-0.16, 0.08)], 0.0, 0.03, "M_Metal")
        FB.prism(mb, Matrix.Identity(4), [(-0.13, -0.06), (0.13, -0.06), (0.13, 0.06), (-0.13, 0.06)], 0.03, 0.08, "M_Metal")
    elif kind == "tijolo":
        FB.bblk(mb, -0.14, 0.14, -0.08, 0.08, 0.0, 0.09, "M_Brick", 0.01)
    else:  # peça montada
        FB.bblk(mb, -0.12, 0.12, -0.09, 0.09, 0.0, 0.05, "M_Metal", 0.01)
        FB.bblk(mb, -0.05, 0.05, -0.05, 0.05, 0.05, 0.13, "M_Trim", 0.01)
    o = mb.build("_item")
    o.matrix_world = mw
    return o


def trays(tube, kind, rnd, ss=(-1.33, 0.0, 1.33)):
    bpy.context.view_layer.update()
    for s in ss:
        b = FB.build("bandeja")
        mw = tube.matrix_world @ T((s, 0, FB.TUBE_Z - 0.12))
        b.matrix_world = mw
        item(kind, mw, rnd)


def trays_curve(tube, kind, rnd):
    bpy.context.view_layer.update()
    R = FB.BEND_R
    for phi in (math.pi / 4,):
        p = Vector((R * math.sin(phi), R - R * math.cos(phi), FB.TUBE_Z - 0.12))
        mw = tube.matrix_world @ T(p) @ Matrix.Rotation(phi, 4, "Z")
        b = FB.build("bandeja")
        b.matrix_world = mw
        item(kind, mw, rnd)


def catenary(p0, p1, sag, n=16, r=0.02):
    mb = MB()
    pts = []
    for i in range(n + 1):
        t = i / n
        pts.append(p0.lerp(p1, t) - Vector((0, 0, sag * 4 * t * (1 - t))))
    for a, b in zip(pts, pts[1:]):
        bar(mb, a, b, r, "M_Dark", n=6)
    return mb.build("_cable", merge=False)


def poles(positions, rot=90.0):
    out = []
    for p in positions:
        pl = piece("poste_energia")
        pl.matrix_world = T(Vector(p)) @ Matrix.Rotation(math.radians(rot), 4, "Z")
        out.append(pl)
    bpy.context.view_layer.update()
    for a, b in zip(out, out[1:]):
        for c in ("Cable_A", "Cable_B"):
            catenary(child(a, c).matrix_world.translation, child(b, c).matrix_world.translation, 0.9)
    return out


def drop_cable(pole, cable, to):
    """Cabo do poste até a caixa de junção da borda de uma fundação (energia entra pelas fundações)."""
    bpy.context.view_layer.update()
    return catenary(child(pole, cable).matrix_world.translation, Vector(to), 0.6)


# ---------------------------------------------------------------- validação
PORT_PREFIX = ("Socket_", "In_", "Out_", "Pipe_")
SKIP = ("Socket_Top", "Socket_Floor", "Socket_Tube")


def connectors(roots):
    out = []
    for r in roots:
        for o in r.children:
            n = base_name(o)
            if o.type == "EMPTY" and n.startswith(PORT_PREFIX) and n not in SKIP:
                out.append((r, o))
    return out


def validate(roots, links, supports, tubes):
    bpy.context.view_layer.update()
    print("\n[montar_patio] validação dos encaixes")
    cons = connectors(roots)
    pairs, used = [], set()
    worst_d = worst_a = 0.0
    for i, (ra, a) in enumerate(cons):
        for rb, b in cons[i + 1:]:
            if ra is rb:
                continue
            d = (a.matrix_world.translation - b.matrix_world.translation).length
            if d < 0.3:
                za, zb = a.matrix_world.col[2].xyz, b.matrix_world.col[2].xyz
                ya, yb = a.matrix_world.col[1].xyz, b.matrix_world.col[1].xyz
                az = math.degrees(math.acos(max(-1, min(1, -za.dot(zb)))))
                ay = math.degrees(math.acos(max(-1, min(1, ya.dot(yb)))))
                pairs.append((ra.name, base_name(a), rb.name, base_name(b), d, az, ay))
                used |= {a.name, b.name}
                worst_d, worst_a = max(worst_d, d), max(worst_a, az, ay)
    kinds = {}
    for p in pairs:
        k = "fundação" if p[1].startswith("Socket_") and p[3].startswith("Socket_") and "fundacao" in p[0] and "fundacao" in p[2] else \
            ("porta↔tubo" if (p[1][:3] in ("In_", "Out") or p[3][:3] in ("In_", "Out")) else "tubo↔tubo")
        kinds[k] = kinds.get(k, 0) + 1
        if k != "fundação":
            print(f"   {p[0]:26s}.{p[1]:9s} <-> {p[2]:26s}.{p[3]:9s}  dist={p[4] * 1000:7.3f} mm  eixo={p[5]:6.3f}°  cima={p[6]:6.3f}°")
    print(f"   pares encaixados: {len(pairs)} ({', '.join(f'{k}: {v}' for k, v in kinds.items())}); "
          f"esperados pelo snap: {len(links)}; pior distância {worst_d * 1000:.3f} mm, pior ângulo {worst_a:.3f}°")
    # suportes: Socket_Tube no eixo do tubo
    worst_s = 0.0
    for sp, tb in zip(supports, tubes):
        st = child(sp, "Socket_Tube").matrix_world.translation
        a = child(tb, "Socket_A").matrix_world.translation
        b = child(tb, "Socket_B").matrix_world.translation
        d = (b - a).normalized()
        off = ((st - a) - d * (st - a).dot(d)).length
        worst_s = max(worst_s, off)
    print(f"   suportes: {len(supports)}, pior desvio do berço ao eixo do tubo = {worst_s * 1000:.3f} mm")
    free = [f"{r.name}.{base_name(o)}" for r, o in cons if o.name not in used and not base_name(o).startswith("Socket_")]
    print("   portas livres:", ", ".join(free))
    return pairs, worst_d, worst_a


def montar():
    FB.reset_scene()
    links, rnd = [], random.Random(11)
    # 7 × 4 fundações: x -8..20, y -8..8 (centros -6..18, -6..6)
    grid = foundations(7, 4, (-6, -6, 0), links)
    G = lambda cx, cy: grid[(int((cx + 6) / 4), int((cy + 6) / 4))]  # noqa: E731
    sint = piece("sinterizadora"); on_top(sint, G(-6, -2), (2, 0))
    forno = piece("forno_reducao"); on_top(forno, G(2, 2), (2, 2))
    mont = piece("montadora"); on_top(mont, G(14, 2), (2, 2))
    moxie = piece("moxie"); on_top(moxie, G(6, -6))
    saba = piece("sabatier"); on_top(saba, G(14, -6), (2, 0))
    minA = piece("minerador"); minA.matrix_world = T((-14, -2, 0))
    minB = piece("minerador"); minB.matrix_world = T((-14, 4, 0))
    # linhas de tubo
    lA = tube_line(minA, "Out_1", ["reto"], links)              # minerador A → sinterizadora
    lB = tube_line(minB, "Out_1", ["reto"] * 3, links)          # minerador B → forno
    lC = tube_line(forno, "Out_1", ["reto"], links)             # forno (ferro) → montadora
    lD = tube_line(mont, "Out_1", ["curva", "reto"], links)     # montadora → (base)
    lE = tube_line(sint, "Out_1", ["curva"], links)             # sinterizadora → (estoque)
    machines = [sint, forno, mont, moxie, saba, minA, minB]
    tubes = lA + lB + lC + lD + lE
    sup_tubes = [lB[1], lB[2], lC[0], lA[0]]
    supports = [support_under(t, 0.0) for t in sup_tubes[:3]] + [support_under(lA[0], 1.0)]
    for t in lA:
        trays(t, "minerio", rnd)
    for t in lB:
        trays(t, "minerio", rnd)
    trays(lC[0], "lingote", rnd)
    trays_curve(lD[0], "peca", rnd)
    trays(lD[1], "peca", rnd, ss=(-1.33, 1.33))
    trays_curve(lE[0], "tijolo", rnd)
    roots = list(grid.values()) + machines + tubes
    validate(roots, links, supports, sup_tubes)
    return dict(grid=grid, machines=machines, tubes=tubes, supports=supports, forno=forno, mins=[minA, minB],
                roots=roots)


if __name__ == "__main__":
    montar()
    os.makedirs(FB.SAIDA, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(FB.SAIDA, "patio.blend"))
