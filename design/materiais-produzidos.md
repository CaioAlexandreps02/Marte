# Materiais produzidos — proposta v1 (11/12/2026)

> **Aprovada (D39, 11/12/2026).** Entra em `Data/` conforme as máquinas de cada nível forem implementadas.
> Atualiza a Tabela B de [cruzamento-materiais.md](cruzamento-materiais.md) (25/09) com as decisões novas:
> sem hidrogênio como item (D31), ar automático, Forno com receitas (D31), Fabricador × Montadora (D37),
> kits eletrônicos da Terra (D33). Quantidades e tempos ficam para o balanceamento.

**Regras usadas**
- Todo coletável tem **pelo menos um uso**; os comuns têm vários.
- **Profundidade:** MVP com 1–2 passos; meio de jogo até 3; fim até 4 (bruto → refinado → liga → componente).
- **Poucas máquinas novas:** só 3 depois do MVP — **Reator químico**, **Separador** e **Refinaria elétrica**
  (eletrólise de sal fundido para Mg e Al). O resto são receitas novas nas máquinas que já existem.
- O **ar (CO₂ e N₂) é automático** como na D31: receita que "usa ar" não pede item.

## 1. MVP (já existe ou está decidido)

| Produto | Entradas | Máquina | Usos |
|---|---|---|---|
| Lingote de ferro | Minério de ferro | Forno | Placa, viga, tubo, quase tudo |
| Concreto | Basalto ×2 | Forno | Fundações, pad, reforço |
| Tijolo marciano | Solo marciano ×2 | Forno | Paredes, pad, proteção contra radiação |
| Placa de ferro | Lingote ×2 | Fabricador / Montadora | Máquinas, módulos, veículos |
| Viga de ferro | Lingote ×3 | Fabricador / Montadora | Estruturas, máquinas |
| Tubo de ferro | Lingote ×2 | Fabricador / Montadora | Tubos de transporte, canos, MOXIE |
| Água | Ar (umidade) ou Gelo | Extrator de umidade / Extrator no gelo | Base, metano, estufa |
| Oxigênio | Ar | MOXIE | Base, traje, foguete |
| Metano | Água ×2 + ar | Reator de metano | Foguete, aquecedor de metano, plástico |
| **Plástico** *(novo no MVP, D39)* | Metano ×2 | Reator de metano (2ª receita) | Vedações, módulos, troca os polímeros da Terra — a tecnologia "Plásticos" já está nas 12 do MVP |

## 2. Início (logo depois do MVP)

| Produto | Entradas | Máquina | Usos |
|---|---|---|---|
| **Vidro** | Sílica ×2 | Forno | Painel de vidro, célula solar, estufa |
| **Aço** | Lingote ×2 + Carbonato | Forno | Viga/tubo melhores (rendem mais), tanque, máquinas Mk2 |
| ↳ Aço (atalho) | Ferro-níquel | Forno | Mesmo aço, sem carbonato — prêmio por achar o campo de meteoritos |
| **Fibra de basalto** | Basalto ×2 | Forno | Membrana, isolante dos canos (inverno) |
| **Enxofre** | Gipsita | Forno | Ácido (Reator químico) |
| ↳ Água (alternativa) | Gipsita ou Serpentina | Forno | Água longe do gelo (aquecer mineral hidratado) |
| **Painel de vidro** | Vidro ×2 + Viga | Montadora | Estufa, janelas, laboratório, rover pressurizado |
| **Membrana** | Plástico + Fibra de basalto | Montadora | Módulos infláveis, domo |

## 3. Meio de jogo

| Produto | Entradas | Máquina | Usos |
|---|---|---|---|
| **Concentrado de ilmenita** + **Concentrado de cromita** | Areia pesada (sai os dois juntos) | Separador | Titânio, inox |
| **Magnésio** | Olivina ou Serpentina | Refinaria elétrica | Silício, titânio, peças leves |
| **Alumínio** | Pedra branca | Refinaria elétrica (energia alta) | Chapa de alumínio, cabo |
| **Níquel** | Ferro-níquel + Enxofre (ácido) | Reator químico | Inox, bateria, catalisador local |
| ↳ Platinoides (subproduto raro) | sai junto com o Níquel | Reator químico | Catalisador premium, **envio para a Terra** |
| **Silício** | Sílica + Magnésio | Forno Mk2 | Célula solar, eletrônica local |
| **Titânio** | Concentrado de ilmenita + Magnésio | Forno Mk2 | Traje avançado, rover pressurizado, domo |
| **Inox** | Aço + Concentrado de cromita + Níquel | Forno Mk2 | Tanque pressurizado, canos de alta vazão |
| **Fertilizante** | Apatita (+ ar: nitrogênio) | Reator químico | Estufa rende mais, vegetação da terraformação |
| **Chapa de alumínio** | Alumínio | Montadora | Veículos, robôs, módulos leves |
| **Cabo** | Alumínio | Montadora | Rede elétrica longa, motor, célula solar |
| **Motor** | Cabo + Aço + Lingote | Montadora | Máquinas Mk2, robôs, veículos |
| **Bateria Ni-Fe** | Níquel + Lingote | Montadora | Bateria da rede local, robôs, veículos |
| **Célula solar** | Silício + Vidro + Cabo | Montadora | **Painel solar feito em Marte** |
| **Tanque pressurizado** | Inox + Plástico | Montadora | Rover pressurizado, foguete, bioreator |
| **Catalisador** (local) | Níquel | Montadora | Reator de metano Mk2, Reator químico — para de vir da Terra |

## 4. Fim de jogo

| Produto | Entradas | Máquina | Usos |
|---|---|---|---|
| **Gás estufa (PFC)** | Fluorita + Metano | Reator químico | **Terraformação: temperatura** |
| **Aerogel** | Sílica + ar (CO₂ supercrítico) | Reator químico | Isolante do domo, traje avançado |
| **Kit eletrônico local** | Silício + Cabo + Plástico | Montadora | Para de depender da Terra (D33: robôs, máquinas) |
| **Ciência** (não físico) | Amostras | Bancada de laboratório | Pesquisa (D28) |

## 5. Uso de cada coletável (checagem)

| Coletável | Vira |
|---|---|
| Solo marciano | Tijolo marciano |
| Basalto | Concreto, fibra de basalto |
| Minério de ferro | Lingote → placa, viga, tubo, aço |
| Sílica | Vidro, silício, aerogel |
| Gipsita | Enxofre, água alternativa |
| Pedra branca | Alumínio |
| Olivina | Magnésio |
| Serpentina | Magnésio, água alternativa |
| Carbonato | Aço |
| Apatita | Fertilizante |
| Areia pesada | Concentrados de ilmenita e cromita |
| Fluorita | Gás estufa (PFC) |
| Gelo | Água (rápido) |
| Ferro-níquel | Aço (atalho), níquel, platinoides |
| Amostras | Ciência |

**Da Terra, e quando deixa de precisar:** kit eletrônico (fim), catalisador (meio), polímeros (MVP, pelo
plástico), sementes (estufa, pós-MVP), combustível nuclear (sempre da Terra).

**Cortado da proposta antiga:** hidrogênio, monóxido de carbono, amônia, Marscrete (o concreto de basalto já cumpre),
solo cultivável/comida (vão para a sessão da colônia), deutério (fusão fica fora).
