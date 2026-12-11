# Veículos da colônia — modelos 3D (v5)

Fila de modelagem, item 5 (ROADMAP) — o último da fila. Frota da D23, toda elétrica (sem escapamento), modelada
100% por script no Blender 5.3 com os materiais/peças do kit da base (`kit_comum.py`) e da fábrica (`fabrica.py`),
a partir de `design/veiculos/conceitos-v1/vei_01_frota.jpg` (alvo principal), `vei_02_expedicao.jpg`,
`vei_03_pressurizado_acoplado.jpg`, `vei_04_minerador.jpg`, `vei_05_patio_veiculos.jpg` e da referência do Caio
`referencias/conceitos-caio/rover_minerador_mr01.webp`.

## Como regenerar

Da raiz do repo (`blender` = `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`):

```
blender -b --python ferramentas/blender/veiculos.py                      # rodadas: só .blend em ferramentas/blender/saida/veiculos/
blender -b --python ferramentas/blender/veiculos.py -- rover_aberto      # só uma peça
blender -b --python ferramentas/blender/veiculos.py -- --fbx             # VERSÃO FINAL: também FBX em Unity/Assets/Art/Veiculos/
blender -b --python ferramentas/blender/montar_doca.py                   # OBSOLETO (D27): dependia do colar/Socket_Dock
blender -b --python ferramentas/blender/render_veiculos.py -- v6                      # renders rápidos (24 amostras, 1280×720)
blender -b --python ferramentas/blender/render_veiculos.py -- v6 final                # renders finais (128 amostras, 1920×1080)
blender -b --python ferramentas/blender/render_veiculos.py -- v6 folha doca expedicao # só partes (pecas|folha|doca|expedicao)
blender -b --python ferramentas/blender/render_veiculos.py -- v6 pecas trator_terraplanagem
```

- **Render na GPU:** `kit_comum.setup_render` → Cycles **OptiX na GTX 1660** (cai pra CUDA se precisar). Todas as
  rodadas desta sessão rodaram em OptiX (log: `[render] Cycles OPTIX GPU: NVIDIA GeForce GTX 1660`). v1–v4 com
  24 amostras + denoise; v5 `final` com 128.
- **FBX só no fim:** exportado uma vez, na v5. Sem `bake_space_transform` → no Unity marcar **Bake Axis Conversion**.
  Nenhum `.meta`/`.prefab`/`.unity` foi criado.
- Código: `veiculos.py` (peças), `render_veiculos.py` (renders), `montar_doca.py` (**obsoleto**, ver abaixo).
  `kit_comum.py` e `fabrica.py` **não foram alterados** (materiais novos ficam em `veiculos.reset_scene()`); conferido
  que `domo_pequeno`, `tubo_curto` e `moxie` continuam idênticos (triângulos, hash dos vértices, sockets).

## Convenções

- 1 unidade = 1 m; +Z pra cima; **frente do veículo = −Y** (igual às máquinas); **esquerda do motorista = +X**.
- **Origem = chão** (plano de contato das rodas/esteiras), no meio entre os eixos. As garras dos pneus/esteiras pisam
  em z = 0 (erro < 1 mm).
- **Rodas:** objetos separados `Wheel_FL/FR`, `Wheel_ML/MR`, `Wheel_RL/RR` (F = frente, M = meio, R = trás;
  **L = +X, R = −X**). Pivô no **centro do cubo**, eixos locais iguais aos do veículo → girar em **X local**,
  esterçar em **Z local**. Rover aberto só tem F e R.
- **Esteiras** (trator): `Track_L` / `Track_R`, pivô no centro da esteira; a esteira não gira — rolar a UV no Unity
  (as rodas internas estão no mesmo objeto).
- **Partes animadas** separadas, pivô na junta (rotação identidade, exceto a broca):
  - minerador: `Arm_Base` (gira em Z) → `Arm_Boom` (X, ombro) → `Arm_Stick` (X, cotovelo) → `DrillHead`
    (**Z local = eixo da broca**, gira em Z local); `OreLoad` (minério da caçamba — escalar em Z pelo nível de carga).
  - trator: `Blade` (lâmina + braços + cilindros; pivô na articulação, levanta girando em X).
  - robô (único, `robos.py`): ver a seção do robô abaixo (`Track_L/R`, `Waist`, `Head`, `Arm_*`/`Fore_*`/`Hand_*`).
  - caminhão: `Container_1..3` (pivô no centro da base, em cima da plataforma — tirar/pôr pelo guindaste).
  - rover aberto: `Suspension_FL/FR/RL/RR` (braços duplos + amortecedor laranja, pivô no chassi).
  - poste: `CableArm` (braço + cabo + plugue, gira em Z no topo do poste).
