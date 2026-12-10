# Ferramentas do jogador: tablet, inventário, coleta e prospecção

> Decidido em 26/09/2026 (D18). Referências: Subnautica (PDA), Satisfactory (inventário, coleta manual lenta, scanner
> de pulso), Surviving Mars (varredura de setores, painéis de gestão). Regra: **é um jogo** — meio-termo entre o real e
> o divertido. Números abaixo são **provisórios** e vão para `Data/` (nada no código).

## 1. Tablet do antebraço ("PAD")
Centro das funções do jogador, preso no **antebraço esquerdo** do traje (como o PDA do Subnautica).

- **MVP:** uma tecla (Tab) abre o tablet em **tela cheia**. A animação (braço subindo, o jogador olhando, a tela
  crescendo até ocupar a visão) vem depois, sem mudar a lógica.
- **Abas no MVP:** Inventário · Mapa (com o satélite) · Traje (O₂, energia, carga) · Construção (catálogo de plantas).
- **Abas futuras:** Colônia (o "overview" do Surviving Mars, D1: gestão do chão, pelo tablet), Pesquisa, Registros
  (logs achados nos marcos, codex/tutorial).

## 2. Inventário: espaços com pilhas
- **Modelo do Satisfactory:** cada espaço guarda uma pilha de um item. Minério empilha mais (ex.: 50), peças menos (ex.: 20).
- **Começo:** **24 espaços** no traje (D20, era ~12).
- **Crescimento:** **módulos de carga do traje** (2 encaixes, +6 cada na mesma grade → até 36, D20) · **carga do rover** (bem maior) · **caixas de
  armazenamento** na base.
- **Justificativa de jogo:** o traje tem um **compactador** que prensa o material coletado em cartuchos (ficção que
  explica carregar mais do que caberia de verdade).
- Inventário é **estado da simulação** (D5): pertence à entidade do jogador (ID), muda só por comandos
  (coletar, mover, construir), é salvo junto e serve para o co-op futuro. O tablet só mostra e envia comandos.

## 3. Coleta à mão: laser + coletor magnético
- **Como funciona:** segurar o botão apontando para o afloramento → o **laser fragmenta a rocha** e o **coletor
  magnético suga os fragmentos** para o traje. Visual simples: raio, faíscas, fragmentos voando até o jogador.
- **Base real:** o **ChemCam** (Curiosity) vaporiza rocha com laser para analisar; a poeira de Marte é magnética.
- **Regra de jogo (Satisfactory):** coleta à mão é **lenta de propósito** — serve para começar e para amostras raras;
  quem produz de verdade é a mina automática.
- **Nós de recurso infinitos** com **teor** baixo/médio/alto (D17) → o teor muda a velocidade (à mão e na máquina).
- Coletar gasta um pouco de **energia do traje** (liga à D10).
- Placeholder no MVP: a ferramenta é um bloco na mão; o afloramento é uma rocha colorida.

## 4. Achar recursos: satélite de prospecção (+ scanner de mão depois)
- **Satélite, como a varredura de setores do Surviving Mars:** mapa dividido em **setores de ~2×2 km**. No tablet
  (aba Mapa) o jogador escolhe um setor e o satélite o varre em alguns minutos ("passagem da órbita"). Ao terminar,
  os depósitos do setor aparecem no mapa do tablet e ficam **destacados no terreno**.
  - **Base real:** a sonda MRO mapeou minerais de Marte da órbita com o espectrômetro CRISM.
  - **Melhorias:** mais satélites, varredura mais rápida.
- **Início:** o setor da base já vem varrido, com 2–3 depósitos perto (dá pra coletar logo).
- **Decidido em 27/09/2026 (aba Mapa):** visual de **relevo realista** (vista de cima sombreada, cores D12) com grade
  de setores, ícones e marcos em ciano por cima; satélite varre **um setor por vez, com fila** (tempo em `Data/`);
  **destino marcável** no mapa (clique num ponto/depósito) com marcador e distância na HUD; depósitos **provisórios de
  ferro e regolito espalhados** pela área jogável (semente fixa, `Data/nodes.json`) até a sessão de recursos.
  Plano: varredura na simulação (comandos de fila/varredura por tick, setores varridos no estado salvo, com testes);
  imagem do mapa gerada pelo pipeline do terreno a partir de `cache/grade_28x25.npy` (reaproveitando `hillshade`);
  script com semente para os depósitos (fora de água e encostas íngremes); aba Mapa com zoom/arrastar, setores
  (varrido / na fila / varrendo / não varrido), jogador, base, marcos e depósitos; destaque dos depósitos varridos no terreno.
- **Scanner de mão — depois, junto com as cavernas:** pulso que mostra depósitos num raio de ~150 m (como o do
  Satisfactory), para onde o satélite não enxerga: **cavernas, gelo no subsolo, poços**. É o "radar de subsolo +
  espectrômetro" da D17 (11.3). Simples: um botão, ícones no HUD.

## 5. Ordem de implementação (Fatia 1, ver ROADMAP)
1. Ponte Simulação ↔ Unity com a **entidade do jogador e o inventário** na simulação.
2. **Tablet** (tela cheia, aba Inventário) + HUD mínima.
3. **Nós de recurso** perto da base (posições e teor em `Data/`) + **coletor a laser** (segurar para coletar).
4. **Satélite:** setores, varredura pelo tablet (aba Mapa), destaque no terreno.
5. Depois: construção por planta (gasta itens do inventário) e as máquinas.

## Em aberto
- Nome do tablet (PAD é provisório).
- Números finais (espaços, pilhas, velocidade de coleta, energia, tempo de varredura) → `Data/`, ajustar jogando.
- Tamanho exato dos setores e se o satélite tem "janelas de órbita" visíveis.
- Se amostras científicas (D17, exportação) usam o mesmo coletor ou uma ferramenta própria.
