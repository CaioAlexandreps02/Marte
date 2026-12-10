# Análise do vídeo — "Como estou criando um jogo com 100% IA — meu setup completo"

> Análise feita em 06/10/2026 a partir da legenda automática (pt) + 79 quadros do vídeo (1 a cada 10 s, 720p).
> Transcrição: [transcricao-video-CLVkEuDxs9g.txt](transcricao-video-CLVkEuDxs9g.txt).

## 1. Ficha do vídeo

| | |
|---|---|
| **Título** | Como estou criando um jogo com 100% IA — meu setup completo |
| **Canal** | Douglas \| Vibe Coding Everywhere (Instagram `@ifdouglas`) |
| **Link** | https://youtu.be/CLVkEuDxs9g |
| **Data** | 01/10/2026 |
| **Duração** | 13:08 |
| **Números (06/10/2026)** | 10.275 views · 232 likes |
| **Idioma** | Português (BR) |
| **Série** | 1º tutorial de uma série; o próximo é sobre consistência do personagem |

**Capítulos (da descrição):** 00:00 Neste vídeo · 00:16 Um jogo feito com IA · 00:44 As ferramentas que eu uso ·
02:23 Por que uso os aplicativos desktop · 03:43 Criando e organizando o projeto · 05:33 Instruções personalizadas ·
06:47 Modelos e nível de raciocínio · 07:45 Permissões de acesso · 09:10 Artes e consistência do personagem ·
10:20 Automatizando tarefas repetitivas · 12:39 Próximo vídeo.

**Patrocínio / viés:** nenhum patrocínio declarado, nenhum link de afiliado, não vende curso neste vídeo (só pede
inscrição e divulga o Instagram). O viés é o do formato: vídeo **introdutório, para iniciante**, com o gancho
"100% IA". Não há comparação, medição nem demonstração de problema — é "o que eu uso e como deixo configurado".

**Aviso de expectativa:** o vídeo **não fala de Unity, terreno, MicroSplat, MCP, shaders, cavernas nem logística**.
É sobre o ambiente de trabalho com os agentes. O que serve pra nós é fluxo de trabalho; a parte mais rica
está **na tela** (o que o Claude dele responde), não na narração.

## 2. O que é mostrado

- **O jogo dele:** "Age of AI" (título da janela: `Age of AI - Brasil contínuo / Amazonas`). Sobrevivência
  **vista de cima** (2D/2,5D com personagem 3D), na Amazônia: cabana, fogueira, torre, coleta de água, nadar,
  machado, arco, armas (há uma conversa "Add M4 HUD wea…"), insetos, ciclo de dia/noite com clima.
- **Engine: Godot 4.7.2** — ele não fala, mas aparece na tela: `build-tools/godot-4.7.2/Godot_v4.7.2-stable_win64.exe
  --main-pack build/windows/AgeOfAI.pck`, arquivos `res://scripts/*.gd.remap`, `.godot/`. Sem editor aberto em
  nenhum momento: tudo por texto + build.
- **Stack de IA (só duas ferramentas, 12:40):**
  - **ChatGPT desktop (aba Codex)** — modelo **GPT-6 Astra, effort High**. Usado para **arte** (ImageGen embutido)
    e um pouco de código.
  - **Claude desktop (Claude Code)** — **Opus 5.5, effort High**, plano Max. Usado para **código**.
  - Windows. Sem MCP de engine, sem Blender MCP visível (o Claude cita "Blender's own hair system", então ele
    gera/ajusta malha via Blender por script).
- **Repositório:** `github.com/ifdouglas/Age-of-AI`, branch `main`, +78.914 / −1.820 linhas no painel.
  Pack do jogo: **716–726 MB**.

## 3. Dicas e técnicas (todas, com tempo)

1. **(00:44–01:20) Uma IA por papel.** ChatGPT para imagens (ImageGen), Claude para código. Não tenta fazer
   tudo com uma só.
2. **(02:23–03:40) Aplicativo desktop em vez do terminal.** Motivo: organizar por projeto, acompanhar várias
   sessões rodando, navegador + terminal + visualizador de imagem + painel de arquivos alterados no mesmo lugar.
   Ele já usou muito o terminal e migrou.
