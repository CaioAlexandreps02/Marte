# Cruzamento de materiais: demanda × oferta

> Feito em 25/09/2026. É uma **proposta**: nada aqui vira decisão sem o Caio aprovar (decisões ficam em [DECISOES.md](../DECISOES.md)).
> **Demanda:** funcionalidades validadas ([validacao-funcionalidades.md](validacao-funcionalidades.md), D17) + [lista-desejos.md](lista-desejos.md).
> **Oferta:** [catalogo-materiais.md](catalogo-materiais.md) (86 matérias-primas, 62 refinados) + [recursos-marte-pesquisa.md](../referencias/recursos-marte-pesquisa.md).
> Marcos: [ferramentas/terreno/marcos.json](../ferramentas/terreno/marcos.json) (coordenadas em km no sistema de referência). `Data/` **não foi alterado**.

## Resumo

| | Qtd |
|---|---|
| **Matérias-primas mantidas** | **23** = 15 locais (14 minerais + Amostras) + 2 do ar + 6 da Terra (+ perclorato como mecânica dentro do Solo) |
| **Produtos intermediários e componentes** | **40** = 29 refinados + 11 componentes |
| Máquinas de produção | 12 da lista validada + **2 novas propostas** (Reator Químico, Separador) |
| Do catálogo de 86 | **23 mantidos** · **17 absorvidos** (fundidos num mantido ou viram produto) · **46 cortados** |
| MVP | **3 materiais locais + H₂ da Terra + energia**, 6 máquinas, 1 habitat coberto de regolito com 5 colonos |

**Regra de forma:** sólidos andam no **tubo de cápsulas**. Gases e líquidos (O₂, H₂, CO, N₂, água, metano) andam por **rede/tanques** (no MVP, como a rede de energia; canos visíveis só depois, 5.7).
**Regra de profundidade:** MVP com 1–2 passos (bruto → refinado → construção). Fim de jogo com até 4 passos (bruto → refinado → liga/refinado 2 → componente → prédio).

**Tiers em uma linha cada:**
- **MVP:** Solo Marciano, Óxido de Ferro, CO₂ do ar + H₂ da Terra.
- **Início:** + Sílica, Gipsita, Basalto, Gelo, N₂, Fe-Ni Meteorítico, Amostras.
- **Meio:** + Olivina, Serpentina, Pedra Branca, Carbonato, Apatita, Areia Pesada.
- **Fim:** + Fluorita, com Deutério e Platinoides como produtos.
- **Tesouro/exportação:** Platinoides, Deutério, Metano em órbita, Amostras/Dados.

---

## 1. Demanda: o que precisa ser construído (e com quê)

Receitas **qualitativas**, sem números. "Terra" = vem no foguete. Tier = quando a construção aparece.

