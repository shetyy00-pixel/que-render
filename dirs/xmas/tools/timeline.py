# Builds out/timeline.json from the story beats + narration timing (real alignment if out/narr_align.json exists,
# otherwise an estimate) + country clip durations.
import json, os, re, sys, glob, math
import soundfile as sf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import story as S

ROOT = '/home/claude/xmas'
NARR = '/mnt/project-files/geoloco/navidad-prohibida/1_NARRADOR.txt'
LINES = [l.strip() for l in open(NARR, encoding='utf-8').read().split('\n\n') if l.strip()]
assert len(LINES) == 80, len(LINES)
CLIP_ORDER = ['USA', 'MEX', 'CUB', 'VEN', 'GBR', 'RUS', 'UKR', 'TUR', 'ZAF', 'SOM', 'PSE', 'IRQ', 'SAU', 'PAK', 'MDV',
              'TJK', 'JPN', 'CHN', 'AUS', 'BRN', 'PRK']
CLIP_FILES = sorted(glob.glob(f'{ROOT}/clips/[0-2][0-9]_*.wav'))
CLIP_TEXT = {}
for l in open('/mnt/project-files/geoloco/navidad-prohibida/2_BOLITAS_PAISES.txt', encoding='utf-8'):
    if ':' in l: CLIP_TEXT[len(CLIP_TEXT)] = l.split(':', 1)[1].strip()

def norm(w): return re.sub(r"[^a-z0-9']", '', w.lower())

def est_words(text):
    """estimated word timings for one line (relative), ~2.6 words/s with pauses on punctuation"""
    out = []; t = 0.0
    for w in text.split():
        d = 0.10 + 0.047 * len(norm(w))
        out.append(dict(w=w, t0=round(t, 3), t1=round(t + d, 3)))
        t += d + 0.02
        if w.endswith('...'): t += 0.38
        elif w[-1] in '.?!': t += 0.26
        elif w[-1] in ',:;': t += 0.12
    return out, t

ALIGN = None
if os.path.exists(f'{ROOT}/out/narr_align.json'):
    ALIGN = json.load(open(f'{ROOT}/out/narr_align.json'))     # {"1": {"src0":..,"src1":..,"words":[{w,t0,t1} relative]}}

def line_info(n):
    if ALIGN:
        a = ALIGN[str(n)]; return a['words'], a['src1'] - a['src0'], a['src0']
    w, d = est_words(LINES[n - 1]); return w, d, None

GAP_N, GAP_P0, GAP_P1 = 0.22, 0.10, 0.28

