# Histórico de sessões

> O que foi feito em cada sessão de trabalho, em ordem. Decisões ficam em [DECISOES.md](DECISOES.md); pesquisa em
> [CONHECIMENTO.md](CONHECIMENTO.md); próximos passos em [ROADMAP.md](ROADMAP.md).

## 24/09/2026 — Unity, MCP e terreno jogável

### Ambiente
- Removido o Unreal Engine 5.8 do PC (~37 GB: `D:\Epic Games\UE_5.8`, caches em AppData/ProgramData e a pasta
  "Unreal Projects"). O Epic Games Launcher foi mantido.
- Instalado o **Unity Hub** e o **Unity 6.3 LTS (6000.3.25f1)** com Visual Studio Community 2026, sem módulos de
  outras plataformas (jogo é PC). Editor em `D:\Epic Games\Editor\6000.3.25f1` (local padrão escolhido pelo Hub).
- Criado o projeto **`Unity/`** (template Universal 3D / URP) dentro do repositório, com o **Unity CLI** ativado.
- Instalado o **`uv`** (winget) e configurado o **MCP `CoplayDev/unity-mcp`** v10.2.0 em modo **stdio**
  (`.mcp.json`), com **telemetria desligada** nos dois lados (Unity: `EditorPrefs`; servidor: `DISABLE_TELEMETRY=1`).
  O modo HTTP do assistente do pacote falhou (chama `uv --from` em vez de `uvx`) — stdio resolve.
- O plugin oficial `unity-agent-plugin` **não** foi instalado (não era necessário ainda).

### Terreno (pipeline em `ferramentas/terreno/`)
1. Gerado o 8×8 km original e importado no Unity; jogador em 1ª pessoa no ponto de início.
2. Mapa ampliado para **16×16**, depois **25×25** (crescendo para nordeste) e por fim **28×25 km** (3 km a menos
   a oeste, 6 km a mais a leste). O script passou a processar em **faixas de 1 km** (grade em disco), a juntar
   **HiRISE 1 m + mosaico CTX 20 m + DTMs CTX do catálogo USGS** (com correção de desvio vertical de cada um) e a
   ler tudo de `mapa.json` / `edicoes.json`.
3. **Nível da água** baixado de −2530 para **−2560 m** (lago de ~24% para ~15% do mapa).
4. **Edições à mão** (`edicoes.json`, em coordenadas de referência fixas):
   - platô da base inicial (raio 300 m, borda irregular);
   - suavização "planície norte do lago" (ondulação a 30%);
   - **canyon norte**: vale real das Hephaestus Fossae (HiRISE 1 m, CC0), 10 km, ~300 m de profundidade no jogo.
5. **Área jogável** em polígono (`mapa.json`): limite no meio da subida da borda da cratera (oeste) e na beirada sul
   do canyon (norte); o resto é só visual.
6. **Terreno de fundo** (`exportar_fundo.py`): 100×100 km só visual (CTX perto, **MOLA 463 m** longe), com a
   cratera de Jezero inteira visível.

### Unity (`Unity/Assets/`)
- `FirstPersonController`: andar, correr (Shift, 60 m/s para teste) e **modo voo (F)** para explorar o mapa.
- **Streaming de terreno** (`TerrainStreamer`): tiles completos num raio de 2,5 km com carregamento antecipado;
  **horizonte** de baixa resolução do mapa inteiro; **fundo** além do mapa; tudo aparece também na aba Scene.
- **Floating origin** (mundo recentraliza a cada 1 km), **limite do mapa** com aviso "sinal da base fraco",
  **céu caramelo** (shader próprio) e **névoa de poeira** na paleta do D12.
- Editor scripts: `Marte → Terrain → Import Jezero`, `Import Backdrop Only`, `Render Stamp Previews` e
  `Marte → Scene → Setup World, Water and Player`.

### Design
- **D14 — Nivelamento de terreno** (fundações auto-niveladoras no MVP, terraplanagem que gera regolito, drone depois),
  com documento em `design/mecanica-nivelamento-terreno.md`.
- D8 atualizado várias vezes: tamanho 28×25, água, canyon, mundo sem fim visível, direção "mapa grande = espaço de
  construção; recursos raros longe".

