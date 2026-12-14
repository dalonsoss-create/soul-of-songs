#!/usr/bin/env python3
"""Independent technical QA for rendered Soul of Songs episodes; optional local ASR."""
import argparse, csv, difflib, hashlib, json, re, subprocess as sp, unicodedata
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

def proc(*args): return sp.check_output(list(map(str,args)),stderr=sp.STDOUT)
def norm(text):
    text=''.join(c for c in unicodedata.normalize('NFD',text.casefold()) if unicodedata.category(c)!='Mn')
    return re.findall(r'\b\w+\b',text)
def ffprobe(p): return json.loads(proc('ffprobe','-v','error','-show_streams','-show_format','-of','json',p))
def sec(t):
    h,m,s=t.replace(',', '.').split(':');return int(h)*3600+int(m)*60+float(s)
def score(a,b):
    # Word error rate (including substitutions, insertions and deletions).
    v=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        n=[i]+[0]*len(b)
        for j,y in enumerate(b,1): n[j]=min(v[j]+1,n[j-1]+1,v[j-1]+(x!=y))
        v=n
    return v[-1]/max(1,len(a))
def check(ep,root,model):
    d=root/ep['slug']; p=d/'video.mp4'; q=d/'qa.json'; result={'slug':ep['slug'],'title':ep['title'],'errors':[],'warnings':[]}
    errors=result['errors'];warn=result['warnings'];
    if not p.exists() or not q.exists(): errors.append('missing rendered video or QA');return result
    m=json.loads(q.read_text()); probe=ffprobe(p);duration=float(probe['format']['duration']);result['duration']=round(duration,3)
    v=[s for s in probe['streams'] if s['codec_type']=='video']; a=[s for s in probe['streams'] if s['codec_type']=='audio']
    if len(v)!=1 or len(a)!=1 or [v[0]['width'],v[0]['height']]!=[1080,1920] or v[0]['codec_name']!='h264' or a[0]['codec_name']!='aac':errors.append('invalid format')
    if not 60<=duration<=180: errors.append('duration out of range')
    if m.get('blackDetection')!='passed': errors.append('black detection failed')
    if v and a and abs(float(v[0]['duration'])-float(a[0]['duration']))>.30: errors.append('AV duration mismatch')
    srt=(d/'subtitulos.srt').read_text(); cues=[]
    for block in re.split(r'\n\s*\n',srt.strip()):
        lines=block.splitlines(); start,end=lines[1].split(' --> '); cues.append((sec(start),sec(end),' '.join(lines[2:])))
    result['captions']=len(cues); expected=' '.join(ep['segments']);captions=' '.join(c[2] for c in cues)
    if norm(expected)!=norm(captions):errors.append('caption text mismatch')
    if not cues or cues[0][0]>.06 or abs(duration-cues[-1][1])>.35 or any(b[0]<a[1]-.02 or b[0]-a[1]>.10 for a,b in zip(cues,cues[1:])):errors.append('caption timeline gaps/overlap')
    try:
        log=proc('ffmpeg','-hide_banner','-i',p,'-vn','-af','loudnorm=I=-16:TP=-1.5:LRA=8:print_format=json,silencedetect=n=-42dB:d=1.6','-f','null','-').decode(errors='replace')
        j=json.loads(log[log.rfind('{'):log.rfind('}')+1]);result['lufs']=float(j['input_i']);result['true_peak_db']=float(j['input_tp'])
        if not -21<=result['lufs']<=-12:errors.append('loudness outside target')
        if result['true_peak_db']>-.1:errors.append('clipped peak')
        ds=[float(x) for x in re.findall(r'silence_duration: ([0-9.]+)',log)]
        if any(x>2.0 for x in ds):warn.append('long silence >2s')
    except Exception as x:errors.append('audio measurement failed: '+str(x)[:150])
    if model:
        try:
            import numpy as np
            raw=sp.check_output(['ffmpeg','-v','error','-i',str(p),'-vn','-ac','1','-ar','16000','-f','f32le','-'])
            audio=np.frombuffer(raw,dtype=np.float32)
            segs,info=model.transcribe(audio,language='es',beam_size=2,condition_on_previous_text=False,word_timestamps=True)
            transcript=' '.join(s.text.strip() for s in segs).strip(); result['transcript']=transcript
            # Compare expected script, plus phonetic substitutions as rendered.
            mapping=ep.get('pronunciation',{}); lookup={k.casefold():v for k,v in mapping.items()}; keys=sorted(mapping,key=len,reverse=True)
            spoken=re.sub(r'(?<!\w)(?:'+'|'.join(map(re.escape,keys))+r')(?!\w)',lambda m:lookup[m.group(0).casefold()],expected,flags=re.I) if keys else expected
            result['wer']=round(min(score(norm(expected),norm(transcript)),score(norm(spoken),norm(transcript))),3)
            if result['wer']>.25:errors.append('ASR transcription deviation >25%')
            elif result['wer']>.12:warn.append('review ASR differences, especially names')
        except Exception as x:warn.append('ASR unavailable: '+str(x)[:180])
    else:warn.append('ASR not run')
    result['technical_pass']=not errors; result['human_audio_review']='Not performed; ASR not equivalent to listening. Names remain approximate.'
    meta=json.loads((d/'upload.json').read_text());result['sha256']=hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
    if meta['sha256']!=result['sha256']:errors.append('manifest hash mismatch');result['technical_pass']=False
    (d/'qc_independent.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print(ep['slug'],f'{duration:.1f}s',f'WER={result.get("wer","n/a")}',f'errors={errors}',f'warnings={warn}',flush=True)
    return result

def main():
    a=argparse.ArgumentParser();a.add_argument('catalog');a.add_argument('outputs');a.add_argument('--asr-model');a.add_argument('--slug');a.add_argument('--skip-existing',action='store_true');args=a.parse_args()
    root=Path(args.outputs);model=None
    if args.asr_model:
        from faster_whisper import WhisperModel
        model=WhisperModel(args.asr_model,device='cpu',compute_type='int8',cpu_threads=2,local_files_only=True)
    result=[]
    for ep in json.loads(Path(args.catalog).read_text()):
        if args.slug and args.slug!=ep['slug']:continue
        d=root/ep['slug']/'qc_independent.json'
        if args.skip_existing and d.exists(): result.append(json.loads(d.read_text()));continue
        result.append(check(ep,root,model))
    (root/'qa-summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__': main()
