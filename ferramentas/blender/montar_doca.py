"""Teste de acoplamento: rover pressurizado encaixado pelo Socket_Dock numa porta da base (D23).

Uso (da raiz do repo):
    blender -b --python ferramentas/blender/montar_doca.py

OBSOLETO (D27, 11/12/2026): o rover pressurizado não tem mais colar/Socket_Dock; mantido só como histórico.

Monta domo_pequeno -Socket_E- tubo_curto -Socket_B- rover_pressurizado.Socket_Dock, SÓ pelos sockets
(mesma regra de montar_base.snap: M_peça = M_alvo · RotY(180°) · M_socket⁻¹). Confere: pares de sockets
(distância/ângulo), rodas no chão (z = 0), rover nivelado, folga entre o rover e o módulo.
Salva ferramentas/blender/saida/veiculos/doca.blend.
"""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import corredores  # noqa: E402
import domo_pequeno  # noqa: E402
import montar_base as MBASE  # noqa: E402
import veiculos as V  # noqa: E402


def montar():
    V.reset_scene()
    links = []
    domo = domo_pequeno.build()
    tubo = corredores.build("tubo_curto")
    MBASE.snap(tubo, "Socket_A", domo, "Socket_E", links)
    rover = V.build("rover_pressurizado")
    MBASE.snap(rover, "Socket_Dock", tubo, "Socket_B", links)
    roots = [domo, tubo, rover]
    ground = MBASE.Ground(0.0, 0, 0, 0)          # chão plano em z = 0
    pairs, wd, wa, _ = MBASE.validate(roots, links, ground)
    print("[montar_doca] rodas x chão (z = 0)")
    worst_w = 0.0
    for o in rover.children:
        if o.name.startswith("Wheel_"):
            zmin = min((o.matrix_world @ v.co).z for v in o.data.vertices)
            worst_w = max(worst_w, abs(zmin))
            print(f"   {o.name:9s} ponto mais baixo z={zmin * 1000:+7.2f} mm")
    up = rover.matrix_world.col[2].xyz
    tilt = math.degrees(math.acos(max(-1.0, min(1.0, up.z))))
    print(f"   rover: origem={tuple(round(v, 3) for v in rover.matrix_world.translation)}  inclinação={tilt:.3f}°")
    # folga: ponto do rover (sem colar/escotilha) mais perto do eixo do domo, no plano
    dc = domo.matrix_world.translation.xy
    body = [o for o in rover.children if o.name.startswith("Body")][0]
    pts = [body.matrix_world @ v.co for v in body.data.vertices]
    near = min((p.xy - dc).length for p in pts if p.z > 0.3)
    print(f"   menor distância horizontal do casco do rover ao centro do domo: {near:.2f} m")
    print(f"[montar_doca] RESUMO: {len(pairs)} par(es) de sockets, pior distância {wd * 1000:.3f} mm, "
          f"pior ângulo {wa:.3f}°, pior roda/chão {worst_w * 1000:.2f} mm, inclinação {tilt:.3f}°")
    return dict(domo=domo, tubo=tubo, rover=rover, roots=roots)


if __name__ == "__main__":
    montar()
    bpy.context.preferences.filepaths.save_version = 0
    os.makedirs(V.SAIDA, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(V.SAIDA, "doca.blend"))
