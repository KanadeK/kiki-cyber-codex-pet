# Architecture

## Outcome

The repository ships one source of truth, `pet/`, and three independent
consumers:

```mermaid
flowchart LR
    P["pet/pet.json + spritesheet.webp"] --> C["Python validator and CLI"]
    P --> W["Browser Pet Lab"]
    P --> X["Codex Desktop and CLI"]
    C --> Z["Deterministic release ZIP"]
    C --> I["Validated staged install"]
    C --> G["CI and release gate"]
    W --> S["GitHub Pages"]
```

The web page never uses a substitute screenshot or separately exported
animation. It decodes the same manifest and atlas that Codex and the installer
consume.

## Codex v2 contract

| Property | Value |
| --- | --- |
| Manifest version | `spriteVersionNumber: 2` |
| Atlas | 1536×2288 WebP with alpha |
| Grid | 8 columns × 11 rows |
| Cell | 192×208 |
| Standard rows | 0 through 8 |
| Look rows | 9 and 10 |
| Look order | 16 directions, clockwise from screen-up |
| Neutral gaze | Dedicated cell at row 0, column 6 |

The manifest contains exactly:

```json
{
  "id": "kiki-cyber-squirrel",
  "displayName": "Kiki Cyber Squirrel",
  "description": "Kiki by Tyson Tan, adapted under CC BY-SA 4.0 as a Codex v2 companion.",
  "spriteVersionNumber": 2,
  "spritesheetPath": "spritesheet.webp"
}
```

### Standard animation rows

| Row | State | Used columns | Frame timing |
| ---: | --- | ---: | --- |
| 0 | idle | 0 to 5, neutral at 6 | 280, 110, 110, 140, 140, 320 ms |
| 1 | running-right | 0 to 7 | 120 ms, final 220 ms |
| 2 | running-left | 0 to 7 | 120 ms, final 220 ms |
| 3 | waving | 0 to 3 | 140 ms, final 280 ms |
| 4 | jumping | 0 to 4 | 140 ms, final 280 ms |
| 5 | failed | 0 to 7 | 140 ms, final 240 ms |
| 6 | waiting | 0 to 5 | 150 ms, final 260 ms |
| 7 | running | 0 to 5 | 120 ms, final 220 ms |
| 8 | review | 0 to 5 | 150 ms, final 280 ms |
| 9 | look A | 0 to 7 | 000° through 157.5° |
| 10 | look B | 0 to 7 | 180° through 337.5° |

The dedicated neutral pose occupies row 0, column 6. The remaining 14 cells
after a standard row's final frame must be fully transparent. Every other
required cell must be non-empty.

## Python modules

| Module | Boundary |
| --- | --- |
| `spec.py` | Geometry, row names, frame counts, and durations |
| `manifest.py` | Duplicate-key detection, field validation, and safe paths |
| `atlas.py` | Decode, geometry, cell occupancy, alpha, edge, and chroma checks |
| `packaging.py` | Fixed timestamps, fixed permissions, sorted entries, SHA-256 |
| `installer.py` | Secure ZIP input, staging, backup, rollback, lock recovery |
| `cli.py` | Human and JSON output with stable exit codes |

Exit code `0` means success, `1` means the requested validation or doctor check
failed, and `2` means the operation itself could not safely run.

## Install transaction

An install never copies directly over an active pet:

```mermaid
sequenceDiagram
    participant U as User
    participant V as Validator
    participant S as Stage directory
    participant B as Backup store
    participant P as Active pet
    U->>V: install source
    V->>V: validate manifest, pixels, and ZIP paths
    V->>S: copy two regular files
    V->>S: validate staged copy again
    alt active pet exists
        P->>B: atomic move
    end
    S->>P: atomic move
    alt final move fails
        B->>P: restore previous pet
    end
```

The stage, active pet, and backup store are all under the same `pets`
directory so the final directory move remains on one filesystem. ZIP inputs
must contain exactly one root with `pet.json` and `spritesheet.webp`; absolute
paths, traversal, extra files, and symlinks are rejected.

Backups live under:

```text
${CODEX_HOME}/pets/.kiki-backups/kiki-cyber-squirrel/
```

Rollback copies a validated backup into a new stage. It does not consume the
selected backup, and it moves any active pet into a new `pre-rollback` backup.
Uninstall is also a move into backup storage, never a deletion.

## Browser runtime

`web/pet-runtime.mjs` is dependency-free and exports pure functions for:

- frame selection from the documented variable durations;
- clockwise direction quantization from screen coordinates;
- the v2 manifest shape.

The Node test suite imports those functions directly. A pointer inside the
deadzone selects the dedicated neutral cell; leaving the canvas restores the
active status animation. In the browser,
`PetRuntime` additionally decodes the image, enforces 1536×2288 dimensions,
draws one source cell at a time, respects `prefers-reduced-motion`, and exposes
frame diagnostics.

`examples/scenarios.json` is loaded at runtime. Scenario controls invoke the
same `setState` and `setLookVector` methods as direct user input.

## Reproducible package

The ZIP contains only:

```text
kiki-cyber-squirrel/
├── pet.json
└── spritesheet.webp
```

Each entry uses:

- the fixed DOS timestamp `1980-01-01 00:00:00`;
- Unix regular-file mode `0644`;
- UTF-8 names;
- deterministic order;
- Deflate level 9.

The release gate builds twice in separate paths and compares the complete byte
streams. `SHA256SUMS` is generated only after that validation succeeds.

## Static-site build

`scripts/build_site.py` copies an allowlist of web, pet, and example files
through a same-parent stage directory. It emits `build-info.json` containing
the byte count and SHA-256 of each input. GitHub Pages deploys only that
assembled directory.

## Scope boundary

This is a Codex Desktop and CLI v2 package. The separate ChatGPT Web custom-pet
upload path currently documents a 1536×1872, 8×9 image. This repository does
not silently crop away the v2 look rows and does not advertise web-upload
compatibility.
