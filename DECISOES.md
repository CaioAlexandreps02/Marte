# Jogo de Marte — Decisões

> Registro das decisões tomadas, uma por vez. Base de conhecimento em [CONHECIMENTO.md](CONHECIMENTO.md).

## D1 — O jogador administra a colônia estando no chão (24/09/2026)

- Não existe visão de cima / modo estratégico estilo Surviving Mars.
- **Surviving Mars é referência de funcionalidades**, não de câmera nem de forma de jogar: terraformação e outras mecânicas interessantes de Marte.
- A forma de jogar vem de Subnautica/Satisfactory: o jogador está no mundo, anda, constrói e opera tudo pessoalmente.

## D2 — Colônia com população abstrata (24/09/2026)

- **Jogo final: opção B.** Colonos chegam, moram em habitats e aparecem como números, necessidades (comida, O₂, conforto) e vagas de trabalho nos prédios. Poucos visíveis andando, só como ambientação.
- **Protótipo: opção A.** Só o jogador + robôs/drones.
- **Futuro, se der: opção C** (colonos NPC completos). Não é compromisso.
- Os colonos existem principalmente para sustentar uma **terraformação simples** (ver D3, a decidir).
- Nota técnica: modelar colonos como dados (contagem, necessidades, vagas), não como personagens. Assim dá pra evoluir pra C depois sem jogar fora o sistema.

## D3 — Terraformação híbrida e simples (24/09/2026)

- **Local:** cúpulas/estufas criam bolhas habitáveis desde cedo. É onde os colonos moram. Objetivo de curto prazo ("construir a cúpula e trazer os primeiros colonos").
- **Global:** 3–4 medidores do planeta (ex: pressão, temperatura, oxigênio, água). Sobem devagar. Em marcos, o mundo muda visualmente (céu, água líquida, plantas). Objetivo de longo prazo.
- **Ligação com a automação:** os medidores globais só sobem com produção em escala. A fábrica existe pra transformar Marte (o "elevador espacial" do nosso jogo).
- **Ligação com os colonos:** mais colonos → mais mão de obra → mais produção → terraformação mais rápida → colonos podem viver fora das cúpulas.
- **Loop resultante (rascunho):** explorar → coletar → automatizar → sustentar colonos → terraformar → mundo muda → novas áreas/recursos → explorar mais.

## D4 — Automação híbrida, esteiras como protagonistas (24/09/2026)

- **Esteiras e canos** dentro de cada complexo industrial (estilo Satisfactory). É o diferencial frente aos concorrentes de Marte.
- **Drones/veículos/trens** para longas distâncias entre bases, liberados com o progresso.
- **"Simples por fora"** via QoL: encaixe automático, taxa de cada máquina visível no mundo, aviso claro de gargalo.
- **Tudo é fabricado:** domos, cúpulas e o que vai dentro deles são construídos a partir de peças produzidas nas fábricas.
- **Terra x Marte:** algumas peças vêm ou podem vir da Terra, mas também podem ser fabricadas em Marte. (Ideia a explorar: importar da Terra como atalho caro/lento no início, e produção local como objetivo.)
- **Protótipo:** minerador → esteira → fundição → esteira → baú.
- ⚠️ **Precisa ser detalhado depois**: cadeias de produção, lista de peças, como funciona o suprimento da Terra.

## D5 — Single-player no lançamento, co-op como atualização futura (24/09/2026)

- Lançar single-player. Co-op entra numa atualização futura se houver demanda (é um diferencial grande).
- **A base precisa nascer pronta pra co-op.** Regras de arquitetura desde o primeiro código:
  1. **Simulação separada da apresentação**: a lógica (fábrica, colonos, terraformação) não depende de visual, câmera ou input.
  2. **Toda mudança de estado passa por comandos** ("construir X em Y", "girar esteira"). O jogador nunca altera o estado direto. No co-op, esses comandos passam a ir pela rede.
  3. **Simulação em tick fixo** (ex: 20x/segundo), não por frame.
  4. **Estado 100% serializável**: o mesmo formato serve pro save e, no futuro, pra sincronizar jogadores.
  5. **Toda entidade tem ID único**; nada de "o jogador" como singleton global.
  6. **Pensar como servidor**: single-player = um host com um único jogador.
- Isso não torna o co-op grátis, mas reduz muito o retrabalho. Pesa na escolha da engine (D6).

## D6 — Engine: Unity 6 (24/09/2026)

- **Unity 6 com URP**, versão LTS (hoje 6.3), plano Personal (grátis até US$200k/ano).
- **Por quê:** roda bem no PC de desenvolvimento (Xeon + GTX 1660), C# é texto puro (a IA lê e edita tudo), MCP maduro, maioria dos jogos do gênero feitos em Unity, alcança jogadores com PC fraco.
- **Troca aceita:** gráfico mediano em vez do máximo do Unreal. O "gráfico legal" vem da direção de arte (estilo visual, a decidir), não da força bruta da engine.
- **Stack de IA (ponto de partida):** plugin oficial `Unity-Technologies/unity-agent-plugin` + `unity` CLI; MCP `CoplayDev/unity-mcp` (telemetria desligada). **Evitar** AnkleBreaker (licença exige logo no jogo) e o Unity AI Assistant pago.
- **Regras pro agente:** nunca editar `.unity`/`.prefab`/`.meta` à mão; criar conteúdo via editor scripts; rodar testes antes de concluir tarefa.
- **Co-op futuro:** NGO ou Mirror (decidir quando chegar a hora).
- Pesquisa completa: [CONHECIMENTO.md](CONHECIMENTO.md) seção 9.
- **Pendente:** rodar CPU-Z no PC Xeon (modelo do CPU, AVX2, placa-mãe, slots, canais de RAM) → decidir upgrade de RAM.

## D7 — Câmera: 1ª pessoa a pé, 3ª pessoa nos veículos (24/09/2026)

- **A pé: 1ª pessoa** (padrão Subnautica/Satisfactory). ~~Só braços + ferramenta na tela~~ → **revisto em 27/09/2026:
  corpo inteiro em 1ª pessoa** (astronauta 3D animado, capacete invisível só pro próprio jogador, sombra completa).
  Braços ficam caídos e fora da tela; aparecem ao **correr** (mãos "bombeiam" até a borda de baixo), ao **olhar pra
  baixo** (vê peito, braços e pernas) e ao **usar coletor/tablet** (IK leva a mão à frente). O mesmo corpo serve pro
  co-op (D5) e pra sombra.
- **Veículos: 3ª pessoa** (rover, caminhões etc.).
- Possível extra futuro e barato: câmera de foto em 3ª pessoa (pose parada), pra mostrar o personagem.

## D8 — Mundo: contínuo, real + feito à mão, 5 km → 8×8 km (24/09/2026)

