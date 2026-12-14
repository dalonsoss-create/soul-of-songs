"""Piper sentence-level synthesis; exact caption boundaries from phoneme alignment
where possible, otherwise synthesize caption groups separately (never estimate timings)."""
import math,re, json
from pathlib import Path
from functools import lru_cache
import numpy as np
import onnxruntime as ort
from piper_tts import PiperVoice,SynthesisConfig
from piper_tts.config import PiperConfig

@lru_cache(maxsize=1)
def model(path):
    opts=ort.SessionOptions(); opts.intra_op_num_threads=2; opts.inter_op_num_threads=1
    opts.log_severity_level=3
    return PiperVoice(session=ort.InferenceSession(path,sess_options=opts,providers=['CPUExecutionProvider']),
                      config=PiperConfig.from_dict(json.loads(Path(path+'.json').read_text())))

def spoken(text,lex):
    if not lex:return text
    lookup={k.casefold():v for k,v in lex.items()}
    keys=sorted(lex,key=len,reverse=True)
    return re.sub(r'(?<!\w)(?:'+'|'.join(map(re.escape,keys))+r')(?!\w)',lambda m:lookup[m.group(0).casefold()],text,flags=re.I)

def clean_chunk(chunk):
    audio=chunk.audio_float_array.astype(np.float32)
    rate=chunk.sample_rate
    signal=np.flatnonzero(abs(audio)>.006)
    lo=max(0,int(signal[0])-round(rate*.028)) if len(signal) else 0
    hi=min(len(audio),int(signal[-1])+round(rate*.07)) if len(signal) else len(audio)
    return audio[lo:hi],lo,hi

def sentences(s):
    # Protect abbreviations before splitting. Restore exactly for captions.
    p=s.replace('R.E.M.','R§E§M§').replace('EE. UU.','EE§ UU§')
    return [x.replace('§','.') for x in re.split(r'(?<=[.!?…])\s+',p.strip()) if x]

def groups(s,n=72):
    # Prefer punctuation at a natural break near the target; never split words.
    words=s.split();out=[]
    while words:
        count=1
        while count<len(words) and len(' '.join(words[:count+1]))<=n:count+=1
        if count<len(words):
            natural=[i for i in range(2,count+1) if words[i-1].endswith((',',':',';')) and len(' '.join(words[:i]))>=n*.48]
            if natural:count=natural[-1]
        out.append(' '.join(words[:count]));words=words[count:]
    return out

def synthesize(ep,args):
    v=model(args.model);rate=v.config.sample_rate; conf=SynthesisConfig(length_scale=args.scale,noise_scale=.50,noise_w_scale=.30)
    pieces=[];cues=[];total=0;fallback=0;aligned=0
    def add_audio(audio,cap,scene,pause):
        nonlocal total
        start=total;pieces.append(audio);total+=len(audio)
        z=np.zeros(round(rate*pause),dtype=np.float32);pieces.append(z);total+=len(z)
        cues.append((start/rate,total/rate,cap,scene))
    for scene,segment in enumerate(ep['segments']):
        ss=sentences(segment)
        for k,sentence in enumerate(ss):
            g=groups(sentence);sp_groups=[spoken(x,ep.get('pronunciation',{})) for x in g]
            sent=' '.join(sp_groups)
            chunks=list(v.synthesize(sent,conf,include_alignments=True))
            pause=.48 if k==len(ss)-1 else .27
            if len(chunks)==1:
                chunk=chunks[0];audio,lo,hi=clean_chunk(chunk)
                word_starts=[0];position=0;pending=False
                for item in chunk.phoneme_alignments or []:
                    if item.phoneme==' ':pending=True
                    elif pending and item.phoneme!='$':
                        word_starts.append(position);pending=False
                    position+=int(item.num_samples)
                sizes=[len(x.split()) for x in sp_groups]
                if len(g)==1 or (sum(sizes)==len(word_starts) and len(word_starts)>1):
                    bounds=[0];count=0
                    for sz in sizes[:-1]:
                        count+=sz;bounds.append(max(0,min(len(audio),word_starts[count]-lo)))
                    bounds.append(len(audio))
                    if all(y>x for x,y in zip(bounds,bounds[1:])):
                        start=total;pieces.append(audio);total+=len(audio);z=np.zeros(round(rate*pause),dtype=np.float32);pieces.append(z);total+=len(z)
                        for i,cap in enumerate(g):
                            end=total/rate if i==len(g)-1 else (start+bounds[i+1])/rate
                            cues.append(((start+bounds[i])/rate,end,cap,scene))
                        aligned+=len(g);continue
            # Alignment mismatch or sentence split (often numeric expansion): exact caption
            # timings by independent synthesis, with a tiny pause and no invented offsets.
            fallback+=len(g)
            for i,(cap,sp_text) in enumerate(zip(g,sp_groups)):
                ch=list(v.synthesize(sp_text,conf,include_alignments=False))
                audio=np.concatenate([clean_chunk(c)[0] for c in ch])
                add_audio(audio,cap,scene,pause if i==len(g)-1 else .055)
    # Pad the complete waveform once to an exact video frame, never encode AAC per caption.
    n=math.ceil(total/rate*25)/25
    pieces.append(np.zeros(max(0,round(n*rate)-total),dtype=np.float32))
    cues[-1]=(cues[-1][0],n,cues[-1][2],cues[-1][3])
    return np.concatenate(pieces),rate,cues,aligned,fallback
