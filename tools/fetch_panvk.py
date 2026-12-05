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
        meta = json.loads(archive.read("meta.json"))
        print("Metadata:", json.dumps(meta))
        lib = meta["libraryName"]
        if pathlib.Path(lib).name != lib:
            raise ValueError("Unsafe library name")
        with archive.open(lib) as stream:
            header = stream.read(20)
        if header[:6] != b"\x7fELF\x02\x01" or header[18:20] != b"\xb7\x00":
            raise ValueError("Not ARM64: " + name)
        print("ARM64 verified")
        for notice in archive.namelist():
            if any(k in notice.lower() for k in ("license", "copying", "notice", "readme")):
                if archive.getinfo(notice).file_size > 262144:
                    raise ValueError("Oversized notice")
                print("Notice:", notice, archive.read(notice).decode("utf-8", errors="replace"))
print("Candidates downloaded for inspection; approval required before bundling.")