- **Luzes:** `Headlights` (`M_Head`, branco emissivo) e `TailLights` (`M_Tail`, **vermelho — permitido em veículo**)
  são objetos próprios pra ligar/desligar. Faixas ciano (`M_Glass`) ficam no corpo.
- **Empties:**
  - `Driver` e `Seat_N`: **superfície do assento** (o quadril fica ~0,12 m acima), orientação = do veículo
    (câmera 3ª pessoa/jogador). No rover pressurizado v2 o capacete do astronauta sentado chega a ~2,48 m e o teto
    interno está a 2,77 m.
  - `Socket_Charge`: tomada de recarga, +Z pra fora (o plugue do poste encaixa aqui).
  - `Socket_Plug` (poste): ponta do plugue, +Z apontando pra baixo/fora.
  - `Socket_Power` (poste de recarga, D40): tomada da rede atrás (+Y) a ~1,5 m, onde o cabo de energia prende.
  - Rover pressurizado **não tem mais `Socket_Dock` nem `Hatch_Dock`** (D27: o colar de acoplamento saiu, o veículo
    entra na garagem). No lugar há a porta traseira **`Door_Rear`** (objeto próprio, pivô na dobradiça do lado −X,
    rotação identidade → **abre girando em Z local; ângulo positivo = abre pra fora**).
- **Vidros:** objeto `Glass` com material `M_Window`; o `StructureViews` do Unity deixa esse objeto transparente.
  A vigia da `Door_Rear` também é `M_Window`, mas fica opaca no jogo porque é parte da porta.
- Materiais: os do kit (`M_Panel`, `M_Joint`, `M_Trim`, `M_Glass`, `M_Metal`, `M_Light`) + os da fábrica (`M_Dark`,
  `M_White`, `M_Ore`) + `M_Tyre`, `M_Solar`, `M_Window` (vidro escuro azulado com brilho leve), `M_Head`, `M_Tail`,
  `M_Visor` (viseira dourada do traje), `M_Bristle` (cerdas), `M_Seat` (estofado dos bancos). Nenhum vermelho fora das lanternas.

## Peças

| Peça | Medidas (C × L × A) | Objetos | Empties | Triângulos (meta) |
|---|---|---|---|---|
| `rover_aberto` | 4,11 × 2,42 × 2,81 m; 4 rodas Ø 1,0 m; gaiola, 2 bancos, painel solar no teto, scanner (parabólica), farol de teto, bagageiro com 2 caixas | `Body`, `Wheel_FL/FR/RL/RR`, `Suspension_*` ×4, `Headlights`, `TailLights` | `Driver`, `Seat_1`, `Socket_Charge` | 10.522 (≤ 25k) |
| `rover_minerador` | 7,98 (com o braço) × 3,40 × 3,53 m; 6 rodas Ø 1,32 m; cabine laranja à esquerda, caixa de equipamento com solar, caçamba com minério, braço de 3 juntas com broca helicoidal | `Body`, `Glass`, `Wheel_*` ×6, `Arm_Base` → `Arm_Boom` → `Arm_Stick` → `DrillHead`, `OreLoad`, `Headlights`, `TailLights` | `Driver`, `Socket_Charge` | 13.174 (≤ 25k) |
| `rover_pressurizado` (**v2**, 11/12/2026) | 7,63 (com ganchos, degraus e trajes; casco 6,6) × 3,16 × 3,89 m (com antena; teto 2,85 m); 6 rodas Ø 1,40 m; casco facetado bege **oco** com rebites, banheira estreita entre as rodas, para-brisa dividido envolvendo a frente, 2 janelas octogonais por lado, arcos e suspensão laranja, solar 2 × 3 + 2 caixas + antena no teto, porta traseira octogonal e 2 suitports com trajes; **cabine com 2 bancos, painel com manche e 3 telas, console, armários e caixas** | `Body`, `Glass`, `Wheel_*` ×6, `Door_Rear`, `Headlights`, `TailLights` | `Driver`, `Seat_1`, `Socket_Charge` | 20.206 (≤ 25k) |
| `caminhao_carga` | 10,53 × 3,00 × 3,96 m; 6 rodas Ø 1,36 m (1 eixo na frente + 2 atrás); cabine baixa em cunha (autônomo, rota gravada), mastro de sensores, plataforma com grade, 3 contêineres 2,1 × 2,05 × 1,5 m | `Body`, `Glass`, `Wheel_*` ×6, `Container_1..3`, `Headlights`, `TailLights` | `Driver`, `Socket_Charge` | 11.292 (≤ 25k) |
| `trator_terraplanagem` | 5,47 (com a lâmina) × 3,64 × 3,48 m; esteiras 0,70 m de largura; lâmina curva 3,5 × 1,07 m; barra de sensores ciano, solar, casa de máquinas | `Body`, `Track_L`, `Track_R`, `Blade`, `Headlights`, `TailLights` | `Socket_Charge` | 5.042 (≤ 20k) |
| `poste_recarga` | 1,22 × 2,01 (com o braço) × 3,05 m; coluna com tela, grade e faixas ciano; braço laranja giratório com cabo e plugue | `Body`, `CableArm` | `Socket_Plug` | 1.802 (≤ 3k) |

