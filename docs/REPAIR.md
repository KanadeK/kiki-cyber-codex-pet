# Failure diagnosis and repair

Start by preserving the failing files and collecting one report:

```bash
python scripts/petlab.py doctor --source pet --json
```

Do not overwrite the only broken copy while diagnosing it. Release bundles,
installer backups, and QA artifacts are deliberately separate recovery
sources.

## Diagnostic map

| Code or symptom | Meaning | Smallest safe repair |
| --- | --- | --- |
| `manifest.missing` | `pet.json` is absent | Copy only `pet.json` from the matching tagged Release |
| `manifest.invalid_json` | Invalid UTF-8, syntax, or duplicate key | Compare against the five-field example in `docs/ARCHITECTURE.md` |
| `manifest.bad_version` | Atlas was declared as v1 or another value | Set `spriteVersionNumber` to `2`; do not resize the atlas |
| `manifest.unsafe_spritesheet_path` | Absolute, backslash, or traversal path | Set it to `spritesheet.webp` |
| `atlas.missing` or `atlas.unreadable` | Image is absent or corrupt | Restore only `spritesheet.webp` from the matching Release and verify its SHA-256 |
| `atlas.bad_dimensions` | Image is not 1536×2288 | Reassemble the approved 8×11 frames; never stretch the image |
| `atlas.empty_used_cells` | A required animation or gaze cell is blank | Repair the complete affected row, then rerun visual and deterministic QA |
| `atlas.occupied_unused_cells` | Pixels leaked into one of 14 unused cells | Clear only cells after that row's documented frame count |
| `atlas.edge_contact` | Opaque pixels touch a 192×208 cell boundary | Re-register the complete row with safe margins |
| `atlas.transparent_rgb_residue` | Invisible pixels retain color | Rebuild from the pre-despill PNG and apply the chroma despill exactly once |
| `atlas.chroma_residue` | Visible pixels resemble `#00FF00` | Rebuild from pre-despill output; do not despill the already despilled WebP |
| `another operation may be active` | Installer lock exists | Confirm no installer is running, then use `recover-lock --yes` |
| `node was not found` | JavaScript acceptance test cannot run | Install Node 20 or newer, or set `KIKI_NODE` to its exact executable |
| package builds differ | ZIP input bytes or metadata changed between builds | Compare `pet/`, remove time-dependent metadata, then rerun the gate |

Every CLI diagnostic also emits a `repair` field in JSON output.

## Restore a published package

1. Download the ZIP and `SHA256SUMS` from the same GitHub Release.
2. Verify the hash before extraction.
3. Dry-run the validated installer.
4. Install only after the dry run shows the intended pet ID and destination.

Linux or macOS:

```bash
sha256sum -c SHA256SUMS
python scripts/petlab.py install --source ./kiki-cyber-squirrel-codex-pet-v0.1.0.zip --dry-run
python scripts/petlab.py install --source ./kiki-cyber-squirrel-codex-pet-v0.1.0.zip
```

PowerShell:

```powershell
$expected = (Get-Content .\SHA256SUMS).Split()[0]
$actual = (Get-FileHash .\kiki-cyber-squirrel-codex-pet-v0.1.0.zip -Algorithm SHA256).Hash.ToLowerInvariant()
if ($actual -ne $expected) { throw "SHA-256 mismatch" }
python scripts/petlab.py install --source .\kiki-cyber-squirrel-codex-pet-v0.1.0.zip --dry-run
python scripts/petlab.py install --source .\kiki-cyber-squirrel-codex-pet-v0.1.0.zip
```

## Recover from an interrupted install

First make sure no other install or rollback process is active:

```bash
python scripts/petlab.py backups --id kiki-cyber-squirrel --json
python scripts/petlab.py doctor --source pet --json
```

If the only blocker is a stale lock:

```bash
python scripts/petlab.py recover-lock --yes
```

Then inspect a rollback without changing files:

```bash
python scripts/petlab.py rollback --id kiki-cyber-squirrel --dry-run
```

If the selected backup and destination are correct:

```bash
python scripts/petlab.py rollback --id kiki-cyber-squirrel
```

The selected backup remains available after the rollback.

## Repair an animation row

Follow `docs/ARTWORK.md` and keep the repair scope to one complete standard row
or one complete coherent look row.

1. Work from the two official references and the approved canonical base.
2. Regenerate or re-register the complete affected row.
3. Extract every intended frame and inspect components.
4. Review the row at actual playback timing.
5. Reassemble the 8×9 standard atlas.
6. If a look row changed, rerun direction registration, semantic review,
   continuity measurement, direction sheets, and three blind reviews.
7. Assemble the 8×11 atlas.
8. Run one chroma-despill pass from the clean PNG.
9. Encode lossless WebP and run:

```bash
python scripts/petlab.py validate pet --strict --json
python scripts/release_check.py --allow-dirty
```

Never paste a single independently generated gaze cell into a coherent look
row. It breaks identity, pose continuity, and registration.

## CI repair order

Use the first failing layer:

1. `python -m unittest discover -s tests -t . -v`
2. `node --test tests/js/pet-runtime.test.mjs`
3. `python scripts/petlab.py validate pet --strict --json`
4. `python scripts/release_check.py --allow-dirty`
5. Commit the repair, confirm a clean worktree, then run
   `python scripts/release_check.py`

Do not move a tag or replace Release assets until the clean-worktree gate
passes and the new commit is visible on GitHub.
