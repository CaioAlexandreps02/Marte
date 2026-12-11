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
- **Construção pelo PAD (primeira versão, D24) + modelos no mapa (10/12):** simulação com `Structure` (posição livre
  em mm, giro em décimos de grau), comandos `PlaceStructure` (paga o custo do inventário), `RemoveStructure` (devolve)
  e `SpawnStructure` (base inicial, sem custo); 5 testes novos (43). Catálogo (`buildings.json`) com `model` para os
  kits do Blender (máquinas, fundação, tubo de cápsulas, módulo, corredores, hubs, câmara de ar, antepara, móveis,
  veículos, robôs, poste de recarga) e custos provisórios. `start.json → structures`: base que os robôs já montaram
  perto do pad (módulo + câmara de ar, Fabricador, Forno, Depósito, poste, poste de recarga, rover aberto, 2 robôs);
  a carga do pouso (`baseBox`) vai para o inventário até existir a caixa da base. Unity: `Marte → Build → Setup Build
  Models` (Bake Axis Conversion + `Art/BuildModels.asset`), `StructureViews` (modelos com colisor), `BuildMode`
  (holograma verde/vermelho, roda gira 15° / Alt 1°, **encaixe automático pelos Socket_ das peças da base**, Ctrl
  desliga; clique constrói e continua; botão direito/Esc sai; **X desmonta** o que estiver na mira). Ainda sem função de
  fábrica (extrator/forno colocados assim são só estrutura — a ligação vem no passo 8).
- **Correções do modo construção e portas (10/12):** modelos do Blender ficavam deitados (o código sobrescrevia a
  rotação de importação) → cada estrutura agora é um "suporte" com posição/giro e o modelo dentro. Peças da base
  **1,3×** maiores (`scale` no catálogo; portas de ~2,4 m). Base inicial refeita com os encaixes medidos (câmara de ar
  na porta sul do módulo, virada pro pad). Encaixe procura o par de portas mais próximo (até 6 m). **Portas**
  (`Door`: `Porta_*` da câmara de ar e `Hatch_*` do módulo) abrem/fecham com o **botão direito** mirando nelas
  (deslizam pro lado; só apresentação por enquanto). Testado andando: sobe a escada, passa a porta e entra no módulo;
  porta fechada bloqueia. **Câmera ao correr:** a corrida inclina o tronco e a câmera ficava dentro da gola → o corpo
  agora se desloca para manter a cabeça sob a câmera (`FirstPersonArms.FollowHead`).
- **Portas e base (10/12, ajustes do Caio):** peças da base **1,6×** (portas ~3 m). Portas abrem **como porta normal**
  (dobradiça vertical no **lado direito**, ~100°): a externa da câmara de ar abre para a plataforma, a **escotilha abre
  para o lado do tubo**; continuam miráveis para **fechar com o botão direito**. **Escotilha sem corredor/câmara de ar
  encaixado não abre** (daria direto para fora). Braços: o "bombear" da corrida some ao olhar para baixo (ficava no
  meio da tela com o coletor apontando para cima).
- **Vedação automática da base (10/12, Caio):** a **câmara de ar é o conjunto porta + tubo de despressurização +
  escotilha interna** (do lado da base; abre com o botão direito quando encaixada). Passagens com peça encaixada ficam
  **abertas** (sem escotilha); ponto de encaixe livre (dá para fora) fica **fechado**: o módulo usa as próprias
  escotilhas, tubos e hubs ganham uma escotilha só do lado de fora (`StructureViews.UpdateSeals`, recalculado a cada
  peça construída/desmontada; reusa a malha da escotilha do módulo). Só a porta externa e a escotilha interna da
  câmara de ar abrem.
- **Câmara de ar com ciclo de verdade (10/12, Caio):** estado na simulação (`Structure.Air`: pressurizada →
  despressurizando → despressurizada → limpando a poeira → pressurizando), trava das duas portas (nunca abertas juntas),
  `OperateDoor` (porta pedida: abre se a pressão deixa; senão a câmara fecha a outra, cicla e abre), `CycleAirlock`
  (painel), `SetAirlockOccupant` (o Unity avisa quem está dentro). **Ciclo de 5 s** (`Data/airlock.json`); **começa
  sozinho** quando há alguém dentro e a porta por onde entrou fecha, e abre a outra porta no fim; **vazia por 10 s com
  porta aberta → fecha sozinha**; 51 testes. Unity: `AirlockView` (luz em cada porta vermelho/âmbar/verde, painel na
  parede, **jatos de ar mirando o traje** e poeira saindo dele na limpeza, névoa de ar no ciclo, status com pressão em
  kPa e segundos na HUD), escotilha interna **estilo ISS** (destrava tremendo, recua da vedação e desliza pela parede
  curva do módulo), anel de vedação nas emendas (`SealRing`), **F3 = construção livre** (teste) e a HUD lista os
  materiais que faltam.
- **Janelas e passagens (11/12, Caio):** vidro das janelas transparente (o `M_Glass` do Blender vinha opaco; o Unity
  troca por um vidro claro nos objetos `Windows`, os detalhes ciano continuam como estão); hubs L/T/X re-exportados sem
  as emendas da casca atravessando o vão das portas (era a "moldura quadrada" vista por dentro); tubo com janelas sem as
  costuras do forro passando na frente das janelas.
- **Jatos da câmara de ar (11/12, Caio):** 6 bicos no teto mirando o traje; cada jato = núcleo de riscos rápidos +
  pluma em cone que se abre e some + névoa espalhando no chão; poeira do traje com turbulência. Partículas com textura
  redonda suave gerada em código (antes era o quadrado padrão, "pixelado") e simulação sempre ativa.
- **Escotilhas nas fundações (11/12, Caio):** a vedação automática pegava toda peça com `Socket_*` (fundação, tubo de
  transporte…) e punha escotilha/anel de vedação nelas. Agora só peças da categoria **Base** do catálogo vedam
  (`StructureViews.UpdateSeals`). Falta compilar/testar no Unity (PC Xeon).
- **Texturas, parte Blender (11/12, D25):** `ferramentas/blender/preparar_texturas.py` dá às 39 peças duas UVs (UV0 em
  caixa 1 m para os materiais que se repetem; UV1 atlas único) e uma máscara RGBA (R oclusão, G quinas, B cavidades)
  bakeada na GPU, em `Unity/Assets/Art/*/Masks/`. FBX reexportados e conferidos idênticos ao anterior (fora a UV).
  Rodar de novo sempre que um gerador exportar `--fbx`. Esteira do trator: animar no shader (UV0 em caixa).
- **Materiais no inventário (11/12):** os 23 ícones aprovados viraram os ícones do PAD; 20 materiais novos em
  `items.json` (no fim da lista); **Shift+F2** dá 5 de cada.
- **Balanceamento (11/12, D26):** depósitos mistos, basalto em depósitos, campanha ~60 h, janela de lançamento a cada
  1 h, MVP revisado (D13). Script `ferramentas/balanceamento/calcular.py` → `design/balanceamento-relatorio.md`:
  a v0 está barata demais para as metas novas.
- **PAD, aba Construção (11/12, Caio):** cada cartão tem a **imagem do modelo** (`ferramentas/blender/miniaturas.py`
  → `Unity/Assets/Resources/BuildThumbs/<model>.png`, 38 imagens, GPU) e **clicar no cartão já entra no modo
  construção** (saiu o painel com "Colocar planta"). Depósitos novos perto da base: ferro e basalto (basalto visível
  sem satélite, cor e legenda próprias no mapa). Regra: caixa nunca traz construção pronta, só os materiais.
  Falta compilar/testar no Unity (PC Xeon).
- **Bloqueadas (11/12):** rover pressurizado, caminhão, trator e habitat coberto de solo estão `locked` (= requer
  pesquisa, que ainda não existe). **F3 (construção livre) agora ignora também o bloqueio**, além do custo (teste novo).
- **Robôs auxiliares (11/12, Caio):** 1,4× maiores (`scale` no catálogo, ~1,6 m de comprimento) e **animados**
  (`RobotView`): vão e voltam 4 m na frente de onde estão, rodas girando pela distância real (giro de tanque na
  volta), param para trabalhar (braço varre e abaixa; escova gira). Só apresentação por enquanto — a simulação ainda
  vê o robô parado. Falta testar no Unity (sentido dos giros do braço/escova).
