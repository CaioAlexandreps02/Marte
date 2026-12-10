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
blender -b --python ferramentas/blender/montar_doca.py                   # acopla o rover pressurizado na base e valida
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
- Código: `veiculos.py` (peças), `montar_doca.py` (acoplamento + validação), `render_veiculos.py` (renders).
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
  - robô de limpeza: `Brush` (rolo, gira em X). Robô de braço: `RobotArm_1` (Z) → `_Upper` → `_Fore` (mesmo braço
    da montadora, escala 0,5).
  - caminhão: `Container_1..3` (pivô no centro da base, em cima da plataforma — tirar/pôr pelo guindaste).
  - rover aberto: `Suspension_FL/FR/RL/RR` (braços duplos + amortecedor laranja, pivô no chassi).
  - poste: `CableArm` (braço + cabo + plugue, gira em Z no topo do poste).
- **Luzes:** `Headlights` (`M_Head`, branco emissivo) e `TailLights` (`M_Tail`, **vermelho — permitido em veículo**)
  são objetos próprios pra ligar/desligar. Faixas ciano (`M_Glass`) ficam no corpo.
- **Empties:**
  - `Driver` e `Seat_N`: quadril do ocupante, orientação = do veículo (câmera 3ª pessoa/jogador).
  - `Socket_Charge`: tomada de recarga, +Z pra fora (o plugue do poste encaixa aqui).
  - `Socket_Plug` (poste): ponta do plugue, +Z apontando pra baixo/fora.
  - **`Socket_Dock`** (rover pressurizado): **mesma regra dos sockets da base** — centro da face do colar Ø 2,5 m
    (flange `FLANGE_R` = 1,38 m), eixo a **PORT_Z = 1,85 m** do chão, **+Z pra fora (traseira, +Y), +Y pra cima**.
    Encaixa direto em qualquer `Socket_*` de módulo/corredor com `montar_base.snap`. `Hatch_Dock` é a tampa do colar
    (o `snap` esconde quando acopla).
- Materiais: os do kit (`M_Panel`, `M_Joint`, `M_Trim`, `M_Glass`, `M_Metal`, `M_Light`) + os da fábrica (`M_Dark`,
  `M_White`, `M_Ore`) + `M_Tyre`, `M_Solar`, `M_Window` (vidro escuro azulado com brilho leve), `M_Head`, `M_Tail`,
  `M_Visor` (viseira dourada do traje), `M_Bristle` (cerdas). Nenhum vermelho fora das lanternas.

## Peças

| Peça | Medidas (C × L × A) | Objetos | Empties | Triângulos (meta) |
|---|---|---|---|---|
| `robo_auxiliar_braco` | 1,12 × 0,80 × 1,15 m; 6 rodas Ø 0,34 m; painel solar inclinado na frente, caixa atrás, braço com garra | `Body`, `Wheel_*` ×6, `RobotArm_1` → `_Upper` → `_Fore`, `Headlights`, `TailLights` | `Socket_Charge` | 5.818 (≤ 6k) |
| `robo_auxiliar_limpeza` | 1,39 × 0,80 × 1,06 m; rolo-escova Ø 0,27 m na frente, solar no teto | `Body`, `Wheel_*` ×6, `Brush`, `Headlights`, `TailLights` | `Socket_Charge` | 5.598 (≤ 6k) |
| `rover_aberto` | 4,11 × 2,42 × 2,81 m; 4 rodas Ø 1,0 m; gaiola, 2 bancos, painel solar no teto, scanner (parabólica), farol de teto, bagageiro com 2 caixas | `Body`, `Wheel_FL/FR/RL/RR`, `Suspension_*` ×4, `Headlights`, `TailLights` | `Driver`, `Seat_1`, `Socket_Charge` | 10.522 (≤ 25k) |
| `rover_minerador` | 7,98 (com o braço) × 3,40 × 3,53 m; 6 rodas Ø 1,32 m; cabine laranja à esquerda, caixa de equipamento com solar, caçamba com minério, braço de 3 juntas com broca helicoidal | `Body`, `Glass`, `Wheel_*` ×6, `Arm_Base` → `Arm_Boom` → `Arm_Stick` → `DrillHead`, `OreLoad`, `Headlights`, `TailLights` | `Driver`, `Socket_Charge` | 13.174 (≤ 25k) |
| `rover_pressurizado` | 9,07 × 4,06 (com os trajes) × 5,06 m (com antena; teto 3,85 m); 6 rodas Ø 1,68 m; cabine chanfrada, 5 janelas por lado + para-brisa, 12 painéis solares no teto; colar de acoplamento Ø 2,5 m atrás (sanfona + flange amarela); **2 suitports nos cantos traseiros chanfrados com trajes acoplados por fora** | `Body`, `Glass`, `Wheel_*` ×6, `Hatch_Dock`, `Headlights`, `TailLights` | `Socket_Dock`, `Driver`, `Seat_1`, `Socket_Charge` | 17.570 (≤ 25k) |
| `caminhao_carga` | 10,53 × 3,00 × 3,96 m; 6 rodas Ø 1,36 m (1 eixo na frente + 2 atrás); cabine baixa em cunha (autônomo, rota gravada), mastro de sensores, plataforma com grade, 3 contêineres 2,1 × 2,05 × 1,5 m | `Body`, `Glass`, `Wheel_*` ×6, `Container_1..3`, `Headlights`, `TailLights` | `Driver`, `Socket_Charge` | 11.292 (≤ 25k) |
| `trator_terraplanagem` | 5,47 (com a lâmina) × 3,64 × 3,48 m; esteiras 0,70 m de largura; lâmina curva 3,5 × 1,07 m; barra de sensores ciano, solar, casa de máquinas | `Body`, `Track_L`, `Track_R`, `Blade`, `Headlights`, `TailLights` | `Socket_Charge` | 5.042 (≤ 20k) |
| `poste_recarga` | 1,22 × 2,01 (com o braço) × 3,05 m; coluna com tela, grade e faixas ciano; braço laranja giratório com cabo e plugue | `Body`, `CableArm` | `Socket_Plug` | 1.802 (≤ 3k) |

