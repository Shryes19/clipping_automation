"""Join several source ranges into one clip and shift the word timings to match.
Usage: python cut_parts.py <src.mp4> <words.json> <out_base> a-b [c-d ...]   -> <out_base>.mp4 + <out_base>.json"""
import json, subprocess, sys
src, wj, base, *rs = sys.argv[1:]
rs = [tuple(map(float, r.split("-"))) for r in rs]
words, out, t = json.load(open(wj)), [], 0.0
for a, b in rs:
    out += [dict(w, s=round(w["s"] - a + t, 2), e=round(min(w["e"], b) - a + t, 2)) for w in words if a <= w["s"] < b]
    t += b - a
json.dump(out, open(base + ".json", "w"))
g = "".join(f"[0:v]trim={a}:{b},setpts=PTS-STARTPTS[v{i}];[0:a]atrim={a}:{b},asetpts=PTS-STARTPTS[a{i}];" for i, (a, b) in enumerate(rs))
g += "".join(f"[v{i}][a{i}]" for i in range(len(rs))) + f"concat=n={len(rs)}:v=1:a=1[v][a]"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-filter_complex", g, "-map", "[v]", "-map", "[a]",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-c:a", "aac", "-b:a", "192k", base + ".mp4"], check=True)
