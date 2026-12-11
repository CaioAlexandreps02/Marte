"""Mapa do tablet (aba Mapa, D18) e depositos provisorios de recursos.

Le a grade de alturas gerada por exportar_heightmap.py (cache/grade_28x25.npy) e:
  1. grava uma imagem de relevo sombreado do mapa inteiro (norte em cima) em cache/MapaRelevo.png (conferência);
     a imagem cobre o mapa todo: pixel (0,0) = canto noroeste, largura = tiles_x km, altura = tiles_z km;
  2. com --depositos, sorteia depositos provisorios (ferro e solo marciano, semente fixa) dentro da area jogavel e grava
     Data/nodes.json (km no sistema de REFERENCIA), mantendo os nos feitos a mao perto da base no comeco da lista.

Uso:  python mapa_tablet.py [--depositos]
"""
import argparse
import json
import math
from pathlib import Path

import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.path import Path as Poligono
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent.parent
PASSO = 14                      # 1 a cada 14 amostras (~13,7 m por pixel): 28 km -> 2048 px
SAIDA_IMAGEM = AQUI / "cache" / "MapaRelevo.png"   # o PAD usa Unity/Assets/UI/Tablet/Images/mapa.png (D20)
NODES_JSON = RAIZ / "Data" / "nodes.json"

# Depositos provisorios (ate a sessao de recursos, D13): quantidades, teor e regras de lugar.
SEMENTE = 2026
QUANTIDADE = {"iron_ore": 45, "martian_soil": 35}
TEOR = (["Low", "Medium", "High"], [0.45, 0.35, 0.20])
ESPACAMENTO_MIN_M = 450         # entre depositos
LONGE_DA_BASE_M = 1800          # os da base sao feitos a mao (setor ja varrido)
DECLIVE_MAX_GRAUS = 18          # no terreno do jogo (com exagero vertical)
ACIMA_DO_ENTORNO_MAX_M = 40     # exclui topo de mesas (inacessivel)
NOS_DA_BASE = [                 # feitos a mao, sempre no comeco da lista
    {"item": "iron_ore", "grade": "Medium", "xKm": 14.62, "zKm": 13.82},
    {"item": "basalt", "grade": "High", "xKm": 13.98, "zKm": 13.30},
    {"item": "iron_ore", "grade": "Low", "xKm": 15.30, "zKm": 13.30},
    {"item": "iron_ore", "grade": "High", "xKm": 16.50, "zKm": 14.20},
    {"item": "iron_ore", "grade": "Medium", "xKm": 14.50, "zKm": 13.62},   # Caio 11/12: ferro pertinho da base (~280 m)
    {"item": "basalt", "grade": "Medium", "xKm": 14.02, "zKm": 13.62},     # Caio 11/12: basalto perto da base (~260 m)
    # D40: cobre pequeno perto da base (cabo de energia), 150–400 m do pad (14,25; 13,50), fora da vitrine (demo.json)
    {"item": "copper_ore", "grade": "Medium", "xKm": 14.40, "zKm": 13.40},  # ~180 m a sudeste
    {"item": "copper_ore", "grade": "Low", "xKm": 14.10, "zKm": 13.30},     # ~250 m a sudoeste
    {"item": "copper_ore", "grade": "Medium", "xKm": 14.30, "zKm": 13.85},  # ~350 m ao norte
]


def carregar_grade(meta):
    """Grade reduzida (linha 0 = SUL), em cache para nao reler os 3 GB toda vez."""
    tx, tz = meta["grade"]["tiles_x"], meta["grade"]["tiles_z"]
    cache = AQUI / "cache" / f"grade_{tx}x{tz}_passo{PASSO}.npy"
    fonte = AQUI / "cache" / f"grade_{tx}x{tz}.npy"
    if cache.exists() and cache.stat().st_mtime > fonte.stat().st_mtime:
        return np.load(cache)
    z = np.array(np.load(fonte, mmap_mode="r")[::PASSO, ::PASSO], dtype=np.float32)
    np.save(cache, z)
    return z


def relevo(z, d, nivel_agua):
    gy, gx = np.gradient(gaussian_filter(z, 0.8), d)
    declive = np.arctan(np.hypot(gx, gy) * 2.0)             # exagero vertical do jogo
    aspecto = np.arctan2(-gx, gy)
    az, alt = np.radians(360 - 315 + 90), np.radians(40)
    sombra = np.clip(np.sin(alt) * np.cos(declive) + np.cos(alt) * np.sin(declive) * np.cos(az - aspecto), 0, 1)
    marte = LinearSegmentedColormap.from_list("marte", ["#4A2A1A", "#653A22", "#7A492D", "#8F5B39", "#B98657", "#C9A67D", "#E3C49A"])
    seco = z > nivel_agua
    lo, hi = np.percentile(z[seco], [2, 99.5])
    cor = marte(np.clip((z - lo) / (hi - lo), 0, 1))[..., :3]
    cor = cor * (0.45 + 0.75 * sombra[..., None])
    agua = np.array([0.11, 0.30, 0.38])                     # D12 agua escura #1D6A86 apagada pela poeira
    prof = np.clip((nivel_agua - z) / 60.0, 0, 1)[..., None]
    cor = np.where(seco[..., None], cor, agua * (1.0 - 0.35 * prof) + 0.08 * sombra[..., None])
    return np.clip(cor, 0, 1), declive


