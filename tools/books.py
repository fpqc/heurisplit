"""Local Gutenberg fiction samples. Run from the repository root with DuckDB."""
from pathlib import Path
import csv
import gzip
import hashlib
import json
import random
import re
import sys
import unicodedata

ROOT = Path("build/prose")
CACHE = Path("../heurisplit-corpus/books")


def key(s):
    return "".join(c for c in unicodedata.normalize("NFKD", s.casefold()) if c.isalnum())


def catalog(path):
    rows = {}
    with gzip.open(path, "rt", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            authors = [s.strip() for s in row["Authors"].split(";") if "[" not in s]
            if len(authors) != 1 or authors[0] != row["Authors"].split(";")[0].strip():
                continue
            author = authors[0]
            if not author or author.lower() in ("anonymous", "various", "unknown"):
                continue
            if not re.search(r"\bfiction\b", row["Subjects"], re.I):
                continue
            if re.search(r"non-fiction|history and criticism|bibliography|bible", row["Subjects"], re.I):
                continue
            name = key(re.sub(r",? *\d{3,4}[-?0-9 ]*$", "", author))
            if name:
                rows[row["Text#"]] = name, row["Title"], row["Language"]
    return rows


def extract(source, rows):
    import duckdb
    dest = ROOT / (source.stem+".jsonl")
    if dest.exists():
        return
    db = duckdb.connect(config={"threads": 2})
    # Select one encoding per ID later, independently of shard order.
    batch = db.execute("select id, text from read_parquet(?)", [str(source)])
    count = 0
    with dest.with_suffix(".tmp").open("w", encoding="utf8") as out:
        while group := batch.fetchmany(16):
            for edition, text in group:
                book = edition.split("-")[0]
                if book not in rows or rows[book][2] != source.name[:2]:
                    continue
                if not text or len(text) < 5000:
                    continue
                body = text[len(text)//12: -len(text)//12].replace("\r", "")
                paragraphs = [p for p in body.split("\n\n")[1:-1] if 80 <= len(p) <= 1600]
                random.Random("fiction-"+book).shuffle(paragraphs)
                sample = []
                for paragraph in paragraphs:
                    s = " ".join(paragraph.split())
                    if len(s) < 80 or "gutenberg" in s.lower() or "\ufffd" in s:
                        continue
                    if sum(map(str.isalpha, s)) < len(s)*.55:
                        continue
                    sample.append(s)
                    if len(sample) == 24:
                        break
                if sample:
                    print(json.dumps([book, edition, sample], ensure_ascii=False), file=out)
                    count += 1
    db.close()
    dest.with_suffix(".tmp").replace(dest)
    print(source.name, count, flush=True)


def assemble(rows):
    books = {}
    for path in sorted(ROOT.glob("*-of-*.jsonl")):
        for line in path.read_text("utf8").splitlines():
            book, edition, sample = json.loads(line)
            if book in rows and (book not in books or edition < books[book][0]):
                books[book] = edition, sample
    titles, seen = set(), set()
    with (ROOT/"fiction.tsv").open("w", encoding="utf8") as out:
        for book in sorted(books, key=int):
            author, title, lang = rows[book]
            identity = lang, key(title)
            if identity in titles:
                continue
            titles.add(identity)
            rotation = int(hashlib.sha256(author.encode()).hexdigest(), 16) % 10 + 1
            for text in books[book][1]:
                fingerprint = hashlib.sha256(text.casefold().encode()).digest()
                if fingerprint not in seen:
                    seen.add(fingerprint)
                    print(rotation, lang, book, text, sep="\t", file=out)


if __name__ == "__main__":
    ROOT.mkdir(exist_ok=True, parents=True)
    rows = catalog(sys.argv[1])
    for path in sorted(CACHE.glob("*.parquet")):
        extract(path, rows)
    if "--assemble" in sys.argv:
        assemble(rows)