| Funcionalidade (bloco D17) | Tier | Receita proposta |
|---|---|---|
| Fundação auto-niveladora | MVP | Tijolo Sinterizado → depois Marscrete |
| Minerador (nó com teor) | MVP | Viga + Motor + Eletrônicos |
| Tubo de cápsulas **simples** | MVP | Tubo + Viga (trechos com janela: + Vidro, Início) |
| Tubo de cápsulas **pressurizado** | Meio | Tubo + Inox + Fibra de Basalto |
| Tubo de cápsulas **maglev** | Fim | Tubo + Inox + Cabo + Eletrônicos (eletroímãs, sem terras-raras) |
| Sinterizadora | MVP | Viga + Tijolo + Eletrônicos |
| Forno de Redução | MVP | Viga + Tijolo + Eletrônicos (Mk2 para Inox/Ti/Si: + Inox + Titânio) |
| Montadora | MVP | Viga + Motor + Eletrônicos |
| MOXIE (puxa CO₂ direto do ar) | MVP | Viga + Tubo + Eletrônicos |
| Sabatier (puxa CO₂ direto do ar) | MVP | Viga + Tubo + Catalisador |
| Eletrolisador (água; sal fundido) | Início | Viga + Cabo + Eletrônicos |
| Forno de Vidro | Início | Tijolo + Viga + Eletrônicos |
| Coletor atmosférico (N₂; CO₂ concentrado) | Início | Viga + Motor + Tubo |
| Extrator de gelo | Início | Viga + Motor + Tubo |
| Laboratório | Início | Viga + Painel de Vidro + Eletrônicos |
| **Separador** (proposta nova) | Meio | Viga + Motor |
| **Reator Químico** (proposta nova) | Meio | Inox + Tubo + Catalisador + Eletrônicos |
| Recicladora de água | Meio | Inox + Tubo + Catalisador + Eletrônicos |
| Sala de controle | Meio | Viga + Painel de Vidro + Eletrônicos |
| **Habitat coberto de regolito** (1º "domo") | MVP | Tijolo + Viga + Kit de Habitat (Terra) + cobertura de Solo Marciano |
| Passagens / túneis cobertos | Início | Marscrete + Viga + cobertura de Solo |
| **Domo de gelo** (Mars Ice Home) | Início/Meio | Marscrete (base) + Membrana + Água (congela na casca) + Viga |
| **Domo de vidro** | Fim | Painel de Vidro + Viga (aço) + Titânio + Aerogel |
| Módulos internos do domo | Início | Viga + Chapa de Alumínio (Terra no início) + Eletrônicos (+ Plástico) |
| Estufa / fazenda | Início | Painel de Vidro + Viga + Solo Cultivável; produz Comida e Sementes |
| Bioreator de perclorato | Início | Tanque Pressurizado + Tubo + microrganismos (Sementes, Terra) |
| Painel solar | MVP (Terra) → Meio | Célula Solar + Viga |
| Banco de baterias | MVP (Terra) → Meio | Bateria + Viga |
| Gerador de metano (reserva) | Início | Motor + Tanque Pressurizado + Viga; queima Metano + O₂ |
| Reator nuclear (Kilopower) | Meio | Kit de Reator (Terra) + Marscrete (blindagem) |
| Reator de fusão | Fim | Núcleo de Fusão (Terra) + Inox + Titânio; queima Deutério |
| Robôs com rodas | MVP (Terra) → Meio | Viga + Motor + Bateria + Eletrônicos |
| Hub de robôs | Início | Viga + Bateria + Eletrônicos |
| Drone voador | Fim | Magnésio + Motor + Bateria + Eletrônicos |
| Rover aberto (elétrico) | MVP (Terra) → Meio | Chapa de Alumínio + Magnésio (rodas/chassi) + Motor + Bateria + Eletrônicos |
| Rover pressurizado | Meio | Rover + Tanque Pressurizado + Painel de Vidro + Titânio |
| Caminhão com rota | Meio | Chapa + Viga + Motor + Bateria + Eletrônicos |
| Dozer autônomo (D14) | Meio | Viga + Motor + Bateria + Eletrônicos |
| Traje: tanques maiores | Início/Meio | Tanque Pressurizado + Plástico (vedação) |
| Traje avançado | Fim | Titânio + Aerogel + Tanque |
| Radar de subsolo + espectrômetro | Início | Eletrônicos + Chapa de Alumínio (Terra no início) |
| Pad + tanque de combustível | Início | Tanque Pressurizado + Tubo; entrega Metano + O₂ ao foguete |
| Prédio de aerogel (terraformação local) | Meio | Aerogel + Viga |
| Processador de carbonatos | Meio | Viga + Tijolo + Motor; consome Carbonato → CO₂ para a atmosfera |
| Fábrica de gases estufa (PFC) | Fim | Inox + Tubo + Catalisador; consome **Fluorita + Metano** |
| Lançador de nanopartículas | Fim | Viga + Motor + Cabo; consome **Alumínio** (ou Ferro) |
| Escudo magnético | Fim | Bobina Supercondutora (Terra) + Titânio + Cabo + energia do reator |
| Espelhos orbitais | Fim | Chapa de Alumínio + Viga, lançados no foguete (+ Metano) |
| Importação de cometa | Fim | Kit de Rebocador (Terra) + Titânio + Metano |
| Exportação | Meio/Fim | Amostras, Dados, Deutério, Metano em órbita, Platinoides |

---

## Tabela A — Materiais mantidos (23)

Nº de usos = funcionalidades/produtos diferentes que dependem do material. ⚑ = só 1 refinado, mas muito importante (exceção permitida).

