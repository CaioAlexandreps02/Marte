# Fabricação de peças e base inicial

> Decidido em 26/09/2026 (D19). Referências: Minecraft (traje/grade), Subnautica (fabricador na cápsula),
> Satisfactory (bancada, depois máquinas). História real: **robôs pousam antes e montam parte da base** (D17,
> planos NASA/SpaceX). Números provisórios → `Data/`.

## 1. Onde se fabrica
| Lugar | O quê | Referência |
|---|---|---|
| **Traje** | **Nada.** O traje só coleta (D18) | Satisfactory / Subnautica |
| **Fabricador** (na base inicial) | Peças, ferramentas e componentes, com **fila que roda sozinha** | Mistura do fabricador do Subnautica com a bancada do Satisfactory |
| **Máquinas** (montadora, sinterizadora, forno… D17) | Produção em escala, automática, ligada por tubos de cápsulas | Satisfactory |

## 2. Fabricador (impressora 3D industrial)
- Veio com os robôs; fica na base inicial. Base real: impressoras 3D já funcionam na Estação Espacial.
- **Diferença para as máquinas:** o Fabricador faz **muitas receitas, devagar, um lote por vez**; a montadora faz **uma
  receita, sem parar**, alimentada por tubos. Automatizar vale a pena porque o Fabricador sozinho não dá conta.

### 2.1 Como funciona (Caio, 26/09/2026)
1. **Pedido pelo tablet, de qualquer lugar** (aba de fabricar): escolhe o item e a quantidade; o pedido vai "por rádio"
   para a impressora da base. Não fabrica na hora.
2. **Material sai do inventário do jogador na hora do pedido** (simples; o jogador precisa estar carregando tudo).
3. **Lotes na mesa de impressão:** cada receita tem um **máximo por impressão** (peças pequenas cabem muitas na mesa,
   peças grandes poucas). Pedido de 20 com máximo 10 → **2 lotes de 10**, um depois do outro.
4. **Fila:** os pedidos esperam em fila e a impressora trabalha sozinha (gasta energia da base; sem energia, pausa).
5. **Tempo por lote = base + um pouco por peça:** encher a mesa compensa, mas não sai de graça.
6. **Bandeja de saída** (inventário interno): cada lote pronto vai para a bandeja e a mesa fica livre para o próximo.
   **Recolher só indo até a impressora** (físico: o traje carrega; o tablet só vê e pede).
7. **Bandeja cheia → o excesso vai para a caixa de armazenamento da base.** *(Sugestão: se a caixa também estiver
   cheia, a impressora pausa e o tablet avisa; nada se perde.)*
8. *(Sugestão)* **Cancelar um pedido:** o material volta para a **bandeja** (ele já saiu do traje), não para o traje.
9. **Animação (depois):** bico imprimindo camada por camada, peças surgindo na mesa, braço levando a mesa pronta
   para a bandeja. No MVP: cubo com barra de progresso.

### 2.2 Técnico (D5)
Máquina da simulação: entidade com ID; **fila** (receita, quantidade que falta), **lote atual** (receita, peças,
progresso em ticks), **bandeja** (espaços com pilhas, como o inventário). Comandos: `QueuePrint(jogador, fabricador,
receita, quantidade)` (valida e tira o material do inventário), `CancelPrint(...)`, `TakeTray(jogador, fabricador)`
(o Unity só manda se o jogador estiver perto). Receitas do Fabricador em `Data/` com `porImpressao`, `ticksBase`,
`ticksPorPeca` e ingredientes. Salva e sincroniza como o resto.

## 3. Base inicial (montada pelos robôs antes do jogador chegar)
No pad de pouso da base B2 "Terraço do Lago" (D16). No MVP, tudo em cubos.
- **Módulo habitat** pequeno: recarrega O₂ e energia do traje (D10).
- **Fabricador.**
- **Painéis solares + bateria:** energia inicial (alimenta o Fabricador e o habitat).
- **Caixa de armazenamento.**
- **Robôs com rodas estacionados:** os que montaram a base. No MVP ficam parados; depois ajudam a construir pela
  **planta no chão** (D17).

## 4. Primeiro domo
- **Não vem começado:** o jogador **escolhe onde e quando** construir o primeiro domo (continua sendo o objetivo do
  MVP, D13, mas sem lugar marcado).

## Em aberto
- Lista de receitas do Fabricador (sai da sessão de recursos e receitas).
- Se dá para construir um segundo Fabricador (ex.: numa base avançada) ou se ele é único.
- Quando os robôs "acordam" (tecnologia, energia, objetivo).
