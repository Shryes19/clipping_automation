"""Render Fanvue AI Lucia campaign clips in the brief's format.
Usage: python lucia.py <plan.json> <out_dir>
plan item: id, src, hook, line, [len]
Layout (matches the campaign example): black 1080x1920, hook text top, 1080x880 video window at y=520,
line text under, end card (Screen blend) over the last 3 s, slow zoom to the chest over the last 2.5 s.
"""
import json, os, subprocess, sys
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
EMOJI = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"
EC = "/home/user/dl/endcard/creatorinseconds_end_card_BLACK (use Screen blend).mp4"
WY, WH = 520, 880
casc = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")


def dur(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                                capture_output=True, text=True).stdout)


def faces(src, t0, t1, n=8):
    out = []
    for t in np.linspace(t0, t1, n):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", src, "-frames:v", "1",
                              "-vf", "scale=1080:1920", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
        if len(raw) < 1080 * 1920: continue
        g = np.frombuffer(raw, np.uint8).reshape(1920, 1080)
        f = [r for r in casc.detectMultiScale(g, 1.08, 8, minSize=(90, 90)) if r[1] < 1300]
        if len(f): out.append(min(f, key=lambda r: r[1]))
    return out


def text_png(txt, size, path, width=980):
    font = ImageFont.truetype(FONT, size)
    words, lines, cur = txt.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if font.getlength(t) > width and cur: lines.append(cur); cur = w
        else: cur = t
    lines.append(cur)
    lh = int(size * 1.22)
    img = Image.new("RGBA", (1080, lh * len(lines) + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for i, l in enumerate(lines):
        x = (1080 - font.getlength(l)) / 2
        d.text((x, 10 + i * lh), l, font=font, fill="white")
    img.save(path)
    return img.size[1]


def render(c, out_dir):
    src = c["src"]; L = min(c.get("len", 12.0), dur(src) - 0.05)
    allf = faces(src, 0.3, L - 0.3, 10)
    endf = faces(src, L - 2.5, L - 0.2, 6) or allf
    if allf:
        cy = float(np.median([y + h / 2 for x, y, w, h in allf]))
        top = int(np.clip(cy - 260, 0, 1920 - WH))
    else:
        top = (1920 - WH) // 2
    if endf:
        x, y, w, h = [float(np.median([f[i] for f in endf])) for i in range(4)]
        tx, ty = x + w / 2, y + h * 2.3 - top
    else:
        tx, ty = 540, WH * 0.7
    if "top" in c: top, tx, ty = c["top"], c["tx"], c["ty"]
    ty = float(np.clip(ty, WH * 0.35, WH - 60))
    z0 = L - 2.5
    hook_p, line_p = f"/tmp/{c['id']}_hook.png", f"/tmp/{c['id']}_line.png"
    hh = text_png(c["hook"], 64, hook_p)
    text_png(c["line"], 54, line_p)
    hook_y = WY - 40 - hh
    zexpr = f"if(gte(it,{z0:.2f}),min(1.7,1+(it-{z0:.2f})*0.32),1)"
    xexpr = f"max(0,min(iw-iw/zoom,{tx:.0f}-iw/zoom/2))"
    yexpr = f"max(0,min(ih-ih/zoom,{ty:.0f}-ih/zoom/2))"
    fc = (f"[0:v]scale=1080:1920,crop=1080:{WH}:0:{top},fps=30,"
          f"zoompan=z='{zexpr}':x='{xexpr}':y='{yexpr}':d=1:s=1080x{WH}:fps=30[win];"
          f"color=black:s=1080x1920:r=30:d={L:.2f}[bg];[bg][win]overlay=0:{WY}[b1];"
          f"[b1][1:v]overlay=0:{hook_y}[b2];[b2][2:v]overlay=0:{WY + WH + 40}[b3];"
          f"[3:v]fps=30,scale=1080:1920,tpad=start_duration={L - 3:.2f}:color=black,format=gbrp[ec];"
          f"[b3]format=gbrp[b4];[b4][ec]blend=all_mode=screen:shortest=1,format=yuv420p[v]")
    out = os.path.join(out_dir, c["id"] + ".mp4")
    cmd = ["ffmpeg", "-v", "error", "-y", "-t", f"{L:.2f}", "-i", src, "-i", hook_p, "-i", line_p, "-i", EC,
           "-filter_complex", fc, "-map", "[v]", "-map", "0:a?", "-t", f"{L:.2f}",
           "-af", f"loudnorm=I=-14:TP=-1.5,afade=t=out:st={L - 0.3:.2f}:d=0.3",
           "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
           "-map_metadata", "-1", "-movflags", "+faststart", out]
    subprocess.run(cmd, check=True)
    print(c["id"], f"L={L:.1f} top={top} target=({tx:.0f},{ty:.0f}) faces={len(allf)}/{len(endf)}", flush=True)


if __name__ == "__main__":
    plan, od = json.load(open(sys.argv[1])), sys.argv[2]
    os.makedirs(od, exist_ok=True)
    only = os.environ.get("ONLY")
    for c in plan:
        if only and c["id"] not in only.split(","): continue
        render(c, od)
        open(os.path.join(od, c["id"] + ".txt"), "w").write(c["caption"].strip() + "\n")