| # | Nome | Categoria | Tier | Onde no mapa / marco | Vira (refinado) | Usado por | Usos | Real/Jogo |
|---|---|---|---|---|---|---|---|---|
| 1 | **Solo Marciano** (regolito) | Comum | MVP | Mapa inteiro; cortar terreno gera Solo (D14) | Tijolo Sinterizado, Marscrete, Solo Cultivável | Cobertura do habitat e dos túneis, fundações, pad, proteção contra meteorito, estufa, aterro | 6 | RM |
| — | ↳ *Perclorato* (dentro do Solo) | Mecânica | Início | Solo inteiro (0,4–1%) | O₂ + Solo Cultivável (bioreator) | Bioreator, estufa | mecânica, não é item | RM |
| 2 | **Basalto** (rocha) | Comum | Início | `campo_de_blocos` (14,8; 9,2), `mesa_terraco`, blocos das mesas | Fibra de Basalto | Isolante de canos (inverno), Membrana do domo de gelo, tubo pressurizado | 3 | RM |
| 3 | **Óxido de Ferro** (hematita + magnetita + "mirtilos") | Comum (nós com teor) | MVP | Nós pelo mapa (teor baixo/médio perto da base); teor alto em `mesas_estratificadas` (16,8; 19,4) | Ferro → Aço | Viga, Tubo, Motor, Bateria, máquinas, habitat, veículos, nanopartículas | 8+ | RM (depósito concentrado = J) |
| 4 | **Sílica** (opala) | Regional | Início | Margem de `carbonatos` (19,5; 12,2), paredes da `cratera_belva` (8,05; 7,2) | Vidro, Silício, Aerogel | Janela da cápsula, estufa, domo de vidro, laboratório, célula solar, eletrônicos locais, aerogel | 7 | RM |
| 5 | **Pedra Branca** (caulinita) | Regional | Meio | Blocos claros no delta: `mesa_kodiak`, `cratera_belva`, `mesa_santa_cruz`, `deposito_amostras` | Alumínio ⚑ | Chapa (veículos, cápsulas), Cabo (rede, motor, maglev), nanopartículas, espelhos | 1 ⚑ (~6 funções) | RM |
| 6 | **Olivina** | Regional | Meio | `dunas_seitah` (11,3; 4,0), 1ª expedição de rover (grupo do sul) | Magnésio; Fertilizante (moída) | Drones, rodas/chassi, Silício, Titânio, fazendas | 5 | RM |
| 7 | **Serpentina** | Regional | Meio | Borda: `mirante_sentinela`, `deslizamento`, Trilha do Mirante | Magnésio; Água (receita alternativa) | Igual ao Mg + água longe da base | 3 | RM |
| 8 | **Carbonato** | Regional | Meio | `carbonatos` (19,5; 12,2) | CO (redutor) | Aço sem depender do MOXIE, processador de carbonatos (terraformação) | 2 | RM |
| 9 | **Gipsita** (sulfatos; kieserita junto) | Regional | Início | `dolina_cristais` (14,3; 17,0), fraturas de Séítah | Enxofre; Água (receita alternativa) | Marscrete (túneis, reforço, blindagem do reator), água | 2 | RM |
| 10 | **Apatita** | Regional | Meio | `leito_neretva` / `foz_neretva_tubo` (longe de Cheyava: não trava a escolha moral) | Fertilizante (P) ⚑ | Fazendas, vegetação da terraformação | 1 ⚑ | RM (depósito = J) |
| 11 | **Areia Pesada** (ilmenita + cromita + magnetita) | Regional (nó misto) | Meio | Leito do `leito_neretva` (7,2; 9,9) | Concentrado de Ilmenita, Concentrado de Cromita, Ferro | Titânio (traje, rover pressurizado, domo de vidro, fusão, cometa), Inox (tanques, tubo pressurizado, recicladora) | 8+ | RP |
| 12 | **Fluorita** | Raro | Fim | Veios hidrotermais da `cratera_atol` (27,3; 9,5), longe no leste | Gás PFC (dentro da fábrica) ⚑ | Fábrica de gases estufa (medidor de temperatura) | 1 ⚑ | RM em Marte (Gale); em Jezero = J |
| 13 | **Gelo de Água** | Cavernas | Início | `abrigo_terraco` (pouco, tutorial), `caverna_colinas`, `gruta_face_norte`, `foz_neretva_tubo`; muito em `fossas_hefesto`, `pocos_colapso`, `tubo_lava_canyon` | Água (→ H₂, O₂, Deutério) | Domo de gelo, colonos, eletrólise (fecha o ciclo do H₂), deutério | 4+ | J (aprovado) |
| 14 | **Ferro-Níquel Meteorítico** | Meteorítico | Início (aço) / Meio (refino) | `meteoritos_ferrosos` (16,5; 14,2) a ~2 km da base; Phippsaksla na borda; meteoritos caídos (9.3) | Aço (só fundir), Níquel, Platinoides | Inox, Bateria, Catalisador, eletrônicos locais, exportação | 5+ | RM (campo com muitos = J) |
| 15 | **Amostras Científicas** (megabrecha, lamitos, vidro de impacto…) | Exploração (coleta manual) | Início | Marcos reais e de história: `mirante_sentinela`, `cheyava_falls`, `cratera_belva`, `carbonatos`, `deposito_amostras`, `pouso_antigo`, `dolina_cristais`, `cratera_atol` | Dados Científicos | Laboratório (pesquisa local), pacotes de tecnologia da Terra, exportação | 3 | RM |
| 16 | **CO₂** (ar) | Atmosférico | MVP | Global (MOXIE/Sabatier puxam direto do ar) | O₂ + CO, Água + Metano, Aerogel, Comida | Quase toda a química + estufa | 6+ | RM |
| 17 | **Nitrogênio** (N₂, com o argônio junto) | Atmosférico | Início | Global, via Coletor atmosférico | Ar respirável; Amônia | Ar dos domos (gás tampão), Fertilizante | 2 | RM |
| 18 | **Hidrogênio** | Terra → local | MVP | Foguete; local no Início (eletrólise + gelo) | Água + Metano, Ferro | Sabatier, Forno, Amônia | 3 | RM (estratégia Mars Direct) |
| 19 | **Eletrônicos** | Terra → local (Fim) | MVP | Foguete | — | Todas as máquinas, robôs, veículos, ferramentas | muitos | RM |
| 20 | **Catalisador** | Terra → local (Meio) | MVP | Foguete; depois do Níquel | — | Sabatier, Reator Químico, recicladora, fábrica de PFC | 4 | RM |
| 21 | **Sementes e microrganismos** | Terra → local (Início) | Início | Foguete; depois a estufa | — | Estufa, bioreator | 2 | RM |
| 22 | **Combustível nuclear / reator** | Só Terra | Meio | Foguete | — | Reator nuclear (energia do escudo, tempestades globais) | 1 ⚑ | RM |
| 23 | **Polímeros técnicos** | Terra → local (Meio) | Início | Foguete; depois o Plástico do metano | — | Membrana, vedações do traje, módulos | 3 | RM |