- **Materiais em 3D (11/12):** `ferramentas/blender/materiais.py` modela os 23 materiais como item de mundo (o que cai
  no chão / vai na bancada), FBX em `Unity/Assets/Art/Materiais/` já com UV0/UV1 e máscara (D25). Pós (solo, areia
  pesada) como monte no chão; os 3 gases usam o mesmo cilindro com faixa de cor. Renders em `design/materiais/modelos/`.
- **Tubo de transporte com itens (11/12, Caio):** `TubeFlowView` põe bandejas maglev com os **materiais 3D** levitando
  dentro dos tubos (reto e curva), indo do Socket_A ao Socket_B; **vidro das janelas do tubo transparente** (objetos
  `Glass`/`M_ViewGlass` também viram vidro claro). DEMO: os tubos ainda não estão ligados às esteiras da simulação
  (passo 8), então mostram uma amostra de materiais em loop. Rodar `Marte → Build → Setup Build Models` de novo
  (agora registra a bandeja e os itens). Falta testar no Unity.
- **Garagem modelada (11/12, D27):** `ferramentas/blender/garagem.py` → `Unity/Assets/Art/Base/garagem.fbx` (17,7 mil
  tris, scale 1,6 no jogo: 13,6 × 17,9 m), porta de veículos em duas folhas (`VehicleDoor_L/R`), braços de recarga
  (`ChargeArm_L/R`), `Socket_A` igual às portas dos corredores, marcadores de vaga `Bay_L/R/Large`; máscara + miniatura;
  entrada `garage` no catálogo. Renders em `design/veiculos/modelos/garagem/`.
- **Química simplificada (D31), basalto no lugar do solo, só o MOXIE pronto no início, depósitos estilo Satisfactory
  (registrado), foguete/cápsula (D30), metano (usos), computador de comando** — ver DECISOES.
- **Garagem no Unity (11/12):** `GarageView` — perto da porta, de fora, com um veículo a até 25 m: **[E] estaciona**
  (o jogador sobe no banco, a porta desliza, o veículo entra sozinho na vaga, a porta fecha, **5 s de jatos** de
  limpeza/pressurização vistos do banco, e o jogador desce ao lado). Dentro, perto de um veículo estacionado: **[E] sai**
  (5 s despressurizando, porta abre, veículo sai, jogador desce lá fora). 2 pequenos ou 1 grande. Jatos = os mesmos da
  câmara de ar (helpers do `AirlockView` agora reaproveitáveis). Só apresentação por enquanto (sem direção de veículos
  nem estado na simulação). Falta testar no Xeon.
- **Rover pressurizado sem colar (11/12, D27):** saiu o colar de acoplamento (e `Socket_Dock`/`Hatch_Dock`); traseira
  fechada com porta `Door_Rear` (pivô na dobradiça), lanternas e suitports centralizados. 14,6 mil tris. FBX, máscara e
  miniatura refeitos. `montar_doca.py` ficou obsoleto.
- **Forno com 3 receitas + solo em qualquer chão (11/12):** Sinterizadora saiu do catálogo; receita `sinter_soil`
  (2 solo → 1 **Tijolo marciano**). `World.CollectTarget`: chão sem nó = solo marciano (teor baixo); o laser coleta
  no terreno (`CollectorTool` aceita `TerrainCollider`). Teste atualizado.
- **Dirigir o rover aberto (11/12, D32, v1):** `RoverView` (Unity) — perto do rover **[E] Dirigir** (sobe pela
  lateral até o empty `Driver`), física arcade num `Rigidbody` (mola por raycast em cada roda, 0,38 g só no rover,
  pneu limitado pela carga → derrapa um pouco), W/S/A/D, Espaço freio de mão, L faróis, R desvira, câmera 3ª pessoa
  com órbita do mouse e **V** para 1ª pessoa, poeira atrás das rodas. Bateria **na simulação**: `Data/vehicles.json`
  (capacidade, gasto, recarga, alcance do poste, velocidade máx.), comandos novos `MoveStructure` e `SetVehicleMotor`;
  carga sobe parado perto de um `charging_post`. `GarageView` passou a gravar a posição do veículo ao estacionar e
  cede o E/HUD quando um rover está oferecendo/sendo dirigido. HUD `hud-vehicle` no Tablet. Testes `VehicleTests`.
  Escrito sem Unity instalado: falta compilar e testar no Xeon.
- **Astronauta sentado no veículo (11/12, Caio):** `FirstPersonArms.Seated` dobra coxas/joelhos/braços por cima da
  animação parada (pose procedural, sem clipe de "dirigindo" ainda); `ShowHead` mostra o capacete na 3ª pessoa.
  `RoverView` senta ao subir e levanta ao descer; a garagem também. E entra e E sai (já era assim). Testar no Unity:
  ângulos em `SitBends` (sinal pode estar invertido conforme o rig).
- **Animações do astronauta nos veículos + todos os veículos com rodas dirigíveis (11/12):** a pose sentada
  procedural (`SitBends`) saiu. Script novo `ferramentas/blender/animacoes_astronauta.py` cria no rig (sem mexer na
  malha, saída em `saida/personagem/`) 5 Actions por IK + controles e "assa": `Drive_Idle` (loop 4 s, mãos no volante,
  balanço leve), `Enter_Open`/`Exit_Open` (rover aberto: anda até a lateral, pisa no estribo, passa a perna pela
  soleira, senta; 2 s) e `Enter_Cab`/`Exit_Cab` (cabine alta: 2 degraus segurando as alças, entra agachado; 2,6 s).
  Sentado, o quadril fica na origem do rig = `Driver` + 0,12 m. Verificado por render EEVEE (3 rodadas: perna de trás
  chutando pra trás e degrau único alto demais corrigidos) em `design/personagem/animacoes/` (folhas .jpg + .mp4).
  FBX só de animação `Art/Characters/Animations/Astronaut_Vehicle.fbx`. Unity: `AstronautImporter` ganhou o menu
  **Import Vehicle Animations** e os estados no controller; `FirstPersonArms.PlayEnter/PlayExit/Pin`; `RoverView.Board`
  (câmera 3ª pessoa durante o clipe, desliza a diferença de altura/largura de cada veículo) e `HoldSeat` (garagem).
  `vehicles.json`: + `rover_miner`, `rover_pressurized`, `cargo_truck` (trator fora: esteiras). 54 testes ok. Escrito
  sem Unity: falta importar e testar no Xeon. Achados nos modelos: rover aberto sem estribo (o clipe pisa num degrau
  a 0,55 m que não existe), cabines do caminhão e do minerador baixas demais pro astronauta sentado (capacete passa
  do teto), painel solar do rover aberto encosta no capacete.
- **Pernas do astronauta nos clipes + modelos ajustados (11/12, Caio: "perna zoada, bamba e deformada"):** causa
  raiz = o IK do Blender trata o joelho como junta esférica; o `pole_angle` tinha sido calibrado com a perna RETA
  (rest), onde qualquer ângulo "acerta" o joelho, e saiu 14°/170° (L/R) — com a perna dobrada isso girava a coxa
  114–135° no próprio eixo (joelho pra dentro, canela torcendo, malha "de borracha"). Pesos de skin estavam ok (não
  mexi no `astronauta.blend`). Correção em `animacoes_astronauta.py`: IK analítico de 2 ossos com **dobradiça**
  (joelho no plano quadril–tornozelo–pole, coxa e canela orientadas pelo eixo do osso + normal do plano), pole de
  cada perna recalculado por chave na direção da ponta do pé, extensão limitada a 97% (baixa o quadril se precisar),
  pé no ar relaxa o tornozelo, relatório QA de torção/extensão por clipe. Closes antes/depois em
  `design/personagem/animacoes/pernas/` (`antes_`, `r1_` IK ainda esférico, `r2_` final). Modelos (`veiculos.py`,
  FBX + máscara + miniatura refeitos): rover aberto com estribo do motorista (sola a 0,55 m) e painel solar a 2,40 m;
  cabine do minerador e do caminhão com teto ~3,0 m (capacete sentado ~2,85 m), janelas subidas; minerador passa a
  usar o clipe `Cab` (`RoverView.SeatKind`). Renders `design/veiculos/modelos/v6_*.png`. 62 testes ok.
