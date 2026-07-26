# Releasing

The release workflow builds a Windows `--onedir` package and creates a draft GitHub Release. It never publishes the release automatically.

## Prepare

1. Update the version in `pyproject.toml`.
2. Run `python -m pytest`.
3. Run `./scripts/build_windows_release.ps1 -Version vX.Y.Z` on Windows.
4. Test the packaged executable on a clean Windows account or virtual machine.
5. Review `THIRD_PARTY_NOTICES.md` and complete the Qt/PySide6 LGPL source-code obligation.
6. Commit and merge the release changes into `main`.

## Create the draft

Create and push a version tag from the reviewed `main` commit:

```bash
git tag -a vX.Y.Z -m "vX.Y.Z"
git push origin vX.Y.Z
```

GitHub Actions will run the tests, build the Windows archive, generate a SHA-256 checksum, and create a draft Release.

## Publish

Download and test the draft asset, verify the checksum, review the generated notes and license materials, and then publish the draft manually on GitHub.
