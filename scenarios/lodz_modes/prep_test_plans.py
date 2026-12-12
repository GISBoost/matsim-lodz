"""A0 spike: copy a plans file and turn some 'sometimes' residents into carAvail=never test agents.
group a (every 3rd 'sometimes'): never, plan unchanged (car legs) -> shows whether mode choice alone removes car
group b (every 3rd + 1): never, all legs walk (what A1 plans should look like)
usage: prep_test_plans.py in.xml.gz out.xml.gz"""
import gzip, re, sys

def main(src, dst):
    k = 0; na = nb = 0
    with gzip.open(src, 'rt', encoding='utf8') as f, gzip.open(dst, 'wt', encoding='utf8') as o:
        buf = None
        for l in f:
            if '<person ' in l:
                buf = []
            if buf is None:
                o.write(l); continue
            buf.append(l)
            if '</person>' in l:
                txt = ''.join(buf); buf = None
                if '>sometimes<' in txt and 'name="subpopulation" class="java.lang.String">person<' in txt:
                    g = k % 3; k += 1
                    if g in (0, 1):
                        txt = txt.replace('>sometimes<', '>never<')
                        txt = txt.replace('</attributes>', '<attribute name="tg" class="java.lang.String">%s</attribute>\n    </attributes>' % 'ab'[g], 1)
                        if g == 1:
                            txt = txt.replace('<leg mode="car"/>', '<leg mode="walk"/>')
                            nb += 1
                        else:
                            na += 1
                o.write(txt)
    print('never+car legs (a):', na, ' never+walk legs (b):', nb)

main(*sys.argv[1:3])