- **Faxina dos docs (11/12, Caio):** D13 reescrita (MVP ~4 h até a base autossustentável + aquecedor de metano, com
  canos no MVP), D19/D22/notas de recursos/D26 marcadas como revisadas pelas D29/D31, ROADMAP e balanceamento
  alinhados (sem sinterizadora, Sabatier separado nem hidrogênio). **D33:** o 1º robô chega na cápsula do pouso
  (`start.json`); receita proposta do robô multitarefa no catálogo. **Sessão de energia aberta:**
  [design/energia.md](design/energia.md) (proposta de dia/noite, painel, bateria, consumo, prioridades, rede).
- **Energia na simulação (11/12, D34):** `Data/power.json` (sol de 20 + 10 min, papel de cada peça: geração, bateria,
  consumo por grupo, RTG do início, raio de ligação) + `World.StepPower` no começo de cada tick: `SunLevel` (parábola
  inteira), redes por raio (`PowerNetworks`, refeitas quando uma peça entra/sai/muda de lugar), Vida → Recarga →
  Produção com a mesma fração no grupo que não coube, bateria paga o que faltou e guarda a sobra, `Structure.Power`
  (‰ recebido) e `RtgW` (só o MOXIE do início). **O poste de recarga agora só recarrega com energia** (sem painel/bateria
  ligados nele, o rover não carrega). `SpawnStructure` aceita peça sem modelo (cubo no Unity). Máquinas ainda não
  funcionam (passo 8): o consumo delas só aparece nos números. 62 testes. Falta: mostrar no Unity (HUD/PAD, luz do
  Sol pelo `SolTick`). Conceitos visuais de painel fixo, rastreador e bateria pedidos ao Codex (`design/energia-v1/`).
- **Vidro dos veículos transparente (11/12):** as janelas dos veículos usam `M_Window` (objeto `Glass`), que o `MakeGlassClear` não pegava; agora pega. Testar no Unity.
- **Painel fixo, rastreador e bateria modelados (11/12, conceitos `design/energia-v1/` aprovados):** em
  `ferramentas/blender/fabrica.py` (`painel_solar` 1,5 mil tris, `painel_rastreador` 3 mil, `bateria` 2,8 mil).
  Rastreador com partes animáveis `Head` (gira em Z) e `Panel` (filho, inclina em X); bateria com `Charge_1..5`
  (faixa de carga, de baixo para cima); todos com empty `Power` (ligação na rede) e luz de estado. FBX em
  `Unity/Assets/Art/Fabrica/`, máscaras (D25) e miniaturas do PAD feitas; `model` ligado em `buildings.json`.
  Renders `design/fabrica/modelos/en1_*.png`. No Unity: rodar `Marte → Build → Setup Build Models` (PC Xeon).
- **Energia no Unity (11/12, D34):** `SunCycle` (adicionado pelo `SimulationHost`): a luz direcional segue o
  `SolTick` (leste → sul → oeste, apaga à noite, ambiente escurece, luz mais fria perto do horizonte) e a linha
  `hud-power` no canto superior direito mostra a hora do sol e a rede mais perto (gera/usa, bateria %, aviso de
  falta). `PowerView` (em toda peça de `power.json`): luz de estado verde/âmbar/vermelha pela energia recebida,
  segmentos da bateria acendendo pelo nível, rastreador girando/inclinando para o Sol (direções medidas pelo empty
  `Power`, sem chutar sinal de eixo). Escrito sem Unity instalado: **falta compilar e testar no Xeon** (rodar antes
  `Marte → Build → Setup Build Models`). Ainda não: céu/névoa escurecendo à noite, quadro de energia no PAD.
- **Noite de verdade (11/12):** `SunCycle` também escurece o céu (cópia do material, para não alterar o asset no
  editor; zênite quase preto, horizonte ferrugem escuro, sem disco/halo do Sol) e a névoa de poeira. Falta: estrelas,
  luzes da base acendendo à noite e a cama pulando a noite (D21).
- **Pacote da noite (11/12):** céu `Marte/Sky Gradient` ganhou estrelas procedurais, **Fobos** (disco irregular
  escuro, fases pela luz do Sol, cruza oeste → leste em ~5 min, eclipse parcial na frente do Sol), **Deimos** (ponto
  lento leste → oeste) e a **Terra** (estrela azulada perto do Sol, vista no anoitecer); direções saem do relógio da
  simulação (períodos reais escalados, mesmo céu para todos no co-op). O Sol do céu agora vem de `_SunDir` (não da
  luz). Luzes quentes (point lights) em módulo, câmara de ar, garagem, hubs e postes acendem à noite se a rede tem
  energia. **Cama (D21):** `BedView` — à noite, [E] dorme, tela escurece e `SkipToSunrise()` roda a simulação até o
  amanhecer. Tudo escrito sem Unity: **testar no Xeon**. Pendente: eclipse baixando a energia dos painéis (hoje é só
  visual), quadro de energia no PAD.
- **Animação do Fabricador (11/12, demo):** `FabricatorView` + shader `Marte/Printing` (em `Resources/`): pela janela
  o pórtico e a cabeça traçam cada camada em zigue-zague (direção alternada, sem saltos), a peça cresce da mesa com
  a camada nova brilhando laranja e o topo aberto desenhado como preenchimento quente; pronta, esfria, vai para a
  gaveta e começa a próxima. Velocidade = energia recebida (sem energia, para). Itens novos no Blender:
  **placa de ferro** e **viga de ferro** (`materiais.py`, FBX + máscaras). `fabricador.fbx` reexportado **sem a peça
  fixa** da mesa e com o empty `PrintBed`. Demo em loop (placa ↔ viga) até a fila de impressão (D19) existir na
  simulação — outra sessão está nas máquinas (`World.cs`), por isso não mexi lá. **Testar no Xeon** (Setup Build
  Models antes).
- **Máquinas funcionando (11/12, D36/D37):** a simulação ganhou a fábrica de verdade (`Simulation/World.Factory.cs`,
  `World.Fabricator.cs`). Cada peça do catálogo diz em `Data/buildings.json` o papel (`machine`: Extractor, Crafter,
  Storage, Tube, Connector, Fabricator), estoques (`inputCap`/`outputCap`), níveis (`tiers` + `upgradeItem`) e as
  **portas** (`ports`, posição local em mm, mesmos nomes dos empties `In_N`/`Out_N`/`Socket_A/B`). A simulação liga
  portas a menos de 0,3 m e segue as cadeias de tubos de uma saída até uma entrada; os itens ficam nos tubos (item +
  posição em mm, salvos), andam a 1 m/s com 1 m de espaçamento e fazem fila na ponta bloqueada. Máquinas: entrada →
  receita → saída, velocidade = energia ‰ × nível; param com saída cheia/sem entrada; estados Working/NoInput/
  OutputFull/LowPower/NoPower. Extrator só sobre depósito livre (item e teor do nó). Conector divide por igual.
  Comandos `SetRecipe` (máquinas), `MachineInsert`, `MachineTake`, `UpgradeMachine` (kit de melhoria, D37),
  `FabricatorEnqueue`/`FabricatorCancel` (fila do Fabricador: material sai do inventário no pedido, peça por peça para
  a bandeja). Desmontar derruba estoques, carga do tubo e fila em pilha no chão (`ItemDrop`). Montadora com 3 receitas
  provisórias (placa, viga, tubo de ferro — item novo `iron_pipe`); fluidos (umidade, MOXIE, reator) no estoque interno
  até o cano existir. 76 testes. Unity (escrito sem Unity — **testar no Xeon**): painel da máquina (E), luz de estado +
  holograma de ritmo, tubos com os itens reais, encaixe dos tubos nas portas das máquinas, pilhas no chão (E pega),
  fila do Fabricador no PAD e `FabricatorView` lendo a fila real.
