# Balanceamento — coleta, quantidades e crafting

> Sessão iniciada em 11/12/2026. Decisões fechadas vão para a **D26** (DECISOES.md). Base da Fatia 1:
> [recursos-e-receitas-v0.md](recursos-e-receitas-v0.md). Números em `Data/`, nunca no código.

## Método
1. Metas de **tempo** por fase do jogo.
2. Velocidade de coleta de cada material (mão × máquina, por teor).
3. Custos saem do tempo: uma construção custa o que a fábrica daquela fase produz em X minutos.
4. Script de balanceamento lê `Data/` e calcula custo bruto total, tempo à mão e com N extratores.

## Alavancas de dificuldade
Achar (visível / satélite / scanner / caverna) · distância da base · extração (laser, extrator, broca térmica,
subaquática) · teor · profundidade da cadeia.

## Níveis de material (proposta)
| Nível | Materiais | Onde |
|---|---|---|
| 0 — em todo lugar | Solo marciano (qualquer chão), CO₂ (ar) | qualquer lugar |
| 0,5 — depósitos comuns | **Basalto** (afloramentos escuros, como o calcário do Satisfactory) | muitos, perto e longe |
| 1 — perto da base | Óxido de ferro, Sílica, Gipsita | satélite, 0,5–2 km |
| 2 — regional | Gelo, Olivina, Serpentina, Carbonato, Pedra branca, Apatita, Areia pesada | marcos a 3–8 km |
| 3 — raro (finito) | Fluorita, Ferro-níquel, Amostras | pontos únicos e eventos |
| Terra | Eletrônicos, Catalisador, Sementes, Combustível nuclear, Polímeros | foguetes por janela |

## Decisões
- Depósitos: **misto (C)** — grandes infinitos, raros finitos (D26).
- Solo marciano em qualquer lugar; basalto em depósitos (D26).

## Metas de tempo (aprovadas 11/12/2026, ~60 h, ajustar jogando)
| Fase | Tempo acumulado | O que acontece |
|---|---|---|
| 0. Pouso | 0 → 20 min | coleta à mão, forno da base, 1º extrator |
| 1. Primeira fábrica | 20 min → 1 h | primeira linha automática |
| 2. Sustento da base | 1 → 4 h | módulos, O₂, água, energia, rover — **fim do MVP** com a 1ª máquina de terraformação ou a 1ª estrutura do domo |
| 3. Primeiro domo | 4 → 12 h | megaprojeto em etapas (fundação → estrutura → casca → pressurização → interior), exige exploração regional; terraformação inicial **sem colonos** |
| 4. Primeiros colonos | 12 → 18 h | preparar o domo e chegar na janela |
| 5. Colônia cresce | 18 → 30 h | mais domos, especialidades, nascimentos, bolhas verdes |
| 6. Terraformação | 30 → 60 h+ | rios e lago ~35 h, Limite de Armstrong ~45 h, céu azul ~55 h, ar respirável no fim |

- **Janela de lançamento: a cada 1 h de jogo.**
- Ritmo: algo novo a cada 10–20 min no começo, 30–45 min no meio/fim. Construção comum = 2–5 min de produção da
  fase; construção marco = 15–30 min; cada etapa do domo = meta de 1–2 h.
- Coleta à mão relevante só nos primeiros 30–45 min; depois só raros. Extrator 3–4× a mão.
- **Em aberto:** por que a terraformação passa a depender de colonos.

## Rodada 1 de custos (11/12/2026)
- Caixa do pouso (rodada 1; hoje: água no lugar do hidrogênio + 3 kits, D29/D31): só materiais (40 minério de ferro, 20 hidrogênio, 10 sementes); MOXIE instalado (oxigênio da base).
- Custos ×6 comuns, ×4 miúdos, ×12 marcos; kits não escalam; Extrator/Forno/Sinterizadora sem kit.
- Resultado (teor médio, sem caminhada): 1º extrator **6:53 à mão** (~9 min com caminhada); comuns 1–3 min com 1
  extrator; módulo da base **17:36** com 1 extrator; rover pressurizado **32:48**. Ver `balanceamento-relatorio.md`.

## Máquinas funcionando (D36/D37, 11/12/2026 — PROVISÓRIO, em `Data/`)
| Máquina | Ritmo (energia cheia, Mk1) | Estoques | Onde |
|---|---|---|---|
| Extrator | teor baixo/médio/alto = 30/60/120 por min (3× a mão) | saída 10 | `buildings.json` Miner `ticksByGrade` |
| Forno | lingote 30/min · concreto 15/min · tijolo 15/min | entrada 10, saída 10 | `recipes.json` |
| Montadora | placa 30/min (2 lingotes) · viga 15/min (3) · tubo de ferro 20/min (2) — mesmas proporções do Fabricador | entrada 20, saída 20 | `recipes.json` assemble_* |
| Extrator de umidade / MOXIE / Reator de metano | água 6/min · O₂ 12/min · 2 água → 1 metano 12/min | saída 50 (fluido fica dentro até o cano) | `recipes.json` |
| Depósito (caixa) | — | 400 itens no total | `buildings.json` Storage |
| Tubo de cápsulas | 1 m/s, 1 item por metro = **60 itens/min** | reto 4 m (5 itens na fila), curva 2,385 m | `lengthMm`, `tubeSpeed`, `tubeSpacing` |
| Níveis Mk1/Mk2/Mk3 | 100% / 150% / 200% da velocidade; 1 **kit de melhoria** por nível | — | `tiers`, `upgradeItem` |
| Fabricador | lote: baseTicks + ticksPerPiece × peças (placa 10 em 14 s, viga 5 em 16 s) | bandeja 100 | `fabricator.json` |

Contas: 1 extrator de teor médio alimenta **2 fornos**; 2 fornos alimentam **1 montadora** fazendo placas. Um tubo
(60/min) aguenta 1 extrator médio, mas não um de teor alto (120/min) — o 2º tubo ou o Mk2 do tubo (futuro) entram aí.
Energia: velocidade = fração recebida (D34); parada ainda gasta 100% (o "10% parada" de energia.md falta).