- **Mapa contínuo** (desvantagens e mitigação em [CONHECIMENTO.md](CONHECIMENTO.md) 10.10).
- **Real + feito à mão:** relevo real da NASA/USGS como base + formações de outras regiões coladas como stamps + detalhes à mão.
- **Tamanho:** **8×8 km desde o início**, em tiles de 1 km, origem no centro. Se ficar ruim, diminui. 10×10 fica como possibilidade, mas passa do limite recomendado sem floating origin (canto a ~7 km do centro).
- **Atualização 2 (24/09/2026, Caio): mapa de 25×25 km**, crescendo para **nordeste** a partir do 16×16 (canto sudoeste fixo, mesmas coordenadas de mapa para o que já existia). O dado de 1 m (HiRISE) só cobre ~55% do 25×25; o resto usa **CTX 20 m real** (mosaico Mars 2020 + DTMs CTX do catálogo USGS, CC0), que é mais liso — o Caio quer justamente espaço mais reto/liso nessa parte. Norte: sobe para a borda da cratera; leste: fundo plano da cratera.
- **Nível da água: −2560 m** (antes −2530) → lago ~15% do 25×25 (em −2530 seria 24%). Libera fundo de cratera plano entre a base e o lago.
- **Direção do Caio para o mapa (24/09/2026):** o mapa grande existe para dar **espaço de construção** (a base cresce aos poucos, é o foco do jogo, já que há poucas ameaças), não precisa ter "algo interessante" em cada km². **Alguns recursos ficam bem longe da base**, para o jogador ter que explorar e buscar. O carregamento tem que manter o **horizonte visível** sem parecer bugado (sem terreno surgindo do nada nem borda cortada).
- **Mundo sem fim visível (Caio, 24/09/2026):** em volta do mapa jogável há um **terreno de fundo só visual** (sem colisão), com relevo real: CTX 20 m até 8 km da borda e **MOLA 463 m (USGS, CC0)** até 50 km do centro — dá pra ver a cratera de Jezero inteira. Névoa de poeira + céu caramelo (D12) escondem o fim. **Limite:** aviso no traje "SINAL DA BASE FRACO — fora da área de operação" a partir de 1,2 km da borda e barreira invisível a 300 m da borda. Curvatura do planeta (horizonte real ~3,5 km) fica como ideia para testar depois.
- **Streaming de tiles** (carregar só os tiles perto do jogador) entra como próximo passo técnico por causa dos 625 tiles. Mapa maior que 25×25 fica possível depois (dado CTX 20 m cobre dezenas de km em volta), mas não é compromisso.
- **Atualização (24/09/2026, pedido do Caio): mapa de 16×16 km** (256 tiles de 1 km), substitui o 8×8. Motivo: com rovers, 8 km se atravessa em poucos minutos. O mosaico HiRISE de 1 m cobre ~21×21 km em volta de Jezero, então o 16×16 cabe inteiro em dado real de 1 m (mesmo centro do recorte B). Exige **floating origin** (bordas a 8 km do centro) e resolução menor nos tiles distantes.
- **Formas de relevo a incluir (Caio):** paredões verticais retos, falésias longas e vale estreito, espalhados pelo mapa, **sempre com dado real** (CC0). Falésia longa e vale: candidatos naturais na área (borda da cratera, Neretva Vallis). Paredão vertical e vale estreito: stamp **Hephaestus Fossae** (HiRISE `DTEEC_069071_2020_063847_2020_A01`, 1 m, CC0), escolhido pelo Caio entre 4 candidatos renderizados no Unity. **Altura: meio-termo, ~300 m no jogo** (paredes ~75°), em vez dos 150 m iniciais (achatariam demais com o exagero 2×) ou dos ~660 m reais×2. Obs.: as paredes do DTM têm trechos interpolados (triângulos lisos) → disfarçar com textura/ruído.
- **Mapa jogável 28×25 km (Caio, 24/09/2026):** 3 km a menos a oeste, 6 km a mais a leste (planície seca ao norte do lago). **A borda da cratera a oeste é só parcialmente jogável:** o limite passa no **meio da subida** (dá pra subir um pedaço, não chegar ao topo nem atravessar); no norte abre pouco para leste. Coordenadas de edições/limite presas a uma referência fixa (`mapa.json → referencia`).
- **Canyon (Caio, 24/09/2026):** o vale das Hephaestus Fossae foi para a **borda norte** (x 13–23 km, z ≈ 23,6 km nas coordenadas de referência), **só visual**: 10 km de leste a oeste (5,9 km reais esticados no comprimento), profundidade ~300 m no jogo, pontas afinando. O limite jogável contorna a **beirada sul** — dá pra chegar na borda e olhar, não descer. Fora do meio do mapa para não tirar espaço de construção. Mesas isoladas (Gale) ficam como ideia para depois.
- **Área da base inicial (Caio, 24/09/2026):** platô nivelado a mão em x 9,1 km / z 12,05 km do mapa 16×16 (fundo de uma bacia com dunas antigas, ~73 m acima da água futura). Raio 300 m plano + 150 m de transição, altura real −2456,5 m. Configurado em `ferramentas/terreno/edicoes.json` (reaplicado a cada geração).
- **Região:** base em **Jezero** (lago, delta, rio seco → água volta com a terraformação), recorte posicionado pra incluir a borda da cratera (serra, com exagero vertical 1,5–2,5×); **Gale** entra como stamps (morros estratificados) e o **Aeolis Mons** como montanha no horizonte (só visual). Resultado: "inspirado em Jezero e Gale", não geograficamente fiel.
- **Custo:** caminho **gratuito** — dados USGS (CC0), GDAL/QGIS, Unity Terrain Tools, MicroSplat core, Poly Haven/ambientCG, espalhamento de pedras por script do Claude. Reserva de **~US$20, uma vez**, pro módulo URP do MicroSplat se o terreno precisar de mais de 8 texturas.
- **Licenças:** só dados CC0 na área jogável; nunca o mosaico CTX da Murray Lab (NC-ND).
- **Recorte candidato B** (renders em `referencias/mapa/`, scripts no scratchpad da sessão de 24/09): centro 18,4975°N 77,3761°E; 77,305–77,447°E × 18,430–18,565°N. Relevo real ~771 m (−2586 a −1815 m). Contém borda (oeste), Neretva Vallis (entra pelo oeste), delta com escarpa, fundo do lago (leste/sudeste, ~12% do mapa).
- Nível do lago terraformado sugerido: −2530 m (jogabilidade; o lago histórico era mais alto e cobria o delta). Início do jogador sugerido: tile H2, −2521 m (vira margem do lago).
- Fonte: DTM HiRISE 1 m (USGS S3, lido só o recorte a 4 m/px) + DTM CTX 20 m no entorno.
- **Recorte B confirmado** pelo Caio (manter como está). Lago deve ser **pequeno**.
- **Áreas planas (análise do relevo real, com exagero 2×):** só ~6,5% do mapa tem trechos de 100 m com inclinação < 5°. As maiores planícies ficam no fundo do lago (203 ha a −2546 m → alagam com a água em −2530) e perto do início do jogador (89 ha a −2526 m → secas em −2530, alagam se subir 5 m). Poucas planícies no topo do delta (~4–5 ha).
- ⇒ **Nível da água fica em −2530 m** (12% do mapa); subir engole a principal área plana de construção.
- ⇒ **Solução para construir:** (1) fundações/plataformas estilo Satisfactory que nivelam o chão; (2) aplainar à mão alguns platôs médios em pontos estratégicos (topo do delta, pé da serra), já que o mapa é "real + feito à mão".
- **Construção (confirmado):** fundações/plataformas + platôs aplainados à mão. O fundo do lago pode ser usado, mas não é a área principal: tem que haver outras áreas boas de construção.
- **Aviso de alagamento (obrigatório):** o jogador precisa saber que o fundo do lago vai alagar. Formato definido: (1) **aviso ao posicionar** uma construção abaixo do nível futuro da água; (2) **alerta antes do marco** de terraformação que enche o lago, com prazo pra realocar. **Sem** linha d'água no modo construção (decisão do Caio).
- **Versão do Unity: 6.3 LTS** (ver também D6) (suporte até dez/2027). Fixar durante o desenvolvimento.
- **MicroSplat:** Core (grátis) + **"MicroSplat - URP for Unity 6.3"** (US$20, em promoção por US$10 em 24/09/2026). Compra única, licença padrão da Asset Store (1 assento por instalação). Pacote é por versão do Unity → trocar de versão pode exigir comprar outro módulo.
  - **Atualização (Caio, 11/12/2026):** sem compra por agora. Primeiro o caminho **grátis**: shader próprio `Marte/Terrain` (rocha por inclinação em projeção triplanar com faixas de camadas, areia/cascalho no plano, texturas CC0 do ambientCG repintadas na paleta D12, sem splat map). MicroSplat fica como **segunda opção** se o grátis não bastar.

## D9 — Pilares do jogo (24/09/2026)

**O jogo É:**
1. **Transforme Marte com as próprias mãos.** A terraformação é o propósito de tudo; o mundo muda visivelmente (lago de Jezero volta, rio corre, céu muda).
2. **Fábricas que você vê e entende.** Automação é o coração: esteiras, máquinas, cadeias. Simples de usar, profundo de dominar, informação sempre clara na tela.
3. **Uma colônia pra cuidar.** Tudo é construído pra gente viver. A sobrevivência pressiona a colônia, não o jogador com fome a cada 5 minutos.
4. **Um Marte real pra explorar.** Terreno real (Jezero), descobertas que valem a caminhada, progressão que abre novas áreas e recursos.

**O jogo NÃO É:**
- Sobrevivência hardcore (sem microgerenciar fome/sede do personagem).
- City builder visto de cima (D1).
- Procedural ou roguelike (D8).
- Simulação científica rigorosa (inspirado no real; jogabilidade primeiro).
- **Jogo de combate.** Sem armas nem inimigos. As ameaças são o ambiente: tempestades de poeira, radiação/tempestades solares, falhas de equipamento, meteoritos.

**Regra de uso:** toda feature nova precisa servir a pelo menos um pilar e não bater com nenhum "não é".

## D10 — Papel da sobrevivência (24/09/2026)

**Jogador (traje leve):**
- Só gerencia **oxigênio e energia do traje**, que gastam fora de ambientes pressurizados e recarregam na base, nos veículos e em postos construídos.
- **Sem fome nem sede** do personagem.
- Traje evolui com a progressão (tanques maiores → expedições mais longas). A sobrevivência limita a exploração, como no Subnautica.
- **Se o O₂ acabar:** desmaia/morre e reaparece na base, **perdendo os itens do inventário** (estilo Subnautica). Sem morte permanente.
- **Energia do traje por bateria (Caio, 11/12/2026):** gasta fora da base (mais com o laser coletando) e **não recarrega
  sozinha**: dentro da base o jogador **pendura o traje na estação do traje** e ele carrega pela rede; depois veste de
  novo. Sem traje não sai da base (a câmara de ar não despressuriza). Bateria vazia: o laser para (consequência maior
  junto com o O₂). Recarga em veículos/postos de campo: depois.

**Colonos (estilo Surviving Mars):**
- Depende da causa: algumas falhas **matam** colonos (ex: falta de O₂, água, comida), outras fazem colonos **quererem voltar pra Terra** (ex: conforto baixo, insatisfação).
- O rigor **depende da dificuldade** escolhida (quais causas matam, quão rápido, tolerâncias).

**Ameaças (ambiente, sem combate):**
- **Tempestade de poeira:** reduz energia solar e visibilidade, pode danificar o que está exposto. Previsão com alguns dias de antecedência.
- **Tempestade solar / radiação:** colonos e jogador precisam se abrigar por um tempo.
- **Falhas de equipamento:** poeira nos painéis, manutenção das máquinas; automatizável com drones mais tarde.
- **Meteoritos:** raros, danificam estruturas; tecnologia de defesa (escudos, reforço).

## D11 — Core loop (24/09/2026)

- **Minuto a minuto:** coletar → construir → conectar → ver funcionando.
- **Sessão (1–2h):** objetivo → planejar a cadeia → explorar pra achar o recurso que falta → automatizar → cumprir → liberar tecnologia nova. Ex: primeiro domo → vidro reforçado → sílica no delta → rover + mineração + esteira → painéis → domo → chegam os primeiros colonos. Tempestade prevista como pressão extra.
- **Campanha (dezenas de horas):** base pequena → colônia sustentável → fábrica em escala → terraformação → Marte muda (céu, lago de Jezero volta, plantas, colonos saem dos domos) → novas áreas/recursos → colônia maior.
- **O que puxa pra frente:** objetivos de missão (direção sem linearidade), árvore de tecnologia (pesquisa com amostras da exploração), necessidade dos colonos, curiosidade.

**Sessões de design futuras (com ideias do Claude):**
- [ ] **História** — o Caio já tem uma ideia; desenvolver juntos. Importante: falta de história é crítica ao 687 Days on Mars.
- [ ] **Pesquisa / árvore de tecnologia** — como funciona; Caio quer ideias.
- [ ] **Suprimentos da Terra** — ritmo, custo, o que vem de lá; Caio quer ideias.
- [ ] Cadeias de produção e lista de peças (pendente da D4).

## D12 — Estilo visual: semi-realista estilizado (24/09/2026)

- Caminho de **Subnautica / Planet Crafter**: formas reais, cores controladas, leitura clara.
- **Paleta em contraste:** Marte em caramelo/ocre/ferrugem; tecnologia humana em branco/cinza claro com luzes frias (ciano/azul) → bases e máquinas se destacam da paisagem (ajuda o pilar 2).
- **Iluminação faz o trabalho pesado:** névoa de poeira, pôr do sol azul (real em Marte), sombra de tempestades.
- **Terraformação como virada de cor:** céu caramelo → azul, água, verde.
- Vermelho liberado neste jogo (a regra "sem vermelho" é da Embrepoli); pode ser reservado pra alertas.
- Próximo: documento de direção de arte (art bible) com paleta e referências.
- **Referências visuais geradas:** `referencias/estilo/` (01 dia, 02 pôr do sol azul, 03 tempestade, 04 terraformação média, 05 terraformado, 06 paleta, 07 base humana). Paleta inicial:
  - Marte: #4A2A1A #653A22 #7A492D #8F5B39 #B98657 #C9A67D · céu #B4885B · horizonte #E3C49A · pôr do sol #A9C6E6 · tempestade #BF8A5C
  - Tecnologia: #F2F3F5 #D9DDE2 #A3AAB2 #5E6670 · luz ciano #8CF2FF #40D9FF · UI #2F8FD8
  - Alertas: âmbar #FFC247 #F5A000 #C77700 · vermelho #E5484D #A8262B
  - Terraformação: céu #9FB0B8 → #4F86C4 · água #3FA6A0 / #1D6A86 · musgo #465F38 #587644 #728A52

