"""Preview do cenario (mesas em camadas + ceu + nevoa) SEM Unity e SEM os tiles: monta o relevo com o que existe em
qualquer PC (cache/ctx_20m.tif + MOLA 463 m pela rede), aplica as edicoes e os estratos (mapa.json -> "estratos") com
as MESMAS funcoes do pipeline e renderiza no Blender (ferramentas/blender/preview_cenario.py) da altura dos olhos no pad.

  mapa jogavel: CTX 20 m + edicoes.json + estratos (no jogo: HiRISE 1 m onde existe; aqui e mais liso)
  fundo:        CTX 20 m (so o mosaico em cache; sem os DTMs do catalogo) -> MOLA 463 m, a 100 m, + estratos

Saida: design/cenario/preview/<versao>.png e <versao>_lado_a_lado.png (com a referencia hud_B.jpg).
Uso:  python preview_cenario.py --versao v1 [--sem-estratos] [--yaw 250] [--amostras 48]
"""
import argparse, json, subprocess, time
from pathlib import Path

import numpy as np
import rasterio

import estratos
import exportar_fundo as fu
import exportar_heightmap as ex
import preview_edicoes as pe

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
BLENDER = r"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe"
REF = RAIZ / "design" / "prototipos" / "hud-barra" / "hud_B.jpg"