## Validação do acoplamento (`montar_doca.py`) — OBSOLETO

> **11/12/2026 (D27):** o colar e o `Socket_Dock` saíram do rover pressurizado, então `montar_doca.py` (e a parte
> `doca` de `render_veiculos.py`, que o usa) não funciona mais — ficou só como histórico. Ao renderizar, usar
> `render_veiculos.py -- vN pecas folha expedicao`. O registro abaixo é da v5.

`domo_pequeno` —`Socket_E`→ `tubo_curto` —`Socket_B`→ `rover_pressurizado.Socket_Dock`, posicionados **só pelos
sockets** (`montar_base.snap`). Resultado da v5:

- **2 pares de sockets coincidentes, pior distância 0,000 mm, pior ângulo 0,000°** (eixo e "cima").
- Rodas no chão: as 6 com o ponto mais baixo a **0,98 mm** de z = 0; rover **nivelado (inclinação 0,000°)**; a origem
  do rover cai em z = 0 sem ajuste → a altura do colar (1,85 m) bate com a do kit.
- O casco do rover fica a 7,46 m do centro do domo (sem colisão); `Hatch_Dock` e a tampa do tubo somem no encaixe.
- Sockets livres (esperado): `domo_pequeno.Socket_N/S/W`, `rover_pressurizado.Socket_Charge`.

## Renders (v5 final)

- Folha da frota (como `vei_01`): `v5_folha.jpg`
- Acoplamento (obsoleto, D27): `v5_doca.jpg` · Expedição (rover aberto, chão ocre, céu caramelo, base ao fundo): `v5_expedicao.jpg`
- Estúdio 3/4 de cada peça: `v5_<peca>.png` (pressurizado visto de trás, pra mostrar colar e suitports).
- Rodadas anteriores: `v1_*` (primeiro bloco), `v2_*` (rodas maiores no pressurizado/minerador/caminhão, vidro escuro,
  cabine do caminhão rebaixada, esteiras à mostra no trator, robô com braço reorganizado), `v3_*` (para-brisas na face
  certa, moldura laranja do colar, folha mais fechada), `v4_*` (escova, painéis dos robôs, braço do minerador mais
  grosso, céu caramelo).

## Rover pressurizado sem colar (11/12/2026, D27)

Tirados o colar de acoplamento (sanfona, flange, moldura, parafusos, porta interna, berço), `Hatch_Dock` e
`Socket_Dock`. A traseira ficou reta (casco termina em y = 3,3 m com chanfro laranja) e ganhou porta `Door_Rear`,
lanternas, para-choque/degrau e os suitports centralizados. Nomes mantidos: `Body`, `Glass`, `Wheel_FL/FR/ML/MR/RL/RR`,
`Headlights`, `TailLights`, `Driver`, `Seat_1`, `Socket_Charge`. Triângulos 17.570 → 14.620. FBX reexportado,
UV0/UV1 + máscara (`preparar_texturas.py -- rover_pressurizado`) e miniatura (`miniaturas.py -- Veiculos/rover_pressurizado`)
refeitos. Renders (OptiX GTX 1660): `rover_pressurizado_semcolar_v1*` e `_v2*` (24 amostras), `_v3*` final (128);
cada versão com 3/4 traseiro, `_frente` e `_traseira` (porta entreaberta pra conferir o pivô).

## Rover pressurizado v2 (11/12/2026)

Conceito aprovado: `design/veiculos/rover-pressurizado-v2/` (`rov_01_frente`, `rov_02_traseira`, `rov_03_cabine`,
`rov_04_folha`). Substitui o anterior em `build_rover_pressurizado()`; mantém o arquivo `rover_pressurizado` e o id
`rover_pressurized`. Sem colar de acoplamento (a garagem da D27 substituiu).

