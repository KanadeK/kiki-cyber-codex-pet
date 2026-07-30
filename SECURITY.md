# Security policy

## Supported version

Security fixes are applied to the latest tagged release.

## Reporting

For a path traversal, unsafe install destination, archive parsing, or release
integrity issue, use GitHub's private vulnerability reporting for this
repository. Do not include secrets, private paths, or personal information in
a public issue.

For non-sensitive validation failures, open a normal issue and attach the
redacted output of:

```bash
python scripts/petlab.py doctor --source pet --json
```

## Installer guarantees

The installer accepts only a directory with two regular files or a ZIP with
exactly one root and those two files. It rejects path traversal, absolute
paths, extra archive files, and symlinks. It validates the source and staged
copy before activation. Existing installs and uninstalls move to recoverable
backup storage.
