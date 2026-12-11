# Domo pequeno — modelo 3D (v5)

Peça `domo_pequeno` do kit modular de bases (D21, direção visual v3). Modelada 100% por script
no Blender 5.3 (nada feito à mão), a partir de `design/bases/conceitos-v3/base3_05_kit_modular.jpg`
(domo pequeno, canto superior esquerdo).

## Como regenerar

Da raiz do repo:

```
blender -b --python ferramentas/blender/domo_pequeno.py
blender -b ferramentas/blender/saida/domo_pequeno.blend --python ferramentas/blender/render_domo.py -- v6
```

- Modelo: `ferramentas/blender/domo_pequeno.py` (parâmetros no topo: diâmetro, altura da parede,
  altura do domo, frequência geodésica, ângulos das janelas, diâmetro do corredor/porta, pernas).
- Saídas: `ferramentas/blender/saida/domo_pequeno.blend` e `Unity/Assets/Art/Base/domo_pequeno.fbx`.
- Renders: `ferramentas/blender/render_domo.py` (Cycles GPU/CUDA, 96 amostras + denoise, ~20 s por imagem).

## Medidas (1 unidade = 1 m)

| Item | Valor |
|---|---|
| Diâmetro da parede | 8,0 m (9,0 m com as flanges; 10,4 m com as sapatas das pernas) |
| Piso interno (deck) | 0,8 m acima do chão |
| Parede vertical | 2,0 m (0,8 → 2,8 m) |
| Calota do domo | 2,6 m acima da parede (topo dos painéis a 5,4 m do chão = 4,6 m acima do piso) |
| Claraboia | topo a ~5,9 m do chão (~5,1 m acima do piso) |
| Antena maior | ponta a ~7,2 m do chão |
| Portas | vão de 1,9 m na parede; colar/corredor de 2,5 m de diâmetro externo; flange Ø 2,76 m |
| Centro das portas | 1,85 m do chão (piso do corredor alinhado com o piso do domo) |
| Janelas | 3 hexagonais (Ø ~0,84 m no vidro), a 45°, 135° e 315°, centro a 2,05 m do chão |
| Pernas | 6, a 15° + 60°·k (fora do eixo das portas), sapatas 0,72 × 0,72 m, + 6 pilares curtos sob o deck |

Origem: centro do domo, no plano de apoio das sapatas (chão).

## Objetos (hierarquia do FBX)

```
domo_pequeno (empty raiz)
├── Shell        casco: parede com sulcos, domo geodésico, faixas, presilhas, portas, claraboia, antenas, parafusos
├── Interior     piso + forro interno do domo (uma face, normal pra dentro) — permite vista de dentro/cutaway
├── Windows      vidros (janelas, claraboia, pontas das antenas) — M_Glass
├── Legs         pernas de pouso + pilares (separado pra o Unity esticar depois, D14)
├── Hatch_N/E/S/W  tampa de cada porta (esconder quando um corredor encaixar)
├── Socket_N/E/S/W  empties no centro da face da flange; +Z local = pra fora, +Y local = pra cima
├── Socket_Floor  empty na origem
└── Socket_Power  tomada de energia (D40): caixa externa na parede baixa a 225° (entre S e W), ponta da bucha a
                  1,47 m do chão, +Z pra fora — onde o cabo prende (kit_comum.power_socket)
```

Sockets (Blender): E = +X, N = +Y, W = −X, S = −Y; distância do centro 4,48 m, altura 1,85 m.

## Triângulos

**34.680 no total** (meta ≤ 40k): Shell 28.177 · Interior 1.739 · Legs 1.704 · 4× Hatch 664 · Windows 404.
O domo tem 60 painéis (geodésica de frequência 3, cortada na base; 1 pentágono do topo vira a claraboia).

## Materiais

Todos Principled BSDF com variação procedural (ruído na cor e na rugosidade + sujeira nas frestas via
nó Ambient Occlusion). **No FBX só vai a cor base / parâmetros** — a variação procedural não
exporta; no Unity é preciso material URP próprio.

