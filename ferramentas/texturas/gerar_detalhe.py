"""Texturas de detalhe repetíveis do shader Marte/Kit (D25, passo 3 do visual).

Gera, sem baixar nada (só numpy + Pillow), duas imagens 1024×1024 que se repetem sem emenda:
  kit_detail.png         RGBA linear: R sujeira/variação grande, G lascas (fino), B riscos, A escorridos (vertical)
  kit_detail_normal.png  normal map (tangente) dos riscos + granulado fino
Saída: Unity/Assets/Art/Shared/Kit/Textures/. Semente fixa: rodar de novo dá a mesma imagem.

    python ferramentas/texturas/gerar_detalhe.py
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

N = 1024
SAIDA = Path(__file__).resolve().parents[2] / "Unity/Assets/Art/Shared/Kit/Textures"
rng = np.random.default_rng(20261211)


def ruido(f_min, f_max, aniso=(1.0, 1.0)):
    """Ruído periódico (repete sem emenda): ruído branco filtrado por banda na FFT. aniso estica x/y."""
    fy = np.fft.fftfreq(N)[:, None] * N * aniso[1]
    fx = np.fft.fftfreq(N)[None, :] * N * aniso[0]
    f = np.hypot(fx, fy)
    banda = ((f >= f_min) & (f <= f_max)) / np.maximum(f, 1.0)   # 1/f: mais natural que branco
    r = np.real(np.fft.ifft2(np.fft.fft2(rng.standard_normal((N, N))) * banda))
    return normalizar(r)


def normalizar(a, p_lo=1.0, p_hi=99.0):
    lo, hi = np.percentile(a, [p_lo, p_hi])
    return np.clip((a - lo) / (hi - lo), 0.0, 1.0)


def riscos(n=260):
    """Riscos finos em direções variadas, desenhados 9 vezes (vizinhos) para repetir sem emenda."""
    img = Image.new("F", (N, N), 0.0)
    d = ImageDraw.Draw(img)
    for _ in range(n):
        x, y = rng.uniform(0, N, 2)
        ang = rng.normal(0.3, 0.6)               # direção preferida, como de uso
        comp = rng.uniform(15, 140)
        forca = rng.uniform(0.3, 1.0)
        dx, dy = np.cos(ang) * comp, np.sin(ang) * comp
        for ox in (-N, 0, N):
            for oy in (-N, 0, N):
                d.line([(x + ox, y + oy), (x + dx + ox, y + dy + oy)], fill=forca, width=1)
    return np.asarray(img, dtype=np.float64)


def normal_de_altura(h, forca):
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5 * forca
    gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5 * forca
    n = np.dstack([-gx, gy, np.ones_like(h)])   # +Y da imagem para cima (convenção do Unity)
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return n * 0.5 + 0.5


def main():
    SAIDA.mkdir(parents=True, exist_ok=True)
    sujeira = ruido(1, 24)                                  # manchas de 4 cm a 1 m
    lascas = ruido(40, 220) * 0.6 + ruido(6, 40) * 0.4      # granulado + falhas maiores
    risco = riscos()
    escorrido = ruido(2, 60, aniso=(0.5, 6.0))              # esticado na vertical da UV

    rgba = np.dstack([sujeira, normalizar(lascas), np.clip(risco, 0, 1), escorrido])
    Image.fromarray((rgba * 255 + 0.5).astype(np.uint8), "RGBA").save(SAIDA / "kit_detail.png")

    altura = ruido(80, 400) * 0.35 - np.clip(risco, 0, 1) * 1.0   # risco é sulco
    nrm = normal_de_altura(altura, forca=2.5)
    Image.fromarray((nrm * 255 + 0.5).astype(np.uint8), "RGB").save(SAIDA / "kit_detail_normal.png")

    # Conferência: as bordas opostas têm que continuar uma na outra (repetição sem emenda).
    salto = np.abs(rgba[0] - rgba[-1]).mean(), np.abs(rgba[:, 0] - rgba[:, -1]).mean()
    vizinho = np.abs(rgba[0] - rgba[1]).mean()
    assert max(salto) < vizinho * 3, f"emenda visível: {salto} vs {vizinho}"
    print(f"ok: {SAIDA} (emenda {max(salto):.3f}, vizinho {vizinho:.3f})")


if __name__ == "__main__":
    main()
