#!/usr/bin/env python3
"""Asli sound effects laata hai (Openverse), Earshot se parakhta hai, aur reel ke liye saaf clips banata hai.

  python fetch_sfx.py                      # sounds.txt ki list
  python fetch_sfx.py "door slam" "car horn"
  python fetch_sfx.py --redo "whistle blow"  # purani clip badlo

Har sound ke liye:
  1. Openverse se kai recordings (sirf CC0 / Public Domain) aati hain.
  2. Earshot har ek ko "sunkar" z number deta hai: 3+ pakka, 2+ theek, 2 se kam = galat ho sakti hai.
  3. Sabse achhi rakhi jaati hai. Koi theek na ho to Earshot khud sound banata hai.
Output: sfx/<naam>.wav aur sfx/credits.json. Earshot na ho to bhi chalta hai, bas parakh nahi hoti.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

API = "https://api.openverse.org/v1/audio/"
HEADERS = {"User-Agent": "TotoKiToli-sfx/2.0"}
FREE = {"cc0", "pdm"}
OK_Z = 2.0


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


def search(query, max_ms=60_000):
    params = urllib.parse.urlencode(
        {"q": query, "license": "cc0,pdm", "page_size": 20})
    results = json.loads(get(API + "?" + params)).get("results", [])
    words = query.lower().split()

    def rank(r):
        title = (r.get("title") or "").lower()
        if max_ms > 60_000:   # music: chhota hona fayda nahi, API ka kram rakho
            return -sum(w in title for w in words)
        # title me shabd mile to pehle; phir chhota clip pehle (duration ms me)
        return (-sum(w in title for w in words), r.get("duration") or 10**9)

    ok = [r for r in results
          if r.get("license") in FREE
          and str(r.get("url", "")).startswith("https://")
          and (12_000 if max_ms > 60_000 else 0) <= (r.get("duration") or 0) <= max_ms]
    return sorted(ok, key=rank)


def loud_part(src, sec):
    """Lambi music file ka sabse josh wala hissa: kahan se shuru karein (second)."""
    raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", src, "-vn", "-ac", "1", "-ar", "4000",
                          "-f", "s16le", "-"], check=True, capture_output=True).stdout
    import array
    a = array.array("h")
    a.frombytes(raw[:len(raw) // 2 * 2])
    e = [sum(x * x for x in a[i:i + 4000:8]) for i in range(0, len(a), 4000)]
    n = max(1, int(sec))
    if len(e) <= n:
        return 0
    return max(range(len(e) - n), key=lambda i: sum(e[i:i + n]))


def make_clip(src, out, max_sec, start=0):
    """Shuru ki khamoshi hatao, chhota karo, sabse oonchi awaaz -3 dB par lao, end fade.

    loudnorm chhoti clip par theek nahi chalta (3 second ka buffer), isliye peak se volume barabar hota hai.
    """
    fade = min(0.15, max_sec / 4)
    af = ("silenceremove=start_periods=1:start_threshold=-45dB,"
          f"atrim=0:{max_sec},asetpts=PTS-STARTPTS,areverse,afade=t=in:d={fade},areverse")
    probe = subprocess.run(["ffmpeg", "-nostdin", "-ss", str(start), "-i", src, "-vn", "-af", af + ",volumedetect",
                            "-f", "null", "-"], check=True, capture_output=True, text=True)
    m = re.search(r"max_volume: (-?[\d.]+) dB", probe.stderr)
    if not m:
        raise ValueError("clip khaali nikli")
    gain = min(40.0, -3.0 - float(m.group(1)))
    subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-ss", str(start), "-i", src, "-vn", "-af", f"{af},volume={gain}dB",
                    "-ar", "48000", "-ac", "2", out], check=True)
    if os.path.getsize(out) < 10_000:   # ~0.05 sec se kam = khaali clip
        raise ValueError("clip khaali nikli")


_match = None


def listen(path, query):
    """Earshot ka z number, ya None jab Earshot (listen) install nahi hai."""
    global _match
    if _match is None:
        try:
            from earshot.match import match
            import torch, transformers  # noqa: F401  (listen extra hai ya nahi)
            _match = match
        except ImportError:
            print("[note] Earshot (listen) nahi hai, isliye clips parkhi nahi jayengi")
            _match = False
    if not _match:
        return None
    try:
        return round(float(_match(path, query)["z"]), 2)
    except Exception as e:
        print(f"       parakh nahi hui: {e}")
        return None


def build(query, out, max_sec):
    """Earshot se sound banao. False jab uske paas yeh sound nahi hai."""
    if not shutil.which("earshot"):
        return False
    raw = out + ".raw.wav"
    try:
        p = subprocess.run(["earshot", "make", query, "-o", raw], capture_output=True, text=True, timeout=300)
        text = p.stdout + p.stderr
        if p.returncode or "guess" in text or not os.path.exists(raw):
            return False
        print("       " + (text.splitlines() or [""])[0])
        make_clip(raw, out, max_sec)
        return True
    except (subprocess.SubprocessError, ValueError):
        return False
    finally:
        if os.path.exists(raw):
            os.unlink(raw)


def collect(query, folder, max_sec, tries, music=False):
    """[(z, path, info)] Openverse ki candidates."""
    out = []
    for i, r in enumerate(search(query, 600_000 if music else 60_000)[:tries]):
        raw, clip = os.path.join(folder, f"{i}.raw"), os.path.join(folder, f"{i}.wav")
        try:
            with open(raw, "wb") as f:
                f.write(get(r["url"]))
            make_clip(raw, clip, max_sec, loud_part(raw, max_sec) if music else 0)
        except Exception as e:
            print(f"       agla try, {r.get('title')}: {e}")
            continue
        info = {k: r.get(k) for k in ("title", "creator", "license", "license_url",
                                      "foreign_landing_url", "source")}
        z = listen(clip, query)
        print(f"       {r.get('title')}: z={z}")
        out.append((z, clip, info))
        if z is None:   # parakh nahi ho sakti: pehli hi lo
            break
    return out


def read_list(path):
    """sounds.txt: har line "naam", "naam | second" ya "naam | second | music" (sirf asli gaana)."""
    items = []
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.split("#")[0].strip()
                if line:
                    p = [x.strip() for x in line.split("|")] + ["", ""]
                    items.append((p[0], float(p[1]) if p[1] else None, p[2] == "music"))
    return items


def main():
    p = argparse.ArgumentParser()
    p.add_argument("queries", nargs="*")
    p.add_argument("--out", default="sfx")
    p.add_argument("--max-sec", type=float, default=2.0)
    p.add_argument("--tries", type=int, default=6, help="har sound ki kitni recordings parkhein")
    p.add_argument("--redo", action="store_true", help="pehle se maujood clip bhi badlo")
    a = p.parse_args()
    if a.max_sec <= 0:
        p.error("--max-sec 0 se bada hona chahiye")
    os.makedirs(a.out, exist_ok=True)
    credits_path = os.path.join(a.out, "credits.json")
    credits = {}
    if os.path.exists(credits_path):
        with open(credits_path, encoding="utf-8") as f:
            credits = json.load(f)

    failed, doubt = [], []
    items = [(q, None, False) for q in a.queries] or read_list("sounds.txt")
    for q, sec, music in items:
        sec = sec or a.max_sec
        name = re.sub(r"[^a-z0-9]+", "_", q.lower()).strip("_") or "sfx"
        out = os.path.join(a.out, name + ".wav")
        if os.path.exists(out) and name in credits and not a.redo:
            if credits[name].get("earshot_z") is None:   # purani clip: sirf parkho
                credits[name]["earshot_z"] = listen(out, q)
            z = credits[name]["earshot_z"]
            print(f"[hai]  {name} (z={z})")
            if z is not None and z < OK_Z:
                doubt.append(name)
            continue
        print(f"[khoj] {q}")
        with tempfile.TemporaryDirectory() as folder:
            try:
                found = collect(q, folder, sec, a.tries, music)
            except Exception as e:
                print(f"       Openverse search nahi hua: {e}")
                found = []
            best = max(found, key=lambda f: -99 if f[0] is None else f[0], default=None)
            if not music and (best is None or (best[0] is not None and best[0] < OK_Z)):
                made = os.path.join(folder, "made.wav")
                if build(q, made, sec):
                    z = listen(made, q)
                    if best is None or (z or 0) > best[0]:
                        best = (z, made, {"title": f"Earshot: {q}", "creator": "Earshot (code se bana)",
                                          "license": "earshot output, free to use",
                                          "license_url": "https://github.com/Leonxlnx/earshot#licence",
                                          "source": "earshot"})
            if best is None:
                print(f"[fail] {q}: nahi mili, doosre shabd try karo")
                failed.append(q)
                continue
            z, path, info = best
            shutil.move(path, out)
        credits[name] = {**info, "earshot_z": z}
        print(f"[ok]   {name}: {info['title']} (z={z})")
        if z is not None and z < OK_Z:
            doubt.append(name)
        with open(credits_path, "w", encoding="utf-8") as f:
            json.dump(credits, f, ensure_ascii=False, indent=2)
        time.sleep(3)

    with open(credits_path, "w", encoding="utf-8") as f:
        json.dump(credits, f, ensure_ascii=False, indent=2)
    if doubt:
        print("Shak hai, sunkar dekho:", ", ".join(doubt))
    if failed:
        print("Nahi mile:", ", ".join(failed))
    # kuch na milna galti nahi; sab fail ho to hi laal nishaan
    return 1 if items and len(failed) == len(items) else 0


if __name__ == "__main__":
    sys.exit(main())
