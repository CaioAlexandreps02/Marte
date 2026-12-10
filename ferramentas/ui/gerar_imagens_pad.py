"""Gera as imagens do PAD (D20) para o Unity a partir do protótipo aprovado (design/prototipos/pad/pad.html).

Saída: Unity/Assets/UI/Tablet/Images/*.png (o Unity cria os .meta ao importar; nunca escrever .meta à mão).
- item_<id>.png  : arte dos itens (símbolos art-* do protótipo + módulo de carga e genérico desenhados aqui)
- glyph_<nome>.png: ícones de linha (símbolos i-*), em BRANCO — a cor vem do USS (-unity-background-image-tint-color)
- suit.png       : silhueta do traje (SVG do protótipo)
- forearm.png, screw.png, bumper.png, vents.png: peças do aparelho
- pad_bg.png, slot_bg.png, schematic_bg.png: gradientes de fundo
- mapa.png       : cópia de design/prototipos/pad/mapa.png (x 0–31 km, z 0–25 km da referência, norte para cima)

Uso: python ferramentas/ui/gerar_imagens_pad.py   (precisa de Pillow e do Chrome ou Edge instalado: renderiza todas
as imagens numa página só, com o navegador em modo headless, e recorta cada uma — fidelidade total ao protótipo).
"""
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
PAD = ROOT / "design" / "prototipos" / "pad"
OUT = ROOT / "Unity" / "Assets" / "UI" / "Tablet" / "Images"

html = (PAD / "pad.html").read_text(encoding="utf-8")
library = re.search(r'<svg class="library"[^>]*>(.*?)</svg>\s*<div class="world"', html, re.S).group(1)
gradients = re.search(r"<defs>(.*?)</defs>", library, re.S).group(1)


def symbol(name):
    m = re.search(r'<symbol id="%s" viewBox="([^"]+)">(.*?)</symbol>' % re.escape(name), library, re.S)
    return m.group(1), m.group(2)


BROWSERS = [r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"]
PAGE_W = 2000
jobs = []  # (svg, x, y, w, h, nome)
cursor = [0, 0, 0]  # x, y, altura da fileira


def render(svg_body, view_box, size, out_name, defs=""):
    """Agenda uma imagem; flush() desenha todas de uma vez."""
    w, h = size
    if cursor[0] + w > PAGE_W:
        cursor[0], cursor[1], cursor[2] = 0, cursor[1] + cursor[2] + 4, 0
    x, y = cursor[0], cursor[1]
    cursor[0] += w + 4
    cursor[2] = max(cursor[2], h)
    # Os gradientes do protótipo se repetem em cada SVG (ids iguais e definições iguais: tanto faz qual vale).
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="{view_box}" '
           f'style="position:absolute;left:{x}px;top:{y}px"><defs>{gradients}{defs}</defs>{svg_body}</svg>')
    jobs.append((svg, x, y, w, h, out_name))


def flush():
    page_h = cursor[1] + cursor[2] + 4
    body = "".join(j[0] for j in jobs)
    html_page = f'<!doctype html><html><body style="margin:0;background:transparent">{body}</body></html>'
    browser = next(b for b in BROWSERS if Path(b).exists())
    with tempfile.TemporaryDirectory() as tmp:
        page, shot = Path(tmp) / "page.html", Path(tmp) / "shot.png"
        page.write_text(html_page, encoding="utf-8")
        subprocess.run([browser, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                        "--default-background-color=00000000", f"--window-size={PAGE_W},{page_h}",
                        f"--screenshot={shot}", page.as_uri()], check=True, capture_output=True, timeout=120)
        sheet = Image.open(shot).convert("RGBA")
        for _, x, y, w, h, name in jobs:
            sheet.crop((x, y, x + w, y + h)).save(OUT / name)


