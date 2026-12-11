# Máquinas da fábrica — modelos 3D (v4)

Fila de modelagem, item 4 (ROADMAP). Máquinas do MVP (D22/D17) + fundação 4×4, poste de energia e
tubo de transporte fino. Modeladas 100% por script no Blender 5.3, com os materiais/peças comuns do kit
da base (`kit_comum.py`), a partir de `design/fabrica/conceitos-v2/maq_01_folha_v2.jpg` (alvo
principal), `maq_02_patio_v2.jpg`, `maq_03_tubo_closeup_v2.jpg`, `maq_04_forno_noite_v2.jpg` e
`conceitos-v1/maq_05_fabricador.jpg`. **O tubo é fino (Ø 0,8 m)**, como pede a D22, apesar das imagens.

## Como regenerar

Da raiz do repo (`blender` = `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`):

```
blender -b --python ferramentas/blender/fabrica.py                    # rodadas: só .blend em ferramentas/blender/saida/fabrica/
blender -b --python ferramentas/blender/fabrica.py -- forno_reducao   # só uma peça
blender -b --python ferramentas/blender/fabrica.py -- --fbx           # VERSÃO FINAL: também FBX em Unity/Assets/Art/Fabrica/
blender -b --python ferramentas/blender/montar_patio.py               # monta o pátio de teste e valida sockets/portas
blender -b --python ferramentas/blender/render_fabrica.py -- v5               # renders rápidos (24 amostras, 1280×720)
blender -b --python ferramentas/blender/render_fabrica.py -- v5 final         # renders finais (128 amostras, 1920×1080)
blender -b --python ferramentas/blender/render_fabrica.py -- v5 folha noite   # só partes (pecas|folha|patio|noite)
blender -b --python ferramentas/blender/render_fabrica.py -- v5 pecas moxie   # só uma peça no estúdio
```

- **Render na GPU:** `kit_comum.setup_render` → Cycles **OptiX na GTX 1660** (cai pra CUDA se precisar);
  todas as rodadas desta sessão rodaram em OptiX (log: `[render] Cycles OPTIX GPU: NVIDIA GeForce GTX 1660`).
  Rodadas com poucas amostras + denoise; `final` com 128 (noite 256).
- **FBX só no fim:** exportado uma vez, na v4. Sem `bake_space_transform` → no Unity marcar
  **Bake Axis Conversion**. Nenhum `.meta`/`.prefab`/`.unity` foi criado.
- Código: `fabrica.py` (peças), `montar_patio.py` (encaixe + validação), `render_fabrica.py` (renders).
  `kit_comum.py` **não foi alterado** (materiais novos ficam em `fabrica.reset_scene()`); conferido que
  `domo_pequeno`, `tubo_curto` e `tubo_janelas` continuam idênticos (triângulos, hash dos vértices, sockets).

## Convenções

- 1 unidade = 1 m; +Z pra cima; **frente da máquina = −Y**; fluxo **−X → +X** (entra à esquerda, sai à direita).
- **Fundação:** origem no chão (pé das pernas); **topo a 0,65 m** (pernas 0,25 + laje 0,40).
- **Máquina:** origem = centro da pegada no plano de apoio (= topo da fundação, `Socket_Top`). Pegada em
  múltiplos de 4 m: 1×1 = 4×4, **1×2 = 8 (X) × 4 (Y)**, 2×2 = 8×8. A fundação não faz parte da máquina.
  Máquina 1×2 fica com o centro na emenda das duas fundações.
- **Portas** (empties) na borda da pegada, **+Z local pra fora, +Y pra cima** (mesma regra dos sockets da base):
  `In_N`/`Out_N` = sólidos, eixo do tubo **1,0 m acima do apoio** (1,65 m do chão); `Pipe_In_N`/`Pipe_Out_N` = fluidos
  (cano Ø 0,18 m). Anel **azul = entrada** (`M_PortIn`), **laranja = saída** (`M_PortOut`, distinto do amarelo `M_Trim`).
- **Encaixe:** `M_peça = M_alvo · RotY(180°) · M_socket⁻¹` (igual a `montar_base.snap`).
- Cada máquina tem `StatusLight` (lente com `M_Status` verde — o Unity troca a cor: verde/âmbar/vermelho) e
  `RatePanel` (quad holográfico `M_Holo` + barras `M_HoloBar`, pivô no centro, virado pra −Y; billboard no Unity).
