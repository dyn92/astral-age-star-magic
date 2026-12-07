#!/usr/bin/env python3
"""Build video.mp4 for "Astral Age Sprint: One Minute of Star Magic".

The video is a 60-second vertical (1080x1920) pilot for an 80s New Age
space magic fantasy series. It is assembled entirely from this entry's own
assets:

- 8 original still paintings in assets/scene1.jpg .. scene8.jpg, generated
  for this entry (a hooded traveller with a crystal staff journeys through
  nebula skies, a chrome temple, a crystal cavern, rides a star-whale,
  meets a crystal oracle, crosses floating sky islands, and returns in the
  final shot holding a star orb).
- Each still becomes a 7.5 s shot with a slow Ken Burns zoom (alternating
  in/out) rendered by ffmpeg's zoompan.
- The soundtrack is an original synth pad composed for this entry and
  synthesised with ffmpeg's sine sources: four 15 s chords (C - F - Am - G)
  of layered sine tones, low-passed, with a soft echo and fades. No samples,
  no borrowed music.

Running this program writes video.mp4 next to it and prints its path.
Requires ffmpeg/ffprobe on PATH. Python standard library only.
"""

import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "assets")
WORK = os.path.join(HERE, "_build")
FPS = 30
SHOT_SECONDS = 7.5
FRAMES = int(FPS * SHOT_SECONDS)  # 225
SCENES = [os.path.join(ASSETS, "scene%d.jpg" % i) for i in range(1, 9)]

# Four chords, four sine partials each (Hz): C, F, Am, G - a soft New Age pad.
CHORDS = [
    [130.81, 196.00, 261.63, 329.63],
    [174.61, 261.63, 349.23, 440.00],
    [110.00, 220.00, 261.63, 329.63],
    [98.00, 196.00, 293.66, 392.00],
]
CHORD_SECONDS = 15


def run(cmd):
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True)


def build_shot(idx, src):
    """One 7.5 s vertical shot with a slow zoom from a still."""
    out = os.path.join(WORK, "shot%d.mp4" % idx)
    if idx % 2 == 1:  # zoom in
        z = "1+0.16*on/%d" % (FRAMES - 1)
    else:  # zoom out
        z = "1.16-0.16*on/%d" % (FRAMES - 1)
    vf = (
        "scale=1620:2880:flags=lanczos,"
        "zoompan=z='%s':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
        ":d=%d:s=1080x1920:fps=%d,format=yuv420p" % (z, FRAMES, FPS)
    )
    run([
        "ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", src,
        "-vf", vf, "-t", str(SHOT_SECONDS),
        "-c:v", "libx264", "-preset", "medium", "-crf", "19",
        "-r", str(FPS), out,
    ])
    return out


def build_audio():
    """Original 60 s synth pad, one chord per 15 s, crossfaded by fades."""
    parts = []
    for ci, freqs in enumerate(CHORDS):
        seg = os.path.join(WORK, "chord%d.m4a" % ci)
        cmd = ["ffmpeg", "-v", "error", "-y"]
        for f in freqs:
            cmd += ["-f", "lavfi", "-i",
                    "sine=frequency=%s:duration=%d" % (f, CHORD_SECONDS)]
        n = len(freqs)
        filt = "".join("[%d:a]volume=0.055[t%d];" % (i, i) for i in range(n))
        filt += "".join("[t%d]" % i for i in range(n))
        filt += (
            "amix=inputs=%d:normalize=0,lowpass=f=1400,"
            "afade=t=in:st=0:d=2.5,afade=t=out:st=%d:d=2.5[a]" % (n, CHORD_SECONDS - 2.5)
        )
        cmd += ["-filter_complex", filt, "-map", "[a]",
                "-c:a", "aac", "-b:a", "128k", seg]
        run(cmd)
        parts.append(seg)
    lst = os.path.join(WORK, "chords.txt")
    with open(lst, "w") as fh:
        for p in parts:
            fh.write("file '%s'\n" % p)
    out = os.path.join(WORK, "pad.m4a")
    run([
        "ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0",
        "-i", lst, "-filter_complex",
        "[0:a]aecho=0.8:0.65:90|160:0.25|0.15,"
        "afade=t=in:st=0:d=2,afade=t=out:st=57:d=3,volume=0.9[a]",
        "-map", "[a]", "-c:a", "aac", "-b:a", "160k", out,
    ])
    return out


def main():
    os.makedirs(WORK, exist_ok=True)
    shots = [build_shot(i + 1, s) for i, s in enumerate(SCENES)]
    lst = os.path.join(WORK, "shots.txt")
    with open(lst, "w") as fh:
        for p in shots:
            fh.write("file '%s'\n" % p)
    silent = os.path.join(WORK, "silent.mp4")
    run([
        "ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0",
        "-i", lst, "-c", "copy", silent,
    ])
    audio = build_audio()
    out = os.path.join(HERE, "video.mp4")
    # Re-encode rather than stream-copy so the pilot opens and closes with a
    # gentle fade from/to black, like a broadcast title sequence.
    run([
        "ffmpeg", "-v", "error", "-y", "-i", silent, "-i", audio,
        "-map", "0:v", "-map", "1:a",
        "-vf", "fade=t=in:st=0:d=0.6,fade=t=out:st=59.4:d=0.6",
        "-c:v", "libx264", "-preset", "medium", "-crf", "19",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
        "-shortest", out,
    ])
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
