import sys, json, numpy as np, soundfile as sf, subprocess, sherpa_onnx
sys.path.insert(0, '/home/claude/ant/tools'); from cuts import silences
d = '/home/claude/models/sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8/'
r = sherpa_onnx.OfflineRecognizer.from_transducer(encoder=d+'encoder.int8.onnx', decoder=d+'decoder.int8.onnx', joiner=d+'joiner.int8.onnx', tokens=d+'tokens.txt', model_type='nemo_transducer', num_threads=4)
src = sys.argv[1]; out = sys.argv[2]
subprocess.run(['ffmpeg','-y','-loglevel','error','-i',src,'-ar','16000','-ac','1','/tmp/a16.wav'],check=True)
x, _ = sf.read('/tmp/a16.wav', dtype='float32'); SR = 16000
runs = silences(x, SR, th_db=-45, min_ms=200)
cuts = [0.0]; last = 0.0
for s, e in runs:
    m = (s + e) / 2
    if m - last > 18: cuts.append(m); last = m
cuts.append(len(x) / SR)
W = []
for a, b in zip(cuts[:-1], cuts[1:]):
    st = r.create_stream(); st.accept_waveform(SR, x[int(a*SR):int(b*SR)]); r.decode_stream(st); res = st.result
    for tok, ts in zip(res.tokens, res.timestamps):
        if tok.startswith(' ') or not W or W[-1][2] != a: W.append([a + ts, tok.strip(), a])
        else: W[-1][1] += tok
json.dump([[round(t, 3), w] for t, w, _ in W if w], open(out, 'w'), ensure_ascii=False)
print(len(W), 'palabras'); print(' '.join(w for _, w, _ in W)[:3000])
