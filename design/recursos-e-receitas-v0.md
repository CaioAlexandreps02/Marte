# Recursos e receitas — base v0 (proposta)

> **Aprovada pelo Caio em 27/09/2026 como base inicial** (ajustar jogando). Proposta para a **Fatia 1** ("primeira fábrica funcionando"), com um olho no MVP (D13). É uma **base
> para começar**: números provisórios, ajustar jogando. Tudo em `Data/` (nada no código). Fontes: D17, D18, D19,
> decisão do Solo Marciano (27/09) e [pesquisa de recursos](../referencias/recursos-marte-pesquisa.md) seção 6.4.

## 1. Princípios
- **Poucas coisas, bem usadas.** Fatia 1 = **2 recursos brutos**, **2 produtos de forno**, **2 peças** e **1 item da
  Terra**. O resto entra por fatias.
- **Conta fácil de fazer de cabeça:** velocidades em **itens por minuto**, múltiplos de 15/30/60 (como o Satisfactory).
- **Teor muda a velocidade de extração, não a receita** (D17).
- **Mão lenta, máquina rápida:** coletar à mão serve para começar; o extrator é 3–4× mais rápido (D18).

## 2. Recursos brutos
| Recurso | Onde | Como achar | Coleta |
|---|---|---|---|
| **Minério de ferro** | Depósitos escondidos pelo mapa | **Satélite** (D18) | Mão (laser) ou **Extrator** |
| **Solo Marciano** | Depósitos em **mancha** de solo claro, vários | **Visível** (sem satélite), já no mapa | Mão ou **Extrator** (abre cavidade rasa) |

**Próximos (MVP, fora da Fatia 1):** **Sílica** (vidro do domo) e **Ar/CO₂** (oxigênio pelo MOXIE), como na pesquisa 6.4.

## 3. Itens (ordem do `items.json` — só adicionar no fim)
| # | id | Nome | Tipo | Pilha |
|---|---|---|---|---|
| 0 | `martian_soil` | Solo marciano | bruto | 50 |
| 1 | `iron_ore` | Minério de ferro | bruto | 50 |
| 2 | `iron_ingot` | Lingote de ferro | forno | 50 |
| 3 | `concrete` | Concreto | forno | 50 |
| 4 | `iron_plate` | Placa de ferro | peça (Fabricador) | 50 |
| 5 | `iron_beam` | Viga de ferro | peça (Fabricador) | 25 |
| 6 | `electronics_kit` | Kit eletrônico | **da Terra** (não se fabrica ainda) | 20 |

**Kit eletrônico:** chips e motores não dá pra fazer em Marte no começo (fiel à realidade e à D17: "dependência da
Terra diminui com o tempo"). A base começa com um estoque; mais kits vêm nos foguetes (Suprimentos da Terra, depois).

## 4. Máquinas da Fatia 1
| Máquina | Faz | Velocidade (provisória) |
|---|---|---|
| **Extrator** | Posto **em cima de um depósito** (ferro ou solo). No solo, abre a cavidade rasa | Teor **baixo 30/min · médio 60/min · alto 120/min** |
| **Forno** | **Uma máquina, receita escolhida** (mais simples que dois fornos) | ver receitas |
| **Tubo de cápsulas** | Leva itens entre máquinas (D17) | **60 itens/min** |
| **Depósito** | Guarda itens | 400 itens (8 espaços de 50) |
| **Fabricador** | Só na base (D19): fila, lotes, bandeja | ver receitas |

**Coleta à mão (proposta de ajuste):** baixo 15/min (4 s) · médio 20/min (3 s) · alto 30/min (2 s). Hoje está
20/30/48 por minuto — perto demais do extrator.

## 5. Receitas
### Forno (uma receita por vez, escolhida pelo jogador)
| Receita | Entra | Sai | Tempo | Ritmo |
|---|---|---|---|---|
| **Lingote de ferro** | 1 minério de ferro | 1 lingote | 2 s | 30 lingotes/min |
| **Concreto** | 2 solo marciano | 1 concreto | 4 s | 15 concretos/min (gasta 30 solo/min) |

*Casamento proposital:* 1 extrator de teor **baixo** alimenta 1 forno exato; teor médio alimenta 2; alto alimenta 4.

*Simplificação [JOGO]:* reduzir ferro de verdade precisa de um redutor (hidrogênio ou carbono); aqui o forno faz sozinho.
Concreto real (Marscrete) precisa de enxofre; aqui é só o solo (decisão do Caio).

### Fabricador (lotes, D19)
| Peça | Entra | Máx. por lote | Tempo do lote |
|---|---|---|---|
| **Placa de ferro** | 2 lingotes | 10 | 4 s + 1 s por peça |
| **Viga de ferro** | 3 lingotes | 5 | 6 s + 2 s por peça |

## 6. Custo das construções (pagas com o inventário ao construir)
| Construção | Custo |
|---|---|
| **Extrator** | 6 placas + 2 vigas + 1 kit eletrônico |
| **Forno** | 4 placas + 10 concretos + 1 kit eletrônico |
| **Tubo de cápsulas** (por célula) | 1 placa |
| **Depósito** | 4 placas + 6 concretos |

*Como paga (a confirmar na sessão de construção):* direto do inventário ao colocar, como no Satisfactory. A planta no
chão feita pelos robôs (D17) vem depois.

## 7. Começo do jogo (sem travar)
O problema do ovo e da galinha: sem forno não tem placa, sem placa não tem forno. Proposta:
- **A base inicial (D19) já vem com 1 Forno** montado pelos robôs, além do Fabricador.
- **A caixa da base começa com:** 20 placas de ferro, 4 vigas, 6 kits eletrônicos (carga do pouso).
- **Caminho do jogador:** coleta minério e solo à mão → põe no forno da base → imprime placas e vigas → constrói o
  primeiro extrator no depósito de ferro perto da base → tubo até o forno → depósito. **Fatia 1 fechada.**

## 8. Implementação
**Feito (27/09):** itens, receitas do forno, extrator por teor, coleta à mão mais lenta, forno com receita escolhida
(`SetRecipe`), custos em `buildings.json`, `fabricator.json`, `start.json` (validados; 35 testes).
**Falta:** o Fabricador em si (fila/lotes/bandeja), a base inicial com forno e caixa, e o comando de construir
descontando do inventário (junto com o modo construção).

### Plano original
- `Data/items.json`: itens 4–6. `Data/recipes.json`: receitas do forno (já tem as duas) + receitas do Fabricador.
- Extrator com velocidade **por teor** (hoje o minerador tem uma velocidade só).
- Forno com **receita escolhida** (hoje a fundição tem receita fixa) → comando `SetRecipe`.
- Custos de construção em `Data/` (arquivo novo) e o comando de construir descontando do inventário.
- Estoque inicial da caixa da base em `Data/`.

## Em aberto
- Quantos depósitos de Solo Marciano e de ferro (hoje 36 e 49 provisórios).
- Se o forno de concreto e o de ferro devem virar máquinas diferentes mais tarde (sinterizadora × forno de redução, D17).
- Energia das máquinas (entra na Fatia 3, com os painéis).
