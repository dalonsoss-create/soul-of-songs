"""Render one stored Soul of Songs story and its editorial scene list."""
import argparse
import bisect
import json
import math
from pathlib import Path
import subprocess
import tempfile

import cv2
import numpy as np
from PIL import Image, ImageFilter, ImageOps

from narrate import narrate
from score import score

FPS = 25
WIDTH, HEIGHT = 720, 1280
ROOT = Path(__file__).resolve().parents[1]


def artboard(path):
    art = Image.open(path).convert("RGB")
    background = ImageOps.fit(art,(WIDTH, HEIGHT)).filter(ImageFilter.GaussianBlur(40))
    canvas = np.asarray(background).astype(float) * .19 + [5, 4, 5]
    image_height = round(WIDTH * art.height / art.width)
    portrait = np.asarray(art.resize((WIDTH, image_height), Image.Resampling.LANCZOS))
    top = 102
    bottom = min(HEIGHT, top+image_height)
    y = np.arange(bottom-top)
    fade = np.minimum(np.clip(y/58,0,1), np.clip((image_height-y)/110,0,1))
    fade = (fade*fade*(3-2*fade))[:,None,None]
    canvas[top:bottom] = canvas[top:bottom]*(1-fade) + portrait[:bottom-top]*fade
    return cv2.cvtColor(canvas.clip(0,255).astype('uint8'), cv2.COLOR_RGB2BGR)


def stamp(seconds):
    centis = int(round(100*seconds))
    return f"{centis//360000}:{centis//6000%60:02}:{centis//100%60:02}.{centis%100:02}"


def subtitles(work, timeline):
    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Body,Lora,83,&H00F3F4FF,&H000000FF,&H00130F10,&H80000000,0,0,0,0,100,100,0,0,1,1,1,4,0,0,0,1
Style: Brand,DM Sans,33,&H00F3F0FB,&H000000FF,&H00222222,&H70000000,-1,0,0,0,100,100,1,0,1,0,1,7,0,0,0,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    entries = [header]
    def event(start, end, style, value):
        entries.append(f"Dialogue: 0,{stamp(start)},{stamp(end)},{style},,0,0,0,,{value}\n")
    duration = timeline["duration"]
    event(0,duration,"Brand",r"{\pos(125,69)}Soul of Songs")
    event(0,duration,"Brand",r"{\pos(72,77)\p1\1c&H6953EE&}m 0 0 l 5 0 5 15 0 15 m 9 -5 l 14 -5 14 20 9 20 m 18 -10 l 23 -10 23 25 18 25 m 27 -3 l 32 -3 32 18 27 18")
    event(0,duration,"Brand",r"{\pos(82,1211)\p1\1c&H6953EE&}m 0 0 l 66 0 66 6 0 6")
    from PIL import ImageFont
    fontpath = subprocess.check_output(['fc-match','-f','%{file}','Lora']).decode()
    font = ImageFont.truetype(fontpath,72)
    for start,end,phrase in timeline["cues"]:
        lines = [""]
        for word in phrase.split():
            test = (lines[-1]+" "+word).strip()
            if lines[-1] and font.getlength(test)>835:
                lines.append(word)
            else:
                lines[-1]=test
        for line_num,line in enumerate(lines):
            event(start,end,"Body",r"{\an7\pos(78,"+str(1260+line_num*99)+")}" + line)
    (work/"sub.ass").write_text("".join(entries))


def render(episode_path, model, output, work, use_timeline=False):
    episode=json.loads(episode_path.read_text())
    archive=json.loads((ROOT/"investigaciones.json").read_text())
    story=next(s for s in archive if s["id"]==episode["story_id"])
    if not (ROOT/story["path"]).is_file() or story["title"]!=episode["title"]:
        raise ValueError("Episode must match an archived story")
    timeline = (json.loads((work/"timeline.json").read_text()) if use_timeline
                else narrate(episode,model,work))
    duration=timeline["duration"]
    if not 45 <= duration <= 60:
        raise ValueError(f"Revise script or pacing: {duration:.1f} seconds")
    subtitles(work,timeline)
    score(work/"score.wav",duration)
    scenes=timeline["scenes"]
    images=[artboard(episode_path.parent/"art"/(art+".jpg")) for art,_ in scenes]
    starts=[s for _,s in scenes]
    ends=starts[1:]+[duration]
    def camera(i, clock):
        progress=np.clip((clock-starts[i])/(ends[i]-starts[i]),0,1)
        progress=progress*progress*(3-2*progress)
        zoom=1.015+.052*(progress if i%2==0 else 1-progress)
        matrix=cv2.getRotationMatrix2D((WIDTH*.5,HEIGHT*.36),0,zoom)
        return cv2.warpAffine(images[i],matrix,(WIDTH,HEIGHT),borderMode=cv2.BORDER_REPLICATE)
    audio = ("[1:a]highpass=f=65,equalizer=f=210:t=q:w=1:g=1.1,"
             "acompressor=threshold=0.15:ratio=2:attack=16:release=120,"
             "pan=stereo|c0=c0|c1=c0[voice];"
             "[2:a]volume=0.43[bed];[voice][bed]amix=inputs=2:duration=first:normalize=0,"
             "loudnorm=I=-16:LRA=7:TP=-1.5,aresample=48000[a]")
    command=["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","bgr24",
             "-s",f"{WIDTH}x{HEIGHT}","-r",str(FPS),"-i","pipe:0","-i","voice.wav","-i","score.wav",
             "-filter_complex_threads","2","-filter_complex",
             "[0:v]scale=1080:1920:flags=lanczos,setsar=1,ass=sub.ass[v];"+audio,
             "-map","[v]","-map","[a]","-c:v","libx264","-threads","4","-preset","veryfast",
             "-crf","17","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-movflags","+faststart",
             "-metadata","title="+episode["title"]+" · Soul of Songs",str(output.resolve())]
    cv2.setNumThreads(2)
    with subprocess.Popen(command,stdin=subprocess.PIPE,cwd=work) as encoder:
        for frame_num in range(math.ceil(duration*FPS)):
            clock=frame_num/FPS
            i=bisect.bisect_right(starts,clock)-1
            frame=camera(i,clock)
            fade=(clock-starts[i])/.28
            if i and fade<1:
                frame=cv2.addWeighted(camera(i-1,clock),1-fade,frame,fade,0)
            encoder.stdin.write(frame.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("FFmpeg export failed")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    for arg in ("episode","model","output"):
        parser.add_argument(arg,type=Path)
    parser.add_argument("--work",type=Path)
    parser.add_argument("--reuse-voice",action="store_true")
    args=parser.parse_args()
    with tempfile.TemporaryDirectory() as temporary:
        work=args.work or Path(temporary)
        work.mkdir(parents=True,exist_ok=True)
        render(args.episode,args.model,args.output,work,args.reuse_voice)
