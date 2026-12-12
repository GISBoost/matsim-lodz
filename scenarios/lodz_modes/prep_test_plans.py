"""A0 spike: copy a plans file and turn some 'sometimes' residents into carAvail=never test agents.
group a (every 3rd 'sometimes'): never, plan unchanged (car legs) -> shows whether mode choice alone removes car
group b (every 3rd + 1): never, all legs walk (what A1 plans should look like)
group x (optional EXTRA > 0): copies of random 'person' agents without vehicle, carAvail=never, walk legs:
  emulates the non-driver residents of A1 (about 123k agents at 10% instead of 81k)
usage: prep_test_plans.py in.xml.gz out.xml.gz [EXTRA]"""
import gzip, random, re, sys

VEH = re.compile(r'<attribute name="vehicles"[^\n]*\n')
PERSON = 'name="subpopulation" class="java.lang.String">person<'


def tag(txt, g):
    return txt.replace('</attributes>', '<attribute name="tg" class="java.lang.String">%s</attribute>\n    </attributes>' % g, 1)


def main(src, dst, extra=0):
    rnd = random.Random(1); pool = []
    k = na = nb = nx = 0
    with gzip.open(src, 'rt', encoding='utf8') as f, gzip.open(dst, 'wt', encoding='utf8') as o:
        buf = None; tail = ''
        for l in f:
            if '<person ' in l:
                buf = []
            if buf is None:
                if '</population>' in l:
                    tail = l
                else:
                    o.write(l)
                continue
            buf.append(l)
            if '</person>' in l:
                txt = ''.join(buf); buf = None
                if extra and PERSON in txt:
                    pool.append(txt)
                if '>sometimes<' in txt and PERSON in txt:
                    g = k % 3; k += 1
                    if g in (0, 1):
                        txt = tag(txt.replace('>sometimes<', '>never<'), 'ab'[g])
                        if g == 1:
                            txt = txt.replace('<leg mode="car"/>', '<leg mode="walk"/>'); nb += 1
                        else:
                            na += 1
                o.write(txt)
        for n in range(extra):  # sampled with replacement: 42k copies needed from about 30k residents
            txt = VEH.sub('', rnd.choice(pool)).replace('>sometimes<', '>never<').replace('>always<', '>never<')
            txt = txt.replace('<person id="', '<person id="x%d_' % n, 1).replace('<leg mode="car"/>', '<leg mode="walk"/>')
            o.write(tag(txt, 'x')); nx += 1
        o.write(tail)
    print('never+car legs (a):', na, ' never+walk legs (b):', nb, ' extra non-drivers (x):', nx)


main(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 0)