CUBE = """
<ellipse cx="48" cy="80" rx="34" ry="5" fill="#080e13" opacity=".3"/>
<path d="M14 38 48 24 82 38v28L48 82 14 66Z" fill="{side}" stroke="{edge}" stroke-width="1.5" stroke-linejoin="round"/>
<path d="M14 38 48 24 82 38 48 52Z" fill="{top}"/>
<path d="M14 38 48 52v30L14 66Z" fill="{left}"/>
<path d="M48 52 82 38v28L48 82Z" fill="{right}"/>
{extra}
"""
MODULE = CUBE.format(side="url(#metal)", edge="#7896a5", top="#c6d7de", left="#7593a3", right="#496a7c", extra="""
<path d="M38 33 48 29 58 33" stroke="#355b72" stroke-width="3" fill="none" stroke-linecap="round"/>
<path d="M21 50 41 59v6L21 56Z" fill="#40D9FF" opacity=".9"/>
<path d="M56 61 74 53M56 68 74 60M56 75 74 67" stroke="#8fb3c2" stroke-width="2" stroke-linecap="round"/>""")
GENERIC = CUBE.format(side="#6b7a84", edge="#8b9aa3", top="#a3aab2", left="#6b7a84", right="#4b5861", extra="""
<path d="M42 58q0-6 6-6t6 5q0 4-6 6v4m0 4v1" stroke="#d9dde2" stroke-width="2.5" fill="none" stroke-linecap="round" transform="translate(-14 -6)"/>""")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    items = {"regolith": "art-solo", "iron_ore": "art-oxide", "iron_ingot": "art-ingot",
             # itens futuros (ainda não estão em Data/items.json): o nome do arquivo segue o id que eles vão ter
             "silica": "art-silica", "beam": "art-beam", "pipe": "art-pipe", "sample": "art-vial"}
    for item, art in items.items():
        vb, body = symbol(art)
        render(body, vb, (192, 192), f"item_{item}.png")
    render(MODULE, "0 0 96 96", (192, 192), "item_cargo_module.png")
    render(GENERIC, "0 0 96 96", (192, 192), "item_generic.png")

    glyphs = re.findall(r'<symbol id="i-([\w-]+)"', library)
    for g in glyphs:
        vb, body = symbol("i-" + g)
        render(body.replace("currentColor", "#ffffff"), vb, (64, 64), f"glyph_{g}.png")

    suit = re.search(r'<svg class="astronaut" viewBox="([^"]+)"[^>]*>(.*?)</svg>', html, re.S)
    render(suit.group(2), suit.group(1), (640, 1010), "suit.png")

    # Peças do aparelho (copiadas do CSS .forearm/.screw/.bumper/.vents do protótipo, desenhadas em SVG).
    render("""<g transform="rotate(-19 281 80)">
      <rect x="2" y="2" width="558" height="156" rx="70" fill="url(#arm)" stroke="#928071" stroke-width="3"/>
      <rect x="112" y="7" width="73" height="150" rx="13" fill="#2d3437" stroke="#49392f" stroke-width="4"/>
      """ + "".join(f'<rect x="{116 + i * 11}" y="9" width="5" height="146" fill="#394246"/>' for i in range(6)) + """
      <rect x="17" y="18" width="107" height="128" rx="40" fill="#363f42"/>
      <rect x="17" y="18" width="107" height="4" fill="#7b8078"/>
    </g>""", "0 -60 562 280", (562, 280), "forearm.png",
           defs='<linearGradient id="arm" x1="0" y1="0" x2=".2" y2="1"><stop stop-color="#9e8e79"/>'
                '<stop offset=".45" stop-color="#62594e"/><stop offset=".85" stop-color="#302a27"/></linearGradient>')
    render("""<circle cx="12" cy="12" r="11" fill="url(#screw)" stroke="#82918d" stroke-width="1.5"/>
      <path d="M10.6 5h2.8v5.6H19v2.8h-5.6V19h-2.8v-5.6H5v-2.8h5.6Z" fill="#131d21" transform="rotate(27 12 12)"/>""",
           "0 0 24 24", (24, 24), "screw.png",
           defs='<radialGradient id="screw" cx=".35" cy=".25" r=".75"><stop stop-color="#677575"/>'
                '<stop offset="1" stop-color="#263135"/></radialGradient>')
    render('<rect x="0.5" y="0.5" width="13" height="399" rx="5" fill="url(#bump)" stroke="#4b5859"/>'
           + "".join(f'<rect x="3" y="{6 + i * 8}" width="8" height="3" fill="#131c1f"/>' for i in range(49)),
           "0 0 14 400", (28, 800), "bumper.png",
           defs='<linearGradient id="bump"><stop stop-color="#141d20"/><stop offset=".5" stop-color="#374548"/>'
                '<stop offset="1" stop-color="#202a2c"/></linearGradient>')
    render("".join(f'<rect x="{i * 9 + 2}" y="0" width="4" height="7" fill="#080e11" transform="skewX(-16)"/>' for i in range(10)),
           "0 0 92 7", (184, 14), "vents.png")

    # Gradientes do fundo da tela e dos espaços (UI Toolkit não tem gradiente em USS).
    render('<rect width="1600" height="900" fill="url(#padlin)"/><rect width="1600" height="900" fill="url(#padrad)"/>',
           "0 0 1600 900", (800, 450), "pad_bg.png",
           defs='<linearGradient id="padlin" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#0a1823"/>'
                '<stop offset=".68" stop-color="#08141f"/><stop offset="1" stop-color="#0c202d"/></linearGradient>'
                '<radialGradient id="padrad" cx=".2" cy=".08" r=".6"><stop stop-color="#172f3d" stop-opacity=".9"/>'
                '<stop offset="1" stop-color="#172f3d" stop-opacity="0"/></radialGradient>')
    render('<rect width="128" height="128" fill="url(#slotrad)"/>', "0 0 128 128", (128, 128), "slot_bg.png",
           defs='<radialGradient id="slotrad" cx=".5" cy=".45" r=".6"><stop stop-color="#1b3444"/>'
                '<stop offset=".53" stop-color="#142937"/><stop offset="1" stop-color="#102330"/></radialGradient>')
    render('<rect width="256" height="256" fill="url(#schrad)"/>', "0 0 256 256", (256, 256), "schematic_bg.png",
           defs='<radialGradient id="schrad" cx=".5" cy=".46" r=".6"><stop stop-color="#1c4151"/>'
                '<stop offset=".4" stop-color="#142e3c"/><stop offset="1" stop-color="#0b1b28"/></radialGradient>')
    flush()
    shutil.copyfile(PAD / "mapa.png", OUT / "mapa.png")
    print(f"{len(list(OUT.glob('*.png')))} imagens em {OUT}")


if __name__ == "__main__":
    main()