---

## Tabela B — Produtos intermediários e componentes (40)

**Máquinas:** Min = Minerador · Sint = Sinterizadora · Forno = Forno de Redução · Vid = Forno de Vidro · MOX = MOXIE · Sab = Sabatier · Elet = Eletrolisador · Quim = Reator Químico (novo) · Sep = Separador (novo) · Mont = Montadora · Est = Estufa · Bio = Bioreator · Lab = Laboratório.

### B1. Refinados (29)

| # | Produto | Entradas → processo real | Máquina | Tier | Usado por |
|---|---|---|---|---|---|
| 1 | Oxigênio | CO₂ → O₂ + CO (eletrólise de óxido sólido) · Água → H₂ + O₂ · perclorato → O₂ | MOX, Elet, Bio | MVP | Ar dos domos, traje, gerador de metano, combustível do foguete |
| 2 | Monóxido de Carbono | Subproduto do MOXIE · Carbonato (calcinação + redução, simplificado) | MOX, Forno | Início | Aço, redução do ferro sem H₂ |
| 3 | Água | Sabatier · Gelo derretido · Forno por H₂ devolve água · Gipsita/Serpentina aquecidas · recicladora | Sab, Extrator, Forno, Recicl. | MVP | Colonos, estufa, eletrólise, casca do domo de gelo, bioreator |
| 4 | Hidrogênio | Terra · eletrólise da Água | Elet | MVP (Terra) | Sabatier, Forno, Amônia |
| 5 | Metano | CO₂ + 4H₂ → CH₄ + 2H₂O | Sab | MVP | Foguete (volta e exportação), gerador de reserva, Plástico, fábrica de PFC |
| 6 | Ferro | Óxido de Ferro + H₂ → Fe + Água (MVP) · + CO → Fe + CO₂ (alternativa) · subproduto do Separador | Forno | MVP | Viga, Tubo, Aço, Motor, Bateria, nanopartículas |
| 7 | Aço | Ferro + CO (cementação) · Fe-Ni Meteorítico fundido (atalho) | Forno | Início | Viga (receita melhor), Tubo, Inox, Motor |
| 8 | Inox | Aço + Concentrado de Cromita + Níquel | Forno Mk2 | Meio | Tanque Pressurizado, tubo pressurizado/maglev, recicladora, Reator Químico, fusão |
| 9 | Níquel | Fe-Ni Meteorítico dissolvido → Níquel + Ferro (+ traço de Platinoides) | Quim | Meio | Inox, Bateria, Catalisador |
| 10 | Concentrado de Ilmenita | Areia Pesada (separação magnética/gravimétrica) | Sep | Meio | Titânio |
| 11 | Concentrado de Cromita | Areia Pesada (mesma separação) | Sep | Meio | Inox |
| 12 | Titânio | Ilmenita + Magnésio (processo Kroll simplificado) | Forno Mk2 | Meio | Rover pressurizado, domo de vidro, traje avançado, escudo, fusão, cometa |
| 13 | Magnésio | Olivina ou Serpentina (eletrólise de sal fundido) | Elet | Meio | Silício, Titânio, drones, rodas/chassi |
| 14 | Alumínio | Pedra Branca → alumina → eletrólise (lixiviação embutida [JOGO]); energia "meio-termo" | Elet | Meio | Chapa, Cabo, nanopartículas |
| 15 | Silício | Sílica + Magnésio (redução magnesiotérmica) | Forno Mk2 | Meio | Célula Solar, eletrônicos locais |
| 16 | Vidro | Sílica fundida | Vid | Início | Painel de Vidro, janela da cápsula, Célula Solar |
| 17 | Enxofre | Gipsita reduzida (simplificado) | Forno | Início | Marscrete |
| 18 | Amônia | N₂ + H₂ (Haber-Bosch) | Quim | Meio | Fertilizante |
| 19 | Fertilizante | Amônia + Apatita + Olivina moída (N + P + Mg; sem K [JOGO]) | Quim | Meio | Estufa (rende mais), vegetação da terraformação |
| 20 | Solo Cultivável | Solo Marciano + Água → solo sem perclorato + O₂ | Bio | Início | Estufa, plantio de musgo (terraformação) |
| 21 | Comida | Solo Cultivável + Água + CO₂ + Sementes (+ Fertilizante) | Est | Início (MVP = Terra) | Colonos; a estufa também devolve Sementes |
| 22 | Tijolo Sinterizado | Solo Marciano aquecido | Sint | MVP | Habitat coberto, fundações, pad, máquinas básicas |
| 23 | Marscrete | Solo Marciano + Enxofre (concreto de enxofre, sem água) | Sint | Início | Túneis, reforço contra meteorito, base do domo de gelo, blindagem do reator |
| 24 | Fibra de Basalto | Basalto fundido e fiado | Vid | Início | Isolante (canos no inverno), Membrana, tubo pressurizado |
| 25 | Aerogel | Sílica + CO₂ supercrítico (secagem sol-gel; o CO₂ de Marte é perfeito para isso) | Quim | Meio | Prédio de aerogel, isolante do domo de vidro, traje avançado |
| 26 | Plástico (polietileno) | Metano → eteno → polietileno | Quim | Meio | Membrana, vedações do traje, módulos (substitui polímeros da Terra) |
| 27 | Deutério | Água enriquecida (Marte tem ~6× mais D que a Terra) | Elet | Fim | Fusão, **exportação** |
| 28 | Platinoides | Resíduo do refino do Fe-Ni Meteorítico | Quim | Meio/Fim | **Exportação**, eletrônicos locais, catalisador premium |
| 29 | Dados Científicos (não físico) | Amostras analisadas | Lab | Início | Pesquisa da Terra (pacotes de tecnologia), **exportação** (créditos) |

