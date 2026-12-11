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
   - **Marte → Visual → Setup Lighting and Post-processing** — câmera com pós-processamento (SMAA), perfil `Assets/Settings/MarsVolumeProfile.asset` (tonemapping Neutral, cor, bloom, vinheta), sombras até 300 m (4 cascatas, mapa 4096) e SSAO mais forte no URP ativo. O Setup World já chama isso no fim.
   - **Marte → Visual → Setup Terrain Material** (também roda no Setup Lighting e no fim do Import Jezero) — shader `Marte/Terrain` (`Assets/Shaders/Terrain.shader`) sem splat map: rocha triplanar com faixas de camadas nas encostas, areia e cascalho no plano, cores da paleta D12. `Art/Shared/Terrain/MarsTerrain.mat` vai nos tiles (`JezeroWorldInfo.terrainMaterial`, aplicado pelo `TerrainStreamer`) e `MarsTerrainFar.mat` no horizonte/fundo. Coordenadas de mundo seguem a origem flutuante pelo global `_MarteOrigin` (`FloatingOrigin`).
   - **Marte → Visual → Setup Kit Materials** (depois do Setup Build Models) — shader `Marte/Kit` (`Assets/Shaders/Kit.shader`): materiais-base em `Art/Shared/Kit/Kit_*.mat` (Paint, Coated, Metal, Rubber, Rough) e, por peça, variantes em `Art/<pasta>/Materials/<slot>__<peça>.mat` com a cor do Blender e a máscara da peça (UV1). Ajustar um material-base muda todas as peças. Para reler a cor de um FBX regerado, apagar as variantes da peça e rodar de novo.
   - **Marte → Visual → Apply Mars Look** — o visual da referência `design/prototipos/hud-barra/hud_B.jpg` (idempotente;
     o Setup World já chama no fim): roda o Setup Lighting acima e depois troca o material do **horizonte/fundo** por
     `Assets/Materials/MarsMountains.mat` (shader `Marte/Mountains`), acerta o céu, a névoa, o sol e o pós. Detalhes
     em "Visual de Marte" abaixo.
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
| **E** (perto da porta do motorista de um veículo dirigível) | **dirigir**: o astronauta sobe e senta (clipe `Enter_Open`/`Enter_Cab`, câmera 3ª pessoa); **E** de novo, abaixo de 1,5 m/s, desce pelo lado (`Exit_*`). Dirigíveis: rover aberto, rover minerador, rover pressurizado, caminhão de carga (`Data/vehicles.json`; o trator fica de fora: esteiras, sem `Driver`) |
| Dirigindo: **W / S** | acelera · freia (andando pra frente) e dá ré · **A / D** esterça · **Espaço** freio de mão |
| Dirigindo: **mouse** | gira a câmera em volta do rover (volta pra trás ao acelerar) · **V** 1ª/3ª pessoa · **L** faróis · **R** desvira |
| Bateria do veículo | HUD embaixo (%); gasta acelerando, recarrega parado a até 8 m de um **poste de recarga** (`Data/vehicles.json`) |
| **E** (mirando uma máquina: extrator, forno, montadora, depósito, Fabricador, MOXIE…) | **painel da máquina** (D36): receita (**Trocar receita**), estoques com ícones (entrada: **clique** põe do inventário, **botão direito** tira; saída: **clique** tira), barra de progresso, ritmo/min, estado e **Melhorar para Mk2/Mk3** (1 kit de melhoria). **E** ou **Esc** fecha |
| **E** (a pé, atrás da traseira de um veículo) | **porta-malas** (D39): a grade do veículo (rover aberto 8, minerador 16, pressurizado 20, caminhão 40 espaços, `Data/vehicles.json`) ao lado do inventário; **clique** numa pilha do porta-malas tira, **clique** numa pilha do inventário põe. O E de dirigir continua perto da porta do motorista (a posição separa os dois) |
| Batidas e vida do veículo | bater acima de `crashMinKmh` (velocidade no sentido do contato) tira vida (`(km/h − crashMinKmh) × crashDamagePerKmh` ‰). Vida na HUD ao dirigir; **0% = não anda** ("Veículo danificado — leve à garagem"; ainda dá para estacioná-lo pela porta da garagem se estiver a até 25 m) |
| **E** (mirando a **bancada de mecânico** no fundo da garagem) | **vida dos veículos** (D39): os veículos estacionados nesta garagem com barra de vida e bateria e o botão **Consertar** (custo = `repairPer10` × cada 10% de dano, arredondado para cima; os itens saem do inventário) |
| **E** (mirando a caixa laranja no chão) | pega a **pilha** (itens de máquina desmontada / descartados) |
| **X** (mirando uma peça) | desmonta; o que estava dentro da máquina ou do tubo cai no chão como pilha |
| **1–4** / **roda do mouse** (PAD fechado) | **barra de ferramentas do traje** na borda direita (D24/D40): **1 Coletor** (o laser só funciona aqui) · **2 Projetor de construção** (retoma a última planta; Tab → Construção escolhe outra; com planta na mão a roda gira o holograma) · **3 Desmontar** (clique: o cabo ou a peça na mira sai; material e cabos voltam) · **4 Cabo de energia** (quantidade de cabos no espaço) |
| **5 6 7 8 9 0 - =** (PAD fechado) | **barra de itens** embaixo no centro (D42, versão B): seleciona o espaço e mostra o nome do item acima da barra por ~2 s. Cada espaço aponta para um **tipo** de item (ícone + total no inventário; com 0 fica apagado, não some). Atribuir: com o PAD aberto, **arrastar** um item da grade para o espaço; arrastar um espaço para outro troca, para fora da barra tira. A ferramenta ativa continua a da direita (só atalho por enquanto) |
| Ferramenta **Cabo** | clique numa peça com tomada (`Data/power.json`) → cabo provisório até a mira, **verde** (no alcance e com cabos) ou **âmbar**, com comprimento e quantos cabos vai gastar; clique na 2ª peça liga (`ConnectCable`); **botão direito** cancela |
| PAD · Construção · Fabricador | **+1** / **+lote** por receita (o material sai do inventário na hora), fila real com progresso e tempo, **✕** cancela e devolve o material; peças prontas ficam na bandeja do Fabricador (E nele) |

