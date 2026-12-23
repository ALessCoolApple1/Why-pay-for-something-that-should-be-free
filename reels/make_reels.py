#!/usr/bin/env python3
"""Render a 9:16 Instagram Reel and a caption for every mod listed in index.html.

Gameplay footage is optional: put it at reels/clips/<mod-slug>.mp4.
Without a clip the reel is made from title cards on the site's colours.
Needs ffmpeg and Pillow (pip install pillow).
"""
import argparse
import re
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
W, H, FPS = 1080, 1920, 30
BG, INK, GREEN, LIGHT = "#0f1f17", "#e8f3ec", "#8fd0a9", "#0f1f17"
FONTS = [
    "impact.ttf",
    "/System/Library/Fonts/Supplemental/Impact.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "DejaVuSans-Bold.ttf",
    "arialbd.ttf",
]


def read_mods():
    html = (HERE.parent / "index.html").read_text(encoding="utf-8")
    block = re.search(r"const files = \[(.*?)\];", html, re.S)
    pattern = r'name:\s*"([^"]*)",\s*info:\s*"([^"]*)",\s*path:\s*"([^"]*)"'
    mods = re.findall(pattern, block.group(1)) if block else []
    if not mods:
        raise SystemExit("No mods found in the files list in index.html")
    return [{"name": n, "info": i} for n, i, _ in mods]


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def font(size):
    for candidate in FONTS:
        try:
            return ImageFont.truetype(candidate, size)
        except OSError:
            pass
    return ImageFont.load_default(size)


def wrap(draw, text, face, width):
    lines = [""]
    for word in text.split():
        trial = f"{lines[-1]} {word}".strip()
        if lines[-1] and draw.textlength(trial, font=face) > width:
            lines.append(word)
        else:
            lines[-1] = trial
    return lines


def card(path, title, sub):
    """Transparent overlay, kept clear of Instagram's top and bottom controls."""
    img = Image.new("RGBA", (W, H))
    draw = ImageDraw.Draw(img)
    y = 420
    for text, size, fill, box in ((title.upper(), 100, LIGHT, GREEN), (sub, 54, INK, BG)):
        face = font(size)
        for line in wrap(draw, text, face, W - 180):
            half = draw.textlength(line, font=face) / 2 + 28
            draw.rectangle((W / 2 - half, y, W / 2 + half, y + size * 1.35), fill=box)
            draw.text((W / 2, y + size * 0.675), line, font=face, fill=fill, anchor="mm")
            y += size * 1.45
        y += 60
    img.save(path)


def scenes(mod):
    game = mod["info"].split(",")[0]
    sentences = [s.strip(" .") for s in mod["info"].split(". ")]
    detail = sentences[1:] or sentences
    return [
        (mod["name"], f"A free mod for {game}"),
        ("What it does" if len(sentences) > 1 else "Details", ". ".join(detail)),
        ("Free download", "Link in bio"),
    ]


def render(mod, out_dir, clips_dir, seconds):
    name = slug(mod["name"])
    clip = clips_dir / f"{name}.mp4"
    total = seconds * 3
    with tempfile.TemporaryDirectory() as tmp:
        cmd = ["ffmpeg", "-y", "-loglevel", "error"]
        if clip.exists():
            cmd += ["-stream_loop", "-1", "-i", str(clip)]
            # Whole frame in the middle, blurred copy filling the rest.
            base = (
                f"[0:v]split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,"
                f"crop={W}:{H},boxblur=30[bg];[b]scale={W}:{H}:force_original_aspect_ratio=decrease[fg];"
                f"[bg][fg]overlay=(W-w)/2:(H-h)/2,fps={FPS},setsar=1[v0]"
            )
        else:
            cmd += ["-f", "lavfi", "-i", f"color=c={BG}:s={W}x{H}:r={FPS}"]
            base = "[0:v]null[v0]"
        filters = [base]
        for i, (title, sub) in enumerate(scenes(mod)):
            png = Path(tmp) / f"{i}.png"
            card(png, title, sub)
            cmd += ["-i", str(png)]
            start, end = i * seconds, (i + 1) * seconds
            filters.append(f"[v{i}][{i + 1}:v]overlay=enable='gte(t,{start})*lt(t,{end})'[v{i + 1}]")
        # Silent track: add music inside Instagram, where it is licensed.
        cmd += ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo"]
        cmd += [
            "-filter_complex", ";".join(filters), "-map", "[v3]", "-map", "4:a",
            "-t", str(total), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
            "-movflags", "+faststart", str(out_dir / f"{name}.mp4"),
        ]
        subprocess.run(cmd, check=True)

    game = mod["info"].split(",")[0]
    tag = re.sub(r"[^a-z0-9]", "", game.lower().split(".")[0])
    (out_dir / f"{name}.txt").write_text(
        f"{mod['name']}: a free mod for {game}. Download it from the link in bio.\n"
        "Made with AI (Claude).\n\n"
        f"#{tag} #{tag}mods #gamemods #freemods\n",
        encoding="utf-8",
    )
    print(f"{name}: {'gameplay clip' if clip.exists() else 'title cards only'}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", help="slug of a single mod to render")
    ap.add_argument("--seconds", type=int, default=4, help="length of each of the 3 scenes (default 4)")
    ap.add_argument("--clips", type=Path, default=HERE / "clips")
    ap.add_argument("--out", type=Path, default=HERE / "out")
    args = ap.parse_args()
    mods = [m for m in read_mods() if not args.only or slug(m["name"]) == args.only]
    if not mods:
        raise SystemExit(f"No mod called {args.only}")
    args.out.mkdir(parents=True, exist_ok=True)
    for mod in mods:
        render(mod, args.out, args.clips, args.seconds)


if __name__ == "__main__":
    main()
