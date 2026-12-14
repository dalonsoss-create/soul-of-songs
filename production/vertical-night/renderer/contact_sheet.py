#!/usr/bin/env python3
"""Read actual video frames and build scene-review sheets (not source graphics)."""
import argparse, io, json, re, subprocess as sp
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
def norm(s):return re.findall(r'\S+',s)
def sec(t):
    h,m,s=t.replace(',','.').split(':');return int(h)*3600+int(m)*60+float(s)
def frames(ep,root,folder):
    d=root/ep['slug']; p=d/'video.mp4'
    if not p.exists():return False
    srt=(d/'subtitulos.srt').read_text(); cues=[]
    for block in re.split(r'\n\s*\n',srt.strip()):
        lines=block.splitlines(); start,end=lines[1].split(' --> ');cues.append((sec(start),sec(end),' '.join(lines[2:])))
    indices=[];seen=0;limit=0
    for segment in ep['segments']:
        stop=seen+len(norm(segment))
        start_idx=limit
        while limit<len(cues) and seen<stop:seen+=len(norm(cues[limit][2]));limit+=1
        if start_idx>=len(cues):break
        i=min(limit-1,start_idx+max(0,(limit-start_idx)//2));indices.append(i)
    canvas=Image.new('RGB',(960,1160),'#11151b');dr=ImageDraw.Draw(canvas)
    font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',22)
    dr.text((18,10),ep['title']+' · fotogramas del vídeo',font=font,fill='white')
    for j,i in enumerate(indices):
        a,b,cap=cues[i];t=(a+b)/2
        data=sp.check_output(['ffmpeg','-v','error','-ss',str(t),'-i',str(p),'-frames:v','1','-vf','scale=300:534','-f','image2pipe','-vcodec','mjpeg','-'])
        im=Image.open(io.BytesIO(data)).convert('RGB');x=15+(j%3)*315;y=44+(j//3)*557;canvas.paste(im,(x,y));dr.text((x+7,y+510),f'{t:.1f} s',fill='white',font=font)
    folder.mkdir(parents=True,exist_ok=True);canvas.save(folder/(ep['slug']+'.jpg'),quality=90);return True
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('catalog');a.add_argument('outputs',type=Path);a.add_argument('folder',type=Path);a.add_argument('--slug');args=a.parse_args()
    for ep in json.loads(Path(args.catalog).read_text()):
        if args.slug and args.slug!=ep['slug']:continue
        try:print(ep['slug'],frames(ep,args.outputs,args.folder),flush=True)
        except Exception as x:print(ep['slug'],str(x),flush=True)