- **Materiais produzidos (11/12, D39):** lista aprovada em `design/materiais-produzidos.md` (MVP → fim, ~30
  produtos, 3 máquinas novas pós-MVP). Ainda não entrou em `Data/` (a outra sessão está mexendo nas receitas).
- **Modelagem das peças aprovadas (11/12, Blender 5.3 por script, render OptiX na GTX 1660, 3+ rodadas cada):**
  - **Rover pressurizado v2** (conceito `design/veiculos/rover-pressurizado-v2/`): substitui o anterior com o mesmo
    nome/id. Casco facetado oco com cabine (2 bancos, painel com manche e telas), para-brisa dividido envolvendo a
    frente, janelas octogonais, arcos/suspensão laranja, porta traseira octogonal e 2 suitports. 20.206 triângulos.
    Renders v1–v5 em `design/veiculos/modelos/rover_pressurizado_v2/`.
  - **Depósitos v4** (`ferramentas/blender/depositos.py`): 13 minerais com `Shelf` + `Outcrop` + `Debris` +
    `Socket_Extractor`, ~1,9–2,6k triângulos cada, em `Art/Depositos/`. O `ResourceNodeViews` usa o modelo do item e
    cai no primitivo se ele não existir.
  - **Cápsula de suprimentos e pad de pouso** (`pouso.py`, `Art/Pouso/`), **computador de comando** (`moveis.py`),
    **tijolo marciano 3D** (`materiais.py`), **robô multitarefa, robô de carga, estação de robôs e fundação de parede**
    (`robos.py`, proposta sem conceito aprovado).
  - Catálogo: `landing_pad`, `wall_foundation`, `command_computer`, `robot_multi`, `robot_heavy`, `robot_station`.
    `BuildModelsSetup` também carrega `Pouso/capsula_suprimentos` e `Depositos/<item>`. Máscaras
    (`preparar_texturas.py`) e miniaturas do PAD refeitas. 76 testes.
  - Corrigido: o `M_Solar` dos veículos saía como `M_Solar.001` no FBX (o da fábrica tinha o mesmo nome).
  - **Não testado no Unity** (este PC não tem Unity): checklist no relatório da sessão. Foguete não modelado
    (conceito em revisão).
- **Vitrine de fábrica (11/12, TEMPORÁRIA, teste):** `Data/demo.json` (gerado por
  `ferramentas/vitrine/gerar_vitrine.py` a partir das portas de `buildings.json`) monta, ao criar o mundo, duas áreas
  prontas perto do pad: linha do ferro (~280 m a ENE: extrator → conector → 2 fornos → conector → Montadora → caixas)
  e linha do basalto + fluidos (~260 m a WNW), em fundações, com rastreadores e baterias. `World.SpawnDemo` +
  `SimulationHost.SpawnDemo`; teste `DemoTests` (tudo encaixado, 30 lingotes + 15 placas + 15 concreto por minuto,
  energia 100% o sol inteiro). Corrigido de quebra: o conector reaproveitava a lista da linha que entregava
  (`Inject`), o que podia duplicar itens. Contraria a D29 de propósito; desligar com `"enabled": false`.
- **Animações leves das máquinas (11/12, lista aprovada na D38):** modelos com as partes animáveis separadas
  (`fabrica.py`): Forno `Glow` + `Smoke_Point`; MOXIE ganhou ventoinha atrás da grade (`Fan`) e faixa ciano (`Glow`);
  Reator de metano `Coil` (material novo `M_Coil`), manômetro com `Gauge_Needle`, válvula de alívio `Valve` +
  `Steam_Point`; Extrator e Montadora já tinham `DrillHead` e `RobotArm_*`. **Extrator de umidade modelado**
  (`extrator_umidade`, conceito `fluidos-v1/flu_02`: 3 trados `Auger_1..3`, `WaterLevel` no visor, `Steam_Point`) e
  ligado em `buildings.json`. FBX + máscaras + miniaturas refeitos só dessas 4 peças; portas/empties conferidos
  contra o HEAD (iguais). Unity: `MachineAnimator` (adicionado pelo `StructureViews`) anima só trabalhando, no ritmo
  da energia, a ≤ 60 m e visível; parada congela. Constantes de ajuste no topo do arquivo. **Não testado no Unity**
  (escrito neste PC sem Unity): conferir sentidos de giro e pivôs no Xeon.
- **Garagem recarrega (11/12):** `ChargingPostFor` aceita a garagem como carregador (veículo parado nas vagas, dentro do
  `chargeRangeM`); a demanda entra na garagem (grupo Vida — `ponytail:`). HUD da garagem mostra a bateria ao "[E] Sair
  com…". Teste `Garage_RechargesParkedVehicle`; 80 testes.
- **Foguete de carga modelado (11/12, D30, conceito provisório `design/veiculos/foguete-v4/`):** `foguete_carga` em
  `pouso.py` (mesmo pipeline da cápsula e do pad), 18.900 triângulos. Ø 12,4 m × 45 m, bico em ogiva pontuda (quarto de
  cima, metade +X escura de escudo térmico, cinta laranja na base), corpo bege com costuras e rebites, rasgos com luz
  ciano e grades, cinta grande com fivelas, seção inferior escura de 16 faces, 3 aletas (±X e +Y), 3 motores em linha,
  4 pernas a ±30° do X (livres do pilar de controle do pad, na diagonal −45°). Baía de carga na frente (−Y) com 3
  engates: `In_1` (anel azul, carga para a Terra), `Out_1` (laranja, suprimentos), `Fuel_In` (verde, material novo
  `M_PortFuel`, cano grosso de metano), empties na face da flange como `fabrica.Mach.port`. **Revisão v6–v8 (decisão
  do Caio, opção A):** a baía desceu para uma caixa saliente sob o casco, na frente dos motores e entre as pernas da
  frente; os engates ficam a **1,0 m do apoio** (= `TUBE_Z` das máquinas; pousado, 1,0 m acima do topo do pad), em
  x = −3,4 / 0 / +3,4 m e y = −7,72 m, com a frente livre para o tubo chegar reto por −Y. Render com um
  `tubo_transporte_reto` encostado no engate azul confirma a altura. Corrigido: a constante `BAY_Y` do foguete
  sobrescrevia a da cápsula no mesmo módulo (renomeada).
  Partes animáveis: `Leg_1..4` (+ recolhe, ~140°), `Hatch_In/Out/Fuel` (modeladas fechadas; + abre, ~110°) e empties
  `Engine_FX_1..3` (+Z = chama). 19.260 triângulos na v8. Renders v1–v8 (OptiX) em `design/veiculos/modelos/foguete/` (folha, poses
  pousado × lançamento, engates, sobre o pad com astronauta). FBX + máscara em `Art/Pouso/`; `BuildModelsSetup`
  carrega `Pouso/foguete_carga` como extra (entidade do jogo, sem entrada em `buildings.json`). **Não testado no Unity.**

### 11/12/2026 — Modelos dos conceitos faltantes (design/faltantes-v1, aprovados pelo Caio)
- `fabrica.py`: `reator_quimico` (8×4, colunas + vaso com `Glow` + trocador), `separador` (4×4, elevador → tremonha,
  tambor `Drum` à vista, `Out_1` +X ilmenita / `Out_2` +Y cromita), `refinaria_eletrica` (8×4, 4 células com `Glow`,
  `Fan_1..3` no topo, torre de gás), `aquecedor_metano` (4×4, torre octogonal, `Glow` + `Smoke_Point`, metano e O₂ por
  `Pipe_In_1/2`), `habitat_coberto` (12 m, anel de tijolos + monte de regolito + câmara de entrada; escala 1,6).
  Conector e tanque ficaram com a versão da outra sessão (`logistica.py`: `tubo_transporte_conector`, `tanque_fluido`).
  `extrator_umidade` (já existia no script) exportado pela 1ª vez.
- `materiais.py`: `upgrade_kit` (estojo laranja aberto) e `cargo_module` (mochila do traje).
- Renders de conferência `design/fabrica/modelos/fx1_*` e `fx2_*` (OptiX). FBX em `Art/Fabrica` e `Art/Materiais`;
  "model" ligado em `regolith_habitat`. As máquinas da D39 (reator,
  separador, refinaria) e o aquecedor ainda não existem em `buildings.json`: entram quando forem implementadas.