def build():
    t = 0.0
    lines, clips, visits, beats, events = {}, {}, [], [], []
    for bi, B in enumerate(S.BEATS):
        kind = B.get('kind', 'visit')
        has_start = any(a == 'start' for _, a in B.get('visits', []))
        lead = 0.42 if (has_start or kind in ('tease', 'round')) else 0.12
        if bi == 0: lead = 0.25
        ta = t + lead
        local_words = {}
        for it in B['say']:
            if isinstance(it, int):
                words, d, src0 = line_info(it)
                lines[it] = dict(t0=round(ta, 3), t1=round(ta + d, 3), src0=src0, text=LINES[it - 1],
                                 words=[dict(w=w['w'], t0=round(ta + w['t0'], 3), t1=round(ta + w['t1'], 3)) for w in words])
                local_words[it] = lines[it]['words']
                ta += d + GAP_N
            else:
                iso = it[2:]; k = CLIP_ORDER.index(iso)
                ta += GAP_P0 - GAP_N if ta > t + lead else 0
                d = sf.info(CLIP_FILES[k]).duration
                clips[iso] = dict(t0=round(ta, 3), t1=round(ta + d, 3), file=os.path.basename(CLIP_FILES[k]), text=CLIP_TEXT[k])
                ta += d + GAP_P1
        audio_end = ta - (GAP_N if B['say'] and isinstance(B['say'][-1], int) else GAP_P1) if B['say'] else t

        def wtime(anchor):
            _, n, key = anchor
            for w in local_words[n]:
                if norm(w['w']).startswith(key): return w['t0']
            raise KeyError((n, key))

        # visits
        vs = B.get('visits', [])
        times = []
        for iso, a in vs:
            if a == 'start': times.append(t)
            elif a is None: times.append(None)
            else: times.append(max(t, wtime(a) - 0.40))
        # fill unanchored runs
        n = len(vs); i = 0
        while i < n:
            if times[i] is not None: i += 1; continue
            j = i
            while j < n and times[j] is None: j += 1
            prev = times[i - 1] if i > 0 else None
            nxt = times[j] if j < n else None
            cnt = j - i
            if prev is None and nxt is None:
                # pure sweep (or sweep during a line with no anchor)
                span = max(audio_end - t, 0) if B['say'] else 0
                step = max(S.SWEEP, span / cnt) if span else S.SWEEP
                if B['say']: step = min(step, 1.4)
                for k in range(cnt): times[i + k] = t + k * step
            elif nxt is None:
                span = audio_end - prev
                step = max(S.SWEEP, min(1.4, span / (cnt + 0.6)))
                step = max(step, 0.0)
                first = max(1.0, min(2.2, span * 0.25)) if B['say'] else S.SWEEP
                for k in range(cnt): times[i + k] = prev + first + k * step
            else:
                step = (nxt - prev) / (cnt + 1)
                for k in range(cnt): times[i + k] = prev + (k + 1) * step
            i = j
        for k in range(1, n):     # monotonic with a minimum spacing
            times[k] = max(times[k], times[k - 1] + 0.5)
        for (iso, a), tv in zip(vs, times):
            visits.append(dict(iso=iso, t0=round(tv, 3), cat=S.category(iso), hero=(a == 'start' or (a not in (None,)) ),
                               beat=bi))
        end = audio_end + 0.40
        if vs:
            last_hold = S.SWEEP if vs[-1][1] is None else 1.3
            end = max(end, times[-1] + last_hold)
        for name, a in B.get('ev', []):
            events.append(dict(type=name, t=round(wtime(a), 3), iso=vs[0][0]))
        bd = dict(kind=kind, t0=round(t, 3), t1=round(end, 3))
        for k in ('round', 'view', 'tease'):
            if k in B: bd[k] = B[k]
        bd['lines'] = [x for x in B['say'] if isinstance(x, int)]
        beats.append(bd)
        t = end
    total = round(t + 1.2, 3)
    # visit end = next visit start
    for a, b in zip(visits, visits[1:]): a['t1'] = b['t0']
    visits[-1]['t1'] = beats[-1]['t0']
    icons = []
    for iso, em, (_, n, key) in S.ICONS:
        for w in lines[n]['words']:
            if norm(w['w']).startswith(key): icons.append(dict(iso=iso, emoji=em, t=w['t0'])); break
        else: raise KeyError((n, key))
    seen = [v['iso'] for v in visits]
    assert len(seen) == len(set(seen)) == 195, (len(seen), len(set(seen)), [x for x in seen if seen.count(x) > 1])
    return dict(total=total, lines={str(k): v for k, v in lines.items()}, clips=clips, visits=visits, beats=beats,
                events=events, icons=icons, aligned=ALIGN is not None)

if __name__ == '__main__':
    TL = build()
    os.makedirs(f'{ROOT}/out', exist_ok=True)
    json.dump(TL, open(f'{ROOT}/out/timeline.json', 'w'), ensure_ascii=False, indent=0)
    print('total %.1f s (%d:%02d)  visits %d' % (TL['total'], TL['total'] // 60, TL['total'] % 60, len(TL['visits'])))
    for b in TL['beats']:
        vv = [v['iso'] for v in TL['visits'] if v['beat'] == TL['beats'].index(b)]
        print('%7.2f %7.2f %-9s %s %s' % (b['t0'], b['t1'], b['kind'], b['lines'], ' '.join(vv[:6]) + (' …' if len(vv) > 6 else '')))
