# História, narração, legendas e menu de configurações — proposta v1 (11/12/2026)

Status: **premissa, narradores e línguas da voz decididos pelo Caio** (D42). O resto é proposta para revisar.

---

## 1. Premissa — "A Pioneira" (decidido)

Você é a **primeira pessoa** enviada para **preparar Jezero para os colonos**. Não é uma fuga nem uma guerra: é um
trabalho de fundação. A Terra acompanha pelo rádio e manda foguetes; cada marco que você cumpre libera a próxima
fase do plano. O fim da campanha é o lago de Jezero voltando e os primeiros colonos descendo (pilar 1, D9).

**Tom:** esperançoso, solitário, de "obra" — mais *The Martian* calmo do que drama. Sem vilão e sem combate (D9).
As tensões vêm do ambiente (tempestade, noite, energia, falhas) e da **solidão**: a única companhia é a IA do PAD.

**Agência espacial fictícia** (nunca NASA/ESA/SpaceX como empregadora — o Perseverance pode aparecer como marco real,
D15). Nome provisório da missão: **Missão Semente** (a pioneira "planta" a colônia). Agência: a decidir.

### Mistério leve (o fio que puxa para explorar — pilar 4) — aprovado pelo Caio
- **Uma missão de carga anterior** ("Semente-0", não tripulada) chegou anos antes e **perdeu contato**. Os destroços
  dela estão espalhados pelo mapa: módulos, robôs desligados, um diário de bordo automático.
- Ao achar cada pedaço, você entende o que aconteceu: **não foi sabotagem**, foi Marte (uma tempestade grande, um
  sistema que falhou em cascata). Isso ensina o jogador sobre os perigos reais **antes** de ele enfrentá-los.
- Gancho final do MVP: o último registro da Semente-0 indica algo que ela detectou e não teve tempo de estudar
  (ex.: gelo enterrado muito maior que o previsto sob o delta) → é o que torna o lago possível.
- Marcos reais (Perseverance, Ingenuity caído, D15) aparecem como **homenagem**, com uma fala curta cada.

### Arco por atos (casa com as fases do balanceamento e a D13)

| Ato | Momento de jogo | O que acontece | Quem fala |
|---|---|---|---|
| **0 — Pouso** | primeiros 5 min | Descida, cápsula, PAD liga. "Bem-vinda/o a Jezero." | Terra, IA |
| **1 — Sobreviver** | ~0–60 min | Laser, coleta, primeira construção, energia, traje. É o tutorial. | IA (maioria) |
| **2 — Respirar** | ~1–2 h | MOXIE, água, 1º foguete, 1ª noite, 1ª tempestade. Primeiro destroço da Semente-0. | IA, Terra, astronauta |
| **3 — Ficar** | ~2–4 h | Base autossustentável, metano, aquecedor ligado → **fim do MVP** (demo). | Terra, astronauta |
| 4 — Plantar | campanha | Domo, colonos, mais da Semente-0. | — |
| 5 — Mudar o céu | campanha | Terraformação visível, lago volta, final. | — |

---

## 1b. Cutscene de abertura (decidido pelo Caio, roteiro proposto)

Ordem ao clicar em "Novo jogo": **criação do personagem** (nome, voz feminina/masculina, aparência) → **cutscene** →
jogo. Assim o astronauta da cutscene já é o que o jogador criou. Duração alvo **~90 s**, **pode pular** (segurar
Esc/Espaço) e fica disponível no menu para rever.

