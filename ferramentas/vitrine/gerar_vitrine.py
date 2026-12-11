"""Vitrine de fábrica (TESTE, não é jogo — contraria D29 de propósito): gera Data/demo.json.

As posições saem das portas de Data/buildings.json (mesma conta da simulação: World.PortPosition), não a olho:
cada peça é posta de modo que a porta dela caia exatamente na porta da peça anterior. Quem confere é o teste
Simulation.Tests/DemoTests.cs (linhas ligadas, itens chegando, energia nunca zera).

Posições em mm a partir do centro da célula do depósito (x leste, y altura, z norte); giro em graus.
Fundação no chão (y 0), topo a 650; máquinas e tubos em cima (y 650); o extrator fica no chão, no depósito.

Uso:  python ferramentas/vitrine/gerar_vitrine.py
"""
import json
import math
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
FOUND_TOP = 650
FOUND = 4000
PITCH_PAINEL = 5500   # rastreador gira (raio ~2,5 m) e liga no vizinho (alcance 3 + 3 m)

def ler(nome):
    return json.loads(re.sub(r"^\s*//.*$", "", (RAIZ / "Data" / nome).read_text(encoding="utf-8"), flags=re.M))


ENERGIA = ler("power.json")
TOMADA = {e["id"]: e for e in ENERGIA["entries"]}   # D40: tomada = entrada de power.json sem "socket": false
CABO = ENERGIA["cable"]

cat = {}
for b in ler("buildings.json"):
    cat[b.get("id") or b["type"]] = {p["name"]: (p["x"], p["y"], p["z"]) for p in b.get("ports", [])}


def gira(x, z, yaw):
    """Mesmo giro da simulação e do Unity (Quaternion.Euler(0, yaw, 0)); só múltiplos de 90° aqui."""
    c, s = {0: (1, 0), 90: (0, 1), 180: (-1, 0), 270: (0, -1)}[yaw % 360]
    return x * c + z * s, z * c - x * s


