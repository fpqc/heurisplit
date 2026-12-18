"""Read local metadata only. Never use a filename as a fallback title."""
import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import unicodedata
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def describe(row):
    with zipfile.ZipFile(row.split("\t", 1)[1]) as book:
        def xml(name):
            with book.open(name) as f:
                data = f.read(8_000_001)
            if len(data) > 8_000_000 or b'<!ENTITY' in data.upper():
                raise ValueError("Unexpected package metadata")
            return ET.fromstring(data)
        package = xml(xml("META-INF/container.xml").find(".//{*}rootfile").attrib["full-path"])
        metadata = package.find("{*}metadata")

        def field(key):
            node = metadata.find("{*}" + key)
            return " ".join("".join(node.itertext()).split()) if node is not None else ""

        code = field("language").lower().replace("_", "-").split("-")[0]
        code = "en" if code == "eng" else code
        title = unicodedata.normalize("NFC", field("title"))
        if not title or not code.isascii() or not code.isalpha() or len(code) not in (2, 3):
            raise ValueError("Check missing title or language")
        return code, title


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    groups = defaultdict(list)
    for code, name in json.loads((ROOT / "tools/sources.json").read_text()).items():
        groups[code].append("Universal Dependencies " + name)
    with ThreadPoolExecutor(6) as pool:
        tasks = [pool.submit(describe, row) for row in args.manifest.read_text('utf8').splitlines()]
        bad = []
        for i, task in enumerate(tasks):
            try:
                code, title = task.result()
                groups[code].append(title)
            except Exception as e:
                bad.append((i, type(e).__name__))
    if bad:
        raise SystemExit(str((len(bad), bad[:10])))
    dest = ROOT / "titles"
    dest.mkdir(exist_ok=True)
    for code, titles in groups.items():
        (dest / (code+".txt")).write_bytes(("\n".join(sorted(titles, key=str.casefold))+"\n").encode())
    print(len(tasks), len(groups))


if __name__ == "__main__":
    main()
