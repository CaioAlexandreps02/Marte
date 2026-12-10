# Revisão de escopo e ordem — 27/09/2026

> Pedido do Caio: comparar o que foi feito com o que os documentos de planejamento mandavam (em especial o estudo de
> "como fazer um jogo com IA"), ver se saímos do escopo, se a ordem de implementação está certa e se falta algo no
> planejamento. Base: CONHECIMENTO.md (§2, §3), referencias/projeto-jogo-marte-mcp.md (§9, §11), DECISOES D1–D20,
> ROADMAP, HISTORICO, design/*.md, e pesquisa externa (fontes no fim).

## 1. Resposta curta
- **Não saímos do jogo.** Conceito, pilares (D9), MVP (D13) e a arquitetura pronta para co-op (D5) continuam valendo
  e o código segue a D5 à risca (simulação separada, comandos, tick fixo, testes, dados em `Data/`).
- **Saímos da ordem.** O estudo dizia: *mecânica antes da arte*, *terreno/ambientação só depois dos sistemas centrais*
  e *nunca pular pra frente antes de validar o passo anterior*. Fizemos terreno grande (≈2 dias) e personagem 3D
  animado **antes** de o loop principal existir. **Até hoje não dá para colocar uma máquina no jogo.** O pilar 2
  ("fábricas que você vê e entende") e o core loop da D11 (coletar → construir → conectar → ver funcionando) ainda
  não foram jogados.
- **O escopo de conteúdo cresceu muito** (mapa, materiais, lista de desejos), mas está registrado como desejo, não
  como código. O risco é futuro: tentar encher tudo isso antes do MVP.
- **Dá para seguir**, sem refazer nada. O próximo passo do ROADMAP (construção → máquinas → salvar) é exatamente o
  loop principal. O que falta é **travar a ordem** e fazer 5 coisas pequenas antes (seção 5).

## 2. O que seguiu o plano
| Recomendação do estudo | Situação |
|---|---|
| Decidir cedo as "portas de mão única" (câmera, engine, co-op, mundo, pilares, MVP) | ✅ D1–D9, D13 no primeiro dia |
| Arquitetura de co-op desde o 1º código | ✅ D5 seguida; 35 testes; comandos; save |
| Valores separados do código | ✅ tudo em `Data/` |
| Protótipo com cubos para mecânica | ✅ nós, coletor, máquinas planejadas em cubos |
| Atacar primeiro o que dá mais medo (Stefan) | ✅ terreno real era o maior risco técnico — resolvido |
| Registro por sessão / "ritual de fim de dia" | ✅ HISTORICO, ROADMAP, DECISOES atualizados |
| CLAUDE.md curto (< 250 linhas) | ✅ 66 linhas |
| Ferramentas de debug cedo | 🔶 só F2 (itens); falta o resto |

## 3. Onde desviamos
### 3.1 Ordem (o desvio principal)
| Plano (projeto-jogo-marte-mcp §9 e D13) | O que aconteceu |
|---|---|
| 1. Greybox: andar, interagir, construir com caixas | andar ✅ · coletar ✅ · **construir ❌** |
| 2. Sistemas centrais (inventário, construção com snap) | inventário ✅ · **construção ❌** |
| 3. Terreno e ambientação — *só depois do passo 2* | feito **antes**: 28×25 km, streaming, stamps, mesas, marcos |
| 4. Conteúdo visual (personagem etc.) | feito **antes**: astronauta 3D, rig, 31 animações, corpo inteiro em 1ª pessoa com IK |
| D7 original: "só braços + ferramenta → evita animação de corpo inteiro" | revisto para corpo inteiro (mais custo agora e sempre) |

Nada disso é desperdício — terreno e personagem seriam necessários de qualquer jeito, e o terreno era o maior medo.
Mas o custo foi **tempo sem validar a diversão**, que é justamente o que o estudo mandava provar primeiro
("se parece bonito antes de jogar bem, o erro fica mais caro de apagar").

### 3.2 Crescimento de escopo (registrado, ainda não no código)
- **Mapa:** 5 km → 8×8 → 16×16 → 25×25 → **28×25 km (~337 km² jogáveis, ~7× o Satisfactory)** para um dev solo. O
  D13 dizia "região inicial ~2×2 km". Encher 337 km² de coisa interessante é trabalho de anos; a D8 já aceita que
  o mapa grande é "espaço de construção", o que ajuda — manter isso.
- **Materiais:** catálogo com 70+ materiais; lista de desejos "quase tudo do Surviving Mars" + fábrica do
  Satisfactory + trens, drones, terraformação com 4 medidores, exportação, suprimentos da Terra, pesquisa.
  É visão de jogo completo, ótimo como norte; perigoso se virar backlog do MVP.
- **Vai-e-volta de decisões** (normal em descoberta, caro com IA porque cada mudança reescreve código):
  D7 braços → corpo inteiro; regolito: nós → qualquer chão → depósitos; construção: grade → **posição livre**
  (vai reescrever a simulação da fábrica). Lição: **fechar o design de um sistema antes de codar**, não durante.

### 3.3 Método de trabalho com IA (o que o estudo recomendava e não fizemos)
- **Spec-Driven Development** (§11): spec curta com **critérios de aceite testáveis** antes do código; revisar o
  plano antes de implementar. Temos documentos de design, mas várias features saíram direto da conversa e foram
  ajustadas por tentativa (ex.: braços iterados por screenshot).
- **Hooks automáticos** (build/testes rodando sozinhos) — não existem; roda-se à mão.
- **Playtest muito frequente pelo Caio** (o Stefan jogou ~200 vezes). Várias coisas recentes só foram testadas por
  mim com screenshot (mapa, satélite, destino, corpo inteiro). O MCP do Unity cai quando o editor fecha.
- **Git desde o dia 1** — existe, mas há **muito trabalho sem commit** (coleta, personagem, animações, mapa, receitas).

## 4. O que falta no planejamento (visão de produção de jogo)
| Item | Por que importa | Quando |
|---|---|---|
| **Textos do jogo fora do código (localização)** | Hoje as frases em PT-BR estão no C#/UXML. O Steam vende muito em inglês; tirar os textos para uma tabela é barato **agora** e caro depois (quase uma porta de mão única) | Agora, antes de mais UI |
| **Metas de desempenho** | Mapa enorme + fábrica + corpo animado numa GTX 1660. Sem meta (ex.: 60 fps em 1080p na GTX 1660) não se sabe quando algo é "pesado demais" | Definir agora, medir a cada fatia |
| **Menu de depuração** | Acelerar tempo, dar itens, teleportar, varrer setor — o estudo pede cedo; acelera todo teste | Junto com a construção |
| **Objetivos / onboarding** | D11 tem "objetivos de missão"; nada planejado para a Fatia 1. A demo precisa guiar o jogador nos 10 primeiros minutos | Fatia 1 ou 2 |
| **Menus básicos** | Menu principal, pausa, opções (sensibilidade, teclas, gráficos) — não aparecem no ROADMAP | Antes de qualquer playtest externo |
| **Art bible** | Pendente desde D12; o personagem foi feito sem ela (seguiu a paleta, ok). Precisa antes das máquinas 3D | Antes da Fatia 6 |
| **Trilha de marketing** | É a vantagem do Caio: nome, página Steam cedo, devlog (o próprio dev com IA é conteúdo). Não tem data no ROADMAP | Paralelo, começar leve já |
| **Versão de save** | Itens salvos por índice; quando o save for de verdade, precisa de número de versão para migrar | Com o salvar/carregar |
| **Áudio** | Nada planejado (normal agora) | Depois do MVP jogável |
| **Consolidação dos documentos** | D8 virou histórico longo; ROADMAP tem Fase 2 repetindo a Fatia 1; decisões fora de ordem (D15–D17 depois da D19). Um **resumo de 1 página** do jogo ajudaria a manter a "estrela-guia" | Próximo ritual de fim de sessão |

## 5. Recomendação: o que fazer antes de seguir
1. **Commit + Git LFS agora** (arquivos pesados: .blend, texturas, FBX, animações).
2. **Travar a ordem até o fim da Fatia 1:** construção → máquinas → base inicial → salvar. **Nada de arte,
   mapa ou polimento novo** até o Caio jogar a fábrica. Ideias novas vão para uma lista "depois" (estacionamento),
   não para o código.
3. **Construção como primeira spec de verdade** (`design/construcao-v0.md`): posição livre + ajudas de alinhamento,
   tubos por ligação, custos, desmontar, base que desce até o chão — **com critérios de aceite** — aprovada antes de
   codar, porque reescreve a simulação da fábrica.
4. **Checkpoint de playtest do Caio** ao fim de cada passo (10–15 min jogando + anotações), com o Unity aberto para o
   MCP funcionar.
5. **Infra pequena:** hook que roda `dotnet build`/`dotnet test`; decidir já tirar os textos do código; meta de fps;
   menu de depuração junto com a construção.

Em paralelo (Caio, sem código): nome do jogo, art bible, plano leve de marketing.

## Fontes externas
- Scope creep em indies (>70% citam escopo grande como causa de atraso/abandono): https://www.wayline.io/blog/scope-creep-indie-games-avoiding-development-hell
- Vertical slice contra feature creep: https://indiebandits.com/2023/02/13/why-your-indie-game-needs-a-vertical-slice/ · https://game-developers.org/game-development-vertical-slice
- "Find the fun" / prototipar antes de arte ("se parece bonito antes de jogar bem…"): https://dev.to/sam_novak_574b07811e18495/game-prototyping-how-to-find-the-fun-before-you-build-the-wrong-thing-4m7 · https://gdkeys.com/game-development-process/
- IA acelera construir, não decidir (diversão e escopo continuam sendo do dev): https://www.strayspark.studio/blog/solo-dev-ai-stack-2026-ship-game-without-team
- Demo jogável para provar a diversão primeiro: https://game-developers.org/unity-playable-demo-why-indie-devs-should-prove-fun-first