- **Casco oco:** loft facetado − cavidade − (janelas + porta), dois booleans EXACT. O `loftY` gera o sólido do avesso
  (volume negativo), então o casco e a cavidade são feitos com a seção invertida (`solid()`). Sem isso, a parede
  interna ficava fechada atrás das janelas.
- **Seção:** "banheira" estreita entre as rodas (piso da cabine a 0,93 m) e casco largo a partir de 1,5 m. É o que
  dá a proporção do conceito (casco logo acima dos pneus, teto em 2,85 m).
- **Cabine:** `Driver` (0,5; −1,98; 1,38) à esquerda (+X), `Seat_1` espelhado; painel a 1,72 m com manche e 3 telas;
  console central; armários sobre a prateleira das rodas de trás; 3 caixas; luz de teto `M_Light`.
- `Door_Rear`: pivô em (−0,43; 2,85; 2,05), abre girando em Z local. `Socket_Charge` em (1,545; 2,4; 1,86), +Z = +X.
- `veiculos.reset_scene()` agora apaga o `M_Solar` da fábrica antes de criar o do veículo. Antes ele virava
  `M_Solar.001` no FBX; isso também atingia o `robo_multitarefa`, que foi reexportado.
- Renders em `rover_pressurizado_v2/`: `v1` (primeiro bloco, interior preto), `v2` (seção com banheira, arcos ainda
  sem cortar a parede interna), `v3` (casco realmente oco), `v4` (arcos laranja sobre as rodas, câmera no olho do
  motorista) e **`v5` final** (128 amostras): `v5_folha.jpg`, `v5_34_frente.jpg`, `v5_34_traseira.jpg`,
  `v5_interior.jpg`. (`v0_*` = teste do bloco antigo.)
- Comando: `blender -b --python ferramentas/blender/render_veiculos.py -- v5 rover2 final`.
- **Diferenças em relação ao conceito:** as janelas laterais são octogonais (o conceito tem hexágonos alongados que
  emendam no para-brisa); os pneus têm garras em chevron finas (o conceito tem blocos grossos); o nariz é mais curto;
  não há caixas laterais na traseira; o visual é low-poly limpo, sem sujeira.

## Robô único + estação de recarga de parede (11/12/2026, D39)

Conceito aprovado: `design/veiculos/robo-unico-v1/` (`robo_01_herói`, `folha_geral` com tarefas, estação e folha de
modelo). Substitui a proposta descartada `robo_multitarefa`/`robo_carga` em `ferramentas/blender/robos.py` (os FBX,
máscaras e miniaturas da proposta, que não estavam no Git nem tinham `.meta`, foram apagados).

- **`robo`** → `Unity/Assets/Art/Veiculos/robo.fbx` (id `robot_multi`). ~1,75 m de altura, 0,86 m de comprimento,
  ~1,0 m de largura com os braços. 7.960 triângulos.
  Partes: `Body` (chassi + para-lamas), `Track_L`/`Track_R` (esteira + rodas laranja + tampa lateral; pivô no centro,
  rolar a UV de `M_Tyre`), `Waist` (gira em Z, pivô no topo do chassi a 0,56 m; leva tronco, mochila e braços),
  `Head` (filha de `Waist`, pivô no pescoço a 1,46 m), `Arm_L/R` (ombro, X) → `Fore_L/R` (cotovelo, X) → `Hand_L/R`
  (punho, X). Garra fixa na `Hand_L`; na `Hand_R`, `Tool_Gripper`, `Tool_Welder` e `Tool_Brush` (pivô no encaixe da
  ferramenta; o FBX sai com as 3 visíveis, o Unity mostra uma). Empties filhos de `Waist`: `Socket_Charge`
  (0; 0,40; 1,16), +Z = +Y (costas) e `Carry_Point` (0; −0,41; 0,60) = meio das pontas das garras na pose de repouso,
  +Z = frente.
- **`estacao_robos`** → `Art/Base/estacao_robos.fbx` (id `robot_station`). Caixa escura 0,54 × 0,56 × 0,2 m com
  cantoneiras laranja, luzes ciano, conduítes até o chão; `ChargeArm` (braço telescópico, gira em X no cubo, dobra pra
  cima quando livre). 1.828 triângulos. `Socket_Mount` (origem, **+Z = +Y**, pra dentro da parede — antes era −Y e,
  pela regra de encaixe, a estação ficava de costas), `Socket_Dock` (0; −1,0; 0), +Z = frente do robô docado,
  `Socket_Plug` (0; −0,60; 1,16): com o robô no `Socket_Dock`, cai a 0,0 mm do `Socket_Charge` (`check_dock()` em
  `robos.py` confere isso e o encaixe no `Socket_Face` da fundação de parede, que não mudou).
