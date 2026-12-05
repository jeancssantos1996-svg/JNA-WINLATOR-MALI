#!/usr/bin/env python3
"""Bundle explicitly approved PanVK archives; never fetch unverified binaries."""
import hashlib
import json
import pathlib
import shutil
import sys
import zipfile

root = pathlib.Path(__file__).resolve().parents[1]
target = root / "app/src/main/assets/panvk_drivers"
manifest = json.loads(pathlib.Path(sys.argv[1]).read_text())
source = pathlib.Path(sys.argv[2])
if not manifest:
    raise SystemExit("No approved drivers in manifest")
validated = []
for entry in manifest:
    name = entry["filename"]
    if pathlib.Path(name).name != name or not name.endswith(".zip"):
        raise ValueError("Unsafe filename")
    if entry["platform"] != "MT6789" or not entry.get("license"):
        raise ValueError("Missing platform or redistribution license")
    path = source / name
    if hashlib.sha256(path.read_bytes()).hexdigest() != entry["sha256"].lower():
        raise ValueError("SHA256 mismatch: " + name)
    with zipfile.ZipFile(path) as z:
        if sum(i.file_size for i in z.infolist()) > 512 * 1024 * 1024:
            raise ValueError("Archive too large")
        meta = json.loads(z.read("meta.json"))
        lib = meta["libraryName"]
        if pathlib.Path(lib).name != lib or lib not in z.namelist():
            raise ValueError("Missing root library")
        if not meta["name"] or not meta["driverVersion"]:
            raise ValueError("Incomplete metadata")
        with z.open(lib) as f:
            header = f.read(20)
        if header[:6] != b"\x7fELF\x02\x01" or header[18:20] != b"\xb7\x00":
            raise ValueError("Not ARM64 ELF")
    validated.append(path)
target.mkdir(parents=True, exist_ok=True)
for path in validated:
    shutil.copy2(path, target / path.name)
    print("Bundled:", path.name)
