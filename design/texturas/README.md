# Texturas — parte Blender (D25, ROADMAP 6a)

Todas as peças do kit (base, móveis, fábrica e veículos — 39 FBX) estão prontas para textura: duas UVs e uma
imagem de máscaras por peça. A "pele" (materiais repetíveis + shader de desgaste/poeira) é a parte Unity (6b).

## As duas UVs de cada malha

| Canal no FBX | Nome | Para quê | Como é feita |
|---|---|---|---|
| **UV0** | `UVMap` | materiais **compartilhados e repetíveis** do Unity (metal pintado, metal cru, borracha…) | projeção em caixa por face, nas coordenadas locais do objeto: **1 unidade de UV = 1 m** em todas as peças, então a mesma textura tem a mesma escala na base, na fábrica e nos veículos |
| **UV1** | `UV1` | **máscaras** da peça (e lightmap, se um dia usar) | as mesmas ilhas da caixa (cada ilha olha pra um lado só, então não dobra sobre si), todas as malhas da peça **num atlas único 0..1 sem sobreposição**, margem de 1/128 entre ilhas |

A UV1 antiga (Smart UV do gerador) foi substituída: ela não tinha escala de mundo e partia o tubo corrugado em
milhares de pedacinhos.

## Máscara RGBA (uma PNG por peça, lida pela UV1)

| Canal | Conteúdo | 0 → 1 |
|---|---|---|
| **R** | oclusão ambiente (raio 0,6 m) | 0 = fresta fechada, 1 = aberto |
| **G** | quinas/bordas **convexas** (onde a tinta gasta) — bevel 3 cm × filtro "não é côncavo" | 1 = quina |
| **B** | cavidades/vincos **côncavos** (onde a poeira entra) — oclusão curta (0,25 m) | 1 = cavidade |
| **A** | reservado (= 1) | — |

Bake no Cycles **GPU (OptiX na GTX 1660)**, 64 amostras, margem de sangria (EXTEND) de 2–16 px conforme a
resolução. Resolução pelo tamanho da peça: **512** até 3,2 m, **1024** até 9 m, **2048** acima (domo, rover
pressurizado, caminhão). Faces escondidas (dentro de outras peças) aparecem azuis/escuras no atlas — é normal.

## Como regenerar

Da raiz do repo (`blender` = `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`):

```
blender -b --python ferramentas/blender/preparar_texturas.py                     # tudo (~20 min) + renders
blender -b --python ferramentas/blender/preparar_texturas.py -- hub_T beliche    # só algumas peças
blender -b --python ferramentas/blender/preparar_texturas.py -- --sem-render     # sem os renders
blender -b --python ferramentas/blender/preparar_texturas.py -- --so-render      # só os renders de conferência
```

O script monta cada peça **pelo gerador do repo** (`domo_pequeno`, `corredores`, `moveis`, `fabrica`, `veiculos`),
faz as UVs, o bake, reexporta o FBX com **as mesmas opções** dos geradores e **confere contra o FBX do HEAD do Git**
(nomes, hierarquia, matriz de todo objeto/socket, triângulos, hash dos vértices e da topologia, nomes dos slots de
material). Resultado da última rodada: **39/39 idênticos** (só as UVs mudaram). Os `.blend` de
`ferramentas/blender/saida/` não são regravados. **Sempre rodar de novo depois de regerar um FBX** com `--fbx` num
gerador (o gerador sozinho exporta só a UV antiga).

Conferência visual: [verificacao_mascaras.jpg](verificacao_mascaras.jpg) (em cima: tinta amarela escurecida pela
oclusão, quinas gastas claras, sujeira marrom — tudo pelas máscaras; embaixo: xadrez de 25 cm na UV0, mesma escala
em todas as peças) e [mascaras_cruas.jpg](mascaras_cruas.jpg) (domo, hub_T, minerador, rover pressurizado:
RGB | R | G | B).

## Peças e máscaras

`Unity/Assets/Art/<pasta>/Masks/<id>_mask.png`

| Pasta | Peças (resolução) |
|---|---|
| `Base` | domo_pequeno (2048), tubo_curto, tubo_longo, tubo_janelas, tubo_rampa, hub_L, hub_T, hub_X, camara_de_ar (1024), antepara (512) |
| `Base/Moveis` | beliche, armario_pessoal, bancada_lab, estante_hidroponia, estacao_traje, mesa_refeicao, terminal_parede, caixa_armazenamento (512) |
| `Fabrica` | fundacao_4x4, poste_energia, tubo_transporte_reto, minerador, sinterizadora, forno_reducao, montadora, moxie, sabatier (1024); tubo_transporte_curva, tubo_transporte_suporte, bandeja, fabricador (512) |
| `Veiculos` | rover_pressurizado, caminhao_carga (2048); rover_aberto, rover_minerador, trator_terraplanagem, poste_recarga (1024) |

## O que o Unity (6b) precisa fazer

- **Importar as máscaras como dados lineares:** Texture Type *Default*, **sRGB (Color Texture) desligado**,
  sem compressão agressiva (BC7 ou "High Quality"), Wrap *Clamp*.
- **FBX:** manter **Bake Axis Conversion** e **não** ligar *Generate Lightmap UVs* (sobrescreveria a UV1).
- **Shader:** máscaras pela **UV1** (`uv1`/`TEXCOORD1`), materiais repetíveis pela **UV0** (`uv0`/`TEXCOORD0`,
  1 UV = 1 m → o *tiling* do material é "quantas repetições por metro"). Uso sugerido: cor × oclusão (R),
  tinta gasta/metal exposto por G, poeira por B (+ poeira dinâmica/soterramento por cima, D21/D25).
