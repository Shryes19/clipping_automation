"""Batch 10 style: facecam on top, gameplay below, hook box on screen for the whole clip,
tilted reaction sticker, large word captions, Twitch banner.

Usage: python render_v2.py <src.mp4> <words_dir> <clips.json> <out_dir> [clip ids...] [--still T]
"""
import json, os, re, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageFont
from render import build_ass

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
EMOJI = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"
BANNER = os.path.join(HERE, "..", "assets", "brett_banner_620.png")
RED, BLACK = (214, 24, 24), (12, 12, 12)
CAPS = dict(size=96, hi="&H3A3AFF&", n=2, upper=True, hook="box_white")


def emoji(ch, px):
    im = Image.new("RGBA", (136, 128), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((0, 0), ch, font=ImageFont.truetype(EMOJI, 109), embedded_color=True)
    return im.crop(im.getbbox()).resize((px, px), Image.LANCZOS)


def hook_png(lines, em, path):
    """lines: list of [[text, is_red], ...]; the emoji goes after the last line."""
    size = 60
    probe = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    while True:
        f = ImageFont.truetype(FONT, size)
        ws = [sum(probe.textlength(t, font=f) for t, _ in ln) for ln in lines]
        ws[-1] += size * 1.25
        if max(ws) <= 860: break
        size -= 2
    small = ImageFont.truetype(FONT, 24)
    lh = int(size * 1.2)
    W, H = int(max(ws)) + 64, lh * len(lines) + 74
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, W - 1, H - 1), 16, fill=(255, 255, 255, 255))
    for i, ln in enumerate(lines):
        x, y = (W - ws[i]) / 2, 14 + i * lh
        for t, red in ln:
            d.text((x, y), t, font=f, fill=RED if red else BLACK)
            x += d.textlength(t, font=f)
        if i == len(lines) - 1:
            e = emoji(em, size)
            im.alpha_composite(e, (int(x + size * .2), int(y + size * .12)))
    d.text((W / 2, H - 28), "- BrettLiftsXP -", font=small, fill=BLACK, anchor="mm")
    im.save(path)


def sticker_png(em, text, path):
    f = ImageFont.truetype(FONT, 38)
    w = max(260, int(ImageDraw.Draw(Image.new("RGBA", (8, 8))).textlength(text, font=f)) + 44)
    im = Image.new("RGBA", (w, 270), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, 269), 14, fill=(255, 255, 255, 255))
    im.alpha_composite(emoji(em, 170), ((w - 170) // 2, 20))
    d.text((w / 2, 230), text, font=f, fill=BLACK, anchor="mm")
    im.rotate(-6, expand=True, resample=Image.BICUBIC).save(path)


def render(src, words, c, out, still=None):
    st, en = c["start"], c["end"]
    tmp = tempfile.mkdtemp()
    hook, stick, ass = (os.path.join(tmp, n) for n in ("hook.png", "stick.png", "cap.ass"))
    hook_png(c["hook"], c["emoji"], hook)
    sticker_png(*c["sticker"][:2], stick)
    fixes = c.get("fix", {})
    keep = []
    for w in words:
        if any(a <= w["s"] < b for a, b in c.get("mute_caps", [])): continue
        k = re.sub(r"[^a-z']", "", w["w"].lower())
        keep.append(dict(w, w=fixes.get(k, w["w"])))
    build_ass(keep, st, en, "", ass, dict(cap_y=1440, hook_y=0), CAPS)
    cam_on = "+".join(f"between(t,{a-st},{b-st})" for a, b in c.get("fullcam", [])) or "0"
    s0, s1 = (t - st for t in c["sticker"][2:])
    g = (f"[0:v]setpts=PTS-STARTPTS,split=3[a][b][f];"
         f"[a]crop=506:295:0:0,scale=1080:630:flags=lanczos[cam];"
         f"[b]crop=904:1080:508:0,scale=1080:1290:flags=lanczos[game];"
         f"[cam][game]vstack,setsar=1[v0];"
         f"[f]crop=608:1080:700:0,scale=1080:1920:flags=lanczos,setsar=1[full];"
         f"[v0][full]overlay=enable='{cam_on}'[v1];"
         f"[v1]ass={ass}[v2];"
         f"[v2][1:v]overlay=(W-w)/2:655[v3];"
         f"[v3][2:v]overlay=W-w-40:900:enable='between(t,{s0},{s1})'[v4];"
         f"[3:v]scale=440:-1[bn];[v4][bn]overlay=(W-w)/2:1545,format=yuv420p[v]")
    cmd = ["ffmpeg", "-v", "error", "-y", "-ss", str(st), "-t", str(en - st), "-i", src, "-i", hook, "-i", stick, "-i", BANNER,
           "-filter_complex", g, "-map", "[v]"]
    if still is not None:
        cmd += ["-ss", str(still - st), "-frames:v", "1", out]
    else:
        cmd += ["-map", "0:a", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000", "-r", "30", "-c:v", "libx264",
                "-preset", "veryfast", "-crf", "20", "-maxrate", "9M", "-bufsize", "18M", "-c:a", "aac", "-b:a", "160k",
                "-movflags", "+faststart", out]
    subprocess.run(cmd, check=True)


if __name__ == "__main__":
    args = sys.argv[1:]
    still = None
    if "--still" in args:
        i = args.index("--still"); still = float(args[i + 1]); del args[i:i + 2]
    src, wdir, cj, od, *only = args
    for c in json.load(open(cj)):
        if only and c["id"] not in only: continue
        words = json.load(open(os.path.join(wdir, c["words"])))
        out = os.path.join(od, c["id"] + (".jpg" if still is not None else ".mp4"))
        render(src, words, c, out, still)
        if still is None: open(out[:-4] + ".txt", "w").write(c["caption"].strip() + "\n")
        print("done", out, flush=True)
