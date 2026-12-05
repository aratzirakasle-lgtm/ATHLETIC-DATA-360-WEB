"""Prepare only the approved HTML, or the public preview. Never copy other files."""
import argparse
import hashlib
import json
import re
import shutil
from pathlib import Path

def check_release(config):
    if config == {"mode": "preview"}:
        return config
    expected = {"mode", "version", "run_id", "artifact", "sha256", "bytes", "publication_allowed"}
    if set(config) != expected or config.get("mode") != "release" or config.get("publication_allowed") is not True:
        raise ValueError("Public release not explicitly approved")
    if type(config["version"]) is not int or config["version"] < 822:
        raise ValueError("Invalid version")
    if type(config["run_id"]) is not int or config["run_id"] <= 0:
        raise ValueError("Invalid source run")
    if config["artifact"] != f'ATHLETIC-DATA-360-V{config["version"]}':
        raise ValueError("Invalid artifact name")
    if not isinstance(config["sha256"], str) or not re.fullmatch(r"[a-f0-9]{64}", config["sha256"]):
        raise ValueError("Invalid SHA-256")
    if type(config["bytes"]) is not int or not 0 < config["bytes"] < 1000_000_000:
        raise ValueError("Invalid size")
    return config

def prepare(config, source, preview, output):
    check_release(config)
    if output.exists():
        raise ValueError("Output must be a new directory")
    if config["mode"] == "preview":
        candidate = preview
    else:
        entries = list(source.iterdir())
        if len(entries) != 1 or entries[0].is_symlink() or not entries[0].is_file() or entries[0].suffix.lower() != ".html":
            raise ValueError("Artifact must contain exactly one HTML file")
        candidate = entries[0]
        if candidate.stat().st_size != config["bytes"]:
            raise ValueError("Size mismatch")
        if hashlib.sha256(candidate.read_bytes()).hexdigest() != config["sha256"]:
            raise ValueError("SHA-256 mismatch")
    output.mkdir()
    shutil.copyfile(candidate, output / "index.html")
    print("Prepared exactly one public HTML file")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--outputs")
    parser.add_argument("--prepare", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    config = check_release(json.loads((root / "release.json").read_text(encoding="utf-8")))
    if args.outputs:
        with open(args.outputs, "a", encoding="utf-8") as out:
            print("mode=" + config["mode"], file=out)
            if config["mode"] == "release":
                print("run_id=" + str(config["run_id"]), file=out)
                print("artifact=" + config["artifact"], file=out)
    if args.prepare:
        prepare(config, root / "_incoming", root / "index.html", root / "_site")
