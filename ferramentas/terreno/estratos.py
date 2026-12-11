"""Relevo de mesas em camadas (cenario: design/prototipos/hud-barra/hud_B.jpg, DECISOES "Cenario (Caio)").

Transforma o relevo real FORA da area jogavel em mesas/escarpas sedimentares: exagero vertical controlado, depois
terraceamento (a altura e quantizada em degraus; cada degrau = talude embaixo + paredao + topo plano, com borda
irregular por ruido). Dentro da area jogavel so as mesas listadas em `mesas_jogaveis` ganham terracos leves, e so
acima do pe delas: as zonas planas da base (D16) nao mudam.

Tudo e funcao PONTUAL da altura + campos suaves das coordenadas (ruido, distancia ao poligono, inclinacao suavizada),
entao o mesmo codigo da o mesmo resultado nos tiles (exportar_heightmap.py, 1 m) e no fundo (exportar_fundo.py, 100 m):
a emenda na borda do mapa casa. Parametros: mapa.json -> "estratos" (comentados la).
Autoteste:  python estratos.py
"""
import numpy as np
from matplotlib.path import Path as MPath


def suave(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def ruido(x, z, escala_m, semente=0, oitavas=3):
    """Value noise em [-1, 1] das coordenadas (m): deterministico, igual em qualquer grade."""
    tot, amp, norma = 0.0, 1.0, 0.0
    for o in range(oitavas):
        e = escala_m / 2 ** o
        u, v = np.asarray(x, np.float64) / e, np.asarray(z, np.float64) / e
        i, j = np.floor(u), np.floor(v)
        fu, fv = suave(u - i), suave(v - j)
        s = semente * 17.0 + o * 31.0

        def h(a, b):
            return np.modf(np.sin(a * 127.1 + b * 311.7 + s) * 43758.5453)[0] * 2.0  # (-2, 2)

        n = (h(i, j) * (1 - fu) + h(i + 1, j) * fu) * (1 - fv) + (h(i, j + 1) * (1 - fu) + h(i + 1, j + 1) * fu) * fv
        tot, norma, amp = tot + amp * n, norma + amp, amp * 0.5
    return np.clip(tot / norma / 2.0, -1.0, 1.0)


def dist_fora(xr, zr, poligono_km):
    """Distancia (m) de cada ponto (coordenadas de REFERENCIA, m) ao poligono jogavel; 0 dentro."""
    P = np.asarray(poligono_km, np.float64) * 1000.0
    pts = np.stack([np.ravel(xr), np.ravel(zr)], 1)
    dentro = MPath(P).contains_points(pts)
    d = np.full(len(pts), np.inf)
    A, B = P, np.roll(P, -1, 0)
    for a, b in zip(A, B):
        ab = b - a
        t = np.clip(((pts - a) @ ab) / max(ab @ ab, 1e-9), 0, 1)
        d = np.minimum(d, np.hypot(*(pts - a - t[:, None] * ab).T))
    d[dentro] = 0.0
    return d.reshape(np.shape(xr))


def gate_inclinacao(z_suave, d, e):
    """0..1: so terraceia encostas (inclinacao REAL da superficie suavizada entre incl_min e incl_max graus)."""
    gz, gx = np.gradient(z_suave, d)
    incl = np.degrees(np.arctan(np.hypot(gx, gz)))
    return suave((incl - e["incl_min_graus"]) / max(e["incl_max_graus"] - e["incl_min_graus"], 1e-6))


def perfil_degrau(f, e):
    """Dentro de um degrau (f = 0 base, 1 topo da altura original): talude concavo, paredao e topo plano."""
    a, w, tau = e["talude_largura"], e["paredao_largura"], e["talude"]
    return np.where(f < a, tau * (f / a) ** 2,
                    np.where(f < a + w, tau + (1 - tau) * suave((f - a) / w), 1.0))


def estilizar(z, x, zc, peso_ex, peso_terr, peso_local, excesso_local, e):
    """z (m reais); x/zc (m, referencia fixa: so o ruido usa); peso_ex 0..1 (exagero vertical); peso_terr 0..1
    (terraceamento); peso_local 0..1 (exagero do relevo local, mesas distantes); excesso_local = max(z - media, 0).
    Devolve a altura nova (float32)."""
    z = np.asarray(z, np.float64)
    ref = e["referencia_m"]
    soma = np.minimum((e["exagero_fora"] - 1.0) * np.maximum(z - ref, 0.0), e["exagero_max_m"]) * peso_ex
    soma = soma + (e["exagero_relevo_local"] - 1.0) * excesso_local * peso_local
    ze = z + soma
    D = e["degrau_m"]
    h = (ze - ref) / D + e["irregularidade"] * ruido(x, zc, e["ruido_escala_m"], 1)
    v = e.get("variacao_degrau", 0.0)                      # degraus de alturas diferentes (ciclo de 3,7 degraus)
    if v:
        h = h + v * 3.7 / (2 * np.pi) * np.sin(2 * np.pi * h / 3.7)   # monotono para v < 1
    k = np.floor(h)
    zt = ref + (k + perfil_degrau(h - k, e)) * D
    alvo = zt * (1 - e["manter"]) + ze * e["manter"]
    return (ze + peso_terr * (alvo - ze)).astype(np.float32)


def peso_fora(dist_m, e):
    return suave((dist_m - e["fora_inicio_m"]) / max(e["fora_transicao_m"], 1e-6))


def peso_mesa(xr, zr, z, me, e):
    """Terracos leves numa mesa jogavel: radial (ate 1,15 x base) x so acima do pe (+margem) x forca."""
    m = e.get("mesas_jogaveis", {})
    margem = m.get("margem_pe_m", 25.0)
    R = me["base_raio_m"]
    r = np.hypot(xr - me["x_km"] * 1000, zr - me["z_km"] * 1000)
    radial = 1 - suave((r - R) / (0.15 * R))
    acima = suave((z - me["pe_m"] - margem) / max(margem, 1.0))
    return (m.get("forca", 0.0) * radial * acima).astype(np.float32)


def aplicar_mapa(z, d, xr0, zr0, cfg, mesas=(), protegidos=(), faixa=256):
    """Grade do MAPA (tiles ou preview), no lugar, em faixas (serve para o memmap de 28673x25601).
    xr0/zr0 = amostra [0,0] em coordenadas de referencia (m). Campos suaves numa grade grossa (~50 m) interpolada.
    Mesas jogaveis (mapa.json -> estratos.mesas_jogaveis): degraus contados a partir do TOPO de cada mesa (o topo
    fica plano e a borda dele vira paredao), sem exagero.
    `protegidos` = poligonos (km de referencia) que NAO podem mudar (nivelamento da base, D16): o resumo traz o peso
    maximo dentro deles (tem que ser 0)."""
    from scipy.ndimage import gaussian_filter, map_coordinates
    e = cfg.get("estratos")
    if not e or not e.get("ativo", True):
        return {"ativo": False}
    c = max(1, int(round(50.0 / d)))
    zg = np.array(z[::c, ::c], np.float64)
    dc = c * d
    ii, jj = np.mgrid[0:zg.shape[0], 0:zg.shape[1]]
    xr, zr = xr0 + jj * dc, zr0 + ii * dc
    pex = peso_fora(dist_fora(xr, zr, cfg["area_jogavel_km"]["poligono"]), e)
    pter = pex * gate_inclinacao(gaussian_filter(zg, e["incl_escala_m"] / dc), dc, e)
    nomes = set(e.get("mesas_jogaveis", {}).get("nomes", []))
    ms = []                                                  # (campo de peso, parametros com referencia = topo)
    for me in mesas:
        if me["nome"] not in nomes:
            continue
        R = me["base_raio_m"]; r = np.hypot(xr - me["x_km"] * 1000, zr - me["z_km"] * 1000)
        anel, topo = (r > 1.05 * R) & (r < 1.35 * R), r < 0.4 * R
        if anel.sum() > 8 and topo.any():
            w = peso_mesa(xr, zr, zg, dict(me, pe_m=float(np.median(zg[anel]))), e)
            em = dict(e, variacao_degrau=0.0)
            em.update(e.get("mesas_jogaveis", {}).get("degraus", {}))   # camadas proprias das mesas jogaveis
            em["referencia_m"] = float(zg[topo].max())
            ms.append((me["nome"], w, em))
    pm = np.max([w for _, w, _ in ms], axis=0) if ms else np.zeros_like(zg)
    res = {"peso_fora_max": round(float(pex.max()), 3), "peso_mesas_max": round(float(pm.max()), 3),
           "mesas": [n for n, _, _ in ms], "protegidos": {}}
    pts = np.stack([xr.ravel(), zr.ravel()], 1)
    for nome, P in protegidos:
        dentro = MPath(np.asarray(P) * 1000.0).contains_points(pts).reshape(xr.shape)
        res["protegidos"][nome] = round(float(np.maximum(pex, pm)[dentro].max()), 4) if dentro.any() else None
    for r0 in range(0, z.shape[0], faixa):
        r1 = min(z.shape[0], r0 + faixa)
        q0, q1 = r0 // c, min(zg.shape[0], r1 // c + 2)
        I, J = np.mgrid[r0:r1, 0:z.shape[1]]
        coords = [I / c, J / c]
        X, Z = xr0 + J * d, zr0 + I * d
        if pex[q0:q1].max() > 0:
            z[r0:r1] = estilizar(z[r0:r1], X, Z, map_coordinates(pex, coords, order=1, mode="nearest"),
                                 map_coordinates(pter, coords, order=1, mode="nearest"), 0.0, 0.0, e)
        for _, w, em in ms:
            if w[q0:q1].max() > 0:
                z[r0:r1] = estilizar(z[r0:r1], X, Z, 0.0, map_coordinates(w, coords, order=1, mode="nearest"), 0.0, 0.0, em)
    return res


def aplicar_fundo(z, XX, ZZ, esp, cfg, g):
    """Grade do FUNDO (linha 0 = sul, XX/ZZ em m a partir do centro do mapa, passo esp). Devolve a altura nova.
    Mesmo terraceamento/exagero dos tiles (emenda casa) + exagero do relevo local so a partir de `rampa_local_m`
    fora do retangulo do mapa (mesas distantes)."""
    from scipy.ndimage import gaussian_filter
    e = cfg.get("estratos")
    if not e or not e.get("ativo", True):
        return z
    xr = XX + g["Lx"] / 2 - g["desloc_x"]                     # centro do mapa -> referencia
    zr = ZZ + g["Lz"] / 2 - g["desloc_z"]
    pex = peso_fora(dist_fora(xr, zr, cfg["area_jogavel_km"]["poligono"]), e)
    gate = gate_inclinacao(gaussian_filter(z, e["incl_escala_m"] / esp), esp, e)
    fora = np.hypot(np.maximum(np.abs(XX) - g["Lx"] / 2, 0), np.maximum(np.abs(ZZ) - g["Lz"] / 2, 0))
    plocal = suave(fora / max(e["rampa_local_m"], 1.0))
    excesso = np.maximum(z - gaussian_filter(z, e["escala_local_m"] / esp), 0.0)
    return estilizar(z, xr, zr, pex, pex * gate, plocal, excesso, e)


def _autoteste():
    e = dict(referencia_m=-2560, exagero_fora=1.4, exagero_max_m=300, exagero_relevo_local=1.5, degrau_m=50,
             talude=0.5, talude_largura=0.45, paredao_largura=0.12, manter=0.1, irregularidade=0.3, ruido_escala_m=800,
             incl_min_graus=3, incl_max_graus=9, fora_inicio_m=300, fora_transicao_m=900)
    # ruido: deterministico e em [-1, 1], igual em grades diferentes
    xs = np.linspace(0, 5000, 101)
    n1 = ruido(xs, xs * 0 + 70, 800); n2 = ruido(xs[::4], xs[::4] * 0 + 70, 800)
    assert np.abs(n1).max() <= 1 and np.allclose(n1[::4], n2)
    # perfil: monotono, 0 -> 1, topo plano
    f = np.linspace(0, 0.999, 500); g = perfil_degrau(f, e)
    assert np.all(np.diff(g) >= -1e-9) and abs(g[0]) < 1e-9 and np.allclose(g[f > 0.6], 1)
    # peso 0 => nada muda (area jogavel / base intacta)
    z = np.linspace(-2560, -1800, 200)
    assert np.array_equal(estilizar(z, z * 0, z * 0, 0 * z, 0 * z, 0 * z, 0 * z, e), z.astype(np.float32))
    # peso 1 => sai em degraus: a maioria dos pontos cai num topo plano (multiplo de D a partir da referencia + ruido)
    out = estilizar(z, z * 0, z * 0, 1 + 0 * z, 1 + 0 * z, 0 * z, 0 * z, e).astype(np.float64)
    assert out.max() > z.max() and out.min() >= z.min() - 1e-3
    # poligono: dentro = 0, fora cresce
    P = [[0, 0], [1, 0], [1, 1], [0, 1]]
    d = dist_fora(np.array([500.0, 1500.0, 3000.0]), np.array([500.0, 500.0, 500.0]), P)
    assert d[0] == 0 and abs(d[1] - 500) < 1e-6 and abs(d[2] - 2000) < 1e-6
    print("estratos: autoteste OK")


if __name__ == "__main__":
    _autoteste()
