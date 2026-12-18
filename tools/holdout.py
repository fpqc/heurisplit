"""Fresh parallel-text evaluation. Never use these results to tune and still claim a blind test."""
from pathlib import Path
import subprocess
import sys
from urllib.request import urlopen

REV = "8a8758a392e429432f6e95fcac1445550a4d3ccd"
CODES = dict(zip("ar be de en es et fr hi id it ko nl pl pt ru tr uk vi".split(),
    "arb_Arab bel_Cyrl deu_Latn eng_Latn spa_Latn est_Latn fra_Latn hin_Deva ind_Latn ita_Latn kor_Hang nld_Latn pol_Latn por_Latn rus_Cyrl tur_Latn ukr_Cyrl vie_Latn".split(),strict=True))
PUD = "--pud" in sys.argv
DEST = Path("build/pud" if PUD else "build/flores")
PUD_LANGS = dict(zip("ar de en es fr hi id it ko pl pt ru tr".split(),
    "Arabic German English Spanish French Hindi Indonesian Italian Korean Polish Portuguese Russian Turkish".split(), strict=True))


def prepare():
    DEST.mkdir(exist_ok=True,parents=True)
    for tag, code in (PUD_LANGS if PUD else CODES).items():
        path = DEST / (tag+".txt")
        if path.exists():
            continue
        url = f"https://huggingface.co/datasets/DGME/FLORES-200/resolve/{REV}/devtest/{code}.devtest"
        if PUD:
            url = f"https://raw.githubusercontent.com/UniversalDependencies/UD_{code}-PUD/r2.16/{tag}_pud-ud-test.conllu"
        with urlopen(url, timeout=45) as f:
            raw = f.read().decode("utf8").splitlines()
        if PUD:
            raw = [s[8:] for s in raw if s.startswith("# text =")]
        lines = [" ".join(s.split()) for s in raw]
        if len(lines) != (1000 if PUD else 1012) or not all(lines):
            raise ValueError((tag,len(lines)))
        rows = ["\t".join(lines[i:i+4]) for i in range(0,len(lines),4)]
        path.write_bytes(("\n".join(rows)+"\n").encode())
        print(tag,len(rows),flush=True)


def evaluate():
    from compare_nnsplit import MODELS, model, boundaries, units
    subprocess.run([sys.executable,"tools/compare_sentencex.py",str(DEST)], check=True)
    print("NNSplit language gold extra missed cost",flush=True)
    for tag in MODELS:
        if PUD and tag not in PUD_LANGS:
            continue
        engine = model(tag)
        extra = missed = count = 0
        for row in (DEST/(tag+".txt")).read_text("utf8").splitlines():
            text = row.replace("\t"," ")
            expected = {units(text[:i+1]) for i,c in enumerate(row) if c=="\t"}
            got = boundaries(engine,text)
            extra += len(got-expected)
            missed += len(expected-got)
            count += len(expected)
        print(tag,count,extra,missed,round(extra+0.3*missed,1),flush=True)


if __name__ == "__main__":
    prepare()
    if "--prepare-only" not in sys.argv:
        evaluate()