### B2. Componentes (11), todos na Montadora

| # | Componente | Entradas | Tier | Usado por |
|---|---|---|---|---|
| 30 | Viga | Ferro (MVP) · Aço (receita melhor, rende mais) | MVP | Quase todas as construções |
| 31 | Tubo | Ferro (MVP) · Aço | MVP | Tubo de cápsulas, MOXIE, Sabatier, coletor, extrator, canos |
| 32 | Chapa de Alumínio | Alumínio | Meio (Terra antes) | Veículos, cápsulas, módulos internos, ferramentas, espelhos |
| 33 | Cabo | Alumínio (cobre só da Terra, antes) | Meio (Terra antes) | Rede elétrica, Motor, Célula Solar, maglev, escudo |
| 34 | Painel de Vidro | Vidro + Viga | Início | Estufa, domo de vidro, laboratório, sala de controle, rover pressurizado |
| 35 | Motor | Cabo + Ferro (ímã de ferrita, simplificado) + Aço | Meio (Terra antes) | Máquinas, robôs, veículos, drones |
| 36 | Bateria | Níquel + Ferro (bateria Ni-Fe/Edison, real e robusta) | Meio (Terra antes) | Banco de baterias, veículos elétricos, robôs, drones |
| 37 | Célula Solar | Silício + Vidro + Cabo | Meio (Terra antes) | Painel solar |
| 38 | Tanque Pressurizado | Inox (+ Plástico de vedação) | Meio | Traje, rover pressurizado, gerador de metano, bioreator, pad de combustível |
| 39 | Membrana | Polímero (Terra) ou Plástico + Fibra de Basalto | Início | Domo de gelo, módulos infláveis |
| 40 | Catalisador | Níquel (local) · Platinoides (premium) | Meio (Terra antes) | Sabatier, Reator Químico, recicladora, fábrica de PFC |

---

## Tabela C — Cortados e absorvidos (63 dos 86)

### C1. Absorvidos (17): continuam no jogo, mas dentro de outro item

| Nº | Material | Vira |
|---|---|---|
| 8 | Magnetita | Parte do **Óxido de Ferro**; também sai do Separador |
| 20 | Mirtilos de hematita | Nó de **teor alto** de Óxido de Ferro (visual de bolinhas) |
| 18 | Sulfato de Magnésio | Junto com a **Gipsita** ("Sulfatos") |
| 44 | Enxofre Nativo | Variante visual rara da **Gipsita** na `dolina_cristais` (rende mais Enxofre) |
| 29 | Cromita | Dentro da **Areia Pesada** |
| 30 | Ilmenita | Dentro da **Areia Pesada** |
| 34 | Megabrecha | **Amostras Científicas** |
| 22 | Fosfato de Ferro (Cheyava Falls) | **Amostra** + história (preservar × minerar); o P industrial vem da Apatita |
| 33 | Vidro de Impacto | **Amostra** |
| 56 | Mesossiderito | Variante visual do **Fe-Ni Meteorítico** |
| 61 | Argônio | Junto com o **N₂** (gás tampão) |
| 28 / 70 | Água Pesada / Deutério | Produto **Deutério** (vem da Água) |
| 55 | Platinoides | Produto do refino do meteorito |
| 63 | Monóxido de Carbono | Produto (MOXIE, Carbonato) |
| 85 | Ímãs e motores | Componente **Motor** (Terra → local) |
| 86 | Fios de cobre | Componente **Cabo** de alumínio |