- **Não testado no Unity** (rodar `Marte → Build → Setup Build Models` no Xeon).

### 11/12/2026 — Ícones dos materiais produzidos no PAD (aprovados pelo Caio)
- Codex gerou ícone + vista na bancada dos 33 materiais da D39 (`design/materiais/produzidos-v1/`, folhas
  `_folha_inventario.jpg` e `_folha_3d.jpg`). Ícones copiados (192 px) para `UI/Tablet/Images/item_<id>.png` e ligados no
  `Tablet.uss` com os ids em inglês. Os 8 que já existem em `items.json` (iron_ingot, concrete, iron_plate, iron_beam,
  iron_pipe, water, oxygen, methane) passam a usar a arte nova; os outros 25 usam ids propostos (plastic, steel,
  aluminium, cable, solar_cell, greenhouse_gas…) que valem quando entrarem em `items.json`.
- Modelos 3D desses itens no Blender: pendente. **Não testado no Unity.**

### 11/12/2026 — D39: vida dos veículos, bancada de mecânico e porta-malas
- **Simulação** (`World.Vehicles.cs`): `Structure.Health` (‰, 1000 = novo) e `Structure.Trunk` (`Slot[]`, a mesma
  estrutura do inventário do jogador). Comandos novos: `DamageVehicle(id, amount)`, `RepairVehicle(playerId, id)`,
  `TrunkPut(playerId, id, playerSlot)`, `TrunkTake(playerId, id, trunkSlot)`. Vida 0 = motor travado
  (`SetVehicleMotor` falha com `vehicle_broken`). Conserto só com o veículo **na garagem** (`GarageOf`: a até
  `chargeRangeM` do centro da garagem, como a recarga) e com os itens: `repairPer10` × cada 10% de dano, arredondado
  para cima (`RepairCost`). Porta-malas vai no save; ao desmontar o veículo os itens caem no chão (`DropMachineContents`).
- **Dados** (`Data/vehicles.json`, provisório): porta-malas 8 / 16 / 20 / 40 (aberto, minerador, pressurizado,
  caminhão); batida a partir de 12 km/h (caminhão 10), 25 / 20 / 15 / 15 ‰ por km/h acima; conserto por 10% de dano
  2 placas + 1 tubo de ferro (aberto), 3 + 1 (minerador), 4 + 2 (pressurizado e caminhão).
- **Unity** (não compilado aqui): `RoverView` manda `DamageVehicle` nas batidas, corta a tração com vida 0 e mostra
  "Veículo danificado — leve à garagem"; a pé atrás da traseira oferece **[E] Porta-malas**. `VehiclePanel` novo (tela
  da bancada e do porta-malas, estilo do `MachinePanel`). `BuildMode` abre a bancada mirando o objeto `MechanicBench`.
- **Bancada de mecânico** = objeto `MechanicBench` **dentro do modelo da garagem** (`garagem.py`, `build_bench`), não um
  item do catálogo: só existe uma por garagem e fica sempre no mesmo lugar (fundo, entre a cabine e a porta de
  pedestre), então não precisa de entrada em `buildings.json`, custo nem encaixe. Bancada + painel de ferramentas +
  tela ciano + caixa de peças, 988 triângulos. Renders `design/veiculos/modelos/garagem/bancada_v2_*.jpg`; FBX da
  garagem reexportado.
- Testes: 4 novos em `VehicleTests` (dano/motor travado, custo crescente, conserto consome/falha, porta-malas).

### 11/12/2026 — Robô único, estação de recarga, canos/tanque de fluido e conector do tubo (Blender)
- **Robô único (D39)** em `robos.py` (`robo`, substitui `robo_multitarefa`/`robo_carga`): tronco facetado bege, cabeça
  de sensores com visor ciano, mochila com bateria e tomada, cintura giratória sobre 2 esteiras, dois braços com garra;
  na mão direita `Tool_Gripper`/`Tool_Welder`/`Tool_Brush`. ~1,75 m, 7.960 tris. `Socket_Charge` e `Carry_Point` filhos
  de `Waist`. FBX `Art/Veiculos/robo.fbx`; `robot_multi` aponta pra ele e o **`robot_heavy` saiu do catálogo** (nada
  em `Simulation/` o usava). FBX/máscara/miniatura da proposta descartada apagados (não estavam no Git).
- **Estação de recarga** (`estacao_robos`) refeita: caixa de parede compacta + `ChargeArm` telescópico; `Socket_Plug`
  cai a 0,0 mm do `Socket_Charge` do robô no `Socket_Dock`. `Socket_Mount` agora com +Z pra dentro da parede (antes
  ficava de costas pela regra de encaixe); `fundacao_parede` sem mudança. `check_dock()` confere os dois encaixes.
- **Canos/tanque/conector** em `logistica.py` (novo): `cano_reto/curva/t/valvula/suporte/parede` com faixas e setas
  em `M_FluidBand` (o Unity tinge pela rede), `tanque_fluido` (`FluidLevel` escala em Z, portas `Pipe_In_1`/`Pipe_Out_1`)
  e `tubo_transporte_conector` (4 bocas; `check_ports()` confere com o `tube_connector` do catálogo). Catálogo: 6 entradas
  novas de cano (Transporte, custos em tubo de ferro/placa), `gas_tank` → "Tanque de fluido" com o modelo novo,
  `tube_connector` com modelo. **Sem lógica de canos na simulação.**
- `preparar_texturas.py` passa a incluir `logistica`; `StructureTests`: o teste "sem modelo" percorre as entradas sem
  modelo (hoje nenhuma — `gas_tank` e o habitat ganharam modelo). `dotnet test`: 84/84.
- Renders (OptiX GTX 1660): `design/veiculos/modelos/robo_unico/` e `design/fabrica/modelos/logistica/` (v1–v3, v3
  final). **Não testado no Unity** — no Xeon: `Marte → Build → Setup Build Models` (Bake Axis Conversion), colocar
  robô, estação na fundação de parede, canos, tanque e conector pelo PAD; conferir miniaturas, pivôs (`Waist`, `Head`,
  braços, `ChargeArm`, `Handwheel`, `FluidLevel`) e que o Console não avisa porta do `tube_connector` fora do lugar.
  `StructureViews` esconde `Tool_Welder`/`Tool_Brush` do `robot_multi` (fica só a garra; não compilado aqui).
- **Foguete + suporte do pad, revisão 3 (11/12, decisões do Caio):** a baía saiu da caixa entre as pernas e ficou
  **embutida no casco inferior**, na face da frente (−Y) da seção escura (achatada entre x = ±4 m), acima dos quadris
  das pernas e na altura das aletas: engates `In_1` / `Out_1` / `Fuel_In` em x = −2,6 / 0 / +2,6, y = −7,38, **z = 8,6 m**
  do apoio; tampas abrem 180° (deitam na placa acima). 18.516 triângulos. **Pad ganhou o suporte de serviço** na borda
  −Y (`pad_pouso`, 9.716 triângulos): gabinete com 3 entradas `In_1` (azul) / `Out_1` (laranja) / `Fuel_In` (verde) a
  1,0 m acima do topo do pad, viradas pra fora (portas `ports` no `landing_pad` do `buildings.json`); 3 dutos coloridos
  sobem pelas colunas até o braço `Umbilical_Arm` (pivô na dobradiça a 11,4 m, + recolhe ~40°) com `Dock_In` /
  `Dock_Out` / `Dock_Fuel` (filhos do braço, +Z para o foguete) coincidindo com os engates do foguete pousado. Renders
  v9–v12 em `design/veiculos/modelos/foguete/` (`_pad`, `_suporte` braço estendido, `_pad_escala` tubo reto na entrada
  azul com astronauta, `_lancamento` braço recolhido e tampas fechadas). FBX + máscaras do foguete e do pad e
  miniatura do pad refeitos. 84 testes. **Não testado no Unity.**