- Peças animáveis são objetos separados com o **pivô na junta**.
- **Tomada de energia (D40):** toda peça com entrada em `Data/power.json` (e `socket` ≠ false) tem uma caixinha de
  tomada (≈ 0,28 × 0,30 m, `M_Joint` + faixa `M_Trim` + bucha/isolador `M_Panel`/`M_Metal`, `kit_comum.power_socket`)
  e o empty **`Socket_Power`** na ponta da bucha (+Z pra fora, +Y pra cima) — é onde o cabo prende no Unity
  (`CableViews.cs`; sem ele o cabo cai no topo dos bounds). A ~1,5 m do apoio, numa face sem portas nem peças
  animadas: minerador/forno/montadora/MOXIE/fabricador/sabatier atrás (+Y); extrator de umidade na lateral −X;
  bateria na lateral +X (a veneziana +X ficou mais estreita); rastreador no mastro (+X, abaixo do giro); painel fixo
  e extrator-domo num **poste curto** (`kit_comum.power_post`). Poste de energia: borne nos isoladores da cruzeta,
  `Socket_Power` (−X) e `Socket_Power_2` (+X); `Cable_A/B` continuam. O empty `Power` do painel/rastreador/bateria
  continua (o `PowerView` usa no rastreador). A ponta passa até 0,3 m da pegada atrás de algumas máquinas.
  Prévia: `ferramentas/blender/preview_cabos.py` → `design/energia/cabos-preview/v2_*.png`.
- Materiais: os do kit (`M_Panel`, `M_Joint`, `M_Trim`, `M_Glass`, `M_Metal`, `M_Light`) + `M_PortIn`, `M_PortOut`,
  `M_Dark` (corpo do fabricador), `M_White` (tanques), `M_Ore`, `M_Brick`, `M_Hot` (brilho de forno), `M_Status`,
  `M_Holo`, `M_HoloBar`, `M_ViewGlass` (vidro transparente, alpha).

## Peças

