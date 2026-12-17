"""Put two synced recordings in one frame: B full frame, A as a picture-in-picture inset.
The output runs on the main video's clock: inset time = output time + offset.
Use tools/audio/sync.py to get the offset. Output has no audio: put the voice on the timeline.

usage: pip.py main.mov inset.mp4 out.mp4 --offset 4.02 [--width 520] [--corner br] [--margin 32]
         [--crop x,y,w,h] [--fps 30] [--from s --to s] [--draft]
       pip.py graphic.png inset.mp4 out.mp4 --from 18.5 --to 35 [--fit]   (a still under the inset;
         out.mp4 starts at the inset's --from time and lasts to --to)
  --offset  inset_time = main_time + offset   (the value sync.py prints with A = inset, B = main)
  --crop    region of the inset to keep, in its own pixels (frame the face)
  --draft   960x540 and fast, to check the layout
"""
import argparse, subprocess

def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("main"); p.add_argument("inset"); p.add_argument("out")
    p.add_argument("--offset", type=float, default=0.0)
    p.add_argument("--width", type=int, default=520)
    p.add_argument("--corner", default="br", choices=["tl", "tr", "bl", "br"])
    p.add_argument("--margin", type=int, default=32)
    p.add_argument("--radius", type=int, default=18)
    p.add_argument("--crop", default="")
    p.add_argument("--fps", type=int, default=30)
    p.add_argument("--from", dest="t0", type=float, default=0)
    p.add_argument("--to", dest="t1", type=float, default=0)
    p.add_argument("--fit", action="store_true", help="fit main inside the frame on paper white instead of filling it")
    p.add_argument("--draft", action="store_true")
    o = p.parse_args()
    W, H, s = (960, 540, 0.5) if o.draft else (1920, 1080, 1.0)
    w, m, r = round(o.width * s) // 2 * 2, round(o.margin * s), round(o.radius * s)
    cx, cy, cw, ch = (o.crop.split(",") + [""] * 4)[:4] if o.crop else [""] * 4
    crop = f"crop={cw}:{ch}:{cx}:{cy}," if o.crop else ""
    x = m if o.corner[1] == "l" else f"W-w-{m}"
    y = m if o.corner[0] == "t" else f"H-h-{m}"
    # Rounded corners through an alpha mask; a thin paper-white rim so it reads as a card.
    mask = (f"geq=lum='p(X,Y)':a='if(gt(abs(X-W/2),W/2-{r})*gt(abs(Y-H/2),H/2-{r}),"
            f"if(lte(hypot(abs(X-W/2)-(W/2-{r}),abs(Y-H/2)-(H/2-{r})),{r}),255,0),255)'")
    still = o.main.lower().endswith((".png", ".jpg", ".jpeg"))
    size = (f"scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:-1:-1:color=0xfdfdfb" if o.fit
            else f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}")
    g = (f"[0:v]fps={o.fps},{size},setsar=1[bg];"
         f"[1:v]fps={o.fps},{crop}scale={w}:-2,format=yuva420p,{mask}[pip];"
         f"[bg][pip]overlay=x={x}:y={y}:eof_action=pass:shortest=0,format=yuv420p[v]")
    # Main starts `offset` seconds into the inset's clock: delay it, and pad the start with its first frame.
    if still:
        g = g.replace("shortest=0", "shortest=1")
        ins = ["-loop", "1", "-i", o.main, *(["-ss", str(o.t0)] if o.t0 else []), *(["-t", str(o.t1 - o.t0)] if o.t1 else []), "-i", o.inset]
        span = []
    else:
        g = g.replace("[1:v]fps", f"[1:v]setpts=PTS-STARTPTS-{o.offset}/TB,fps")
        ins = ["-i", o.main, "-i", o.inset]
        span = (["-ss", str(o.t0)] if o.t0 else []) + (["-t", str(o.t1 - o.t0)] if o.t1 else [])
    enc = ["-c:v", "libx264", "-preset", "ultrafast", "-crf", "26"] if o.draft else ["-c:v", "libx264", "-preset", "medium", "-crf", "16"]
    subprocess.run(["ffmpeg", "-hide_banner", "-v", "error", "-y", *ins,
                    "-filter_complex", g, "-map", "[v]", *span, "-an", *enc, "-pix_fmt", "yuv420p", o.out], check=True)
    print("->", o.out)

if __name__ == "__main__":
    main()
