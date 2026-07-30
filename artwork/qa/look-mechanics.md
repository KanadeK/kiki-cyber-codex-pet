# Kiki look mechanics

Kiki is a humanoid robot squirrel with large flower-shaped pupils, a rigid
armored head shell, articulated limbs, bud-shaped ears, and one attached
flexible tail.

## Anchors and movement order

1. Feet, lower legs, and lower torso remain anchored.
2. Flower pupils move first within the fixed eye surfaces.
3. The armored head shifts at less than three pixels per cardinal.
4. Bud-shaped ears follow the head; only downward gaze adds a small droop.
5. Shoulders follow by at most two pixels through arm-angle changes.
6. The flexible tail lags the horizontal head shift by at most two pixels and
   never detaches.

The whole sprite is never rotated, skewed, or tilted to fake a direction.

## Cardinal pose families

- `000` up: pupils rise, head rises, ear buds stay open, upper body remains
  front-facing.
- `090` screen-right: pupils and head move right, the screen-right side reads
  more open, arms and tail follow by a small opposing offset.
- `180` down: pupils and head lower, eyelids remain open, ear buds droop
  slightly, feet stay fixed.
- `270` screen-left: pupils and head move left, the screen-left side reads
  more open, arms and tail oppose the `090` offsets.

Diagonals interpolate the horizontal and vertical components. Each 22.5°
transition uses the same sine and cosine motion budget, including the
`337.5 -> 000` boundary.
