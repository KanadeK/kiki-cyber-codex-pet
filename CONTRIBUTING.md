# Contributing

Small, reviewable changes are welcome.

1. Open an issue describing the state, cell, command, or browser behavior.
2. Preserve the licensing boundary in `NOTICE.md`.
3. Add or update a test for behavior changes.
4. Run:

```bash
python -m unittest discover -s tests -t . -v
node --test tests/js/pet-runtime.test.mjs
python scripts/release_check.py --allow-dirty
```

Animation repairs must replace one complete standard row or one complete
coherent look row. Do not paste an independently generated gaze cell into the
atlas. Include updated QA evidence described in `docs/ARTWORK.md`.

Do not commit generated build output from `dist/` or debug material from
`work/`.