### Pendências conhecidas (terreno)
- Linhas retas fracas onde termina cada DTM CTX do catálogo (norte/nordeste) — suavizar a emenda.
- Paredão sul do canyon com triângulos de interpolação do DTM — disfarçar com textura/ruído.
- **Canyon ainda não impressiona visto do chão:** sem textura de rocha nas partes íngremes e sem sombras longas, o paredão de ~300 m parece encosta lisa → resolver na etapa de texturas (pintura por inclinação) e sombras. O limite jogável acompanha a beirada a ~25 m (33 pontos).
- Água ainda reflete o céu azul antigo; aviso do limite é provisório (OnGUI).
- Streaming não foi testado em alta velocidade com o editor em foco (só a largada).
- 14% (16×16) / ~67% (28×25) do mapa vem de dado de 20 m: mais liso, sem pedras pequenas.
- Git: criada a chave `~/.ssh/id_ed25519_caio` (conta CaioAlexandreps02) e enviados os commits; o `origin` local
  continua sem URL (ver CLAUDE.md → Git). Release com o zip do mapa: pendente.

## 25/09/2026 — Marcos, cavernas e base no centro (design + pipeline)

### Design
- **Recursos (continuação):** a água segue em duas frentes (hidrogênio da Terra + CO₂ → Sabatier; **gelo escondido em
  cavernas** [JOGO]) e os metais ganharam direção (magnésio da olivina/serpentina, aço = ferro + carbono dos
  carbonatos). Isso virou critério para os marcos: cavernas de gelo, carbonatos, meteoritos ferrosos, olivina em Séítah.
- **D15 — Marcos, área jogável e canyon** ([proposta](design/proposta-marcos-e-cavernas.md), imagens 12–16): lugares reais
  de Jezero localizados pelos waypoints do Perseverance/Ingenuity e pelo DTM CTX (Kodiak, Belva, Three Forks, Séítah,
  Cheyava Falls…); área jogável **Variante A "Delta + Leste"** (~338 km²); canyon das Hephaestus Fossae na **diagonal
  da planície leste** + cadeia de **poços de colapso**; **35 marcos** (5 mesas reais achadas no DTM, 10 cavernas de tipos
  diferentes); **Mirante da Sentinela** no cume da borda oeste com trilha de 3,3 km pela crista norte (rota de menor custo).
- **D16 — Base no centro, B2 "Terraço do Lago"** (imagens 17–19): zona de 4,1 km² aplainada com um tipo novo de edição,
  **Mesa do Terraço** reforçada (+45 m), início no pad de pouso, **Abrigo do Terraço** como caverna-tutorial nova; a base
  antiga vira o pouso de uma missão anterior.

### Pipeline do terreno (`ferramentas/terreno/`, ainda não regenerado)
- `mapa.json`: polígono Variante A + corredor de 300 m da trilha e círculo no cume; `inicio_km` exato no pad
  (14,25; 13,50) — o exportador não procura mais o início no fundo do lago. Tiles continuam **28×25**.
- `edicoes.json`: canyon movido; tipos novos **`nivelamentos`**, **`mesas`** (stamp da Kodiak do CTX), **`pocos`**,
  **`trilhas`**; platôs do pad e do cume com `altura_m: null` (mediana do terreno já editado); ordem de aplicação única
  em `aplicar_edicoes`. Autoverificação (`verificar_edicoes`) vai para `metadata.json`.
- Canyon processado em faixas (a diagonal cobre ~7×7 km) e com cache pelo nome da fonte.
- `marcos.json`: 41 marcos (37 numerados + base, início, início da trilha, pouso da missão anterior) para o Unity.
- `preview_edicoes.py`: aplica tudo com as mesmas funções sobre o CTX 20 m (roda sem os tiles) → imagens 20–22.
  Resultado no CTX: base com inclinação mediana **0,9° no jogo**, chão ≥ **62,6 m** acima da água; Mesa do Terraço
  −2449 → −2404 m (+45 m); trilha com máximo de **24°** no jogo (antes 33°), corte máximo 3,6 m.

### Pendências
- **No PC Xeon:** renomear `cache/stamp_canyon_norte.*` → `stamp_DTEEC_069071_2020_063847_2020_A01.*` (evita baixar 94 MB), regenerar (`exportar_heightmap.py`, `exportar_fundo.py`), conferir `verificacao_edicoes` e reimportar
  no Unity (Import Jezero + Setup World). Conferir a trilha no HiRISE (crista estreita) e o aviso de sinal no corredor.
- O canto oeste (bolsão de Cheyava Falls em x = 3,2 km e o cume em x = 3,8 km) fica a < 1 km da borda dos tiles:
  se a vista do Mirante para oeste parecer cortada, crescer o mapa 1–2 km para oeste.

### Design — funcionalidades (tarde de 25/09/2026)
- Método de oferta × demanda: [catálogo de materiais](design/catalogo-materiais.md) (86 matérias-primas, 62 refinados)
  × [lista de desejos](design/lista-desejos.md) (visão do Caio: quase tudo do Surviving Mars + fábrica leve do Satisfactory).
