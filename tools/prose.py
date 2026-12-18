"""Score raw fiction without treating any candidate generator as ground truth."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import random
import subprocess
import sys

from books import ROOT
from compare_sentencex import EXE
from verse_probe import JAVA


def score(rotation):
    dest = ROOT/f"raw{rotation}.tsv"
    with (ROOT/"fiction.tsv").open(encoding="utf8") as stream:
        rows = [line.rstrip("\n").split("\t") for line in stream if line.startswith(str(rotation)+"\t")]
    assert rows
    with dest.with_suffix(".tmp").open("w", encoding="utf8") as f:
        for offset in range(0, len(rows), 12000):
            block = rows[offset:offset+12000]
            data = "".join(t+"\t"+s+"\n" for _,t,_,s in block).encode()
            j = subprocess.run(JAVA, input=data, stdout=subprocess.PIPE, check=True)
            x = subprocess.run([EXE], input=data, stdout=subprocess.PIPE, check=True)
            for row, a, b in zip(block, j.stdout.splitlines(), x.stdout.splitlines(), strict=True):
                print(*row, a.decode(), b.decode(), sep="\t", file=f)
    dest.with_suffix(".tmp").replace(dest)
    print(rotation, len(rows), flush=True)


def report():
    totals = defaultdict(Counter)
    samples = defaultdict(list)
    books = set()
    rng = random.Random(19317)
    for rotation in range(1,11):
        with (ROOT/f"raw{rotation}.tsv").open(encoding="utf8") as lines:
            for line in lines:
                r, tag, book, text, *data = line.rstrip("\n").split("\t")
                icu, h, x = (set(json.loads(v)) for v in data)
                stats = totals[r,tag]
                stats["books"] += book not in books
                books.add(book)
                stats.update(paragraphs=1, words=len(text.split()), hs=len(h), sx=len(x),
                             veto=len(icu-h), suggested=len(h-icu))
                for label, offsets in [("shared",h&x),("hs",h-x),("sx",x-h)]:
                    for pos in sorted(offsets):
                        stats[label+"_breaks"] += 1
                        if tag != "en":
                            continue
                        # Reservoir sample within each stratum. Labels stay hidden during review.
                        take = 20 if label=="shared" else 10
                        k = stats[label+"_breaks"]
                        index = k-1 if k<=take else rng.randrange(k)
                        if index < take:
                            buf = text.encode("utf-16-le")
                            left = buf[:2*pos].decode("utf-16-le")
                            right = buf[2*pos:].decode("utf-16-le")
                            samples[r,label][index:index+1] = [[r,book,pos,left,right,label]]
        print(rotation, dict(totals[str(rotation),"en"]), flush=True)
    audit = sum(samples.values(), [])
    rng.shuffle(audit)
    (ROOT/"audit.json").write_text(json.dumps(audit))
    (ROOT/"counts.json").write_text(json.dumps([[*k,v] for k,v in totals.items()]))


if __name__ == "__main__":
    for item in sys.argv[1:]:
        if item == "report":
            report()
        else:
            score(int(item))
