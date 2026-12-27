"""Measure local cold and warm rendering without touching a live HA instance."""
import importlib.util
import json
from pathlib import Path
import resource
import sys
import tempfile
import time
import wave

source = Path(__file__).resolve().parents[1] / "custom_components/virtual_carillon_native/render.py"
spec = importlib.util.spec_from_file_location("carillon_render", source)
render = importlib.util.module_from_spec(spec)
spec.loader.exec_module(render)

started = time.perf_counter()
catalog = render.load_catalog()
print(json.dumps({"catalog_seconds": round(time.perf_counter() - started, 3),
                  "audioop": bool(render.audioop), "platform": sys.platform}))
hymn = next(asset["id"] for asset in catalog["assets"] if asset["type"] == "hymn")
with tempfile.TemporaryDirectory(prefix="carillon-benchmark-") as directory:
    for verses in (1, 10):
        for attempt in ("cold", "warm"):
            started = time.perf_counter()
            output = render.render(Path(directory), catalog, hymn, "half-mile", verses)
            elapsed = time.perf_counter() - started
            with wave.open(str(output)) as audio:
                duration = audio.getnframes() / audio.getframerate()
            print(json.dumps({"hymn": hymn, "verses": verses, "attempt": attempt,
                              "seconds": round(elapsed, 3), "duration": round(duration, 2),
                              "bytes": output.stat().st_size,
                              "peak_rss_native_units": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}))
