# Unity — apresentação do jogo

Unity **6000.3.25f1 (6.3 LTS)**, URP. Só apresentação, input, câmera, UI e áudio; a lógica do jogo vive em
`../Simulation/` (D5). Nunca editar `.unity`/`.prefab`/`.meta` à mão — tudo é montado por editor scripts.

## Montar o projeto do zero (clone novo)

Os tiles de terreno, o horizonte, o fundo e os materiais gerados **não estão no Git** (~1,4 GB). Para recriar:

0. **`dotnet build`** na raiz do repositório: compila a simulação (`../Simulation`) e copia `Simulation.dll` + dependências
   para `Assets/Plugins/Marte/` e os `Data/*.json` para `Assets/StreamingAssets/Data/`. **Sem isso o Unity não compila.**
   Rodar de novo sempre que mudar `Simulation/` ou `Data/`.

1. Gerar o terreno: `ferramentas/terreno/` → `python exportar_heightmap.py` e depois `python exportar_fundo.py`
   (1ª vez ~25 min, baixa os dados da USGS).
2. Abrir o projeto no Unity 6.3 e rodar os menus:
   - **Marte → Terrain → Import Jezero** (~4,5 min, 700 tiles) — cria `Assets/Resources/Terrain/` e `Assets/Terrain/`;
   - **Marte → Scene → Setup World, Water and Player** — monta a cena (`Assets/Scenes/SampleScene.unity`).
3. Salvar a cena.

Outros menus: **Import Landmarks Only** (só os marcos, depois de mudar `marcos.json`), **Import Backdrop Only** (só o fundo), **Render Stamp Previews** (compara stamps de relevo).

## Controles (teste)

| Tecla | Ação |
|---|---|
| W A S D + mouse | andar / olhar |
| Shift | correr (60 m/s — valor de teste para explorar) |
| Espaço | pular |
| **F** | liga/desliga **voo**: WASD na direção do olhar, Espaço sobe, Ctrl desce, Shift acelera (80 → 400 m/s) |
| **M** | nomes dos marcos: próximos (3 km) → todos → esconder |
| **Tab** | abre/fecha o **PAD** (tablet do antebraço, D18/D20) com zoom a partir do braço; **Esc** também fecha; **1–4** trocam de aba (Inventário · Traje · Mapa · Construção) |
| PAD · Inventário | **arrastar** move/troca/junta · **clique direito** divide (metade vai para o 1º espaço vazio) · **arrastar para fora** da tela do PAD descarta no chão · **Ordenar** junta e ordena por categoria · passar o mouse mostra nome, total e "usado em" |
| PAD · Traje | clicar em **Carga 1/2** encaixa um módulo de carga do inventário (+6 espaços) ou tira (só com a última fileira vazia) |
| PAD · Mapa | **roda do mouse** = zoom no cursor · **arrastar** = mover · **clique** = escolher setor · **Varrer setor** = satélite (um por vez; com ele ocupado, entra na fila; de novo = cancelar) · **botão direito** = marcar/tirar destino (ícone e distância na HUD) · depósitos: ferro aparece depois da varredura, solo marciano sempre |
| PAD · Construção | categorias e cartões de `Data/buildings.json`; "Colocar planta" ainda só avisa (modo construção = Fatia 1, passo 7) |
| **Botão esquerdo** (segurar, mirando um nó de recurso a até 8 m) | **coletor a laser** (D18): 1 item a cada 2–4 s conforme o teor |
| **F2** | teste: dá minério de ferro, solo marciano, lingotes, placas, concreto e 1 módulo de carga |
| Esc / clique | solta / prende o mouse |

## Arquitetura do mundo (`Assets/Scripts/World/`)

| Script | O que faz |
|---|---|
| `JezeroWorldInfo` | ScriptableObject gerado pelo import: tamanho do mapa (tiles X/Z), altura, água, início, área jogável, horizonte e fundo |
| `TerrainStreamer` | No objeto **World** (raiz, na origem). Carrega tiles completos (`Resources/Terrain/Jezero/Jezero_x_z`) num raio de 2,5 km, com antecipação na direção do movimento, e descarrega a 3,2 km. Monta o **horizonte** (1 malha de 31 m por tile, some quando o tile carrega) e o **fundo** (100×100 km, só visual). Roda também fora do Play, em volta da câmera da aba Scene (objetos `DontSave`, nunca salvos na cena) |
| `HorizonBuilder` | Gera as malhas do horizonte e do fundo, com "saia" nas bordas e normais contínuas entre pedaços |
| `FloatingOrigin` | No jogador: a cada 1 km recentraliza todos os objetos raiz. Posição verdadeira = `FloatingOrigin.ToTrueWorld(pos)` |
| `MapBoundary` | No jogador: mantém dentro do retângulo do mapa (−300 m) e do **polígono jogável**; desliza ao longo do limite; aviso "SINAL DA BASE FRACO" a menos de 900 m (OnGUI provisório), **exceto a menos de 2 km da antena do Mirante** (corredor da trilha, D15) |
| `LandmarkMarkers` + `Landmark` | Objeto **Landmarks**: um poste colorido por tipo em cada marco de `ferramentas/terreno/marcos.json` (41) e o nome com a distância na tela (tecla M). Na aba Scene os nomes aparecem sempre. **Só provisório** (D16, Caio): serve para se localizar; o jogo final não terá marcador, cada marco vira a estrutura em si |