- **Visual, passo 1 — luz e pós-processamento (11/12, PC do trabalho, sem Unity):** plano de texturas em 4 passos
  (1 luz/pós, 2 terreno MicroSplat, 3 materiais das peças 6b, 4 detalhe). Achado: a câmera criada pelo
  `JezeroSceneSetup` vinha com **pós-processamento desligado** (o Global Volume da cena não fazia nada) e a sombra ia só
  até 50 m. Novo `Editor/VisualSetup.cs` (menu `Marte → Visual → Setup Lighting and Post-processing`, também chamado no
  fim do Setup World): câmera com pós + SMAA; perfil `Settings/MarsVolumeProfile.asset` (tonemapping **Neutral** — ACES
  puxaria o caramelo pro laranja —, contraste +12, saturação +6, branco +6 mais quente, sombras levemente frias/luzes
  quentes, bloom só HDR 0,3, vinheta 0,18); sombras do URP ativo a **300 m**, 4 cascatas (~9/36/105/300 m), mapa
  **4096**; SSAO do renderer PC 0,4 → 0,9, raio 0,3 → 0,5 m. **Não compilado nem testado** (sem Unity neste PC): no
  Xeon, rodar o menu, comparar prints antes/depois (base de perto, fábrica, canyon do chão) e olhar o custo na GTX 1660.

### 11/12/2026 — Energia: máquina parada, robôs com bateria, peças que faltavam
- Decisões do Caio (D34): máquina parada gasta ~10%; robôs têm bateria e vão sozinhos ao poste de recarga dos veículos.
- `World.Robots.cs` (novo): estados Work → ToCharger → Charging → ToHome, andando em linha reta em inteiros; o poste
  soma a recarga dos robôs no pedido. `DemandW` reduz a máquina parada (`idlePercent`). `power.json`: `idlePercent`,
  `robots` (robot_arm, robot_cleaner, robot_multi) e computador de comando, terminal, hidroponia e plataforma de pouso.
- Testes: `RobotTests` (3 novos); `FabricatorTests` e `PowerTests` ajustados (máquinas paradas agora gastam pouco).
  87/87 passando, build sem avisos.
- Unity: `RobotView` segue a posição da simulação na ida ao poste (todo robô de `robots`, inclusive o multitarefa,
  que só desliza). **Não testado no Unity.**

### 11/12/2026 — Bateria do traje e estação de recarga
- Decisão do Caio (D10): energia do traje por bateria; recarrega pendurado num suporte (estação do traje).
- Simulação: `World.Suit.cs` (novo) — `Player.SuitCharge/Indoors/SuitDock`, comandos `SetPlayerIndoors`, `DockSuit`,
  `WearSuit`; gasto fora + laser; recarga pela rede na estação (pedido = `chargeW` só com traje pendurado); sem traje
  não coleta nem despressuriza a câmara de ar; bateria vazia para o laser. `suit.json` ganhou a bateria (saiu o
  `energyPercent` de exemplo). `SuitTests` (5 novos): 92/92, build sem avisos.
- Unity: `SuitView` (teto acima da câmera = dentro; texto do traje no canto inferior esquerdo), `SuitStationView`
  ([E] pendurar/vestir na estação), barra de energia do PAD com o valor real. **Não testado no Unity.**
- **Extrator de umidade v2 "domo coletor"** (`extrator_umidade_domo` em `fabrica.py`, conceito
  `extrator-umidade-v2/umi_B`): peça nova ao lado do v1; `Glow`, `WaterLevel`, `Drips`, `Steam_Point`, `Pipe_Out_1`.
  FBX + máscara + miniatura; registrado como extra no `BuildModelsSetup` (o `moisture_extractor` continua no v1).
  Render lado a lado `design/fabrica/modelos/extrator_umidade_domo/v3_lado_a_lado_v1_v2.jpg`. `dotnet test`: 92/92.
- **Visual, passo 3 — materiais das peças (6b, 11/12, PC do trabalho, sem Unity):** passo 2 (MicroSplat) adiado pelo
  Caio (sem compra agora). Shader próprio `Marte/Kit` (HLSL URP: ForwardLit com sombras/Forward+/SSAO/névoa,
  ShadowCaster, DepthOnly, DepthNormals para o SSAO); texturas de detalhe **geradas por script**
  (`ferramentas/texturas/gerar_detalhe.py`, sem download); `Editor/KitMaterialsSetup.cs` (menu
  `Marte → Visual → Setup Kit Materials`): 5 materiais-base + Material Variant por peça e slot (cor do Blender +
  máscara UV1), remap dos slots no importer dos FBX de Base, Base/Moveis, Fabrica, Veiculos e Pouso; máscaras
  importadas como dado linear. Itens (`Materiais/`) e depósitos ficam de fora por enquanto. **Não compilado nem
  testado:** no Xeon, rodar Setup Build Models → Setup Kit Materials, ver o Console, olhar base/fábrica/rover de perto
  e ajustar os `Kit_*.mat`.

### 11/12/2026 — Laser da mão: guardar, coletar, analisar e montar aos poucos (D41)
- Decisões do Caio (D41): o laser se guarda ([Q], mão vazia); um laser com três usos; construção montada aos poucos
  com o laser (estilo Subnautica), robôs montam plantas e construções grandes; análise dá informação, Ciência na 1ª vez
  e libera construções.
- Simulação: `World.Laser.cs` (novo) — `StartAssemble`, `StartAnalyze`, `HolsterLaser` (StopCollect para qualquer
  uso); `PlaceStructure` cria a estrutura **em montagem** (`BuildLeft/BuildTotal`, tempo pelo custo em
  `collection.json`); em montagem não roda, não entra na rede nem nos tubos. Análise: `WorldState.Analyzed/Science`;
  `collection.json` `unlocks` (provisório: minério de ferro → Forno; basalto → fundações; gelo → extrator de umidade),
  `PlaceStructure` falha com `not_analyzed`. O laser gasta a energia do traje (`collectW`) em qualquer uso.
  Construção livre (F3) e spawn continuam instantâneos. `LaserTests` (4 novos).
- Unity: `CollectorTool` vira o laser de três usos ([Q] guarda/saca; esquerdo coleta ou monta; direito analisa);
  `FirstPersonArms.ToolHidden`; `ConstructionView` (holograma ciano + peça crescendo de baixo para cima com o shader
  `Marte/Printing` em ciano); PAD mostra "analise <material>". **Não testado no Unity.**
- Falta: robôs montando plantas sem material, marcar depósito analisado no mapa, quanto resta da parte saliente.

### 11/12/2026 — Robô único no jogo e extrator de umidade v2 construível (D40)
- **Robô único:** saíram `robot_arm` e `robot_cleaner` do catálogo (`buildings.json`), de `power.json` (`robots`) e da
  base inicial; `start.json` traz **1 `robot_multi`** (o que chega na cápsula, D33). `RobotTests` usam o `robot_multi`.
  Apagados os FBX (+ `.meta`), máscaras e miniaturas `robo_auxiliar_braco/limpeza`, os `.blend` de saída, o
  `video_robos.py` (prévia só dos robôs antigos) e o código deles em `veiculos.py` / `render_veiculos.py`;
  `preparar_texturas.py` confere o `robo` no lugar. Ficam só os renders antigos em `design/veiculos/modelos/` (histórico).
  O `robot_arm()` de `fabrica.py` é o braço da Montadora (continua).
- **`RobotView` reescrito para o `robo`:** mesmo ciclo (anda, para e trabalha, vira, volta); esteiras `Track_L/R` rolam
  a textura do slot `M_Tyre` pela distância (novo `_UVScroll` no `Kit.shader`, por `MaterialPropertyBlock`), opostas na
  curva; no trabalho a `Waist` gira, `Arm_*`/`Fore_*` abaixam e voltam, a `Head` olha; a cada 2 paradas a `Hand_R` troca
  garra → solda → escova (só a ativa visível). Constantes no topo. **Não testado no Unity.**
- **Extrator de umidade v2:** `moisture_extractor_dome` "Extrator de umidade (domo)" com os mesmos dados, receita e
  energia do v1 (o v1 não mudou); deixou de ser "extra" no `BuildModelsSetup`/`miniaturas.py` (agora vem do catálogo).
  `MachineAnimator`: `Glow` pulsa quente, `Drips` desce em −Z e recomeça, `WaterLevel` e vapor como no v1. Vitrine do
  basalto: v2 na fundação logo ao sul do v1 (`gerar_vitrine.py` → `demo.json`); `DemoTests` contam 3 máquinas de fluido.
