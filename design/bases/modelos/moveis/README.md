# Móveis modulares — 1º lote (v4)

Móveis do interior dos módulos (D21, "Interior dos módulos": encaixe em fatias). Modelados 100% por
script no Blender 5.3 — nada à mão. Referências: `design/bases/interiores-v1/int_03_catalogo_moveis.jpg`
(alvo principal), `int_01_fatias_planta.jpg`, `int_04_plantacao.jpg` e o interior aprovado
`design/bases/conceitos-v3/base3_04_interior_domo.jpg`.

## Como regenerar

Da raiz do repo:

```
blender -b --python ferramentas/blender/moveis.py               # rodadas intermediárias: só os .blend
blender -b --python ferramentas/blender/moveis.py -- fbx        # versão final: .blend + FBX no Unity
blender -b --python ferramentas/blender/render_moveis.py -- v5          # renders rápidos (48 amostras)
blender -b --python ferramentas/blender/render_moveis.py -- v5 final    # renders finais (256 amostras)
blender -b --python ferramentas/blender/render_moveis.py -- v5 planta   # só uma vista (catalogo|planta|interior)
```

- `ferramentas/blender/moveis_comum.py` — padrão de fatias (constantes), utilidades de malha, materiais
  (cópia independente da paleta do módulo) e `setup_gpu()`.
- `ferramentas/blender/moveis.py` — um função por item (`ITEMS`), `make_item()` e a exportação.
- `ferramentas/blender/render_moveis.py` — catálogo, planta em fatias, interior e **teste de encaixe**.
- Saídas: `ferramentas/blender/saida/moveis/<id>.blend`, `Unity/Assets/Art/Base/Moveis/<id>.fbx`.
- **FBX só no fim:** o FBX vai pro Unity apenas com `-- fbx` (versão final); as rodadas intermediárias
  não tocam em `Unity/Assets/`. Rodar com `fbx` sobrescreve os FBX anteriores.
- **Render na GPU:** `setup_gpu()` tenta OPTIX, depois CUDA (GTX 1660 neste PC), e imprime o
  dispositivo usado (`[render] dispositivo: ...`). Se a GPU estiver ocupada por outro Blender e o
  render falhar, aquela imagem é refeita na CPU. Rodadas intermediárias usam 48 amostras + denoise;
  `final` usa 256.
- Os scripts **não importam nada** de `kit_comum.py`/`domo_pequeno.py` (só leem uma cópia temporária
  de `saida/domo_pequeno.blend` pra montar a cena e medir o encaixe; o arquivo original nunca é salvo).

## Padrão de fatias (módulo pequeno, Ø 8 m)

| Item | Valor |
|---|---|
| Raio interno da parede `R_IN` | **3,88 m** (`DIAMETER/2 − WALL_THICK` = 4,0 − 0,12 em `domo_pequeno.py`) |
| Raio das costas dos itens `R_BACK` | **3,876 m** (4 mm de folga: a parede é um polígono de 5°, sagita 3,7 mm) |
| Setores | **8 × 45°**, setor *k* centrado em *k*·45° (0° = +X = porta E, 90° = N, 180° = W, 270° = S) |
| Portas | setores pares (S0 E, S2 N, S4 W, S6 S); janelas hexagonais em S1, S3 e S7; S5 é parede lisa |
| Largura máx. de um item | `2·((R_IN − prof)·tan(n·22,5°) − 0,03)` — corpo reto de lados paralelos que cabe na cunha |
| 1 setor | prof. 0,6 m → 2,66 m · prof. 0,9 m → 2,41 m |
| 2 setores | prof. 1,0 m → 5,7 m (na prática 3,0–3,1 m; o resto fica livre) |
| Altura máx. de item de parede | **1,98 m** (a parede vertical tem 2,0 m; acima disso o forro do domo fecha) |
| Spot central | Ø ≤ 2,3 m (até o anel amarelo do piso, r = 1,15 m) |
| Anel interno | 8 spots a r = 2,25 m, nos ângulos 22,5° + 45°·k (entre setores) |
| Teto | reservado (luminárias/plantas penduradas — ainda sem item) |

**Como o item encosta na parede:** todo item de parede tem um **painel de costas curvo** (`backer()`):
atrás é um arco de raio `R_BACK` (encosta na parede inteira), na frente é um plano. O corpo do móvel é
reto e fica na frente desse painel. Em 2 setores o painel vira uma "meia-lua" (0,34 m no meio, 4 cm nas
pontas) — funciona como revestimento de parede atrás da cama/bancada.

**Camadas** (propriedade `layer`), pra dois itens dividirem o mesmo setor:
- `cheio` — ocupa o setor do piso ao topo.
- `baixo` — tudo que está a menos de 0,25 m da parede fica abaixo de 1,25 m (ex.: bancada).
- `alto` — montado acima de 1,26 m (ex.: terminal); pode ficar em cima de um item `baixo`.

### Convenção dos arquivos (Unity)

```
<id>              empty raiz — propriedades: sectors, slot, layer, item_id, r_back (itens de parede)
├── <id>_Mesh     malha única com vários materiais (mesmas propriedades sectors/slot/layer)
└── Socket_Mount  empty na origem
```