## Validação do acoplamento (`montar_doca.py`)

`domo_pequeno` —`Socket_E`→ `tubo_curto` —`Socket_B`→ `rover_pressurizado.Socket_Dock`, posicionados **só pelos
sockets** (`montar_base.snap`). Resultado da v5:

- **2 pares de sockets coincidentes, pior distância 0,000 mm, pior ângulo 0,000°** (eixo e "cima").
- Rodas no chão: as 6 com o ponto mais baixo a **0,98 mm** de z = 0; rover **nivelado (inclinação 0,000°)**; a origem
  do rover cai em z = 0 sem ajuste → a altura do colar (1,85 m) bate com a do kit.
- O casco do rover fica a 7,46 m do centro do domo (sem colisão); `Hatch_Dock` e a tampa do tubo somem no encaixe.
- Sockets livres (esperado): `domo_pequeno.Socket_N/S/W`, `rover_pressurizado.Socket_Charge`.

## Renders (v5 final)

- Folha da frota (como `vei_01`): `v5_folha.jpg`
- Acoplamento: `v5_doca.jpg` · Expedição (rover aberto, chão ocre, céu caramelo, base ao fundo): `v5_expedicao.jpg`
- Estúdio 3/4 de cada peça: `v5_<peca>.png` (pressurizado visto de trás, pra mostrar colar e suitports).
- Rodadas anteriores: `v1_*` (primeiro bloco), `v2_*` (rodas maiores no pressurizado/minerador/caminhão, vidro escuro,
  cabine do caminhão rebaixada, esteiras à mostra no trator, robô com braço reorganizado), `v3_*` (para-brisas na face
  certa, moldura laranja do colar, folha mais fechada), `v4_*` (escova, painéis dos robôs, braço do minerador mais
  grosso, céu caramelo).

## Diferenças em relação ao conceito (honesto)

- **Escala real na folha:** no `vei_01` os robôs e o poste aparecem quase do tamanho dos rovers; aqui estão em
  escala (robô ~1,1 m), então ficam pequenos na folha.
- Visual "low-poly limpo": sem texturas, sujeira, arranhões ou parafusos densos (item 6 da fila). Pneus com garras em
  chevron simples; o conceito tem pneus mais altos e arredondados e rodas com mais detalhe.
- **Rover pressurizado:** no `vei_01` os trajes ficam na face traseira dos dois lados do colar; com o colar no tamanho
  real do corredor (Ø 2,5 m + flange) não sobra lugar na traseira de 3,2 m, então os suitports foram pros **cantos
  traseiros chanfrados** (ainda atrás, virados pra trás/fora). Sem interior (as janelas escuras com brilho ciano
  disfarçam); sem a escada/plataforma do `vei_03` (o acoplamento é tubo↔colar direto). Rodas Ø 1,68 m (o conceito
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

- Interior do rover pressurizado (cabine, beliches, bancada) e porta interna do colar animada.
- Variantes/módulos da D23: guincho, carga extra, luzes, scanner melhor, brocas do minerador; drones e trem (Fim).
- Esteira transportadora do minerador; caminhão com 8 rodas ou reboque; painel solar retrátil (tempestade).
- Cilindros hidráulicos que esticam (dois objetos com "look at") no braço do minerador e na lâmina do trator.
- Placas/números de identificação (ex.: "MR-01") e LODs; texturas/desgaste/poeira (item 6 da fila).

> Nota (10/12/2026): os scripts geram os renders em PNG; no repositório eles foram convertidos para **JPG** (qualidade 90) para não pesar o Git. Os nomes `vN_*.png` citados acima existem como `vN_*.jpg`.
