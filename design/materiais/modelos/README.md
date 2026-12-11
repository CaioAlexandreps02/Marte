# Materiais — modelos 3D (itens de mundo)

As 23 matérias-primas de [design/materiais](..) modeladas no Blender por script
([ferramentas/blender/materiais.py](../../../ferramentas/blender/materiais.py)). Cada objeto representa **uma pilha
do inventário**: é o que cai no chão ao descartar, o que o jogador recolhe e o que fica em cima das bancadas.

- Origem no **centro da base, apoiado em z = 0**, frente = −Y, pose estável (pedras com face de apoio plana).
- Low-poly facetado como os ícones (pedras/pós com sombreamento plano; peças fabricadas suavizadas até 35°).
- Pedras = casca convexa de pontos sorteados com `random.Random(crc32(id))` → sempre as mesmas.
- Materiais `M_<id>` / `M_<id>_<parte>` + compartilhados (`M_Titanium`, `M_Aluminium`, `M_DarkMetal`, `M_Steel`,
  `M_Copper`, `M_Brass`, `M_Glass`, `M_GaugeFace`, `M_Black`, `M_Orange`, `M_Hazard`, `M_StatusCyan`).
  Gelo, sílica, cristais, fluorita e vidros com transmissão; saco antiestático e filme plástico com alpha;
  LED verde (sementes) e LED ciano (combustível nuclear) emissivos.
- FBX em `Unity/Assets/Art/Materiais/<id>.fbx` (id do jogo, `Data/items.json`), com UV0 (caixa 1 m) + UV1 (atlas)
  e máscara RGBA em `Unity/Assets/Art/Materiais/Masks/<id>_mask.png` (512 px) — mesmo pipeline das outras peças (D25).
- `.blend` em `ferramentas/blender/saida/materiais/`.

## Lista

| Item (imagem) | id do jogo | Tamanho x × y × z (m) | Triângulos | O que é |
|---|---|---|---|---|
| solo_marciano | `martian_soil` | 0,37 × 0,41 × 0,13 | 298 | monte de solo ocre + torrões |
| basalto | `basalt` | 0,31 × 0,29 × 0,13 | 486 | 4 pedras cinza-escuras |
| oxido_de_ferro | `iron_ore` | 0,33 × 0,28 × 0,11 | 514 | 3 pedras vermelho-marrom + 5 nódulos escuros |
| silica | `silica` | 0,28 × 0,27 × 0,10 | 330 | 3 pedras brancas leitosas (translúcidas) |
| gipsita | `gypsum` | 0,28 × 0,37 × 0,14 | 222 | pedra creme + lâminas de selenita |
| pedra_branca | `white_stone` | 0,32 × 0,33 × 0,12 | 454 | 3 pedras de giz + farelos |
| olivina | `olivine` | 0,23 × 0,33 × 0,15 | 240 | rocha escura com facetas/cristais verdes |
| cobre | `copper_ore` | 0,3 (maior lado) | 470 | rocha escura com manchas de malaquita e cobre nativo (D40) |
| lingote_cobre | `copper_ingot` | 0,2 (maior lado) | 24 | lingote cor de cobre (D40) |
| cabo_energia | `power_cable` | 0,4 (maior lado) | 760 | rolo de cabo com capa escura (D40) |
| serpentina | `serpentine` | 0,23 × 0,34 × 0,18 | 142 | pedra verde mosqueada |
| carbonato | `carbonate` | 0,44 × 0,30 × 0,14 | 494 | lajes em camadas laranja/creme + farelos |
| apatita | `apatite` | 0,31 × 0,30 × 0,23 | 286 | base cinza + 5 prismas verde-água com ponta amarela |
| areia_pesada | `heavy_sand` | 0,40 × 0,38 × 0,12 | 286 | monte de areia preta (metálica) |
| fluorita | `fluorite` | 0,34 × 0,28 × 0,14 | 118 | cubos e octaedros roxos/verdes translúcidos |
| gelo | `ice` | 0,33 × 0,32 × 0,13 | 120 | 4 blocos de gelo azul-ciano translúcidos |
| ferro_niquel | `iron_nickel` | 0,28 × 0,25 × 0,16 | 742 | meteorito enferrujado com face serrada metálica e lamelas em 3 direções |
| amostras | `samples` | 0,26 × 0,18 × 0,08 | 1336 | 2 tubos selados de titânio, anéis de cobre, visor com solo |
| co2 | `co2` | 0,20 × 0,20 × 0,61 | 1164 | cilindro de gás, faixa ocre |
| nitrogenio | `nitrogen` | 0,20 × 0,20 × 0,61 | 1164 | mesmo cilindro, faixa azul |
| hidrogenio | `hydrogen` | 0,20 × 0,20 × 0,61 | 1164 | mesmo cilindro, faixa vermelha |
| eletronicos | `electronics_kit` | 0,32 × 0,25 × 0,06 | 446 | placa + conectores num saco antiestático |
| catalisador | `catalyst` | 0,26 × 0,26 × 0,29 | 1168 | cartucho com vidro, blocos de colmeia e esferas |
| sementes | `seeds` | 0,39 × 0,18 × 0,15 | 872 | base com LED, 6 frascos + placa de Petri |
| combustivel_nuclear | `nuclear_fuel` | 0,44 × 0,24 × 0,26 | 2480 | contêiner deitado em berços, faixa com símbolo de radiação, zebrado |
| polimeros | `polymers` | 0,38 × 0,21 × 0,19 | 1070 | 3 rolos de filme + saco de pellets |

