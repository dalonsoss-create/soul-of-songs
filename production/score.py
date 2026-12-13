"""Original, non-quoted felt-key motif and an evolving stereo pad."""
import wave
import numpy as np


def score(path, duration):
    rate = 44100
    t = np.arange(round(duration * rate)) / rate
    music = np.zeros((len(t), 2), dtype=np.float32)
    chords = [(45,52,59), (41,52,57), (48,55,62), (43,50,59)]
    for bar, start in enumerate(np.arange(.12, duration, 6.4)):
        chord = chords[bar % len(chords)]
        for i, note in enumerate(chord):
            f = 440 * 2**((note-69)/12)
            local = t - start
            env = np.clip(local/1.5, 0, 1) * np.clip((7.7-local)/2.4, 0, 1)
            for channel, detune in enumerate([.9994,1.0006]):
                music[:, channel] += .022*env*np.sin(2*np.pi*f*detune*t)
        for delay, note in [(0.25,chord[1]+12),(2.6,chord[2]+12),(4.5,chord[0]+12)]:
            local = np.maximum(0,t-start-delay)
            f = 440*2**((note-69)/12)
            sound = (1-np.exp(-local*68))*np.exp(-local*1.1)
            sound *= np.sin(2*np.pi*f*local)+.27*np.sin(2*np.pi*f*2.002*local)
            music += (.052*sound)[:,None]*np.array([.92,1.0])
    music *= np.clip((duration-t)/1.20,0,1)[:,None]
    with wave.open(str(path),'wb') as out:
        out.setparams((2,2,rate,0,'NONE',''))
        out.writeframes((32767*music).astype('<i2').tobytes())
