"""Pack generated stereo PCM samples into independently distributable banks."""
from pathlib import Path
import json
import sys
from zipfile import ZIP_DEFLATED, ZipFile

source = Path(sys.argv[1])
destination = Path(__file__).resolve().parents[1] / "native/custom_components/virtual_carillon_native/data"
lengths = json.loads((source / "lengths.json").read_text())
for profile in ("near", "church-grounds", "quarter-mile", "half-mile", "one-mile"):
    entries = {key.split("/", 1)[1]: value for key, value in lengths.items() if key.startswith(profile + "/")}
    with ZipFile(destination / f"{profile}.zip", "w", ZIP_DEFLATED, compresslevel=6) as bank:
        bank.writestr("lengths.json", json.dumps(entries))
        for name in entries:
            bank.write(source / profile / name, name)
