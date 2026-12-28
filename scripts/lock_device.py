"""Kunci device tree, vendor, dan kernel RMX1921 ke dalam lock source yang ada."""

import hashlib
import json
import os
import subprocess
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCKS = ROOT / "locks"
REPOS = {
    "device/realme/RMX1921": ("RassyMagenta/device_realme_RMX1921", "DEVICE_BRANCH"),
    "vendor/realme/RMX1921": ("YouSummoner/vendor_realme_RMX1921", "VENDOR_BRANCH"),
    "kernel/realme/sdm710": ("RassyMagenta/android_kernel_realme_sdm710", "KERNEL_BRANCH"),
}


def commit_of(name: str, branch: str) -> str:
    out = subprocess.check_output(
        ["git", "ls-remote", f"https://github.com/{name}.git", f"refs/heads/{branch}"],
        text=True,
    )
    if not out:
        raise SystemExit(f"Branch {branch} tidak ada di {name}")
    return out.split()[0]


def digest_of(name: str, commit: str) -> str:
    digest = hashlib.sha256()
    url = f"https://codeload.github.com/{name}/tar.gz/{commit}"
    with urllib.request.urlopen(url) as stream:
        while chunk := stream.read(1 << 20):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    manifest_file = LOCKS / "lineage-24.0.xml"
    archive_file = LOCKS / "source-archives.json"
    inputs_file = LOCKS / "inputs.json"
    manifest = manifest_file.read_text()
    archives = json.loads(archive_file.read_text())
    old_sha = hashlib.sha256(manifest_file.read_bytes()).hexdigest()

    for path, (name, variable) in REPOS.items():
        branch = os.environ[variable]
        commit = commit_of(name, branch)
        print(f"{path}: {branch} @ {commit}", flush=True)
        line = (
            f'  <project path="{path}" name="{name}" revision="{commit}" '
            f'upstream="refs/heads/{branch}" />\n'
        )
        lines = [x for x in manifest.splitlines(True) if f'<project path="{path}"' not in x]
        manifest = "".join(lines).replace("</manifest>", line + "</manifest>")
        archives[path] = {"sha256": digest_of(name, commit)}

    manifest_file.write_text(manifest)
    archive_file.write_text(json.dumps(dict(sorted(archives.items())), indent=2) + "\n")
    inputs = inputs_file.read_text()
    if old_sha not in inputs:
        raise SystemExit("Checksum manifest lama tidak cocok dengan inputs.json")
    inputs_file.write_text(inputs.replace(old_sha, hashlib.sha256(manifest.encode()).hexdigest()))


if __name__ == "__main__":
    main()
