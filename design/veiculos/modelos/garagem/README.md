# Garagem de veículos (D27) — modelo v3

Gerador: `ferramentas/blender/garagem.py` (kit da base: `kit_comum.py`). Conceito: `design/veiculos/garagem-v1/`.

```
blender -b --python ferramentas/blender/garagem.py -- --render v3 --final --fbx
```

## Medidas (Blender → jogo, scale 1,6 como as outras peças da base)
- Casco: 8,5 × 11,2 m, 5,1 m de altura → **13,6 × 17,9 × 8,2 m** no jogo (antena até 6,5 → 10,4 m).
- Interior livre: 8,1 × 10,6 m, 4,1 m no centro → **13,0 × 17,0 m, 6,6 m**. Piso a 0,80 (igual ao domo).
- Porta de veículos: 3,6 × 3,45 m (chanfrada em cima) → **5,8 × 5,5 m**. Rampa de 3,2 m até o chão.
- Vagas: 2 pequenas de 2,9 m (4,6 m no jogo) em x = ±1,6, ou 1 grande no meio; trilhos na bitola dos pequenos,
  o par interno serve o pressurizado.
- Conferido com os veículos reais ÷ 1,6: rover pressurizado 4,06 × 9,07 × 5,06 m cabe com folga; rover aberto +
  minerador lado a lado.

## Objetos e empties
- `Shell`, `Interior`, `Glass` (vidros da cabine, M_Glass → transparente no Unity), `Legs` (pernas + rampa),
  `Hatch_A` (tampa da porta de pedestre; some quando encaixa).
- `VehicleDoor` (empty) → `VehicleDoor_L` (+X) / `VehicleDoor_R` (−X): abrir = deslizar cada folha 1,8 m pro lado dela.
- `ChargeArm_L` / `ChargeArm_R`: pivô no suporte da parede; `ChargePlug_L/R` na ponta do plugue.
- `Socket_A`: (2,0; −6,08; 1,85), +Z = −Y — mesmo colar/flange/PORT_Z dos corredores. `Socket_Floor` na origem.
- `Socket_Power` (D40): tomada de energia, caixa externa na parede +X (4,55; −2,0; 1,47), +Z = +X.
- `Bay_L`, `Bay_R`, `Bay_Large`: origem do veículo estacionado (no piso, frente = −Y, de frente pro fundo).

## Renders (v1 → v3)
`vN_externa` (3/4 ligada à base), `vN_externa_fundo` (v2+), `vN_interior_grande`, `vN_interior_pequenos`,
`vN_interior_fundo` (cabine e porta de pedestre), `vN_corte`. v1/v2 com 48 amostras, v3 com 192.

## Ficou de fora
- Névoa/poeira dos jatos, luzes-guia animadas e a sequência de acoplamento (Unity).
- Os braços alcançam a lateral dos pequenos; para o pressurizado (no meio) precisam esticar na animação.
- Cantos arredondados das vagas e a cabine com janela grande na parede lateral, como no conceito (aqui fica no
  canto do fundo).
- O colar de acoplamento do rover pressurizado continua no modelo dele (backlog da D27).