### C2. Cortados (46)

**Motivo:** *redundante* = outro material mantido já faz o papel · *sabor* = só texto, visual, lore ou amostra · *expansão* = boa ideia guardada para depois do lançamento · *sem uso* = nenhuma funcionalidade validada pede.

| Nº | Material | Motivo | Nota |
|---|---|---|---|
| 2 | Poeira Fina | expansão | "Robô aspirador" que limpa painel e gera pó de ferro: bom loop, mas é extra |
| 3 | Areia de Duna | redundante | As dunas de Séítah já são o nó de Olivina |
| 5 | Piroxênio | redundante | Está dentro do Basalto |
| 6 | Feldspato | redundante | O alumínio vem da Pedra Branca (minério mais limpo) |
| 11 | Argila (esmectita) | redundante / expansão | Já existem 3 rotas de água (Sabatier, gelo, Gipsita/Serpentina). Pode voltar como receita alternativa de água no `leito_neretva` |
| 16 | Quartzo | redundante | Seria só uma Sílica "premium" |
| 19 | Jarosita | sem uso | Só serviria para potássio (cortado) |
| 21 | Sal-Gema | expansão | Sódio (bateria Na-íon), cloro, PVC |
| 24 | Sulfetos de Ferro | sabor | — |
| 25 | Zeólita | expansão | O coletor separa gases por compressão/criogenia |
| 26 | Nitratos | redundante | O N vem do N₂ do ar |
| 32 | Zircão | expansão | Só serve para nuclear local |
| 35 | Minério de Níquel | redundante / expansão | O meteorito já dá Ni. Pode virar veio alternativo real (até 8% Ni) |
| 36 | Minério de Cobre | sem uso local | Cobre só dentro dos Eletrônicos da Terra; cabo é de alumínio |
| 37 | Óxido de Manganês | expansão | Aço-manganês |
| 38 | Zinco-Germânio | expansão | Célula solar multijunção (upgrade de energia) |
| 39 | Gálio | expansão | Idem |
| 40 | Boro | expansão | Vidro borossilicato, barras de controle |
| 41 | Lítio | expansão | A bateria Ni-Fe cobre o papel |
| 43 | Bromo | sabor | — |
| 45 | Terras-Raras | expansão | Ímãs NdFeB; ímã de ferrita basta |
| 46 | Potássio | sem uso | Fertilizante = N + P + Mg [JOGO] |
| 47 | Tório | expansão | Combustível nuclear local |
| 48 | Urânio | sem uso | Só traço; o reator vem da Terra |
| 49 | Ouro/Prata/Pt marcianos | sabor | Só teórico; no máximo um "rumor" no log |
| 50 | H₂/CH₄ Geológico | expansão | Poço de gás na serpentina: alternativa ao H₂ da Terra |
| 52 | Schreibersita | sabor | Dentro do meteorito |
| 53 | Troilita | sabor | Idem |
| 54 | Cobalto | sem uso | Superligas não pedidas |
| 57 | Palasito | sabor | Troféu único/colecionável (não entra na economia) |
| 58 | Condrito Carbonáceo | sabor | Não existe em Marte |
| 62 | O₂ da atmosfera | redundante | O MOXIE faz O₂ |
| 64 | Vapor de Água | sem uso | Rende pouco demais |
| 65 | Óxido Nítrico | sem uso | — |
| 66 | Neônio | sem uso | — |
| 67 | Criptônio | expansão | Propelente iônico |
| 68 | Xenônio | expansão | Propelente iônico, anestésico |
| 69 | Metano atmosférico | sabor | Pista científica |
| 71 | Gelo Seco polar | sabor (efeito) | Vira o **efeito** dos espelhos orbitais no medidor, não é item |
| 72 | Regolito de Fobos | expansão | — |
| 73 | Regolito de Deimos | expansão | — |
| 74 | Gelo Polar de Água | expansão | "Rota do gelo" |
| 75 | Asteroide Metálico | expansão | — |
| 76 | Gelo de Cometa | sabor (efeito) | Vira **projeto** de terraformação, não é item |
| 77 | Hélio-3 | sem uso | Não existe em Marte de forma útil |
| 83 | Remédios | expansão | Colônia leve: saúde é barra abstrata. Enfermaria depois |

---

## Lacunas: funcionalidades que o catálogo não cobre sozinho

