# Scientific Image Editor

[![CI](https://github.com/gadpang8-cpu/Image-Processing-Assistant/actions/workflows/ci.yml/badge.svg)](https://github.com/gadpang8-cpu/Image-Processing-Assistant/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Scientific Image Editor is a lightweight Python desktop tool for first-pass scientific figure preparation. It reads common image files without import-time processing, preserves original image arrays, shows display-only previews in the GUI, adds calibrated scale bars, creates grid montages, and exports derived working images.

## Download

When a Windows release is available, download the `windows-x64.zip` file from [GitHub Releases](https://github.com/gadpang8-cpu/Image-Processing-Assistant/releases), verify its SHA-256 checksum, extract the entire folder, and run `Image-Processing-Assistant.exe`.

The source version requires Python 3.10 or newer:

```bash
python -m venv .venv
python -m pip install .
python -m app.main
```

## Installation

```bash
pip install -e .
```

For development and packaging tools:

```bash
pip install -e ".[dev]"
```

## Run

```bash
python -m app.main
```

## Test

```bash
pytest
```

## Supported Features

- Open PNG, JPG, JPEG, TIF, and TIFF images.
- Show the first imported image immediately, like a normal image viewer.
- Switch the central preview immediately when selecting another image in the list.
- Preserve the original NumPy array and import metadata without generating a processed import image in `load_image`.
- Render temporary display-only previews for GUI use.
- Export the current working image as PNG, JPG, JPEG, TIF, or TIFF.
- Prevent exporting over an opened original image from the GUI.
- Persist scale bar, montage, and batch export settings across app sessions in a user settings JSON file.
- Save the current scale bar, montage, and batch export parameters as named templates and re-apply them later.
- Draw an ImageJ-style measurement line on the preview and use it to set scale-bar calibration.

## Measurement

- Measurement is enabled only in the Measurement tab when the `线段测量` tool is checked.
- Drag across the preview image to create a measurement line, then drag either endpoint to refine it.
- Hold `Shift` while dragging to constrain the line to horizontal, vertical, or 45-degree increments.
- Use arrow keys to nudge the selected endpoint by 1 px, `Shift` + arrow keys by 10 px, or `Alt` + arrow keys by 0.1 px.
- The Measurement panel shows pixel length, calibrated real length, angle, ΔX/ΔY, and editable endpoint coordinates.
- Enter a known real length for the current measurement line and click `用当前测量设置校准` to update the calibration fields.

## Templates

- Use the `模板` menu to save the current parameters as a named template.
- A template stores the full parameter set: scale bar, montage, and batch export configuration.
- `保存当前为模板…` saves the current parameters; re-using an existing name asks for overwrite confirmation.
- `应用模板` lists saved templates; selecting one applies all of its parameters to the panels.
- `管理模板…` opens a dialog to apply, rename, or delete saved templates.
- Templates are stored in a `templates.json` file next to the user settings file and persist across sessions.
- Applying a template only changes GUI parameters; it never modifies original image data.

## Scale Bar

- Calibration uses a known real length and pixel count, for example `1 µm = 4 px` or `10 µm = 40 px`.
- The app no longer uses the old primary input style `1 pixel = physical length`.
- Scale Bar Length is the real length represented by the final line.
- Example: if calibration is `1 µm = 4 px` and Scale Bar Length is `20 µm`, the line is `20 / 1 * 4 = 80 px`.
- Micrometer labels are displayed as `µm`.
- Scale bar text prefers Times New Roman and falls back to a compatible serif font if needed.
- Bold Label can be enabled for scale bar text.
- The label can be placed above or below the line.
- Label-line gap, background padding, background opacity, and directional margins are configurable.
- Batch export can apply the current scale bar settings to every imported image and save derived PNG, JPEG, or TIFF files with a configurable filename template and DPI.
- The Export DPI setting (导出 DPI) applies to both single-image export and batch export; montage export uses the montage DPI instead.
- Applied scale bars are preserved when switching between imported images.
- All scale bar operations work on derived images and never modify `ImageItem.original_array`.

## Montage

- Generate simple grid montages with `contain`, `cover`, and `stretch` fit modes.
- Montage uses applied scale-bar versions by default when they are available, and this can be disabled in the montage panel.
- Montage has two size modes:
  - Image Pixels: the output canvas is calculated from the actual displayed image widths/heights plus horizontal and vertical spacing.
  - Fixed Cell: each image is fitted into a configured cell width and height.
- In Image Pixels mode, `cell_width` and `cell_height` do not define the output size; the source image pixels do, and the GUI hides the cell width/height controls.
- Image placement is configurable inside each row/column slot or fixed cell: center, top-left, top-right, bottom-left, or bottom-right.
- Images can be assigned to specific montage positions with Image Order. For example, `3,1,2,4` places the third opened image in panel 1, the first opened image in panel 2, and so on.
- Use `0` or an empty entry in Image Order to leave a panel position blank, such as `0,0,1`.
- After a montage is generated, changing montage parameters such as spacing, DPI, labels, padding, fit mode, or placement updates the central preview immediately.
- Image Order is intentionally not live-updated; click Generate Montage again to apply a new image order.
- Image Pixels mode supports an adjustable outer white border through the canvas padding setting. A value of `0 px` means no outer border.
- Montage DPI is configurable and defaults to 300.
- DPI is written to exported PNG, JPEG, and TIFF metadata when possible.
- DPI does not resample the montage or change its pixel dimensions.
- Horizontal Spacing controls the left-right gap between images in the same row.
- Vertical Spacing controls the top-bottom gap between image rows.
- Middle Vertical Spacing controls the special gap between the upper and lower row groups in multi-row montages.
- The old single spacing value has been upgraded to separate Horizontal Spacing and Vertical Spacing controls.
- Example: a `2 x 2` montage with `100 x 100 px` cells, `10 px` horizontal spacing, and `30 px` vertical spacing exports a `210 x 230 px` image.
- In Image Pixels mode, a row with image widths `100 px` and `200 px` plus `10 px` horizontal spacing becomes `310 px` wide.
- In Image Pixels mode, adding `20 px` canvas padding increases both width and height by `40 px`.
- Example: a `3000 x 2000 px` montage at `300 DPI` remains `3000 x 2000 px`; layout software interprets it as about `10 x 6.67 in`.
- Panel labels support `a, b, c` and `(a), (b), (c)` formats.
- Labels continue after `z` as `aa`, `ab`, `ac`.
- Panel labels prefer Times New Roman and fall back to a compatible serif font if needed.
- Label font size, color, and Bold Label are configurable.
- Label background can be enabled.
- Label background color, horizontal padding, vertical padding, and opacity are configurable.
- Label position can be set per panel: top-left, top-right, bottom-left, or bottom-right.
- Label margins can be set independently for the four panel edges.
- Panel labels are drawn on each image's actual displayed area.
- In `contain` mode, if an image does not fill its cell, the label still stays on the image instead of the surrounding cell background.
- In `cover` and `stretch` modes, the displayed image fills the cell, so label placement visually matches the cell edges.
- When label background is enabled, margins are measured from the background box outer edge.
- When label background is disabled, margins are measured from the text bounding box.
- Label positioning is based on each placed image bbox, not the full montage canvas or unused cell background.
- Montage generation uses display-only previews and never modifies original image data.

## Data Safety Principles

- `load_image` only reads files and records original data and metadata.
- Import does not normalize, convert dtype, adjust brightness or contrast, resize, crop, rotate, or generate `display_image`.
- `ImageItem.original_array` preserves the imported array dtype, shape, and pixel values.
- GUI previews are display-only derived images created by `app/core/preview_renderer.py`.
- Scale Bar, Montage, and Export operate on derived images or the current working image.
- Original files are not overwritten by the GUI.
- Exported annotated images are intended for presentation and figure layout, not as replacements for original experimental data.

## Not Supported In This MVP

- Full CZI, ND2, LIF, or OME-TIFF workflows.
- Multi-channel pseudocolor composition.
- Advanced brightness or contrast adjustment.
- ROI measurement or analysis.
- Cloud sync, databases, or plugin systems.

## License

This project is licensed under the [MIT License](LICENSE).

Third-party dependencies remain under their respective licenses; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Development Transparency

This project uses AI-assisted development. All accepted changes remain subject to human review, automated tests, license checks, and the project's scientific-image data-safety principles.