3. **(03:43–05:30) Uma pasta = um projeto, e toda conversa começa dentro dela.** Ele chama de "o mais importante":
   conferir, antes de cada conversa nova, se a pasta do projeto está selecionada, porque é ela que vira o contexto.
   Na tela: "Create project" no Codex; no Claude, diálogo "Trust this workspace?" e os seletores
   `Local · <pasta> · main · worktree`.
4. **(tela, 01:30 e 02:30) Uma conversa por funcionalidade, com as importantes fixadas.** Não é dito, mas é o
   padrão dele. Claude, fixadas: *Game performance optimization, Character hand animation while walking, Tower zone
   character lighting, Initial Spawn, Controls, Tower, Hairs, User-customizable Study, Run It All*. Recentes:
   *Knocking screen and raising hands, Bow tensioned sound, Rock carrying animations, Code review feedback,
   Building radius resource detection, Rain cleaning ashes, Insects light blinking behavior, Hydrolamp, Sentinel
   alarm delay before hit, Inventory drag-and-drop polish…* Codex: *Brazil Assets, Premium HUD, Character Artworks,
   Vehicle, Landmarks, Develop landmark…, TODO: Walk Improve…, SFX Enemies*.
   → Tarefas **pequenas e nomeadas**, e conversas separadas para "estudo" (`Hair Study`) e para "revisão" (`Code review feedback`).
5. **(tela) Uma conversa só para build/integração: "Run It All".** É onde ele junta o trabalho das outras sessões
   ("lets gather all todays sessions, build and run on windows") e testa.
6. **(05:33–06:45) Instruções personalizadas globais em branco.** Mostra `Settings → Account → Instructions for
   Claude` vazio e `Settings → Personalization → Custom instructions` (Codex) vazio; "Enable Codex memories"
   desligado. Motivo: **a cada modelo novo ele tinha que revisar as instruções**, porque uns modelos seguem de
   forma mais literal que outros. Prefere o comportamento padrão e ajusta na conversa.
   ⚠️ Ele fala das instruções **globais do app**. A própria tela do Codex diz "Repository instructions may also
   apply" — ou seja, instruções do repositório (nosso `CLAUDE.md`) são outra coisa. Ver seção 5.
7. **(06:47–07:40) Effort "High" fixo nos dois.** Pelos testes dele é o melhor equilíbrio entre inteligência e
   gasto de tokens; não fica trocando.
8. **(07:00–07:20) Não trocar de modelo no meio do projeto.** Saiu o GPT-6.1 Sol e ele continua no GPT-6 Astra
   ("não mexo em time que está ganhando"); testa modelo novo em **outro** projeto. Menu na tela: GPT-6.1 Sol,
   GPT-6 Astra ✓, GPT-6 Sol, GPT-6 Luna, GPT-5.6 Sol/Terra/Luna, GPT-5.5.
9. **(07:45–09:05) Permissão total.** Codex em **"Full access"** (as opções na tela: *Ask for approval · Approve
   for me · Full access — "Unrestricted access to the internet and any file on your computer"*). Claude em modo
   **"Auto"** com **"Bypass permissions"** habilitado (opções: *Auto · Manual · Accept edits · Plan · Bypass
   permissions*). Justificativa dele: "meu PC não tem nada de importante". Quem quiser acompanhar deve usar as
   opções de cima.
10. **(tela, 10:30–11:20) Mesmo com acesso total, o commit é por pedido.** O Claude dele encerra com
    "*N changed files are waiting to go to GitHub; say "push" when you want them committed*" (194, depois 240
    arquivos) e ele digita `push`. Antes do push o Claude declara: "*files settled, world compiles, no oversized
    files and no secrets*" e "*Checking what it is so the commit message is accurate*".
11. **(tela) Checagem automática antes de dizer "pronto".** Em toda build o Claude relata: "*Confirmed the world
    compiled with no errors; the Admin test passed 43/43*" e "*Ran the pack from outside the project folder: it
    loaded the full world with no errors, including 414 insects and the 3D character*". Ou seja: compila + suíte
    de testes + **teste de fumaça do jogo empacotado, rodado fora da pasta do projeto** (pega caminho absoluto e
    arquivo que ficou fora do pacote).
