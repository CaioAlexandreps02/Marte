# UI do tablet — abas Traje e Inventário (proposta, 10/12/2026)

> Base: D18 (tablet no antebraço, inventário por espaços com pilhas), D10 (traje leve: O₂ e energia), D12 (paleta).
> Referência principal: **PDA do Subnautica** (intuitivo, ícone primeiro, pouca coisa escrita).
> Status: **APROVADO em 10/12/2026 (D20)** — protótipo final em [prototipos/pad/pad.html](prototipos/pad/pad.html). Mudanças em relação ao texto abaixo: inventário com **24 espaços**, sem detalhe lateral nem filtros; módulos de carga aumentam a mesma grade (+6); abas Mapa e Construção completas.

## Princípios
- **Intuitivo, estilo Subnautica:** ícones grandes, texto mínimo, a informação aparece ao passar o mouse.
- **Abas separadas:** **Traje** e **Inventário** (mais Mapa e Construção, que já existem).
- **Leve:** nada de microgestão; alertas só quando importam (radiação só aparece em tempestade solar).

## Aba Inventário
- Grade de **12 espaços** (3×4) com pilhas (D18). Espaços extras aparecem **bloqueados** (cinza, cadeado,
  "Módulo de carga: +6") para mostrar que dá pra crescer.
- Cada espaço: **ícone grande**, **quantidade** no canto, **faixa de cor da categoria** (bruto, refinado, peça, amostra).
- **Passar o mouse** mostra um cartão: nome, quantidade (no espaço / no total / pilha máx.), uma **curiosidade real
  curta** e **"Usado em"**.
- **Arrastar e soltar** move, troca ou junta pilhas. **Clique direito** divide a pilha. **Arrastar para fora** do
  painel descarta no chão (vira pilha no mundo — sistema de "itens caem no chão" da simulação).
- Topo: contador de espaços (8/12), **filtros** por categoria e botão **Ordenar**.
- Rodapé discreto: "Compactador do traje: material prensado em cartuchos" (justificativa do D18).

## Aba Traje
- **Silhueta do traje** no centro, com **6 espaços de equipamento** ao redor: Capacete, Tanque de O₂, Bateria,
  Carga 1, Carga 2, Ferramenta (coletor a laser). Espaço vazio mostra o contorno do que cabe ali.
- Passar o mouse num equipamento: nome, nível, efeito ("+6 espaços", "+10 min de O₂").
- **Barras de estado:** O₂ (em **minutos restantes**), Energia (%), Carga (espaços usados). **Radiação** só aparece
  quando há tempestade solar. Cores: ciano normal, âmbar atenção, vermelho só crítico.

## Visual (D12)
Fundo escuro translúcido azulado, brancos/cinzas, ciano `#40D9FF`/`#8CF2FF`, azul UI `#2F8FD8`; âmbar `#FFC247` e
vermelho `#E5484D` só para alertas. Categorias: bruto = ocre `#B98657`, refinado = cinza claro `#D9DDE2`,
peça = azul `#2F8FD8`, amostra = verde-musgo `#728A52`.

## Implementação (depois da aprovação)
Unity UI Toolkit: `Unity/Assets/UI/Tablet/Tablet.uxml` + `Tablet.uss` + `TabletController.cs`. Dados (categoria,
descrição, "usado em") em `Data/items.json`. Equipamentos do traje e barras dependem da simulação (D5) — entram
primeiro como visual com valores de exemplo, ligados à simulação quando o traje existir (Fatia 3).

## Como testar no Unity (implementação de 10/12/2026)
1. Na raiz: `dotnet build` (copia a simulação e os `Data/*.json` novos para o Unity) e `dotnet test`.
2. Abrir o Unity; ver o **Console sem erros de compilação** (arquivos `Assets/Scripts/Game/TabletController*.cs`).
3. Se as imagens de `Assets/UI/Tablet/Images/` ficarem borradas: Texture Type continua **Default**, mas marcar
   *Compression = None* (ou High Quality) e *Generate Mip Maps* desligado. Não precisa ser Sprite.
4. Play → **Tab**: o PAD sobe do canto inferior esquerdo (~0,35 s); Tab/Esc fecham; **1–4** trocam de aba.
5. **F2** (itens de teste) → Inventário: ícones, quantidades, faixa de cor, contador "x/24", passar o mouse (cartão),
   arrastar (mover/trocar/juntar), clique direito (dividir), arrastar para fora (some do inventário — a pilha no chão
   ainda não aparece no mundo), **Ordenar**.
6. Traje: clicar em **Carga 1** com o módulo no inventário → grade vai a 30; Carga 2 → 36; tirar com item na última
   fileira → aviso; barras O₂/Energia (valores de exemplo) e Carga (real); linhas ligando os cartões ao traje.
7. Mapa: relevo, limite tracejado, marcos (sem cavernas), seta do jogador andando junto, 9 setores claros em volta da
   base, clicar num setor escuro → **Varrer setor** (2 min de jogo) → fica claro e mostra os marcos dele; roda = zoom.
8. Construção: categorias, cartões com custo (âmbar quando falta), "Colocar planta" → aviso "em breve".