- Inventários completos: [Surviving Mars](design/referencia-surviving-mars.md) (279 itens) e
  [Satisfactory](design/referencia-satisfactory.md) (140 itens + alternativas de esteira).
- **D17:** 11 blocos validados com o critério extra da **vida real** ([validação](design/validacao-funcionalidades.md)).
  Destaques: tubo selado de cápsulas como "esteira", colônia leve, domos de gelo, janelas de lançamento, ciclo do
  hidrogênio, rovers elétricos, estações do ano, Limite de Armstrong, cavernas só para explorar.
- Próximo: cruzar desejos × materiais; sessões novas (construção por planta, colônia leve, revisão D10).

## 26/09/2026 — Mapa com os marcos (D15/D16) no Unity

- Local atualizado com o GitHub (commits `7cb0c6a` D15/D16 e `65916de` D17, feitos em outra sessão).
- Terreno **regenerado** com todas as edições novas: base central nivelada (inclinação mediana 0,8° no jogo, 62 m
  acima da água), pad de pouso, Mesa do Terraço +45 m, Pico Farol, Mesas Estratificadas, 4 poços de colapso, canyon
  das Fossas de Hefesto na diagonal (6,4 km), Trilha do Mirante (3,2 km, máx. 23,6° no jogo) e cume do Mirante.
  Cache do stamp do canyon renomeado para o nome da fonte.
- Unity: nova área jogável (55 pontos, com o corredor da trilha); **início no pad olhando para a Mesa do Terraço**;
  **41 marcos** do `marcos.json` com poste e nome na tela (tecla M); aviso de sinal desligado perto da antena do
  Mirante; olhos da câmera de 1,60 para **1,75 m** (o Caio achou a visão baixa).
- **Correção:** a montagem da cena por script não marcava a cena como alterada, então "salvar" era ignorado e a cena
  no Git estava desatualizada desde 24/09 22:50. `JezeroSceneSetup` agora marca a cena; cena salva de novo.
- Pendente: cavernas, destroços, estação, drone etc. ainda são só marcadores (precisam de modelo); ver ROADMAP.
- **Mesas ~2× mais altas** (pedido do Caio): as 11 mesas com `multiplicar_relevo` 2 e `paredao` 0,7 (paredão + topo
  plano + talude); as 6 reais usam a própria forma (`forma_propria`). Mesa do Terraço: cume −2448,8 → −2320,3 m
  (~+420 m sobre a base no jogo); Grande Mesa do Leste +249 m (~880 m no jogo). Marcadores registrados como
  **provisórios** (D16).
- **Mudança de foco (Caio):** o mapa fica "bom o suficiente" com ajustes contínuos; próximo marco é a
  **Fatia 1 — primeira fábrica funcionando** (ROADMAP).
- **D18** (tablet, inventário, coleta a laser, satélite) e **D19** (Fabricador com fila, base inicial dos robôs) decididos.
- **Começo do jogo em si (Fatia 1, passos 3 e 4):**
  - Simulação: **jogador** (entidade com ID) e **inventário de espaços com pilhas** (`Simulation/Inventory.cs`), comandos
    `AddPlayer`, `MoveSlot`, `GiveItems` (teste); `PickUpDrop` agora põe no inventário. `Data/items.json` ganhou nome e
    pilha; `Data/player.json` (12 espaços). 14 testes passando.
  - `dotnet build` copia a simulação para o Unity (`Plugins/Marte`, com System.Text.Json e dependências; o Unsafe
    precisa ir junto) e os dados para `StreamingAssets/Data`.
  - Unity: `SimulationHost` (tick 20/s, jogador local) e **tablet** em UI Toolkit (Tab; abas Inventário/Mapa/Traje/
    Construção; mover/juntar pilhas por clique; F2 = itens de teste). Testado em Play.
- **Coleta à mão (Fatia 1, passo 5):** simulação com teor (`Grade`), `StartCollect`/`StopCollect` e coleta por tick
  (`Data/collection.json`: 3 s / 2 s / 1,25 s por item para teor baixo/médio/alto; alcance 8 m), para ao encher o
  inventário; 23 testes. `Data/nodes.json` com 4 nós perto da base (coordenadas de referência). Unity: nós como rochas
  coloridas, **coletor a laser** (segurar o botão esquerdo), mira e status na HUD. `Run In Background` ligado no projeto.