12. **(tela) Changelog por build.** Cada resposta de build traz "**New in this build**" em linguagem de jogador
    (ex.: "Minimap v3: …", "Alerts v2: …", "Construction stages with art: the chest and the water collector each
    get six painted build stages as you hammer"). Serve de roteiro pro playtest.
13. **(tela) Várias sessões em paralelo no mesmo repositório.** O Claude avisa: "*Waited for another session to
    finish saving…*", "*The second game window open now is another session's Colmeia test; leave it*",
    "*still one project folder and one branch, with every session saving straight into it*". Funciona, mas o próprio
    relatório mostra que uma sessão precisa esperar a outra — existe a opção `worktree` e ele não usa.
14. **(09:10–10:20) Arte de personagem em "folhas de estudo".** Todas geradas no ChatGPT: folhas com título e
    painéis numerados — `WATER BOTTLE / COLLECT & CARRY` (01 Open, 02 Collect, 03 Lift & close, 04 Carry),
    `WATER BOTTLE / REFILL`, `SWIMMING / MOVEMENT STUDY`, `AXE / HOLD & MOVE`, `AXE / PRIMARY ATTACK`,
    `BOW / HOLD & MOVE`, `OPEN WORLD / DISCOVERABLE OUTFITS` (4 roupas), `HAIR / CHARACTER OPTIONS`. O mesmo
    personagem em todas. **Como** ele mantém a consistência fica para o próximo vídeo.
15. **(tela, 10:00) Prompt salvo junto da arte.** Pasta `art-source/<estudo>-v1/` com `collect-prompt.txt`,
    `refill-prompt.txt`, `device-prompt.txt`, `wear-prompt.txt` e um `README.md`; o Codex escreve "*Prompts and
    notes saved alongside the artwork*". A arte fica reproduzível e versionada (`-v1`).
16. **(09:20) Gerar vários testes e só depois decidir o que entra.** "Faço vários testes e depois coloco no jogo
    ou não, depende se faz sentido."
17. **(10:20–12:35) Automatizar o pedido repetido — a dica principal.** Ele digitava "build and run on windows"
    toda hora. Pediu ao Claude um script; virou **`Build-And-Play.cmd`** (reexporta o pack e abre o jogo) e
    **`Play-Build.cmd`** (abre o último pack sem rebuildar). Agora roda no terminal embutido, sem gastar turno do
    agente. Regra geral dele: **percebeu repetição → vira script ou skill**. E se não souber rodar: perguntar ao
    próprio agente "como eu rodo isso?".
18. **(tela, 00:20) Ferramentas de debug dentro do jogo.** HUD mostra `Ins ADMIN` (painel admin; scripts
    `admin_panel.gd`, `admin_mode.gd`, `admin_map_teleport.gd`), relógio "REAL 10:27" ao lado do relógio do jogo,
    e rodapé "2080×1300 · 127 FPS". Existe uma flag de linha de comando `--m4study=1` e uma "full preview flag"
    para abrir o jogo direto num cenário de teste.
19. **(tela) Reuso de UI entre sistemas.** Do changelog: "Shortcut style standardized" (tecla única = letra
    amarela; tecla com nome = keycap contornado), alertas e minimapa com os mesmos cantos cortados das cartas do
    "Atlas". Um padrão visual decidido uma vez e aplicado em tudo.

## 4. Ferramentas, assets e licenças

| Item | Uso no vídeo | Preço/licença dito | Atenção para jogo comercial |
|---|---|---|---|
| ChatGPT desktop / Codex (GPT-6 Astra High) | Arte (ImageGen) e código | Não diz plano nem preço | — |
| Claude desktop / Claude Code (Opus 5.5 High) | Código | Não diz; a tela mostra "Max" | — |
| ImageGen (embutido no ChatGPT) | Todas as artworks | Não diz | **Arte gerada por IA:** a Steam pede declaração de conteúdo gerado por IA no formulário da loja, e a proteção autoral de imagem 100% gerada é fraca/incerta. Conferir as regras atuais antes da página na Steam. Vale para nós em qualquer arte gerada (inclusive `referencias/estilo/`, se virar arte final). |
| Godot 4.7.2 | Engine (só visível na tela) | Não diz (Godot é MIT) | Não se aplica: D6 fixou Unity 6.3. |
| Blender | Citado pelo Claude dele (cabelo 3D) | Não diz (GPL, não afeta os arquivos gerados) | — |
| StreamBeats (Harris Heller) | Música **do vídeo** | Crédito na descrição | Irrelevante pro jogo. |

Nenhum plugin, asset pago ou MCP é citado. **Nenhuma armadilha de licença nova** além da questão de arte por IA.

## 5. O que isso muda ou confirma no nosso projeto

### Aplicar agora
- **Script de um comando para o que a gente pede sempre (dica 17).** Hoje a regra "Antes de concluir uma tarefa"
  do `CLAUDE.md` (`dotnet build` + `dotnet test`) é executada pelo agente a cada tarefa, e a regeneração do terreno
  (`ferramentas/terreno/` → `Marte → Terrain → Import Jezero` → `Setup World…`) é uma sequência manual que está
  pendente justamente na Fase 1 ("falta regenerar tiles + reimportar no Unity"). Dois scripts na raiz resolvem:
  um de verificação (build + test) e um de terreno (pipeline Python + import no Unity em batchmode).
- **Checagem antes de push no padrão dele (dica 10).** Acrescentar à nossa regra de Git: antes de propor commit,
  conferir **arquivos grandes** (`*.raw`, `*.tif`, `*.npy`, tiles — já são regra nossa em "Dados de terreno") e
  **segredos**. Hoje a regra existe, mas não é checada por comando.
- **"Run It All" (dica 5) + changelog por build (dica 12).** Encaixa no nosso `HISTORICO.md` (atualizado ao fim de
  cada sessão): fechar a sessão com "o que mudou, em linguagem de jogador" e o que testar. Sem arquivo novo.
- **Prompt junto da arte (dica 15).** As 7 imagens de `referencias/estilo/` (D12) deveriam ter o prompt salvo ao
  lado; sem isso a paleta/estilo não é reproduzível quando chegar o art bible (ROADMAP, sessão 7).

### Aplicar depois
- **Teste de fumaça do jogo empacotado, fora da pasta do projeto (dica 11)** → quando existir build jogável
  (Fase 2 em diante; obrigatório antes da demo da D13). No nosso caso tem um risco específico: tiles, horizonte e
  fundo são **gerados e ficam fora do Git** — é exatamente o tipo de coisa que funciona no editor e some no build.
- **`Build-And-Play` / `Play-Build` para o Unity** (via `unity` CLI em batchmode) → Fase 2, quando o playtest
  frequente começar (bate com "playtest ~200 vezes" do vídeo do Stefan, CONHECIMENTO 3.1).
- **Painel admin e flags de cenário (dica 18)** → Fase 2: teleporte para marcos (D15), dar itens, acelerar o tick,
  FPS na tela. Confirma "ferramentas de debug cedo" (CONHECIMENTO 3.1). Já temos o "voo de teste" da Fase 1.
  O FPS visível ajuda no item "teste de desempenho do streaming em movimento" (Fase 1).
- **Folhas de estudo de arte (dica 14)** → Fase 7 / art bible (D12). Para nós o equivalente não é personagem
  (D7: 1ª pessoa, só braços + ferramenta), e sim **folhas de máquina** (forno de redução, MOXIE, Sabatier,
  sinterizadora, montadora — D17), **estágios de construção** (o "six painted build stages" dele casa com o nosso
  sistema de planta/holograma, D17 bloco 4) e **cápsula/tubo** em 3 níveis. O próximo vídeo dele (consistência)
  é o que pode valer para isso.
- **Padrão único de UI (dica 19)** → HUD do traje (Fase 4): decidir uma vez o estilo de tecla/alerta e reaplicar.
- **Worktree por sessão (dica 13)** → só se passarmos a rodar sessões paralelas. Com arquivos binários do Unity
  (`.unity`, `.prefab`) duas sessões na mesma pasta é mais arriscado do que no Godot dele (cenas em texto).

### Confirma o que já fazemos
- Uma pasta por projeto com contexto no repositório (`CLAUDE.md`, `DECISOES.md`, `ROADMAP.md`, `HISTORICO.md`).
- Opus 5.5 para código; não trocar de ferramenta no meio — mesma lógica de "versão fixa do Unity" (D6/D8).
- Commit só com pedido explícito (regra do `CLAUDE.md`): **até ele, com acesso total, trabalha assim**.
- Testes automáticos antes de concluir (nossos 7 testes NUnit em `Simulation.Tests/`; ele tem 43).
- Mecânica e ferramentas antes da arte final (D13: cubos → arte básica).

### Não se aplica
- Godot, jogo 2D visto de cima, personagem em 3ª pessoa com roupas/cabelos (D1, D6, D7).
- ChatGPT/Codex como segunda ferramenta: não precisamos para código; para imagem, só quando chegar a Fase 7.
- Criar pasta/projeto do zero (03:43): já passamos dessa etapa.
- Nada no vídeo sobre terreno real, MicroSplat, cavernas/Terrain Holes, tubos de cápsulas ou MCP do Unity.

### Conflita com decisão
- **Permissão total / "Bypass permissions" (dica 9).** A justificativa dele é "meu PC não tem nada de
  importante". Os nossos têm: chaves SSH de várias contas (o `CLAUDE.md` descreve `id_ed25519_caio`,
  `id_ed25519`, `vpt_github_new`), `.env.local` com service role key de outros projetos, e a regra "nunca commitar
  ou dar push sem aprovação". **Não adotar.** O ganho real dele (não ficar aprovando leitura/edição) se consegue
  com o modo que aceita edições + lista de comandos liberados, sem abrir o resto.
