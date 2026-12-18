"""Build independent, freestanding x64 Windows DLLs with compilers on PATH."""
import subprocess as sp
from pathlib import Path
import os
import sys

Path("build").mkdir(exist_ok=True)
os.environ.setdefault("ZIG_GLOBAL_CACHE_DIR", str(Path("build/zig-cache").resolve()))
commands = {
    "c": "clang -target x86_64-windows-msvc -ffreestanding -fno-stack-protector -O2 -c native/heurisplit.c -o build/c.obj",
    "rust": "rustc --crate-type lib --emit=obj -C panic=abort -O native/heurisplit.rs -o build/rust.obj",
    "zig": "zig build-obj -target x86_64-windows-gnu native/heurisplit.zig -O ReleaseFast -femit-bin=build/zig.obj",
    "odin": "odin build native/odin -build-mode:obj -no-entry-point -ignore-vs-search -no-bounds-check -o:speed -out:build/odin.obj",
}
for lang in sys.argv[1:] or commands:
    print(lang, flush=True)
    sp.run(commands[lang].split(), check=True)
    extra = []
    if lang == "odin":
        # Odin emits the MSVC floating-point marker even with no FP operations.
        Path("build/marker.c").write_text("int _fltused = 0x9875;\n")
        sp.run("clang -target x86_64-windows-msvc -c build/marker.c -o build/marker.obj".split(), check=True)
        extra.append("build/marker.obj")
    sp.run(["ld.lld.exe", "-flavor", "link", "/dll", "/noentry", "/export:hs_keep", "/export:hs_suggest", "/export:hs_compact", "/nodefaultlib",
            f"/out:build/{lang}.dll", f"build/{lang}.obj", *extra], check=True)