| Peça | Medidas | Sockets / portas | Objetos | Triângulos |
|---|---|---|---|---|
| `fundacao_4x4` | 4×4 m, laje 0,4 m, topo 0,65 m; grade 2×2, faixa amarela na borda, conduíte de cabos + caixas de junção nas laterais, luzinhas na borda | `Socket_N/S/E/W` (meio de cada borda, no topo), `Socket_Top` (centro do topo) | `Platform`, `Legs` (8 macacos de rosca, separado pra esticar — D14) | 2.772 |
| `poste_energia` | treliça 6,2 m, braço 2,3 m com isoladores, farol | `Cable_A` (−X), `Cable_B` (+X) na ponta dos isoladores | `Body`, `Lamp` | 2.148 |
| `tubo_transporte_reto` | 4,0 m entre faces, **Ø 0,8 m**, painéis, 2 anéis amarelos, **3 janelas 0,42×0,32 m por lado**, trilho maglev ciano + luz no teto por dentro | `Socket_A` (−X), `Socket_B` (+X), eixo a 1,0 m da origem | `Shell` (casco recortado), `Trim`, `Glass` | 4.032 |
| `tubo_transporte_curva` | 90°, raio 1,2 m no eixo + punhos retos de 0,25 m; 1 janela por lado no meio | `Socket_A` (−X), `Socket_B` (+Y) — encaixada por A vira à esquerda, por B vira à direita | `Shell`, `Trim`, `Glass` | 4.444 |
| `tubo_transporte_suporte` | pedestal 1,0 m com berço + abraçadeira amarela | `Socket_Tube` (no eixo do tubo, +Z ao longo do tubo) | `Body` | 672 |
| `bandeja` | bandeja maglev 0,43×0,33 m com borda ciano; origem = topo (o item senta na origem) | — | `Bandeja` | 132 |
| `minerador` | 1×1; **fica direto no nó** com skid/pernas próprios (topo do skid = 0,65 m = topo da fundação, então as portas alinham); pórtico em A 4,3 m, coluna da broca até 6 m, caixa do transportador | `Out_1` (+X) | `Body`, `Legs`, **`DrillHead`** (pivô no topo do eixo, gira em Z / desce), `StatusLight`, `RatePanel` | 7.580 |
| `sinterizadora` | 1×2; elevador + moega com minério, prensa com câmara aberta (resistências quentes, tijolos, vidro), unidade de resfriamento | `In_1` (−X), `Out_1` (+X) | `Body`, `Glass`, `StatusLight`, `RatePanel` | 9.268 |
| `forno_reducao` | 2×2; octogonal afunilado, 7,5 m até a chaminé; visor de fogo, deck com guarda-corpo e luzes, escada de marinheiro com gaiola, armário de controle | `In_1` minério (−X), `Out_1` ferro (+X), `Pipe_In_1` **H₂** (−X, y=+2,6), `Pipe_Out_1` **vapor d'água** (+X, y=−2,6) | `Body`, **`Glow`** (metal derretido do visor, emissão animada), `StatusLight`, `RatePanel`; empty **`Smoke_Point`** (boca da chaminé) | 9.680 |
| `montadora` | 2×2; gabinete 7×4×3,25 m com janelão e 2 braços robóticos, esteira com peças | `In_1` (−X, y=0), `In_2` (−X, y=−1,4), `Out_1` (+X) | `Body`, `Glass`, **`RobotArm_1/2` → `_Upper` → `_Fore`** (hierarquia, pivôs na base/ombro/cotovelo), `StatusLight`, `RatePanel` | 10.728 |
| `moxie` | 1×1; gabinete com ventoinha atrás da grade (frente) e grade de ar (lado), pilha de eletrólise com faixa ciano, tanque de O₂ | `Pipe_Out_1` O₂ (+X) — o CO₂ entra pelas grades | `Body`, **`Fan`** (pás, gira no eixo −Y, pivô no cubo), **`Glow`** (faixa ciano da pilha), `StatusLight`, `RatePanel` | 6.472 |
| `sabatier` | 1×2; dois tanques Ø 1,9 m, reator em serpentina entre eles, condensador aletado | `Pipe_In_1` H₂, `Pipe_In_2` CO₂ (−X, z 1,0/1,8), `Pipe_Out_1` água, `Pipe_Out_2` metano (+X) | `Body`, **`Coil`** (serpentina de cobre `M_Coil`, brilho aceso pelo Unity), **`Gauge_Needle`** (ponteiro do manômetro, gira em −Y), **`Valve`** (castelo da válvula de alívio, sobe em Z), `StatusLight`, `RatePanel`; empty **`Steam_Point`** | 7.964 |
| `extrator_umidade` | 1×1 (conceito `fluidos-v1/flu_02`); ponte com 3 trados aquecidos num leito de solo, coletor de vapor alto com janela ciano, condensador aletado, tanque de água com visor de nível, guarda-corpos | `Pipe_Out_1` água (+X, y=0,9) | `Body`, `Glass`, **`Auger_1..3`** (giram em Z, pivô no topo do eixo), **`WaterLevel`** (água do visor, escala em Z a partir da base), `StatusLight`, `RatePanel`; empty **`Steam_Point`** (respiro do condensador) | 8.172 |
| `fabricador` | 2,0×1,45×1,62 m (fora a gaveta), corpo escuro com moldura amarelo-laranja, visor, tela, dentro do módulo (sem fundação) | `Pipe_In_1` (−X, alimentação de material, cano pequeno) | `Body`, `Glass`, **`Gantry` → `PrintHead`** (pórtico anda em Y, cabeçote em X), **`OutputTray`** (gaveta, pode deslizar em X), `StatusLight`, `RatePanel` | 3.968 |

Metas: ≤ ~25k por máquina (a maior tem 10,7k) e ≤ 5k pra fundação/poste/tubos (todos dentro).

## Validação (pátio de teste, `montar_patio.py`)

28 fundações (7×4) ladrilhadas **só por socket**; 7 máquinas no `Socket_Top`; 8 tubos encaixados
porta→tubo→tubo→porta. Resultado da v4:

- **56 pares** de conectores coincidentes: 45 entre fundações (27 encaixados + 18 vizinhos que fecham a
  grade sozinhos), 8 porta↔tubo e 3 tubo↔tubo. **Pior distância 0,004 mm, pior ângulo 0,000°.**
- As 3 entradas das máquinas (sinterizadora, forno, montadora) foram posicionadas pela grade, não pelo
  tubo, e mesmo assim a ponta da linha de tubos cai nelas com erro < 0,005 mm → medidas de porta, tubo
  (4,0 m) e fundação (4,0 m) batem.
