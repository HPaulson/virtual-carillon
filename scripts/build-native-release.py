"""Package the Home Assistant integration under its public domain."""
import argparse
import json
import tempfile
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZIP_LZMA, ZIP_STORED, ZipFile

parser = argparse.ArgumentParser()
parser.add_argument("output", type=Path)
parser.add_argument("--version")
args = parser.parse_args()
source = Path(__file__).resolve().parents[1] / "native/custom_components/virtual_carillon_native"
args.version = args.version or json.loads((source / "manifest.json").read_text())["version"]
args.output.parent.mkdir(parents=True, exist_ok=True)
with ZipFile(args.output, "w", ZIP_DEFLATED, compresslevel=6) as archive:
    for file in sorted(source.rglob("*")):
        if not file.is_file() or "__pycache__" in file.parts or file.suffix == ".pyc":
            continue
        name = file.relative_to(source).as_posix()
        if file.suffix == ".zip":
            # Recompress the inner archives losslessly to stay below the
            # Home Assistant Marketplace download limit.
            with ZipFile(file) as original, tempfile.TemporaryFile() as packed:
                with ZipFile(packed, "w", ZIP_LZMA) as optimized:
                    for item in original.infolist():
                        optimized.writestr(item, original.read(item), compress_type=ZIP_LZMA)
                packed.seek(0)
                archive.writestr(name, packed.read(), compress_type=ZIP_STORED)
            continue
        if file.suffix == ".gz":
            archive.write(file, name, compress_type=ZIP_STORED)
            continue
        content = file.read_text().replace("virtual_carillon_native", "virtual_carillon")
        content = content.replace("Virtual Carillon Native", "Virtual Carillon")
        if name == "manifest.json":
            manifest = json.loads(content)
            manifest["version"] = args.version
            content = json.dumps(manifest, indent=2) + "\n"
        if name == "config_flow.py":
            content = content.replace("VERSION = 1", "VERSION = 2", 1)
        if name == "__init__.py":
            content += '''

async def async_migrate_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Retain existing settings and leave unsaved server schedules disabled."""
    if entry.version > 2:
        return False
    if entry.version == 1:
        from .config_flow import _normalise_schedule
        options = {**entry.data, **entry.options}
        schedule = _normalise_schedule(
            options.get("schedule"), litcal_calendar=options.get("litcal_calendar", "general")
        )
        updated = {**entry.options, "schedule": schedule}
        hass.config_entries.async_update_entry(entry, options=updated, version=2)
    return True
'''
        archive.writestr(name, content.encode())
    brand = source.parents[2] / "custom_components/virtual_carillon/brand"
    for file in sorted(brand.glob("*")):
        if file.is_file():
            archive.write(file, "brand/" + file.name)
if args.output.stat().st_size >= 100 * 1024 * 1024:
    raise SystemExit("Release exceeds the Home Assistant Marketplace 100 MiB limit")
print(args.output, args.output.stat().st_size, "bytes")