## D13 — MVP: "Do pouso à base autossustentável" (24/09/2026, reescrita 11/12/2026)

Fatia vertical de **~4 h de jogo** (fases 0–2 de [design/balanceamento.md](design/balanceamento.md)), base da futura
demo do Steam. Termina com a **base se sustentando sozinha** e o **aquecedor de metano** (1ª máquina de
terraformação, D31) como gancho. Domo e colonos ficam para depois (D26).

| Entra | Fica pra depois |
|---|---|
| Região inicial (~2×2 km), terreno real | Resto do mapa |
| Traje O₂/energia, morte e reaparecimento (revisar D10) | Evoluções do traje |
| Recursos: solo marciano, basalto, minério de ferro, água; O₂ e metano (D26, D29, D31) | Sílica, metais além do ferro, raros |
| Máquinas: Extrator, Extrator de umidade, Forno (3 receitas), Fabricador, MOXIE, Reator de metano, Montadora | Outras máquinas |
| Tubo de cápsulas (sólidos) + **canos** (água, O₂, metano — D31) + fundações | Drones, trens |
| Energia: painéis solares, baterias, postes; dia/noite; 1 tempestade de poeira | Radiação, meteoritos, estações |
| 12 tecnologias (D31), Ciência + protótipo (D28) | Árvore completa |
| 1 janela de lançamento com o foguete e pedidos (D30) | — |
| Robô multitarefa + estação de robôs; plantas de construção (D29) | Robô de carga pesada (se não couber) |
| Rover aberto (D32) e garagem (D27) | Outros veículos |
| Aquecedor de metano + 1 medidor de terraformação (sem visual) | Domo, colonos, visuais da terraformação |
| Save/load | — |
| Arte básica (modelos do Blender) | Arte final, áudio completo, história |

**Ordem de construção:** (1) andar no terreno real ✅ → (2) coletar, máquinas e tubo → (3) fundações → (4) energia e
traje → (5) cadeia até o aquecedor de metano → (6) save/load → (7) arte básica.

**Sessão de design futura adicionada:**
- [ ] **Recursos de Marte** — como funcionam na realidade (gelo, regolito, minerais, atmosfera de CO₂, percloratos etc.) e como traduzir pro jogo. Define a lista final de recursos do MVP.

> ⚠️ **Revisada em 11/12/2026 (D26):** o MVP termina antes do domo e dos colonos — base autossustentável + primeira máquina de terraformação ou primeira estrutura do domo.

## D14 — Nivelamento de terreno (24/09/2026)

Detalhes: [design/mecanica-nivelamento-terreno.md](design/mecanica-nivelamento-terreno.md).

- O relevo real sempre terá irregularidade; construir nele é resolvido em **três camadas**:
  1. **Fundações auto-niveladoras** (pernas até o chão) — **MVP**.
  2. **Terraplanagem manual** com prévia, volume visível e custo de energia; **cortar gera regolito**, aterrar consome.
  3. **Drone de terraplanagem** automatiza (pós-MVP, coerente com D10).
- **Overlay de inclinação** verde/amarelo/vermelho no posicionamento (faixas em `Data/`, proposta 5°/15° medidos no jogo).
- **Ordem:** fundações → overlay → ferramenta manual → drone.
- **Técnico (D5):** alterar terreno é comando; ajustes de altura ficam no estado da simulação (inteiros, só onde houve edição) e são reaplicados quando um tile carrega no streaming.

## D18 — Ferramentas do jogador: tablet, inventário, coleta e prospecção (26/09/2026)

Detalhes: [design/ferramentas-do-jogador.md](design/ferramentas-do-jogador.md). Referências: Subnautica, Satisfactory, Surviving Mars — meio-termo entre real e jogo.

- **Tablet no antebraço esquerdo** (PDA do Subnautica): inventário, mapa, traje, construção; depois colônia, pesquisa, registros. MVP em tela cheia (Tab); animação de olhar o braço depois.
- **Inventário por espaços com pilhas** (Satisfactory): começa pequeno (~12), cresce com módulos do traje, rover e caixas; "compactador" do traje justifica. É estado da simulação (D5).
- **Coleta à mão = laser + coletor magnético** (base real: ChemCam): segurar para fragmentar e sugar; **lenta de propósito**; nós infinitos com teor (D17); gasta energia do traje.
- **Prospecção por satélite** em setores de ~2×2 km, escolhidos no tablet (Surviving Mars; base real: CRISM/MRO); setor da base já varrido no início.
- **Scanner de mão** (pulso ~150 m, radar de subsolo) só **junto com as cavernas**.

## D19 — Fabricação de peças e base inicial (26/09/2026)

Detalhes: [design/fabricacao-e-base-inicial.md](design/fabricacao-e-base-inicial.md).

- **Traje não fabrica nada** (só coleta, D18).
- **Fabricador** (impressora 3D industrial) na base inicial: **fila que roda sozinha**, uma peça por vez, com tempo por receita e gasto de energia; muitas receitas, devagar → automação (montadora etc., D17) vale a pena. É máquina da simulação (D5).
- ~~**Base inicial montada pelos robôs**~~ (revisada pela **D29**: só o MOXIE vem pronto) antes do jogador: módulo habitat (recarga do traje), Fabricador, painéis solares + bateria, caixa de armazenamento e os **robôs com rodas estacionados** (ajudam a construir depois, D17).
- **Primeiro domo:** o jogador **escolhe onde e quando** (o domo saiu do MVP na revisão da D13, 11/12/2026).
- **Impressão em lotes (Caio, 26/09/2026):** pedido pelo tablet de qualquer lugar, **material sai do inventário na hora do pedido**; cada receita tem **máximo por impressão** (20 pedidos com máximo 10 = 2 lotes); **tempo = base + um pouco por peça**; lote pronto vai para a **bandeja** (recolher **só indo até a impressora**); **bandeja cheia → caixa da base**. Animação da impressão: feita em demo (11/12/2026, `FabricatorView`), liga na fila quando ela existir.

## D20 — PAD aprovado: visual das 4 abas (10/12/2026)

Protótipo aprovado: [design/prototipos/pad/pad.html](design/prototipos/pad/pad.html) (gerado pelo Codex, imagens na mesma pasta). Spec: [design/ui-tablet-traje-inventario.md](design/ui-tablet-traje-inventario.md). **Atualiza a D18:**
- **Aparelho no antebraço esquerdo** (PDA do Subnautica): ao olhar, a câmera aproxima e a tela enche a visão (animação de zoom já no MVP).
- **Abas:** Inventário · Traje · Mapa · Construção (teclas 1–4, Tab abre/fecha).
- **Inventário simples:** **24 espaços no começo** (era ~12), só ícone + quantidade + faixa de categoria; informação só no passar do mouse (nome, total, "usado em"); arrastar move/troca/junta, clique direito divide, arrastar para fora descarta no chão; contador e botão Ordenar.
- **Módulos de carga:** 2 encaixes no traje; cada módulo **aumenta a mesma grade em +6** (24 → 30 → 36), sem seção separada; só sai se a fileira extra estiver vazia.
- **Traje:** silhueta com 6 encaixes (capacete, tanque de O₂, bateria, carga 1, carga 2, ferramenta) + barras O₂ (minutos), energia, carga; radiação só em tempestade solar.
- **Mapa:** relevo real, limite jogável, marcos por tipo, posição do jogador, setores de 2×2 km do satélite (não varridos escuros; cavernas nunca pelo satélite).
- **Construção:** categorias + cartões com custo em itens + "Colocar planta"; fila do Fabricador (D19) ao lado.

## D21 — Bases modulares (10/12/2026)