- Origem: **no piso**, no **centro das costas** (itens de parede) ou no **centro** (centro/anel).
- Frente do item = **−Y no Blender** (+Z no Unity após "Bake Axis Conversion" — conferir no 1º import).
  Pra colocar: posição = centro do módulo + `R_BACK`·(cos θ, sen θ) na altura do piso; rotação = frente
  apontando pro centro. Itens do anel: posição a `RING_R`, frente pro centro.
- `sectors`: 1 ou 2 (parede); **0** pra itens de chão (centro/anel). `slot`: `wall`/`center`/`ring`/`ceiling`.
- FBX igual ao do domo: escala 1 (FBX_SCALE_ALL), −Z frente / Y cima, **sem** bake_space_transform,
  `use_custom_props=True` (as propriedades chegam no Unity como *user properties* — ler num
  `AssetPostprocessor.OnPostprocessGameObjectWithUserProperties`). Conferido reimportando o FBX no Blender.

## Itens

| id | setores / slot | camada | larg × prof × alt (m) | triângulos |
|---|---|---|---|---|
| `beliche` | 2 / wall | cheio | 3,10 × 1,35 × 1,95 | 1.273 |
| `armario_pessoal` | 1 / wall | cheio | 1,24 × 0,65 × 1,97 | 624 |
| `bancada_lab` | 2 / wall | baixo | 3,00 × 1,06 × 1,41 | 1.293 |
| `estante_hidroponia` | 1 / wall | cheio | 1,56 × 0,66 × 1,97 | 3.858 |
| `estacao_traje` | 1 / wall | cheio | 1,36 × 0,87 × 1,97 | 1.268 |
| `mesa_refeicao` | 0 / center | cheio | Ø 2,12 × 0,93 | 1.380 |
| `terminal_parede` | 1 / wall | alto | 1,00 × 0,13 × (1,27→1,97) | 356 |
| `caixa_armazenamento` | 0 / ring | cheio | 0,90 × 0,60 × 0,57 | 300 |

- **beliche:** 2 leitos com colchão, cobertor ocre e travesseiro, gaveteiro embaixo (2 gavetas), luz
  de leitura sob o leito de cima, grades em tubo, escada amarela na frente, torre de guarda-volumes
  com 2 gavetas + armário com venezianas e LED.
- **armario_pessoal:** 2 armários com portas, venezianas, puxadores amarelos, placas de nome, LEDs.
- **bancada_lab:** tampo com borda amarela, 2 gaveteiros (3 gavetas), gaveta rasa, painel de fundo
  com fita de luz quente, microscópio, bandeja com 6 amostras de rocha, porta-frascos, analisador com tela.
- **estante_hidroponia:** pórtico escuro, 3 calhas (alface em cima, tomateiro com frutos laranja
  embaixo), fita de luz de cultivo sob cada prateleira, mangueira de rega, gaveta na base.
- **estacao_traje:** plataforma com grade, pórtico com fitas ciano, unidade de recarga com tela,
  2 mangueiras até a mochila, silhueta simples do traje (capacete com visor escuro).
- **mesa_refeicao:** mesa redonda Ø 1,04 m com pé central e faixas amarelas, lampião, 2 canecas,
  4 banquetas com almofada ocre.
- **terminal_parede:** moldura amarela, tela com domo em hexágono, barras e linhas ciano, LED, conduíte.
- **caixa_armazenamento:** caixa com tampa, cintas escuras, travas e alças amarelas, LED.

Materiais: `M_Panel`, `M_Joint`, `M_Trim`, `M_Glass`, `M_Metal` (mesma paleta/nomes do módulo) +
`M_Fabric` (ocre), `M_Cushion`, `M_Plant`, `M_Plant2`, `M_Fruit` (laranja — sem vermelho), `M_Light`
(luz quente), `M_Screen` (ciano — só telas e LEDs). Como no domo, a variação procedural não vai pro FBX.

## Teste de encaixe (planta em fatias)

`render_moveis.py` monta o layout abaixo dentro do `domo_pequeno.blend` real e lança raios radiais a
partir de 186 pontos das costas de cada item (31 ao longo do arco × 6 alturas) até a primeira superfície
do módulo. Layout: S0 armário · S1+S2 bancada (+ terminal alto em S2) · S3+S4 beliche · S5 estação do
traje · S6 porta aberta · S7 hidroponia · centro mesa · anel caixas a 202,5° e 337,5°.

| Item | folga na parede lisa | outras amostras |
|---|---|---|
| armário (S0) | −6,2 a +3,9 mm (176/186) | 10 no colar da porta E (−145 mm, junto ao piso) |
| bancada (S1+S2) | −7,6 a +4,0 mm (167/186) | 6 na janela (+44 mm, vidro recuado), 3 suporte da perna (−156 mm), 9 colar da porta N (−144 mm) |
| terminal (S2, alto) | +3,1 a +3,9 mm (184/186) | 2 no colar da porta N (−33 mm, no alto) |
| beliche (S3+S4) | −1,9 a +4,0 mm (168/186) | 6 janela, 3 suporte da perna, 8 colar da porta W |
| estação do traje (S5) | **+0,3 a +4,0 mm (186/186)** | — |
| hidroponia (S7) | +0,3 a +4,0 mm (157/186) | 18 janela, 7 suporte da perna |

