# Third-Party Notices

Scientific Image Editor is licensed under the MIT License. It depends on third-party software that remains governed by its own license.

| Component | Role | License |
| --- | --- | --- |
| PySide6 / Qt for Python | Desktop user interface | LGPL-3.0-only, GPL, or Qt commercial license |
| Pillow | Image conversion and export | MIT-CMU |
| NumPy | Array processing | BSD-3-Clause and bundled component licenses |
| tifffile | TIFF input and output | BSD-3-Clause |
| PyInstaller | Windows packaging tool; not part of the application source | GPL-2.0-or-later with the PyInstaller bootloader exception |

The exact versions included in a Windows package are recorded in `DEPENDENCIES.txt` inside that package.

## Qt / PySide6 distribution

The Windows package is built in `--onedir` mode so that Qt remains in separate shared-library files. Recipients must not be prevented from replacing compatible LGPL-covered libraries or exercising rights granted by the LGPL.

Before publishing a Windows release, the maintainer must:

1. Include the applicable LGPL and third-party license texts.
2. Provide the corresponding source for the exact Qt/PySide6 binaries, or a legally sufficient written offer under the maintainer's control.
3. Preserve notices and allow reverse engineering when needed to debug modifications to LGPL-covered libraries.
4. Confirm that no GPL-only Qt module has been bundled unless the entire application is distributed under compatible terms.

See the official Qt licensing guidance:

- https://doc.qt.io/qtforpython-6/
- https://www.qt.io/development/open-source-lgpl-obligations

This notice is informational and is not legal advice.