Referência: Subnautica (encaixe modular) + projetos reais da NASA (módulos cilíndricos/infláveis em pernas ajustáveis, cobertos de regolito). Base pressurizada = morar, pesquisar, fabricar peças; **indústria fica fora** (fundações + tubos de cápsulas).
- **Encaixe por pontas** (holograma gruda nas conexões das peças existentes, dá para girar); construção por planta (D17: jogador ou robôs completam).
- **O jogador escolhe o formato** das peças de ligação (corredor reto, L, T, cruz…) — não é automático.
- **Interior montado pelo jogador** (encaixes de parede/chão: cama, armário, bancada, hidroponia, terminal) **+ opções pré-montadas** (módulos já mobiliados prontos para colocar).
- **Formato dos módulos: meio-termo** entre o cilindro industrial da NASA/ISS e o arredondado/orgânico do Subnautica.
- Peças: pés/fundação ajustável (D14), módulo, corredor(es), escotilha/câmara de ar, janela (variante de parede), domos depois (D17).
- Ar, energia e água circulam sozinhos dentro da base conectada; circuito fechado + câmara de ar = pressurizado (dentro não gasta O₂ do traje).
- Janela dá bem-estar mas protege menos da radiação; meteorito causa **vazamento** no módulo atingido (conserta-se), não destruição.
- **Soterramento por regolito acontece sozinho com o tempo** (vento trazendo poeira/areia, acúmulo nas paredes e montes encostados), visual que muda a base aos poucos e aumenta a proteção. [Base real: deposição de poeira e dunas encostando em obstáculos; no jogo, acelerado.]
- **Direção visual aprovada (v3, 10/12/2026):** **módulos redondos com formato de domo**, opacos (painéis facetados off-white, janelas hexagonais pequenas, faixa de parede, pernas ajustáveis; pequeno ~8 m e grande ~14 m); conexões = **corredores-tubo** com **hubs redondos** (L, T, X); acabamento industrial das referências do Caio (A-07): parafusos, emendas, desgaste leve, **destaques amarelo-laranja** (corrimãos, faixas), plataforma com escada na câmara de ar; ciano só em janelas/status/telas. Conceitos em `design/bases/conceitos-v3/`.
- **Corredores (10/12/2026, Caio concordou com tudo):** peças **fixas** (tubo curto ~3 m e longo ~6 m, Ø 2,5 m); desnível por **pernas ajustáveis + peça de rampa** (~10–15°), **poço vertical** com escada depois; variantes **tubo comum**, **tubo com janelas** (bem-estar × menos proteção), **câmara de ar** (plataforma + escada); **anteparas** em cada conexão que fecham sozinhas o trecho atingido por meteorito (estilo ISS); **hub simples** (L/T/X, com claraboia) agora, hub grande depois; diferenciar do **tubo de cápsulas** (fino ~0,8 m, metálico, vidro, ciano); interior com piso de grade iluminado, corrimão, cabos/canos no teto, luz nas emendas e placas de direção.
- ⚠️ **Nomenclatura (Caio, 10/12/2026):** essas peças redondas são **MÓDULOS DA BASE**, não "domos". **Domos** são outra coisa, para o futuro: estruturas **muito maiores**, estilo Surviving Mars, onde a colônia vive (a progressão regolito → gelo → vidro da D17 vale para eles). Nos arquivos já gerados, "domo"/"dome" no nome de um módulo (ex.: `domo_pequeno`, `base3_04_interior_domo`) significa módulo redondo.
- **Interior dos módulos (10/12/2026, Caio concordou com tudo):** encaixe **em fatias** (parede em setores: ~8 no pequeno, ~12 no grande; espaço central + anel interno no chão; teto para luzes/plantas); **mezanino** no módulo grande; módulo **sem tipo fixo** (vira o que se coloca) + **pré-montados** como atalho (dormitório, laboratório, estufa…); categorias: moradia, trabalho, vida, conforto, armazenamento, utilidade; **plantação dentro dos módulos** (hidroponia), outras coisas no futuro; itens usáveis: cama (pula a noite), armário (inventário em 2 colunas), estação do traje (recarga), terminal (visão da colônia), bancada (amostras/pesquisa), tela de comunicação com a Terra; efeitos leves: vagas de moradia/trabalho, bônus de bem-estar (nunca punição), indicador 🟢🟡🔴.
- **Referência aprovada do interior (Caio, 10/12/2026):** `design/bases/conceitos-v3/base3_04_interior_domo.jpg` (sala redonda, teto facetado com claraboia, janelas hexagonais, beliche, armários, mesa central, bancada de laboratório, hidroponia, terminal, escotilha para o corredor-tubo) e os cortes `base3_06_modulos_prontos.jpg`. Os móveis serão **modulares** (desenhados para o encaixe em fatias), mantendo esse clima.
- **Corredores aprovados (Caio, 10/12/2026):** estilo de `design/bases/corredores-v1/` (tubos corrugados com anéis amarelo-laranja, hubs com claraboia, câmara de ar com escada, antepara com anel listrado, interior com piso de grade iluminado e corrimãos amarelos). Pendência menor: a rampa não aparece na vista externa (só no kit).
- **Portas e vedação (Caio, 10/12/2026):** a **câmara de ar é um conjunto** (porta externa + tubo de despressurização +
  escotilha interna), não existe uma sem a outra; portas abrem como porta normal (dobradiça à direita; a escotilha
  abre para o lado do tubo). Corredores entre peças ficam **abertos**; só onde a base dá para fora existe escotilha
  (fechada, só do lado de fora). Peças da base 1,6× o modelo do Blender.
- **Produção visual (como fazer):** peças com medida exata, **não geradas por IA**; detalhes automáticos por vizinhança; ver seção de pipeline em `design/bases-modulares.md` (a fazer).

## D22 — Máquinas da fábrica (10/12/2026, em andamento)

- **Fundações estilo Satisfactory** são o lugar ideal das máquinas; se colocadas direto no chão, as **pernas auto-niveladoras** compensam o terreno (D14).
- **Transporte de sólidos:** o tubo de cápsulas tem **janelas** e os itens passam **flutuando** (levitação magnética — maglev). Proposta: os itens vão em **bandejas/plataformas magnéticas** que levitam dentro do tubo, com o próprio item visível; os níveis do tubo mudam velocidade/capacidade, todos com o mesmo visual flutuante.
- **Tubo de transporte (Caio, 10/12/2026):** **fino (~0,8 m)**, no **mesmo estilo da estrutura** (metal com painéis, parafusos, anéis amarelo-laranja) e **só com janelas de vidro** para ver os itens flutuando — **não** inteiro de vidro. Marcação de portas: **azul = entrada, laranja = saída** (vermelho fica para alerta). Fundo das cenas com os **módulos opacos** da base (sem domos de vidro).
- **Conceitos aprovados (Caio, 10/12/2026):** `design/fabrica/conceitos-v2/` (visual das máquinas e do tubo). O tubo deve ficar **mais fino (~0,8 m) na modelagem** — as imagens valem pelo estilo, não pela medida.
- **Energia:** **cabos pelas fundações** (o que está em fundações conectadas compartilha energia) **+ postes e cabos** para levar energia a áreas distantes.
- Padrões adotados até o Caio mudar: lista do MVP = Extrator, Extrator de umidade, Forno (3 receitas), Fabricador, MOXIE, Reator de metano, Montadora (atualizada 11/12/2026: a sinterizadora virou receita do Forno, D31); fundação 4×4 m e máquinas em múltiplos; abastecer à mão no começo + tubo depois; visual no estilo da base (branco/cinza gasto + destaques amarelo-laranja, ciano em telas/status); luz de estado (verde trabalhando, âmbar falta/saída cheia, vermelho sem energia); silhueta que mostra o processo; poeira baixa o rendimento aos poucos (robôs/vento limpam).

## D23 — Veículos (10/12/2026)

Caio concordou com tudo. Todos elétricos (D17), 3ª pessoa (D7).
- **Frota:** robôs auxiliares (MVP, não dirigíveis) · **rover aberto** (MVP, 2 lugares, chega no kit da Terra — D19) · **rover minerador autônomo** (referência MR-01 do Caio: finca a broca num nó distante e minera sozinho; Início) · **rover pressurizado** (base móvel: recarga de O₂, carga grande, tira o capacete; Meio) · **caminhão de carga** com rota gravada (Meio) · **trator de terraplanagem** autônomo (D14; Meio) · drones voadores e trem/maglev (Fim). Os outros veículos são fabricados.
- **Suitport** (real, NASA): o traje acopla por fora do rover pressurizado; entrar/sair rápido e sem poeira.
- **O rover pressurizado acopla numa porta/câmara de ar da base** e vira um módulo temporário (mesmo encaixe dos corredores).
- **Bateria e alcance:** recarga na base, postes de recarga e solar no teto; tempestade derruba o solar → planejar a volta.
- **Física arcade** com o toque da **baixa gravidade (0,38 g)**: pula e derrapa mais.
- **Desatolar/desvirar** (botão ou guincho) — crítica do 687 Days on Mars.
- **Módulos de veículo:** guincho, carga extra, luzes, scanner melhor, brocas do minerador.

## Notas de design — Recursos (em aberto, 24/09/2026)

> Base: [referencias/recursos-marte-pesquisa.md](referencias/recursos-marte-pesquisa.md). Sessão de recursos ainda vai fechar a lista.

- **Nomes (10/12/2026):** **Solo marciano** (regolito solto) e **Basalto** (rocha dura) são materiais **separados**. "Areia de sílica" → **Sílica**.
- **Representação visual dos itens (10/12/2026):** sólidos aparecem como o próprio objeto (pedras, lingotes, peças); **gases dentro de um cilindro**; **líquidos dentro de um tanque** (formato parecido com o cilindro, mas com janela/visor maior para ver o conteúdo). Cada item tem 2 imagens: ícone do inventário (estilo do PAD, D20) e objeto 3D em cima da bancada da base. Imagens em `design/materiais/`.

- **Gelo pode existir no jogo** mesmo não havendo gelo raso real em Jezero (licença de jogo, marcar como [JOGO]). Água também de argilas/sulfatos aquecidos e, estilo Perdido em Marte / Mars Direct, de hidrogênio trazido da Terra.
- **Recursos onipresentes:** alguns recursos aparecem no mapa todo (como o ferro no Satisfactory). Na vida real o regolito tem 15–20% de óxidos de ferro em todo lugar.
- **Nomes:** "Regolito" vai ser renomeado (a definir). "Areia de sílica" → **"Sílica"**.
- **Metais:** Caio quer entender como funcionam pra definir a parte de metais (ferro, magnésio, alumínio, níquel, cobre…).
- **Cheyava Falls** (possível sinal de vida antiga no Neretva Vallis, real): registrar como ideia de **missão futura** (ex: preservar ou minerar).
- **Terraformação:** Caio quer entender a ciência a fundo e como reproduzir no jogo da melhor forma → sessão dedicada.
- **Suprimentos da Terra:** usar o **Surviving Mars como referência** (fazer algo parecido).
- **Itens de máquina removida caem no chão e ficam lá** (estilo Minecraft/Satisfactory), não somem.
- ~~**Água em duas frentes**~~ (substituída pela **D31**: extrator de umidade + gelo das cavernas, sem hidrogênio): (1) **hidrogênio da Terra + CO₂ do ar** (Sabatier) → água + metano/combustível; (2) **gelo escondido em cavernas** (e locais especiais) como alternativa [JOGO].
- **Alumínio:** meio-termo de energia (não tão caro quanto na vida real).
- **Nome do regolito:** ~~finalistas Basalto e Solo Marciano~~ → **Solo Marciano** (decidido 27/09/2026). Basalto
  continua como outro recurso (rocha, pedreira).
- **Solo Marciano (27/09/2026)** — ⚠️ superado: hoje sai de **qualquer chão** (D26/D32), quem tem depósitos é o
  **basalto** e o concreto é de **basalto** (D29); o solo vira **tijolo marciano** no Forno (D31). Registro antigo:
  - **Tem depósitos** (ponto específico), **vários e fáceis de achar/identificar** — não sai de qualquer chão.
    (Descartado: "qualquer lugar + rendimento por terreno", achado complexo demais.) **Sempre visíveis, sem satélite:**
    cada depósito é uma **mancha** de solo mais claro e fofo, bem diferente do chão em volta, e já aparece no mapa do
    tablet. O satélite fica para os minérios escondidos (ferro etc.). Quantidade: a definir jogando.
  - **Matéria-prima:** coleta à mão (coletor) ou por um **extrator** no depósito (estilo extrator de concreto do
    Surviving Mars), que abre uma **cavidade rasa** que cresce até um limite (visual; o relevo e a colisão não mudam;
    fica salva). Sem destroços de fora: tudo vira material.
  - **Processamento:** Solo Marciano → **forno** → **Concreto**, sem misturar mais nada. Receita provisória
    `make_concrete` em `Data/recipes.json`.
  - **Não** gera água nem ferro (ideias de água do solo / separador magnético descartadas por simplicidade).
