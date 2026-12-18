"""Find new, out-of-sample contexts for a frozen list of reporting verbs."""
from books import CACHE, ROOT
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import random
import re
import sys
import subprocess
from verse_probe import JAVA
from compare_sentencex import EXE

VERBS = ("countered muttered observed returned responded echoed retorted begged inquired enquired "
         "repeated protested interrupted remarked insisted gasped grumbled growled sighed screamed "
         "laughed snapped declared stammered ventured suggested says asks")
CANDIDATE = re.compile(r"""[!?][”’"'] (?=(?:""" + "|".join(VERBS.split()) + r")\b)")


def fingerprint(s):
    return hashlib.sha256(s.casefold().encode()).digest()


def fresh(path):
    import duckdb
    db = duckdb.connect(config={"threads":1})
    out = []
    data = db.execute("select id, text from read_parquet(?)", [str(path)])
    while rows := data.fetchmany(8):
        for edition, text in rows:
            book = edition.split("-")[0]
            if not text or book not in eligible:
                continue
            body = text[len(text)//12:-len(text)//12].replace("\r","")
            for p in body.split("\n\n")[1:-1]:
                if 80 <= len(p) <= 1600 and ("?" in p or "!" in p):
                    s = " ".join(p.split())
                    if CANDIDATE.search(s) and fingerprint(s) not in used:
                        out.append((book,s))
    db.close()
    return out


def report(rows,new):
    data=''.join('en\t'+text+'\n' for _,text in rows).encode()
    old=list(JAVA);old[3]=sys.argv[2]
    prev,now,sx=[subprocess.run(cmd,input=data,stdout=subprocess.PIPE,check=True).stdout.splitlines() for cmd in (old,JAVA,[EXE])]
    removed=[]
    for (b,text),x,y,z in zip(rows,prev,now,sx,strict=True):
        a,c,d=[set(json.loads(t.split(b'\t')[-1])) for t in (x,y,z)]
        assert c <= a
        for i in sorted(a-c):
            left=text.encode('utf-16-le')[:2*i].decode('utf-16-le')
            removed.append((b,left,text[len(left):],i in d))
    print(new,len(rows),len(removed),len({b for b,*_ in removed}),sum(t[-1] for t in removed))
    random.Random(1677).shuffle(removed)
    (ROOT/(new+'.json')).write_text(json.dumps(removed))

if __name__ == "__main__" and sys.argv[1:2] == ["review"]:
    with (ROOT/"new.tsv").open(encoding="utf8") as f:
        report([line.rstrip("\n").split("\t") for line in f], "fresh")
    with (ROOT/"fiction.tsv").open(encoding="utf8") as f:
        rows = []
        for line in f:
            r,tag,b,s = line.rstrip("\n").split("\t")
            if tag=="en" and CANDIDATE.search(s):
                rows.append((b,s))
        report(rows,"prior")
elif __name__ == "__main__":
    eligible, used = set(),set()
    with (ROOT/"fiction.tsv").open(encoding="utf8") as f:
        for line in f:
            r,t,b,s = line.rstrip("\n").split("\t")
            used.add(fingerprint(s))
            if t=="en":
                eligible.add(b)
    with ThreadPoolExecutor(3) as pool, (ROOT/"new.tsv").open("w", encoding="utf8") as out:
        for batch in pool.map(fresh, sorted(CACHE.glob("en-*.parquet"))):
            for book,s in batch:
                k = fingerprint(s)
                if k not in used:
                    print(book,s,sep="\t",file=out)
                    used.add(k)