| # | Cena | Câmera | Som / fala |
|---|---|---|---|
| 1 | **Estação em órbita** (a da D38): interior escuro, o astronauta de costas na janela grande; Marte enorme lá fora, terminador dia/noite passando | lenta, por cima do ombro → close no rosto refletido no vidro (visor aberto) | silêncio, zumbido da estação. **Astronauta:** uma frase curta. |
| 2 | Ele/ela se afasta da janela, pega o capacete, flutua pelo corredor | acompanha de trás | **Terra (gravação):** "Pioneira/o, janela de descida aberta. Jezero espera por você." |
| 3 | Entra na **cápsula de descida**, porta fecha, cintos, painel acende | de dentro da cápsula, fixa | **IA do PAD** liga pela 1ª vez: "Sistemas da cápsula: nominais." |
| 4 | Desacoplamento: tranco, a cápsula se solta e Marte cresce na janelinha | **de dentro da cápsula** (a estação nunca aparece por fora, Caio) | estalos metálicos |
| 5 | **Entrada atmosférica**: plasma laranja na janela, tremor | dentro (janela) e fora (cápsula em chamas) | tremor, ruído crescendo |
| 6 | Paraquedas abre (tranco), céu caramelo, a cratera de Jezero aparece embaixo — o delta, o lago seco | de fora, plano aberto **do terreno real** | IA: altitude contando |
| 7 | Retrofoguetes, poeira subindo, **pouso** no pad da base (D15/D16) | de fora, baixo | impacto, silêncio, poeira assentando |
| 8 | Escotilha abre, o astronauta desce e pisa em Marte | 3ª pessoa → **passa para a 1ª pessoa** e o jogo começa ali mesmo | **Astronauta:** frase curta. Começa o tutorial (Ato 1). |

**Como fazer (proposta):** Timeline + Cinemachine do Unity, usando os modelos do jogo (cápsula de `pouso.py`,
terreno real, astronauta 3D). Falta modelar **só o interior da estação** (módulo da janela + corredor até a doca; o
exterior não aparece, Caio 11/12) e um fundo de Marte visto de órbita. Conceito aprovado da janela:
`design/estacao-orbital-v1/est_03_janela_interior.png` (com o personagem mais velho na v2). Os planos 5–7 podem reaproveitar a animação de descida da cápsula de suprimentos.

**Nome escolhido pelo jogador (Caio):** a voz por IA não consegue falar um nome qualquer, então **as vozes chamam pelo
indicativo** ("Pioneira"/"Pioneiro", conforme a voz escolhida) e o **nome aparece só no texto** (legendas do PAD,
crachá do traje, mensagens escritas).

## 2. Narradores (decidido: 3 vozes)

| Voz | Papel | Frequência | Característica |
|---|---|---|---|
| **IA do PAD** (nome a decidir, ex.: "ÍRIS") | Tutorial, alertas, comentários curtos ("Bateria do traje em 20%") | a maioria das falas | Calma, prática, um pouco de humor seco. Fala **ao vivo**. |
| **Controle da Missão** (1 pessoa fixa, ex.: a diretora da missão) | História, marcos, foguetes, notícias da Terra | ~1 mensagem por marco | **Mensagens gravadas**, nunca conversa: o rádio tem minutos de atraso (real). Isso justifica as falas serem poucas e não interativas. |
| **A própria astronauta / o próprio astronauta** | Momentos marcantes: 1º pôr do sol, 1ª noite, achar a Semente-0, ligar o aquecedor | **poucas vezes** (~10–15 falas no MVP) | Íntima, curta. Como o personagem tem voz, oferecer **voz feminina ou masculina** na criação do personagem (dobra só essas poucas falas). |

**Regra de ouro:** a narração **nunca trava o jogo** e **nunca repete**. Toda fala tem legenda e tudo que ela ensina
também fica escrito (objetivo na tela / PAD), para quem jogar sem som.

### Quantas falas (orçamento)
- MVP (~4 h): **~120–180 falas**, ~8–12 min de áudio por língua.
- Campanha completa: ~400–600 falas.
- Alertas da IA reaproveitáveis (energia baixa, O₂ baixo, tempestade chegando, inventário cheio): ~30 falas genéricas.

---

## 3. Línguas

**Voz (decidido):** inglês, português BR, espanhol, chinês simplificado.

**Só legenda (proposta):** alemão, francês, russo, japonês, coreano, polonês, turco, italiano → **12 línguas** no
total. São as mais compradas na Steam para jogos de fábrica/colônia. Começar com as 4 da voz e acrescentar o resto
perto do lançamento.

- **Escolha separada** no menu: *idioma do texto* e *idioma da voz*. Se o texto for alemão, a voz cai no inglês
  (ou na que o jogador escolher) com legenda em alemão.
- **Fontes:** chinês, japonês e coreano precisam de fonte com esses caracteres (ex.: Noto Sans CJK, licença OFL) —
  só carregar quando a língua estiver ativa (arquivo grande).