- 4 suportes: berço no eixo do tubo com desvio 0,000 mm (2 em cima das fundações).
- Portas livres (sem tubo no teste, esperado): canos do forno, MOXIE e Sabatier, `montadora.In_2`.

## Renders (v4 final)

- Folha: `v4_folha.jpg` · Pátio: `v4_patio.jpg` · Forno à noite: `v4_forno_noite.jpg`
- Estúdio 3/4 de cada peça: `v4_<peca>.png` (máquinas mostradas em cima das fundações, como no conceito).
- Rodadas anteriores: `v1_*` (primeiro bloco), `v2_*` (proporções do minerador/MOXIE, janelas maiores,
  vidro menos leitoso), `v3_*` (braços robóticos visíveis, fabricador, luz da noite).

## Logística: canos, tanque de fluido e conector do tubo (11/12/2026, D35/D36)

Conceito aprovado: `design/fabrica/fluidos-v1/` (`flu_01_kit`, `flu_03_tanque`, `flu_04_patio`). Script próprio
`ferramentas/blender/logistica.py` (não mexe em `fabrica.py`), renders `render_logistica.py`, FBX em `Art/Fabrica/`.

- **Canos** (Ø 0,25 m, capa isolante bege, flanges escuras, eixo a **1,0 m do apoio** = altura das portas `Pipe_*`
  das máquinas): `cano_reto` (4 m, 1.616 tris), `cano_curva` (90°, raio 0,6 m; 1.816), `cano_t` (2.272),
  `cano_valvula` (1 m, `Handwheel` gira em Z; 1.808), `cano_suporte` (672), `cano_parede` (placa 1,0 × 1,5 m; 1.772).
  Sockets `Socket_A`/`Socket_B` (+ `Socket_C` no T; `Socket_Pipe` no suporte), +Z pra fora, +Y pra cima — o mesmo
  padrão dos tubos. **Faixas e setas de fluxo num material só, `M_FluidBand` (branco)**: o Unity tinge pela rede
  (azul água, branco O₂, verde metano). Um FBX por peça.
- **`tanque_fluido`** (id `gas_tank`, agora "Tanque de fluido"): 1,5 × 1,5 m, 2,36 m; cintas, 2 faixas `M_FluidBand`,
  visor na frente com `FluidLevel` (pivô na base da coluna, escalar em Z de 0 a 1; `M_FluidBand`), vidro
  `M_ViewGlass`, `StatusLight`; portas `Pipe_In_1` (−X, anel azul) e `Pipe_Out_1` (+X, laranja) a 1,0 m. 4.008 tris.
- **`tubo_transporte_conector`** (id `tube_connector`, antes um cubo): caixa de 0,82 m no estilo do tubo, num pé; 4
  bocas com placa e anel coloridos, fundo escuro e trilho maglev ciano; `Socket_A` (−X, **azul = entrada**),
  `Socket_B` (+X), `Socket_C` (−Y), `Socket_D` (+Y) (laranja = saídas), a 0,5 m do centro e eixo a 1,0 m. Bate com as
  `ports` do catálogo pela regra Blender (x, y, z) → Unity (−x, z, −y) (`check_ports()` em `logistica.py`); sem
  divergência. Na simulação o conector é simétrico (qualquer boca entra/sai); as cores seguem o uso da vitrine (A
  recebe). 5.088 tris. Nome `tubo_transporte_conector` (família do tubo) porque outra sessão chegou a criar um
  `conector_tubo` em `fabrica.py`.
- Renders (OptiX) em `logistica/`: `v1` (bloco; faixas sem cor por erro no tingimento do render), `v2` (cores das
  3 redes, placas coloridas no conector), `v3` (setas menores no T, trilho maglev nas bocas) — `v3` em qualidade
  final: `v3_folha.jpg` (kit nas 3 cores), `v3_tanques.jpg` (3 tanques com válvulas nas portas),
  `v3_conector_com_tubos.jpg` (4 tubos encaixados pela regra de socket) e `v3_<peça>.jpg`.
- **Diferenças em relação ao conceito:** o reto não tem pés próprios (como o tubo, usa o `cano_suporte` separado), e
  o suporte é alto (~0,9 m) porque o eixo fica a 1,0 m para casar com as portas das máquinas — no conceito os canos
  correm baixos; o T é horizontal (no conceito o ramo sobe); setas e faixas mais simples; tanque um pouco mais baixo
  e com o skid quadrado sem grade.

