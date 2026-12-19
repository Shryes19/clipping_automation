"""Render campaign clips: 9:16 layout, hook title, word-by-word captions, -14 LUFS audio.

Usage: python render.py <src.mp4> <words.json> <clips.json> <out_dir> <tool>
Each clip in clips.json: id, start, end, hook, caption, layout (brett|ben_stream|ben_cam), optional fix [[t, word]].
<tool> picks the caption style so each tool folder keeps its own look.
"""
import json, os, re, subprocess, sys

CENSOR = {r"\bfuck": "f*ck", r"\bshit": "sh*t", r"\bbitch": "b*tch", r"\bnigg\w*": "n*", r"\bdick": "d*ck", r"\bpussy": "p*ssy"}

# caption style per tool: (font size, highlight colour BGR, words per chunk, uppercase, hook style)
STYLES = {
    "autoclip":    dict(size=84, hi="&H00E5FF&", n=3, upper=True,  hook="box_white"),
    "openshorts":  dict(size=80, hi="&HFFD000&", n=3, upper=True,  hook="box_white"),
    "supoclip":    dict(size=90, hi="&H00FF5A&", n=2, upper=True,  hook="box_yellow"),
    "viralcutter": dict(size=88, hi="&H3C3CFF&", n=3, upper=False, hook="box_black"),
}

LAYOUTS = {
    # facecam (top-left 550x326) on top, gameplay centre crop below
    "brett": dict(cap_y=1330, hook_y=640, vf="[0:v]split=2[a][b];"
                  "[a]crop=550:326:0:0,scale=1080:640:flags=lanczos[cam];"
                  "[b]crop=910:1080:530:0,scale=1080:1280:flags=lanczos[game];"
                  "[cam][game]vstack=inputs=2,setsar=1"),
    # Brett Fortnite streams (Dec 2026): facecam left-middle 536x296 at y=392, gameplay below
    "brett_fn": dict(cap_y=1310, hook_y=596, vf="[0:v]split=2[a][b];"
                  "[a]crop=536:296:0:392,scale=1080:596:flags=lanczos[cam];"
                  "[b]crop=881:1080:540:0,scale=1080:1324:flags=lanczos[game];"
                  "[cam][game]vstack=inputs=2,setsar=1"),
    # Ben: facecam top-left 435x245, gameplay below
    "ben_stream": dict(cap_y=1300, hook_y=608, vf="[0:v]split=2[a][b];"
                  "[a]crop=432:243:0:0,scale=1080:608:flags=lanczos[cam];"
                  "[b]crop=889:1080:480:0,scale=1080:1312:flags=lanczos[game];"
                  "[cam][game]vstack=inputs=2,setsar=1"),
    # Ben: full-screen camera scene, blurred fill + enlarged centre
    "ben_cam": dict(cap_y=1400, hook_y=300, vf="[0:v]split=2[a][b];"
                  "[a]scale=-2:1920,crop=1080:1920,boxblur=30:3,eq=brightness=-0.25[bg];"
                  "[b]crop=1050:1080:340:0,scale=1080:1111:flags=lanczos[fg];"
                  "[bg][fg]overlay=0:404,setsar=1"),
}


def classify(src, st, en, step=0.5):
    """Return list of (t0,t1) relative ranges where the Ben stream shows GAMEPLAY (no purple room)."""
    import numpy as np
    dur = en - st
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{st}", "-t", f"{dur}", "-i", src,
                          "-vf", f"fps={1/step},scale=192:108", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, 108, 192, 3).astype(int)
    flags = []
    for a in fr:
        r, g, b = a[..., 0], a[..., 1], a[..., 2]
        m = (b > 110) & (r > 70) & (g < 90) & (b > g + 50)
        flags.append(m[0:40, 45:130].mean() < 0.03)
    # smooth: majority over a 3-sample window
    sm = [sum(flags[max(0, i-1):i+2]) * 2 > len(flags[max(0, i-1):i+2]) for i in range(len(flags))]
    rngs, cur = [], None
    for i, f in enumerate(sm):
        t = i * step
        if f and cur is None: cur = t
        if not f and cur is not None: rngs.append((cur, t)); cur = None
    if cur is not None: rngs.append((cur, dur + 1))
    merged = []
    for a, b in rngs:
        if merged and a - merged[-1][1] < 4.0:
            merged[-1] = (merged[-1][0], b)
        else:
            merged.append((a, b))
    return [(a, b) for a, b in merged if b - a >= 1.5]


def censor(w):
    for k, v in CENSOR.items():
        w = re.sub(k, v, w, flags=re.I)
    return w


def ts(t):
    t = max(0, t); h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def esc(t):
    return t.replace("{", "(").replace("}", ")")


def build_ass(words, start, end, hook, out, lay, st):
    W, H = 1080, 1920
    hook_styles = {
        "box_white": "&H00000000,&H00000000,&H00FFFFFF,&H00FFFFFF",
        "box_yellow": "&H00000000,&H00000000,&H0000E5FF,&H0000E5FF",
        "box_black": "&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000",
    }
    hdr = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Inter ExtraBold,{st['size']},&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,7,3,5,60,60,0,1
