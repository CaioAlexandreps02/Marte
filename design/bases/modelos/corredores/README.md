# Kit de corredores — modelos 3D (v4)

Peças de ligação da base modular (D21: "Corredores", "Corredores aprovados"). Modeladas 100% por
script no Blender 5.3, no mesmo estilo/materiais do módulo pequeno (`../domo_pequeno/`), a partir de
`design/bases/corredores-v1/corr_01_kit.jpg` (alvo principal), `corr_02_exterior.jpg`,
`corr_03_interior.jpg`, `corr_05_antepara_fechada.jpg` e `conceitos-v3/base3_05_kit_modular.jpg`.

## Como regenerar

Da raiz do repo (`blender` = `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`):

```
blender -b --python ferramentas/blender/corredores.py                 # rodadas: só .blend em ferramentas/blender/saida/
blender -b --python ferramentas/blender/corredores.py -- hub_T        # só uma peça
blender -b --python ferramentas/blender/corredores.py -- --fbx        # VERSÃO FINAL: também FBX em Unity/Assets/Art/Base/
blender -b --python ferramentas/blender/montar_base.py                # monta a base de teste e valida os sockets
blender -b --python ferramentas/blender/render_corredores.py -- v5            # renders rápidos (32 amostras)
blender -b --python ferramentas/blender/render_corredores.py -- v5 final      # renders finais (128 amostras)
blender -b --python ferramentas/blender/render_corredores.py -- v5 folha hub_T   # só partes (pecas|folha|montagem|interior|<peça>)
```

- **FBX só no fim:** nas rodadas intermediárias o FBX não é escrito no Unity (só `.blend` + renders).
  O `--fbx` é usado apenas na versão final aprovada e sobrescreve os FBX anteriores.
- **Render na GPU:** o rig (`kit_comum.setup_render`) tenta OPTIX e cai pra CUDA (GTX 1660), habilita
  a GPU e imprime `[render] Cycles OPTIX GPU: …` no log. Rodadas usam poucas amostras + denoise;
  `final` usa 128 (interior 256). Nesta máquina foi usado **OPTIX** na GTX 1660.
- Código: `kit_comum.py` (malha, materiais, parafusos, anéis, pernas, tampas, sockets, export, rig de
  render — compartilhado com `domo_pequeno.py`), `corredores.py` (peças), `montar_base.py`
  (encaixe por sockets + validação), `render_corredores.py`.
- O refactor do `domo_pequeno.py` para usar o `kit_comum.py` **não mudou a saída**: mesmos 34.680
  triângulos, mesmos sockets e malhas (diferença máxima de vértice 1e-9 m).

## Convenções (iguais ao módulo)

- 1 unidade = 1 m; Blender +Z pra cima; **origem no plano de apoio dos pés**; eixo dos tubos ao longo de X.
- **Eixo do tubo a 1,85 m do chão** (mesma altura dos sockets do módulo). Tubo Ø externo **2,5 m**;
  flange da face Ø 2,76 m (igual à do colar do módulo); vão livre Ø 2,22 m.
- **Sockets** `Socket_A`, `Socket_B`, … no centro da face da flange, **+Z local pra fora, +Y local pra
  cima**; `Socket_Floor` na origem. A `camara_de_ar` tem ainda **`Socket_Power`** (tomada de energia D40, caixa na
  lateral +Y a ~1,4 m do chão, +Z pra fora); corredores, hubs e antepara não têm tomada (`socket: false`). Encaixe: `M_peça = M_socket_alvo · RotY(180°) · M_socket_local⁻¹`.
- Hierarquia do FBX: raiz (nome da peça) → `Shell`, `Interior`, `Legs` (separado, pra esticar — D14),
  `Windows` (vidros), `Hatch_*` (hubs: tampa de porta livre), `Porta_Externa` (câmara de ar), sockets.
- Materiais: `M_Panel`, `M_Joint`, `M_Trim`, `M_Glass`, `M_Metal` (os do módulo) + **`M_Light`**
  (novo: luz interna quente, emissiva). Só cor base/emissão vão no FBX.
