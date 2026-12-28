"""Corta cada toma en frases (id de guion) con las palabras y sus tiempos."""
import json,re,subprocess,numpy as np
D='/home/claude/gem/el/'
idx=json.load(open(D+'idx.json')); B=json.load(open('/tmp/bloques.json'))
CH={'[outraged, funny] [strong Mex':'c_MEX','[smug, teasing] [strong Chi':'c_CHL','[excited, proud] [strong Col':'c_COL','[outraged, funny] [strong Arg':'c_ARG','[annoyed, shouting] [strong Aus':'c_AUS','[offended, surprised] [strong New':'c_NZL','[angry, shouting] ¡Oye':'c_TCD','[offended, stubborn] [strong Rom':'c_ROU'}
def limpio(ws):
    out=[];inn=False
    for w in ws:
        t=w['text']
        if t.startswith('['): inn=True
        if not inn: out.append(w)
        if ']' in t: inn=False
    return out
n=lambda s: re.sub(r'[^\wáéíóúñü]','',s.lower())
def tomas():
    R={}
    for k,v in idx.items():
        W=limpio(v['words']); p=v['prompt']
        c=[i for a,i in CH.items() if p.startswith(a)]
        if c: R.setdefault(c[0],[]).append((k,W)); continue
        t0=n(re.sub(r'\[[^\]]*\]','',p))[:60]
        for b in B:
            if n(''.join(x[1] for x in b))[:60]==t0:
                tok=[(l,w) for l,t in b for w in t.split()]
                if [n(w['text']) for w in W]!=[n(w) for _,w in tok]:
                    import difflib
                    a,c_=[n(w['text']) for w in W],[n(w) for _,w in tok]
                    print('DIF',k,[(a[i1:i2],c_[j1:j2]) for o,i1,i2,j1,j2 in difflib.SequenceMatcher(None,a,c_,False).get_opcodes() if o!='equal'])
                    continue
                i=0
                for l,t in b:
                    m=len(t.split()); R.setdefault(l,[]).append((k,W[i:i+m])); i+=m
    return R
def audio(k,_c={}):
    if k not in _c: _c[k]=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',D+k+'.mp3','-ac','1','-ar','48000','-f','f32le','-'],capture_output=True).stdout,np.float32)
    return _c[k]
if __name__=='__main__':
    R=tomas(); print(len(R),{l:len(v) for l,v in R.items() if len(v)<2})
