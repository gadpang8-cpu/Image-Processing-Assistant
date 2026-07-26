from __future__ import annotations

import shutil
import sys
from importlib.metadata import PackageNotFoundError, distribution
from pathlib import Path


PACKAGES = (
    "Pillow",
    "numpy",
    "tifffile",
    "PyInstaller",
    "pyinstaller-hooks-contrib",
)


def is_license_file(path: Path) -> bool:
    lowered_parts = tuple(part.lower() for part in path.parts)
    name = path.name.lower()
    return (
        "licenses" in lowered_parts
        or name.startswith("license")
        or name.startswith("copying")
        or name.startswith("notice")
    )


def copy_distribution_licenses(package: str, destination: Path) -> int:
    try:
        package_distribution = distribution(package)
    except PackageNotFoundError:
        return 0

    copied = 0
    package_destination = destination / package
    for entry in package_distribution.files or ():
        relative_path = Path(str(entry))
        if not is_license_file(relative_path):
            continue
        source = Path(package_distribution.locate_file(entry))
        if not source.is_file():
            continue

        lowered_parts = tuple(part.lower() for part in relative_path.parts)
        if "licenses" in lowered_parts:
            license_index = lowered_parts.index("licenses")
            target_relative = Path(*relative_path.parts[license_index + 1 :])
        else:
            target_relative = Path(relative_path.name)

        target = package_destination / target_relative
        target.parent.mkdir(parents=True, exist_ok=True)
        was_new = not target.exists()
        shutil.copy2(source, target)
        if was_new:
            copied += 1
    return copied


def copy_python_license(destination: Path) -> int:
    for filename in ("LICENSE.txt", "LICENSE"):
        source = Path(sys.base_prefix) / filename
        if source.is_file():
            target = destination / "Python" / filename
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
            return 1
    return 0


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: copy_third_party_licenses.py DESTINATION", file=sys.stderr)
        return 2

    destination = Path(sys.argv[1]).resolve()
    destination.mkdir(parents=True, exist_ok=True)

    copied = copy_python_license(destination)
    for package in PACKAGES:
        copied += copy_distribution_licenses(package, destination)

    if copied == 0:
        print("No third-party license files were found.", file=sys.stderr)
        return 1

    print(f"Copied {copied} third-party license files to {destination}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