| Material | Uso |
|---|---|
| `M_Panel` | painéis off-white/bege (#CFB79C) |
| `M_Joint` | emendas, molduras, faixas escuras (cinza escuro metálico) |
| `M_Trim` | destaques amarelo-laranja (#E0A030): faixas, presilhas, flanges, anéis das pernas |
| `M_Glass` | vidro ciano com emissão fraca |
| `M_Metal` | metal escovado cinza (hastes, tampas, tubos, caixas) |

UV: Smart UV Project em todos os objetos (serve pra texturas tileáveis/triplanar; não é um layout
pensado pra pintura à mão).

## Unity

- FBX exportado com escala 1 (FBX_SCALE_ALL), eixos −Z frente / Y cima, **sem** "Apply Transform"
  experimental (ele zerava a rotação dos sockets — conferido reimportando o FBX). No Unity, marcar
  **Bake Axis Conversion** no import do modelo pra raiz não vir com −90° em X.
- Normais: smooth com arestas duras por ângulo (8° no casco pra as facetas do domo aparecerem, 35° no resto).
- Bevels são geometria (nenhum modificador fica pendente).
- Nenhum `.meta` foi criado; o Unity gera ao abrir.

## Versões

| Versão | O que mudou |
|---|---|
| v1 | Primeira montagem: parede com sulcos, domo geodésico (Goldberg hex/pent), faixas, presilhas, portas com flange e tampa, janelas hex, claraboia, antenas, pernas. Emendas do domo quase invisíveis e parafusos espalhados; câmera perto demais. |
| v2 | Emendas do domo viraram linhas escuras (chanfro em `M_Joint`), parafusos só nos cantos/meio das arestas, flange mais fina, câmera mais longe, parede com menos segmentos (38,7k → 32,2k tris). |
| v3 | Domo mais baixo (2,85 → 2,5 m), bege mais quente, emendas mais finas, janelas maiores, pernas mais grossas e sapatas maiores, tampas cinza-claras (como a porta do conceito 06). |
| v4 | Facetas dos painéis visíveis (arestas duras a 8°), aba na base do domo, domo 2,6 m, mais segmentos nos cilindros. |
| v5 | Domo levemente recuado pra dentro da faixa (sumiram as pontas brancas na junta), câmera do estúdio no ângulo do kit (janela de frente), céu de Marte mais quente; export sem bake de eixos (sockets corretos). |

Renders finais: `v5_estudio.jpg`, `v5_marte.jpg`, `v5_lateral.jpg` (grade de 1 m).

## O que ainda difere do conceito / precisa de acabamento

- **Portas dominam a silhueta.** O conceito do domo pequeno não mostra portas; aqui as 4 flanges de
  2,5 m (pedidas pro encaixe com o corredor) ficam maiores que a altura da parede (2 m) e sobem até a
  base do domo. Se incomodar: parede mais alta (~2,4 m) ou corredor mais fino (~2,2 m).
- **Painéis do domo** são hexágonos regulares bem marcados; no conceito são um pouco irregulares e as
  emendas são mais claras/finas. A faceta interna de cada painel aparece, mas mais suave que no conceito.
- **Sem textura:** desgaste, sujeira, decalques (números, avisos), grelhas finas e bordas gastas do
  conceito/A-07 dependem de texturas (normal map + máscara de desgaste) — não dá pra levar no FBX
  só com nós procedurais.
- **Parafusos e grelhas** são geometria simples (prismas de 6 lados, ripas); no conceito há mais
  detalhe (dobradiças, cabos sob o deck, caixas de conexão).
- **Pernas** seguem o espírito (pistão + sapata + amarelo), mas no conceito são mais robustas e
  com articulação mais visível; e a extensão automática (D14) ainda é só "objeto separado".
- **Interior** é só piso + parede interna + forro do domo (sem moldura interna das janelas, sem
  iluminação, sem mobília). Os furos das portas e janelas já atravessam a parede.
- **Faixa/aba da base do domo** é uma prateleira plana; no conceito a transição é uma junta escura
  mais discreta.

## Status (Caio, 10/12/2026)
**v5 aceita como versão inicial** ("está bom para começar"). Melhorar depois — backlog:
1. Parede ~2,4 m (portas de 2,5 m não dominarem a silhueta) ou corredor ~2,2 m.
2. Painéis do domo mais irregulares, emendas mais finas e claras; junta domo/parede mais discreta; pernas mais detalhadas.
3. **Texturas**: atlas/trim sheet com desgaste, sujeira, poeira nas frestas, decalques, grelhas finas (normal map + máscara de desgaste); materiais URP no Unity.
4. UV dedicado para pintura (hoje Smart UV Project).
5. LODs para distância; interior com móveis (catálogo em `design/bases/interiores-v1/`).
6. Ajuste manual de detalhes em ferramenta de pintura (Substance/Blender), se necessário.
Obs.: nome do arquivo é `domo_pequeno`, mas a peça é o **módulo pequeno** da base (ver D21, nomenclatura).

> Nota (10/12/2026): os scripts geram os renders em PNG; no repositório eles foram convertidos para **JPG** (qualidade 90) para não pesar o Git. Os nomes `vN_*.png` citados acima existem como `vN_*.jpg`.