- `dotnet build` sem avisos; `dotnet test` 95/96 — falha só o `Demo_ProducesThroughAWholeSolAndPowerNeverDrops` por
  energia (redes soltas: os cabos da D40 estão sendo feitos em paralelo e a vitrine ainda não tem cabo).

### 11/12/2026 — Cobre, cabos de energia e barra de ferramentas na borda direita (D40)
- **Cobre** (`items.json`, no fim): `copper_ore` "Minério de cobre", `copper_ingot` "Lingote de cobre", `power_cable`
  "Cabo de energia" (**pilha de 200**). Receitas: Forno `smelt_copper` (1 → 1 em 2 s); Montadora `assemble_cable`
  (1 lingote → **8 cabos** em 2 s); Fabricador `print_power_cable` (1 → **6**, lote de 10; `fabricator.json` ganhou
  `outputCount`, padrão 1). 3 depósitos pequenos perto do pad (`nodes.json` + `mapa_tablet.py`, agora 9 feitos à mão):
  médio ~180 m SE (14,40; 13,40), baixo ~250 m SO (14,10; 13,30), médio ~350 m N (14,30; 13,85). A caixa do pouso traz
  **100 cabos** (`start.json`).
- **Redes por fundação + cabo (revisa a D34):** saiu o `reachM`. Fundações (`foundationM: 4`) encostadas se ligam e
  ligam o que está em cima (centro dentro do quadrado girado, não abaixo); o resto só por **cabo**. Toda peça de
  `power.json` tem tomada; corredores, hubs e anteparas saíram de lá (não conduzem). `power.json` `cable`: item,
  `maxM` 25, `mmPerItem` 500 (1 cabo a cada 0,5 m, pra cima), `maxPerSocket` 4; poste `cableM` 50, `maxCables` 10.
- **Simulação** (`World.Cables.cs`, novo): `Cable` (id, pontas, itens gastos) em `WorldState.Cables` (save);
  `ConnectCable(playerId, a, b)` (`no_socket`, `too_far`, `socket_full`, `already_connected`, `missing_items` — falha
  sem gastar), `SpawnCable(a, b)` (início/vitrine, sem custo), `RemoveCable(playerId, id)` (devolve; o que não cabe vai
  pro chão); desmontar uma ponta tira os cabos e devolve no reembolso. `CableError`/`CableItemsFor`/`CableLengthMm`
  públicos para a prévia do Unity. Comprimento = centro a centro (3D).
- **Vitrine:** `gerar_vitrine.py` gera `cables` por área (árvore de Prim: extrator, baterias e rastreadores até as
  fundações, respeitando alcance e tomadas) → `demo.json` (45 + 51 cabos); `SpawnDemo` liga os cabos. `DemoTests` verde.
- **Testes:** `CableTests` (11: rede por fundação, cabo une redes, custo por 0,5 m, alcance e poste, tomada cheia,
  falta de cabo, remover devolve, desmontar a ponta, base não conduz sem cabo, save/load, Fabricador e dados do cobre);
  testes antigos de energia/máquinas/robô/traje/veículos ligam as peças com `Wiring.All` (cabos sem custo).
- **Blender:** `depositos.py` + `copper_ore` (rocha escura, aglomerado com malaquita e cristais de cobre nativo, veios
  de cobre nas rachaduras; 2.510 tris); render `design/materiais/modelos/depositos/cobre_aprovados.jpg` (OptiX, ao lado
  de ferro, basalto e olivina). `materiais.py` + `copper_ore`, `copper_ingot`, `power_cable` (rolo). FBX + máscaras por
  `preparar_texturas.py` em `Art/Depositos` e `Art/Materiais`.
- **Ícones PROVISÓRIOS** (sem Codex): `item_copper_ingot.png` = lingote de ferro recolorido; `item_copper_ore.png` =
  olivina com os cristais girados para verde-malaquita; `power_cable` usa o `item_cable.png` que já existia (D39).
- **Unity:** `ToolBar` (barra vertical à direita, 4 espaços, 1–4/roda, estilo do PAD), `CableTool` (prévia em
  catenária verde/âmbar, metros e cabos, clique-clique liga, direito cancela), `CableViews` (cabos colocados; tomada =
  `Socket_Power` ou topo do modelo). `BuildMode.Current` (lembrar a última planta). **Não testado no Unity.**
- Falta: `Socket_Power` nos modelos, o laser escolhido pela barra no lugar do [Q] (hoje os dois convivem), barra de itens
  de 8 (mockups), cabo de alumínio (meio do jogo, alcance maior).
- **Texturas mais perto dos conceitos (11/12):** a pedido do Caio, 6 pacotes CC0 do ambientCG (PaintedMetal004/012,
  Metal038/054A/041B, Rubber004; 1K-JPG, ~40 MB, fora do repo) viram detalhe por material-base
  (`ferramentas/texturas/montar_texturas.py` → `kit_<base>_detail/normal.png`), mantendo a cor do Blender; chapas
  rebitadas geradas (`kit_plates_*`); shader ganhou `_Plates`/`_PlateTiling` e escorrido de ferrugem `_StreakColor`;
  `KitMaterialsSetup` aponta cada material-base para o seu conjunto (texturas sempre reatribuídas, valores ajustados no
  editor ficam). Prévia 2D conferida; **não testado no Unity**.

### 11/12/2026 — História, narração e configurações (D42)
- Decidido (Caio): premissa "A Pioneira", três vozes (IA do PAD, Controle da Missão, astronauta poucas vezes) e voz
  em inglês, PT-BR, espanhol e chinês simplificado; legendas em mais línguas.
- Proposta em `design/historia-narracao-e-configuracoes.md`: arco por atos, mistério da missão anterior, orçamento
  de falas, pipeline de tradução e voz por IA, regras de legenda e o menu de configurações. Nada implementado.
- Depois (Caio): cutscene de abertura (estação em órbita → cápsula → descida → sair em Jezero), mistério aprovado e
  nome do personagem escolhido pelo jogador (vozes usam o indicativo "Pioneira/o"). Roteiro de 8 planos no documento.
- **Terreno pelo caminho grátis (11/12, decisão do Caio: MicroSplat vira 2ª opção):** shader `Marte/Terrain` sem
  splat map (rocha triplanar com faixas de camadas por altura nas encostas, areia em duas escalas + manchas de
  cascalho no plano, mistura por altura, paleta D12 no material), com caminho de terreno instanciado (heightmap e
  normal do próprio Terrain) e de malha (horizonte/fundo). 3 pacotes CC0 do ambientCG (Ground088, Ground111, Rock061,
  ~26 MB, fora do repo) → `montar_terreno.py`. `JezeroWorldInfo.terrainMaterial` + `TerrainStreamer` aplica nos
  tiles; `FloatingOrigin` publica `_MarteOrigin`; menu `Marte → Visual → Setup Terrain Material` (também no Setup
  Lighting e no fim do Import Jezero). Simulação 2D no tile `Jezero_2_0` conferida. **Não compilado nem testado.**

### 11/12/2026 — Condução definitiva da energia e barra de itens (D42, versão B)
- **Condução (revisa a D40):** fundações/paredes/pisos não conduzem mais (`foundationM` e `FoundationLinks` saíram).
  `power.json` ganhou `baseM` (centro → encaixe mais longe, × 1,6: módulo 7,2 · câmara 2,4 · garagem 10,3 · corredor
  curto 2,4 · longo/janelas 4,8 · rampa 5,2 · hubs 3,9 · antepara 0,5) e `socket` (corredores, hubs e anteparas:
  `false`, conduzem sem tomada). `World.BaseLinks`: duas peças da base com os centros a até `baseM + baseM + 1 m`
  (X/Z) se ligam; um móvel (categoria "Móveis") dentro do `baseM` de uma peça da base, e não abaixo, recebe dela.
  `World.HasSocket` (o `CableTool` usa). `ponytail:` alcance em círculo, não os `Socket_*` reais.