## Extrator de umidade v2 — "domo coletor" (11/12/2026)

Conceito `design/fabrica/extrator-umidade-v2/umi_B.jpg`. Peça nova `extrator_umidade_domo` em `fabrica.py` (o
`extrator_umidade` v1, com brocas, continua; o `moisture_extractor` segue apontando pro v1). FBX
`Art/Fabrica/extrator_umidade_domo.fbx`, **construível** como `moisture_extractor_dome` (D40: as duas versões no jogo pro
Caio comparar; vitrine do basalto, logo ao sul do v1). 1×1 (4 m), 8.788 tris. Domo de vidro baixo (`M_ViewGlass`, R 1,35 m) com 8 nervuras escuras sobre base
circular bege com presilhas laranja e luzes âmbar (`M_Hot`); solo dentro com respiros; canaleta de água (`M_Charge`)
por dentro do vidro até o tanque lateral com visor; cano de vapor do topo do domo ao tanque; saída `Pipe_Out_1` (+X,
1,0 m, anel laranja) e luz de estado no topo. Partes: `Glow` (solo aquecido, `M_Hot`), `WaterLevel` (pivô na base do
visor, escala Z), `Drips` (26 gotas no vidro, pivô no centro da base do domo: deslizar em −Z e voltar), `Steam_Point`
(empty no respiro do topo), `StatusLight`, `RatePanel`. O `MachineAnimator` anima os dois
(v2: `Glow` pulsa quente, `Drips` desliza em −Z e recomeça, `WaterLevel` e vapor como no v1).
Renders em `extrator_umidade_domo/` (`v1` sem nervuras: o vidro some no render; `v2` nervuras e cano de vapor por
cima do tanque; `v3` luzes âmbar, final): `v3_34.jpg`, `v3_perto.jpg`, **`v3_lado_a_lado_v1_v2.jpg`**.
Diferenças: o vidro é quase invisível no Blender (no conceito ele reflete muito); domo mais alto em relação à base;
sem vapor modelado (fica pro `Steam_Point`/partículas); canaleta em arco simples.

## Diferenças em relação ao conceito (honesto)

- **Tubo bem mais fino** (Ø 0,8 m contra ~1,2 m nas imagens), por decisão (D22). Janelas proporcionalmente
  menores; os itens só aparecem de perto (no pátio de longe quase não se veem).
- Visual "low-poly limpo": sem texturas, desgaste ou poeira (fica pro item 6 da fila); as emendas e cantoneiras
  são geometria simples. O conceito tem muito mais parafusos/sujeira e chapas irregulares.
- Brilho do forno é um painel emissivo liso (sem "lava" animada) e no render (AgX) sai rosado-claro, bem
  menos laranja que no conceito; o clima noturno (céu, cabos, luzes de deck) também é mais pobre que a imagem.
  Fumaça da chaminé não existe (efeito do Unity).
- Minerador mais "torre" e menos robusto que o do conceito; a broca entra no chão pelo vão do skid.
- Montadora: braços menores e menos detalhados que no conceito; peças e esteira são simples.
- MOXIE: o tanque é branco com faixas escuras/amarelas (o conceito usa faixa azul — evitado pra não confundir
  com "entrada").
- Fabricador: a moldura é chanfrada reta (o conceito tem cantos mais arredondados) e não tem o trilho de
  cabos (esteira porta-cabo) do cabeçote.
- Cabos de energia entre postes/fundação só existem no render (catenária); no jogo são gerados entre os empties.

## Backlog

- Variantes do tubo: subida/descida (rampa), T/divisor, ponta com tampa; níveis 2/3 do tubo (D17).
- Fundação com vão para o minerador (hoje ele fica direto no nó) e versão de rampa/escada.
- Itens 3D de verdade (minério, tijolo, lingote, peça) como peças próprias — hoje são só de render.
- Placa/etiqueta de identificação nas máquinas; luzes de trabalho reais (spots) presas nos decks.
- Mais detalhe nos braços robóticos e na broca; esteira porta-cabos no fabricador.
- Texturas/desgaste/poeira (item 6 da fila) e LODs.

> Nota (10/12/2026): os scripts geram os renders em PNG; no repositório eles foram convertidos para **JPG** (qualidade 90) para não pesar o Git. Os nomes `vN_*.png` citados acima existem como `vN_*.jpg`.
