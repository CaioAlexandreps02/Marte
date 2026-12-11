# Energia — geração, armazenamento e consumo

> Sessão aberta em 11/12/2026 (pedido do Caio: começar por baterias e painéis solares e planejar o consumo em geral).
> **Tudo aqui é proposta** até o Caio aprovar; o que fechar vai para a DECISOES. Números em `Data/`, nunca no código.
> Já decidido antes: rede por **cabos nas fundações + postes** (D22), a base conectada compartilha energia (D21),
> veículos com bateria própria em W/Wh (D32, `Data/vehicles.json`), luz de estado vermelha = sem energia (D22).

## 1. Unidades
- **kW** para potência (quanto gera/gasta agora) e **kWh** para energia guardada (bateria). Os veículos já usam
  W/Wh — mesma família, só muda a escala.
- Na simulação: inteiros (W por tick, energia em W·tick), tick 20/s (D5, determinismo).

## 2. Dia e noite (pré-requisito do solar)
- Proposta: **1 sol de jogo = 30 min reais** → ~20 min de luz (o painel sobe de manhã, pico ao meio-dia, cai à tarde)
  + ~10 min de noite. Em Marte real dia e noite têm quase o mesmo tamanho; encurtar a noite deixa a bateria
  importante sem virar castigo. A **cama pula a noite** (D21).
- O sol vem do **tempo da simulação** (tabela inteira de 0 a 1000 pela hora do sol); o Unity só move a luz.
- **Tempestade de poeira:** solar cai a ~25% por alguns sóis, com previsão (D10).

## 3. Geração
| Fonte | Quando | Proposta | Fase |
|---|---|---|---|
| **Painel solar** | dia | **3 kW de pico**; média do sol ≈ 1,3 kW. Poeira acumula e tira até 50% (robô ou o jogador limpa) | MVP |
| RTG pequeno | sempre | ~0,3 kW fixo, sem combustível; **só vem embutido no MOXIE inicial** (como o Perseverance real) | MVP (só no MOXIE) |
| Gerador de metano | quando ligado | metano + O₂ → ~20 kW; reserva para noite e tempestade (D30) | fim do MVP / pós |
| Turbina eólica | vento | fraca no normal, **rende mais na tempestade** (complementa o solar) | pós-MVP (ideia) |
| Reator nuclear compacto | sempre | ~100 kW, combustível nuclear da Terra | pós-MVP |

## 4. Armazenamento
- **Bateria:** **10 kWh**, carrega/descarrega até **15 kW**. Sobra de geração carrega; falta descarrega.
- Exemplo de conta: uma fábrica de 20 kW numa noite de 10 min gasta ~3,3 kWh → 1 bateria segura com folga, mas a
  base inteira vai precisar de várias.
- Traje, robôs e veículos têm **bateria própria** e recarregam da rede (estação do traje, estação de robôs, poste de
  recarga, garagem).

## 5. Consumo (proposta inicial, kW)
| Grupo (prioridade) | Construção | kW |
|---|---|---|
| **1. Vida** | Módulo da base (suporte de vida embutido, D31) | 3 (sempre) |
| | Câmara de ar / garagem (só no ciclo) | 2 / 6 |
| | MOXIE | 4 (o inicial se alimenta do próprio RTG enquanto não há rede) |
| **2. Recarga** | Estação do traje · estação de robôs | 2 · 3 |
| | Poste de recarga (veículo carregando, já em `vehicles.json`) | 18 |
| **3. Produção** | Extrator | 6 |
| | Extrator de umidade | 8 |
| | Forno | 15 |
| | Fabricador (só imprimindo) · Montadora | 10 · 12 |
| | Reator de metano | 30 (a máquina "cara" de propósito) |
| | Bancada de laboratório | 2 |
| — | Tubo de cápsulas, canos, postes, fundações | 0 |

Máquina parada (sem entrada ou com saída cheia) gasta só 10%.

## 6. Quando falta energia
Proposta: **prioridade + divisão proporcional**.
1. A rede atende primeiro **Vida**, depois **Recarga**, depois **Produção**.
2. Dentro do grupo que não coube inteiro, **todas as máquinas andam mais devagar** na mesma proporção (ex.: 70% da
   energia → 70% da velocidade). Nada queima, nada desliga de vez.
3. Luz de estado âmbar piscando = energia parcial; vermelha = zero (D22). Aviso na HUD.
- Alternativa descartada por ora: **disjuntor** estilo Satisfactory (tudo desliga e o jogador religa) — mais punitivo.

## 7. Rede
- Uma **rede** = tudo que está ligado: a base encaixada (módulos/corredores/hubs/câmara de ar/garagem/anteparas e os
  móveis dentro) e o que estiver ligado por cabo (alcance ~25 m, poste 50 m). **Fundações não conduzem** (D42).
- Painel e bateria podem ficar no chão (pernas auto-niveladoras) ou em fundação; precisam de cabo/poste até a rede.
- Simulação recalcula as redes só quando algo é construído/desmontado (não a cada tick).

