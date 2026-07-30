# Kiki Cyber Squirrel v0.1.0

The first complete release of Kiki the Cyber Squirrel as a Codex v2 companion.

## Included

- one installable 1536×2288 lossless WebP atlas;
- nine status animations and sixteen clockwise gaze directions;
- an offline interactive Pet Lab;
- strict manifest and pixel validation;
- deterministic ZIP packaging with `SHA256SUMS`;
- validate-before-write installation, automatic backup, rollback, recoverable
  uninstall, and stale-lock recovery;
- Windows and Linux CI with Python and JavaScript tests.

## Verify

Download the ZIP and `SHA256SUMS` from this Release, then verify the checksum
before installation. Complete commands for Linux, macOS, and PowerShell are in
[`docs/REPAIR.md`](https://github.com/KanadeK/kiki-cyber-codex-pet/blob/v0.1.0/docs/REPAIR.md).

Run an install dry run first:

```bash
python scripts/petlab.py install \
  --source ./kiki-cyber-squirrel-codex-pet-v0.1.0.zip \
  --dry-run
```

## Compatibility

This package targets the Codex Desktop and CLI v2 custom-pet contract. It does
not crop away the two gaze rows and does not claim compatibility with the
separate 1536×1872 web-upload path.

## License

Project code and documentation are MIT licensed. Kiki was designed by Tyson
Tan; official references and derived Kiki artwork are CC BY-SA 4.0. See
[`NOTICE.md`](https://github.com/KanadeK/kiki-cyber-codex-pet/blob/v0.1.0/NOTICE.md).
