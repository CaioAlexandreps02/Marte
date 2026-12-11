"""Animações do astronauta nos veículos (D32): dirigir, entrar e sair. Cria Actions no rig, sem mexer na malha.

Uso (da raiz do repo):
    blender -b --python ferramentas/blender/animacoes_astronauta.py                     # só o .blend de saída
    blender -b --python ferramentas/blender/animacoes_astronauta.py -- --render         # + folhas de frames (jpg)
    blender -b --python ferramentas/blender/animacoes_astronauta.py -- --video          # + vídeos mp4 (EEVEE)
    blender -b --python ferramentas/blender/animacoes_astronauta.py -- --fbx            # versão final: FBX no Unity

Fonte: arte/personagem/astronauta.blend (não é sobrescrito). Saída: ferramentas/blender/saida/personagem/
astronauta_animacoes.blend, renders em design/personagem/animacoes/, FBX só de animação (mesmo rig, sem malha) em
Unity/Assets/Art/Characters/Animations/Astronaut_Vehicle.fbx (sem bake_space_transform → no Unity, Bake Axis
Conversion; o editor script Marte → Characters → Import Vehicle Animations faz isso).

Clipes (24 fps): Drive_Idle (loop 4 s), Enter_Open/Exit_Open (rover aberto, 2 s), Enter_Cab/Exit_Cab (cabine alta
com 2 degraus, 2,6 s). Exit = Enter de trás pra frente.

Convenções (o Unity depende delas — RoverView.cs):
- Rig na origem, frente = −Y, esquerda do astronauta = +X (como os veículos: motorista do lado +X).
- SENTADO: a cabeça do osso Hips fica na ORIGEM. O assento fica HIP_ABOVE_SEAT abaixo; o empty Driver dos veículos
  marca o assento, então no Unity: raiz do corpo = Driver + up × HIP_ABOVE_SEAT.
- De pé ao lado: o astronauta começa (Enter) / termina (Exit) do lado do motorista (+X), STAND_SIDE metros do
  quadril sentado, de frente pro veículo (virado pra −X), pés no chão = SEAT_HEIGHT abaixo do assento.
  Veículos com outra altura/largura: o Unity desliza o corpo pela diferença durante o clipe.
- Mãos e pés por IK analítico de dobradiça (Rig.solve_limbs; alvos animados, joelho segue a ponta do pé, perna ≤ 97%); quadril por um controle; coluna por FK. Tudo é
  "assado" (visual keying) em Actions só do rig.
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Euler, Matrix, Quaternion, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
SRC = os.path.join(ROOT, "arte", "personagem", "astronauta.blend")
OUT_BLEND = os.path.join(HERE, "saida", "personagem", "astronauta_animacoes.blend")
FBX = os.path.join(ROOT, "Unity", "Assets", "Art", "Characters", "Animations", "Astronaut_Vehicle.fbx")
RENDERS = os.path.join(ROOT, "design", "personagem", "animacoes")

FPS = 24
HIP_ABOVE_SEAT = 0.12            # quadril sentado acima do assento (= empty Driver) — RoverView.HipAboveSeat
REST_HIP = 0.93                  # altura do quadril de pé (rest)
ANKLE = 0.11                     # tornozelo acima da sola
# Referência de cada tipo de clipe (RoverView.ClipRef): altura do assento (Driver) e distância lateral de pé.
OPEN = dict(seat=1.05, side=1.2)     # rover_aberto: Driver z = 1,05; ao lado = meia largura (rodas) + folga
CAB = dict(seat=1.75, side=1.3)      # caminhão / cabine: Driver z = 1,75
# Pose de dirigir (relativa ao quadril sentado): volante do rover aberto, pés no assoalho da banheira (z −0,27).
WHEEL_C = Vector((0.0, -0.50, 0.17))
WHEEL_AXIS = Vector((0.0, 0.83, 0.55)).normalized()   # coluna de direção (aponta pro motorista)
WHEEL_R = 0.165
DRIVE_FOOT = Vector((0.15, -0.66, -0.27 + ANKLE))

SIDES = (("L", 1), ("R", -1))
LIMBS = {"Foot": ("UpperLeg", "LowerLeg", "Foot"), "Hand": ("UpperArm", "LowerArm", "Hand")}
AIR_FOOT = 0.25                  # quanto o pé no ar ainda segue a orientação do alvo
MAX_EXT = 0.97                   # extensão máxima da perna (fração do comprimento coxa + canela)
SPINE = (("Spine", 0.4), ("Chest", 0.3), ("UpperChest", 0.3))


# ---------------------------------------------------------------- poses
def rz(deg, v):
    return Matrix.Rotation(math.radians(deg), 3, "Z") @ Vector(v)


def pose(body, yaw=0.0, pitch=0.0, roll=0.0, spine=0.0, head=0.0, feet=None, hands=None):
    """body = posição do quadril; yaw 0 = de frente (−Y), −90 = virado pra −X (pro veículo).
    feet/hands: {"L": (pos, rot)}; pé rot = (yaw, pitch) [pitch + = ponta pra baixo];
    mão rot = (rx, rz) [rx −90 = dedos pra frente; rz = guinada]."""
    return dict(body=Vector(body), rot=(pitch, roll, yaw), spine=spine, head=head, feet=feet, hands=hands)


def stand_feet(hip, yaw, ground, spread=0.15, lift=None):
    """Pés sob o quadril, virados com o corpo. lift = {"L": (dx_local_fwd, dz)} pra um passo."""
    out = {}
    for s, sg in SIDES:
        dfwd, dz = (lift or {}).get(s, (0.0, 0.0))
        p = Vector(hip) + rz(yaw, (sg * spread, -0.03 - dfwd, 0.0))
        p.z = ground + ANKLE + dz
        out[s] = (p, (yaw, 0.0))
    return out


def relaxed_hands(hip, yaw, z=-0.08):
    return {s: (Vector(hip) + rz(yaw, (sg * 0.30, -0.06, z)), (0.0, yaw)) for s, sg in SIDES}


def drive(t=0.0):
    """Pose de dirigir; t em [0, 1) = fase do loop (balanço do tronco + volante)."""
    a = 2 * math.pi * t
    steer = 7.0 * math.sin(a) + 3.0 * math.sin(2 * a + 0.7)
    hands = {}
    for s, sg in SIDES:
        rim = Quaternion(WHEEL_AXIS, math.radians(steer)) @ Vector((sg * WHEEL_R * 0.8, 0.0, 0.0))
        rim = rim - WHEEL_AXIS * rim.dot(WHEEL_AXIS)
        p = WHEEL_C + rim + Vector((0.0, 0.07, -0.02))   # punho um pouco atrás do aro (a luva segura o aro)
        hands[s] = (p, (-75.0, sg * 8.0))
    feet = {s: (Vector((sg * DRIVE_FOOT.x, DRIVE_FOOT.y, DRIVE_FOOT.z)), (0.0, -8.0)) for s, sg in SIDES}
    return pose((0.0, 0.0, 0.0), yaw=1.2 * math.sin(a + 1.0), pitch=10.0 + 1.0 * math.sin(2 * a),
                roll=1.0 * math.sin(a), spine=4.0 + 1.5 * math.sin(2 * a + 1.3), head=-6.0 + 2.0 * math.sin(a + 2.0),
                feet=feet, hands=hands)


def clip_drive():
    n = 4 * FPS
    return n, [(f, drive(f / n)) for f in range(0, n + 1, 8)], True


def clip_enter_open():
    """Rover aberto: banheira com soleira alta (1,12 m do chão) — pisa no estribo, passa a perna e senta."""
    g = -(OPEN["seat"] + HIP_ABOVE_SEAT)          # chão, relativo ao quadril sentado
    hs = g + REST_HIP                              # quadril de pé
    x0 = OPEN["side"]
    step = Vector((0.46, -0.12, -0.62 + ANKLE))    # estribo (z 0,55 do chão)
    post = Vector((0.31, -0.66, 0.12))             # coluna dianteira da gaiola (mão esquerda)
    sill = Vector((0.37, 0.28, -0.02))             # soleira ao lado do encosto (mão direita)
    grip_post = (-90.0, -90.0)                     # dedos pro veículo (−X), polegar pra cima
    grip_sill = (-150.0, -90.0)                    # palma pra baixo, apoiada
    d = drive(0.0)
    k = []
    k.append((0, pose((x0, 0, hs), -90, feet=stand_feet((x0, 0, hs), -90, g), hands=relaxed_hands((x0, 0, hs), -90))))
    k.append((6, pose((x0 - 0.15, 0, hs - 0.02), -90, pitch=3, feet=stand_feet((x0 - 0.15, 0, hs), -90, g, lift={"L": (0.18, 0.10)}),
                      hands=relaxed_hands((x0 - 0.15, 0, hs), -90))))
    k.append((12, pose((0.82, 0, hs - 0.03), -90, pitch=6, feet=stand_feet((0.82, 0, hs), -90, g),
                       hands={"L": (post + Vector((0.12, 0.05, -0.1)), grip_post), "R": (sill + Vector((0.12, 0, 0.1)), grip_sill)})))
    k.append((17, pose((0.80, 0.02, hs - 0.06), -90, pitch=12, spine=4,
                       feet={"L": (step + Vector((0.08, 0, 0.12)), (-90, 0, "air")), "R": stand_feet((0.82, 0, hs), -90, g)["R"]},
                       hands={"L": (post, grip_post), "R": (sill, grip_sill)})))
    k.append((22, pose((0.68, 0.0, 0.0), -85, pitch=16, spine=8,
                       feet={"L": (step, (-90, 0)), "R": (Vector((0.78, 0.16, -0.62)), (-90, 35, "air"))},
                       hands={"L": (post, grip_post), "R": (sill, grip_sill)})))
    k.append((28, pose((0.55, 0.02, 0.22), -70, pitch=14, spine=6,
                       feet={"L": (step, (-90, 0)), "R": (Vector((0.28, 0.10, 0.08)), (-60, 10, "air"))},
                       hands={"L": (post, grip_post), "R": (sill, grip_sill)})))
    k.append((33, pose((0.32, 0.03, 0.17), -45, pitch=10, spine=4,
                       feet={"L": (step + Vector((0, 0, 0.04)), (-65, 10)), "R": (Vector((0.08, -0.25, -0.27 + ANKLE)), (-40, 0))},
                       hands={"L": (post, grip_post), "R": (sill + Vector((-0.08, 0, 0.04)), grip_sill)})))
    k.append((38, pose((0.12, 0.02, 0.08), -20, pitch=8, spine=3,
                       feet={"L": (Vector((0.30, -0.35, 0.02)), (-30, 0, "air")), "R": (Vector((-0.10, -0.50, -0.27 + ANKLE)), (-10, 0))},
                       hands={"L": (post, grip_post), "R": (Vector((0.22, 0.12, -0.05)), (-150, -60))})))
    k.append((43, pose((0, 0, 0.0), 0, pitch=9, spine=4, head=-6,
                       feet=d["feet"], hands={"L": (post + Vector((-0.08, 0.15, 0.0)), (-80, 0)), "R": (d["hands"]["R"][0] + Vector((0.03, 0.05, -0.06)), (-75, -8))})))
    k.append((48, d))
    return 48, k, False


def clip_enter_cab():
    """Cabine alta (caminhão, rover pressurizado): sobe 2 degraus segurando as alças, entra agachado e senta."""
    g = -(CAB["seat"] + HIP_ABOVE_SEAT)
    hs = g + REST_HIP
    x0 = CAB["side"]
    s1 = Vector((0.98, -0.12, g + 0.45 + ANKLE))       # degrau de baixo (0,45 m do chão)
    s2 = Vector((0.84, 0.12, g + 0.90 + ANKLE))        # degrau de cima (0,90 m)
    floor = -0.47 + ANKLE                              # piso da cabine (1,40 m)
    hL, hR = Vector((0.72, -0.42, -0.35)), Vector((0.72, 0.42, -0.55))   # alças verticais na porta
    grip = (-90.0, -90.0)
    d = drive(0.0)
    k = []
    k.append((0, pose((x0, 0, hs), -90, feet=stand_feet((x0, 0, hs), -90, g), hands=relaxed_hands((x0, 0, hs), -90))))
    k.append((8, pose((1.22, 0, hs - 0.02), -90, pitch=6, feet=stand_feet((1.22, 0, hs), -90, g),
                      hands={"L": (hL, grip), "R": (hR, grip)})))
    k.append((15, pose((1.16, 0, hs - 0.05), -90, pitch=10, spine=4,
                       feet={"L": (s1, (-90, 0)), "R": stand_feet((1.22, 0, hs), -90, g)["R"]},
                       hands={"L": (hL + Vector((0, 0, 0.2)), grip), "R": (hR, grip)})))
    k.append((22, pose((1.04, 0.0, s1.z - ANKLE + 0.86), -90, pitch=10, spine=4,
                       feet={"L": (s1, (-90, 0)), "R": (Vector((1.08, 0.14, s1.z + 0.15)), (-90, 25, "air"))},
                       hands={"L": (hL + Vector((0, 0, 0.2)), grip), "R": (hR + Vector((0, 0, 0.15)), grip)})))
    k.append((29, pose((0.98, 0.02, s1.z - ANKLE + 0.84), -90, pitch=12, spine=5,
                       feet={"L": (s1, (-90, 0)), "R": (s2, (-90, 0))},
                       hands={"L": (hL + Vector((0, 0, 0.45)), grip), "R": (hR + Vector((0, 0, 0.35)), grip)})))
    k.append((36, pose((0.86, 0.02, s2.z - ANKLE + 0.84), -88, pitch=22, spine=10, head=-8,
                       feet={"L": (Vector((0.95, -0.14, -0.75)), (-90, 20, "air")), "R": (s2, (-90, 0))},
                       hands={"L": (hL + Vector((0, 0, 0.55)), grip), "R": (hR + Vector((0, 0, 0.5)), grip)})))
    k.append((43, pose((0.68, 0.02, -0.10), -80, pitch=30, spine=14, head=-12,
                       feet={"L": (Vector((0.42, -0.14, floor)), (-90, 0)), "R": (s2, (-90, 10))},
                       hands={"L": (hL + Vector((0, 0, 0.6)), grip), "R": (hR + Vector((0, 0, 0.55)), grip)})))
    k.append((50, pose((0.38, 0.04, 0.08), -55, pitch=28, spine=12, head=-10,
                       feet={"L": (Vector((0.30, -0.18, floor)), (-70, 0)), "R": (Vector((0.32, 0.16, floor)), (-60, 0))},
                       hands={"L": (Vector((0.30, -0.55, 0.15)), (-60, -40)), "R": (Vector((0.35, 0.25, -0.02)), (-150, -60))})))
    k.append((56, pose((0.10, 0.03, 0.03), -15, pitch=14, spine=6,
                       feet={"L": (Vector((0.18, -0.45, floor + 0.05)), (-20, 0)), "R": (Vector((-0.12, -0.48, floor + 0.05)), (-10, 0))},
                       hands={"L": (d["hands"]["L"][0] + Vector((0.05, 0.08, -0.05)), (-75, 0)), "R": (Vector((0.15, 0.10, -0.05)), (-150, -30))})))
    k.append((62, d))
    return 62, k, False


def reverse(clip):
    n, keys, loop = clip
    return n, [(n - f, p) for f, p in reversed(keys)], loop


CLIPS = {
    "Drive_Idle": clip_drive,
    "Enter_Open": clip_enter_open,
    "Exit_Open": lambda: reverse(clip_enter_open()),
    "Enter_Cab": clip_enter_cab,
    "Exit_Cab": lambda: reverse(clip_enter_cab()),
}


# ---------------------------------------------------------------- rig de controle
class Rig:
    def __init__(self, arm):
        self.arm = arm
        self.rest = {b.name: b.matrix_local.copy() for b in arm.data.bones}
        sc = bpy.context.scene
        self.col = bpy.data.collections.new("Controles")
        sc.collection.children.link(self.col)
        hip = self.rest["Hips"].translation
        self.body = self.empty("CTRL_Body")
        self.body.location = hip
        self.body.rotation_mode = "XYZ"
        self.hips = self.child("CTRL_Hips", self.body, self.rest["Hips"])
        self.copy(self.arm.pose.bones["Hips"], "COPY_TRANSFORMS", self.hips)
        self.ctrl = {}
        self.orient = {}
        self.poles = {}
        for limb, lower, end in (("Foot", "LowerLeg", "Foot"), ("Hand", "LowerArm", "Hand")):
            for s, sg in SIDES:
                m = self.rest[f"{end}.{s}"]
                c = self.empty(f"CTRL_{limb}.{s}")
                c.location = m.translation
                c.rotation_mode = "XYZ"
                rot = self.child(f"CTRL_{limb}Rot.{s}", c, m)
                if limb == "Foot":
                    # Joelho segue o pé: o pole é recalculado a cada chave (knee_pole), perpendicular à linha
                    # quadril→tornozelo, do lado pra onde a ponta do pé aponta.
                    p = self.empty(f"POLE_{limb}.{s}")
                    self.poles[s] = p
                else:
                    p = self.empty(f"POLE_{limb}.{s}", parent=self.body)   # cotovelo pra trás e pra fora
                    p.location = (sg * 0.75, 0.9, 0.05)
                cr = self.copy(self.arm.pose.bones[f"{end}.{s}"], "COPY_ROTATION", rot)
                self.ctrl[(limb, s)] = (c, p)
                self.orient[(limb, s)] = cr
        r = self.rest
        self.leg = ((r["UpperLeg.L"].translation - r["LowerLeg.L"].translation).length
                    + (r["LowerLeg.L"].translation - r["Foot.L"].translation).length)
        # Plano de dobra no rest (normal da dobradiça): perna = joelho pra frente (−Y); braço = o cotovelo do rest.
        self.hinge_rest = {}
        for (limb, s) in self.ctrl:
            up, lo, end = LIMBS[limb]
            a, j, e = (r[f"{n}.{s}"].translation for n in (up, lo, end))
            axis = (e - a).normalized()
            bend = Vector((0, -1, 0)) if limb == "Foot" else (j - a) - axis * (j - a).dot(axis)
            self.hinge_rest[(limb, s)] = axis.cross(bend).normalized()
        bpy.context.view_layer.update()

    def empty(self, name, parent=None):
        o = bpy.data.objects.new(name, None)
        o.empty_display_size = 0.05
        self.col.objects.link(o)
        o.parent = parent
        return o

    def child(self, name, parent, world):
        bpy.context.view_layer.update()
        o = self.empty(name, parent)
        o.matrix_basis = parent.matrix_world.inverted() @ world
        return o

    @staticmethod
    def copy(pb, kind, target):
        c = pb.constraints.new(kind)
        c.target = target
        return c

    def local_twist(self, name):
        """Torção (graus) do osso em torno do próprio eixo, relativa ao rest, lida da pose avaliada (com constraints)."""
        pb = self.arm.pose.bones[name]
        par = pb.parent
        rest = self.rest[par.name].inverted() @ self.rest[name] if par else self.rest[name]
        pose = par.matrix.inverted() @ pb.matrix if par else pb.matrix
        q = (rest.inverted() @ pose).to_quaternion()
        return (math.degrees(2 * math.atan2(q.y, q.w)) + 180) % 360 - 180

    @staticmethod
    def frame(y, n):
        """Base ortonormal com Y = eixo do osso e X = normal da dobradiça (colunas x, y, z)."""
        y = y.normalized()
        x = (n - y * n.dot(y)).normalized()
        return Matrix((x, y, x.cross(y))).transposed()

    def solve_limbs(self, n):
        """IK analítico de 2 ossos com DOBRADIÇA (substitui o IK do Blender, que tratava joelho/cotovelo como junta
        esférica e, pra apontar o joelho pro pole, girava a coxa 114–135° no próprio eixo — a "perna de borracha").
        Joelho no plano quadril–tornozelo–pole; coxa e canela orientadas por (eixo do osso, normal do plano), então a
        canela só gira em torno da dobradiça e a coxa só torce o que o quadril pede. Extensão limitada a MAX_EXT."""
        sc = bpy.context.scene
        pb = self.arm.pose.bones
        r = self.rest
        for f in range(0, n + 1):
            sc.frame_set(f)
            for (limb, s), (c, pole) in self.ctrl.items():
                up, lo, end = LIMBS[limb]
                a = pb[f"{up}.{s}"].head.copy()                     # quadril/ombro (segue o pai, já avaliado)
                la = (r[f"{lo}.{s}"].translation - r[f"{up}.{s}"].translation).length
                lb = (r[f"{end}.{s}"].translation - r[f"{lo}.{s}"].translation).length
                target = c.matrix_world.translation
                pv = pole.matrix_world.translation
                d = target - a
                dist = min(max(d.length, abs(la - lb) + 1e-3), MAX_EXT * (la + lb))
                axis = d.normalized()
                x = (la * la - lb * lb + dist * dist) / (2 * dist)
                h = math.sqrt(max(la * la - x * x, 0.0))
                side = (pv - a) - axis * (pv - a).dot(axis)
                if side.length < 1e-4:
                    v = Vector((0, -1, 0))
                    side = v - axis * v.dot(axis)
                side.normalize()
                knee = a + axis * x + side * h
                ankle = a + axis * dist
                hinge = axis.cross(side).normalized()
                hr = self.hinge_rest[(limb, s)]
                for bone, y_new, y_rest in ((up, knee - a, r[f"{lo}.{s}"].translation - r[f"{up}.{s}"].translation),
                                            (lo, ankle - knee, r[f"{end}.{s}"].translation - r[f"{lo}.{s}"].translation)):
                    rot = self.frame(y_new, hinge) @ self.frame(y_rest, hr).transposed() @ r[f"{bone}.{s}"].to_3x3()
                    m = rot.to_4x4()
                    m.translation = pb[f"{bone}.{s}"].head
                    pb[f"{bone}.{s}"].matrix = m
                    bpy.context.view_layer.update()
                    pb[f"{bone}.{s}"].keyframe_insert("rotation_quaternion", frame=f)

    def qa(self, name, n):
        """Relatório: torção máxima de cada osso do membro e extensão máxima da perna (fração do comprimento)."""
        sc = bpy.context.scene
        worst = {}
        pb = self.arm.pose.bones
        for f in range(0, n + 1):
            sc.frame_set(f)
            for b in ("UpperLeg", "LowerLeg", "Foot", "UpperArm", "LowerArm"):
                for s, _ in SIDES:
                    t = abs(self.local_twist(f"{b}.{s}"))
                    if t > worst.get(b, (0.0,))[0]:
                        worst[b] = (t, f"{s}@{f}")
            for s, _ in SIDES:
                d = (pb[f"UpperLeg.{s}"].head - pb[f"Foot.{s}"].head).length
                if d / self.leg > worst.get("ext", (0.0,))[0]:
                    worst["ext"] = (d / self.leg, f"{s}@{f}")
        print(f"   QA {name}: " + "  ".join(f"{k} {v:.2f} ({w})" if k == "ext" else f"{k} {v:.0f}° ({w})"
                                            for k, (v, w) in worst.items()))
        return worst

    def knee_pole(self, s, loc, rot, ankle, yaw, pitch):
        """Pole do joelho: 0,8 m do meio da perna, na direção da ponta do pé (+ um pouco pra cima) tirada a componente
        ao longo da perna. Nunca colinear com quadril e tornozelo (o que deixava o joelho virar de lado)."""
        hip = self.hip_joint(s, loc, rot)
        axis = (Vector(ankle) - hip).normalized()
        fwd = Euler((math.radians(pitch), 0.0, math.radians(yaw)), "XYZ").to_matrix() @ Vector((0, -1, 0))
        d = fwd + Vector((0, 0, 0.3))
        d = d - axis * d.dot(axis)
        if d.length < 1e-3:
            d = Vector((0, 0, 1)) - axis * axis.z
        return (hip + Vector(ankle)) / 2 + d.normalized() * 0.8

    def hip_joint(self, s, loc, rot):
        r = self.rest
        return Vector(loc) + rot.to_matrix() @ (r[f"UpperLeg.{s}"].translation - r["Hips"].translation)

    def key(self, f, p):
        b = self.body
        brot = Euler([math.radians(a) for a in p["rot"]], "XYZ")
        loc = Vector(p["body"])
        # Perna nunca 100% esticada (o IK estala e o joelho fica instável): se o pé passar de MAX_EXT do comprimento,
        # baixa o quadril; o que sobrar (pé alto demais) puxa o alvo do pé pra dentro do alcance.
        feet = {s: Vector(p["feet"][s][0]) for s, _ in SIDES}
        for _ in range(6):
            over = max((feet[s] - self.hip_joint(s, loc, brot)).length - MAX_EXT * self.leg for s, _ in SIDES)
            if over <= 0:
                break
            loc.z -= over + 0.002
        for s, _ in SIDES:
            h = self.hip_joint(s, loc, brot)
            if (feet[s] - h).length > MAX_EXT * self.leg:
                feet[s] = h + (feet[s] - h).normalized() * MAX_EXT * self.leg
        p = dict(p, feet={s: (feet[s], p["feet"][s][1]) for s, _ in SIDES})
        b.location = loc
        b.rotation_euler = brot
        b.keyframe_insert("location", frame=f)
        b.keyframe_insert("rotation_euler", frame=f)
        for limb, data in (("Foot", p["feet"]), ("Hand", p["hands"])):
            for s, _ in SIDES:
                pos, rot = data[s]
                c, _ = self.ctrl[(limb, s)]
                c.location = pos
                if limb == "Foot":
                    yaw, pitch = rot[:2]
                    c.rotation_euler = Euler((math.radians(pitch), 0.0, math.radians(yaw)), "XYZ")
                    # Pé no ar ("air"): o tornozelo relaxa (segue a canela) em vez de ficar travado na orientação do alvo.
                    cr = self.orient[(limb, s)]
                    cr.influence = AIR_FOOT if "air" in rot[2:] else 1.0
                    cr.keyframe_insert("influence", frame=f)
                    pole = self.poles[s]
                    pole.location = self.knee_pole(s, loc, brot, pos, yaw, pitch)
                    pole.keyframe_insert("location", frame=f)
                else:
                    rx, rzz = rot
                    c.rotation_euler = Euler((math.radians(rx), 0.0, math.radians(rzz)), "XYZ")
                c.keyframe_insert("location", frame=f)
                c.keyframe_insert("rotation_euler", frame=f)
        # Coluna/cabeça: rotação em torno do eixo lateral (+X do rest = flexão pra frente), no espaço de cada osso.
        bends = [(n, p["spine"] * w) for n, w in SPINE] + [("Neck", p["head"] * 0.4), ("Head", p["head"] * 0.6)]
        for name, deg in bends:
            pb = self.arm.pose.bones[name]
            axis = self.rest[name].to_3x3().inverted() @ Vector((1, 0, 0))
            pb.rotation_mode = "QUATERNION"
            pb.rotation_quaternion = Quaternion(axis.normalized(), math.radians(deg))
            pb.keyframe_insert("rotation_quaternion", frame=f)

    def clear(self):
        for o in list(self.col.objects) + [self.arm]:
            o.animation_data_clear()
        for cr in self.orient.values():
            cr.influence = 1.0
        for pb in self.arm.pose.bones:
            pb.matrix_basis = Matrix.Identity(4)

    def bake(self, name, n, keys, loop):
        self.clear()
        for f, p in keys:
            self.key(f, p)
        for (limb, s) in self.ctrl:
            for bone in LIMBS[limb][:2]:
                self.arm.pose.bones[f"{bone}.{s}"].rotation_mode = "QUATERNION"
        self.solve_limbs(n)
        work = self.arm.animation_data.action
        sc = bpy.context.scene
        sc.frame_start, sc.frame_end = 0, n
        bpy.context.view_layer.objects.active = self.arm
        self.arm.select_set(True)
        bpy.ops.object.mode_set(mode="POSE")
        bpy.ops.nla.bake(frame_start=0, frame_end=n, step=1, only_selected=False, visual_keying=True,
                         clear_constraints=False, clear_parents=False, use_current_action=False,
                         clean_curves=False, bake_types={"POSE"})
        bpy.ops.object.mode_set(mode="OBJECT")
        act = self.arm.animation_data.action
        act.name = name
        act.use_fake_user = True
        act.use_frame_range = True
        act.frame_start, act.frame_end = 0, n
        act.use_cyclic = loop
        if work is not None and work != act:
            bpy.data.actions.remove(work)
        self.qa(name, n)
        return act

    def strip(self):
        """Tira os controles: o rig fica só com as Actions assadas."""
        for pb in self.arm.pose.bones:
            for c in list(pb.constraints):
                pb.constraints.remove(c)
            pb.matrix_basis = Matrix.Identity(4)
        for o in list(self.col.objects):
            bpy.data.objects.remove(o)
        bpy.data.collections.remove(self.col)
        for a in list(bpy.data.actions):
            if a.name not in CLIPS:
                bpy.data.actions.remove(a)


# ---------------------------------------------------------------- cenário de verificação
def mat(name, rgba, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = rgba
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = 0.8
        bsdf.inputs["Alpha"].default_value = alpha
    if alpha < 1.0:
        m.surface_render_method = "BLENDED"   # casco translúcido: dá pra ver perna/pé atravessando
    return m


def box(col, name, x0, x1, y0, y1, z0, z1, m, rot=None, pivot=None):
    me = bpy.data.meshes.new(name)
    v = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    me.from_pydata(v, [], f)
    me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    if rot is not None:
        o.matrix_world = Matrix.Translation(pivot) @ rot.to_4x4()
    return o


def cyl(col, name, a, b, r, m):
    a, b = Vector(a), Vector(b)
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=r, depth=(b - a).length, location=(a + b) / 2)
    o = bpy.context.active_object
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(b - a)
    o.data.materials.append(m)
    for c in o.users_collection:
        c.objects.unlink(o)
    col.objects.link(o)
    return o


def props(kind):
    """Veículo simplificado (cinza = casco, laranja = assento/apoios), na escala do quadril sentado na origem."""
    col = bpy.data.collections.new(f"Cena_{kind}")
    bpy.context.scene.collection.children.link(col)
    hull, seat, trim = mat("Casco", (0.55, 0.57, 0.6, 1), 0.35), mat("Assento", (0.12, 0.13, 0.15, 1)), mat("Laranja", (0.9, 0.45, 0.1, 1))
    ground = mat("Chao", (0.55, 0.33, 0.22, 1))
    if kind == "open":
        g = -(OPEN["seat"] + HIP_ABOVE_SEAT)
        box(col, "Chao", -4, 4, -5, 5, g - 0.05, g, ground)
        box(col, "Assoalho", -1.08, 0.36, -0.88, 1.97, -0.32, -0.27, hull)              # piso da banheira (z 0,9)
        box(col, "Lateral", 0.33, 0.39, -0.88, 1.97, g + 0.55, -0.29, hull)              # costado da banheira
        box(col, "Soleira", 0.30, 0.39, -0.88, 0.63, -0.29, -0.05, trim)
        box(col, "Painel", -1.02, 0.30, -1.0, -0.76, -0.27, 0.05, hull)
        box(col, "Assento", -0.24, 0.24, -0.23, 0.30, -0.27, -0.13, seat)
        box(col, "Encosto", -0.24, 0.24, -0.04, 0.08, 0.0, 0.72, seat, Matrix.Rotation(math.radians(-14), 3, "X"), Vector((0, 0.32, -0.17)))
        box(col, "Estribo", 0.36, 0.58, -0.30, 0.10, -0.66, -0.62, trim)
        cyl(col, "Coluna", (0, -0.83, -0.05), WHEEL_C, 0.025, hull)
        bpy.ops.mesh.primitive_torus_add(major_radius=WHEEL_R, minor_radius=0.018, location=WHEEL_C)
        w = bpy.context.active_object
        w.rotation_mode = "QUATERNION"
        w.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(WHEEL_AXIS)
        w.data.materials.append(seat)
        for c in w.users_collection:
            c.objects.unlink(w)
        col.objects.link(w)
        for a, b in (((0.32, -0.83, -0.07), (0.28, -0.33, 0.83)), ((0.32, 0.67, -0.07), (0.28, 0.67, 0.83)),
                     ((0.28, -0.33, 0.83), (0.28, 0.67, 0.83))):
            cyl(col, "Gaiola", a, b, 0.045, trim)
        box(col, "PainelSolar", -1.36, 0.64, -0.6, 0.95, 1.21, 1.25, hull)   # teto (z 2,38–2,42 do chão)
    else:
        g = -(CAB["seat"] + HIP_ABOVE_SEAT)
        box(col, "Chao", -4, 4, -5, 5, g - 0.05, g, ground)
        box(col, "Cabine", -1.87, 0.67, -1.5, 1.2, g + 0.55, -0.47, hull)               # piso da cabine (z 1,40)
        box(col, "Assento", -0.24, 0.24, -0.25, 0.25, -0.47, -0.13, seat)
        box(col, "Encosto", -0.24, 0.24, 0.25, 0.37, -0.13, 0.6, seat)
        box(col, "Painel", -1.2, 0.5, -1.0, -0.8, -0.47, 0.1, hull)
        box(col, "Degrau1", 0.86, 1.12, -0.35, 0.15, g + 0.41, g + 0.45, trim)
        box(col, "Degrau2", 0.72, 0.98, -0.10, 0.35, g + 0.86, g + 0.90, trim)
        box(col, "ParedeFrente", 0.62, 0.67, -1.5, -0.55, -0.47, 1.1, hull)
        box(col, "ParedeTras", 0.62, 0.67, 0.55, 1.2, -0.47, 1.1, hull)
        box(col, "Teto", -1.87, 0.67, -1.5, 1.2, 1.08, 1.13, hull)                       # teto da cabine (z 2,95)
        for y, z0, z1 in ((-0.42, -1.3, 0.45), (0.42, -1.3, 0.45)):
            cyl(col, "Alca", (0.72, y, z0), (0.72, y, z1), 0.02, trim)
    return col


def setup_render(res):
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.fps = FPS
    sc.render.film_transparent = False
    w = sc.world or bpy.data.worlds.new("W")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.42, 0.45, 0.5, 1)
        bg.inputs[1].default_value = 0.6
    if "Sol" not in bpy.data.objects:
        sun = bpy.data.objects.new("Sol", bpy.data.lights.new("Sol", "SUN"))
        sun.data.energy = 3.5
        sun.rotation_euler = (math.radians(50), 0, math.radians(35))
        sc.collection.objects.link(sun)


def camera(name, loc, target, lens=35):
    cam = bpy.data.objects.get(name)
    if cam is None:
        cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
        bpy.context.scene.collection.objects.link(cam)
    cam.location = loc
    cam.data.lens = lens
    cam.rotation_mode = "QUATERNION"
    cam.rotation_quaternion = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y")
    return cam


VIEWS = {
    # nome: (câmera, alvo) — "lado" = perfil do movimento (de frente pro veículo), "34" = três quartos.
    "open": {"lado": ((0.65, -3.0, -0.15), (0.65, 0, -0.2)), "34": ((2.6, -1.9, 0.5), (0.55, -0.1, -0.25))},
    "cab": {"lado": ((0.8, -3.6, -0.45), (0.8, 0, -0.5)), "34": ((3.2, -2.3, 0.2), (0.7, -0.1, -0.55))},
    "drive": {"lado": ((-2.4, -0.3, 0.1), (0, -0.25, 0.0)), "34": ((1.3, -1.9, 0.55), (0, -0.2, 0.05))},
}


def render_clip(arm, name, act, kind, video, frames_sheet=8, tile=(400, 400)):
    sc = bpy.context.scene
    arm.animation_data_create()
    arm.animation_data.action = act
    n = int(act.frame_end)
    sc.frame_start, sc.frame_end = 0, n
    for c in bpy.data.collections:
        if c.name.startswith("Cena_"):
            c.hide_render = c.name != f"Cena_{'open' if kind in ('open', 'drive') else 'cab'}"
    os.makedirs(RENDERS, exist_ok=True)
    tmp = os.path.join(HERE, "saida", "personagem", "tmp")
    os.makedirs(tmp, exist_ok=True)
    for view, (loc, tgt) in VIEWS[kind].items():
        sc.camera = camera(f"Cam_{view}", loc, tgt, 35)
        # folha de frames
        setup_render(tile)
        sc.render.image_settings.media_type = "IMAGE"
        sc.render.image_settings.file_format = "PNG"
        picks = [round(i * n / (frames_sheet - 1)) for i in range(frames_sheet)]
        tiles = []
        for f in picks:
            sc.frame_set(f)
            p = os.path.join(tmp, f"{name}_{view}_{f:03d}.png")
            sc.render.filepath = p
            bpy.ops.render.render(write_still=True)
            img = bpy.data.images.load(p)
            a = np.empty(tile[0] * tile[1] * 4, dtype=np.float32)
            img.pixels.foreach_get(a)
            tiles.append(a.reshape(tile[1], tile[0], 4))
            bpy.data.images.remove(img)
        cols = 4
        rows = [np.concatenate(tiles[r * cols:(r + 1) * cols], axis=1) for r in range(len(tiles) // cols)]
        sheet = np.concatenate(list(reversed(rows)), axis=0)   # pixels do Blender começam embaixo
        h, w = sheet.shape[:2]
        out = bpy.data.images.new(f"{name}_{view}", w, h)
        out.pixels.foreach_set(sheet.ravel())
        out.filepath_raw = os.path.join(RENDERS, f"{name}_{view}.jpg")
        out.file_format = "JPEG"
        out.save()
        bpy.data.images.remove(out)
        print(f"   folha {name}_{view}.jpg  frames {picks}")
        if video:
            setup_render((960, 540))
            s = sc.render.image_settings
            s.media_type = "VIDEO"
            s.file_format = "FFMPEG"
            sc.render.ffmpeg.format = "MPEG4"
            sc.render.ffmpeg.codec = "H264"
            sc.render.ffmpeg.constant_rate_factor = "HIGH"
            sc.render.filepath = os.path.join(RENDERS, f"{name}_{view}.mp4")
            bpy.ops.render.render(animation=True)
            print(f"   vídeo {name}_{view}.mp4")


# ---------------------------------------------------------------- main
def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    bpy.ops.wm.open_mainfile(filepath=SRC)
    sc = bpy.context.scene
    sc.render.fps = FPS
    arm = bpy.data.objects["AstronautRig"]
    for a in list(bpy.data.actions):
        if a.name in CLIPS:
            bpy.data.actions.remove(a)
    rig = Rig(arm)
    acts = {}
    for name, make in CLIPS.items():
        n, keys, loop = make()
        acts[name] = rig.bake(name, n, keys, loop)
        print(f"   {name}: {n} frames ({n / FPS:.2f} s)")
    rig.strip()
    arm.animation_data.action = None
    os.makedirs(os.path.dirname(OUT_BLEND), exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)

    if "--fbx" in args:
        bpy.ops.object.select_all(action="DESELECT")
        arm.select_set(True)
        bpy.context.view_layer.objects.active = arm
        bpy.ops.export_scene.fbx(
            filepath=FBX, use_selection=True, object_types={"ARMATURE"},
            apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL",
            axis_forward="-Z", axis_up="Y", bake_space_transform=False,
            add_leaf_bones=False, use_armature_deform_only=False,
            bake_anim=True, bake_anim_use_all_actions=True, bake_anim_use_nla_strips=False,
            bake_anim_use_all_bones=True, bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.0,
            path_mode="STRIP")
        print(f"   FBX: {FBX}")

    if "--render" in args or "--video" in args:
        props("open")
        props("cab")
        for name, act in acts.items():
            kind = "drive" if name == "Drive_Idle" else ("open" if name.endswith("Open") else "cab")
            render_clip(arm, name, act, kind, "--video" in args)


if __name__ == "__main__":
    main()
