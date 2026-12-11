# Roadmap

> Ordem de trabalho até o MVP ("do pouso ao primeiro domo com colonos", D13) e o que precisa de design antes.
> Atualizar ao fim de cada sessão. Status: ✅ feito · 🔶 em andamento · ⬜ não começado · 📝 precisa de sessão de design.

## Agora (decisão do Caio, 26/09/2026): sair do mapa e fazer o jogo andar

O terreno está **bom o suficiente para jogar** e vai continuar sendo ajustado aos poucos (o que parece certo hoje
pode não fazer sentido depois — melhor decidir jogando). O foco passa a ser o **jogo em si**, em fatias pequenas
que dá pra testar no Unity a cada passo. Ajustes de mapa entram no [backlog do mapa](#backlog-do-mapa-ajustes-contínuos).

### Próximo marco: **Fatia 1 — "Primeira fábrica funcionando"**
**Pronto quando:** o jogador sai do pad, acha um nó de minério perto da base (satélite), coleta à mão com o laser, vê no tablet, constrói
**minerador → tubo de cápsulas → forno → depósito** e vê os lingotes chegando, com a taxa visível sobre cada máquina,
e consegue salvar e carregar. Tudo com cubos (arte vem depois).

| # | Passo | Por que nesta ordem | Status |
|---|---|---|---|
| 1 | 📝 ~~Ferramentas do jogador~~ → **D18** (tablet, inventário, coleta a laser, satélite) e ~~fabricação~~ → **D19** (Fabricador com fila, base inicial dos robôs) | Define o que o jogador faz antes da fábrica | ✅ 26/09 |
| 2 | 📝 **Mini-sessão: recursos e receitas da Fatia 1** — 2–3 recursos, 1–2 receitas, custos, a partir do [catálogo de materiais](design/catalogo-materiais.md) e da D17 (forno de redução, teor). Pode começar com os placeholders de `Data/` | Define os `Data/*.json` | 🔶 27/09: Solo Marciano (depósitos visíveis, mancha) → forno → Concreto; ferro. Falta fechar a lista |
| 3 | **Ponte Simulação ↔ Unity** com a **entidade do jogador e o inventário** na simulação (`SimulationHost`, tick 20/s, comandos; D5) | Base de tudo; a lógica testada já existe | ✅ 26/09 |
| 4 | **Tablet** (Tab, tela cheia, aba Inventário) + HUD mínima | Ver o que tem e o que coletou | ✅ 26/09 · **PAD completo (D20) implementado 10/12** — 4 abas, zoom de abertura, arrastar/dividir/descartar/ordenar, módulos de carga; O₂/energia ainda de exemplo; Fabricador estático. **Testar no Unity (PC Xeon)** · tablet antigo do PC Xeon substituído pelo PAD na junção de 10/12 |
| 5 | **Nós de recurso** perto da base (posição e teor em `Data/`) + **coletor a laser** (segurar para coletar) | Primeira ação de jogo "de verdade" | ✅ 26/09 (PC Xeon; laser com efeitos, teor; sem gasto de energia do traje ainda) |
| 6 | **Satélite**: setores de ~2×2 km, varredura pelo tablet (aba Mapa), destaque dos depósitos no terreno | Explorar para achar recurso (D11) | ✅ 10/12 (junção): `ScanSector` + **fila** (`CancelScan`), 84 depósitos (`Data/nodes.json`; ferro aparece depois da varredura, solo marciano sempre), destino com botão direito → HUD, farol no terreno |
| 6b | **Base inicial** (D19) em cubos no pad: habitat (recarga), **Fabricador com fila automática**, painéis + bateria, caixa, robôs parados | Primeiras peças para construir | ⬜ |
| 7 | 📝 **Mini-sessão: construção por planta, versão MVP** (D17) + **modo construção** (holograma, girar, colocar, remover; gasta itens) | Liga o inventário à fábrica | 🔶 10/12: construção livre pelo PAD (holograma, giro, encaixe dos módulos/corredores, desmontar, custos) e base inicial montada no mapa; falta spec com critérios de aceite, fundações e a ligação com as máquinas |
| 8 | **Máquinas e itens visíveis**: minerador → tubo de cápsulas → forno → depósito, com taxa e aviso de gargalo | "Fábricas que você vê e entende" | ⬜ |
| 9 | **Salvar/carregar** (F5/F9): simulação + jogador | Protege os testes | ⬜ |

### Depois da Fatia 1 (ordem sugerida)
1. **Fatia 2 — Fundações e terreno irregular** (D14 camada 1): fundações auto-niveladoras + overlay de inclinação.
2. **Fatia 3 — Sobreviver lá fora** (D10, revisar antes — ver D17): traje com O₂/energia, energia solar, 1 tempestade de poeira, HUD do traje.
3. **Fatia 4 — Primeiro domo e colonos** (D13 passo 5): cadeia até o domo (processos reais da D17: MOXIE, Sabatier, sinterizadora, montadora), 1 domo + 5 colonos como números (colônia leve), 1 medidor de terraformação, 1ª janela de foguete.
4. **Fatia 5 — Rover** aberto (3ª pessoa) e a primeira expedição (grupo do sul, D16).
5. **Fatia 6 — Arte básica** (art bible antes) e primeira caverna de verdade (Abrigo do Terraço, tutorial).

---
## Fase 0 — Base técnica
| Item | Status | Onde |
|---|---|---|
| Decisões D1–D19, pilares, core loop, MVP | ✅ | DECISOES.md |
| Simulação C# (grade, tick 20/s, comandos, minerador/esteira/fundição/baú, save) + 7 testes | ✅ | Simulation/ |
| Projeto Unity 6.3 URP + MCP | ✅ | Unity/, .mcp.json |

## Fase 1 — Andar no terreno real (D13 passo 1) ✅ jogável · ajustes no backlog
| Item | Status |
|---|---|
| Pipeline do terreno real (HiRISE/CTX/MOLA), 28×25 km | ✅ |
| Streaming, horizonte, fundo, floating origin, limite do mapa, céu e névoa | ✅ |
| Jogador 1ª pessoa (andar, correr, voo de teste) | ✅ |
| Ajustes finos de relevo (mais suavizações/platôs, mesas de Gale, emendas CTX) | 🔶 contínuo |
| **Edições D15/D16** (Variante A + corredor, canyon diagonal, poços, mesas, base nivelada, trilha do Mirante, início no pad) — regeneradas e no Unity | ✅ 26/09 |
| Mesas ~2× mais altas com paredão e topo plano (as 11) | ✅ 26/09 |
| Marcadores de marcos no Unity (`marcos.json`, tecla M) — **provisórios**, saem quando as estruturas existirem | ✅ 26/09 |
| **Cavernas** como malhas (entrada + interior modular/cena aditiva) + **Terrain Holes** por editor script, reaplicados a cada import; 1º protótipo: Abrigo do Terraço (#37, tutorial) | ⬜ |
| Campos de pedras da base (pad só cascalho, normal na zona, denso na transição e no pé da Mesa do Terraço) | ⬜ |
| Aviso "sinal da base fraco" desligado a menos de 2 km da antena do Mirante | ✅ 26/09 |
| **Texturas do terreno** (MicroSplat Core + módulo URP 6.3, paleta D12, pintura por inclinação/altura) | ⬜ |
| Pedras e detalhes espalhados (Poly Haven CC0, espalhamento por script) | ⬜ |
| Água de verdade (shader, reflexo do céu certo) | ⬜ |
| Teste de desempenho do streaming em movimento (rover-speed) | ⬜ |

## Fase 2 — Fábrica com cubos (D13 passo 2)
Já existe a lógica em `Simulation/`; falta a ponte com o Unity.
| Item | Status |
|---|---|
| Ponte Simulation ↔ Unity (host local, tick 20/s, Unity só lê estado e envia comandos) | ✅ 26/09 |
| Coletar à mão (minério → inventário) | ✅ 26/09 |
| Colocar/girar/remover minerador, esteira, fundição, baú (cubos) | ⬜ |
| Itens visíveis nas esteiras (arrays, sem objeto por item) | ⬜ |
| Grade de construção sobre o terreno real (célula da simulação ↔ posição no mundo) | ⬜ |
| 📝 **Recursos de Marte** (lista final do MVP: gelo/regolito/ferro/sílica "a definir") | 📝 D13 |

## Fase 3 — Fundações (D13 passo 3, D14 camada 1)
| Item | Status |
|---|---|
| Fundações auto-niveladoras (pernas até o chão) | ⬜ |
| Overlay de inclinação verde/amarelo/vermelho (faixas em `Data/`) | ⬜ |

## Fase 4 — Sobrevivência e ambiente (D13 passo 4, D10)
| Item | Status |
|---|---|
| Traje: O₂ e energia, recarga na base/veículo/posto | ⬜ |
| Morte → reaparece na base perdendo o inventário | ⬜ |
| Energia solar | ⬜ |
| 1 tempestade de poeira (menos sol, visibilidade, previsão) | ⬜ |
| HUD do traje (inclui o aviso de "sinal da base" do limite do mapa) | ⬜ |

## Fase 5 — Cadeia até o domo e colonos (D13 passo 5)
| Item | Status |
|---|---|
| 5–6 máquinas + 1 cadeia completa até o domo | ⬜ |
| 1 domo + 5 colonos como números (necessidades, vagas) | ⬜ |
| 1 medidor de terraformação (sem visual) | ⬜ |
| Rover simples (3ª pessoa) | ⬜ |
| 📝 **Cadeias de produção e lista de peças** | 📝 D4/D11 |
| 📝 **Suprimentos da Terra** (referência Surviving Mars) | 📝 D11 |

## Fase 6 — Save/load (D13 passo 6)
| Item | Status |
|---|---|
| Save/load do estado da simulação (já existe em `Simulation/`) + posição do jogador + edições de terreno | ⬜ |

## Fase 7 — Arte básica (D13 passo 7)
| Item | Status |
|---|---|
| 📝 **Art bible** (paleta D12, referências `referencias/estilo/`) | 📝 D12 |
| Modelos básicos de máquinas, domo, traje (braços + ferramenta) | 🔶 27/09: astronauta 3D (Meshy + rig no Blender), corpo inteiro em 1ª pessoa, animações do Mixamo |

## Sessões de design pendentes
Ordem sugerida pelo que bloqueia a implementação primeiro:
1. **Recursos de Marte** — bloqueia a fase 2 (dá pra começar com os placeholders de `Data/`). Base: `referencias/recursos-marte-pesquisa.md`.
2. **Cadeias de produção e lista de peças** — bloqueia a fase 5.
3. **Suprimentos da Terra** — fase 5.
4. **Pesquisa / árvore de tecnologia** — pós-MVP (no MVP basta a cadeia até o domo).
5. **Terraformação (ciência e medidores)** — MVP só precisa de 1 medidor.
6. **História** — importante para a demo (crítica ao 687 Days on Mars), não bloqueia código.
7. **Art bible** — antes da fase 7.
8. **Nome do jogo** — candidatos citados: Solum Mars / New Mars / Terra Mars.

## Sessões de design novas (D17, 25/09/2026)
- 📝 **Sistema de construção por planta** (holograma no chão; jogador ou robôs completam).
- 📝 **Colônia leve** (indicador 🟢🟡🔴 por domo, bônus em vez de punição).
- 📝 **Revisão da D10** (morte/volta pra Terra mais sutil ou sem).
- 📝 **Cruzar** lista de desejos + validação (D17) com o [catálogo de materiais](design/catalogo-materiais.md) → lista final de materiais.

## Fila de modelagem (Blender, 10/12/2026)
| Ordem | O que | Status |
|---|---|---|
| 1 | Módulo pequeno da base (v5 aceita, melhorias no backlog) | ✅ |
| 2 | Kit de corredores (tubos, rampa, hubs, antepara, câmara de ar) + montagem de teste | ✅ v4 (8/8 encaixes) |
| 3 | Móveis modulares (1º conjunto de 8) | ✅ v4 (pendente: decisões porta→parede e costas retas) |
| 4 | **Máquinas do MVP** (minerador, sinterizadora, forno de redução, montadora, MOXIE, Sabatier) + fundação 4×4, poste, **tubo de transporte fino ~0,8 m** com janelas e itens flutuando — conceitos `design/fabrica/conceitos-v2/` | ✅ v4 (56 encaixes no pátio) |
| 5 | **Veículos** (D23, conceitos aprovados `design/veiculos/conceitos-v1/`): robôs auxiliares, rover aberto, minerador autônomo, rover pressurizado (suitport + acoplamento), caminhão, trator, poste de recarga | ✅ v5 (acoplamento 0,000 mm) |
| 6 | Texturas de todas as peças juntas (desgaste, poeira) — etapa separada, depois da modelagem | ⬜ |

> **Autorização do Caio (10/12/2026):** quando a **última modelagem da fila (item 5, veículos)** terminar, o Claude **commita e dá push de tudo** no GitHub (atualizações, imagens, renders, modelos, scripts e documentos) **sem precisar pedir de novo**. Vale só para esse momento (fim da fila); fora disso continua a regra do CLAUDE.md (pedir antes).

## Pendências técnicas soltas
- CPU-Z no PC Xeon (D6) → decidir upgrade de RAM.
- Emendas dos DTMs CTX do catálogo (linhas retas fracas no norte/nordeste).
- Plugin oficial `unity-agent-plugin` (opcional).
- ~~Git: autor e acesso da conta CaioAlexandreps02 nesta máquina~~ ✅ (chave `id_ed25519_caio`, ver CLAUDE.md).

## Backlog do mapa (ajustes contínuos)
Entra quando fizer sentido jogando, sem travar as fatias acima.
- **Texturas do terreno** (MicroSplat, rocha pintada por inclinação) — é o que mais falta para mesas, canyon e paredões "lerem" como tal.
- Sombras longas (distância de sombra do URP) e iluminação.
- Pedras espalhadas (campos da base D16, Poly Haven CC0).
- Cavernas como malhas + Terrain Holes (1º: Abrigo do Terraço, tutorial) e estruturas dos marcos no lugar dos marcadores.
- Água de verdade (reflexo do céu certo).
- Ajustes de altura: Grande Mesa do Leste (~880 m no jogo) e Mesa-ilha (subiu pouco); testar exagero vertical 1,5×.
- Emendas dos DTMs CTX do catálogo (linhas retas fracas no norte/nordeste).
- Teste de desempenho do streaming em alta velocidade (rover).