---

## 4. Como produzir (pipeline)

1. **Roteiro único** em uma planilha/tabela: `id`, `quem fala`, `gatilho` (evento do jogo), `texto PT-BR`, notas de
   tom. O PT-BR é a língua-fonte (é a sua).
2. **Tradução por IA** das colunas das outras línguas, com revisão humana pelo menos no inglês e espanhol.
3. **Voz por IA:** a mesma "voz" de cada personagem em todas as línguas (serviço de voz multilíngue), gerada por
   script a partir da tabela → um arquivo de áudio por `id` e língua (`VO/<língua>/<id>.ogg`).
4. **No jogo:** o evento chama a fala pelo `id`; o jogo toca o áudio da língua da voz e mostra a legenda da língua do
   texto. Sem áudio naquela língua → só legenda (o jogo nunca quebra por falta de arquivo).
5. **Cuidados com IA:**
   - Usar um serviço cuja licença permita **uso comercial** das vozes geradas, e nunca clonar a voz de uma pessoa real
     sem autorização escrita.
   - A **Steam exige declarar** conteúdo gerado por IA na página do jogo — declarar voz e tradução.
6. **A simulação não sabe de texto** (D5): ela só emite eventos ("primeira noite", "foguete chegou"); quem escolhe a
   fala é o Unity. No co-op, cada jogador ouve/lê na própria língua.

### Regras da legenda
- Nome de quem fala em cor própria (IA ciano, Terra âmbar, astronauta branco).
- No máximo **2 linhas**, ~42 caracteres por linha; fica na tela pelo tempo do áudio (mínimo ~1,5 s).
- Fundo escuro atrás do texto, com opacidade ajustável.
- Fila: se duas falas coincidirem, a segunda espera; alertas curtos da IA podem pular a fila.
- Histórico das mensagens da Terra **fica salvo no PAD** (aba de mensagens) para reouvir.

---

## 5. Menu de configurações (proposta)

Configurações são **do computador de cada jogador**, não da simulação nem do save (não entram no co-op).
Tudo muda na hora, com botão "Restaurar padrão" por aba.

### Jogo
- Idioma do texto · Idioma da voz
- Sensibilidade do mouse (e inverter eixo Y), campo de visão (FOV 70–100)
- Mostrar dicas do tutorial (sim/não) · Repetir tutorial
- Unidades (métrico; °C/°F)
- Salvamento automático (desligado / 5 / 10 / 15 min)
- Balanço da câmera ao andar (sim/reduzido/não)

### Áudio
- Volume geral, **voz**, música, efeitos, ambiente (vento/tempestade), interface
- Tocar falas da astronauta/do astronauta (sim/não) — para quem prefere personagem calado
- Som com a janela fora de foco (sim/não)

### Legendas e acessibilidade
- Legendas: ligadas / desligadas / **só sem voz** (quando a língua não tem voz)
- Tamanho da legenda (P/M/G/GG) · opacidade do fundo · nome de quem fala (sim/não)
- Legendas de sons importantes (ex.: "[alarme de tempestade]")
- Escala da interface (80–150%)
- Modo daltônico (cores das redes, canos e alertas) — o jogo usa ciano/âmbar/vermelho para estados
- Reduzir tremor e flashes (tempestade, eclipse)
- Segurar ou alternar para ações de segurar (coletar, montar)

### Gráficos
- Modo de tela (janela / tela cheia / sem borda), resolução, VSync, limite de FPS
- Predefinição: Baixo / Médio / Alto / Ultra (+ "Personalizado")
- Escala de renderização / upscaling
- Distância de visão do terreno, sombras, qualidade da névoa, densidade de pedras, partículas
- Brilho (tela de calibragem na primeira abertura)

### Controles
- Remapear todas as teclas (incluindo Q laser, E usar, Tab PAD, F, R, X)
- Suporte a controle (gamepad) — depois do MVP

---

## 6. Perguntas em aberto (para a próxima conversa)
1. Nome da IA do PAD, da diretora da missão, da agência e da missão (os daqui são provisórios).
3. O que a Semente-0 descobriu de verdade (o gancho final)?
4. Quais línguas só de legenda entram já na demo.
