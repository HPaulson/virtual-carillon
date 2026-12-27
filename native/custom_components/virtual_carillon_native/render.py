"""Portable, bounded-memory WAV rendering from the bundled bell bank."""
from __future__ import annotations

from array import array
from collections import OrderedDict
import gzip
import hashlib
import json
import math
from functools import lru_cache
from pathlib import Path
import sys
import tempfile
import wave
from zipfile import ZipFile

try:
    import audioop
except ImportError:  # Standalone Python 3.13+ may omit HA's audioop-lts.
    audioop = None
if sys.byteorder != "little":
    audioop = None

DATA = Path(__file__).parent / "data"
PROFILES = ("near", "church-grounds", "quarter-mile", "half-mile", "one-mile")
CHUNK_FRAMES = 8192
CACHE_BYTES = 256 * 1024 * 1024


def load_catalog() -> dict:
    with gzip.open(DATA / "catalog.json.gz", "rt", encoding="utf-8") as source:
        catalog = json.load(source)
    with ZipFile(DATA / "half-mile.zip") as bank:
        lengths = json.loads(bank.read("lengths.json"))
    digest = hashlib.sha256()
    for name in ("catalog.json.gz", *(f"{profile}.zip" for profile in PROFILES)):
        with (DATA / name).open("rb") as source:
            digest.update(hashlib.file_digest(source, "sha256").digest())
    catalog["fingerprint"] = digest.hexdigest()
    rate = catalog["rate"]
    for asset in catalog["assets"]:
        asset["playbackSeconds"] = {}
        for verses in range(1, 11 if asset["type"] == "hymn" else 2):
            plan = plan_for(asset, verses)
            asset["playbackSeconds"][str(verses)] = max(plan["duration"], max(
                start + lengths[f"{sample}.pcm"] / rate
                for sample, start, _gain, _duration in plan["events"]
            ))
    return catalog


def plan_for(asset: dict, verses: int) -> dict:
    """Expand the same strophic arrangement rules as the TypeScript engine."""
    if verses == 1 or asset["type"] != "hymn":
        return asset["plans"]["1"]
    performance = asset["performance"]
    passes = performance["passes"]
    styles = ("chorale", "flowing", "solemn")
    events = []
    offset = 0.0
    duration = 0.0
    for verse in range(verses):
        current = passes[verse % len(passes)]
        style = "contemplative" if performance["free"] else (
            "grand" if verse == verses - 1 else styles[verse % 3])
        arrangement = current["arrangements"][style]
        velocity = 0.88 + (0.12 * verse) / (verses - 1)
        events.extend([sample, start + offset, min(1, gain * velocity), length]
                      for sample, start, gain, length in arrangement["events"])
        duration = offset + arrangement["duration"]
        offset += current["span"]
    return {"events": events, "duration": duration}


@lru_cache(maxsize=128)
def _lanes(count: int) -> int:
    """A one in each 64-bit lane."""
    return ((1 << (64 * count)) - 1) // ((1 << 64) - 1)


def _pcm(data: bytes) -> array:
    signed = array("h")
    signed.frombytes(data)
    if sys.byteorder != "little":
        signed.byteswap()
    # Bias samples into unsigned lanes for independent integer arithmetic.
    result = array("Q", (value + 32768 for value in signed))
    if sys.byteorder != "little":
        result.byteswap()
    return result


def cache_key(asset: str, profile: str, verses: int, fingerprint: str) -> str:
    return hashlib.sha256(f"native-v1|{fingerprint}|{asset}|{profile}|{verses}".encode()).hexdigest()


