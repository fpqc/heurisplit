"""Ten non-overlapping batches of UD train paragraphs. Open 8–10 after freezing changes."""
import hashlib
import json
import os
import subprocess
from collections import Counter
from pathlib import Path
import sys
from compare_sentencex import EXE, TARGET

ROOT = Path("build/rotations")
LANGS = json.loads(Path("tools/sources.json").read_text())
LIB = os.environ.get("HEURISPLIT_CLASSPATH", "benchmark/build/install/benchmark/lib/*")


def fingerprint(s):
    return hashlib.sha256(" ".join(s.casefold().split()).encode()).hexdigest()


def prepare():
    # Stable assignment even if another split contains the same sentence.
    previous = Path("build/seen.hash")
    seen = set(previous.read_text().splitlines()) if previous.exists() else set()
    for folder in ["pud", "flores", "dev", "test"]:
        for path in Path("build", folder).glob("*.txt"):
            seen.update(map(fingerprint, path.read_text("utf8").replace("\t", "\n").splitlines()))
    for tag in LANGS:
        folds = [[] for _ in range(10)]
        source = Path("build/train", tag+".txt")
        for line in source.read_text("utf8").splitlines():
            keys = {fingerprint(s) for s in line.split("\t")}
            if not line or keys & seen:
                continue
            seen.update(keys)
            folds[int(fingerprint(line), 16) % 10].append(line)
        for index, lines in enumerate(folds,1):
            if not lines:
                raise ValueError(tag)
            dest = ROOT / str(index)
            dest.mkdir(parents=True,exist_ok=True)
            (dest / (tag+".txt")).write_bytes(("\n".join(lines)+"\n").encode())


def evaluate(number, label):
    folder = ROOT / str(number)
    bench = subprocess.run(["java", "-Xmx1g", "-Dstderr.encoding=UTF-8","-Daudit=true", "-cp",
                            LIB,"Bench","compare",str(folder)],capture_output=True,check=True)
    rows = [line.rstrip("\r").split("\t",4) for line in bench.stderr.decode().split("\n")
            if line.count("\t")==4]
    if len(rows) != sum(int(line.split()[1]) for line in bench.stdout.splitlines()):
        raise ValueError("Truncated JVM audit")
    data = "".join(tag+"\t"+text+"\n" for tag,_,_,_,text in rows).encode()
    result = subprocess.run([EXE],input=data,stdout=subprocess.PIPE,check=True)
    stats = {tag:Counter() for tag in LANGS}
    with (ROOT / f"{label}-{number}.jsonl").open("w",encoding="utf8") as audit:
        for (tag, expected, _, kept, text), raw in zip(rows,result.stdout.splitlines(),strict=True):
            g,h,x = (set(json.loads(s)) for s in (expected,kept,raw))
            stats[tag].update(rows=1,gold=len(g),he=len(h-g),hm=len(g-h),se=len(x-g),sm=len(g-x))
            if h != g or x != g:
                print(json.dumps([tag,text,sorted(g),sorted(h),sorted(x)],ensure_ascii=False),file=audit)
    all_rows = sum(stats.values(),Counter())
    (ROOT / f"{label}-{number}.json").write_text(json.dumps(stats))
    print(number, label, dict(all_rows),flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "prepare":
        prepare()
    else:
        subprocess.run(["cargo","build","--locked","--release","--manifest-path","tools/sentencex/Cargo.toml",
                        "--target-dir",str(TARGET)],check=True)
        for n in sys.argv[2:]:
            evaluate(int(n),sys.argv[1])
