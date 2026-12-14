#!/usr/bin/env python3
"""Download exact checked open-licensed voice model and prepare phoneme-alignment graph."""
import argparse,hashlib,shutil
from pathlib import Path
from urllib.request import urlopen
import onnx
from piper_tts.patch_voice_with_alignment import add_alignment_output
REV='b955d4c0b44d917ff51af8cd5710545f874ccc54'
BASE=f'https://huggingface.co/rhasspy/piper-voices/resolve/{REV}/es/es_ES/davefx/medium/'
DIGESTS={'onnx':'d2c9224e122321aac3c33343957fff4d0f465226cb74c66b0f520ca3f8c0dd07','onnx.json':'7d82d069eccca0f87963bd23c33166fe1ef6d24a6b231543931bfe692397f256'}
def main():
    a=argparse.ArgumentParser();a.add_argument('directory',type=Path);d=a.parse_args().directory;d.mkdir(parents=True,exist_ok=True)
    for ext,expected in DIGESTS.items():
        p=d/('narrator.'+ext)
        if not p.exists():
            with urlopen(BASE+'es_ES-davefx-medium.'+ext,timeout=180) as source, p.open('wb') as dest:shutil.copyfileobj(source,dest)
        with p.open('rb') as f:
            if hashlib.file_digest(f,'sha256').hexdigest()!=expected:raise ValueError('Voice model revision or download mismatch')
    with urlopen(BASE+'MODEL_CARD',timeout=30) as source:(d/'MODEL_CARD').write_bytes(source.read())
    m=onnx.load(d/'narrator.onnx');add_alignment_output(m);onnx.save(m,d/'narrator-aligned.onnx')
    shutil.copyfile(d/'narrator.onnx.json',d/'narrator-aligned.onnx.json')
if __name__=='__main__':main()
