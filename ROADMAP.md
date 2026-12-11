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
| 6b | **Início do jogo** (D29/D33): só o MOXIE montado + cápsula de entrega com os materiais e o 1º robô | Primeiras peças para construir | 🔶 `Data/start.json` |
| 7a | 📝 **Energia** (painéis, baterias, postes, consumo, dia/noite) — [design/energia.md](design/energia.md) | Toda máquina depende disso | 🔶 11/12: design fechado (D34) e simulação pronta (`Data/power.json`, 62 testes); modelos do painel fixo, rastreador e bateria prontos; Unity: Sol pelo relógio, HUD de energia, rastreador e bateria animados (escrito sem Unity — **testar no Xeon**); falta quadro de energia no PAD |
| 7 | 📝 **Mini-sessão: construção por planta, versão MVP** (D17) + **modo construção** (holograma, girar, colocar, remover; gasta itens) | Liga o inventário à fábrica | 🔶 10/12: construção livre pelo PAD (holograma, giro, encaixe dos módulos/corredores, desmontar, custos) e base inicial montada no mapa; falta spec com critérios de aceite, fundações e a ligação com as máquinas |
| 8 | **Máquinas e itens visíveis**: minerador → tubo de cápsulas → forno → depósito, com taxa e aviso de gargalo | "Fábricas que você vê e entende" | 🔶 11/12 (D36/D37): simulação pronta e testada (máquinas, portas, tubos com fila, conector, à mão, receita, kit de melhoria, Fabricador com fila, pilhas no chão, save; 76 testes); Unity escrito sem Unity — painel (E), luz + holograma, itens reais nos tubos, fila do Fabricador no PAD: **testar no Xeon** ([Unity/README.md](Unity/README.md) "Montar a primeira linha"). Falta: canos (fluidos), consumo de 10% parado, aglomerado finito no depósito |
| 9 | **Salvar/carregar** (F5/F9): simulação + jogador | Protege os testes | ⬜ |

### Depois da Fatia 1 (ordem sugerida)
1. **Fatia 2 — Fundações e terreno irregular** (D14 camada 1): fundações auto-niveladoras + overlay de inclinação.
2. **Fatia 3 — Sobreviver lá fora** (D10, revisar antes — ver D17): traje com O₂/energia, 1 tempestade de poeira, HUD do traje.
3. **Fatia 4 — Base autossustentável** (D13 revisada): água, O₂ e metano por canos (D31), Reator de metano, Montadora, pesquisa (D28), 1ª janela de foguete (D30), **aquecedor de metano** + 1 medidor de terraformação = fim do MVP.
   Domo e colonos vêm depois do MVP (D26).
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
| **Texturas do terreno** (caminho grátis: shader `Marte/Terrain`, paleta D12, pintura por inclinação/altura; MicroSplat como 2ª opção) | 🟡 escrito 11/12, testar no Xeon |
| **Cenário "hud_B"** (Caio): mesas em camadas fora da área jogável (`estratos.py`), fundo a 50 m, shader `Marte/Mountains` no horizonte/fundo, céu com nuvens e sol enevoado, névoa por distância e altura, pós quente — menu **Marte → Visual → Apply Mars Look** | 🟡 escrito 11/12 sem Unity, preview no Blender (`design/cenario/preview/`); regerar terreno + testar no Xeon |
| Pedras e detalhes espalhados (Poly Haven CC0, espalhamento por script) — **ainda não existe nenhum espalhamento no Unity**; é o que mais falta para o chão da referência hud_B (pedras densas no pé das encostas) | ⬜ |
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
| Recursos do MVP: solo marciano, basalto, minério de ferro, água, O₂, metano | ✅ D13/D31 |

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
| Máquinas do MVP + cadeia até o aquecedor de metano (D13 revisada) | ⬜ |
| ~~1 domo + 5 colonos~~ → pós-MVP (D26) | — |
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
1. ~~Recursos de Marte~~ → lista do MVP fechada (D13 revisada, D26, D29, D31). **Energia** é a sessão atual ([design/energia.md](design/energia.md)).
2. **Cadeias de produção e lista de peças** — bloqueia a fase 5.
3. **Suprimentos da Terra** — fase 5.
4. **Pesquisa / árvore de tecnologia** — pós-MVP (no MVP basta a cadeia até o domo).
5. **Terraformação (ciência e medidores)** — MVP só precisa de 1 medidor.
6. **História** — importante para a demo (crítica ao 687 Days on Mars), não bloqueia código.
7. **Art bible** — antes da fase 7.
8. **Nome do jogo** — candidatos citados: Solum Mars / New Mars / Terra Mars.

