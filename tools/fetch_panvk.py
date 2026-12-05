#!/usr/bin/env python3
import hashlib
import json
import pathlib
import urllib.request
import zipfile

root = pathlib.Path(__file__).resolve().parent
out = root.parent / "build/panvk-candidates"
out.mkdir(parents=True, exist_ok=True)
for entry in json.loads((root / "panvk-candidates.json").read_text()):
    name = entry["filename"]
    if pathlib.Path(name).name != name:
        raise ValueError("Invalid filename")
    request = urllib.request.Request(entry["url"], headers={"User-Agent": "JNA-PanVK-build"})
    with urllib.request.urlopen(request, timeout=120) as response:
        data = response.read(100 * 1024 * 1024 + 1)
    if len(data) > 100 * 1024 * 1024 or hashlib.sha256(data).hexdigest() != entry["sha256"]:
        raise ValueError("Archive size or digest mismatch: " + name)
    path = out / name
    path.write_bytes(data)
    with zipfile.ZipFile(path) as archive:
        print(name, "verified SHA256")
        print("Archive entries:", archive.namelist())
        print("License notices:", [n for n in archive.namelist() if any(k in n.lower() for k in ("license", "copying", "notice"))])
print("Candidates downloaded for inspection; approval required before bundling.")