def montar(cfg, ed, d=20.0):
    g = ex.geometria(cfg)
    cache, ctx = AQUI / "cache", AQUI / "cache" / "ctx_20m.tif"
    x0, z0 = -g["desloc_x"] / 1000, -g["desloc_z"] / 1000          # canto SW do mapa em referencia (km)
    x1, z1 = x0 + g["Lx"] / 1000, z0 + g["Lz"] / 1000
    zm, sem, _ = pe.grade_ctx(ctx, g, x0, x1, z0, z1, d, 1)
    with rasterio.open(ctx) as s:
        base, tb = s.read(1).astype(np.float32), s.transform
    base[~(base > -30000)] = np.nan
    Nz, Nx = zm.shape
    # fora do CTX em cache (norte/leste do mapa): preenche com o relevo do fundo (MOLA), sem estratos
    real = dict(cfg, estratos=dict(cfg["estratos"], ativo=False))
    zb, XX, ZZ, esp, _ = fu.compor_fundo(real, g, base, tb, lambda xx, zz, zb: zb)
    ii, jj = np.nonzero(sem)
    from scipy.ndimage import map_coordinates
    meia = cfg["fundo"]["meia_largura_km"] * 1000
    zm[sem] = map_coordinates(zb, [(ii * d - g["Lz"] / 2 + meia) / esp, (jj * d - g["Lx"] / 2 + meia) / esp], order=1)
    ex.aplicar_edicoes(zm, d, ed, cache, lambda m: ex.stamp_mesa_ctx(ctx, g, m), cfg["exagero_vertical"], x0 * 1000, z0 * 1000)
    res = estratos.aplicar_mapa(zm, d, x0 * 1000, z0 * 1000, cfg, ed.get("mesas", []),
                                [(n["nome"], n["poligono_km"]) for n in ed.get("nivelamentos", [])])
    print("estratos no mapa:", res)

    def interior(xx, zz, _):
        i = np.clip(np.round((zz + g["Lz"] / 2) / d).astype(np.int64), 0, Nz - 1)
        j = np.clip(np.round((xx + g["Lx"] / 2) / d).astype(np.int64), 0, Nx - 1)
        return zm[i, j]

    zf, XX, ZZ, esp, _ = fu.compor_fundo(cfg, g, base, tb, interior)
    return g, zm, zf, esp


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--versao", default="v1")
    ap.add_argument("--sem-estratos", action="store_true", help="relevo real, sem mesas em camadas (comparacao)")
    ap.add_argument("--yaw", type=float, default=None, help="graus a partir do norte, sentido horario (padrao: Mesa do Terraco)")
    ap.add_argument("--pitch", type=float, default=2.0)
    ap.add_argument("--fov", type=float, default=62.0, help="horizontal, graus")
    ap.add_argument("--amostras", type=int, default=48)
    ap.add_argument("--largura", type=int, default=1280)
    ap.add_argument("--fundo-esp", type=float, default=None, help="passo do fundo (m); padrao = mapa.json")
    ap.add_argument("--sol-az", type=float, default=None, help="azimute do sol (graus); padrao = 50 a esquerda da camera")
    ap.add_argument("--estratos", default=None, help='sobrepoe parametros de mapa.json -> estratos, ex.: {"variacao_degrau": 0}')
    ap.add_argument("--reusar", action="store_true", help="reusa o relevo ja montado em cache/preview_cenario")
    a = ap.parse_args()
    t0 = time.time()
    cfg = json.loads((AQUI / "mapa.json").read_text(encoding="utf-8"))
    ed = json.loads((AQUI / "edicoes.json").read_text(encoding="utf-8"))
    marcos = {m["id"]: m for m in json.loads((AQUI / "marcos.json").read_text(encoding="utf-8"))["marcos"]}
    if a.sem_estratos:
        cfg["estratos"]["ativo"] = False
    if a.estratos:
        cfg["estratos"].update(json.loads(a.estratos))
    if a.fundo_esp:
        cfg["fundo"]["espacamento_m"] = a.fundo_esp
    pasta = AQUI / "cache" / "preview_cenario" / a.versao
    pasta.mkdir(parents=True, exist_ok=True)
    g = ex.geometria(cfg)
    if not (a.reusar and (pasta / "mapa.npy").exists()):
        g, zm, zf, esp = montar(cfg, ed)
        np.save(pasta / "mapa.npy", zm.astype(np.float32)); np.save(pasta / "fundo.npy", zf.astype(np.float32))
        import matplotlib; matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        meia = cfg["fundo"]["meia_largura_km"]
        fig, ax = plt.subplots(figsize=(10, 10), dpi=80)
        ax.imshow(pe.relevo_rgb(zf, esp, np.percentile(zf, 1), np.percentile(zf, 99.5), cfg["exagero_vertical"]),
                  origin="lower", extent=[-meia, meia, -meia, meia])
        hx, hz = g["Lx"] / 2000, g["Lz"] / 2000
        ax.plot([-hx, hx, hx, -hx, -hx], [-hz, -hz, hz, hz, -hz], "c-")
        ax.set_title(f"fundo {'real' if a.sem_estratos else 'com estratos'} (km a partir do centro do mapa)")
        plt.tight_layout(); plt.savefig(pasta / "fundo_relevo.png"); plt.close(fig)
    print(f"relevo pronto ({time.time() - t0:.0f}s)")

    # camera no pad (inicio_km, referencia) -> metros a partir do centro do mapa (como no Unity)
    cx = cfg["inicio_km"][0] * 1000 + g["desloc_x"] - g["Lx"] / 2
    cz = cfg["inicio_km"][1] * 1000 + g["desloc_z"] - g["Lz"] / 2
    yaw = a.yaw
    if yaw is None:
        m = marcos.get("mesa_terraco")
        mx, mz = m["x_km"] * 1000 + g["desloc_x"] - g["Lx"] / 2, m["z_km"] * 1000 + g["desloc_z"] - g["Lz"] / 2
        yaw = float(np.degrees(np.arctan2(mx - cx, mz - cz)))
    saida = RAIZ / "design" / "cenario" / "preview"
    saida.mkdir(parents=True, exist_ok=True)
    nome = f"{a.versao}{'_real' if a.sem_estratos else ''}"
    params = dict(pasta=str(pasta), saida=str(saida / f"{nome}.png"), mapa_d=20.0, fundo_d=float(cfg["fundo"]["espacamento_m"]),
                  Lx=g["Lx"], Lz=g["Lz"], meia=cfg["fundo"]["meia_largura_km"] * 1000, exagero=cfg["exagero_vertical"],
                  ref_m=-2560.0, cam=[cx, cz], yaw=yaw, pitch=a.pitch, fov=a.fov, amostras=a.amostras,
                  largura=a.largura, altura=a.largura * 9 // 16, agua_m=float(cfg["nivel_agua_m"]), sol_az=a.sol_az)
    pj = pasta / "params.json"
    pj.write_text(json.dumps(params, indent=1), encoding="utf-8")
    script = RAIZ / "ferramentas" / "blender" / "preview_cenario.py"
    subprocess.run([BLENDER, "-b", "--factory-startup", "-P", str(script), "--", str(pj)], check=True)

    from PIL import Image
    r = Image.open(params["saida"]).convert("RGB")
    ref = Image.open(REF).convert("RGB").resize(r.size, Image.LANCZOS)
    folha = Image.new("RGB", (r.width * 2 + 8, r.height), (20, 18, 16))
    folha.paste(ref, (0, 0)); folha.paste(r, (r.width + 8, 0))
    folha.save(saida / f"{nome}_lado_a_lado.jpg", quality=90)
    print(f"pronto: {params['saida']}  ({time.time() - t0:.0f}s)")


if __name__ == "__main__":
    main()