- FBX igual ao módulo: escala 1, −Z frente / Y cima, **sem** bake de eixos → no Unity marcar
  **Bake Axis Conversion**. Nenhum `.meta`/`.prefab`/`.unity` foi criado.

## Peças

| Peça | Medidas | Sockets | Triângulos |
|---|---|---|---|
| `tubo_curto` | 3,0 m entre faces; corrugado; 2 cavaletes | A (−X), B (+X) a 1,85 m | 10.272 |
| `tubo_longo` | 6,0 m; corrugado; anéis amarelos nos cavaletes | A, B | 13.780 |
| `tubo_janelas` | 6,0 m; painéis lisos; 5 janelas octogonais por lado (0,62 × 0,44 m, centro a 2,0 m) | A, B | 14.612 |
| `tubo_rampa` | 6,4 m em planta; trecho inclinado a **12°**, desce **1,0 m**; joelhos amarelos | A (alto, z 2,85), B (baixo, z 1,85) | 15.664 |
| `hub_L` / `hub_T` / `hub_X` | tambor Ø 3,6 m, 0,55 → 3,3 m; claraboia Ø 1,4 m; faces a 2,4 m do centro | 2 / 3 / 4 (A = +X, B = +Y, C = −X, D = −Y) | 13.646 / 16.948 / 20.256 |
| `antepara` | moldura listrada Ø 2,2 m + folha Ø 1,64 m com vigia; `Antepara_Moldura`, `Antepara_Fechada`, `Antepara_Aberta` | origem = o socket onde encaixa | 4.120 (cada folha 1.316) |
| `camara_de_ar` | casulo 3,0 m (porta 1,0 × 1,85 m na ponta) + plataforma 2,4 × 2,8 m a 0,9 m + escada de 5 degraus e guarda-corpo | A | 7.180 |

Meta: ≤ ~15k por peça, hubs ≤ 20k. A rampa (15,7k) e o hub_X (20,3k) ficaram no limite.

**Interior** (todos os tubos): piso de grade a **0,90 m do chão** (1,2 m de largura, filetes de luz nos
rodapés), corrimãos amarelos dos dois lados, 3 canos + presilhas em cada canto do teto, painéis de luz
no teto a cada 1,5 m, arcos amarelos + faixa de luz em cada emenda, costuras do forro e grelhas de
ventilação. Hubs: piso de grade com anéis e círculo amarelo, forro do teto com anel de luz, claraboia.

**Antepara:** a raiz fica no socket (+Z pra fora da peça dona); a moldura entra no vão da flange e a
folha aberta gira 92° numa dobradiça lateral pra dentro da peça dona. No Unity: alternar
`Antepara_Fechada`/`Antepara_Aberta` (ou animar a rotação).

## Validação do encaixe (`montar_base.py`)

Base de teste: módulo 1 –`tubo_longo`– `hub_T` –`tubo_janelas`– módulo 2 (+ `camara_de_ar` com escada
na porta S); ramal `hub_T` –`tubo_rampa`– `tubo_curto` – módulo 3 num terreno **1,0 m mais baixo**;
anteparas abertas nas juntas do hub e fechada na câmara de ar. Tudo posicionado **só pelos sockets**.

- 8 pares encaixados (de 8 esperados): **pior distância 0,002 mm, pior ângulo 0,000°** (eixo e "cima").
- Pés × chão: todas as peças com origem no chão certo (0 ou −0,999 m); folga máxima dos pés 0–4 cm
  (2,4 cm na rampa = pé no talude do terreno de teste; 4 cm na câmara de ar = ponta da longarina da
  escada; nenhum é erro de socket). Um talude mais suave (testado na v4) deixou pés do hub/rampa a 14–18 cm do chão — revertido.
- Como a montagem é uma árvore, o encaixe é exato por construção; o teste serve pra pegar socket com
  orientação/altura errada (ex.: +Y não pra cima, origem fora do chão) — nenhum apareceu.

## Renders (`vN_*.png`)

`vN_<peça>.png` (estúdio 3/4), `vN_folha_kit.png` (todas as peças, como corr_01), `vN_montagem.png`
(base em Marte, como corr_02), `vN_interior.png` (de dentro do `tubo_longo` olhando pro hub, como corr_03).

