import json, numpy as np, sys
sys.argv=['x']; exec(open('align.py').read().split("T = json.load")[0])
tgt = load('/home/claude/ev/voz/narr.mp3')
fr = tgt[: len(tgt)//160*160].reshape(-1,160); en = 10*np.log10((fr**2).mean(1)+1e-10)
fj = np.load('map.npy'); segmap = json.load(open('segmap.json'))
T = json.load(open('/home/claude/ev/out/timeline.json')); L = {l['id']: l for l in T['lines']}
def mp(t_orig, sm):
    lid, pos, a0, ln = sm; r = pos + (t_orig - a0); i = r*100
    return np.interp(i, np.arange(len(fj)), fj)/100
thr = np.percentile(en, 30)
print('thr', thr, np.percentile(en,[10,50,90]))
bad=0
for sm in segmap:
    l = L[sm[0]]
    for sg in l['segs']:
        s = mp(sg['s'], sm); e = mp(sg['e'], sm)
        i = int(s*100); pre = en[max(0,i-15):i].mean(); post = en[i:i+15].mean()
        # nearest onset: first frame >= i-30 where energy crosses thr
        ok = pre < thr+6 and post > thr+6
        if not ok: bad+=1
        if not ok or sm[0] in ('h1','b_67_0','b_78_1','e2'): print(sm[0], round(s,2), round(e,2), round(pre,1), round(post,1), 'OK' if ok else '??', sg['text'][:40])
print('bad', bad)