Limites: ≤ 1.500 triângulos (≤ 3.000 nos pacotes da Terra) — todos dentro.
Os três gases usam **a mesma malha** (`gas_cylinder`); só o material da faixa muda (`M_co2_band`,
`M_nitrogen_band`, `M_hydrogen_band`). Cilindro: corpo 0,48 m + válvula/alça = 0,61 m.

## Renders (Cycles GPU — OptiX na GTX 1660)

- [final_itens.jpg](final_itens.jpg) — uma foto 3/4 por item, na mesma ordem da [folha de ícones](../folha_icones.png).
- [final_folha.jpg](final_folha.jpg) — os 23 no chão ocre, em grade.
- [final_bancada.jpg](final_bancada.jpg) — 6 itens em cima da `bancada_lab` (móvel da base), como em [3d/](../3d).
- `v1_*`, `v2_*`, `v3_*` — rodadas intermediárias (poucas amostras + denoise).

## Como regenerar

Da raiz do repo (`blender` = `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`):

```
blender -b --python ferramentas/blender/materiais.py -- fbx                 # .blend + FBX dos 23
blender -b --python ferramentas/blender/materiais.py -- ice co2 fbx         # só alguns
blender -b --python ferramentas/blender/preparar_texturas.py -- <ids> --sem-render   # UV0/UV1 + máscaras (sempre depois do FBX)
blender -b --python ferramentas/blender/materiais.py -- render v4           # renders rápidos (itens, folha, bancada)
blender -b --python ferramentas/blender/materiais.py -- render final final  # renders finais
blender -b --python ferramentas/blender/materiais.py -- render v4 bancada   # só um deles (itens | folha | bancada)
```

`preparar_texturas.py` já inclui os 23 itens no catálogo (pasta `Materiais`); como eles ainda não existem no HEAD do
Git, saem como "NOVO" em vez de serem comparados.

## Diferenças em relação às imagens

- **Solo marciano e areia pesada**: nas imagens 3D estão numa bandeja; aqui são **montes no chão** (é item de mundo:
  descartado no chão não faz sentido sair com bandeja). Os ícones já mostram o monte.
- **Gelo**: nas imagens 3D está numa bandeja com LED; aqui são só os blocos (como no ícone).
- **Ferro-níquel**: o padrão de Widmanstätten é **geometria** (lamelas em 3 direções a 60° na face serrada, outro
  material) — mais geométrico/regular que a imagem, mas passa no FBX sem textura.
- **Olivina, serpentina, carbonato**: as cores (cristais verdes, mosqueado, estratos) são **por faceta** (material por
  face). Os estratos do carbonato saem como mosaico de triângulos, não como faixas limpas; a textura do Unity (6b)
  pode refinar.
- **Rochas em geral**: mais lisas/simples que as imagens (sem porosidade do basalto, sem fibras da gipsita, sem o
  brilho do óxido de ferro) — isso fica para os materiais/texturas no Unity (D25).
- **Eletrônicos**: saco semitransparente prateado; a placa aparece por transparência (no Unity depende do shader).
- **Catalisador**: colmeia e esferas dentro do vidro; sem o padrão hexagonal nos blocos (só a cor).
- **Sementes**: sem a tampa transparente da imagem 3D; frascos em grade 2×3 (o ícone mostra 5 em fila).
- **Combustível nuclear**: símbolo de radiação geométrico na faixa amarela; zebrado nas pontas em vez da faixa
  diagonal da imagem.
- **Polímeros**: sem a folha desenrolada da imagem; pellets como volume dentro do saco (não grão a grão).
- Materiais procedurais (ruído, sujeira por oclusão, transmissão, alpha) só aparecem no Blender; no FBX vai a cor
  base de cada slot — o resto é trabalho dos materiais do Unity.