- **Recursos e receitas — base v0 (27/09/2026, aprovada para começar):** ferro (satélite) + Solo Marciano (manchas);
  Extrator (30/60/120 por min pelo teor), Forno com receita escolhida (lingote 30/min, concreto 15/min), tubo 60/min,
  Fabricador (placa, viga), kit eletrônico vindo da Terra, custos das construções, forno + estoque na base inicial.
  Detalhes: [design/recursos-e-receitas-v0.md](design/recursos-e-receitas-v0.md).
- **Terraformação: parecida com o Surviving Mars** (parâmetros globais alimentados por construções e projetos especiais). Detalhar na sessão de terraformação.
- **Usos dos metais (direção):** magnésio → drones e algumas peças de veículos, redutor pra fazer **silício** (com sílica) e **titânio**, e fertilizante (agricultura). Estrutura do domo: **aço** e/ou **alumínio** (definir).
- **Aço = ferro + carbono**; carbono vem do CO₂ do ar ou dos carbonatos do delta (ambos reais em Jezero).
- **Magnésio em mais de um lugar:** olivina no fundo da cratera **e** serpentina na borda (ambos reais). Nós submersos após a terraformação podem ser minerados com tecnologia de extração subaquática (a definir).

## D24 — Barra de ferramentas do traje + projetor de construção (27/09/2026; era a D20 do PC Xeon, renumerada na junção de 10/12)

- **Mistura do Subnautica com o Satisfactory:** uma **barra de ferramentas do traje** no canto inferior direito (poucos
  slots, teclas 1/2/3… ou roda do mouse; ferramenta ativa destacada com o nome; o astronauta segura a ferramenta ativa).
  Não é uma barra de itens: **máquinas não são itens**, são pagas com materiais ao construir (D17/D19).
- **Slots:** (1) **Coletor** (laser, D18) · (2) **Projetor de construção** — a "arma de construção" do Satisfactory
  com a ficção do jogo: catálogo rápido com custo, **holograma** no chão (verde/vermelho), R gira, clique constrói e o
  material sai do inventário, lembra a última máquina · (3) **Desmontar** (material volta) · depois **Scanner**
  (cavernas) e **Terraplanagem** (D14).
- **Futuro:** planta colocada sem material fica no chão para os **robôs** completarem (D17).

## D15 — Marcos, área jogável e canyon (25/09/2026)

Base: [design/proposta-marcos-e-cavernas.md](design/proposta-marcos-e-cavernas.md) e `referencias/terreno/12_proposta_marcos.png`.

- Problema: o mapa parecia vazio por **falta de marcos**, não por tamanho.
- **Área jogável: Variante A "Delta + Leste"** (~337 km², ~7× Satisfactory; lago ~15%; inclui Cheyava Falls e a cratera-atol).
- **Canyon** sai da borda norte e passa a **cruzar a planície leste na diagonal**, de (19,0; 19,6) a (23,4; 15,0) km, seguido de uma **cadeia de poços de colapso** até (24,9; 13,2) com cavernas de gelo.
- **26 marcos** da proposta aceitos como base, e o Caio quer **mais**: mais cavernas e mais mesas.
- **Subir a montanha:** um trecho da borda da cratera (a parte menos íngreme) passa a ser jogável, com um **mirante** no alto pra ver o mapa (a definir: rota e extensão).
- Pendente de implementação: `mapa.json` (novo polígono), `edicoes.json` (canyon novo; tipos novos `pocos` e `mesas`), cavernas como malhas + Terrain Holes (ver proposta).

## D16 — Base no centro: B2 "Terraço do Lago" (25/09/2026)

Detalhes: seção 8 de [design/proposta-marcos-e-cavernas.md](design/proposta-marcos-e-cavernas.md); imagens `referencias/terreno/17–19`.

- **Base** em (14,40; 13,55) km, a 1,3 km do centro da Variante A, sempre seca (chão final ≥ 64 m reais acima da água).
- **Zona aplainada de ~4,1 km²** (+400 m de transição), inclinação ~0,9° no jogo, 12% da ondulação original → depois **campo de rochas**: pad de pouso (raio 250 m, só cascalho), pedras normais na zona, pedras densas na transição e no pé da mesa.
- **Mesa do Terraço** (real, 13,05; 13,17) **reforçada em +45 m** (forma da Kodiak) → ~+160 m sobre a base no jogo.
- **Início do jogador** no pad da base (14,25; 13,50). **Caverna-tutorial nova:** Abrigo do Terraço, face sul da mesa (12,90; 12,80). Grupo do sul (Kodiak, Perseverance, Séítah) vira a primeira expedição de rover.
- **Novo tipo de edição `nivelamentos`** no pipeline do terreno (plano inclinado ajustado à área + ondulação residual + transição suave).
- **Base antiga (9,1; 12,05)** vira **local de pouso de uma missão anterior**: algo pra encontrar no futuro (foguete, peças, destroços). Diferente do pouso do Perseverance (sítio real, ao sul).
- **Atualização (Caio, 26/09/2026) — mesas mais altas e com cara de mesa:** as mesas pareciam baixas no jogo. **Todas** (as 5 criadas e as 6 reais: Kodiak, Santa Cruz, Proa, Âncora, Grande Mesa do Leste, Mesa-ilha) ficam com **~2× o relevo** e forma de **mesa: paredão íngreme + topo plano + talude curto** (`edicoes.json → mesas`: `multiplicar_relevo`, `paredao`; as reais usam a própria forma, `forma_propria`). Mesa do Terraço passa de ~+160 para ~+420 m sobre a base no jogo. A **Grande Mesa do Leste** vira ~880 m (quase montanha) — primeira candidata a ajuste.
- **Marcadores de marcos (Caio, 26/09/2026):** os postes e nomes na tela são **só provisórios**, para se localizar no mapa enquanto as estruturas não existem. O jogo final **não terá marcador** nos lugares: cada marco vira a estrutura em si (caverna, destroço, estação etc.).

## D17 — Escopo de funcionalidades validado (25/09/2026)

Detalhes item a item: [design/validacao-funcionalidades.md](design/validacao-funcionalidades.md) (base viva, pode ser atualizada).
Critérios usados: Surviving Mars (espinha da colônia) × Satisfactory (fábrica leve) × **vida real** (NASA/ciência) × pilares.

**Principais escolhas:**
- **Exportação realista:** amostras científicas, dados, deutério, combustível em órbita + metais raros (grupo da platina de meteoritos) e/ou um mineral exclusivo de Marte [JOGO]. Metas da missão: em aberto (fora do MVP). Dificuldade: pós-MVP.
- **Terra:** janelas de lançamento (ondas); foguete precisa de metano local pra voltar; dependência da Terra diminui com tecnologias de produção local.
- **Colônia LEVE, sem microgestão:** saúde/bem-estar e especialidades existem mas pesam pouco; traços bem simples; nascimentos no meio do jogo. **Morte/volta pra Terra: mais sutil ou nem ter → revisar D10.**
- **Domos:** módulos cobertos de regolito → domos de gelo translúcidos (Mars Ice Home) → domos de vidro.
- **Robôs** que pousaram antes ajudam a construir: **sistema de planta no chão** (holograma completado pelo jogador ou pelos robôs). Ajudantes iniciais com rodas; drones voadores avançados; rover aberto → pressurizado; caminhão com rota; terraplanagem autônoma; trem no futuro.
- **Fábrica leve** com poucas máquinas de processos reais (forno de redução, MOXIE, Sabatier, sinterizadora, montadora); teor de minério; sala de controle física; receitas alternativas = processos reais.
- **Transporte = tubo selado de cápsulas** (3 níveis, cápsula com janela) da mina até a fábrica. Sem trilho de caçambas. Teleféricos (carga e pessoas) em aberto.
- **Ciclo do hidrogênio** (H₂ + CO₂ → água + metano → eletrólise), gelo depois; metano pra foguetes e geradores de reserva; **rovers elétricos**; reciclagem de água; vento/redemoinhos limpam painéis.
- **Pesquisa:** local (amostras no laboratório) + da Terra (pacotes de tecnologia nos foguetes); descobertas escondidas nos marcos.
- **Desastres:** tempestade = crise de energia/visibilidade (global rara); **estações do ano**; meteoritos ocasionais quebram coisas e trazem itens valiosos; tempestade solar → abrigo; sem terremotos.
- **Terraformação** com 4 medidores ligados e marcos reais (lago, **Limite de Armstrong** = traje leve + máscara, céu azul, ar respirável); prédios de aerogel → gases de flúor/carbonatos → nanopartículas, escudo magnético, espelhos orbitais, cometas.
- **Cavernas só para explorar e coletar** (sem construir dentro). Scanner = radar de subsolo + espectrômetro; sem jetpack. História: decidir depois.

**Sessões de design novas:** sistema de construção por planta; colônia leve (indicador por domo); revisão da D10.

## D25 — Texturas: o que fica no Blender e o que fica no Unity (11/12/2026)

- **Blender (por script, depende da forma de cada peça):** mapeamento UV de todas as peças do kit e o *bake* das
  informações da geometria em imagens por peça — **oclusão** (sombra nas frestas), **bordas/quinas** (onde a tinta
  gasta) e **cavidades** (onde a poeira entra); detalhes finos como relevo falso (normal map) quando valer.
- **Unity (a "pele" e tudo que muda no jogo):** **poucos materiais compartilhados e repetíveis** (metal pintado, metal
  cru, borracha, vidro…) usados por todas as peças, para base, fábrica e veículos terem o mesmo acabamento; **um
  shader** que usa as máscaras do Blender para gastar a tinta e acumular sujeira; e o **dinâmico**: poeira acumulando
  com o tempo, **soterramento pelo vento** (D21), limpeza (robôs, vento, câmara de ar), janelas e luzes de estado.
- **Por quê:** material procedural do Blender não passa no FBX (só a cor básica); textura pintada única por peça pesa
  na memória, é difícil manter igual entre dezenas de peças e congela a poeira.

## D26 — Balanceamento: depósitos e coleta (11/12/2026)

- **Depósitos mistos (opção C):** depósitos grandes são **infinitos** (o teor define a velocidade, como no
  Satisfactory); os **raros são finitos** — meteoritos de ferro-níquel, amostras dos marcos, rochas soltas de coleta à
  mão — e alguns reaparecem por evento.
- **Solo marciano se coleta em qualquer lugar** (é o chão). **Basalto tem depósitos próprios**, comuns, como o
  calcário/concreto do Satisfactory.
- **Método:** balancear pelo **tempo** (metas de duração por fase → velocidades de coleta → custos). Detalhes e
  números em [design/balanceamento.md](design/balanceamento.md).