def render(cache: Path, catalog: dict, asset_id: str, profile: str, verses: int) -> Path:
    """Render in chunks and publish only complete files. Called in an executor."""
    if profile not in PROFILES or not 1 <= verses <= 10:
        raise ValueError("Invalid rendering settings")
    assets = {asset["id"]: asset for asset in catalog["assets"]}
    asset = assets.get(asset_id)
    if asset is None:
        raise ValueError("Unknown asset")
    plan = plan_for(asset, verses)
    # Signals do not change with the hymn pass setting.
    key = cache_key(asset_id, profile, verses, catalog["fingerprint"])
    cache.mkdir(parents=True, exist_ok=True)
    destination = cache / f"{key}.wav"
    if destination.exists():
        try:
            with wave.open(str(destination), "rb") as existing:
                if existing.getnframes() > 0 and existing.getframerate() == catalog["rate"]:
                    destination.touch()
                    return destination
        except (OSError, EOFError, wave.Error):
            pass
        destination.unlink(missing_ok=True)

    rate = catalog["rate"]
    with ZipFile(DATA / f"{profile}.zip") as bank:
        lengths = json.loads(bank.read("lengths.json"))
        events = []
        for sample_id, start, gain, duration in plan["events"]:
            name = f"{sample_id}.pcm"
            first = math.floor(start * rate)
            events.append((first, first + lengths[name], name, float(gain)))
        if not events:
            raise ValueError("Empty arrangement")
        frames = max(math.ceil(plan["duration"] * rate), max(end for _, end, _, _ in events))
        # Bound decoded sample memory independently of arrangement length.
        samples: OrderedDict[str, array | bytes] = OrderedDict()

        def sample(name: str) -> array | bytes:
            if name not in samples:
                raw = bank.read(name)
                samples[name] = audioop.lin2lin(raw, 2, 4) if audioop else _pcm(raw)
                if len(samples) > 48:
                    samples.popitem(last=False)
            samples.move_to_end(name)
            return samples[name]

        temp_name = None
        try:
            with tempfile.NamedTemporaryFile(dir=cache, suffix=".tmp", delete=False) as temp:
                temp_name = temp.name
            with wave.open(temp_name, "wb") as out:
                out.setnchannels(2)
                out.setsampwidth(2)
                out.setframerate(rate)
                for start in range(0, frames, CHUNK_FRAMES):
                    end = min(frames, start + CHUNK_FRAMES)
                    count = (end - start) * 2
                    if audioop:
                        # HA includes audioop-lts on Python versions without
                        # audioop. Reserve headroom for overlapping bells.
                        mixed32 = bytes(count * 4)
                        for first, last, name, gain in events:
                            lo, hi = max(start, first), min(end, last)
                            if lo >= hi:
                                continue
                            data = sample(name)
                            source = (lo - first) * 8
                            target = (lo - start) * 8
                            length = (hi - lo) * 8
                            part = audioop.mul(data[source:source + length], 4, gain / 16)
                            mixed32 = (mixed32[:target] +
                                       audioop.add(mixed32[target:target + length], part, 4) +
                                       mixed32[target + length:])
                        raw = audioop.lin2lin(audioop.mul(mixed32, 4, 16 * 0.88), 4, 2)
                        out.writeframesraw(raw)
                        continue
                    # Each sample occupies a 64-bit lane. Fixed-point gains and
                    # a large bias prevent carries and borrows between lanes.
                    mixed = _lanes(count) * (1 << 48)
                    for first, last, name, gain in events:
                        lo, hi = max(start, first), min(end, last)
                        if lo >= hi:
                            continue
                        data = sample(name)
                        source = (lo - first) * 2
                        target = (lo - start) * 2
                        size = (hi - lo) * 2
                        scale = round(gain * 1024)
                        if not 0 <= scale <= 4096:
                            raise ValueError("Invalid event gain")
                        packed = int.from_bytes(data[source:source + size].tobytes(), "little")
                        contribution = packed * scale - _lanes(size) * (32768 * scale)
                        mixed += contribution << (64 * target)
                    lanes = array("Q")
                    lanes.frombytes(mixed.to_bytes(count * 8, "little"))
                    if sys.byteorder != "little":
                        lanes.byteswap()
                    pcm = array("h", (max(-32768, min(32767, round((value - (1 << 48)) * 0.88 / 1024)))
                                      for value in lanes))
                    if sys.byteorder != "little":
                        pcm.byteswap()
                    out.writeframesraw(pcm.tobytes())
            Path(temp_name).replace(destination)
        finally:
            if temp_name:
                Path(temp_name).unlink(missing_ok=True)
    prune_cache(cache, destination)
    return destination


def prune_cache(cache: Path, keep: Path) -> None:
    """Remove oldest completed files until within the cache budget."""
    files = sorted(cache.glob("*.wav"), key=lambda path: path.stat().st_mtime)
    total = sum(path.stat().st_size for path in files)
    for path in files:
        if total <= CACHE_BYTES:
            break
        if path == keep:
            continue
        size = path.stat().st_size
        path.unlink(missing_ok=True)
        total -= size
