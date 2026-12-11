"""Texturas dos materiais-base do shader Marte/Kit, a partir de fotos CC0 do ambientCG + chapas com rebites geradas.

Das fotos só se aproveita a FORMA (relevo, rugosidade, onde a tinta saiu, escorrido de ferrugem): a cor de cada peça
continua a do Blender, aplicada pelo shader. Pacotes usados (ambientCG, CC0, 1K-JPG) — baixar e extrair numa pasta:
    PaintedMetal004  PaintedMetal012  Metal038  Metal054A  Metal041B  Rubber004
(cada zip traz <id>_1K-JPG_Color/Metalness/Roughness/NormalGL.jpg; só esses quatro são lidos).

Saída em Unity/Assets/Art/Shared/Kit/Textures/:
  kit_<base>_detail.png  RGBA linear: R variação (cor+rugosidade), G campo de lascas (cresce a partir das quinas),
                         B desgaste solto (lascas e riscos da foto, em intensidades variadas), A escorrido de ferrugem
  kit_<base>_normal.png  normal map (OpenGL, +Y para cima, como o Unity)
  kit_plates_mask.png    chapas 1,0 × 0,5 m com emendas e rebites a cada 12,5 cm: R oclusão, G cabeça do rebite, B emenda
  kit_plates_normal.png  relevo das emendas e rebites
<base> = paint, coated, metal, rubber (o "rough" continua no kit_detail de gerar_detalhe.py).

    python ferramentas/texturas/montar_texturas.py <pasta com os JPG extraídos>
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

N = 1024
SAIDA = Path(__file__).resolve().parents[2] / "Unity/Assets/Art/Shared/Kit/Textures"
rng = np.random.default_rng(20261211)


def ler(pasta, ident, mapa, rgb=False):
    im = Image.open(pasta / f"{ident}_1K-JPG_{mapa}.jpg").convert("RGB" if rgb else "L")
    if im.size != (N, N):
        im = im.resize((N, N), Image.LANCZOS)
    return np.asarray(im, dtype=np.float64) / 255.0


def normalizar(a, p_lo=1.0, p_hi=99.0):
    lo, hi = np.percentile(a, [p_lo, p_hi])
    return np.clip((a - lo) / max(hi - lo, 1e-6), 0.0, 1.0)


def borrar(a, raio):
    """Desfoque que repete sem emenda (borda dá a volta)."""
    f2 = np.fft.fftfreq(N)[:, None] ** 2 + np.fft.fftfreq(N)[None, :] ** 2
    return np.real(np.fft.ifft2(np.fft.fft2(a) * np.exp(-2 * np.pi ** 2 * raio ** 2 * f2)))


def ruido_baixo():
    """Manchas grandes periódicas (0..1) para variar a intensidade do desgaste."""
    f = np.hypot(np.fft.fftfreq(N)[:, None] * N, np.fft.fftfreq(N)[None, :] * N)
    banda = ((f >= 1) & (f <= 8)) / np.maximum(f, 1.0)
    return normalizar(np.real(np.fft.ifft2(np.fft.fft2(rng.standard_normal((N, N))) * banda)))


def variacao(pasta, ident):
    lum = ler(pasta, ident, "Color", rgb=True) @ [0.2126, 0.7152, 0.0722]
    return normalizar(0.5 * normalizar(lum) + 0.5 * (1.0 - normalizar(ler(pasta, ident, "Roughness"))))


def riscos_da_rugosidade(pasta, ident):
    r = ler(pasta, ident, "Roughness")
    return normalizar(np.abs(r - borrar(r, 6)), 90, 99.8)   # só o que destoa do entorno: riscos finos


def campo_lascas(solto):
    return np.clip(borrar(solto, 10) * 2.5 + solto * 0.5, 0, 1)


def normal(pasta, *idents):
    soma = sum(ler(pasta, i, "NormalGL", rgb=True) * 2 - 1 for i in idents)
    soma[..., 2] = np.maximum(soma[..., 2], 1e-3)
    soma /= np.linalg.norm(soma, axis=2, keepdims=True)
    return soma * 0.5 + 0.5


def salvar_rgba(nome, canais):
    Image.fromarray((np.dstack(canais) * 255 + 0.5).astype(np.uint8), "RGBA").save(SAIDA / nome)


def salvar_rgb(nome, rgb):
    Image.fromarray((rgb * 255 + 0.5).astype(np.uint8), "RGB").save(SAIDA / nome)


def chapas():
    """Chapas de 1,0 × 0,5 m (fileiras desencontradas), emenda de 4 mm, rebites de 12 mm a cada 12 cm, 3 cm da emenda (lidos de longe, como nos conceitos)."""
    y, x = np.mgrid[0:N, 0:N] / N                    # metros dentro do tile de 1 m
    fileira = (y >= 0.5).astype(float)
    xs = (x + 0.5 * fileira) % 1.0                    # fileira de cima deslocada meia chapa
    ys = y % 0.5
    d_h = np.minimum(ys, 0.5 - ys)                    # distância à emenda horizontal
    d_v = np.minimum(xs, 1.0 - xs)                    # distância à emenda vertical
    d_emenda = np.minimum(d_h, d_v)
    sulco = np.clip(1.0 - d_emenda / 0.002, 0, 1)     # 4 mm de largura
    sombra_emenda = np.exp(-d_emenda / 0.006)

    rebite = np.zeros((N, N))
    r = 0.006                                         # raio 6 mm (12 mm de cabeça)
    for off in (0.03, -0.03):
        # ao longo das emendas horizontais (dos dois lados), a cada 10 cm
        cy = np.round((ys - off) / 0.5) * 0.5 + off
        cx = np.round((xs - 0.06) / 0.125) * 0.125 + 0.06
        dist = np.hypot(xs - cx, ys - cy)
        rebite = np.maximum(rebite, np.clip(1 - (dist / r) ** 2, 0, 1))
        # ao longo das emendas verticais, a cada 10 cm
        cx2 = np.round((xs - off) / 1.0) * 1.0 + off
        cy2 = np.round((ys - 0.0625) / 0.125) * 0.125 + 0.0625
        dist2 = np.hypot(xs - cx2, ys - cy2)
        rebite = np.maximum(rebite, np.clip(1 - (dist2 / r) ** 2, 0, 1))
    cabeca = np.sqrt(rebite)                          # domo

    altura = cabeca * 1.0 - sulco * 0.8
    gx = (np.roll(altura, -1, 1) - np.roll(altura, 1, 1)) * 0.5 * 6.0
    gy = (np.roll(altura, -1, 0) - np.roll(altura, 1, 0)) * 0.5 * 6.0
    n = np.dstack([-gx, gy, np.ones_like(altura)])    # linha 0 da imagem = topo (V alto) → +Y para cima
    n /= np.linalg.norm(n, axis=2, keepdims=True)

    ao = np.clip(1.0 - sulco * 0.8 - sombra_emenda * 0.25, 0, 1)
    mask = np.dstack([ao, (rebite > 0).astype(float) * 0.6 + cabeca * 0.4, np.clip(sombra_emenda, 0, 1), np.ones_like(ao)])
    return mask, n * 0.5 + 0.5


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    pasta = Path(sys.argv[1])
    SAIDA.mkdir(parents=True, exist_ok=True)
    baixo = ruido_baixo()
    gradua = lambda solto: solto * (0.35 + 0.65 * baixo)   # nem toda lasca aparece com o mesmo desgaste

    ferrugem = np.clip(borrar(1.0 - ler(pasta, "Metal041B", "Metalness"), 1.5), 0, 1)   # escorridos verticais

    # Pintura: lascas grandes (PM012) + riscos e lascas finas (PM004).
    solto = np.clip(ler(pasta, "PaintedMetal004", "Metalness") * 0.7 + ler(pasta, "PaintedMetal012", "Metalness"), 0, 1)
    salvar_rgba("kit_paint_detail.png", [variacao(pasta, "PaintedMetal012"), campo_lascas(solto), gradua(solto), ferrugem])
    salvar_rgb("kit_paint_normal.png", normal(pasta, "PaintedMetal004", "PaintedMetal012"))

    # Revestido escuro: superfície do Metal038, lascas finas do PM004.
    solto = ler(pasta, "PaintedMetal004", "Metalness") * 0.8
    salvar_rgba("kit_coated_detail.png", [variacao(pasta, "Metal038"), campo_lascas(solto), gradua(solto), ferrugem])
    salvar_rgb("kit_coated_normal.png", normal(pasta, "Metal038"))

    # Metal escovado: riscos tirados da rugosidade do Metal054A (o "desgaste" do metal é polir).
    solto = riscos_da_rugosidade(pasta, "Metal054A")
    salvar_rgba("kit_metal_detail.png", [variacao(pasta, "Metal054A"), campo_lascas(solto * 0.5), gradua(solto), ferrugem * 0.8])
    salvar_rgb("kit_metal_normal.png", normal(pasta, "Metal054A"))

    # Borracha: sem desgaste de tinta.
    zero = np.zeros((N, N))
    salvar_rgba("kit_rubber_detail.png", [variacao(pasta, "Rubber004"), zero, zero, ferrugem * 0.4])
    salvar_rgb("kit_rubber_normal.png", normal(pasta, "Rubber004"))

    mask, nrm = chapas()
    salvar_rgba("kit_plates_mask.png", [mask[..., i] for i in range(4)])
    salvar_rgb("kit_plates_normal.png", nrm)

    # Conferência: rebite tem que existir e a emenda tem que escurecer.
    assert mask[..., 1].max() > 0.9 and mask[..., 0].min() < 0.3, "chapas sem rebite/emenda"
    print(f"ok: {SAIDA}")


if __name__ == "__main__":
    main()