def gerar_depositos(z, d, declive, meta, cfg):
    desloc_x = meta["referencia"]["desloc_x_m"]
    desloc_z = meta["referencia"]["desloc_z_m"]
    nivel = meta["agua"]["nivel_m"]
    poligono = Poligono([(x * 1000 + desloc_x, zz * 1000 + desloc_z) for x, zz in cfg["area_jogavel_km"]["poligono"]])
    entorno = gaussian_filter(z, 3000 / d / 3)
    base = np.array([cfg["inicio_km"][0] * 1000 + desloc_x, cfg["inicio_km"][1] * 1000 + desloc_z])
    rng = np.random.default_rng(SEMENTE)
    ocupados = [np.array([n["xKm"] * 1000 + desloc_x, n["zKm"] * 1000 + desloc_z]) for n in NOS_DA_BASE]
    nos = [dict(n) for n in NOS_DA_BASE]
    Lx, Lz = z.shape[1] * d, z.shape[0] * d
    for item, qtd in QUANTIDADE.items():
        feitos, tentativas = 0, 0
        while feitos < qtd and tentativas < 200000:
            tentativas += 1
            p = rng.uniform([0, 0], [Lx, Lz])
            if not poligono.contains_point(p) or np.linalg.norm(p - base) < LONGE_DA_BASE_M:
                continue
            i, j = int(p[1] / d), int(p[0] / d)
            if z[i, j] < nivel + 2 or math.degrees(declive[i, j]) > DECLIVE_MAX_GRAUS:
                continue
            if z[i, j] - entorno[i, j] > ACIMA_DO_ENTORNO_MAX_M:
                continue
            if any(np.linalg.norm(p - q) < ESPACAMENTO_MIN_M for q in ocupados):
                continue
            ocupados.append(p)
            teor = rng.choice(TEOR[0], p=TEOR[1])
            nos.append({"item": item, "grade": str(teor),
                        "xKm": round((p[0] - desloc_x) / 1000, 3), "zKm": round((p[1] - desloc_z) / 1000, 3)})
            feitos += 1
        print(f"{item}: {feitos} depositos ({tentativas} tentativas)")
    return nos


def gravar_nodes(nos):
    linhas = ["// PROVISÓRIO — nós de recurso (D17: infinitos, com teor). Posição em km no sistema de REFERÊNCIA do mapa",
              "// (o mesmo de ferramentas/terreno/marcos.json e edicoes.json: x leste, z norte).",
              "// Os 9 primeiros são feitos à mão perto da base (setor já varrido, D18); o resto é GERADO por",
              "// ferramentas/terreno/mapa_tablet.py --depositos (semente fixa) até a sessão de recursos. Não editar à mão.",
              "["]
    for k, n in enumerate(nos):
        virgula = "," if k < len(nos) - 1 else ""
        linhas.append(f'  {{ "item": "{n["item"]}", "grade": "{n["grade"]}", "xKm": {n["xKm"]}, "zKm": {n["zKm"]} }}{virgula}')
    linhas.append("]")
    NODES_JSON.write_text("\n".join(linhas) + "\n", encoding="utf-8")
    print(f"{len(nos)} nos -> {NODES_JSON}")


def preview(cor, d, nos, meta, cfg):
    """Imagem de conferencia (fora do jogo): area jogavel, setores de 2 km e depositos."""
    img = Image.fromarray((cor[::-1] * 255).astype(np.uint8))
    dr = ImageDraw.Draw(img)
    H = img.height
    desloc_x, desloc_z = meta["referencia"]["desloc_x_m"], meta["referencia"]["desloc_z_m"]
    Lx, Lz = meta["grade"]["tamanho_x_m"], meta["grade"]["tamanho_z_m"]
    px = lambda x, zz: (x / d, H - zz / d)
    for k in range(-7, 8):                                  # setores de 2 km a partir do centro do mapa
        x = Lx / 2 + k * 2000
        dr.line([px(x, 0), px(x, Lz)], fill=(64, 217, 255), width=1)
        zz = Lz / 2 + k * 2000
        dr.line([px(0, zz), px(Lx, zz)], fill=(64, 217, 255), width=1)
    pts = [px(x * 1000 + desloc_x, zz * 1000 + desloc_z) for x, zz in cfg["area_jogavel_km"]["poligono"]]
    dr.line(pts + [pts[0]], fill=(255, 255, 255), width=2)
    for n in nos:
        x, y = px(n["xKm"] * 1000 + desloc_x, n["zKm"] * 1000 + desloc_z)
        c = (230, 110, 60) if n["item"] == "iron_ore" else (240, 225, 180)
        dr.ellipse([x - 5, y - 5, x + 5, y + 5], fill=c, outline=(0, 0, 0))
    saida = AQUI / "cache" / "mapa_tablet_preview.png"
    img.save(saida)
    print(f"preview -> {saida}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--depositos", action="store_true", help="regera Data/nodes.json (depositos provisorios)")
    a = ap.parse_args()
    meta = json.loads((AQUI / "saida" / "metadata.json").read_text(encoding="utf-8"))
    cfg = json.loads((AQUI / "mapa.json").read_text(encoding="utf-8"))
    z = carregar_grade(meta)
    d = meta["grade"]["espacamento_m"] * PASSO
    cor, declive = relevo(z, d, meta["agua"]["nivel_m"])
    # Recorta para a largura/altura exatas do mapa em pixels inteiros (sem a amostra de borda extra).
    w, h = int(meta["grade"]["tamanho_x_m"] / d), int(meta["grade"]["tamanho_z_m"] / d)
    SAIDA_IMAGEM.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray((cor[:h, :w][::-1] * 255).astype(np.uint8)).save(SAIDA_IMAGEM)
    print(f"mapa {w}x{h} px ({d:.1f} m/px) -> {SAIDA_IMAGEM}")
    if a.depositos:
        nos = gerar_depositos(z, d, declive, meta, cfg)
        gravar_nodes(nos)
    else:
        nos = json.loads("\n".join(l for l in NODES_JSON.read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("//")))
    preview(cor, d, nos, meta, cfg)


if __name__ == "__main__":
    main()
