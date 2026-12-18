"""Compare both splitters at identical UTF-16 offsets. Run after :benchmark:installDist."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import subprocess
import sys

TARGET = Path("build/sentencex")
EXE = TARGET / "release" / ("sxbench.exe" if sys.platform == "win32" else "sxbench")


def compare(path):
    mode = "challenge" if path.is_file() else "compare"
    bench = subprocess.run([
        "java", "-Dstderr.encoding=UTF-8", "-Daudit=true", "-cp", "benchmark/build/install/benchmark/lib/*",
        "Bench", mode, str(path)
    ], capture_output=True, check=True)
    rows = [line.rstrip("\r").split("\t", 4) for line in bench.stderr.decode().split("\n")
            if line.count("\t") == 4]
    if not rows or len(rows) != sum(int(line.split()[1]) for line in bench.stdout.splitlines()):
        raise ValueError("Incomplete audit")
    data = "".join(tag+"\t"+text+"\n" for tag, _, _, _, text in rows).encode()
    result = subprocess.run([EXE], input=data, stdout=subprocess.PIPE, check=True)
    stats = defaultdict(Counter)
    for (tag, expected, _, kept, text), raw in zip(rows, result.stdout.splitlines(), strict=True):
        gold, hs, sx = (set(json.loads(s)) for s in (expected, kept, raw))
        stats[tag].update(gold=len(gold), he=len(hs-gold), hm=len(gold-hs), se=len(sx-gold), sm=len(gold-sx))
    stats["total"] = sum(stats.values(), Counter())
    print(path, "gold HS-extra HS-missed SX-extra SX-missed HS-cost SX-cost")
    for tag, counts in stats.items():
        g, a, b, c, d = (counts[k] for k in ("gold", "he", "hm", "se", "sm"))
        print(tag, g, a, b, c, d, f"{a+.3*b:.1f}", f"{c+.3*d:.1f}")


if __name__ == "__main__":
    subprocess.run(["cargo", "build", "--release", "--locked", "--manifest-path",
                    "tools/sentencex/Cargo.toml", "--target-dir", str(TARGET)], check=True)
    for sample in sys.argv[1:] or ["build/test", "benchmark/english.tsv"]:
        compare(Path(sample))
