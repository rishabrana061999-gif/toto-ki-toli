#!/usr/bin/env python3
"""titles.txt ke jo title titles/ mein nahi hain, unhe banata hai."""
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
bad = 0
for raw in open("titles.txt", encoding="utf-8"):
    text, _, colors = raw.partition("#")
    lines = [s.strip() for s in text.split("|") if s.strip()][:3]
    if not lines:
        continue
    name = re.sub(r"[^a-z0-9]+", "_", " ".join(lines).lower()).strip("_")[:50]
    out = os.path.join("titles", name + ".webm")
    if os.path.exists(out):
        print("[hai] ", name)
        continue
    colors = re.sub(r"\s", "", colors) or "white,yellow,red"
    r = subprocess.run([sys.executable, os.path.join(HERE, "title3d.py"), "--colors", colors, "--out", out, "--", *lines])
    bad += r.returncode != 0
    print("[ok]  " if r.returncode == 0 else "[fail]", name, flush=True)
sys.exit(1 if bad else 0)