- Renders (OptiX GTX 1660) em `robo_unico/`: `v1` (bloco), `v2` (braços e garras mais robustos, cabeça e visor
  maiores, mochila clara), `v3` (lentes do lado certo, cubo do braço com aro laranja) — `v3` em qualidade final
  (128 amostras): `v3_folha.jpg` (frente/lado/costas + astronauta), `v3_robo_34/frente/lado/tras.jpg`,
  `v3_ferramentas.jpg` (garra, solda, escova + caixa no `Carry_Point`), `v3_doca.jpg` e `v3_doca_perto.jpg`
  (fundação de parede + estação + robô docado com o plugue na tomada).
- Comandos: `blender -b --python ferramentas/blender/robos.py` (blend + conferência) e
  `blender -b --python ferramentas/blender/render_robos.py -- v3 final`.
- **Diferenças em relação ao conceito:** proporção um pouco mais esguia (esteiras e chassi menores que no conceito);
  tronco octogonal liso (o conceito tem mais placas e parafusos); garras em segmentos retos; mangueiras simples;
  a mochila é uma caixa só (no conceito há um cilindro de bateria ao lado); a estação de parede é mais baixa e o
  plugue entra pelas costas com o robô de frente pra fora da parede (no conceito o robô encosta de lado).

## Diferenças em relação ao conceito (honesto)

- **Escala real na folha:** no `vei_01` os robôs e o poste aparecem quase do tamanho dos rovers; aqui estão em
  escala (robô ~1,1 m), então ficam pequenos na folha.
- Visual "low-poly limpo": sem texturas, sujeira, arranhões ou parafusos densos (item 6 da fila). Pneus com garras em
  chevron simples; o conceito tem pneus mais altos e arredondados e rodas com mais detalhe.
- **Rover pressurizado (versão anterior, substituída pela v2 acima):** sem o colar (D27), os suitports voltaram pra **face traseira, um de cada lado da porta**,
  como no `vei_01`. No conceito o centro da traseira é uma escotilha redonda; aqui é uma porta retangular chanfrada
  com vigia redonda (passagem de pessoa, não de acoplamento). Sem interior (as janelas escuras com brilho ciano
  disfarçam). Rodas Ø 1,68 m (o conceito
  parece ter ainda maiores).
- **Minerador:** segue o `vei_04`/`vei_01` (6 rodas, cabine laranja, caçamba, braço com broca) mais que o MR-01
  (4 rodas, corpo branco, braço baixo). Sem a esteira transportadora da caçamba do `vei_04`; a broca é mais simples.
- **Caminhão:** 6 rodas (o `vei_01` mostra 8) por causa do padrão de nomes F/M/R; sem o painel solar em tesoura do
  conceito (o solar foi pro teto da cabine) e com 3 contêineres em vez de 2.
- **Trator:** a lâmina e as esteiras são mais simples (esteira em "estádio", sem a roda motriz elevada); os cilindros
  de levante ficam no objeto `Blade` (não esticam sozinhos).
- **Rover aberto:** capô mais comprido e baixo que no conceito; amortecedores menos destacados; sem para-lamas.
- Poste de recarga mais baixo e com o braço reto (no conceito o braço faz um arco alto).
- Antena parabólica e faróis de teto são simples; sem poeira/rastro de pneu no render de expedição.

## Backlog

- Fundo do rover pressurizado: beliches e bancada (a cabine da frente já existe na v2).
- Variantes/módulos da D23: guincho, carga extra, luzes, scanner melhor, brocas do minerador; drones e trem (Fim).
- Esteira transportadora do minerador; caminhão com 8 rodas ou reboque; painel solar retrátil (tempestade).
- Cilindros hidráulicos que esticam (dois objetos com "look at") no braço do minerador e na lâmina do trator.
- Placas/números de identificação (ex.: "MR-01") e LODs; texturas/desgaste/poeira (item 6 da fila).

> Nota (10/12/2026): os scripts geram os renders em PNG; no repositório eles foram convertidos para **JPG** (qualidade 90) para não pesar o Git. Os nomes `vN_*.png` citados acima existem como `vN_*.jpg`.