- **Instruções em branco (dica 6).** Não vale para o `CLAUDE.md` do repositório: é ele que guarda as regras de
  arquitetura da D5 (simulação sem `UnityEngine`, comandos, tick fixo, determinismo), sem as quais cada sessão
  puxaria o jogo pra um lado (CONHECIMENTO 2). **O que aproveitar do argumento:** instrução deve ser **fato do
  projeto**, não ajuste de comportamento do modelo, e precisa ser **relida quando o modelo muda**.
- **Armas (M4, arco, machado como ataque).** Só registro: bate com o "não é" da D9 (sem combate). Nada a trazer.
- **"100% IA" na arte.** Não é decisão fechada nossa, mas a D8 trata licença com rigor (só CC0) e a D12 pede
  direção de arte autoral. Arte final 100% gerada precisa da checagem da seção 4 antes de virar plano.

## 6. Ações sugeridas (por prioridade)

1. **Script de verificação** na raiz (`dotnet build` + `dotnet test` + checagem de arquivo grande/segredo no que
   está para commit) e citar no `CLAUDE.md` em "Antes de concluir uma tarefa". ~10 linhas.
2. **Script do terreno** de ponta a ponta (pipeline Python → import no Unity) — destrava o item 🔶 da Fase 1 que
   depende de lembrar a sequência no PC Xeon.
