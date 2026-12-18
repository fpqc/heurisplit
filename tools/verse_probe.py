"""Compare identical consecutive verses with and without bare inline verse numbers."""
import collections
import csv
import json
import os
import random
import re
import subprocess
import zipfile
from pathlib import Path

from books import ROOT

LANG = dict(zip("eng deu fra spa ita por nld pol rus ukr bel est tur ind vie arb hin kor".split(),
                "en de fr es it pt nl pl ru uk be et tr id vi ar hi ko".split()))
JAVA = ["java", "-Xmx1g", "-cp", os.environ.get("HEURISPLIT_CLASSPATH", "benchmark/build/install/benchmark/lib/*"), "Prose"]


def passages(path):
    chapters = collections.defaultdict(list)
    with zipfile.ZipFile(path) as z:
        text = z.read(path.stem+"_vpl.txt").decode("utf-8-sig")
    for row in text.splitlines():
        m = re.fullmatch(r"(\S+ \d+):(\d+)\s+(.+)", row)
        if m:
            chapters[m[1]].append((int(m[2]), " ".join(m[3].split())))
    for ref, lines in chapters.items():
        for i in range(0, len(lines)-3, 4):
            chunk = lines[i:i+4]
            if all(v == chunk[0][0]+j and s for j,(v,s) in enumerate(chunk)):
                yield ref, chunk


def probe(path, tag):
    dest = ROOT / (path.stem+".verse.json")
    if dest.exists():
        return
    rng = random.Random(path.stem)
    sample = list(passages(path))
    rng.shuffle(sample)
    rows, joins = [], []
    for ref, chunk in sample[:1000]:
        for numbered in (False, True):
            parts = [f"{v} {s}" if numbered else s for v,s in chunk]
            rows.append(tag+"\t"+" ".join(parts)+"\n")
            joins.append([len((" ".join(parts[:j])+" ").encode("utf-16-le"))//2 for j in (1,2,3)])
    data = subprocess.run(JAVA, input="".join(rows).encode(), stdout=subprocess.PIPE, check=True)
    starts = [set(json.loads(line.split(b"\t")[1])) for line in data.stdout.splitlines()]
    assert len(starts) == len(joins) and starts, path
    counts = collections.Counter()
    cases = collections.defaultdict(list)
    for i,(ref,chunk) in enumerate(sample[:1000]):
        for j in range(3):
            plain = joins[2*i][j] in starts[2*i]
            pos = joins[2*i+1][j]
            numbered = pos in starts[2*i+1]
            v, right = chunk[j+1]
            after = pos+len(str(v))+1 in starts[2*i+1]
            counts["after_number"] += after
            kind = ("both" if numbered else "lost") if plain else ("added" if numbered else "neither")
            counts[kind] += 1
            if len(cases[kind]) < 12:
                cases[kind].append([ref,v,chunk[j][1][-80:],right[:80]])
    dest.write_text(json.dumps([tag,counts,cases]))
    print(tag, path.stem, counts, flush=True)


if __name__ == "__main__":
    ROOT.mkdir(exist_ok=True, parents=True)
    editions = {r["translationId"]:r for r in csv.DictReader(
        open("build/translations.csv", encoding="utf-8-sig"))}
    for archive in sorted(Path("../heurisplit-corpus/bibles").glob("*.zip")):
        probe(archive, LANG[editions[archive.stem]["languageCode"]])
