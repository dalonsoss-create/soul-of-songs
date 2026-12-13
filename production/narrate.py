"""Generate speech and captions from one marked-up Spanish script."""
import json
import re
import wave
from pathlib import Path

import numpy as np
from piper_tts import PiperVoice, SynthesisConfig


def narrate(episode, model, work):
    voice = PiperVoice.load(model)
    rate = voice.config.sample_rate
    cues, starts, pieces = [], [], []
    total = 0
    lexicon = episode["pronunciation"]
    pattern = re.compile(r"\b(" + "|".join(map(re.escape, lexicon)) + r")\b")
    for art, *sentences in episode["scenes"]:
        starts.append((art, total / rate))
        for sentence in sentences:
            groups = [part.strip() for part in sentence.split("|")]
            spoken = " ".join(groups)
            if lexicon:
                spoken = pattern.sub(lambda match: lexicon[match[0]], spoken)
            chunks = list(voice.synthesize(spoken, SynthesisConfig(
                length_scale=1.24, noise_scale=.50, noise_w_scale=.30
            ), include_alignments=True))
            if len(chunks) != 1:
                raise ValueError(f"Expected a single sentence: {sentence}")
            chunk = chunks[0]
            audio = chunk.audio_float_array
            onset = np.flatnonzero(abs(audio) > .006)
            left = max(0, onset[0] - int(.028 * rate))
            right = min(len(audio), onset[-1] + int(.07 * rate))
            start = total / rate
            word_starts = [0]
            position = 0
            pending = False
            for item in chunk.phoneme_alignments or []:
                if item.phoneme == " ":
                    pending = True
                elif pending and item.phoneme != "$":
                    word_starts.append(position)
                    pending = False
                position += int(item.num_samples)
            offsets = [0]
            count = 0
            if len(groups) > 1 and len(word_starts) == len(spoken.split()):
                for group in groups[:-1]:
                    count += len(group.split())
                    offsets.append(max(0, (word_starts[count] - left) / rate))
            else:
                groups = [" ".join(groups)]
            end = (right - left) / rate
            for i, group in enumerate(groups):
                until = offsets[i+1] if i+1 < len(offsets) else end
                cues.append((start+offsets[i], start+until, group))
            samples = audio[left:right]
            pause = .64 if sentence == sentences[-1] else .33
            if art == episode["scenes"][-1][0]:
                pause = .80
            pieces.extend([samples, np.zeros(round(rate*pause), dtype=np.float32)])
            total += len(samples) + len(pieces[-1])
    with wave.open(str(work/"voice.wav"), "wb") as out:
        out.setparams((1, 2, rate, 0, "NONE", ""))
        out.writeframes((np.concatenate(pieces)*27000).astype('<i2').tobytes())
    timeline = dict(duration=total/rate, scenes=starts, cues=cues)
    (work/"timeline.json").write_text(json.dumps(timeline, ensure_ascii=False,indent=2))
    return timeline