- **Vitrine:** `gerar_vitrine.py` liga **todas** as peças com tomada de cada área numa árvore de cabos (Prim a partir
  da 1ª, alcance e tomadas como na simulação; poste no meio se faltar alcance — não foi preciso): 47 + 55 cabos.
- **Base inicial:** `start.json` hoje só tem MOXIE (RTG, rede própria) e o robô — não há módulos, então nenhum cabo
  inicial foi necessário.
- **Barra de itens (versão B):** `Player.Hotbar` (8 ids de item, -1 = vazio) + `SetHotbarSlot` (`invalid_slot`,
  `invalid_item`); Unity `ItemBar` (embaixo no centro, teclas 5 6 7 8 9 0 - =, nome por 2 s, apagado com 0, arrastar da
  grade do PAD, trocar/tirar arrastando os espaços); `hud-hint` subiu para cima da barra; o fantasma do arraste vai para
  a raiz (por cima da barra). Usar o item: `ponytail:` em `ItemBar.Select`. Clique direito → "Pôr na barra" **não**
  feito (o direito já divide a pilha).
- **Testes:** `CableTests` — módulos encaixados compartilham energia, móvel dentro do módulo recebe, fundações
  encostadas não ligam máquinas, máquina em fundação sem cabo fica sem energia (saíram o teste das fundações e o
  "base não conduz"); `InventoryTests.SetHotbarSlot_…` (validação + save/load); `Wiring.All` liga só peças com tomada.
  `dotnet build` sem avisos, `dotnet test` 110/110. **Não testado no Unity.**

### 11/12/2026 — Tomadas de energia nos modelos (D40, Blender)
- **Helper comum:** `kit_comum.power_socket` (caixinha cinza-escura ≈ 0,28 × 0,30 m, faixa `M_Trim`, 4 parafusos,
  bucha/isolador `M_Panel` + terminal `M_Metal`; devolve a matriz do empty **`Socket_Power`** na ponta da bucha, +Z pra
  fora) e `kit_comum.power_post` (a mesma caixa num poste curto); `fabrica.Mach.power(pos, n, post=False)`.
- **17 peças com tomada:** minerador, forno (atrás, longe da chaminé), montadora, MOXIE, sabatier, fabricador (atrás,
  +Y); extrator de umidade (lateral −X); extrator-domo e painel fixo (poste curto); rastreador (mastro, abaixo do
  giro); bateria (lateral +X, veneziana +X mais estreita); poste de energia (borne nos isoladores: `Socket_Power` −X
  e `Socket_Power_2` +X; `Cable_A/B` ficam); módulo da base (parede baixa a 225°); câmara de ar (lateral +Y);
  garagem (parede +X); pad de pouso (lateral do `ControlPillar`); poste de recarga (atrás). Portas (`In_/Out_/Pipe_`)
  e demais empties conferidos antes/depois: **nenhum mudou**. O empty `Power` antigo continua (o `PowerView` usa).
- **FBX + máscaras** refeitos com `preparar_texturas.py` (só `Socket_Power` novo + malha do corpo diferentes).
  Miniaturas não refeitas (a caixinha quase não aparece). Móveis (estação do traje, bancada, hidroponia, terminal,
  computador) ficaram sem tomada: recebem pela base (`baseM`).
- **`CableViews.cs`:** `Socket_Power` exato tem prioridade; senão o primeiro `Socket_Power_*`; fallback no topo dos
  bounds mantido.
- **Prévia:** `ferramentas/blender/preview_cabos.py` (importa os FBX, gira cada peça para a tomada olhar o poste,
  catenária igual à do Unity) → `design/energia/cabos-preview/v2_geral.png`, `v2_close_forno.png`,
  `v2_close_bateria.png`. **Não testado no Unity.**

## 11/12/2026 — Cenário com a cara da referência hud_B (mesas em camadas, céu, névoa) — escrito sem Unity
- **Pedido (Caio, DECISOES "Cenário"):** mapa com a cara de `design/prototipos/hud-barra/hud_B.jpg`, principalmente as
  montanhas do fundo (mesas/escarpas sedimentares em camadas, paredões, topo plano, talude, silhuetas em profundidade).
- **Pipeline (`ferramentas/terreno/`):** `estratos.py` novo (exagero vertical controlado + terraceamento com talude,
  paredão e topo plano, borda irregular por ruído, alturas de degrau variadas; só encostas; só fora da área jogável;
  mesas jogáveis listadas com terraços leves contados do topo). Usado por `exportar_heightmap.py` (tiles; confere que a
  base nivelada não muda → `metadata.json → estratos`) e `exportar_fundo.py` (refatorado em `grade_fundo`/`compor_fundo`;
  fundo a **50 m**). Parâmetros comentados em `mapa.json → estratos`. Autoteste `python estratos.py`.
- **Preview sem Unity:** `preview_cenario.py` + `ferramentas/blender/preview_cenario.py` (Cycles GPU) — CTX 20 m em
  cache + MOLA, mesmas funções do pipeline, câmera no pad olhando a borda da cratera (sudoeste). Rodadas em
  `design/cenario/preview/`: v1 relevo real, v2 degraus iguais a 100 m, v3 50 m + degraus variados, v4 final (exagero
  1,5); `comparacao.jpg` com a referência. As silhuetas em degraus com paredão e topo plano e a névoa lembram a
  referência; ainda faltam o chão rico (pedras de verdade), contraste/saturação e o recorte de erosão das mesas da
  imagem.
- **Unity:** `Marte/Mountains` (horizonte/fundo: camadas, faces íngremes escuras com sulcos, poeira nos topos, névoa
  por distância + altura com brilho para o sol), `MarsSky.shader` (3 cores, brilho do sol de dia, halo azul só no pôr
  do sol, nuvens altas animadas; compatível com o `SunCycle`), `Assets/Editor/MarsLook.cs` → **Marte → Visual → Apply
  Mars Look** (idempotente; o Setup World chama no lugar do `VisualSetup.Apply`). Rochas: não há espalhamento no Unity
  → registrado no ROADMAP. **Nada testado no Unity.**
- Convivência com o `Marte/Terrain` (plano de texturas, outra sessão): ele fica nos tiles; o horizonte/fundo passa
  para o `Marte/Mountains` quando o Apply Mars Look roda (depois do Import Jezero).
- **Céu (11/12, Caio):** sol com tamanho angular de verdade (`_SunDiscDeg`, 0,7°, borda suave) em vez do disco gigante
  de borda dura; brilho em volta suavizado; nuvens altas (cirros) removidas do `MarsSky.shader` (pareciam fumaça).

### 11/12/2026 — Pés das pernas no chão e menus de setup no PC Xeon
- **Pés auto-niveladores (Caio: "os pés não estão se ajustando ao chão"):** o objeto `Legs` dos modelos (fundações,
  minerador, módulo, tubos, garagem) nunca era ajustado no Unity. `StructureViews.LevelLegs` agora, ao criar a peça,
  desce até o terreno (`JezeroWorldInfo.SampleHeight`, exposto em `SimulationHost.WorldInfo`) tudo o que está até
  0,2 m acima do pé mais baixo; o resto fica, então a coluna estica. Subida limitada a 8 cm; rovers e robôs ficam de
  fora. Precisa de Read/Write na malha: `Setup Build Models` liga só nos FBX com `Legs`. **Visto no Play: ainda não.**
- Rodados no Xeon: Setup Build Models (103 prontos), Setup Kit Materials (63 peças, 294 variantes), Setup Terrain
  Material, Apply Mars Look; cena salva. Animações/texturas/modelos feitos no PC do trabalho depois do commit
  `9e4b753` não estavam no GitHub (falta push de lá).
- **Animações de veículo importadas (Xeon, 11/12):** `Marte → Characters → Import Vehicle Animations` rodado: 5 clipes
  (`Enter_Open`/`Exit_Open` 2,0 s, `Enter_Cab`/`Exit_Cab` 2,58 s, `Drive_Idle` 4,0 s) no `Astronaut.controller`; 3 avisos
  genéricos de importação do Unity, sem erro. **Não testado no Play** (rover, cabine, garagem).