| # | Lacuna | Proposta |
|---|---|---|
| 1 | **Nenhuma máquina validada faz química** (amônia, fertilizante, aerogel, plástico, refino de Ni/platinoides) | **Reator Químico**: 1 máquina com receitas (Haber-Bosch, sol-gel, polimerização, lixiviação). Todas são processos reais |
| 2 | **Areia Pesada** precisa separar minerais | **Separador** (magnético/gravimétrico, real e simples). Alternativa sem máquina nova: 2 nós separados (Ilmenita e Cromita) |
| 3 | Inox, Titânio e Silício precisam de mais calor que o forno do MVP | **Forno de Redução Mk2** (upgrade, não máquina nova) |
| 4 | **Escudo magnético** precisa de bobina supercondutora | Componente **Bobina Supercondutora** (Terra, pacote de tecnologia). A proposta real (NASA 2017) é um dipolo no espaço; no chão é licença [JOGO] |
| 5 | **Fusão** | **Núcleo de Fusão** (Terra, [TEÓRICO]); Deutério local como combustível e exportação |
| 6 | **Reator nuclear** | Sempre da Terra (Kilopower). Combustível local (tório) = expansão |
| 7 | **Espelhos orbitais / cometa / exportação em órbita** precisam de lançamento | Sem fábrica de foguetes: o **foguete da Terra** leva a carga, abastecido com Metano + O₂ local. Cometa pede **Kit de Rebocador** (Terra) |
| 8 | **Mineral exclusivo de Marte** para exportar | O catálogo não tem um real. Proposta: exportar só Platinoides + Deutério + Amostras/Dados; criar mineral [JOGO] só se a exportação ficar pobre (pergunta 4) |
| 9 | **Eletrônicos locais** (dependência decrescente, 2.3) | Fim de jogo, com licença: Silício + Cabo + Platinoides. Chip real exige cadeia gigante |
| 10 | **Comida no MVP** | Ração da Terra (o mesmo item Comida); a estufa substitui no Início |
| 11 | **Ar respirável real** precisa de N₂ | No MVP o ar é só O₂ [JOGO, marcado]; o N₂ entra no Início com o Coletor atmosférico |
| 12 | **Nanopartículas** | O lançador consome Alumínio (ou Ferro) direto e faz os nanobastões por dentro (sem item extra) |

---

## MVP detalhado: do pouso ao primeiro domo com colonos

**Qual é o "domo" do MVP:** um **Habitat Coberto de Regolito** (módulo rígido montado no local + 1–2 m de Solo Marciano por cima). É o 1º degrau da progressão validada (módulo coberto → domo de gelo → domo de vidro), é realista (é o plano da NASA para os primeiros habitats) e usa só Tijolo, Viga e Solo. Os 5 colonos chegam quando o habitat está pressurizado e abastecido.

**Materiais:** Solo Marciano · Óxido de Ferro · CO₂ do ar · H₂ da Terra. **Máquinas (6):** Minerador, Sinterizadora, Forno de Redução, Montadora, MOXIE, Sabatier (+ tubo de cápsulas simples, baú, fundação, painel solar e bateria).

| Passo | O que o jogador faz | Máquina | Entra → sai |
|---|---|---|---|
| 0 | Pouso no pad (14,25; 13,50). Robôs com rodas já estão lá | — | **Kit da Terra:** painéis solares, baterias, 1 Minerador, 1 Forno de Redução, Eletrônicos ×N, Motores ×N, tanque de H₂, Kit de Habitat (vedação, airlock, suporte de vida), ração (Comida), rover aberto |
| 1 | Liga painéis e baterias do kit | Painel solar, Bateria | → energia |
| 2 | Minerador em nó de Solo → tubo de cápsulas → Sinterizadora | Min, Sint | Solo Marciano → **Tijolo Sinterizado** |
| 3 | Fundações de Tijolo para as máquinas | — | Tijolo → Fundação |
| 4 | Minerador em nó de Óxido de Ferro (teor médio perto da base) → Forno | Min, Forno | Óxido de Ferro + H₂ → **Ferro** + Água (a água vai pra rede) |
| 5 | Ferro → Montadora | Mont | Ferro → **Viga**, **Tubo** |
| 6 | Constrói MOXIE (puxa o ar direto) | MOX | CO₂ → **O₂** (tanque) + CO (sai no ar; vira útil no Início) |
| 7 | Constrói Sabatier | Sab | H₂ + CO₂ → **Água** + **Metano** (tanque) |
| 8 | Máquinas extras | — | Viga + Tijolo + Eletrônicos/Motor (Terra) |
| 9 | Planta do Habitat no chão (holograma); jogador e robôs completam | — | Tijolo + Viga + Kit de Habitat |
| 10 | Cobre o habitat com Solo Marciano (aterro, D14; robôs ajudam) | — | Solo Marciano → cobertura (radiação/meteorito) |
| 11 | Liga O₂, Água e energia; guarda a ração | Rede | Habitat pressurizado |
| 12 | **Chegam 5 colonos** (números: O₂, água, comida) | — | Objetivo do MVP cumprido |
| + | Tempestade local: solar cai → corte por prioridade (suporte à vida por último) | — | Pressão extra |

