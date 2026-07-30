# Kiki Cyber Squirrel Codex Pet

[![CI](https://github.com/KanadeK/kiki-cyber-codex-pet/actions/workflows/ci.yml/badge.svg)](https://github.com/KanadeK/kiki-cyber-codex-pet/actions/workflows/ci.yml)
[![Pages](https://github.com/KanadeK/kiki-cyber-codex-pet/actions/workflows/pages.yml/badge.svg)](https://kanadek.github.io/kiki-cyber-codex-pet/)
[![Release](https://img.shields.io/github/v/release/KanadeK/kiki-cyber-codex-pet)](https://github.com/KanadeK/kiki-cyber-codex-pet/releases/latest)
[![Pet format](https://img.shields.io/badge/Codex_pet-v2-007f98)](docs/ARCHITECTURE.md)

**[Live Pet Lab](https://kanadek.github.io/kiki-cyber-codex-pet/)** · **[中文说明](README.zh-CN.md)** · **[Latest release](https://github.com/KanadeK/kiki-cyber-codex-pet/releases/latest)**

![Kiki idle animation](artwork/qa/preview-idle.gif)

Kiki the Cyber Squirrel is Krita's real open mascot, designed by Tyson Tan.
This project adapts her into a complete Codex v2 pet with nine status
animations and sixteen clockwise look directions.

It is also a working release toolchain, not an asset-only repository:

- an offline Pet Lab that runs the shipped atlas and exposes its exact row,
  column, state, direction, and playback mode;
- a strict pixel validator for geometry, required and unused cells,
  transparency residue, cell-edge clipping, and chroma-key residue;
- byte-reproducible ZIP packaging with SHA-256 output;
- validate-before-write installation with automatic backup, staging, rollback,
  recoverable uninstall, and stale-lock recovery;
- Python and JavaScript tests on Windows and Linux, a one-command release gate,
  GitHub Pages, and tag-driven Releases.

## Quick start

Requirements: Python 3.10 or newer, Pillow, and Node.js 20 or newer for the
JavaScript tests.

```bash
python -m pip install -r requirements.txt
python scripts/petlab.py validate pet --strict
python scripts/petlab.py install --source pet --dry-run
python scripts/petlab.py install --source pet
```

Refresh Codex or open **Settings > Create your own** after installing. The
package targets the Codex Desktop and CLI v2 contract. It does not claim
compatibility with the separate 1536×1872 web-upload format.

### Install a downloaded release

Download `kiki-cyber-squirrel-codex-pet-v0.1.0.zip`, then run:

```bash
git clone https://github.com/KanadeK/kiki-cyber-codex-pet.git
cd kiki-cyber-codex-pet
python -m pip install -r requirements.txt
python scripts/petlab.py install \
  --source /path/to/kiki-cyber-squirrel-codex-pet-v0.1.0.zip \
  --dry-run
python scripts/petlab.py install \
  --source /path/to/kiki-cyber-squirrel-codex-pet-v0.1.0.zip
```

On Windows PowerShell, use the same commands on one line or replace the
backslash line continuations with PowerShell backticks.

## Acceptance commands

Run the focused checks while developing:

```bash
python -m unittest discover -s tests -t . -v
node --test tests/js/pet-runtime.test.mjs
python scripts/petlab.py validate pet --strict --json
```

Run the complete publication gate from a clean Git worktree:

```bash
python scripts/release_check.py
```

The gate fails if required files are missing, placeholder text remains, the
worktree is dirty, Python or JavaScript tests fail, the atlas violates the v2
contract, two package builds differ by one byte, or the static Pet Lab cannot
be assembled.

Build the same release artifacts locally:

```bash
python scripts/petlab.py package pet \
  --version 0.1.0 \
  --output dist/kiki-cyber-squirrel-codex-pet-v0.1.0.zip \
  --manifest dist/release-manifest.json \
  --checksums dist/SHA256SUMS
python scripts/build_site.py --output dist/site
python -m http.server 8000 --directory dist/site
```

Then open <http://localhost:8000/>.

## Safe recovery

Uninstalling never deletes the current pet. It moves it into the backup store:

```bash
python scripts/petlab.py uninstall --id kiki-cyber-squirrel --dry-run
python scripts/petlab.py uninstall --id kiki-cyber-squirrel
python scripts/petlab.py backups --id kiki-cyber-squirrel
python scripts/petlab.py rollback --id kiki-cyber-squirrel --dry-run
python scripts/petlab.py rollback --id kiki-cyber-squirrel
```

For a failed validation, interrupted install, stale lock, or CI failure, start
with:

```bash
python scripts/petlab.py doctor --source pet --json
```

Then follow the symptom-to-fix table in **[docs/REPAIR.md](docs/REPAIR.md)**.
Every diagnostic emitted by the validator includes a repair instruction.

## Project map

| Path | Responsibility |
| --- | --- |
| `pet/` | The two files Codex actually loads |
| `src/kiki_petlab/` | Manifest, pixel, package, install, and recovery logic |
| `web/` | Dependency-free interactive Pet Lab |
| `examples/` | Executable state and pointer scenarios |
| `tests/` | Python integration tests and Node runtime tests |
| `artwork/references/` | Official Kiki source references |
| `artwork/qa/` | Contact sheets, direction evidence, and motion previews |
| `docs/` | Research, architecture, artwork, repair, and release evidence |
| `.github/workflows/` | Cross-platform CI, Pages, and tag release automation |

The detailed data flow and threat model are in
**[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)**. The point-in-time duplicate
research and selection rationale are in **[docs/RESEARCH.md](docs/RESEARCH.md)**.

## Character and licenses

Kiki is Krita's mascot. The official mascot page identifies Tyson Tan as her
designer, encourages unique interpretations, and dual-licenses Kiki artwork
under GNU GPL and Creative Commons BY-SA.

- Code and documentation: [MIT](LICENSE)
- Official references and derived Kiki artwork: CC BY-SA 4.0
- Attribution and boundary details: [NOTICE.md](NOTICE.md)
- Official character source: <https://krita.org/en/about/mascot/>

Krita and Kiki are not owned by this project. This is an independent
community adaptation.
