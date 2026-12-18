"""Summarize paired runs and isolate English GUM fiction from mixed genres."""
import json
import re
from collections import Counter
from pathlib import Path

from rotations import ROOT, LANGS


def fiction(path):
    active = False
    sentences = set()
    for line in path.read_text("utf8").splitlines():
        if line.startswith("# newdoc"):
            active = line.startswith("# newdoc id = GUM_fiction_")
        if active and line.startswith("# text ="):
            sentences.add(line[8:].replace("\t", " ").strip())
    return sentences


def errors(label, n):
    result = {}
    for line in (ROOT / f"{label}-{n}.jsonl").read_text("utf8").splitlines():
        tag, text, g, h, x = json.loads(line)
        result[tag, text] = set(g), set(h), set(x)
    return result


def summarize(numbers, sentences):
    total = Counter()
    prose = Counter()
    kinds = Counter()
    for n in numbers:
        subset = set()
        for row in (ROOT / str(n) / "en.txt").read_text("utf8").splitlines():
            parts = row.split("\t")
            if set(parts) <= sentences:
                subset.add(" ".join(parts))
                prose.update(rows=1, gold=len(parts)-1)
        old, new = (errors(label,n) for label in ("baseline","tuned"))
        a,b = (json.loads((ROOT / f"{label}-{n}.json").read_text()) for label in ("baseline","tuned"))
        for tag in LANGS:
            assert all(a[tag][k] == b[tag][k] for k in ("rows","gold","se","sm"))
            total.update(b[tag])
            total.update(old_extra=a[tag]["he"], old_missed=a[tag]["hm"])
        for key in old.keys() | new.keys():
            tag, text = key
            g, _, x = old[key] if key in old else new[key]
            _, before, _ = old.get(key, (g,g,g))
            _, after, _ = new.get(key, (g,g,g))
            if tag == "en" and text in subset:
                prose.update(old_extra=len(before-g), old_missed=len(g-before),
                             he=len(after-g), hm=len(g-after), se=len(x-g), sm=len(g-x))
            for pos in before - g - after:
                prefix = text.encode("utf-16-le")[:2*pos].decode("utf-16-le")
                if prefix.endswith("?") and re.match(r"[a-zA-Z0-9_]{1,32}=", text[len(prefix):]):
                    kinds["query"] += 1
                elif re.fullmatch(r"[0-9]{1,2}\.\s+", prefix):
                    kinds["number"] += 1
                else:
                    kinds["other"] += 1
    print(numbers, dict(total), dict(kinds), "fiction", dict(prose))


if __name__ == "__main__":
    corpus = fiction(Path("build/gum-train.conllu"))
    for group in [range(1,8), range(8,11)]:
        summarize(group, corpus)
