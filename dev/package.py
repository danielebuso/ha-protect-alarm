"""Build and check both release layouts without touching the source manifest."""

import argparse
import json
import os
import re
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

if __package__:
    from .languages import bundle
else:
    from languages import bundle

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "custom_components" / "protect_alarm"
DIST = ROOT / "dist"
PREFIX = PACKAGE.relative_to(ROOT).as_posix() + "/"
DEVELOPMENT = "0.0.0"


def version():
    value = os.environ.get("PROTECT_ALARM_VERSION")
    if value is None:
        return DEVELOPMENT
    number = r"(?:0|[1-9][0-9]*)"
    pattern = rf"{number}\.{number}\.{number}(?:(?:b|rc)[1-9][0-9]*)?"
    if not re.fullmatch(pattern, value) or re.match(r"^0\.0\.0(?:$|b|rc)", value):
        raise ValueError(f"Unexpected release version {value!r}")
    return value


def payload():
    bundle(check=True)
    files = {}
    for path in sorted(PACKAGE.rglob("*")):
        relative = path.relative_to(PACKAGE)
        if (
            path.is_symlink()
            or not path.is_file()
            or any(
                part.startswith(".") or part == "__pycache__" for part in relative.parts
            )
        ):
            continue
        if path.name != "LICENSE" and path.suffix not in {
            ".js",
            ".json",
            ".py",
            ".yaml",
            ".png",
        }:
            continue
        content = path.read_bytes()
        if path.suffix == ".json":
            json.loads(content)
        files[relative.as_posix()] = content
    required = {
        "brand/icon.png",
        "brand/icon@2x.png",
        "__init__.py",
        "config_flow.py",
        "alarm_control_panel.py",
        "services.yaml",
        "protect-alarm-card.js",
        "translations/en.json",
        "translations/it.json",
        "strings.json",
        "manifest.json",
    }
    if missing := required - files.keys():
        raise ValueError(f"Missing component files: {sorted(missing)}")
    if files.get("LICENSE") != (ROOT / "LICENSE").read_bytes():
        raise ValueError("Check the component license")
    manifest = json.loads(files["manifest.json"])
    if manifest["version"] != DEVELOPMENT or manifest["domain"] != PACKAGE.name:
        raise ValueError("Keep the protect_alarm source version at 0.0.0")
    manifest["version"] = version()
    files["manifest.json"] = (
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"
    ).encode()
    return files


def package(verify=False):
    files = payload()
    DIST.mkdir(exist_ok=True)
    for name, prefix in (
        ("protect_alarm.zip", ""),
        (f"ha-protect-alarm-{version()}.zip", PREFIX),
    ):
        target = DIST / name
        if not verify:
            with ZipFile(target, "w") as archive:
                for path, content in files.items():
                    entry = ZipInfo(prefix + path, (2020, 1, 1, 0, 0, 0))
                    entry.external_attr = 0o100644 << 16
                    archive.writestr(entry, content, compress_type=ZIP_DEFLATED)
        with ZipFile(target) as archive:
            if archive.testzip() or archive.namelist() != [
                prefix + path for path in files
            ]:
                raise ValueError(f"Invalid archive layout: {name}")
            for path, content in files.items():
                if archive.read(prefix + path) != content:
                    raise ValueError(f"Unexpected file in {name}: {path}")
            print(f"{name} verified ({len(files)} files)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--verify", action="store_true")
    package(parser.parse_args().verify)
