"""A3: copy A1 plans; commuters and outbound (kind) get subpopulation 'stale_auto' = car only, ReRoute (no mode change).
A1 plans mix chain-based and other modes inside one home-based tour (SubtourModeChoice then throws): such tours are
unified (car if any car leg, else walk if bike is mixed) and counted. usage: prep_a3_plans.py in.xml.gz out.xml.gz"""
import gzip, re, sys
n = 0; fixed = 0
LEG = re.compile(r'<leg mode="(\w+)"')


def unify(t):
    global fixed
    ls = t.split('\n'); tour = []; out = []
    def flush():
        global fixed
        ms = {LEG.search(ls[i]).group(1) for i in tour}
        if len(ms) > 1 and ({'car', 'bike'} & ms):
            to = 'car' if 'car' in ms else 'walk'
            for i in tour: ls[i] = LEG.sub('<leg mode="%s"' % to, ls[i])
            fixed += 1
        tour.clear()
    for i, l in enumerate(ls):
        if '<leg ' in l: tour.append(i)
        elif '<activity type="home"' in l and tour: flush()
    if tour: flush()
    return '\n'.join(ls)

with gzip.open(sys.argv[1], 'rt', encoding='utf8') as f, gzip.open(sys.argv[2], 'wt', encoding='utf8') as o:
    buf = None
    for l in f:
        if '<person ' in l: buf = []
        if buf is None: o.write(l); continue
        buf.append(l)
        if '</person>' in l:
            t = ''.join(buf); buf = None
            if 'name="subpopulation" class="java.lang.String">person<' in t and ('>commuter<' in t or '>outbound<' in t):
                t = t.replace('String">person<', 'String">stale_auto<', 1); n += 1
            o.write(unify(t))
print('stale_auto:', n, ' tours unified:', fixed)
