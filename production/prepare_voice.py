"""Download the verified CC0/rdh revision of es_ES-davefx-medium."""
import argparse
import hashlib
from pathlib import Path
from urllib.request import urlopen
import onnx
from piper_tts.patch_voice_with_alignment import add_alignment_output

REVISION="b955d4c0b44d917ff51af8cd5710545f874ccc54"
BASE=f"https://huggingface.co/rhasspy/piper-voices/resolve/{REVISION}/es/es_ES/davefx/medium/"
DIGESTS={"onnx":"d2c9224e122321aac3c33343957fff4d0f465226cb74c66b0f520ca3f8c0dd07",
         "onnx.json":"7d82d069eccca0f87963bd23c33166fe1ef6d24a6b231543931bfe692397f256"}

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("directory",type=Path)
    directory=parser.parse_args().directory
    directory.mkdir(parents=True,exist_ok=True)
    for extension, digest in DIGESTS.items():
        with urlopen(BASE+"es_ES-davefx-medium."+extension,timeout=120) as source:
            data=source.read()
        if hashlib.sha256(data).hexdigest()!=digest:
            raise ValueError("Unexpected voice revision")
        (directory/("narrator."+extension)).write_bytes(data)
    filename=directory/"narrator.onnx"
    model=onnx.load(filename)
    add_alignment_output(model)
    onnx.save(model,filename)
    with urlopen(BASE+"MODEL_CARD",timeout=30) as source:
        (directory/"MODEL_CARD").write_bytes(source.read())