Style: Hook,Inter ExtraBold,62,{hook_styles[st['hook']]},-1,0,0,0,100,100,0,0,3,16,0,5,90,90,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    if hook:
        ev.append(f"Dialogue: 2,{ts(0)},{ts(3.2)},Hook,,0,0,0,,{{\\pos({W//2},{lay['hook_y']})\\fad(120,250)}}{esc(hook)}")
    ws = [w for w in words if w["e"] > start and w["s"] < end]
    chunks, cur = [], []
    for w in ws:
        if cur and w["s"] - cur[-1]["e"] > 0.6:
            chunks.append(cur); cur = []
        cur.append(w)
        if len(cur) >= st["n"] or w["w"].strip().endswith((".", "?", "!", ",")):
            chunks.append(cur); cur = []
    if cur: chunks.append(cur)
    for ci, ch in enumerate(chunks):
        nxt = chunks[ci + 1][0]["s"] if ci + 1 < len(chunks) else ch[-1]["e"] + 0.4
        for wi, w in enumerate(ch):
            s = max(w["s"], start) - start
            e = (ch[wi + 1]["s"] if wi + 1 < len(ch) else min(nxt, ch[-1]["e"] + 0.5)) - start
            e = min(e, end - start)
            if e <= s: e = s + 0.08
            parts = []
            for wj, w2 in enumerate(ch):
                t = censor(w2["w"].strip().strip(",."))
                t = esc(t.upper() if st["upper"] else t)
                if wj == wi:
                    parts.append(f"{{\\1c{st['hi']}\\fscx108\\fscy108}}{t}{{\\1c&HFFFFFF&\\fscx100\\fscy100}}")
                else:
                    parts.append(t)
            pop = "\\t(0,80,\\fscx104\\fscy104)" if wi == 0 else ""
            ev.append(f"Dialogue: 1,{ts(s)},{ts(e)},Cap,,0,0,0,,{{\\pos({W//2},{lay['cap_y']}){pop}}}" + " ".join(parts))
    open(out, "w").write(hdr + "\n".join(ev) + "\n")


def render(src, words, clip, out, tool):
    st, en = clip["start"], clip["end"]
    fx = {round(t, 1): v for t, v in clip.get("fix", [])}
    nw = []
    for w in words:
        k = round(w["s"], 1)
        if k in fx:
            if fx[k] == "": continue
            w = dict(w, w=fx[k])
        nw.append(w)
    ass = out.replace(".mp4", ".ass")
    if clip["layout"] == "ben_auto":
        rngs = classify(src, st, en)
        print("  gameplay ranges:", rngs, flush=True)
        lay = dict(cap_y=1350, hook_y=560)
        cam = LAYOUTS["ben_cam"]["vf"].replace("[0:v]split=2[a][b]", "[c0]split=2[a][b]")
        stv = LAYOUTS["ben_stream"]["vf"].replace("[0:v]split=2[a][b]", "[s0]split=2[a2][b2]").replace("[a]crop", "[a2]crop").replace("[b]crop", "[b2]crop").replace("[cam]", "[cam2]").replace("[game]", "[game2]")
        en_expr = "+".join(f"between(t,{a:.2f},{b:.2f})" for a, b in rngs) or "0"
        vf = f"[0:v]split=2[c0][s0];{cam}[camv];{stv}[stv];[camv][stv]overlay=0:0:enable='{en_expr}',ass={ass}[v]"
    else:
        lay = LAYOUTS[clip["layout"]]
        vf = lay["vf"] + f",ass={ass}[v]"
    build_ass(nw, st, en, clip.get("hook", ""), ass, lay, STYLES[tool])
    dur = en - st
    inputs = ["-i", src]
    if clip.get("overlay"):
        ov, oy = clip["overlay"], clip.get("overlay_y", 1700)
        vf = vf.replace(f",ass={ass}[v]", f"[pre];[1:v]format=rgba[ov];[pre][ov]overlay=(W-w)/2:{oy},ass={ass}[v]")
        inputs = ["-i", src, "-loop", "1", "-i", ov]
    cmd = ["ffmpeg", "-v", "error", "-y", "-ss", f"{st}", "-t", f"{dur}"] + inputs[:2] + inputs[2:] + [
           "-filter_complex", vf, "-map", "[v]", "-map", "0:a",
           "-af", "loudnorm=I=-14:TP=-1.5:LRA=11,afade=t=out:st=%.2f:d=0.3" % (dur - 0.3),
           "-r", "30", "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-profile:v", "high",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-ar", "48000",
           "-map_metadata", "-1", "-movflags", "+faststart", "-shortest", out]
    subprocess.run(cmd, check=True)
    os.remove(ass)


if __name__ == "__main__":
    src, wordsjson, clipsjson, outdir, tool = sys.argv[1:6]
    only = os.environ.get("ONLY")
    words = [w for s in json.load(open(wordsjson)) for w in s["words"]]
    os.makedirs(outdir, exist_ok=True)
    for c in json.load(open(clipsjson)):
        if only and c["id"] not in only.split(","): continue
        out = os.path.join(outdir, c["id"] + ".mp4")
        print("render", tool, c["id"], c["start"], c["end"], flush=True)
        render(src, words, c, out, tool)
        with open(os.path.join(outdir, c["id"] + ".txt"), "w") as f:
            f.write(c["caption"].strip() + "\n")
