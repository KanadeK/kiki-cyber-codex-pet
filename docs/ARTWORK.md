# Artwork specification and provenance

## Character source

Kiki the Cyber Squirrel is Krita's mascot, designed by Tyson Tan.

Source references retained in this repository:

| File | Official source | Role |
| --- | --- | --- |
| `artwork/references/kiki-chibi-ii.png` | Krita mascot page, Chibi Kiki II transparent download | Main chibi silhouette and readable mech details |
| `artwork/references/kiki-reference-sheet-2016.png` | KDE official CDN reference sheet | Multi-angle identity and proportion check |

Both references and all derived Kiki visuals are CC BY-SA 4.0. See
`NOTICE.md`.

## Adaptation target

- style: clean anime chibi with flat-vector clarity and restrained shading;
- cell: 192×208, transparent background;
- silhouette: bud-shaped ears, large translucent squirrel tail, compact robotic
  limbs, stable feet and lower-body anchor;
- face: flower-shaped pupils remain recognizable at cell scale;
- palette: white, black, pink, and sky blue;
- exclusions: text, logos, detached particles, sparkles, scenery, cast shadows,
  extra characters, replacement eyes, and green-screen residue.

Generation uses `#00FF00` only as a temporary chroma background. It is removed
once after final 8×11 assembly.

## Row semantics

| State | Required visual beats |
| --- | --- |
| idle | calm stance, breathing, blink, slight ear and tail settle |
| running-right | readable rightward foot cadence, attached tail lag |
| running-left | separately grounded leftward cadence because Kiki is asymmetric and left-handed |
| waving | neutral, lift left hand, clear wave, return |
| jumping | anticipation, lift, peak, descent, planted settle |
| failed | visible deflation without detached effects or an extra prop |
| waiting | expectant posture distinct from idle, open attention |
| running | active task work, compact processing motion, not locomotion |
| review | focused inspection with deliberate eye and head movement |

Row 0, column 6 contains the dedicated neutral pose. All other cells after a
standard row's final animation frame remain fully transparent.

## Gaze mechanics

Kiki is a humanoid robot squirrel, so the gaze animation does not rotate the
whole sprite.

1. Flower pupils and eyelids lead.
2. Head and bud-shaped ears follow with a smaller displacement.
3. Upper torso leans only enough to reinforce the quadrant.
4. Feet and lower body stay anchored.
5. The attached tail lags subtly and never separates.

Screen direction semantics:

| Degrees | Meaning |
| ---: | --- |
| 000 | up, 12 o'clock |
| 090 | right, 3 o'clock |
| 180 | down, 6 o'clock |
| 270 | left, 9 o'clock |

All intermediate directions advance clockwise in 22.5° steps. Neutral is not a
seventeenth pose; it is the pointer deadzone and falls back to idle.

## QA evidence

The curated `artwork/qa/` directory contains:

- a standard-row contact sheet;
- an extended 8×11 contact sheet;
- playback GIFs for all standard states;
- a direction sheet with full-body and head detail;
- a blind direction-pair sheet and machine-readable answer key;
- three isolated blind-review verdicts and the combined result;
- direction semantics and continuity measurements;
- final atlas validation and the one-pass despill report.

The shipped `pet/spritesheet.webp` is copied only after all deterministic and
visual gates pass.

The first final-contact review rejected an earlier jump because per-frame
component recentering made its body height appear fixed. The accepted repair
uses a deeper, visibly bent anticipation pose, raised-arm apex, distinct
planted landing, and reviewed `stable-slots` extraction for row 4 so the
vertical motion remains intact. The rejection and repair are retained in the
curated QA history rather than hidden.
