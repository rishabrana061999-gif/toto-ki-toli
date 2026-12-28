#!/usr/bin/env python3
"""Openverse se asli (recorded) sound effects laata hai, reel ke liye chhote clips banata hai.

  python fetch_sfx.py                      # neeche ki DEFAULT list
  python fetch_sfx.py "door slam" "car horn"
  python fetch_sfx.py --max-sec 1.5 "boing"

Sirf CC0 / Public Domain clips leta hai (commercial use ok, credit zaroori nahi).
Output: sfx/<naam>.wav aur sfx/credits.json. Chahiye: Python 3.8+ aur ffmpeg.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

API = "https://api.openverse.org/v1/audio/"
HEADERS = {"User-Agent": "TotoKiToli-sfx/1.0"}
FREE = {"cc0", "pdm"}
DEFAULT = ["door slam", "car horn", "cartoon boing", "whoosh", "sneeze",
           "crowd laugh", "plate break", "footsteps running", "whistle blow",
           "train horn"]


def get(url, limit=30_000_000):
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=40) as r:
                data = r.read(limit + 1)
            if len(data) > limit:
                raise ValueError("file bahut badi hai")
            return data
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or attempt == 3:
                raise
            time.sleep(5 * 2 ** attempt)


def search(query):
    params = urllib.parse.urlencode(
        {"q": query, "license": "cc0,pdm", "page_size": 20})
    results = json.loads(get(API + "?" + params)).get("results", [])
    words = query.lower().split()

    def rank(r):
        title = (r.get("title") or "").lower()
        # title me shabd mile to pehle; phir chhota clip pehle (duration ms me)
        return (-sum(w in title for w in words), r.get("duration") or 10**9)

    ok = [r for r in results
          if r.get("license") in FREE
          and str(r.get("url", "")).startswith("https://")
          and (r.get("duration") or 0) <= 60_000]
    return sorted(ok, key=rank)


def make_clip(raw, out, max_sec):
    """Shuru ki khamoshi hatao, chhota karo, volume barabar karo, end fade."""
    fade = min(0.15, max_sec / 4)
    af = ("silenceremove=start_periods=1:start_threshold=-45dB,"
          f"atrim=0:{max_sec},loudnorm=I=-16:TP=-1.5,"
          f"areverse,afade=t=in:d={fade},areverse")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", raw, "-vn", "-af", af,
                    "-ar", "48000", "-ac", "2", out], check=True)
    if os.path.getsize(out) < 10_000:   # ~0.05 sec se kam = khaali clip
        raise ValueError("clip khaali nikli")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("queries", nargs="*")
    p.add_argument("--out", default="sfx")
    p.add_argument("--max-sec", type=float, default=2.0)
    a = p.parse_args()
    if a.max_sec <= 0:
        p.error("--max-sec 0 se bada hona chahiye")
    os.makedirs(a.out, exist_ok=True)
    credits_path = os.path.join(a.out, "credits.json")
    credits = {}
    if os.path.exists(credits_path):
        with open(credits_path, encoding="utf-8") as f:
            credits = json.load(f)

    failed = []
    for q in a.queries or DEFAULT:
        name = re.sub(r"[^a-z0-9]+", "_", q.lower()).strip("_") or "sfx"
        out = os.path.join(a.out, name + ".wav")
        if os.path.exists(out) and name in credits:
            print(f"[hai]  {name}")
            continue
        done = False
        try:
            found = search(q)
        except Exception as e:
            print(f"[fail] {q}: search nahi hua: {e}")
            failed.append(q)
            continue
        for r in found[:5]:
            tmp = tempfile.NamedTemporaryFile(delete=False)
            part = out + ".part.wav"
            try:
                tmp.write(get(r["url"]))
                tmp.close()
                make_clip(tmp.name, part, a.max_sec)
                os.replace(part, out)
                credits[name] = {k: r.get(k) for k in (
                    "title", "creator", "license", "license_url",
                    "foreign_landing_url", "source")}
                done = True
                print(f"[ok]   {name}: {r.get('title')} ({r.get('license')})")
                break
            except Exception as e:
                print(f"       agla try, {r.get('title')}: {e}")
            finally:
                tmp.close()
                os.unlink(tmp.name)
                if os.path.exists(part):
                    os.unlink(part)
        if not done:
            print(f"[fail] {q}: CC0 clip nahi mili, doosre shabd try karo")
            failed.append(q)
        time.sleep(1)

    with open(credits_path, "w", encoding="utf-8") as f:
        json.dump(credits, f, ensure_ascii=False, indent=2)
    if failed:
        print("Nahi mile:", ", ".join(failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