### Jogo (`Assets/Scripts/Game/`)
| Script | O que faz |
|---|---|
| `SimulationHost` | Objeto **Simulation**: carrega `StreamingAssets/Data`, cria o mundo da simulação (`Marte.Simulation.World`) com o **jogador local** e roda o tick fixo de 20/s. Tudo muda por `Apply(Command)` (D5); evento `StateChanged` para a UI |
| `SimGrid` | Células da simulação ↔ posição no mapa (célula de 4 m, provisório até a grade de construção) |
| `ResourceNodeViews` | Objeto **Resources**: nós de `Data/nodes.json` como rochas coloridas (ferro = ferrugem, solo marciano = bege; mais forte = teor mais alto) com colisor |
| `CollectorTool` | No jogador: mira pelo centro da tela; segurando o botão esquerdo manda `StartCollect`/`StopCollect` e desenha o raio; status na HUD (`hud-action`); efeitos de faíscas e fragmentos voando até a ferramenta |
| `FirstPersonArms` | No corpo do astronauta (`Player/Body`): alimenta o Animator (velocidade), esconde o capacete (só sombra), IK pro coletor (mão direita), tablet (antebraço esquerdo) e o "bombear" das mãos na corrida. `ToolTip` = origem do raio |
| `Waypoint` | Destino marcado no mapa (botão direito): ícone e distância na HUD, preso à borda da tela quando fora da vista |
| Astronauta | `Marte → Characters → Setup Astronaut`: FBX em `Art/Characters/Astronaut/` (fonte `arte/personagem/astronauta.blend`), Humanoid com mapa de ossos explícito (dedos fora de propósito), material URP e `Astronaut.controller`. Animações do Mixamo em `Art/Characters/Animations/Mixamo/` |
| `TabletController` (+ `.Inventory/.Suit/.Map/.Build.cs`, classe parcial) | Objeto **UI** (UI Toolkit: `Assets/UI/Tablet/Tablet.uxml` + `.uss`, `Assets/UI/MartePanelSettings.asset`): **PAD** (D20) com 4 abas; lê o jogador/mundo na simulação e manda comandos (`MoveSlot`, `SplitSlot`, `DropSlot`, `SortInventory`, `Equip/UnequipCargoModule`, `ScanSector`, `CancelScan`); depósitos e destino (`Waypoint`) na aba Mapa. O mapa lê os marcos e o limite do `JezeroWorldInfo` (`Resources/Terrain/JezeroWorldInfo`). Enquanto aberto, trava o controle do jogador e esconde os nomes dos marcos. Imagens em `Assets/UI/Tablet/Images/`, geradas por `ferramentas/ui/gerar_imagens_pad.py` |

`Assets/Scripts/Player/FirstPersonController.cs` — controle em 1ª pessoa (Input System). Olhos a **1,75 m** do chão; o jogador nasce no pad de pouso olhando para a Mesa do Terraço (D16, `JezeroWorldInfo.startYaw`).
`Assets/Shaders/MarsSky.shader` — céu em gradiente (paleta D12); a parte abaixo do horizonte tem a cor da névoa.

### Coordenadas
- **Unity:** origem no centro do mapa (antes do floating origin), x → leste, z → norte, 1 unidade = 1 m.
  Altura: `y = (h_real − min_codificado) × 2` (exagero vertical D8).
- **Mapa (pipeline):** metros a partir do canto sudoeste do mapa atual.
- **Referência (edições, início, área jogável):** metros a partir do canto sudoeste do mapa 25×25 original.
  `mapa = referência + desloc` (`metadata.json → referencia`; hoje desloc_x = −3000 m).

## Editor scripts (`Assets/Editor/`)
`JezeroMetadata` (lê `ferramentas/terreno/saida/metadata.json`), `JezeroTerrainImporter`, `JezeroSceneSetup`,
`StampPreview`.

## MCP
`CoplayDev/unity-mcp` (pacote em `Packages/manifest.json`), modo **stdio**, telemetria desligada. Configuração do
cliente em `../.mcp.json`. Na janela **Window → MCP for Unity**: Transport = Stdio, sessão ativa.
