# Release procedure

## Local gate

From a clean worktree:

```bash
python scripts/release_check.py
```

Then build the candidate:

```bash
version="$(cat VERSION)"
python scripts/petlab.py package pet \
  --version "$version" \
  --output "dist/kiki-cyber-squirrel-codex-pet-v${version}.zip" \
  --manifest dist/release-manifest.json \
  --checksums dist/SHA256SUMS
```

## Identity and history gate

Before pushing:

```bash
git log -1 --format=fuller
git shortlog -sne HEAD
git log --format=%B | grep -i "Co-authored-by:" && exit 1 || true
```

Expected:

- author and committer are `KanadeK`;
- the shortlog contains only the intended owner identity;
- no commit contains a `Co-authored-by` trailer.

## Publish

1. Push `main`.
2. Wait for CI and Pages to complete successfully.
3. Create and push annotated tag `v0.1.0`.
4. Wait for the Release workflow.
5. Download the Release ZIP, manifest, and checksum into a fresh directory.
6. Verify the downloaded SHA-256 and run an install dry run from the ZIP.
7. Confirm the Pages runtime loads the manifest and atlas with no console
   errors.
8. Confirm the GitHub contributor page contains only the intended owner.
9. Confirm the tag, Release title, asset bytes, README version, and `VERSION`
   agree.

The project is not released until the online checks are complete. A local
commit, local tag, or green local gate is only an intermediate state.
