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
| `forno_reducao` | 2×2; octogonal afunilado, 7,5 m até a chaminé; visor de fogo, deck com guarda-corpo e luzes, escada de marinheiro com gaiola, armário de controle | `In_1` minério (−X), `Out_1` ferro (+X), `Pipe_In_1` **H₂** (−X, y=+2,6), `Pipe_Out_1` **vapor d'água** (+X, y=−2,6) | `Body`, `StatusLight`, `RatePanel` | 9.680 |
| `montadora` | 2×2; gabinete 7×4×3,25 m com janelão e 2 braços robóticos, esteira com peças | `In_1` (−X, y=0), `In_2` (−X, y=−1,4), `Out_1` (+X) | `Body`, `Glass`, **`RobotArm_1/2` → `_Upper` → `_Fore`** (hierarquia, pivôs na base/ombro/cotovelo), `StatusLight`, `RatePanel` | 10.728 |
| `moxie` | 1×1; gabinete com grades de entrada de ar (frente e lado), pilha de eletrólise, tanque de O₂ | `Pipe_Out_1` O₂ (+X) — o CO₂ entra pelas grades | `Body`, `StatusLight`, `RatePanel` | 5.116 |
| `sabatier` | 1×2; dois tanques Ø 1,9 m, reator em serpentina entre eles, condensador aletado | `Pipe_In_1` H₂, `Pipe_In_2` CO₂ (−X, z 1,0/1,8), `Pipe_Out_1` água, `Pipe_Out_2` metano (+X) | `Body`, `StatusLight`, `RatePanel` | 7.504 |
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
