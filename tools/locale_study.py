"""Compare two benchmark installations on local books, UD and paired verse windows."""
import csv
import io
import json
import random
import re
import subprocess
import sys
import zipfile
from collections import Counter
from pathlib import Path

from books import ROOT
from compare_sentencex import EXE
from verse_probe import JAVA, passages

CACHE = Path("../heurisplit-corpus")
OUTPUT = Path("build/locales")


def predict(tag, texts, previous):
    payload = "".join(tag+"\t"+s+"\n" for s in texts).encode()
    old = JAVA.copy()
    old[3] = previous
    for cmd in (old, JAVA, [EXE]):
        result = subprocess.run(cmd, input=payload, stdout=subprocess.PIPE, check=True)
        rows = [set(json.loads(row.split(b"\t")[-1])) for row in result.stdout.splitlines()]
        assert len(rows) == len(texts)
        yield rows


def annotated(tag, previous):
    sample = []
    for i in range(1, 11):
        for line in Path(f"build/rotations/{i}/{tag}.txt").read_text("utf8").splitlines():
            expected = {len(line[:j+1].encode("utf-16-le"))//2 for j,c in enumerate(line) if c=="\t"}
            sample.append((line.replace("\t", " "), expected))
    for name, rows in zip(("before","after","sx"), predict(tag,[s for s,_ in sample],previous), strict=True):
        print(tag, "UD", name, sum(len(a-g) for a,(_,g) in zip(rows,sample)),
              sum(len(g-a) for a,(_,g) in zip(rows,sample)), flush=True)


def verses(tag, previous):
    for start in (0, 1000):
        rows = []
        for path in sorted(ROOT.glob("*.verse.json")):
            if json.loads(path.read_text())[0] != tag:
                continue
            edition = path.name.split(".")[0]
            sample = list(passages(CACHE/"bibles"/(edition+".zip")))
            random.Random(edition).shuffle(sample)
            for _,chunk in sample[start:start+1000]:
                for numbered in (False, True):
                    parts = [f"{v} {s}" if numbered else s for v,s in chunk]
                    joins = [len((" ".join(parts[:j])+" ").encode("utf-16-le"))//2 for j in (1,2,3)]
                    rows.append((" ".join(parts),joins))
        if not rows:
            continue
        for name, predictions in zip(("before","after","sx"),predict(tag,[s for s,_ in rows],previous),strict=True):
            counts = Counter()
            for i in range(0,len(rows),2):
                for j in range(3):
                    a = rows[i][1][j] in predictions[i]
                    b = rows[i+1][1][j] in predictions[i+1]
                    counts["both" if a and b else "lost" if a else "added" if b else "neither"] += 1
            print(tag, start, name, dict(counts), flush=True)


def supplements(tag):
    rng = random.Random(1201)
    if tag == "ko":
        with zipfile.ZipFile(CACHE/"extra/koco.zip") as z:
            catalogue = csv.DictReader(io.StringIO(z.read("KoCoNovel-main/list_of_novels.csv").decode("utf-8-sig")))
            names = {r["ID"]:r["Korean Title"] for r in catalogue}
            paths = [s for s in z.namelist() if s.endswith("/text.jsonl")]
            rng.shuffle(paths)
            for i,path in enumerate(paths):
                title = names[str(int(path.split("/")[-2].split("_")[0]))]
                yield i%10+1, title, [json.loads(x)["text"] for x in z.read(path).splitlines()]
    if tag == "pl":
        books = json.loads(Path("build/polish.json").read_text("utf8"))
        names = {b["slug"]:b["title"] for b in books}
        for source in ("extra","plmore"):
            paths = sorted((CACHE/source).glob("*.txt"))
            rng.shuffle(paths)
            for i,path in enumerate(paths):
                text = path.read_text("utf8")
                if len(re.findall("[ąćęłńóśźż]",text)) < .023*len(text):
                    continue
                yield i%10+1, names[path.stem], text.split("-----")[0].split("\n\n")


def fiction(tag, previous):
    rows, titles = [], []
    for i in range(1,11):
        with (ROOT/f"raw{i}.tsv").open(encoding="utf8") as stream:
            for row in stream:
                _,lang,book,text,*_ = row.rstrip().split("\t")
                if tag == lang:
                    rows.append((i,book,text))
    for group,title,paragraphs in supplements(tag):
        titles.append(' '.join(title.split()))
        for paragraph in paragraphs:
            text = " ".join(paragraph.split())
            if len(text)>12:
                rows.append((group,'local-'+str(len(titles)),text))
    if not rows:
        return
    if titles:
        (OUTPUT/(tag+".titles")).write_bytes(("\n".join(sorted(titles))+"\n").encode())
    old,new,sx = predict(tag,[s for _,_,s in rows],previous)
    changes = []
    for (group,book,text),a,b,c in zip(rows,old,new,sx,strict=True):
        for i in sorted(a^b):
            left = text.encode("utf-16-le")[:2*i].decode("utf-16-le")
            changes.append((group,book,i in b,left,text[len(left):],i in c))
    (OUTPUT/(tag+".json")).write_text(json.dumps(changes))
    print(tag, "fiction", len(rows), "texts", len(set(b for _,b,_ in rows)), "added",
          sum(c[2] for c in changes), "removed", sum(not c[2] for c in changes),
          "books changed", len(set(c[1] for c in changes)), flush=True)


if __name__ == "__main__":
    OUTPUT.mkdir(exist_ok=True,parents=True)
    for tag in sys.argv[2:]:
        for probe in (annotated, verses, fiction):
            probe(tag,sys.argv[1])
