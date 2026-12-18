"""Optional, local CPU benchmark. Requires prepared UD test files and installDist."""
import hashlib
import json
from pathlib import Path
import statistics
import subprocess
from time import perf_counter
from urllib.request import urlopen

import numpy as np
import onnxruntime as ort

REVISION = "12d648ff9d48224c42b9e62400b934f042f77160"
BASE = f"https://raw.githubusercontent.com/dell-research-harvard/nnsplit/{REVISION}/models"
LIB = "benchmark/build/install/benchmark/lib/*"
ROOT = Path("build/neural")
SAMPLES = ROOT / "samples"
MODELS = json.loads(Path("tools/nnsplit.json").read_text())


def model(tag):
    path = ROOT / f"{tag}.onnx"
    if not path.exists():
        with urlopen(f"{BASE}/{tag}/model.onnx", timeout=60) as response:
            data = response.read()
        if hashlib.sha256(data).hexdigest() != MODELS[tag]:
            raise ValueError(tag)
        path.write_bytes(data)
    if hashlib.sha256(path.read_bytes()).hexdigest() != MODELS[tag]:
        raise ValueError(tag)
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = opts.inter_op_num_threads = 1
    session = ort.InferenceSession(str(path), opts, providers=["CPUExecutionProvider"])
    meta = json.loads(session.get_modelmeta().custom_metadata_map["split_sequence"])
    if meta["instructions"][0] != ["Sentence", {"PredictionIndex": 0}]:
        raise ValueError("Unexpected segmentation head")
    return session


def units(s):
    return len(s.encode("utf-16-le")) // 2


def boundaries(session, text):
    data = text.encode()
    raw = np.pad(np.frombuffer(data, np.uint8), (5, 5 + len(data) % 2))
    total = np.zeros(len(raw), np.float32)
    counts = np.zeros_like(total)
    last = max(len(raw) - 500, 0)
    starts = [*range(0, last, 250), last]
    # One paragraph per request, batching its overlapping windows.
    windows = np.stack([raw[i:i+500] for i in starts])
    logits = session.run(None, {"input": windows})[0][:, :, 0]
    for i, row in zip(starts, logits, strict=True):
        total[i:i+500] += 1 / (1 + np.exp(-row))
        counts[i:i+500] += 1
    probabilities = (total / counts)[5:5 + len(data)]
    result = set()
    for end in np.flatnonzero(probabilities > 0.8):
        index = int(end) + 1
        while index < len(data) and data[index] & 192 == 128:
            index += 1
        start = len(data[:index].decode())
        while start < len(text) and text[start].isspace():
            start += 1
        if 0 < start < len(text):
            result.add(units(text[:start]))
    return result


def compare(tag):
    rows = Path(f"build/test/{tag}.txt").read_text("utf8").splitlines()
    eligible = (line for line in rows if "\t" in line)
    sample = sorted(eligible, key=lambda row: hashlib.sha256(row.encode()).digest())[:64]
    if len(sample) != 64:
        raise ValueError("Need 64 multi-sentence groups")
    (SAMPLES / (tag+".txt")).write_bytes(("\n".join(sample)+"\n").encode())
    texts = [row.replace("\t"," ") for row in sample]
    gold = [{units(text[:i+1]) for i,c in enumerate(row) if c=="\t"}
            for text,row in zip(texts,sample)]
    audit = subprocess.run(["java", "-Daudit=true", "-Dstderr.encoding=UTF-8", "-cp", LIB,
                            "Bench", "score", str(SAMPLES), tag], capture_output=True, check=True)
    checked = [line.split("\t",4) for line in audit.stderr.decode().split("\n") if line.startswith(tag+"\t")]
    for row, expected, text in zip(checked, gold, texts, strict=True):
        if row[4].rstrip("\r") != text or set(json.loads(row[1])) != expected:
            raise ValueError("Reference offset mismatch")
    session = model(tag)
    times = []
    for _ in range(4):
        start = perf_counter()
        output = [boundaries(session, text) for text in texts]
        times.append(perf_counter()-start)
    extra = sum(len(a-b) for a,b in zip(output,gold))
    missed = sum(len(b-a) for a,b in zip(output,gold))
    size = sum(map(units,texts))
    print(tag, size, sum(map(len,gold)), extra, missed, round(extra+0.3*missed,1),
          round(statistics.median(times[1:])*1e9/size, 2), flush=True)


if __name__ == "__main__":
    SAMPLES.mkdir(parents=True, exist_ok=True)
    print("NNSplit: language, UTF-16 units, gold, extra, missed, cost, ms per million")
    for language in MODELS:
        compare(language)
    subprocess.run(["java","-cp",LIB,"Bench","score",str(SAMPLES),*MODELS],check=True)
    subprocess.run(["java",f"-Dsamples={SAMPLES}","-cp",LIB,"Speed",*MODELS],check=True)