### Modelagem pendente (D27/D29, 11/12/2026)
- ✅ **Robô único** (D39, substitui o multitarefa + carga pesada), **estação de recarga de parede** e fundação de parede
  (11/12/2026; FBX + máscara + miniatura, testar no Xeon). **No jogo (D40):** o `robot_multi` é o único robô (catálogo
  e base inicial; saíram `robot_arm`/`robot_cleaner` e os FBX antigos); `RobotView` com esteiras, cintura, braços,
  cabeça e troca de ferramenta — testar no Xeon ([Unity/README.md](Unity/README.md)).
- **Módulo de garagem** (D27) e tirar o colar de acoplamento do rover pressurizado.
- ✅ **Bancada de mecânico + porta-malas + vida dos veículos** (D39, 11/12/2026; simulação testada, Unity a testar no Xeon). Pendente: rebocar veículo quebrado longe da garagem, dano por outras fontes (meteorito, desgaste).
- **Computador de comando** (móvel; controla Terra/foguetes, D30), **foguete** (✅ v12 em 11/12), **cápsula de suprimentos** e **pad de pouso com controle**.

## Sessões de design novas (D17, 25/09/2026)

- **Animações dos modelos (pedido do Caio, 11/12/2026):** conversar sobre como animar as peças modeladas (broca do
  minerador, braços da montadora, cabeça do Fabricador, rodas/braços/lâmina dos veículos, portas, bandejas do tubo,
  esteira do trator no shader) — o que é animação no Blender e o que é código no Unity.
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
| 6a | Texturas, parte Blender (D25): UV de todas as peças + bake das máscaras (oclusão, bordas, cavidades) — `design/texturas/README.md` | ✅ 39 peças (UV0 caixa 1 m, UV1 atlas, máscara RGBA; FBX idênticos fora as UVs) |
| 6b | Texturas, parte Unity (D25): materiais compartilhados + shader de desgaste/poeira/soterramento (testar no Xeon) | 🟡 shader `Marte/Kit` + `Marte → Visual → Setup Kit Materials` escritos (11/12), falta compilar/ajustar no Xeon; soterramento e poeira dinâmica (`_MarteDust`) ainda sem código que mexa |
| 7 | **Peças aprovadas de 11/12:** rover pressurizado v2, depósitos v4 (13 minerais), cápsula de suprimentos, pad de pouso com pilar, computador de comando, tijolo marciano 3D | ✅ FBX + máscara + miniatura (testar no Xeon) |
| 8 | Robô único (D39, conceito `design/veiculos/robo-unico-v1/`) + estação de recarga de parede + fundação de parede | ✅ v3 (`robos.py`: robô 8k tris com cintura/cabeça/braços/3 ferramentas, plugue a 0 mm da tomada; FBX + máscara + miniatura; testar no Xeon) |
| 10 | Canos de fluido (reto, curva, T, válvula, suporte, passagem de parede), tanque de fluido e conector do tubo — conceito `design/fabrica/fluidos-v1/` | ✅ v3 (`logistica.py`; faixas em `M_FluidBand` tingidas pelo Unity; conector bate com as `ports`; FBX + máscara + miniatura; testar no Xeon) |
| 9 | Foguete de carga (D30/D38), conceito provisório `design/veiculos/foguete-v4/` | ✅ v12 (`pouso.py`): foguete 18,5k tris com baía embutida no casco inferior (engates a 8,6 m) + suporte de serviço com braço umbilical no pad (entradas a 1,0 m); testar no Xeon |

> **Autorização do Caio (10/12/2026):** quando a **última modelagem da fila (item 5, veículos)** terminar, o Claude **commita e dá push de tudo** no GitHub (atualizações, imagens, renders, modelos, scripts e documentos) **sem precisar pedir de novo**. Vale só para esse momento (fim da fila); fora disso continua a regra do CLAUDE.md (pedir antes).

