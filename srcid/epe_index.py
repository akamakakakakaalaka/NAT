"""Every Path Ever as a flat, dated table: one row per preset/sample with its product's release date."""
import json, re, pickle
from src_credit import reldate
def build():
    d = json.load(open('epe.json')); out = []
    for sh, rows in d.items():
        if sh in ('InfoMaster List', 'TemplateGuide', 'temporary'): continue
        prod = None; date = '?'
        for r in rows:
            r = [str(c) for c in r]
            if len(r) >= 3 and '(Released' in r[2]: prod = r[0].strip(); date = reldate(r[2]); continue
            if len(r) >= 4 and r[1].strip() and r[3].strip() and r[0] not in ('Company/Manufacturer',):
                out.append(dict(tab=sh, company=r[0].strip(), product=r[1].strip(), path=r[2].strip(), program=r[3].strip(),
                                notes=r[4].strip() if len(r) > 4 else '', date=date, header=prod))
    return out
if __name__ == '__main__':
    E = build(); pickle.dump(E, open('deep/epe_rows.pkl', 'wb'))
    import collections
    P = collections.Counter((e['company'], e['product'], e['date']) for e in E)
    print(len(E), 'rows', len(P), 'products'); print(sum(1 for (c, p, d) in P if d == '?'), 'products without a date')
    for k in list(P)[:5]: print(k)
