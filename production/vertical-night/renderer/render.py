#!/usr/bin/env python3
"""Soul of Songs: offline vertical render, with no network or publication."""
import argparse, hashlib, json, math, re, subprocess as sp, sys, tempfile, wave
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from scene_art import draw_scene
from aligned import synthesize
import numpy as np
W,H,FPS=1080,1920,25
BASE='https://dalonsoss-create.github.io/soul-of-songs/'
SANS='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
BOLD='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
SERIF='/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
def run(*a,**kw):
    return sp.run(list(map(str,a)),check=True,**kw)
def probe(p):
    return json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(p)]))
def split(s,n=76):
    # Split on sentence boundaries first, then into readable cards.
    for sen in re.split(r'(?<=[.!?…])\s+',s.strip()):
        buf=[]
        for w in sen.split():
            if buf and len(' '.join(buf+[w]))>n:
                yield ' '.join(buf);buf=[]
            buf.append(w)
        if buf: yield ' '.join(buf)
def art(e,scene,cap=None):
    im=Image.new('RGB',(W,H));d=ImageDraw.Draw(im)
    seed=int(hashlib.sha256(e['slug'].encode()).hexdigest()[:8],16)
    pal=[(227,74,94),(238,130,80),(175,113,225),(94,165,183)]
    a=pal[(seed+scene)%len(pal)]
    for y in range(H):
        glow=max(0,1-abs(y-850)/1060)*.20
        d.line([(0,y),(W,y)],fill=tuple(int(16+c*glow) for c in a))
    def tx(txt,y,size=34,style=SANS,color='#F9F4EF',width=885, gap=9):
        f=ImageFont.truetype(style,size)
        lines=[];line=''
        for word in txt.split():
            if f.getlength(word)>width: raise ValueError(f'Text token too wide: {word}')
            nxt=(line+' '+word).strip()
            if line and f.getlength(nxt)>width: lines.append(line);line=word
            else: line=nxt
        if line: lines.append(line)
        for t in lines:
            d.text((92,y),t,font=f,fill=color)
            y+=size+gap
        return y
    d.rounded_rectangle((92,124,206,130),radius=3,fill=a)
    tx('S O U L   O F   S O N G S',155,30,BOLD)
    tx('LA HISTORIA DE LA CANCIÓN',222,28,BOLD,a)
    title=e['title']; size=92 if len(title)<28 else 67
    end=tx(title,286,size,SERIF,gap=5)
    end=tx('Autoría: '+e['author'],end+22,30,BOLD)
    end=tx('Interpretación: '+e['performer'],end+7,30,SANS)
    cy=max(920,end+310)
    if cy>1065: raise ValueError('Title and credits overflow')
    cues=e.get('visuals') or []; draw_scene(d,cues[scene] if scene<len(cues) else e['segments'][scene],cy,a,seed,scene)
    if cap:
        d.rounded_rectangle((62,1320,930,1625),radius=30,fill='#14131B',outline=a,width=3)
        if tx(cap,1355,48,BOLD,width=780,gap=9)>1605: raise ValueError('Caption overflow')
        d.line((92,1665,890,1665),fill='#686271',width=2)
        d.line((92,1665,92+int(798*(scene+1)/len(e['segments'])),1665),fill=a,width=4)
    tx('LA HISTORIA COMPLETA EN SOUL OF SONGS',1685,22,BOLD)
    return im
