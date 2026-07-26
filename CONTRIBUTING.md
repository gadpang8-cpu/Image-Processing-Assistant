# Contributing

Thank you for improving Scientific Image Editor.

## Development setup

```bash
python -m venv .venv
python -m pip install -e ".[dev]"
python -m pytest
```

Activate the virtual environment using the command appropriate for your operating system before installing dependencies.

## Pull requests

- Keep changes focused and explain the user impact.
- Add or update tests for changed behavior.
- Preserve `ImageItem.original_array` and never overwrite an imported original file.
- Document new dependencies, bundled assets, and their licenses.
- Do not include confidential scientific images, credentials, or personal data.
- Wait for CI to pass before requesting review.

## AI-assisted contributions

AI-assisted work is welcome when it is reviewed by a human contributor. The contributor remains responsible for correctness, security, licensing, and avoiding confidential or third-party material.
