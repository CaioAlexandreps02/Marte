"""Balanceamento (D26): lê Data/*.json e calcula, para cada construção do catálogo, o custo bruto total e quanto
tempo leva para juntar à mão e com extratores. Compara com as metas de tempo de design/balanceamento.md.

Uso:  python ferramentas/balanceamento/calcular.py [--teor Low|Medium|High]
Saída: tabela no terminal + design/balanceamento-relatorio.md
Hipóteses (simples de propósito):
- à mão: coleta cada bruto no teor escolhido enquanto o forno da base trabalha; depois o Fabricador (um de cada);
  não conta caminhada;
- automático (N): N extratores por bruto, cada um com o forno que precisar; o Fabricador continua sendo um só.
- itens da Terra (sem receita) não contam tempo: vêm na caixa da base ou nos foguetes.
"""
import json, math, re, sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "Data"
TPS = 20  # ticks por segundo da simulação


def load(name):
    text = (DATA / name).read_text(encoding="utf-8")
    return json.loads(re.sub(r"^\s*//.*$", "", text, flags=re.M))


items = {i["id"]: i for i in load("items.json")}
smelt = load("recipes.json")
fab = load("fabricator.json")
buildings = load("buildings.json")
hand = load("collection.json")["handTicksPerItem"]
miner = next(b for b in buildings if b.get("type") == "Miner")["ticksByGrade"]
start = load("start.json")
nodes = load("nodes.json")
mapa = json.loads((ROOT / "ferramentas/terreno/mapa.json").read_text(encoding="utf-8"))

recipe_for = {}  # item -> (máquina, entrada, qtd de entrada por unidade, segundos por unidade)
for r in smelt:
    recipe_for.setdefault(r["output"], ("forno", r["input"], r["inputCount"] / r["outputCount"],
                                        r["ticks"] / TPS / r["outputCount"]))
for r in fab:
    n = r["maxPerBatch"]  # lote cheio = o jeito eficiente
    recipe_for.setdefault(r["output"], ("fabricador", r["input"], r["inputCount"],
                                        (r["baseTicks"] + r["ticksPerPiece"] * n) / TPS / n))
raw_items = {n["item"] for n in nodes}


def expand(item, qty=1.0, raw=None, work=None):
    """Custo bruto (Counter) e segundos de máquina por tipo (Counter) para qty unidades de item."""
    raw = Counter() if raw is None else raw
    work = Counter() if work is None else work
    if item in recipe_for:
        machine, inp, per, secs = recipe_for[item]
        work[machine] += secs * qty
        expand(inp, per * qty, raw, work)
    else:
        raw[item] += qty
    return raw, work


def per_min(ticks):
    return 60 * TPS / ticks


def mmss(s):
    return f"{int(s // 60)}:{int(round(s % 60)):02d}" if s < 3600 else f"{s / 3600:.1f} h"


# autoteste: se a expansão quebrar, para aqui
assert expand("iron_plate")[0] == Counter({"iron_ore": 2}), expand("iron_plate")
assert expand("concrete")[0] == Counter({"basalt": 2})


def report(grade):
    out = [f"# Relatório de balanceamento (teor {grade})", "",
           "Gerado por `ferramentas/balanceamento/calcular.py` a partir de `Data/`. Não editar à mão.", "",
           f"- Mão: {per_min(hand[grade]):.0f}/min · Extrator: {per_min(miner[grade]):.0f}/min "
           f"(teor {grade}) · Terra = sem tempo (caixa/foguete).", ""]

    # 1) brutos por construção
    out += ["## Construções", "",
            "| Construção | Custo | Bruto total | Terra | À mão | 1 extrator | 2 | 4 |",
            "|---|---|---|---|---|---|---|---|"]
    rows = []
    for b in buildings:
        cost = b.get("cost")
        if not cost:
            continue
        raw, work = Counter(), Counter()
        for it, q in cost.items():
            expand(it, q, raw, work)
        earth = {k: v for k, v in raw.items() if k not in raw_items}
        mars = {k: v for k, v in raw.items() if k in raw_items}
        collect = sum(v * hand[grade] / TPS for v in mars.values())
        t_hand = max(collect, work['forno']) + work['fabricador']  # coleta enquanto o forno trabalha
        t_auto = [max([v / (n * per_min(miner[grade]) / 60) for v in mars.values()] or [0]) + work["fabricador"]
                  for n in (1, 2, 4)]
        name = b.get("name", b.get("id"))
        fmt = lambda d: ", ".join(f"{math.ceil(v)} {items.get(k, {}).get('name', k)}" for k, v in d.items()) or "—"
        rows.append((t_hand, name))
        out.append(f"| {name} | {fmt(cost)} | {fmt(mars)} | {fmt(earth)} | {mmss(t_hand)} | "
                   + " | ".join(mmss(t) for t in t_auto) + " |")

    # 2) o que a caixa da base já paga
    box = Counter({e["item"]: e["count"] for e in start["baseBox"]})
    out += ["", "## Caixa da base (carga do pouso)", "",
            ", ".join(f"{v} {items[k]['name']}" for k, v in box.items()), "",
            "| Construção | Dá para fazer só com a caixa? | Quantas |", "|---|---|---|"]
    for b in buildings:
        cost = b.get("cost")
        if cost:
            k = min(box.get(i, 0) // q for i, q in cost.items())
            out.append(f"| {b.get('name', b.get('id'))} | {'sim' if k else 'não'} | {k} |")

    # 3) depósitos mais perto do início
    sx, sz = mapa["inicio_km"][:2]
    out += ["", "## Depósito mais perto do início (pad)", "", "| Material | Teor | Distância |", "|---|---|---|"]
    best = {}
    for n in nodes:
        d = math.hypot(n["xKm"] - sx, n["zKm"] - sz)
        key = (n["item"], n["grade"])
        best[key] = min(best.get(key, 99), d)
    for (it, g), d in sorted(best.items()):
        out.append(f"| {items[it]['name']} | {g} | {d * 1000:.0f} m |")
    cnt = Counter(n["item"] for n in nodes)
    out += ["", "Depósitos no mapa: " + ", ".join(f"{items[k]['name']} {v}" for k, v in cnt.items()), ""]

    # 4) metas (design/balanceamento.md)
    first = next((t for t, n in rows if n == "Extrator"), None)
    out += ["## Metas", "",
            f"- 1º extrator em ~10 min à mão: **{mmss(first) if first else '—'}** "
            + ("" if not first else "✅" if 300 <= first <= 900 else "⚠️ rápido demais" if first < 300 else "⚠️ lento demais"),
            "- Construção comum = 2–5 min de produção da fase; marco = 15–30 min (conferir a coluna '1 extrator').", ""]
    return "\n".join(out)


if __name__ == "__main__":
    grade = sys.argv[sys.argv.index("--teor") + 1] if "--teor" in sys.argv else "Medium"
    text = report(grade)
    (ROOT / "design/balanceamento-relatorio.md").write_text(text, encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print(text)