## Pendências técnicas soltas
- CPU-Z no PC Xeon (D6) → decidir upgrade de RAM.
- Emendas dos DTMs CTX do catálogo (linhas retas fracas no norte/nordeste).
- Plugin oficial `unity-agent-plugin` (opcional).
- ~~Git: autor e acesso da conta CaioAlexandreps02 nesta máquina~~ ✅ (chave `id_ed25519_caio`, ver CLAUDE.md).

## Backlog do mapa (ajustes contínuos)
Entra quando fizer sentido jogando, sem travar as fatias acima.
- **Texturas do terreno** (rocha pintada por inclinação) — 🟡 shader grátis `Marte/Terrain` escrito (11/12), falta testar no Xeon; MicroSplat como 2ª opção.
- Sombras longas (distância de sombra do URP) e iluminação. 🟡 script pronto (`Marte → Visual → Setup Lighting and Post-processing`, 11/12), falta testar e ajustar no Xeon.
- Pedras espalhadas (campos da base D16, Poly Haven CC0). Próximo passo do cenário hud_B: espalhar por script nos tiles
  carregados (densidade maior onde a inclinação cresce e no pé das mesas, tamanho variando 0,1–2 m), como o preview
  do Blender (`ferramentas/blender/preview_cenario.py → pedras`).
- Cenário hud_B, ajustes depois de ver no jogo: `mapa.json → estratos` (degrau, exagero, variação) e as propriedades de
  `MarsMountains.mat`/`MarsSky.mat`; se o fundo a 50 m pesar, voltar `espacamento_m` a 100 (paredões ficam moles).
- Cavernas como malhas + Terrain Holes (1º: Abrigo do Terraço, tutorial) e estruturas dos marcos no lugar dos marcadores.
- Água de verdade (reflexo do céu certo).
- Ajustes de altura: Grande Mesa do Leste (~880 m no jogo) e Mesa-ilha (subiu pouco); testar exagero vertical 1,5×.
- Emendas dos DTMs CTX do catálogo (linhas retas fracas no norte/nordeste).
- Teste de desempenho do streaming em alta velocidade (rover).

### Próximo depois das máquinas funcionando (D36)
- Animações leves das máquinas (fim da D36): separar broca/ventoinha/braços no Blender + componente de animação por nome de peça no Unity.
- **Fila de modelagem (11/12):** ✅ robô único + estação de recarga de parede (fundação de parede sem mudança);
  ✅ canos e tanque (fluidos-v1); ✅ conector de tubo; ✅ extrator de umidade v2 "domo coletor" (`extrator_umidade_domo`; **construível** como `moisture_extractor_dome`,
  mesmos dados do v1, animado e lado a lado na vitrine do basalto — o Caio escolhe entre v1 e v2, D40).
  Falta a lógica dos canos na simulação (D35) e o Unity tingir `M_FluidBand` pela rede.

### Energia por cabo (D40, 11/12/2026)
- ✅ Cobre (minério, lingote, cabo empilhável), 3 depósitos perto da base, receitas no Forno/Montadora/Fabricador.
- ✅ Redes por fundações encostadas + cabos (`ConnectCable`/`RemoveCable`), vitrine com cabos, testes.
- ✅ **Condução definitiva (D42):** só a base encaixada conduz (+ móveis dentro); fundações não; vitrine toda por cabo.
  🟡 testar no Xeon (encaixe real da base × `baseM`).
- ✅ Barra de ferramentas à direita (4 espaços) + ferramenta Cabo + cabos em catenária. 🟡 testar no Xeon.
- ✅ Barra de itens de 8 embaixo (versão B, D42): `Player.Hotbar` + `SetHotbarSlot`, `ItemBar` (5–0, `-`, `=`), arrastar
  do PAD. 🟡 testar no Xeon. Usar o item fica para os consumíveis.
- Pendente: empties `Socket_Power` nos modelos (hoje o topo do modelo), ícones finais do cobre (Codex), cabo de
  alumínio no meio do jogo, "Pôr na barra" no menu do botão direito (hoje o direito divide a pilha).