- **Ritmo do jogo (11/12/2026):** campanha de **~60 h** (ajustável). **Janela de lançamento a cada 1 h** de jogo.
  Domo, colonos e terraformação são **megaprojetos longos** (domo em etapas, colonos só na janela). A
  **terraformação começa sem colonos**, mas chega um ponto em que **precisa de pessoas para continuar** (motivo a
  decidir). Fases e metas em [design/balanceamento.md](design/balanceamento.md).
- **⚠️ Revisão da D13 (MVP, 11/12/2026):** o MVP **não chega ao domo nem aos colonos**. Termina com a **base se
  sustentando sozinha + a primeira máquina de terraformação ou a primeira estrutura do domo** como gancho.
- **Começo do jogo (11/12/2026, Caio):** a **caixa do pouso traz só alguns materiais** (provisório: 40 minério de
  ferro, 20 hidrogênio, 10 sementes), nada de peças prontas nem kits. *(Atualizado: água no lugar do hidrogênio — D31 —
  e 3 kits eletrônicos como material — D29; ver `Data/start.json`.)* O **MOXIE já vem instalado** e é ele que dá o
  **oxigênio da base**. Extrator, Forno e Sinterizadora não pedem kit eletrônico (fases 0–1 sem depender da Terra);
  os kits chegam pelas janelas de lançamento. Custos ×6 comuns, ×4 miúdos, ×12 marcos (`Data/buildings.json`).
- **Regra (Caio, 11/12/2026): nunca há construção pronta dentro de caixas** (carga do pouso, foguetes, achados). O
  que uma caixa pode trazer são **os materiais necessários para construir** aquela construção.
- **Depósitos perto da base (11/12/2026):** um de **ferro** (~280 m) e um de **basalto** (~260 m) feitos à mão. O
  basalto aparece **sem satélite**, como o solo marciano.

## D27 — Garagem de veículos (11/12/2026, revisa a D23)

- **Sai o acoplamento direto** do rover pressurizado na base (D23). No lugar, um **módulo de garagem** ligado à base:
  cabem **2 veículos pequenos ou 1 grande**.
- **Entrar e sair é uma animação travada** (estilo Subnautica): o jogador chega perto da porta e confirma; o veículo
  entra/estaciona sozinho, a porta fecha. O jogador **não estaciona** na mão.
- Proposta (a confirmar com o conceito): a garagem é uma **câmara de ar de veículos** — fecha, limpa a poeira (jatos,
  como a câmara de ar), pressuriza; lá dentro o veículo **recarrega** e o jogador sai direto na base.
- Modelo do rover pressurizado: tirar o colar de acoplamento (backlog de modelagem).

## D28 — Pesquisa e árvore de tecnologia (11/12/2026, sessão em andamento)

- **Como se paga (opção C):** cada tecnologia custa **Ciência** (das amostras analisadas na bancada de laboratório)
  **+ um protótipo** (alguns materiais da fábrica). Liga exploração (amostras), fábrica (protótipo) e Terra (pacotes
  nas janelas de lançamento, D17).
- Mantém da D17: pesquisa local com amostras, **pacotes de tecnologia da Terra** nos foguetes (janela a cada 1 h) e
  **descobertas escondidas nos marcos**. As construções hoje `locked` passam a sair da árvore.
- **Uma moeda só (11/12/2026):** **Ciência**. Tecnologias locais = Ciência + protótipo; tecnologias da Terra =
  Ciência + esperar a próxima janela. O **envio para a Terra** deve ter algo especial (em discussão).
- **Envio para a Terra (11/12/2026, as três juntas):** (1) **pedidos da Terra** a cada janela — 2–3 instituições
  fictícias (agência → Ciência; universidade → tecnologias exclusivas; empresa → carga extra no próximo foguete);
  (2) **carregar o foguete de volta** no pad (tubo, rover ou à mão); ele precisa de **metano marciano** para voltar e
  **o combustível tem um limite** (tanque máximo do foguete), então a carga de volta também tem teto; contagem
  regressiva até a janela fechar; (3) **o lançamento** visto da base a cada janela; descobertas importantes enviadas
  trazem uma resposta da Terra que avança a história.

## D29 — Robôs, plantas de construção e estação de robôs (11/12/2026)

- **Início (revisa D19/D26):** Extrator, Forno e Fabricador vêm **liberados, mas não instalados** — o jogador coleta e
  monta. Só o **MOXIE** já vem instalado. Para não travar: Forno = minério de ferro + basalto + solo; Fabricador =
  lingote + basalto + 3 kits eletrônicos (os kits vêm na caixa do pouso, como material). Cadeia: coletar → Forno →
  lingotes → Fabricador → placas/vigas → Extrator.
- **Construir:** com os itens no inventário, constrói **na hora**. Sem os itens, fica uma **planta** fixa. Os itens
  chegam à planta pelos robôs **ou pelo jogador** (entrega manual), mas **só um robô monta**: a construção vai
  aparecendo aos poucos. Construções grandes (domo etc.) são sempre planta montada por robôs.
- **Robôs:** **um robô multitarefa** (construção, limpeza e reparo, revezando as tarefas) + **um robô de carga
  pesada** só para os componentes grandes (que não cabem no inventário nem no tubo). Os modelos atuais (braço e
  limpeza) serão **redesenhados**.
- **Estação de robôs:** aparelho **pequeno**, instalado **dentro da base** ou **numa parede** — uma fundação de parede
  que ainda vamos criar. Recarrega os robôs e define o raio de trabalho; mais estações = mais área.
- **Atualização (11/12/2026, Caio):** **o jogador monta tudo — só o MOXIE vem pronto** (start.json só com o MOXIE).
- **Solo marciano fora de uso por enquanto:** o **basalto é o "concreto"** — o Forno faz concreto de basalto, e os
  custos que pediam solo passaram a pedir basalto. Os nós de solo do mapa viraram nós de basalto (o item continua
  no catálogo, sem uso).
- **Depósitos estilo Satisfactory:** uma **mancha grande no chão** com **uma parte pequena saliente** em cima. A parte
  de cima dá uma quantidade de coleta à mão; ao acabar, **ela quebra** e fica **só a mancha do chão**, onde se coloca
  o extrator (infinita, D26). Falta: implementar na simulação (estoque da parte de cima por nó) e modelar.
- **Confirmado (11/12/2026):** as construções pedem **concreto (feito de basalto)** e as estruturas também pedem
  **basalto**. **Só a parte saliente do depósito é coletável à mão**; a mancha do chão é **só para o extrator**.
- **Garagem aprovada** (conceito `design/veiculos/garagem-v1/`) → em modelagem.

## D30 — Foguete e cápsula de suprimentos (11/12/2026, em desenho)

- O **foguete** pousa no pad nas janelas (D17/D28) e tem **dois engates de tubo de transporte**: um de **entrada**
  (carga que vai para a Terra) e um de **saída** (suprimentos que chegam).
- **Cápsula de suprimentos:** depois de esvaziada, o jogador **desmonta** a cápsula e recebe um pouco de metal e
  peças (ex.: lingotes + placas). Números a definir no balanceamento.
- **Fechado (11/12/2026):** (1) o **foguete traz tudo** — o jogador escolhe a carga numa tela de pedido, como no
  Surviving Mars (materiais, kits, pacotes de tecnologia, colonos); a **cápsula de suprimentos** traz **só alguns
  materiais**. (2) Desmontar a cápsula vazia dá **10 lingotes de ferro + 4 placas de ferro + 2 polímeros**.
  (3) O jogador pode **construir outros pads de pouso**; cada pad tem um **controle** onde se **vincula um foguete**,
  e aquele foguete passa a pousar ali.
- **Computador de comando (11/12/2026):** um **móvel construível** da base (catálogo de móveis). **Só por ele** o
  jogador controla a Terra e os foguetes: pedidos (tela estilo Surviving Mars), pouso (vincular foguete ↔ pad),
  envios e pedidos das instituições. O PAD não faz isso. Entra na fila de modelagem.
- **Foguete:** a cápsula v1 está aprovada; o foguete vai ser redesenhado tomando o **Starship** como referência de
  forma (alto, cilíndrico, aço inox), com desenho próprio (sem logos/marcas).
- **Usos do metano (11/12/2026):** combustível do foguete; **plástico** (metano → etileno → polímeros, fim da
  dependência da Terra para polímeros); **pirólise** (carbono para o aço/fibra + hidrogênio de volta ao ciclo);
  **aquecer o planeta** (prédio de terraformação inicial); **energia de reserva** (gerador metano + O₂);
  **receita alternativa de ferro** (redução com metano). **Sem comida de metano** (Caio não quis).

## D31 — Ar, água e metano simplificados (11/12/2026, revisa o ciclo do hidrogênio da D17)

- O jogador lida só com **água, oxigênio e metano**. O **ar (CO₂) é automático** (as máquinas puxam). **O hidrogênio
  some como item**; sai o coletor atmosférico e a eletrólise separada; a caixa do pouso traz **água** no lugar do
  hidrogênio.
- **Água:** **extrator de umidade** (qualquer chão, ritmo moderado — o começo nunca trava) e **gelo das cavernas**
  (o mesmo extrator num depósito de gelo, muito mais rápido — a escala grande).
- **Oxigênio:** MOXIE (ar → oxigênio). **Metano:** **Reator de metano** (água + ar + energia → metano + oxigênio; é a
  soma real eletrólise + Sabatier) e **bolsões de metano escondidos** (descoberta rara, finitos, sem gastar água).
- **Ar da base:** o módulo tem suporte de vida embutido (filtra CO₂ e recicla quase toda a água e o ar); a base só
  precisa de **reposição por cano** (oxigênio e água). Falta de oxigênio = ar piorando aos poucos com alerta, não morte
  instantânea. Pós-MVP: **separador de ar** (nitrogênio/argônio) como melhoria.
- **Árvore de tecnologia (11/12/2026):** lista das 12 tecnologias do MVP **aprovada** (energia solar, robótica
  básica, sinterização, montagem automática, química do metano, radar de subsolo, veículos, garagem + rover
  pressurizado, carga pesada, plásticos, habitat de basalto, primeiro passo da terraformação). **Gancho do fim do MVP:
  o aquecedor de metano** (primeira máquina de terraformação).
- **Sinterizadora removida (11/12/2026):** a função vai para o **Forno**, que passa a ter receitas: basalto → concreto
  (já existe) e solo marciano → (a definir: proposta "bloco sinterizado" para paredes, pad e proteção contra radiação).
  A tecnologia "Sinterização" passa a liberar essa receita no Forno.
