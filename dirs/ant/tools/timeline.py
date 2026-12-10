"""Une las frases (out/v/NNN.wav o voces de Beli en voces/audios/NNN_XX.mp3) con pausas
y saca tiempos por palabra con faster-whisper -> out/timeline.json + out/voice.wav"""
import json, sys, os, glob, subprocess, unicodedata, re
import numpy as np, soundfile as sf

P = '/home/user/ant/'
SR = 48000
L = json.load(open(P + 'lines.json'))
SRC = sys.argv[1] if len(sys.argv) > 1 else P + 'out/v'

SECTION = {5, 20, 37, 52, 61, 69, 75, 82, 88, 93, 106}
SPIN = {61, 69, 75, 82, 88}

def pause_after(i):
    a, b = L[i], L[i + 1] if i + 1 < len(L) else None
    if b is None: return 0.9
    n = a['n']
    if n <= 3: return 0.28
    if n == 4: return 0.75
    if n in SPIN: return 2.2
    if b['n'] in (61, 69, 75, 82, 88, 93): return 2.4
    if b['n'] in SECTION: return 1.25
    if 'Gana' in a['text'] or 'Punto para' in a['text']: return 0.8
    if b['sp'] != 'N' and a['sp'] != b['sp']: return 0.22
    if a['sp'] != 'N' and b['sp'] != 'N': return 0.3
    return 0.42

def load(n, sp):
    cands = glob.glob(f'{SRC}/{n:03d}*.*')
    f = cands[0]
    tmp = '/tmp/_tl.wav'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', f, '-af',
                    'silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse',
                    '-ar', str(SR), '-ac', '1', tmp], check=True)
    a, _ = sf.read(tmp)
    return a

def norm(w):
    w = unicodedata.normalize('NFD', w.lower())
    return re.sub(r'[^a-z0-9ñ]', '', ''.join(c for c in w if unicodedata.category(c) != 'Mn'))

from faster_whisper import WhisperModel
wm = WhisperModel('/tmp/kk/whisper', device='cpu', compute_type='int8')

t = 0.0; chunks = []; out = []
for i, l in enumerate(L):
    a = load(l['n'], l['sp'])
    d = len(a) / SR
    sf.write('/tmp/_line.wav', a, SR)
    segs, _ = wm.transcribe(a[::3].astype(np.float32), language='es', word_timestamps=True, beam_size=1,
                            initial_prompt=l['say'])
    words = [dict(w=w.word.strip(), n=norm(w.word), s=round(t + w.start, 3), e=round(t + w.end, 3)) for s in segs for w in s.words]
    nsay = len(l['say'].split())
    if len(words) < 0.7 * nsay:
        segs, _ = wm.transcribe(a[::3].astype(np.float32), language='es', word_timestamps=True, beam_size=5)
        w2 = [dict(w=w.word.strip(), n=norm(w.word), s=round(t + w.start, 3), e=round(t + w.end, 3)) for s in segs for w in s.words]
        if len(w2) > len(words): words = w2
    if len(words) < 0.7 * nsay:
        sw = l['say'].split(); tot = sum(len(x) + 1 for x in sw); acc = 0; words = []
        for x in sw:
            s0 = t + d * acc / tot; acc += len(x) + 1
            words.append(dict(w=x, n=norm(x), s=round(s0, 3), e=round(t + d * acc / tot, 3)))
    out.append(dict(n=l['n'], sp=l['sp'], text=l['text'], say=l['say'], s=round(t, 3), e=round(t + d, 3), words=words))
    chunks.append(a)
    p = pause_after(i)
    chunks.append(np.zeros(int(p * SR)))
    t += d + p
    print(l['n'], round(out[-1]['s'], 2), round(d, 2), len(words), flush=True)
voice = np.concatenate(chunks)
sf.write(P + 'out/voice.wav', voice, SR)
json.dump(dict(total=round(len(voice) / SR, 3), lines=out), open(P + 'out/timeline.json', 'w'), ensure_ascii=False, indent=0)
print('TOTAL', len(voice) / SR)