Nenhum vértice de nenhum item passa de r = 3,876 m (parede em 3,88). Ou seja: **na parede lisa as costas
curvas encostam com 0 a 4 mm de folga**; tudo que aparece fora disso é peça do módulo que entra na sala:

1. **Suportes das pernas** (`build_legs`, caixa em `R − 0,28` com 0,36 m de altura centrada em
   `FLOOR_Z − 0,08`): sobem **~10 cm acima do piso** entre r = 3,60 e 3,88 m, nos ângulos 15° + 60°·k.
   Batem na base de qualquer móvel encostado ali.
2. **Colar das portas** (`build_ports`, tubo começa em `R − 0,3`, 18 cm pra dentro da face interna da
   parede) e a **moldura interna da porta** (6 cm pra dentro): perto do piso e do topo do vão invadem
   até ~15 cm. Itens em setor de porta fechada colidem.
3. **Porta sem corredor** deixa um vão de 1,9 m: no render usei um **tampão stand-in** (painel curvo
   em `R_IN` + remoção da moldura só na cena). Sugestão pro script do módulo: um objeto `Plug_N/E/S/W`
   (parede lisa no raio interno) mostrado quando não há corredor, e colar/moldura que não passem de `R_IN`.

## Conflitos do padrão com o módulo pequeno atual (decidir)

- Com 4 portas em S0/S2/S4/S6, **todo item de 2 setores cobre um setor de porta** — só cabe com aquela
  porta fechada (e com o tampão acima). Opções: módulo pequeno com menos portas, ou 2 setores só no grande.
- Janelas no centro de S1/S3/S7 (0,83–1,67 m acima do piso): itens `cheio` tapam a janela. Só S5 é
  parede lisa. Opções: aceitar, regra "setor de janela só aceita `baixo`", ou mudar a posição das janelas.
- O módulo grande (~12 setores, outro raio) vai precisar de variantes: o raio das costas é constante em
  `moveis_comum.py` — dá pra gerar uma família `_g` trocando `R_IN`.

## O que difere do conceito (comparação honesta)

- **Mais simples que o int_03:** caixas retas com cantoneiras amarelas e quinas escuras, sem chanfros,
  parafusos, costuras de painel nem estofado arredondado. A leitura (paleta, silhuetas, proporções)
  bate; o "acabamento de ilustração" não. Próximo passo de qualidade: textura/normal map de painel no
  Unity em vez de mais geometria.
- **Plantas** são esferas suaves (alface "repolhuda", tomateiro com frutos laranja) — no conceito são
  folhas de verdade. Folhas em cartão com textura alfa resolvem melhor que polígonos.
- **Costas curvas:** os móveis do conceito são retos encostados na parede; aqui todo item de parede tem
  o painel curvo (necessário pro encaixe sem fresta). Nos itens de 2 setores ele fica visível como uma
  meia-lua atrás da cama/bancada.
- **Beliche de 2 setores** = beliche (2,1 m) + torre de guarda-volumes, pra justificar os 2 setores
  pedidos; uma cama sozinha cabe em 1 setor.
- **Interior (render c):** o forro do domo do `domo_pequeno.blend` é liso e sem tubulação/luminárias de
  parede; por isso a cena fica mais "vazia" que o `base3_04`. Iluminação: sol pela claraboia + 8 luzes
  quentes no alto da parede + as fitas de luz dos móveis.
- **Traje:** silhueta em blocos (opcional no pedido), sem detalhes de tecido.

## Renders

`design/bases/modelos/moveis/`: `vN_catalogo.png` (fundo cinza de estúdio), `vN_planta.png`
(vista de cima, setores S0–S7 e spots do anel marcados), `vN_interior.png` (altura dos olhos),
`vN_encaixe.txt` (relatório do teste). v1 → v4:
- v1: proporções e layout; descoberta das invasões do módulo (pernas/colar).
- v2: quinas escuras nos gabinetes, sombreamento suave em cilindros/plantas, catálogo reorganizado,
  câmera do interior mais perto do centro.
- v3: tampões nas portas fechadas, plantas com mais polígonos, luz mais quente e exposição.
- v4 (final): alface com miolo, relatório de encaixe com altura correta, 256 amostras, FBX exportados.

## Backlog (resto do catálogo do int_03)

cama (1 setor), cama médica, purificador de água/ar, sofá curvo (2 setores — o painel curvo já serve de
encosto), plantas (vaso de chão p/ anel, vaso pendurado p/ teto), tela da Terra (alto), quadro de
energia (parede), luminária de parede/teto, Fabricador pequeno (impressora 3D). Também: slot `ceiling`
com origem no forro, variantes pro módulo grande, LOD/colisores no Unity.

> Nota (10/12/2026): os scripts geram os renders em PNG; no repositório eles foram convertidos para **JPG** (qualidade 90) para não pesar o Git. Os nomes `vN_*.png` citados acima existem como `vN_*.jpg`.