| Versão | O que mudou |
|---|---|
| v1 | Primeira montagem de todas as peças. Bugs: casco do `tubo_janelas` sumiu e o tambor do hub ficou sem furo (perfil do torno com normais invertidas → boolean EXACT inválido); corrugação invisível (normais suaves radiais). 16–25k tris em 4 peças. |
| v2 | Perfis do torno com normais pra fora; corrugação com arestas duras (ondas visíveis); forro bege (antes metal escuro); canos do teto mais finos; lente 22 mm; bacia do terreno fechada; render na GPU (OPTIX) com poucas amostras; FBX só com `--fbx`. |
| v3 | Boolean só no corpo (tubo/tambor) — janelas e portas do hub abertas; costuras longitudinais e grelhas no forro; orçamento: passo da corrugação 0,18 m, menos segmentos/parafusos (todas as peças na meta). |
| v4 | Emendas de painel no tambor do hub; câmera da câmara de ar mostrando a porta; folha da antepara corrigida (vigia vazada); render final (128 amostras) e **export FBX final**. |

## O que ainda difere do conceito

- **Corrugação:** no conceito as ondas são mais finas e brilhantes (prata); aqui o passo é 0,18 m e o
  metal reflete o chão ocre (fica marrom-acinzentado na cena de Marte). Ondas mais finas = muito mais
  triângulos → melhor resolver com **normal map** depois.
- **Hubs:** no conceito o tambor é mais largo em relação às portas e fica mais alto sobre as pernas.
  Aqui, com portas de 2,5 m centradas a 1,85 m, as pernas ficam curtas e as portas tomam quase toda a
  lateral (no `hub_X` os colares quase se tocam). Tambor maior (~4 m) aproximaria do conceito.
- **Piso do corredor = soleira da porta do módulo (0,90 m), não o piso do módulo (0,80 m).** Com o
  eixo a 1,85 m e raio interno 1,12 m, um piso a 0,80 m teria só ~0,7 m de largura; a 0,90 m dá
  1,2 m de passagem e 2,07 m de pé-direito. Há um degrau de 10 cm na porta do módulo (a soleira já
  existia no módulo v5).
- **Rampa:** os sockets ficaram **horizontais** (joelhos de 12° nas pontas), não inclinados. Com
  sockets inclinados, ao encaixar num módulo/hub (sockets horizontais) a peça inteira giraria e a
  rampa ficaria plana — não desceria. Assim ela encaixa direto entre um hub e um módulo 1 m mais baixo.
- **Câmara de ar:** é um tubo curto com tampa e porta retangular; no conceito é um casulo arredondado
  com portal maior e luzes ciano verticais. Plataforma/escada seguem o conceito.
- **Antepara:** as listras são 24 setores inclinados (geometria); no conceito são mais finas e a
  moldura tem presilhas e luzes ciano maiores. O conceito corr_01 mostra a antepara como uma moldura
  grande; aqui ela é uma peça pequena que mora dentro da flange (como pedido).
- **Interior:** sem placas de direção, terminais, luminárias de parede e cabos soltos de corr_03/05;
  a escotilha aberta encosta ~4 cm no forro no ponto mais alto.
- **Sem textura:** desgaste, sujeira, decalques, grade fina do piso dependem de texturas.

## Backlog

1. Normal map/trim sheet (corrugação fina, grade do piso, painéis, desgaste) + materiais URP no Unity.
2. Hub com tambor ~4 m (ou portas de 2,2 m) e pernas mais altas; hub grande depois (D21).
3. Câmara de ar com casulo arredondado e portal do conceito; porta externa animável.
4. Placas de direção, terminais e luminárias no interior; luzes reais no Unity (as `M_Light` só emitem).
5. Poço vertical com escada (D21); variante soterrada (corr_06); LODs; UV dedicado (hoje Smart UV).
6. Ajustar pernas no Unity ao terreno (D14) — `Legs` já é objeto separado.

> Nota (10/12/2026): os scripts geram os renders em PNG; no repositório eles foram convertidos para **JPG** (qualidade 90) para não pesar o Git. Os nomes `vN_*.png` citados acima existem como `vN_*.jpg`.