## 8. O que o jogador vê
- **PAD:** quadro de energia da rede onde está — geração × consumo agora, bateria (% e "acaba em X min"), previsão do
  pôr do sol e da tempestade.
- **Mirando uma máquina:** kW que pede e % que está recebendo.

## Implementado (11/12/2026)
- Simulação: `Data/power.json` + `World.StepPower` (sol, redes, prioridades, bateria, RTG). Ver HISTORICO.
- **Revisto pela D40:** as redes não são mais por raio (`reachM` saiu). Liga sozinho só o que está em **fundações
  encostadas**; o resto precisa de **cabo de cobre** entre tomadas (`World.Cables.cs`, bloco `cable` do `power.json`).
- **Definitivo (D42, 11/12/2026):** fundações, paredes e pisos **não conduzem** mais (saiu o `foundationM`). Só as
  **peças da base** conduzem entre si: `baseM` em `power.json` = do centro até o encaixe mais longe (Socket_* do
  modelo × 1,6); duas peças com os centros a até `baseM + baseM + 1 m` (plano X/Z) estão encaixadas. Um **móvel**
  (categoria "Móveis" do catálogo) com o centro dentro do `baseM` de uma peça da base recebe energia dela. Corredores,
  hubs e anteparas conduzem mas **não têm tomada** (`"socket": false`). Máquinas, postes, painéis, baterias e a
  ligação da base à rede: **só cabo**. Limite conhecido (`ponytail:` em `World.Cables.cs`): o alcance é um círculo em
  volta do centro, não os encaixes reais; peças da base lado a lado a menos de 1 m também se ligam.
- Ainda não: poeira nos painéis, tempestade, consumo parado de 10% (precisa das máquinas funcionando), gerador de metano.

- Unity (11/12): `SunCycle` (luz do Sol + linha de energia no HUD) e `PowerView` (luz de estado, bateria, rastreador). Céu (cópia do material) e névoa escurecem à noite. Noite completa (11/12): estrelas, Fobos, Deimos, Terra, luzes da base e cama pulando a noite. Quadro no PAD ainda não.

## 9. Modelos 3D (Blender) ✅ 11/12/2026
- Conceitos aprovados: `design/energia-v1/`. Modelos em `ferramentas/blender/fabrica.py` (`painel_solar`,
  `painel_rastreador`, `bateria`), FBX em `Unity/Assets/Art/Fabrica/`, renders `design/fabrica/modelos/en1_*.png`.
- Para o Unity animar: rastreador `Head` (gira em Z) + `Panel` (inclina em X); bateria `Charge_1..5` (acender pelo
  nível); empty `Power` = ponto de ligação; luz `StatusLight`.

## Decidido (D34, 11/12/2026)
- Sol de 30 min (20 dia + 10 noite) ✅ · prioridade + proporcional ✅ · MOXIE inicial com RTG ✅

- **Dois painéis** ✅: fixo (desde o início) e rastreador (gira com o Sol, ~35% a mais no dia, custa um pouco mais,
  liberado pela tecnologia Energia solar).

## Atualização 11/12/2026 — máquina parada, robôs e peças que faltavam
- **Máquina parada** (sem entrada ou saída cheia) pede só `idlePercent` (10%) do `loadW`. Parada por falta de energia pede tudo.
- **Robôs** (`robots` em `Data/power.json`): bateria própria (300–400 Wh), gastam `workW` trabalhando e andando
  (~15 min); com 20% vão em linha reta ao poste de recarga ou garagem mais perto, puxam `chargeW` (3 kW, grupo Recarga do
  poste, ~6 min) e voltam ao posto. Simulação em `Simulation/World.Robots.cs`; o `RobotView` segue a posição simulada.
- **Entraram na rede:** computador de comando (0,5 kW), terminal de parede (0,1 kW), hidroponia (1,5 kW) e plataforma
  de pouso (0,5 kW, luzes), todos no grupo Vida.
- **Ainda sem função:** estação do traje e bancada gastam fixo; a estação de robôs não carrega nada (o poste carrega).

## Bateria do traje (Caio, 11/12/2026)
- `Data/suit.json`: 300 Wh; fora da base 500 W (~36 min), laser coletando +1000 W (~12 min coletando sem parar);
  recarga na estação do traje 1,5 kW (~12 min do zero), grupo Recarga — a estação só puxa com traje pendurado e não cheio.
- Dentro de peça pressurizada (o Unity avisa com `SetPlayerIndoors`, olhando o teto acima da câmera) não gasta.
- Pendurar (`DockSuit`) só dentro da base; uma estação por traje. Sem traje: sem coleta e a câmara de ar não
  despressuriza. Estação desmontada com o traje nela: o traje volta para o jogador.
- Ainda não: traje visível pendurado, O₂ simulado, recarga em rover/poste de campo, baterias Mk2.
