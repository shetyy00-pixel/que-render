import json, sys
from faster_whisper import WhisperModel
m = WhisperModel('/home/claude/models/wm', device='cpu', compute_type='int8', cpu_threads=3)
txt = open('/mnt/project-files/estados-eeuu/narrador_estados.txt').read()
import soundfile as sf
a, _ = sf.read(sys.argv[1], dtype='float32')
segs, info = m.transcribe(a, language='es', word_timestamps=True, beam_size=5, vad_filter=False,
                          initial_prompt='Estados Unidos, Ród Áiland, Délawer, Conéticat, Nueva Yérsey, kilómetros cuadrados.')
W = []
for s in segs:
    for w in s.words: W.append([round(w.start, 3), round(w.end, 3), w.word.strip()])
    print(round(s.end, 1), s.text, flush=True)
json.dump(W, open(sys.argv[2], 'w'), ensure_ascii=False)
print('palabras', len(W))
