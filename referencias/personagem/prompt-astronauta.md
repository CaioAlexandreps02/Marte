# Prompt — astronauta do jogador (imagem → Meshy)

Objetivo: imagem de origem para gerar o personagem 3D no Meshy (image-to-3D → auto-rig humanoide → animações → FBX
para o Unity). Estilo D12 (semi-realista estilizado, Subnautica / Planet Crafter), traje leve (D10), tablet no antebraço
esquerdo (D18). Ferramentas (coletor, tablet) **não** vão na imagem: viram modelos separados.

## 0. Prompt único (frente primeiro, depois lados e costas a partir dela)

Para geradores em conversa (ChatGPT, Gemini etc.). Gera 4 imagens separadas, na ordem.

```
I need 4 separate images of the SAME character, to be used as input for an image-to-3D tool (Meshy) that will build,
rig and animate a game character. Generate them one at a time, in this order:

1. FRONT view — generate this first. It is the master reference.
2. LEFT side view (character facing left, 90-degree profile) — based strictly on image 1.
3. RIGHT side view (character facing right, 90-degree profile) — based strictly on image 1.
4. BACK view — based strictly on image 1.

Images 2, 3 and 4 must be the exact same character as image 1: same suit design, proportions, colors, panel lines,
light strips, helmet, backpack, gloves, boots and dust. Only the camera rotates around the character; the character does
not move or change pose. Same scale, same framing, same ground line, same background and same lighting in all 4 images.

CHARACTER
Full-body near-future Mars explorer in a lightweight EVA spacesuit, stylized semi-realistic 3D game character, in the
art style of Subnautica and The Planet Crafter.
- Suit: sleek, practical, slightly bulky but athletic silhouette; off-white and light grey panels (#F2F3F5, #D9DDE2,
  #A3AAB2) with dark graphite joints and soft fabric folds at shoulders, elbows and knees (#5E6670).
- Thick padded gloves with clearly separated fingers; sturdy grey boots.
- Thin glowing cyan light strips (#40D9FF, #8CF2FF) on the chest, upper arms and helmet sides.
- Compact backpack life-support unit, flat and close to the back, with simple readable details (visible in the side
  and back views).
- Rounded helmet with a large clear visor showing a neutral face, small cyan lamp on each side.
- A thin flat armored plate on top of the LEFT forearm (mounting bracket for a wrist tablet), no device attached. Keep
  it on the left forearm in every view.
- Simple readable shapes, clean bevels, matte and slightly worn materials, a bit of reddish Mars dust on boots and knees.

POSE (identical in all 4 images)
Symmetrical A-pose: standing straight, arms held away from the body at about 45 degrees, palms facing down, fingers
slightly spread, feet shoulder-width apart. Nothing held in the hands.

FRAMING AND STYLE
Orthographic-like camera at chest height, no perspective distortion. Whole body visible from helmet to boots, centered,
not cropped. Plain light grey studio background, soft even lighting, no strong shadows.

AVOID
Different pose between views, arms touching the body, holding objects, weapons, crossed arms, dynamic pose, cropped
head or feet, dark background, heavy shadows, motion blur, text, watermark, logo, multiple characters in one image,
cape, loose cables, floating parts, photorealistic skin.
```

## 1. Prompt principal (vista frontal)

```
Full-body character concept of a near-future Mars explorer in a lightweight EVA spacesuit, stylized semi-realistic
3D game character, in the art style of Subnautica and The Planet Crafter. Front view, symmetrical A-pose: standing
straight, arms held away from the body at about 45 degrees, palms facing down, fingers slightly spread, feet
shoulder-width apart. Clean orthographic-like view, whole body visible from head to boots, centered.

Suit: sleek, practical, slightly bulky but athletic silhouette; off-white and light grey panels (#F2F3F5, #D9DDE2,
#A3AAB2) with dark graphite joints and soft fabric folds at shoulders, elbows and knees (#5E6670); thick padded gloves
with clearly separated fingers; sturdy grey boots. Thin glowing cyan light strips (#40D9FF, #8CF2FF) on the chest,
upper arms and helmet sides. Compact backpack life-support unit, flat and close to the back. Rounded helmet with a
large clear visor showing a neutral face, small cyan lamp on each side. A thin flat armored plate on top of the left
forearm (mounting bracket for a wrist tablet), no device attached.

Simple readable shapes, clean bevels, matte and slightly worn materials, a bit of reddish Mars dust on boots and knees.
Plain light grey studio background, soft even lighting, no strong shadows. No text, no logos, no weapons, nothing held
in the hands.
```

## 2. Folha de vistas (opcional — Meshy aceita várias imagens)

Mesmo prompt, trocando a primeira linha da pose por:

```
Character turnaround sheet: front view, side view and back view of the same character side by side, same scale,
same A-pose, aligned on the same ground line, plain light grey background.
```

## 3. O que evitar (negative prompt, se o gerador aceitar)

```
T-pose with arms touching body, hands in pockets, holding objects, weapons, crossed arms, dynamic pose, perspective
distortion, cropped feet, cropped head, dark background, heavy shadows, motion blur, text, watermark, logo, multiple
characters, cape, loose cables, floating parts, photorealistic skin
```

## Dicas para o Meshy

- Braços **afastados do corpo** e dedos separados: é o que mais ajuda o auto-rig a não grudar braço no tronco.
- Mochila e capacete **colados** no corpo, sem peças soltas nem cabos pendurados (viram lixo na malha).
- Depois de gerar: Rigging → Humanoid → testar as animações "idle", "walk", "run" → exportar **FBX**.
- Conferir se o rig tem ossos nos dedos e se as luvas não ficaram "derretidas" (na 1ª pessoa as mãos aparecem muito).
- Conferir a licença do plano antes de usar no jogo comercial.
