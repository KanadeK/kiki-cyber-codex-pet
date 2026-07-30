# Deterministic Kiki art source

`generate_kiki.py` is the editable source for the shipped animation.

The default hatch workflow attempted grounded image generation with both
official reference images, alternate attachment modes, and ASCII-only input
paths. The Codex image-edits endpoint repeatedly returned transport network
errors or remained non-terminal without producing a file. Rather than commit
an empty or untraceable visual, this renderer implements a clean-room,
code-native adaptation of Tyson Tan's documented Kiki design.

The renderer draws separate parameterized parts:

- bud-shaped ears;
- flower-shaped pupils with independent gaze offsets;
- paper-white armor, black joints, pink and sky-blue accents;
- a large attached squirrel tail with continuous follow-through;
- articulated arms and legs;
- state-specific posture, expression, blink, and motion parameters.

It produces every standard row, four cardinal anchors, and two coherent look
rows from explicit pose data. Identical source and Pillow versions produce
identical PNG bytes.

Most rows use connected-component extraction. The jumping row deliberately
uses the hatch pipeline's `stable-slots` extraction because every generated
cell already has exact 192×208 slot geometry and preserving its absolute
vertical displacement is part of the animation. The frame inspector permits
that one reviewed exception and still enforces cell edges, components, and
pixel bounds.

Run it from the repository root:

```bash
python artwork/source/generate_kiki.py --run-dir work/hatch-kiki
```

The generated Kiki imagery is CC BY-SA 4.0. The Python renderer itself is MIT
licensed as repository code.