**Tensão boa já no MVP:** o H₂ da Terra é gasto no Forno **e** no Sabatier → o jogador sente a falta de H₂ → a eletrólise e o gelo (Início) resolvem, fechando o ciclo do hidrogênio. O metano estocado vira gancho para o foguete de volta (2.1).

**Itens do MVP:** 2 minérios + 5 produtos sólidos (Tijolo, Ferro, Viga, Tubo, cobertura) + 4 fluidos em rede (O₂, H₂, Água, Metano). Cabe em 1–2 h.

---

## Diagrama de dependências

```mermaid
flowchart LR
  subgraph MVP
    SOLO[Solo Marciano] --> SINT(Sinterizadora) --> TIJ[Tijolo]
    FEO[Óxido de Ferro] --> FORNO(Forno de Redução) --> FE[Ferro] --> MONT(Montadora) --> VIGA[Viga / Tubo]
    AR[CO2 do ar] --> MOX(MOXIE) --> O2[O2]
    H2[H2 da Terra] --> FORNO
    H2 --> SAB(Sabatier)
    AR --> SAB --> AGUA[Água]
    SAB --> CH4[Metano]
    TIJ --> HAB{{Habitat coberto + 5 colonos}}
    VIGA --> HAB
    O2 --> HAB
    AGUA --> HAB
  end

  subgraph INICIO[Início]
    MOX --> CO[CO] --> ACO[Aço]
    FE --> ACO
    SIL[Sílica] --> VID[Vidro] --> ESTUFA{{Estufa}}
    GIP[Gipsita] --> S[Enxofre] --> MCR[Marscrete] --> TUN{{Túneis}}
    GELO[Gelo] --> AGUA
    AGUA --> ELET(Eletrolisador) --> H2
    BAS[Basalto] --> FIB[Fibra de Basalto] --> MEMB[Membrana] --> GDOMO{{Domo de gelo}}
    METEO[Fe-Ni Meteorítico] --> ACO
  end

  subgraph MEIO[Meio]
    OLI[Olivina / Serpentina] --> MG[Magnésio]
    PB[Pedra Branca] --> AL[Alumínio] --> CABO[Cabo / Chapa]
    AREIA[Areia Pesada] --> SEP(Separador) --> TI[Titânio]
    MG --> TI
    SEP --> INOX[Inox]
    METEO --> NI[Níquel] --> INOX
    SIL --> SI[Silício] --> CEL[Célula Solar]
    MG --> SI
    NI --> BAT[Bateria / Catalisador]
    CABO --> VEIC{{Rovers, robôs, drones}}
    BAT --> VEIC
    APA[Apatita] --> FERT[Fertilizante] --> ESTUFA
  end

  subgraph FIM[Fim]
    FLU[Fluorita] --> PFC{{Gases estufa}}
    CH4 --> PFC
    AL --> NANO{{Nanopartículas / espelhos}}
    TI --> VDOMO{{Domo de vidro}}
    VID --> VDOMO
    AGUA --> DEU[Deutério] --> FUS{{Fusão / exportação}}
    NI --> PGM[Platinoides] --> EXP{{Exportação}}
  end
```

---

## Perguntas para o Caio

1. **Nomes:** proponho **"Solo Marciano"** para o regolito solto (minerável em qualquer lugar) **e manter "Basalto"** como a rocha separada (blocos → fibra/isolante). Assim a dúvida "Basalto × Solo Marciano" se resolve usando os dois. Pode ser?
2. **MVP:** o "1 domo" do MVP é o **Habitat Coberto de Regolito** (não um domo de vidro) e o ar é **só O₂** (N₂ no Início). Aceita as duas simplificações?
3. **Máquinas novas:** aceita **Reator Químico** + **Separador** (e o Forno Mk2 como upgrade)? Ou prefere cortar o Separador e ter Ilmenita e Cromita como 2 nós?
4. **Tesouro de exportação:** ficar só com o real (**Platinoides de meteorito + Deutério + Amostras/Dados + Metano em órbita**) ou criar também um **mineral exclusivo de Marte [JOGO]** (por exemplo, nas cavernas de gelo do canyon)?
5. **Cortes que mexem em marcos:** a **Argila** do delta/`leito_neretva` sai (fica como amostra e possível receita alternativa de água) e o fertilizante fica **sem potássio**. Tudo bem?
6. **Estrutura do domo (nota de D-Recursos, "aço e/ou alumínio"):** proposta = **aço** nas vigas desde o Início, **alumínio** em chapas/veículos/cabos (Meio), **titânio** só no domo de vidro. Fecha assim?