- **Forno com 3 receitas (11/12/2026):** minério → lingote; basalto → concreto; **solo marciano → tijolo marciano** (sinterizado)
  . Tijolo = paredes/revestimento, pad de pouso, proteção contra radiação.

## D32 — Dirigir veículos (11/12/2026)

- **Câmera em 3ª pessoa**, com **V** para a 1ª pessoa dentro da cabine. Física arcade com o toque da baixa gravidade
  (pula mais, cai devagar, derrapa um pouco), suspensão por roda, botão de desvirar. Entrar/sair com animação travada.
  Bateria (gasta andando; recarrega no poste, na garagem, devagar no painel do teto). Poeira, faróis, marcas de pneu.
- **Começa pelo rover aberto**; o pressurizado (suitport) e o minerador automático reaproveitam o mesmo controle.
- **Rover minerador:** minera longe da base sem infraestrutura — vai sozinho ao depósito marcado, perfura a mancha,
  enche a caçamba e volta para descarregar; limitado por bateria e caçamba; quebra meteoritos.
- **Rover pressurizado vai ser redesenhado:** parecia caminhão. Novo: **dois vidros grandes na frente**, **arredondado,
  comprido**, mas **menor** que um caminhão. **Estilo de referência: `design/veiculos/conceitos-v1/vei_06_tempestade.jpg`** (casco facetado, para-brisa grande dividido em dois, janelas octogonais, suspensão laranja), mas **menor (~6,5 m) e com menos lugares** (2 bancos + área pequena atrás).
- **Solo marciano em qualquer chão (11/12/2026, confirma D26):** a coleta à mão em chão sem depósito dá solo marciano
  (teor baixo). Item novo do Forno: **Tijolo marciano** (`martian_brick`).
- **Tijolo marciano aprovado (11/12/2026)** (ícone + 3D em `design/materiais/`).
- **Foguete v3 pedido:** mais **gordinho** (menos afinado), **cores da cápsula** (bege/branco com cintas laranja) e
  **3 engates**: entrada (azul), saída (laranja) e **combustível** (terceiro engate, para o metano).
- **Depósitos v3 reprovados:** pareciam só uma mancha no chão. Próxima versão: base de **rocha** do próprio mineral.

## D33 — Primeiro robô e receita do robô (11/12/2026)

- **O primeiro robô multitarefa chega na cápsula de entrega do pouso**, junto com os materiais vindos da Terra
  (`Data/start.json`). Não fere a regra da D26 ("caixa nunca traz construção pronta"): o robô é uma **unidade**
  (como um veículo), não uma construção. É ele que monta as primeiras plantas (D29).
- **Receita do robô multitarefa (proposta, a confirmar no balanceamento):** 36 placas de ferro + 8 vigas de ferro +
  2 kits eletrônicos, montado pelo PAD como os veículos. Os kits vêm da Terra, então os robôs seguintes dependem das
  janelas de lançamento (ritmo de expansão controlado). O robô de carga pesada fica para depois da sessão de energia.

## D34 — Energia: dia/noite, falta de energia e MOXIE inicial (11/12/2026)

Detalhes e números provisórios: [design/energia.md](design/energia.md).
- **1 sol de jogo = 30 min reais:** ~20 min de luz + ~10 min de noite. O sol vem do tempo da simulação.
- **Falta de energia = prioridade + divisão proporcional:** a rede atende **Vida** (módulos, câmaras de ar, MOXIE),
  depois **Recarga** (traje, robôs, veículos), depois **Produção**. O grupo que não coube inteiro anda mais devagar na
  mesma proporção (70% da energia → 70% da velocidade). Nada desliga de vez; luz âmbar = parcial, vermelha = zero.
- **MOXIE inicial com RTG embutido** (como o Perseverance real): só dá conta dele, então o O₂ da base nunca para,
  mesmo antes do primeiro painel.
- **Dois painéis solares (Caio, 11/12/2026):** o **fixo** (inclinado, barato, desde o começo) e o **rastreador**
  (gira seguindo o Sol, rende ~35% a mais no dia). O rastreador custa **só um pouco mais** — o bastante para o fixo
  continuar valendo no começo e no meio do jogo — e é liberado pela tecnologia **Energia solar** (D31).
- **Máquina parada gasta, mas bem menos (Caio, 11/12/2026):** sem entrada ou com a saída cheia, a máquina gasta
  ~10% do consumo (`idlePercent`). Parada por falta de energia continua pedindo tudo.
- **Robôs têm bateria (Caio, 11/12/2026)** e se recarregam sozinhos no **poste de recarga dos veículos** (ou na
  garagem): com a carga baixa (~20%) vão até o poste mais perto, recarregam e voltam ao posto. Sem energia no poste,
  ficam esperando lá.

## D35 — Logística: tubos e canos simples (11/12/2026)

- **Sólidos:** tubo de cápsulas magnético (D22) ligado nas portas das máquinas. **Toda máquina tem pelo menos uma
  entrada (azul) e uma saída (laranja).**
- **Líquidos e gases (água, O₂, metano):** **canos**, com a mesma lógica dos tubos (saída → entrada), mas **sem a
  complexidade do Satisfactory**. Padrão adotado até o Caio mudar:
  - **Sem pressão, bomba, altura nem vazamento** — o cano só tem uma vazão máxima.
  - **Um fluido por rede de cano**: o primeiro que entra define; a cor do cano mostra qual é. Misturar não deixa ligar.
  - **Tanque** opcional como reserva no meio do caminho.
  - A **base puxa sozinha** o O₂ e a água de que precisa quando um cano chega nela (D31).
- **Aprovados (11/12/2026):** depósitos v4 (laje de rocha do mineral + aglomerado coletável; fenda para o extrator),
  rover pressurizado v2 (`design/veiculos/rover-pressurizado-v2/`). Foguete v3 aprovado no corpo/cores/3 engates, mas
  **ponta mais pontuda** (v4 pedido).

## D36 — Máquinas funcionando (11/12/2026)

- **Esqueleto comum:** estoque de **entrada** (tubo pela porta azul ou à mão) → **receita** (gasta a entrada, leva
  um tempo) → estoque de **saída** (tubo pela porta laranja ou à mão). Velocidade = fração de energia (D34). Saída
  cheia ou entrada vazia = a máquina **para e espera** (nada se perde); no tubo os itens fazem fila.
- **Receita: o jogador escolhe** (uma por vez, no painel da máquina).
- **À mão:** pode pôr e tirar itens dos estoques da máquina a qualquer momento.
- **Extrator:** um por depósito, sobre a laje; ritmo pelo **teor** + **melhorias** (Mk2/Mk3, pós-MVP).
- **Conector de tubo:** simples (divide por igual / junta). **Filtro por item = melhoria futura.**
- **Desmontar com itens dentro:** os itens **caem no chão** (pilhas no mundo).
- **Interação:** olhar + **E** abre o painel da máquina (receita, estoques, progresso, ritmo, estado). Sem abrir:
  luz de estado (verde/âmbar/vermelha) e o holograma de ritmo em cima (D4).

- **Vitrine de fábrica (11/12/2026, TEMPORÁRIA, só para teste):** uma área de fábrica pronta perto da base
  (`Data/demo.json`, gerado por `ferramentas/vitrine/gerar_vitrine.py`; teste `DemoTests`) para ver máquinas, tubos e
  energia funcionando sem montar tudo à mão. **Contraria a D29 de propósito** (no jogo só o MOXIE vem pronto) — não é o
  começo do jogo. Desligar: `"enabled": false` em `Data/demo.json`; apagar o arquivo quando não servir mais.

## D37 — Fabricador, Montadora e melhorias das máquinas (11/12/2026)
- **Papéis (11/12/2026, Caio):** **Fabricador = impressora 3D pequena dentro da base**, a "bancada de trabalho" do
  jogador (usado pelo PAD, com fila; faz construções e equipamentos). **Montadora = máquina automática da fábrica**
  (entra por tubo, sai por tubo; peças em série).
- **Melhoria Mk2/Mk3 = kit de melhoria aplicado no lugar** (olhar + E na máquina): sobe de nível sem desmontar e sem
  perder os tubos.
- **Extrator pode ser posto com o aglomerado ainda inteiro:** ao colocar, o aglomerado se desfaz e as pedras dele caem
  no chão para pegar.
- **Acelerar máquina (overclock):** fora do MVP; pode entrar no futuro.

## D38 — Foguetes da Terra a cada 2 sóis e estação em órbita (11/12/2026)
- **Liberdade de jogo (Caio):** os foguetes continuam **vindo da Terra a cada ~2 sóis** (1 h de jogo, D17/D28/D30).
  O jogo **não simula** a viagem de meses nem a janela real de 26 meses — é uma abstração aceita para manter o ritmo.
- **Sem frotas periódicas** (a proposta de frota estacionada em órbita foi descartada).
- **Estação em órbita (ideia aberta):** uma **base espacial** em órbita de Marte, com **utilidade própria a definir**
  (sessão futura; não entra no MVP). Ideias levantadas: entreposto/armazém de carga, mira de satélites e
  mapeamento (casa com os depósitos por satélite da D29), retransmissão com a Terra, estaleiro para megaprojetos
  (terraformação, espelhos orbitais), destino de colonos antes de descer.
- **Animações das máquinas (11/12/2026, aprovado):** leves — só peças girando/deslizando + luz pulsando + poucas
  partículas pontuais; animam **só trabalhando**, a ≤ ~60 m e visíveis; ritmo = fração de energia. Extrator: broca gira
  e "soca" (poeira); Forno: janela pulsa (calor/fumaça na chaminé às vezes); Montadora: braços atrás do vidro
  (faísca); MOXIE: ventoinha + luz respirando; Reator de metano: serpentina brilha, ponteiro oscila, sopro de vapor;
  Extrator de umidade: brocas giram, nível de água no visor, vapor; Impressora 3D: peça crescendo + cabeçote;
  caixa: luz pisca ao receber. Luz de estado em todas; som em loop depois. Fazer **depois** das máquinas funcionando.

## D39 — Materiais produzidos (11/12/2026)
- **Aprovada (Caio) a lista de [design/materiais-produzidos.md](design/materiais-produzidos.md)**: ~30 produtos em
  4 níveis (MVP, início, meio, fim); todo coletável tem uso; a dependência da Terra cai aos poucos (polímeros no MVP
  → catalisador no meio → kit eletrônico no fim; combustível nuclear sempre da Terra).