def render(e,args):
    slug=e['slug']
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]*',slug): raise ValueError('Unsafe slug')
    dest=Path(args.out,slug);dest.mkdir(parents=True,exist_ok=True)
    identity=hashlib.sha256(json.dumps([e,args.scale,Path(args.model).name,'vertical-20261214-aligned-v1'],sort_keys=True,ensure_ascii=False).encode()).hexdigest()
    qc=dest/'qa.json'
    if qc.exists() and (dest/'video.mp4').exists() and json.loads(qc.read_text()).get('input')==identity and not args.force:
        print('REUSE',slug,flush=True);return
    art(e,0,next(split(e['segments'][0]))).save(dest/'portada.jpg',quality=94)
    with tempfile.TemporaryDirectory(dir=dest) as td:
        tmp=Path(td);audio,rate,raw_cues,aligned,fallback=synthesize(e,args)
        with wave.open(str(tmp/'voice.wav'),'wb') as f:
            f.setparams((1,2,rate,0,'NONE',''))
            f.writeframes(np.clip(audio*28000,-32767,32767).astype('<i2').tobytes())
        nums=[];cues=[]
        for i,(a,b,cap,scene) in enumerate(raw_cues):
            start=round(a*FPS);end=round(b*FPS)
            if i==0:start=0
            elif start!=nums[-1][1]:start=nums[-1][1]
            if end<=start:raise ValueError('Caption shorter than one video frame')
            nums.append((start,end));cues.append((start/FPS,end/FPS,cap))
            img=tmp/f'{i:03}.jpg';art(e,scene,cap).save(img,quality=92)
        elapsed=nums[-1][1]/FPS
        if not 60<=elapsed<=179.5:raise ValueError(f'{slug}: {elapsed:.2f} seconds; adjust --scale or script')
        ls=tmp/'clips.txt'
        lines=['ffconcat version 1.0']
        for i,(a,b) in enumerate(nums):
            lines.extend([f"file '{i:03}.jpg'",f'duration {(b-a)/FPS:.4f}'])
        lines.append(f"file '{len(nums)-1:03}.jpg'")
        ls.write_text('\n'.join(lines)+'\n')
        out=tmp/'final.mp4'
        run('ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',ls,'-i',tmp/'voice.wav',
            '-map','0:v:0','-map','1:a:0','-vf',f'fps={FPS},format=yuv420p','-t',f'{elapsed:.4f}',
            '-c:v','libx264','-preset','veryfast','-crf','20','-threads','2','-af','loudnorm=I=-16:TP=-1.5:LRA=8','-ar','48000',
            '-c:a','aac','-b:a','160k','-movflags','+faststart',out)
        meta=probe(out);v=next(x for x in meta['streams'] if x['codec_type']=='video');audio=next(x for x in meta['streams'] if x['codec_type']=='audio')
        dur=float(meta['format']['duration'])
        if (v['width'],v['height'])!=(W,H) or not 60<=dur<=180 or abs(float(audio['duration'])-float(v['duration']))>.30:
            raise ValueError('Output dimensions, duration or AV sync')
        log=run('ffmpeg','-hide_banner','-v','info','-i',out,'-vf','blackdetect=d=0.15:pix_th=0.06','-an','-f','null','-',capture_output=True,text=True).stderr
        if 'black_start:' in log:raise ValueError('Black frames detected')
        out.replace(dest/'video.mp4')
    def stamp(t):
        ms=round(t*1000);return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'
    (dest/'subtitulos.srt').write_text('\n\n'.join(f'{i}\n{stamp(a)} --> {stamp(b)}\n{cap}' for i,(a,b,cap) in enumerate(cues,1))+'\n',encoding='utf-8')
    links='\n'.join(f"{x.get('label','Fuente')}: {x['url']}" for x in e['sources'])
    (dest/'publicacion.txt').write_text(f"{e['title']}: la historia de la canción | Soul of Songs\n\n{e['segments'][0]}\n\nLee Soul of Songs: {e.get('webUrl') or BASE}\n\nFuentes:\n{links}\n\nNarración sintética. Gráficos originales. Sin música ni grabaciones del artista.\n\nEtiquetas: historia de canciones, Soul of Songs, {e['title']}, {e['author']}, {e['performer']}\n",encoding='utf-8')
    pubtitle=(f"{e['title']}: la historia de la canción | {e['performer']}")
    if len(pubtitle)>100: pubtitle=f"{e['title']}: la historia de la canción | Soul of Songs"
    story='\n\n'.join(e['segments'][:-1])
    link=e.get('webUrl') or BASE
    desc=story+'\n\nLee la historia completa y sus fuentes: '+link+'\n\nFuentes:\n'+links+'\n\nNarración sintética. Ilustraciones vectoriales originales. Sin música ni grabaciones del artista.\n#SoulOfSongs #HistoriasDeCanciones'
    pub=dict(slug=slug,title=pubtitle,description=desc,tags=['Soul of Songs','historia de canciones',e['title'],e['author'],e['performer']],story_url=link,source_urls=[x['url'] for x in e['sources']],video='video.mp4',thumbnail='portada.jpg',sha256=hashlib.file_digest((dest/'video.mp4').open('rb'),'sha256').hexdigest(),qa_passed=False,contains_synthetic_media=True,made_for_kids=False,rights='Narración sintética CC0 DaveFX; gráficos originales; sin música.')
    (dest/'upload.json').write_text(json.dumps(pub,ensure_ascii=False,indent=2),encoding='utf-8')
    qc.write_text(json.dumps(dict(input=identity,duration=dur,dimensions=[W,H],captionCount=len(cues),alignedGroups=aligned,independentGroups=fallback,blackDetection='passed',rights='original procedural scene graphics; no music; Piper es_ES-davefx-medium verified CC0 dataset and CC0 base; narration is synthetic',manualReview='Required: listen for names, review cuts/captions and sources. Do not publish from this QA alone.'),ensure_ascii=False,indent=2))
    print('RENDERED',slug,round(dur,2),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('episodes');p.add_argument('model');p.add_argument('out');p.add_argument('--scale',type=float,default=1.24);p.add_argument('--force',action='store_true');p.add_argument('--slug')
    a=p.parse_args();errors=[]
    for e in json.loads(Path(a.episodes).read_text()):
        if a.slug and e['slug']!=a.slug: continue
        try: render(e,a)
        except Exception as x: print('ERROR',e['slug'],x,file=sys.stderr,flush=True);errors.append(e['slug'])
    sys.exit(bool(errors))
