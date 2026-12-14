import re
import json
TL = json.load(open('/home/claude/geoloco_ant/out/timeline.json'))
def tc(t): return f'{int(t // 60):02d}:{t % 60:05.2f}'
L = TL['lines']
CONTR = [('It does not fit', "It doesn't fit"), ('it does not fit', "it doesn't fit"), ('does not fit', "doesn't fit"),
         ('That is', "That's"), ('we will', "we'll"), ('We will', "We'll"), ('Let us', "Let's"),
         ('did not fit', "didn't fit"), ('We are at', "We're at"), ('It is free', "It's free"), ('If you are enjoying', "If you're enjoying"),
         ('They are so small', "They're so small"), ('there are still', "there's still")]
W={'40':'forty','32':'thirty-two'}
for l in L:
    if l['who'] == 'N':
        for a, b in CONTR: l['text'] = l['text'].replace(a, b)
        l['text'] = re.sub(r'\b(\d+)\b', lambda m: W.get(m.group(1), m.group(1)), l['text'])
N = [l for l in L if l['who'] == 'N']; P = [l for l in L if l['who'] != 'N']
def parts(lines, lim=2400):
    ps, cur = [], []
    for l in lines:
        if cur and sum(len(x['text']) + 2 for x in cur) + len(l['text']) > lim: ps.append(cur); cur = []
        cur.append(l)
    if cur: ps.append(cur)
    return ps
D = '=' * 60
out = [f'GEOLOCO · HOW MANY COUNTRIES FIT INSIDE ANTARCTICA? · ELEVENLABS TEXT (EN)',
       f'{len(N)} narrator lines + {len(P)} country lines. Paste each block as it is (only spoken text).', '']
NP = parts(N)
for i, p in enumerate(NP, 1):
    out += [D, f'NARRATOR · PART {i}/{len(NP)} ({sum(len(x["text"]) for x in p)} chars)', D, '']
    out.append('\n\n'.join(x['text'] for x in p)); out.append('')
PP = parts(P)
for i, p in enumerate(PP, 1):
    out += [D, f'COUNTRIES · PART {i}/{len(PP)}', D, '']
    out.append('\n\n'.join(x['text'] for x in p)); out.append('')
out += [D, 'REFERENCE (do not paste): order, timecode and speaker', D]
for l in L:
    who = 'NARRATOR' if l['who'] == 'N' else l['who'].upper()
    out.append(f'{tc(l["t0"])}  [{l["id"]}] {who}: {l["text"]}')
open('/mnt/project-files/geoloco/antartida/guion_voz_EN_elevenlabs.txt', 'w').write('\n'.join(out) + '\n')
print(len(N), len(P), [sum(len(x['text']) for x in p) for p in NP], [sum(len(x['text']) for x in p) for p in PP])
