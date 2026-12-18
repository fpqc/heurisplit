"""Fetch public CoNLL-U files. Only this tool's digest-verified payloads rotate."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
SOURCES = json.loads((ROOT / "tools/sources.json").read_text())
LIMIT = 20_000_000_000
CACHE = ROOT.parent / "heurisplit-corpus"
VERSION = "r2.16"


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def reserve(root, size, limit, pinned):
    used = sum(p.stat().st_size for p in root.iterdir() if p.is_file())
    if size > limit:
        raise ValueError("File exceeds capacity")
    for item in sorted(root.glob("*.conllu"), key=lambda p: p.stat().st_mtime_ns):
        if used + size <= limit:
            break
        if item in pinned or item.is_symlink() or item.stem != sha(item):
            continue
        used -= item.stat().st_size
        item.unlink()
    if used + size > limit:
        raise OSError("Not enough evictable space")


def fetch(root, code, part, pinned):
    tree = SOURCES[code]
    filename = f'{code}_{tree.split("-")[1].lower()}-ud-{part}.conllu'
    url = f"https://raw.githubusercontent.com/UniversalDependencies/UD_{tree}/{VERSION}/{filename}"
    index = root / f"{code}-{VERSION}-{part}.json"
    if index.exists():
        record = json.loads(index.read_text())
        path = root / (record["sha256"] + ".conllu")
        if (record["url"] == url and path.parent == root and path.is_file()
                and not path.is_symlink() and path.stem == sha(path)):
            path.touch()
            return path
    with urllib.request.urlopen(url, timeout=60) as response:
        reserve(root, 8192, LIMIT, pinned)
        with tempfile.NamedTemporaryFile(dir=root, delete=False) as tmp:
            temp = Path(tmp.name)
            try:
                while chunk := response.read(1024 * 1024):
                    reserve(root, len(chunk) + 8192, LIMIT, pinned)
                    tmp.write(chunk)
                    tmp.flush()
                tmp.close()
                with temp.open(encoding="utf8") as f:
                    if not any(line.startswith("# text =") for line in f):
                        raise ValueError("No annotated text")
                digest = sha(temp)
                path = root / (digest + ".conllu")
                os.replace(temp, path)
                index.write_text(json.dumps({"url": url, "sha256": digest}))
                return path
            finally:
                tmp.close()
                temp.unlink(missing_ok=True)


def prepare(code, path, part):
    # One space joins gold sentences. Never cross an explicit document/paragraph.
    # Cap groups at six when a treebank provides no paragraph annotations.
    dest = ROOT / "build" / part
    dest.mkdir(exist_ok=True, parents=True)
    count = 0
    with (dest / (code + ".txt")).open("w", encoding="utf8") as out, path.open(encoding="utf8") as f:
        group = []
        for line in f:
            if line.startswith(("# newdoc", "# newpar ")) or line.strip() == "# newpar" or len(group) == 6:
                if group:
                    print("\t".join(group), file=out)
                group = []
            if line.startswith("# text ="):
                value = line[8:].replace("\t", " ").strip()
                if value:
                    group.append(value)
                    count += 1
        if group:
            print("\t".join(group), file=out)
    print(code, part, count, path.stat().st_size, flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("languages", nargs="*", default=list(SOURCES))
    parser.add_argument("--part", choices=("test", "dev", "train"), default="test")
    parser.add_argument("--english", type=Path, help="Read an existing English file without modifying it")
    args = parser.parse_args()
    CACHE.mkdir(exist_ok=True)
    # Only one writer. An OS lock is automatically released on process exit.
    with (CACHE / ".lock").open("a+b") as guard:
        if os.name == "nt":
            import msvcrt
            guard.seek(0)
            msvcrt.locking(guard.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(guard, fcntl.LOCK_EX | fcntl.LOCK_NB)
        failures = []
        for code in args.languages:
            try:
                if code == "en":
                    if args.english:
                        prepare(code, args.english, args.part)
                    continue
                if code == "ru" and args.part == "train":
                    parts = []
                    for suffix in "abc":
                        part = "train-" + suffix
                        prepare(code, fetch(CACHE, code, part, set()), part)
                        parts.append(ROOT / "build" / part / "ru.txt")
                    dest = ROOT / "build/train"
                    dest.mkdir(parents=True, exist_ok=True)
                    (dest / "ru.txt").write_bytes(b"".join(p.read_bytes() for p in parts))
                else:
                    prepare(code, fetch(CACHE, code, args.part, set()), args.part)
            except (OSError, ValueError, KeyError) as error:
                print(code, error, flush=True)
                failures.append(code)
        if failures:
            raise SystemExit("Failed: " + ", ".join(failures))


if __name__ == "__main__":
    main()
