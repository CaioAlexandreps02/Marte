# Protótipo do PAD (tablet do antebraço) — D20

Gerado pelo **Codex** a partir da especificação [../../ui-tablet-traje-inventario.md](../../ui-tablet-traje-inventario.md) e aprovado pelo Caio em 10/12/2026.

- **`pad.html`** — versão final aprovada (abrir no navegador: Tab abre/fecha, teclas 1–4 trocam de aba, arrastar/clique direito no inventário, clicar em Carga 1/2 na aba Traje encaixa módulo).
- `01_inventario.png`, `01b_inventario_com_modulo.png`, `02_traje.png`, `03_mapa.png`, `04_construcao.png` — capturas da versão final.
- `mapa.png` — mapa usado na aba Mapa (relevo CTX 20 m, CC0; cobre x 0–31 km, z 0–25 km do sistema de referência). Regerar com `python gerar_mapa.py` (precisa de `ferramentas/terreno/cache/ctx_20m.tif`).
- `versoes/` — versões anteriores (v1: inventário com painel de detalhe; v2: 24 espaços com seção bloqueada).
- `prompts-codex/` — os prompts usados em cada rodada (para repetir ou ajustar).