class Area:
    def __init__(self, nome, xkm, zkm):
        self.nome, self.xkm, self.zkm, self.pecas = nome, xkm, zkm, []

    def poe(self, id, x, z, yaw=0, y=FOUND_TOP, receita=None):
        e = {"id": id, "x": x, "y": y, "z": z, "yawDeg": yaw}
        if receita:
            e["recipe"] = receita
        self.pecas.append(e)
        return e

    def porta(self, e, nome):
        px, py, pz = cat[e["id"]][nome]
        dx, dz = gira(px, pz, e["yawDeg"])
        return e["x"] + dx, e["y"] + py, e["z"] + dz

    def encaixa(self, id, nome, alvo, yaw=0, receita=None):
        """Põe a peça com a porta `nome` exatamente no ponto `alvo` (x, y, z)."""
        px, py, pz = cat[id][nome]
        dx, dz = gira(px, pz, yaw)
        return self.poe(id, alvo[0] - dx, alvo[2] - dz, yaw, alvo[1] - py, receita)

    def tubos(self, de, n, yaw=0, oeste=True):
        """n tubos retos em fila a partir do ponto `de` (para oeste; oeste=False: para leste); devolve a ponta livre."""
        for _ in range(n):
            t = self.encaixa("Conveyor", "Socket_A" if oeste else "Socket_B", de, yaw)
            de = self.porta(t, "Socket_B" if oeste else "Socket_A")
        return de

    def fundacoes(self, xs, zs, pula=()):
        for x in xs:
            for z in zs:
                if (x, z) not in pula:
                    self.poe("foundation_4x4", x, z, y=0)

    def energia(self, z_bateria, baterias, colunas, linhas, x0):
        """Baterias numa fila entre as fundações e o campo de rastreadores (ao sul), alinhadas às colunas."""
        for i in range(baterias):
            self.poe("battery", x0 - i * PITCH_PAINEL, z_bateria, y=0)
        for c in range(colunas):
            for l in range(linhas):
                self.poe("solar_tracker", x0 - c * PITCH_PAINEL, z_bateria - 4000 - l * PITCH_PAINEL, y=0)

    def cabos(self):
        """Cabos de energia (D40; D42 definitivo: fundações não conduzem): TODA peça com tomada da área entra numa
        árvore só (Prim, a partir da 1ª peça com tomada), sempre pelo cabo mais curto até uma peça já ligada,
        respeitando alcance e cabos por tomada (mesma conta da simulação: centro a centro, World.CableError).
        Se nenhuma peça ligada alcança as soltas (alcance ou tomadas cheias), põe um poste no meio do par mais perto."""
        pecas = self.pecas

        def dist(a, b):
            return math.ceil(math.dist((a["x"], a["y"], a["z"]), (b["x"], b["y"], b["z"])))

        def alcance(a, b):
            return max(TOMADA[a["id"]].get("cableM", 0), TOMADA[b["id"]].get("cableM", 0), CABO["maxM"]) * 1000

        def vagas(i):
            return TOMADA[pecas[i]["id"]].get("maxCables") or CABO["maxPerSocket"]

        com_tomada = [i for i, e in enumerate(pecas) if TOMADA.get(e["id"], {}).get("socket", True) and e["id"] in TOMADA]
        ligados, soltos = {com_tomada[0]}, com_tomada[1:]
        usados, cabos = {}, []
        while soltos:
            pares = [(dist(pecas[u], pecas[v]), u, v) for u in soltos for v in ligados
                     if usados.get(v, 0) < vagas(v) and dist(pecas[u], pecas[v]) <= alcance(pecas[u], pecas[v])]
            if not pares:   # poste no meio do par mais perto (no chão), entra como peça ligada
                _, u, v = min((dist(pecas[u], pecas[v]), u, v) for u in soltos for v in ligados if usados.get(v, 0) < vagas(v))
                self.poe("power_pole", (pecas[u]["x"] + pecas[v]["x"]) // 2, (pecas[u]["z"] + pecas[v]["z"]) // 2, y=0)
                soltos.append(len(pecas) - 1)
                continue
            _, u, v = min(pares)
            cabos.append([v, u])
            usados[u], usados[v] = usados.get(u, 0) + 1, usados.get(v, 0) + 1
            soltos.remove(u)
            ligados.add(u)
        return cabos

    def json(self):
        return {"name": self.nome, "xKm": self.xkm, "zKm": self.zkm, "structures": self.pecas, "cables": self.cabos()}


def linha_ferro():
    """Extrator → tubo → conector (divide) → 2 fornos → conector (junta e divide) → tubo → Montadora (placas) → tubo → depósito;
    a outra saída da junta leva lingotes a um depósito entre os fornos.
    Tudo corre para oeste (−x). As duas fileiras de fornos ficam simétricas ao norte e ao sul do eixo."""
    a = Area("Vitrine: linha do ferro", 14.5, 13.62)
    mina = a.poe("Miner", 0, 0, y=0)
    p = a.tubos(a.porta(mina, "Out_1"), 1)
    div = a.encaixa("tube_connector", "Socket_A", p)
    saidas = []
    for lado, curva, sock_curva, sock_livre in ((1, 90, "Socket_A", "Socket_B"), (-1, 180, "Socket_B", "Socket_A")):
        q = a.porta(div, "Socket_C" if lado > 0 else "Socket_D")
        t = a.encaixa("Conveyor", "Socket_A" if lado > 0 else "Socket_B", q, 90)   # giro 90: A ao sul, B ao norte
        q = a.porta(t, "Socket_B" if lado > 0 else "Socket_A")
        c = a.encaixa("tube_curve", sock_curva, q, curva)          # vira para oeste
        q = a.tubos(a.porta(c, sock_livre), 1)
        forno = a.encaixa("Smelter", "In_1", q)
        saidas.append(a.tubos(a.porta(forno, "Out_1"), 1))
    # junta: as curvas descem/sobem até o conector (norte: curva giro 0; sul: giro 270)
    xn, _, zn = saidas[0]
    xm = xn - 1450                                                  # conector no eixo, abaixo das curvas
    juncao = a.poe("tube_connector", xm, 0, 0)
    for lado, ponta, curva, sock_ponta, sock_vert in ((1, saidas[0], 0, "Socket_A", "Socket_B"),
                                                      (-1, saidas[1], 270, "Socket_B", "Socket_A")):
        c = a.encaixa("tube_curve", sock_ponta, ponta, curva)
        q = a.porta(c, sock_vert)
        t = a.encaixa("Conveyor", "Socket_B" if lado > 0 else "Socket_A", q, 90)
        fim = a.porta(t, "Socket_A" if lado > 0 else "Socket_B")
        alvo = a.porta(juncao, "Socket_C" if lado > 0 else "Socket_D")
        assert fim == alvo, (fim, alvo)
    # o conector da junta também divide: metade dos lingotes volta para leste até uma caixa entre os fornos
    q = a.tubos(a.porta(juncao, "Socket_A"), 1, oeste=False)
    a.encaixa("Storage", "In_1", q, 180)
    q = a.tubos(a.porta(juncao, "Socket_B"), 1)
    mont = a.encaixa("assembler", "In_1", q, receita="assemble_plate")   # In_2 fica livre de propósito
    q = a.tubos(a.porta(mont, "Out_1"), 1)
    a.encaixa("Storage", "In_1", q)
    oeste = min(e["x"] for e in a.pecas) - 2000
    xs = list(range(-FOUND, oeste - 1, -FOUND))
    a.fundacoes(xs, (-8000, -4000, 0, 4000, 8000))
    a.energia(-11500, 4, 8, 5, -4000)
    return a


def linha_basalto():
    """Extrator → tubo → forno (concreto) → tubo → depósito; ao norte, as máquinas de fluido lado a lado
    (extrator de umidade, MOXIE, reator de metano) — sem cano ainda, a produção fica no estoque interno."""
    a = Area("Vitrine: linha do basalto e fluidos", 14.02, 13.62)
    mina = a.poe("Miner", 0, 0, y=0)
    p = a.tubos(a.porta(mina, "Out_1"), 1)
    forno = a.encaixa("Smelter", "In_1", p, receita="make_concrete")
    p = a.tubos(a.porta(forno, "Out_1"), 1)
    a.encaixa("Storage", "In_1", p)
    a.poe("moisture_extractor", -4000, 8000)
    a.poe("moisture_extractor_dome", -4000, 4000)   # v2 (domo) na fundação ao sul do v1, para comparar (D40)
    a.poe("moxie", -10000, 8000)
    a.poe("sabatier", -17000, 8000)
    a.fundacoes(range(-FOUND, -20001, -FOUND), (-4000, 0, 4000, 8000))
    a.energia(-7500, 5, 9, 5, -4000)
    return a


CABECALHO = """// TESTE — vitrine de fábrica perto da base (NÃO é o começo do jogo: contraria D29 de propósito, ver DECISOES).
// Gerado por ferramentas/vitrine/gerar_vitrine.py (não editar à mão: as posições vêm das portas de buildings.json).
// Para desligar: "enabled": false. Carregado ao criar o mundo novo, junto com start.json (SimulationHost).
// areas: xKm/zKm = depósito (km de referência, Data/nodes.json); a área fica centrada na célula dele.
// structures: id do catálogo, x/y/z em mm a partir do centro da célula (x leste, y altura, z norte), giro em graus,
//   recipe = receita escolhida depois de montar.
// cables: cabos de energia (D40), pares de índices em structures. Fundações não conduzem (D42): toda máquina,
//   painel e bateria está ligada por cabo numa rede só por área (postes onde o alcance não chega).
"""


def main():
    demo = {"enabled": True, "areas": [linha_ferro().json(), linha_basalto().json()]}
    texto = CABECALHO + json.dumps(demo, ensure_ascii=False, indent=2) + "\n"
    # uma peça por linha (o arquivo fica legível)
    texto = re.sub(r"\{\s+(\"id\"[^{}]*?)\s+\}", lambda m: "{ " + re.sub(r"\s*\n\s*", " ", m.group(1)) + " }", texto)
    texto = re.sub(r"\[\s+(\d+),\s+(\d+)\s+\]", r"[\1, \2]", texto)
    (RAIZ / "Data/demo.json").write_text(texto, encoding="utf-8")
    for ar in demo["areas"]:
        print(ar["name"], len(ar["structures"]), "peças,", len(ar["cables"]), "cabos")


if __name__ == "__main__":
    main()
