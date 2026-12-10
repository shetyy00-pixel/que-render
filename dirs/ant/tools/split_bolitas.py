import json, sys, re, difflib, unicodedata, numpy as np, soundfile as sf, subprocess
import sherpa_onnx, sys
sys.path.insert(0,'tools'); from cuts import silences, best_cut
d='/home/user/models/sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8/'
r=sherpa_onnx.OfflineRecognizer.from_transducer(encoder=d+'encoder.int8.onnx',decoder=d+'decoder.int8.onnx',joiner=d+'joiner.int8.onnx',tokens=d+'tokens.txt',model_type='nemo_transducer',num_threads=4)
L=json.load(open('lines.json'))
def norm(w):
    w=unicodedata.normalize('NFD',w.lower()); w=''.join(c for c in w if unicodedata.category(c)!='Mn'); return re.sub(r'[^a-z0-9]','',w)
SR=48000
for sp in ['ARG','AUS','CHL','FRA','GBR','NOR','NZL','RUS','TRA','USA']:
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i',f'voces/raw/{sp}.mp3','-ar','16000','-ac','1','/tmp/s16.wav'],check=True)
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i',f'voces/raw/{sp}.mp3','-ar',str(SR),'-ac','1','/tmp/s48.wav'],check=True)
    x,_=sf.read('/tmp/s16.wav',dtype='float32'); A,_=sf.read('/tmp/s48.wav')
    s=r.create_stream(); s.accept_waveform(16000,x); r.decode_stream(s); res=s.result
    W=[]
    for tok,ts in zip(res.tokens,res.timestamps):
        if tok.startswith(' ') or not W: W.append([ts,tok.strip()])
        else: W[-1][1]+=tok
    TW=[(t,norm(w)) for t,w in W if norm(w)]
    ls=[l for l in L if l['sp']==sp]
    SW=[(li,norm(w)) for li,l in enumerate(ls) for w in l['say'].replace('[serious]','').split() if norm(w)]
    sm=difflib.SequenceMatcher(None,[a[1] for a in SW],[b[1] for b in TW],autojunk=False)
    first={}
    for a,b,n in sm.get_matching_blocks():
        for k in range(n):
            li=SW[a+k][0]; first.setdefault(li,TW[b+k][0]) if SW[a+k-1:a+k] and SW[a+k-1][0]!=li or a+k==0 else None
    # inicio de cada frase = primera palabra casada que es la primera de la frase o la primera casada de la frase
    starts=[]
    for li in range(len(ls)):
        idx=[k for k,(l2,_) in enumerate(SW) if l2==li]
        t=None
        for a,b,n in sm.get_matching_blocks():
            for k in range(n):
                if a+k in idx and t is None: t=TW[b+k][0]-0.04*(idx.index(a+k))
        starts.append(t)
    print(sp, res.text, [None if t is None else round(t,2) for t in starts])
    runs=silences(A,SR)
    cuts=[0.0]
    for i in range(1,len(ls)):
        tg=starts[i]; lo=(starts[i-1] or 0)+0.3; rr=best_cut(runs,lo,tg+0.12,tg)
        cuts.append((rr[0]+min(rr[1],tg+0.12))/2 if rr else tg-0.05)
        if not rr: print('   SIN SILENCIO', ls[i]['id'])
    cuts.append(len(A)/SR)
    for i,l in enumerate(ls):
        seg=A[int(cuts[i]*SR):int(cuts[i+1]*SR)]
        sf.write(f'voces/{l["id"]}.wav',seg,SR)
        print('   ',l['id'],round(cuts[i],2),round(cuts[i+1],2))