3. **Salvar os prompts** das imagens de `referencias/estilo/` ao lado delas (se ainda existirem no histórico).
4. Fechar cada sessão com **"novo nesta sessão / o que testar"** no `HISTORICO.md`.
5. Na Fase 2: **painel admin** (teleporte para marcos, itens, tick) + **build e teste de fumaça fora do projeto**.
6. **Assistir o próximo vídeo** da série (consistência de personagem) só quando a Fase 7 estiver perto.
7. Antes da página na Steam: **conferir a regra de declaração de conteúdo gerado por IA**.

## 7. Ressalvas

- **Legenda automática** com muitos erros: "chat ept/apt/épt" = ChatGPT; "cloud/clod/clot" = Claude; "Astra/ASA/Astra 6"
  = GPT-6 Astra; "Sol 6.1" = GPT-6.1 Sol; "Rai/R" = High; "image j" = ImageGen; "duas/12 as" = "duas IAs". Os
  nomes de modelo desta análise foram conferidos **na tela** (quadros de 07:10 e 08:10), não na legenda.
- A legenda diz "opus 5" em 02:47 e "5.5" depois; a tela mostra **Opus 5.5 · High**.
- **Godot 4.7.2, nome do repositório, contagem de testes (43/43), tamanho do pack e nomes das conversas** vêm só
  dos quadros; ele não comenta nada disso. Leitura de texto pequeno em 720p — pode haver erro de letra.
- Quadros a cada 10 s: algo que apareceu por menos tempo pode ter ficado de fora.
- O **método de consistência do personagem não é explicado** neste vídeo (fica para o próximo).
- Preços e planos: **nenhum** é dito. A regra da Steam sobre IA e a situação autoral de arte gerada estão
  citadas de memória, não foram verificadas nesta análise.
- A legenda em inglês não baixou (HTTP 429); foi usada a original em português, que é a fala real.