- **Braços em 1ª pessoa (D7, provisórios):** `FirstPersonArms` monta os antebraços do traje com primitivas nas cores da
  D12 (luvas, faixa ciano, tablet no antebraço esquerdo, coletor na mão direita) e anima por código: balanço ao andar,
  respiração parada, braço direito mirando/tranco ao disparar, braço esquerdo levantando o tablet antes da tela abrir.
  Coleta mais bonita: raio pulsando, faíscas no ponto atingido e fragmentos da rocha voando até o coletor (coletor
  magnético, D18). Nós de recurso agora têm colisor no formato de cada pedra (o laser não "acerta o ar" mais).
- **Personagem 3D (astronauta):** imagem gerada por IA (4 vistas, prompt em `referencias/personagem/`) → modelo no
  Meshy (10,4 mil triângulos, texturas cor/normal/metal-rugosidade) → **rig feito no Blender** via Blender MCP
  (esqueleto humanoide de 30 ossos posicionado por análise da malha; pesos calculados numa cópia remalhada em voxels e
  transferidos, porque a malha da IA não é fechada) → FBX em `Unity/Assets/Art/Characters/Astronaut/`. Fonte em
  `arte/personagem/astronauta.blend`. Unity: `Marte → Characters → Setup Astronaut` configura Humanoid com mapa de ossos
  explícito, texturas e material URP Lit. Avatar válido. Blender 5.2 + MCP for Blender instalados neste PC.
- **Corpo inteiro em 1ª pessoa (D7 revista):** astronauta animado sob a câmera (`Player/Body`), capacete separado no
  Blender e desenhado só como sombra pro próprio jogador. Animator `Astronaut.controller` (parado → andar → correr por
  velocidade; pose parada tirada do 1º quadro de "Start Walking" até baixar um idle de verdade). 31 animações do Mixamo
  em `Art/Characters/Animations/Mixamo/` (importadas como Humanoid por `MixamoAnimationPostprocessor`). `FirstPersonArms`
  reescrito: IK leva a mão direita com o coletor à frente (dedos fechados no cabo), levanta o antebraço esquerdo com a
  placa do tablet virada pros olhos (cabeça inclina 30°), e na corrida as mãos "bombeiam" até a borda de baixo da tela.
  Olhando pra baixo, o corpo recua 12 cm pra gola não tapar a vista. Gravidade continua 9,81 (correção pra 3,71 depois).
- **Aba Mapa + satélite (Fatia 1, passo 6):** simulação com setores (`Data/satellite.json`: 500 células = 2 km,
  2 min por setor, fila de até 6), comandos `QueueScan`/`CancelScan`/`RevealSector`, varredura por tick, setores
  varridos no save; 7 testes novos (30 no total). `ferramentas/terreno/mapa_tablet.py` gera o relevo do tablet
  (`Unity/Assets/UI/Tablet/MapaRelevo.png`, 2048 px) e, com `--depositos`, 80 depósitos provisórios de ferro e regolito
  (semente fixa; área jogável, fora do lago, das encostas e do topo das mesas) em `Data/nodes.json`. Unity: `TabletMap`
  (setores clicáveis, zoom/arrastar, marcos, você, depósitos achados), `Waypoint` (destino com botão direito, ícone e
  distância na HUD), farol sobre depósitos descobertos, setor da base já varrido no início. Compilado em modo batch
  (`JezeroSceneSetup.SetupAndSaveBatch`); falta testar jogando.
- **Solo Marciano:** "Regolito" renomeado (id `martian_soil`); decidido que tem depósitos visíveis (mancha de solo,
  sem satélite) e vira **Concreto** num forno sem misturas (item `concrete` + receita provisória `make_concrete`).
  Descartados: água do solo, ferro do solo, "qualquer chão + rendimento por terreno".
- **Recursos e receitas v0** (`design/recursos-e-receitas-v0.md`): itens placa/viga/kit eletrônico, forno com receita
  escolhida (`SetRecipe`: ferro ou concreto), extrator com velocidade por teor, coleta à mão mais lenta, tubo 60/min,
  custos das construções em `buildings.json`, `fabricator.json` e `start.json`, tudo validado; 35 testes.

## 10/12/2026 — PAD (D20): protótipo aprovado e implementação no Unity

- **PAD desenhado com o Codex** (3 rodadas, prompts em `design/prototipos/pad/prompts-codex/`) e **aprovado pelo Caio → D20**:
  aparelho no antebraço com zoom, abas Inventário · Traje · Mapa · Construção, inventário de 24 espaços que cresce +6 por
  módulo de carga (2 encaixes), satélite por setores de 2×2 km.
