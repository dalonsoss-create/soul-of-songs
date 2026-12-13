"""Render a 16:9 Soul of Songs film from an archived story and editorial cues."""
import argparse
import bisect
from html import unescape
import json
import math
from pathlib import Path
import re
import subprocess
import tempfile

import cv2
import numpy as np
from PIL import Image

from landscape import SIZE, artboard, caption, header, paste_layer
from narrate import narrate
from score import score

FPS = 25
ROOT = Path(__file__).resolve().parents[1]


def credits(episode, story, article):
    author = episode.get("author") or story.get("credit", "").removeprefix("Letra y música de ").strip()
    performer = episode.get("performer")
    if not performer:
        # Only the named performance in the archive's listening section is a credit.
        listen = article.partition("Volver a escuchar")[2].partition("</aside>")[0]
        names = {unescape(name.strip()) for name in re.findall(r"▶\s*([^<>]+)</a>", listen)}
        if len(names) == 1:
            performer = names.pop()
    if not author or not performer:
        raise ValueError("Set the author and performer of this specific recording in episode.json")
    return author, performer


def check_script(episode, timeline):
    sentences = [sentence for scene in episode["scenes"] for sentence in scene[1:]]
    expected = " ".join(" ".join(sentences).replace("|", " ").split())
    actual = " ".join(text for _, _, text in timeline["cues"])
    if expected != actual:
        raise ValueError("Cached narration and current script differ")
    if [scene[0] for scene in episode["scenes"]] != [art for art, _ in timeline["scenes"]]:
        raise ValueError("Cached scene order and current episode differ")
    previous = 0
    for start, end, _ in timeline["cues"]:
        if not (previous <= start < end <= timeline["duration"]):
            raise ValueError("Invalid subtitle timing")
        previous = end


def camera(image, index, clock, start, end):
    width, height = SIZE
    progress = float(np.clip((clock-start)/(end-start), 0, 1))
    progress = progress * progress * (3-2*progress)
    zoom = 1 + .042 * (1-progress if index % 2 else progress)
    center = (width * (.70 if index == 0 else .50), height*.45)
    matrix = cv2.getRotationMatrix2D(center, 0, zoom)
    return cv2.warpAffine(image, matrix, SIZE, borderMode=cv2.BORDER_REPLICATE)


def render(episode_path, model, output, work, use_timeline=False, thumbnail=None, master_audio=None):
    episode = json.loads(episode_path.read_text())
    archive = json.loads((ROOT / "investigaciones.json").read_text())
    story = next(s for s in archive if s["id"] == episode["story_id"])
    if episode["title"] != story["title"]:
        raise ValueError("Episode must match an archived story")
    author, performer = credits(episode, story, (ROOT/story["path"]).read_text())
    if master_audio and not use_timeline:
        raise ValueError("Keep the original timing when using an existing audio master")
    timeline = (json.loads((work / "timeline.json").read_text()) if use_timeline
                else narrate(episode, model, work))
    check_script(episode, timeline)
    duration = timeline["duration"]
    if not 45 <= duration <= 60:
        raise ValueError(f"Revise script or pacing: {duration:.1f} seconds")

    opening = header(episode["title"], author, performer, True, ROOT/"icon-192.png")
    running = header(episode["title"], author, performer, False, ROOT/"icon-192.png")
    captions = [caption(text) for _, _, text in timeline["cues"]]
    cue_starts = [start for start, _, _ in timeline["cues"]]
    starts = [start for _, start in timeline["scenes"]]
    ends = starts[1:] + [duration]
    focus = episode.get("vertical_framing", {})
    images = [artboard(episode_path.parent / "art" / (art+".jpg"), focus.get(art, .35), i==0)
              for i, (art, _) in enumerate(timeline["scenes"])]
    if thumbnail:
        cover = Image.fromarray(images[0])
        paste_layer(cover, opening)
        cover.save(thumbnail, quality=94, optimize=True)

    command = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", f"{SIZE[0]}x{SIZE[1]}", "-r", str(FPS), "-i", "pipe:0"]
    if master_audio:
        command += ["-i", str(master_audio.resolve()), "-map", "0:v", "-map", "1:a:0", "-c:a", "copy"]
    else:
        score(work / "score.wav", duration)
        audio = ("[1:a]highpass=f=65,equalizer=f=210:t=q:w=1:g=1.1,"
                 "acompressor=threshold=0.15:ratio=2:attack=16:release=120,"
                 "pan=stereo|c0=c0|c1=c0[voice];"
                 "[2:a]volume=0.43[bed];[voice][bed]amix=inputs=2:duration=first:normalize=0,"
                 "loudnorm=I=-16:LRA=7:TP=-1.5,aresample=48000[a]")
        command += ["-i", "voice.wav", "-i", "score.wav", "-filter_complex", audio,
                    "-map", "0:v", "-map", "[a]", "-c:a", "aac", "-b:a", "192k"]
    command += ["-vf", "scale=out_color_matrix=bt709,setsar=1,format=yuv420p",
                "-colorspace", "bt709", "-color_trc", "bt709", "-color_primaries", "bt709",
                "-c:v", "libx264", "-threads", "4", "-preset", "veryfast", "-crf", "17",
                "-movflags", "+faststart", "-metadata", "title="+episode["title"]+" · Soul of Songs",
                str(output.resolve())]

    cv2.setNumThreads(2)
    with subprocess.Popen(command, stdin=subprocess.PIPE, cwd=work) as encoder:
        for frame_num in range(math.ceil(duration * FPS)):
            clock = frame_num / FPS
            index = bisect.bisect_right(starts, clock)-1
            background = camera(images[index], index, clock, starts[index], ends[index])
            fade = (clock-starts[index]) / .28
            if index and fade < 1:
                previous = camera(images[index-1], index-1, clock, starts[index-1], ends[index-1])
                background = cv2.addWeighted(previous, 1-fade, background, fade, 0)
            frame = Image.fromarray(background)
            paste_layer(frame, running if index else opening)
            cue = bisect.bisect_right(cue_starts, clock)-1
            if cue >= 0 and clock < timeline["cues"][cue][1]:
                paste_layer(frame, captions[cue])
            encoder.stdin.write(frame.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("FFmpeg export failed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for arg in ("episode", "model", "output"):
        parser.add_argument(arg, type=Path)
    parser.add_argument("--work", type=Path)
    parser.add_argument("--reuse-voice", action="store_true")
    parser.add_argument("--thumbnail", type=Path)
    parser.add_argument("--master-audio", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as temporary:
        work = args.work or Path(temporary)
        work.mkdir(parents=True, exist_ok=True)
        render(args.episode, args.model, args.output, work, args.reuse_voice, args.thumbnail, args.master_audio)