- **Plástico no MVP:** 2ª receita do **Reator de metano** (metano → plástico), liberada pela tecnologia Plásticos.
- **Aço:** lingote de ferro + **carbonato** no Forno; **atalho**: ferro-níquel fundido direto vira aço.
- **3 máquinas novas depois do MVP:** **Reator químico**, **Separador** (areia pesada → ilmenita + cromita) e
  **Refinaria elétrica** (magnésio e alumínio) + **Forno Mk2** (silício, titânio, inox).
- **Alumínio no meio do jogo** (com cabo, motor e célula solar); antes disso cabos e painéis seguem de ferro/Terra.
- Fora: hidrogênio, CO, amônia, Marscrete, deutério; comida e solo cultivável ficam para a sessão da colônia.
  Quantidades e tempos: balanceamento.
- **Robô único (11/12/2026, Caio — revisa a D29):** **um robô só**, unificado, que faz tudo (construir, entregar
  itens da planta, limpar, reparar e carregar peças). Corpo **vertical, meio humanoide** (tronco + braços, cabeça de
  sensores; não 100% humanoide), **esteiras no lugar dos pés**. Sai o robô de carga pesada separado. Os modelos
  `robo_multitarefa`/`robo_carga` da proposta ficam descartados; conceito novo pedido ao Codex.
- **Foguete v4 aprovado provisoriamente** (Caio quer mudar no futuro). **Fluidos aprovados** (`design/fabrica/fluidos-v1/`):
  canos nas 3 cores, extrator de umidade, tanques com visor.
- **Robô único aprovado (11/12/2026):** conceito `design/veiculos/robo-unico-v1/` (tronco + 2 braços com garra/solda/
  escova, cabeça de sensores, esteiras, estação de recarga de parede). Vai para a modelagem.
- **Extrator de umidade:** o conceito/modelo atual (3 brocas sob pórtico) "parece outra coisa" para o Caio. Mantém a
  modelagem em curso; pedido um conceito **diferente** ao Codex — modelar as duas e decidir depois.

## D39 — Garagem: bancada de mecânico e porta-malas dos veículos (11/12/2026)

- **Garagem recarrega** os veículos parados nas vagas (feito na simulação).
- **Bancada de mecânico** dentro da garagem: o jogador acessa e vê a **tela de vida dos veículos**; pode **consertar**,
  e o conserto **exige itens — quanto mais danificado, mais itens**.
- **Porta-malas:** todo veículo tem **inventário interno**, do tamanho do veículo (pequeno = poucos espaços, grande =
  muitos).
- **Implementado (11/12/2026, números provisórios em `Data/vehicles.json`):** vida em ‰ (batidas no Unity; 0 = não anda),
  conserto = `repairPer10` × cada 10% de dano; porta-malas 8/16/20/40; a bancada é parte do modelo da garagem.
- **Engates do foguete (11/12/2026, Caio — revisado):** a baía com os 3 engates (azul entrada, laranja saída, verde
  metano) fica **embutida no casco inferior do foguete, acima das pernas, na mesma altura das aletas** (face da frente, sem aleta). O **pad tem um
  suporte elevado acoplado** que **se conecta sozinho** à baía quando o foguete pousa (braços/mangueiras que encostam
  e soltam antes da decolagem) e **desce até as entradas do pad, na altura dos tubos (~1 m)**. O jogador liga os tubos
  **no suporte do pad**, nunca direto no foguete.
- **Extrator de umidade v2 escolhido (11/12/2026, Caio): ideia B, "domo coletor"** (`design/fabrica/extrator-umidade-v2/umi_B.jpg`):
  domo de vidro baixo sobre o chão, solo aquecido brilhando por baixo, gotas condensando no vidro e escorrendo para
  canaleta + tanque com visor. Modelar como segunda versão e comparar com a atual (3 brocas).

## D40 — Barra na tela e cabos de energia (11/12/2026, sessão em andamento)

- **Barra de ferramentas do lado direito, 4 espaços** (Caio). Mockups das duas versões pedidos ao Codex para escolher
  (só ferramentas à direita × ferramentas à direita + barra de itens de 8 embaixo no meio).
- **Energia por cabo (revisa a D34):** **só fundações conectadas** se ligam sozinhas; **o resto precisa de cabo**
  (máquinas fora de fundação, postes, painéis, baterias, base). **Estruturas não conduzem** (módulos/corredores não
  passam energia entre si sem cabo).
- **O cabo é de COBRE** (Caio): ferro conduz mal. **Depósitos pequenos de cobre perto da base**, coleta fácil;
  Forno → lingote de cobre → impressora/montadora → cabo. A cápsula do pouso traz um rolo de cabo inicial. Depois, cabo
  de **alumínio** (meio do jogo) com alcance maior. Base real: o Curiosity achou rochas com cobre acima do normal na
  cratera Gale (região Kimberley) — indício de minério na fonte; jazida em Jezero é licença do jogo (como o gelo).
- **Cabo como item (Caio):** empilhável no espaço do inventário (estilo Minecraft); ao lançar uma conexão **gasta 1
  cabo a cada 0,5 m** do comprimento.
- **Extrator de umidade:** as **duas versões ficam construíveis no jogo** (v1 brocas, v2 domo) para o Caio comparar
  antes de escolher.
- **Robôs:** saem o robô de braço e o de limpeza; **fica só o robô único** (`robot_multi`), inclusive na base inicial.
- **Implementado (11/12/2026, números provisórios em `Data/`):** fundações encostadas (`foundationM` 4) ligam o que
  está em cima; o resto por cabo (`ConnectCable`/`RemoveCable`), alcance 25 m entre tomadas (poste: 50 m e 10 cabos;
  demais peças 4 cabos por tomada), 1 cabo a cada 0,5 m, pilha de 200; o `reachM` saiu. Toda peça de `power.json` tem
  tomada; corredores/hubs/anteparas não. Forno 1 minério → 1 lingote; Montadora 1 lingote → 8 cabos; Fabricador → 6.
  3 depósitos de cobre a 180–350 m do pad; o pouso traz 100 cabos. Barra à direita: 1 Coletor · 2 Projetor ·
  3 Desmontar · 4 Cabo. **A barra de itens de 8 ainda depende da escolha do mockup.**

## D41 — Laser da mão: coletar, analisar e montar aos poucos (11/12/2026)

- **O laser é uma ferramenta que se guarda:** o jogador pode tirar da mão e ficar de mãos vazias (andar, usar a
  base); saca de novo quando precisa.
- **Um laser, três usos (revisa D18/D24):** **coletar** (como antes), **analisar** recursos e **montar** construções.
- **Construção aos poucos, estilo Subnautica (revisa D29):** colocar a construção cria a **estrutura em montagem**
  (o material sai do inventário na hora); o jogador **monta segurando o laser** apontado e ela vai aparecendo aos
  poucos. Só funciona quando termina. **Robôs** continuam montando sozinhos as **plantas** que o jogador deixar e as
  construções **grandes** (domo etc.).
- **Analisar um recurso** dá: **informação do depósito** (material, teor, quanto resta), **Ciência** na primeira
  análise de cada material (D28) e **libera receitas/construções** que usam aquele material (como os fragmentos do
  Subnautica).
- **Módulos da base conduzem (Caio, 11/12/2026):** módulos/corredores conectados da base **são energizados** e alimentam
  os móveis dentro deles; ligar a base à rede ainda exige cabo. As **estruturas de base das fábricas** não conduzem
  (ver pergunta sobre fundações em aberto).
- **Barra:** o Caio gostou do visual da **versão B** (`design/prototipos/hud-barra/hud_B.jpg`), mas questionou a utilidade
  da barra de itens de baixo — em aberto.

## D42 — História, narração e línguas (11/12/2026)
- **Premissa "A Pioneira" (Caio):** a primeira pessoa enviada para preparar Jezero para os colonos; a Terra
  acompanha pelo rádio e manda foguetes; cada marco libera a próxima fase; fim da campanha = lago de Jezero de volta
  e colonos descendo. Mistério leve proposto: destroços de uma missão de carga anterior que perdeu contato (sem vilão).
- **Narração por IA, com legendas (Caio):** três vozes — **IA do PAD** (tutorial e alertas, a maioria das falas),
  **Controle da Missão** na Terra (mensagens gravadas por marco) e a **voz do próprio astronauta** (poucas vezes).
- **Voz em 4 línguas (Caio):** inglês, português BR, espanhol e chinês simplificado. **Legendas em mais línguas**
  (proposta: + alemão, francês, russo, japonês, coreano, polonês, turco, italiano). Idioma do texto e da voz
  escolhidos separados.
- **Mistério leve aprovado (Caio):** destroços de uma missão de carga anterior que perdeu contato; foi Marte, não
  sabotagem; o último registro dela leva ao gancho final.
- **Cutscene de abertura (Caio):** o astronauta olha Marte pela janela da **estação em órbita** (D38), entra na
  **cápsula de descida**, a descida, e sai da cápsula em Jezero — a câmera passa para a 1ª pessoa e o jogo começa.
  Pode pular. Roteiro de 8 planos no documento abaixo.
- **O jogador escolhe o nome** (Caio). As vozes chamam pelo indicativo ("Pioneira/Pioneiro"); o nome só aparece no texto.
- Detalhes, pipeline de produção e o **menu de configurações** (proposta, a revisar):
  [design/historia-narracao-e-configuracoes.md](design/historia-narracao-e-configuracoes.md).
- **Condução de energia — definitivo (Caio, 11/12/2026):** **só as peças da base** (módulos, corredores, hubs, câmara
  de ar, garagem — e os móveis dentro) conduzem entre si. **Fundações, paredes e pisos das estruturas NÃO conduzem**:
  máquinas e o resto da fábrica precisam de cabo. (Revisa a parte "fundações se ligam sozinhas" da D40/D22.)
- **Barra: versão B** — ferramentas à direita (4) **e** barra de itens embaixo (8), mesmo sem uso forte agora (vira
  atalho dos consumíveis depois). O Caio pode tirar a de baixo no futuro.
- **Implementado (11/12/2026):** condução pela base com `baseM` em `power.json` (alcance do encaixe; móveis dentro do
  alcance de uma peça da base); `foundationM` saiu. Barra de itens: teclas **5 6 7 8 9 0 - =** (1–4 seguem com as
  ferramentas); cada espaço aponta para um tipo de item (`Player.Hotbar`, vai no save).
- **Cenário (Caio):** deixar o mapa com a cara de `design/prototipos/hud-barra/hud_B.jpg` — principalmente as
  **montanhas do fundo** (mesas/escarpas em camadas horizontais, paredões íngremes, topo plano), céu caramelo com
  nuvens finas, névoa de poeira na distância e luz quente.
