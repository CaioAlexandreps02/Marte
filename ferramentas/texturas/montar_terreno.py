"""Camadas do terreno (shader Marte/Terrain), a partir de fotos CC0 do ambientCG.

Da foto só vem a FORMA; a cor é a paleta de Marte do D12, aplicada no shader. Cada camada vira um único PNG RGBA
linear (1024, repete sem emenda):  R = brilho (variação de tom, média 0,5)  G,B = normal X,Y (OpenGL)  A = altura
(para a mistura entre camadas seguir o relevo: areia entra primeiro nas frestas da rocha).

Pacotes (ambientCG, CC0, 1K-JPG; extrair *_Color, *_NormalGL, *_Displacement numa pasta):
    Ground088 → terrain_sand    regolito fino
    Ground111 → terrain_gravel  chão com cascalho
    Rock061   → terrain_rock    rocha em camadas (canyon, mesas)

    python ferramentas/texturas/montar_terreno.py <pasta com os JPG extraídos>
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

N = 1024
SAIDA = Path(__file__).resolve().parents[2] / "Unity/Assets/Art/Shared/Terrain"
CAMADAS = {"sand": "Ground088", "gravel": "Ground111", "rock": "Rock061"}


def ler(pasta, ident, mapa, rgb=False):
    im = Image.open(pasta / f"{ident}_1K-JPG_{mapa}.jpg").convert("RGB" if rgb else "L")
    if im.size != (N, N):
        im = im.resize((N, N), Image.LANCZOS)
    return np.asarray(im, dtype=np.float64) / 255.0


def normalizar(a, p_lo=1.0, p_hi=99.0):
    lo, hi = np.percentile(a, [p_lo, p_hi])
    return np.clip((a - lo) / max(hi - lo, 1e-6), 0.0, 1.0)


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    pasta = Path(sys.argv[1])
    SAIDA.mkdir(parents=True, exist_ok=True)
    for nome, ident in CAMADAS.items():
        lum = ler(pasta, ident, "Color", rgb=True) @ [0.2126, 0.7152, 0.0722]
        n = normalizar(lum)
        brilho = np.clip(0.5 + (n - n.mean()) * 0.9, 0, 1)   # média 0,5: o shader multiplica a cor por 2·R
        nrm = ler(pasta, ident, "NormalGL", rgb=True)
        altura = normalizar(ler(pasta, ident, "Displacement"))
        rgba = np.dstack([brilho, nrm[..., 0], nrm[..., 1], altura])
        Image.fromarray((rgba * 255 + 0.5).astype(np.uint8), "RGBA").save(SAIDA / f"terrain_{nome}.png")
        assert abs(brilho.mean() - 0.5) < 0.15, f"{nome}: brilho fora do centro ({brilho.mean():.2f})"
    print(f"ok: {SAIDA}")


if __name__ == "__main__":
    main()