- **Simulação:** comandos novos `SplitSlot`, `DropSlot` (pilha no chão na célula do jogador), `SetPlayerCell` (o Unity
  informa a célula; 1 célula = 1 m provisório), `EquipCargoModule`/`UnequipCargoModule`, `SortInventory`, `ScanSector`
  (setores varridos e varredura em andamento no estado salvo). Dados: `player.json` (24 + 6×2), item `cargo_module`,
  `category`/`description`/`usedIn` nos itens, `satellite.json`, `suit.json`, catálogo do PAD em `buildings.json`
  (nomes, categorias, custos, máquinas futuras sem `type`). **22 testes passando.**
- **Unity:** `Tablet.uxml/.uss` refeitos no visual aprovado; `TabletController` dividido em 5 arquivos (um por aba);
  imagens geradas do protótipo por `ferramentas/ui/gerar_imagens_pad.py` (Chrome headless) em `Assets/UI/Tablet/Images/`.
- **Não testado no Unity** (este PC não tem Unity): testar no PC Xeon com o checklist de
  `design/ui-tablet-traje-inventario.md`.

### Design visual e modelagem (tarde/noite de 10/12/2026)
- **Materiais:** 23 matérias-primas com ícone de inventário + 3D na bancada (Codex) em `design/materiais/`. Gases em cilindro, líquidos em tanque com visor; Solo marciano e Basalto separados.
- **D21 — Bases modulares:** encaixe estilo Subnautica; visual v3 = **módulos redondos opacos** (não chamar de "domos" — domos são as estruturas grandes futuras) + **corredores-tubo** com hubs; acabamento industrial amarelo-laranja das referências A-07 do Caio; interior em fatias, mezanino, pré-montados, plantação; corredores com peças fixas, rampa, anteparas.
- **D22 — Máquinas:** fundações 4×4 (pernas auto-niveladoras no chão), tubo de transporte fino ~0,8 m de metal com janelas e itens flutuando (maglev), portas azul=entrada/laranja=saída, energia por fundações + postes.
- **D23 — Veículos:** robôs auxiliares, rover aberto (vem no kit), minerador autônomo (ref. MR-01), rover pressurizado com suitport e acoplamento na base, caminhão, trator, poste de recarga; física arcade com 0,38 g.
- **Blender 5.3.1 instalado** neste PC; regras no CLAUDE.md: render na GPU (OptiX, GTX 1660), FBX para o Unity só na versão final.
- **Fila de modelagem concluída (itens 1–5):** módulo pequeno (v5), corredores (v4, 8/8 encaixes), móveis (v4, encaixe em fatias com folga de 0,3–4 mm), máquinas (v4, 56 encaixes), veículos (v5, acoplamento exato). FBX em `Unity/Assets/Art/{Base,Fabrica,Veiculos}/`, scripts em `ferramentas/blender/`, renders em `design/*/modelos/` (JPG no repo).
- **Pendente:** decisões dos móveis (porta sem corredor vira parede; móveis retos na frente com encaixe curvo escondido); ajustes do módulo (pernas/anéis entrando na sala); texturas (item 6); importar os FBX no Unity (PC Xeon: marcar Bake Axis Conversion).

## 10/12/2026 — Junção do PC Xeon (trabalho de 26–27/09) com o GitHub (PAD, D20–D23)

- Os dois PCs tinham trabalhado separados a partir do mesmo commit. **Nada foi descartado**: o trabalho do Xeon ficou
  salvo na branch `xeon-27-09` e foi juntado ao `main`.
- **Escolhas da junção:** PAD (D20) é o tablet oficial — o tablet antigo do Xeon (`TabletMap`, `MapaRelevo.png`) saiu
  do projeto (continua no histórico do Git); dele vieram para o PAD a **fila do satélite** (`CancelScan`, "um setor por
  vez + fila"), os **depósitos** no mapa (ferro depois da varredura, solo marciano sempre) e o **destino** (botão
  direito → `Waypoint` na HUD). Satélite com os setores em km de referência do PAD. Inventário de 24 espaços (D20).
  "Regolito" → **Solo marciano** (`martian_soil`) também no catálogo do PAD. Custos das 4 máquinas da simulação = base
  v0; catálogo (máquinas futuras) mantido. Forno com duas receitas (lingote, concreto); a Sinterizadora segue no
  catálogo — decidir depois se o concreto sai dela ou do forno.
- **D20 do Xeon (barra de ferramentas + projetor) renumerada para D24.**
- Células da simulação = 4 m (`SimGrid`) também para descartar itens no chão (`SyncPlayerCell`).
- Testes unidos: **38 passando**.