- **Esteiras (`Track_L/R`):** a UV0 agora é caixa; rolar a UV não acompanha mais a volta da esteira — fazer a
  animação da esteira no shader (ou pedir uma UV própria só pra esteira).
- Nenhum `.meta`/`.prefab`/`.unity` foi criado pelo Blender; o Unity gera os `.meta` das PNGs ao abrir.

## Parte Unity (6b) — shader `Marte/Kit`

- **Detalhe repetível (UV0):** `ferramentas/texturas/gerar_detalhe.py` gera, sem baixar nada, `kit_detail.png`
  (R sujeira, G lascas, B riscos, A escorridos) e `kit_detail_normal.png`, 1024 px por metro, repetindo sem emenda
  (semente fixa). Saída em `Unity/Assets/Art/Shared/Kit/Textures/`. Trocar por texturas CC0 (ambientCG/Poly Haven)
  depois é só apontar os materiais-base para elas.
- **Materiais-base** (`Art/Shared/Kit/Kit_*.mat`): Paint (M_Panel, M_Trim, M_White, M_Orange, M_Hazard…), Coated
  (M_Joint, M_Dark, M_Black), Metal (M_Metal, M_Steel, M_DarkMetal, M_Titanium, M_Aluminium, M_Brass, M_Copper),
  Rubber (M_Tyre, M_Cushion, M_Fabric, M_Bristle), Rough (M_Concrete, M_Brick).
- **Variantes por peça** (Material Variant do Unity): herdam tudo do material-base e só guardam a cor do Blender e a
  máscara. Vidro, telas, status, portas, faixas de fluido, luzes e hologramas ficam como importados (o código os acha
  pelo nome).
- **O que o shader faz:** tinta gasta nas quinas (G) com borda lascada e riscos mostrando o material de baixo;
  oclusão (R); poeira nas cavidades (B), nas faces de cima e escorrendo nas paredes, em manchas grandes; poeira
  preenche os riscos. `_MarteDust` (global 0..1) soma poeira — gancho para tempo/tempestade/soterramento (D21).

### Texturas mais perto dos conceitos (11/12)

Para chegar no acabamento dos conceitos gerados por IA (chapas rebitadas, tinta lascada mostrando o aço, escorrido
de ferrugem), cada material-base ganhou seu próprio conjunto de detalhe, tirado de **fotos CC0 do ambientCG**
(versão 1K-JPG) por `ferramentas/texturas/montar_texturas.py`:

| Base | Fotos usadas | O que vem delas |
|---|---|---|
| Paint | PaintedMetal004, PaintedMetal012 (+ Metal041B) | lascas grandes e finas, riscos, relevo da tinta, escorrido de ferrugem |
| Coated | Metal038, PaintedMetal004 | superfície do metal escuro, lascas finas |
| Metal | Metal054A | escovado e riscos (o desgaste do metal é polir) |
| Rubber | Rubber004 | granulado da borracha |
| Rough | — | continua o procedural (`gerar_detalhe.py`) |

Só a **forma** vem das fotos (relevo, brilho, onde a tinta saiu); a **cor continua a do Blender**. As fotos não vão
para o repo: baixar os 6 zips em ambientcg.com (CC0), extrair os `*_Color/Metalness/Roughness/NormalGL.jpg` numa
pasta e rodar `python ferramentas/texturas/montar_texturas.py <pasta>`.

**Chapas e rebites** (gerados, `kit_plates_mask/normal.png`): chapas de 1,0 × 0,5 m em fileiras desencontradas,
emenda de 4 mm, rebites de 12 mm a cada 12,5 cm, a 3 cm da emenda. No shader, `_Plates` (Paint 0,8, Coated 0,35)
põe o relevo, a sombra e a poeira nas emendas e gasta a tinta da cabeça dos rebites. Limite: é textura na UV0 em
caixa, então as emendas não seguem as bordas reais das peças — nas peças vistas de perto, modelar emendas/rebites
no Blender continua sendo o melhor. Escorrido de ferrugem com cor própria (`_StreakColor`).

## Terreno — shader `Marte/Terrain` (caminho grátis, 11/12)

Sem splat map por tile (seriam ~700 tiles para pintar e reimportar): o material decide por pixel.
- **Plano:** regolito fino (`Ground088`) em duas escalas + manchas de cascalho (`Ground111`) em manchas grandes de mundo.
- **Encostas** (a partir de `1 − n.y ≈ 0,16`, total em 0,3): rocha em camadas (`Rock061`) em **projeção triplanar**
  (não estica no paredão do canyon), com **faixas de cor pela altura** (camadas a cada ~7 m e faixas escuras), como
  as mesas dos conceitos.
- Mistura pela altura das texturas (a areia entra primeiro nas frestas da rocha) e escurecimento das frestas.
- Cores: paleta D12 no material (`MarsTerrain.mat`); das fotos só vem tom, relevo e altura
  (`ferramentas/texturas/montar_terreno.py` → `Art/Shared/Terrain/terrain_sand/gravel/rock.png`).
- Conferido numa simulação 2D sobre os tiles reais (`Jezero_2_0`): rocha com faixas nas partes íngremes, areia e
  cascalho no plano. **Não testado no Unity.** MicroSplat continua como 2ª opção.
