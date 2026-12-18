"""Compare four native DLLs with Kotlin on ICU offsets, fixture gaps and edge cases."""
from collections import Counter
import ctypes as c
import json
from functools import cache
from pathlib import Path
import subprocess
import sys
import unicodedata

U = c.c_uint16
P = c.POINTER(U)
I = c.c_uint32
Callback = c.CFUNCTYPE(c.c_int, I)


@Callback
@cache
def classify(cp):
    char = chr(cp)
    cat = unicodedata.category(char)
    space = cat[0] == "Z" or cp in range(9,14) or cp in range(28,32)
    return space | char.isalpha()*2 | char.isupper()*4 | char.isdecimal()*8 | (cat[0]=="M")*16


def units(data):
    return (U * (len(data)//2)).from_buffer_copy(data)


def load(name):
    dll = c.CDLL(str(Path(f"build/{name}.dll").resolve()))
    fn = dll.hs_keep
    fn.argtypes = [P, P, I, I, Callback]
    fn.restype = c.c_int
    dll.hs_suggest.argtypes = fn.argtypes
    dll.hs_compact.argtypes = [P, P, I, c.POINTER(I), I]
    dll.hs_compact.restype = I
    return fn, dll.hs_suggest, dll.hs_compact


ports = {name:load(name) for name in ("rust","c","zig","odin")}
packs = {f.stem:units(f.read_bytes()) for f in Path("build/packs").glob("*.bin")}
expected_tags = set(json.loads(Path("rules.json").read_text(encoding="utf8")))
if set(packs) != expected_tags:
    raise AssertionError("Missing or obsolete binary rule packs")
counts = Counter()
mode_name = "compare" if sys.argv[1:2] == ["--compare"] else "score"
folders = sys.argv[2:] if mode_name == "compare" else sys.argv[1:]
for mode, path in [("fixtures","benchmark/fixtures"),("challenge","benchmark/english.tsv"),
                   *((mode_name,path) for path in folders)]:
    vectors = Path("build/vectors.tsv")
    subprocess.run(["java", "-Dvectors="+str(vectors), "-cp", "benchmark/build/install/benchmark/lib/*",
                    "Bench", mode, path], check=True)
    seen = set()
    i = 0
    with vectors.open(encoding="utf8") as stream:
        for i,line in enumerate(stream,1):
            tag, pos, expected, added, text = line.rstrip("\r\n").split("\t",4)
            data = units(text.encode("utf-16-le"))
            if pos == "C":
                original, wanted = json.loads(expected), json.loads(added)
                for name, (_, _, compact) in ports.items():
                    offsets = (I * len(original))(*original)
                    count = compact(packs.get(tag), data, len(data), offsets, len(original))
                    if count != len(wanted) or offsets[:count] != wanted:
                        raise AssertionError((name, tag, mode, i, "compact"))
                continue
            for name, (fn,suggest,_) in ports.items():
                result = fn(packs.get(tag), data, len(data), int(pos), classify)
                if suggest(packs.get(tag), data, len(data), int(pos), classify) != int(added):
                    raise AssertionError((name,tag,mode,i,pos,"suggest"))
                if result != int(expected):
                    raise AssertionError((name,tag,mode,i,pos,expected,result))
            seen.add(tag)
            counts[tag] += 1
    if mode == "fixtures" and seen != expected_tags:
        raise AssertionError(("Missing fixture coverage", expected_tags - seen))
    if not i:
        raise ValueError("No vectors")
if not packs.keys() <= counts.keys():
    raise ValueError("Missing locale")
print(dict(counts),sum(counts.values()),list(ports))