### Montar a primeira linha (D36)
1. **F3** (construção livre) ou **F2** (itens de teste). Aba Mapa: um depósito de ferro perto da base.
2. PAD → Construção → **Extrator**: coloque **em cima do depósito** (fora dele o PAD recusa: "precisa ficar sobre um
   depósito"; um extrator por depósito).
3. **Tubo de cápsulas**: aproxime a ponta da **porta laranja** (saída) do extrator — encaixa sozinho. Mais tubos
   encaixam na ponta do anterior (curva também).
4. **Forno**: aproxime a **porta azul** (entrada) da ponta do tubo — encaixa. Mais um tubo na porta laranja do forno
   e o **Depósito** (caixa) na ponta (porta na lateral +X da caixa).
5. **Energia**: painel solar / bateria / poste perto (Data/power.json, `reachM`). Sem rede a luz fica **vermelha**.
6. Luz verde = trabalhando; âmbar = sem entrada / saída cheia / energia parcial. O holograma em cima mostra o ritmo.
   Os itens andam nas bandejas pelo tubo; olhe o Depósito + **E** para ver os lingotes chegando.
- Console: `port X of the model is … away from Data/buildings.json` = o modelo e os dados discordam (o jogo usa os
  dados); ajustar `ports` em `Data/buildings.json` ou o empty no Blender.

### Vitrine de fábrica: onde fica e como desligar (TESTE)
Fábrica pronta perto da base para ver tudo funcionando (contraria a D29 de propósito; ver DECISOES, D36).
Montada ao criar o mundo novo, junto com `start.json` (`SimulationHost.SpawnDemo`).
- **Linha do ferro:** no depósito de ferro médio (14,50; 13,62 km), **~280 m a lés-nordeste do pad**. Extrator no
  depósito → tubo → conector (divide) → 2 Fornos (norte e sul) → conector (junta) → Montadora (placas) → Depósito,
  e a outra saída da junta leva lingotes a um Depósito entre os fornos. A linha corre ~46 m para oeste (para o lado
  do pad); 40 rastreadores + 4 baterias ao sul.
- **Linha do basalto + fluidos:** no depósito de basalto médio (14,02; 13,62 km), **~260 m a oés-noroeste do pad**.
  Extrator → Forno (concreto) → Depósito; ao norte, extrator de umidade, MOXIE e reator de metano lado a lado
  (estoque interno, sem cano; o reator fica "sem entrada" até existir cano de água). O **extrator de umidade v2
  (domo)** fica na fundação logo ao sul do v1, para comparar as duas versões (D40). 45 rastreadores + 5 baterias ao sul.
- Tudo em fundações, num plano só (altura = ponto mais alto do terreno sob a área; aviso no Console se o terreno
  variar mais de 0,5 m). Baterias começam vazias: carregam no 1º dia e seguram a noite.
- **Desligar:** `"enabled": false` em `Data/demo.json` (e `dotnet build` para copiar). **Mudar:** editar e rodar
  `python ferramentas/vitrine/gerar_vitrine.py` (posições saem das portas de `buildings.json`) e
  `dotnet test` (`DemoTests` confere encaixes, itens chegando e energia).

### Testar no Xeon — cobre, cabos de energia e barra de ferramentas (D40, 11/12/2026, escrito sem Unity)
1. `dotnet build` → **Marte → Setup Build Models** (entram `Depositos/copper_ore` e `Materiais/copper_ore`,
   `copper_ingot`, `power_cable` pelos FBX). Console sem erro de compilação (`ToolBar`, `CableTool`, `CableViews` nunca
   compilaram no Unity).
2. Mundo novo: barra vertical na **borda direita**, 4 espaços, o 1 (Coletor) em ciano com o nome ao lado; o 4 mostra
   **100** (rolo do pouso, na caixa da base: pegue e confira). 1–4 e a roda trocam; com o PAD aberto 1–4 continuam
   trocando de aba e a barra não muda. No 2/3/4 o laser some da mão e o clique esquerdo não coleta.
3. **Depósitos de cobre**: 3 perto do pad (~180 m SE, ~250 m SO, ~350 m N) com o modelo novo (rocha escura, malaquita
   verde, veios de cobre). Coletar à mão → "Minério de cobre" com ícone provisório. Forno: receita **Lingote de cobre**;
   Montadora: **Cabo** (1 lingote → 8); Fabricador: cabo (1 → 6).
4. **Vitrine**: as duas linhas continuam produzindo de dia e de noite; cabos pretos pendurados do extrator e de cada
   bateria/rastreador até as fundações (`demo.json` gerado com `cables`). Se a catenária ficar feia, ajustar
   `CableViews.Catenary` (flecha = 0,1 m + 4% do vão) e a largura `Width`.
5. **Ferramenta Cabo (4)**: mirar uma bateria → clique → linha da tomada até a mira, verde perto e âmbar passando de
   25 m ou sem cabos; texto com metros e cabos; clicar num painel liga (os cabos saem do inventário, a luz do painel/rede
   muda); botão direito cancela. Poste de energia estica até 50 m. Peça sem `Socket_Power` usa o **topo** do modelo
   (módulos da base: o topo do domo — se ficar estranho, pôr empties `Socket_Power` nos modelos).
6. **Desmontar (3)**: mirar um cabo (a ~0,35 m da linha) → "Cabo de energia — clique: remover" → os cabos voltam.
   Desmontar uma ponta tira o cabo junto (e devolve). **X** continua desmontando a peça mirada, como antes.
7. **Projetor (2)**: escolher planta no PAD → a barra pula pro 2; botão direito larga a planta; 2 de novo retoma a última.
8. Base inicial: o MOXIE (RTG) segue com energia sem cabo. (Revisto pela D42: módulos/corredores encaixados **passam**
   energia entre si; ver o checklist da condução da base acima.)

### Testar no Xeon — condução da base e barra de itens (D42, 11/12/2026, escrito sem Unity)
1. `dotnet build` (copia `Data/` e a DLL) → Console sem erro de compilação (`ItemBar` nunca compilou no Unity;
   `CableTool` agora usa `World.HasSocket`).
2. **Fundações não conduzem:** máquina em cima de fundação **sem cabo** fica com a luz vermelha (sem energia); com cabo
   até uma bateria/painel, verde. Fundação encostada em outra não liga nada.
3. **Vitrine:** as duas linhas continuam produzindo de dia e de noite, agora com **todas** as máquinas, painéis e
   baterias ligados por cabo (47 + 55 cabos, nenhum poste foi preciso). Conferir que nenhum cabo atravessa uma máquina
   de um jeito feio.
4. **Base:** construir módulo + corredor + módulo **encaixados** (snap) e ligar só o 1º módulo por cabo a uma bateria
   carregada: o 2º módulo acende também. Um móvel com energia (terminal de parede, estação do traje, hidroponia,
   bancada, computador) dentro do módulo funciona sem cabo. Corredor/hub/antepara **não** aceitam cabo (a ferramenta
   Cabo não mostra "puxar cabo daqui"). Se um módulo encaixado não ligar, aumentar o `baseM` dele em `Data/power.json`.
5. **Barra de itens:** 8 espaços embaixo no centro, vazios; a dica do canto (`hud-hint`) subiu para não ficar atrás.
   Tab → arrastar o minério de ferro para o 1º espaço → ícone + total; tirar todo o minério do inventário → o espaço
   fica apagado com **0**, sem sumir. Arrastar um espaço para outro troca; para fora da barra tira. O fantasma do
   arraste aparece **por cima** da barra. Com o PAD aberto a barra fica por cima só da borda de baixo do aparelho
   (se cobrir conteúdo, subir `.housing bottom` ou baixar `.hotbar bottom` em `Tablet.uss`).
6. PAD fechado: **5 … 0, -, =** selecionam (contorno ciano) e mostram o nome por ~2 s; espaço vazio mostra a dica.
   A ferramenta da direita **não** muda e o clique esquerdo continua sendo dela. No teclado ABNT2, `-` e `=` são as
   teclas ao lado do 0 (o Input System usa a posição física).
7. Salvar e carregar (quando houver save no Unity): a barra volta igual (`Player.Hotbar` está no estado).

### Testar no Xeon — robô único e extrator de umidade v2 (11/12/2026, escrito sem Unity)
1. `dotnet build` (copia `Data/` pro `StreamingAssets`) → **Marte → Setup Build Models** (some `robo_auxiliar_*`,
   entra `Fabrica/extrator_umidade_domo` pelo catálogo) → **Marte → Visual → Setup Kit Materials** → refazer as
   miniaturas se quiser (`miniaturas.py`). Console sem erro; o `Kit.shader` compila com o `_UVScroll` novo.
2. Mundo novo: **1 robô** (`robot_multi`) ao lado do MOXIE; nenhum robô de braço/limpeza no catálogo do PAD.
3. Robô: anda, para, trabalha (cintura, braços descem e voltam, cabeça olha), vira e volta. A textura das esteiras
   anda **no sentido certo** (senão `TrackUvSign = -1`) e em sentidos opostos na curva. Braços descendo para a frente
   (senão inverter `ShoulderDeg`/`ForeDeg`); cabeça olhando para baixo (`HeadTiltDeg`). A cada 2 paradas a mão
   direita troca garra → solda → escova, **uma só visível**.
4. Bateria baixa: vai ao poste/estação e volta (como antes, agora rolando as esteiras).
5. Vitrine do basalto: **extrator v1 e v2 lado a lado** (v2 ao sul do v1); os dois produzem água; o v2 com `Glow`
   pulsando, gotas descendo pelo vidro (sem atravessar o vidro: senão baixar `DripDrop`), visor subindo e descendo,
   vapor no topo. Construir o v2 pelo PAD ("Extrator de umidade (domo)").

## Visual de Marte (cenário hud_B, `Marte → Visual → Apply Mars Look`)
Objetivo (DECISOES, "Cenário (Caio)"): a cara de `design/prototipos/hud-barra/hud_B.jpg` — mesas em camadas no fundo,
céu caramelo com nuvens finas, sol enevoado, poeira que lava o que está longe, luz quente. Preview sem Unity:
`design/cenario/preview/` (`comparacao.jpg`; gerado por `ferramentas/terreno/preview_cenario.py`).

| Peça | Onde | Ajuste fino |
|---|---|---|
| **Forma das mesas** (terraços, paredões, talude, exagero) | pipeline Python: `ferramentas/terreno/mapa.json → estratos` (`estratos.py`), nos tiles fora da área jogável e no fundo (agora a **50 m**) | editar o JSON → `exportar_heightmap.py` + `exportar_fundo.py` → Import Jezero (ou Import Backdrop Only se só o fundo mudou) |
| **Material do horizonte/fundo** `Marte/Mountains` (`Assets/Shaders/Mountains.shader`, `Assets/Materials/MarsMountains.mat`) | camadas por altura (`_StrataFine` 16 m, `_StrataCoarse` 62 m, `_FineWeight`, ondulação `_StrataWobble`/`_WobbleScale`) somem para a média quando ficam menores que um pixel; faces íngremes mais escuras com sulcos verticais (`_SlopeStart/End`, `_SteepDark`, `_GullyScale`); chão em manchas (`_GroundDark/Light`, `_GroundScale`); poeira clara nos topos planos altos (`_Dust`, `_DustHeight` em y do Unity) | inspector do material (o menu **não** sobrescreve; apagar o .mat volta aos valores iniciais) |
| **Névoa de poeira** | `RenderSettings` (Exponencial, densidade **0,00004**, cor `#DB8766`): os tiles usam o fog do URP; o `Marte/Mountains` lê a mesma densidade/cor e soma **altura** (`_HazeHeight`: rareia acima da câmera), brilho para o lado do sol (`_HazeSunColor`, `_HazeSunPower`) e 100% depois de `_HazeFullStart/End` (38–48 km: a borda do fundo nunca aparece) | constantes `FogDensity`/`Dust` no topo de `Assets/Editor/MarsLook.cs`; propriedades `_Haze*` no material |
| **Céu** `Marte/Sky Gradient` (`Assets/Materials/MarsSky.mat`) | 3 cores (horizonte `#F7B080` → meio `#D38C70` → zênite `#B3786B`), brilho quente do sol de dia (`_SunGlow*`), halo **azul só com o sol baixo** (`_SunsetSharpness`, D12), nuvens altas animadas (`_Cloud*`: opacidade, cobertura, escala, esticamento, direção, velocidade). O `SunCycle` continua escurecendo/apagando tudo à noite | cores: constantes `Sky*` no `MarsLook.cs` (reaplicadas a cada execução); o resto no material |
| **Sol** | luz direcional `#FFD6AD`, intensidade 2,4 (o `SunCycle` usa como valor de dia) | `SunColor`/`SunIntensity` no `MarsLook.cs` |
| **Pós** (`Assets/Settings/MarsVolumeProfile.asset`) | Neutral (ACES puxa o caramelo para laranja-avermelhado), exposição +0,15, contraste 18, saturação 12, filtro quente, balanço de branco +12/+3, bloom 0,45, vinheta 0,22 | constantes `Post*`/`Bloom*` no `MarsLook.cs` |

**Ordem:** o `Import Jezero` (e o `Setup Terrain Material`) põe o `MarsTerrainFar.mat` no horizonte de novo — rode o
**Apply Mars Look** (ou o Setup World, que já chama) **depois** deles. Os tiles perto (até 2,5 km) continuam com o
`Marte/Terrain`. **Pedras espalhadas:** ainda não existe espalhamento no Unity (próximo passo, ver ROADMAP).

### Testar no Xeon — cenário hud_B (11/12/2026, escrito sem Unity)
1. `ferramentas/terreno/`: `python estratos.py` (autoteste) → `python exportar_heightmap.py` (confira no log
   `estratos: {... 'protegidos': {'base_central': 0.0}}` — tem que ser 0) → `python exportar_fundo.py` (fundo 2001×2001).
2. Unity: **Marte → Terrain → Import Jezero** → **Marte → Scene → Setup World, Water and Player** (já roda o Apply Mars
   Look) → salvar a cena. Console sem erro; `Mountains.shader` e `MarsSky.shader` compilam (nunca compilaram).
3. Do pad, olhar para o **sudoeste** (borda da cratera atrás da Mesa do Terraço, à direita): mesas em degraus com
   paredão e topo plano, camadas visíveis, névoa clareando o que está longe, sem faixas tremendo (senão subir o fator
   1,5 do `fwidth` em `Bands`). Comparar com `design/cenario/preview/v4.png`.
4. Emenda tiles (2,5 km) → horizonte: cor parecida (senão aproximar `_GroundDark/Light`/`_Rock*` das cores do
   `MarsTerrain.mat`). Borda do mapa: sem degrau visível entre horizonte e fundo.
5. Céu: nuvens finas andando devagar; sol pequeno esbranquiçado com brilho quente; no fim da tarde o halo fica azul;
   à noite nuvens escuras, estrelas e luas como antes.
6. Desempenho: o fundo passou a ~4 M vértices (256 pedaços). Se pesar, `mapa.json → fundo.espacamento_m: 100` e
   regerar o fundo (Import Backdrop Only).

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
| `SimGrid` | Células da simulação ↔ posição no mapa (célula = `World.CellMm`, 4 m: depósito sob o extrator e pilhas no chão) |
| `MachineView` | Máquinas (extrator, receitas, Fabricador): luz `StatusLight` pelo **estado** (verde trabalhando, âmbar sem entrada/saída cheia/energia parcial, vermelha sem energia) e **holograma de ritmo** (TextMesh) no `RatePanel` do modelo |
| `MachineAnimator` | Animações **leves** das máquinas trabalhando (lista aprovada na D38): só **trabalhando** (estado `Working`/`LowPower`), no **ritmo da energia** (`Structure.Power` ‰; parada = tudo congela onde estava, o que mostra o gargalo), a **≤ 60 m** da câmera e com o `Body` visível (checagem a cada 0,25 s). Partes do modelo achadas pelo nome (`fabrica.py`): **Extrator** `DrillHead` gira e "soca" (poeira no furo); **Forno** `Glow` pulsa laranja + fumaça às vezes no `Smoke_Point`; **Montadora** `RobotArm_1/2` → `_Upper` → `_Fore` pegam, giram e soltam (alternados), faísca ao soltar; **MOXIE** `Fan` gira atrás da grade, `Glow` ciano "respira"; **Reator de metano** `Coil` brilha, `Gauge_Needle` oscila, `Valve` sobe com sopro de vapor no `Steam_Point`; **Extrator de umidade** `Auger_1..3` giram, `WaterLevel` sobe e desce no visor, vapor no `Steam_Point`; **Extrator de umidade (domo, v2)** `Glow` (solo aquecido) pulsa quente, `Drips` descem devagar pelo vidro e recomeçam (`DripDrop`/`DripPeriod`), `WaterLevel` e vapor como no v1; **Depósito** o LED (`M_Screen`) pisca quando chega item. Emissão por `MaterialPropertyBlock` (sobre uma cópia do material com `_EMISSION`, compartilhada); partículas: 1–2 `ParticleSystem` pequenos por máquina (helpers `AirlockView.Soft`), só por rajada (`Emit`), 10–24 partículas no máximo. **Ajuste:** velocidades, amplitudes, intervalos e cores são constantes no topo do arquivo (`DrillSpinDeg`, `ArmUpperDeg`, `FanSpinDeg`, `NeedleMidDeg`...) — o sinal de cada constante de giro escolhe o sentido |
| `MachinePanel` | Painel da máquina (D36), feito em código dentro do UIDocument do PAD (classes `.machine-panel*` no `Tablet.uss`); aberto pelo `BuildMode` com **E**. Comandos `SetRecipe`, `MachineInsert`, `MachineTake`, `UpgradeMachine` |
| `TubeFlowView` | Tubo de cápsulas: bandejas com os itens **reais** da simulação (`Structure.Cargo/CargoPos`, mm a partir do `Socket_A`), deslizando entre ticks; item sem modelo em `Art/Materiais` vira um bloco |
| `VehiclePanel` | Telas da D39 em código no UIDocument do PAD (mesmas classes do `MachinePanel`): **bancada de mecânico** (aberta pelo `BuildMode` mirando o objeto `MechanicBench` do modelo da garagem; `VehiclesIn`, `RepairCost`, `RepairVehicle`) e **porta-malas** (aberto pelo `RoverView` atrás do veículo; `TrunkPut`/`TrunkTake`). Adicionado pelo `StructureViews` |
| `DropViews` | Pilhas no chão (`ItemDrop`): caixa laranja no centro da célula; **E** pega (`PickUpDrop`) |
| `ResourceNodeViews` | Objeto **Resources**: nós de `Data/nodes.json` como rochas coloridas (ferro = ferrugem, solo marciano = bege; mais forte = teor mais alto) com colisor |
| `CollectorTool` | No jogador: mira pelo centro da tela; segurando o botão esquerdo manda `StartCollect`/`StopCollect` e desenha o raio; status na HUD (`hud-action`); efeitos de faíscas e fragmentos voando até a ferramenta |
| `FirstPersonArms` | No corpo do astronauta (`Player/Body`): alimenta o Animator (velocidade), esconde o capacete (só sombra), IK pro coletor (mão direita), tablet (antebraço esquerdo) e o "bombear" das mãos na corrida. `ToolTip` = origem do raio |
| `RoverView` | Veículos de `Data/vehicles.json` (D32: rover aberto, minerador, pressurizado, caminhão): entrar/sair com **E** (clipes do astronauta; quadril preso no empty `Driver` + 0,12 m; `Board()`/`HoldSeat()` também usados pela garagem), física arcade num `Rigidbody` (mola por raycast em cada roda, gravidade de Marte só no rover, aderência limitada pela carga → derrapa), câmera 3ª pessoa/1ª (V), faróis (L), desvirar (R), poeira das rodas de trás. Bateria na simulação (`SetVehicleMotor`; `MoveStructure` a cada 2 s e ao estacionar). Parado = cinemático. D39: batida acima do limiar → `DamageVehicle` (`OnCollisionEnter`, 0,5 s entre batidas); vida 0 = sem tração; atrás da traseira → **[E] Porta-malas** (`VehiclePanel`) |
| `SunCycle` | Adicionado pelo `SimulationHost`. Luz direcional segue o relógio da simulação (`World.SolTick`, D34): nasce no leste, passa pelo sul, põe no oeste; à noite apaga e o ambiente, o céu (cópia do material `Marte/Sky Gradient`, sem disco do Sol) e a névoa escurecem. O céu noturno tem estrelas, **Fobos** (disco irregular escuro com fases, cruza oeste → leste em ~5 min, eclipse parcial quando passa na frente do Sol), **Deimos** (ponto brilhante lento) e a **Terra** (ponto azulado logo após o pôr do sol). Luzes quentes da base, garagem, hubs e postes acendem à noite se a rede tem energia. Linha `hud-power`: hora do sol (06:00 nasce, 18:00 põe) e a rede mais perto (gera/usa kW, bateria %, aviso de falta) |
| `BedView` | Beliche (D21): à noite, perto da cama, **E** dorme — tela escurece, `SimulationHost.SkipToSunrise()` roda a simulação rápido até o amanhecer (a fábrica continua) e a tela volta. Usa a linha `hud-airlock` |
| `FabricatorView` | Fabricador (impressora 3D): pela janela, o pórtico (`Gantry`) e a cabeça (`PrintHead`) percorrem cada camada em zigue-zague enquanto a peça (modelo do item em `Art/Materiais`) cresce da mesa (`PrintBed`), com as camadas novas brilhando quentes (shader `Resources/Printing.shader`, `Marte/Printing`); pronta, vai para a gaveta (`OutputTray`). Lê a **fila real** (`World.FabricatorLot`: item, peça atual, progresso); sem lote, o cabeçote fica parado no canto. Item sem modelo vira forma simples (placa, perfil I, cilindro) |
| `ToolBar` | **Barra de ferramentas do traje** (D24, layout D40): instala-se sozinha (com `CableViews` e `CableTool`, `RuntimeInitializeOnLoadMethod`, sem mexer na cena). Vertical na borda direita, 4 espaços (`Tablet.uss` `.toolbar`/`.tool`), teclas 1–4 e roda; liga/desliga o `CollectorTool` (laser só no 1), retoma a última planta no 2 (`BuildMode.Current`), Desmontar no 3 (clique: cabo mirado → `RemoveCable`, senão `RemoveStructure`), quantidade de cabos no 4. Texto da ferramenta na linha `hud-tool`. Instala também a `ItemBar` |
| `ItemBar` | **Barra de itens** (D42, versão B): 8 espaços embaixo no centro (`Tablet.uss` `.hotbar…`), teclas 5–0, `-`, `=`; lê `Player.Hotbar` (simulação, vai no save) e conta o item no inventário; nome acima da barra por 2 s; com o PAD aberto recebe o arraste da grade (`TabletController` → `SetHotbarSlot`), troca/tira arrastando os próprios espaços. Usar o item: ponto `ponytail:` em `Select` (sem consumíveis ainda) |
| `CableTool` | Ferramenta 4 (D40): 1º clique numa peça com tomada, cabo provisório (catenária) até a mira, verde/âmbar pela mesma conta da simulação (`World.CableError`, `CableItemsFor`), 2º clique → `ConnectCable`, botão direito cancela |
| `CableViews` | Cabos colocados (`World.Cables`): uma catenária (`LineRenderer`, flecha 0,1 m + 4% do vão) entre as tomadas — empty `Socket_Power` do modelo se houver, senão o topo dos bounds. Recalcula a cada quadro (segue o FloatingOrigin). `Aim(ray)` acha o cabo mirado para o Desmontar |
| `PowerView` | Em toda peça com entrada em `Data/power.json`: luz `StatusLight` verde/âmbar/vermelha pela energia recebida (só consumidores), faixa `Charge_1..5` da bateria pelo nível, rastreador (`Head` + `Panel`) gira e inclina para o Sol (direções medidas do modelo pelo empty `Power`) |
| `RobotView` | Robô único (`robot_multi`, modelo `Veiculos/robo`, D39/D40): ciclo de enfeite (só apresentação) — anda `Leg` m, para e trabalha `WorkTime` s (`Waist` gira, braços `Arm_*`/`Fore_*` abaixam e voltam, `Head` olha em volta), vira no lugar e volta. A cada `ToolEveryWorks` paradas troca a ferramenta visível da `Hand_R` (`Tool_Gripper` → `Tool_Welder` → `Tool_Brush`; só a ativa aparece, o `StructureViews` começa com a garra). Esteiras `Track_L/R`: rola a textura do slot `M_Tyre` pela distância (`_UVScroll` do `Marte/Kit`, por `MaterialPropertyBlock`), lados opostos na curva no lugar. Bateria baixa (D34): segue a posição da simulação até o poste e volta. **Ajuste:** constantes no topo (`TrackUvSign`, `ShoulderDeg`, `ForeDeg`, `HeadTiltDeg`... o sinal escolhe o sentido) |
| `Waypoint` | Destino marcado no mapa (botão direito): ícone e distância na HUD, preso à borda da tela quando fora da vista |
| Astronauta | `Marte → Characters → Setup Astronaut`: FBX em `Art/Characters/Astronaut/` (fonte `arte/personagem/astronauta.blend`), Humanoid com mapa de ossos explícito (dedos fora de propósito), material URP e `Astronaut.controller`. Animações do Mixamo em `Art/Characters/Animations/Mixamo/`. Veículos: `Marte → Characters → Import Vehicle Animations` importa `Art/Characters/Animations/Astronaut_Vehicle.fbx` (gerado por `ferramentas/blender/animacoes_astronauta.py -- --fbx`; Humanoid, Bake Axis Conversion, raiz toda "bake into pose" no Original) e refaz o `Astronaut.controller` com `Drive_Idle`, `Enter/Exit_Open`, `Enter/Exit_Cab` (bool `Seated`, int `VehicleKind`, triggers `Enter`/`Exit`). O `Setup Astronaut` também faz isso |
| `TabletController` (+ `.Inventory/.Suit/.Map/.Build.cs`, classe parcial) | Objeto **UI** (UI Toolkit: `Assets/UI/Tablet/Tablet.uxml` + `.uss`, `Assets/UI/MartePanelSettings.asset`): **PAD** (D20) com 4 abas; lê o jogador/mundo na simulação e manda comandos (`MoveSlot`, `SplitSlot`, `DropSlot`, `SortInventory`, `Equip/UnequipCargoModule`, `ScanSector`, `CancelScan`); depósitos e destino (`Waypoint`) na aba Mapa. O mapa lê os marcos e o limite do `JezeroWorldInfo` (`Resources/Terrain/JezeroWorldInfo`). Enquanto aberto, trava o controle do jogador e esconde os nomes dos marcos. Imagens em `Assets/UI/Tablet/Images/`, geradas por `ferramentas/ui/gerar_imagens_pad.py` |

`Assets/Scripts/Player/FirstPersonController.cs` — controle em 1ª pessoa (Input System). Olhos a **1,75 m** do chão; o jogador nasce no pad de pouso olhando para a Mesa do Terraço (D16, `JezeroWorldInfo.startYaw`).
`Assets/Shaders/MarsSky.shader` — céu em gradiente (paleta D12) com nuvens altas e sol enevoado; a parte abaixo do horizonte tem a cor da névoa.
`Assets/Shaders/Mountains.shader` — horizonte/fundo em camadas com névoa por distância e altura (ver "Visual de Marte").

### Coordenadas
- **Unity:** origem no centro do mapa (antes do floating origin), x → leste, z → norte, 1 unidade = 1 m.
  Altura: `y = (h_real − min_codificado) × 2` (exagero vertical D8).
- **Mapa (pipeline):** metros a partir do canto sudoeste do mapa atual.
- **Referência (edições, início, área jogável):** metros a partir do canto sudoeste do mapa 25×25 original.
  `mapa = referência + desloc` (`metadata.json → referencia`; hoje desloc_x = −3000 m).

## Editor scripts (`Assets/Editor/`)
`JezeroMetadata` (lê `ferramentas/terreno/saida/metadata.json`), `JezeroTerrainImporter`, `JezeroSceneSetup`,
`StampPreview`, `VisualSetup`, `MarsLook` (Apply Mars Look).

## MCP
`CoplayDev/unity-mcp` (pacote em `Packages/manifest.json`), modo **stdio**, telemetria desligada. Configuração do
cliente em `../.mcp.json`. Na janela **Window → MCP for Unity**: Transport = Stdio, sessão ativa.
