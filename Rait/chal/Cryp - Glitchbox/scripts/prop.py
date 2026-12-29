import json, itertools
exec(open('hints.py').read().split("hints = []")[0])
H = json.load(open('hints.json'))['hints']
# domains for each of 4 polys
dom = {p: [set(range(-3, 4)) for _ in range(256)] for p in ('s0','s1','e0','e1')}
cons = []
for r, name, L, pos, b in H:
    row = rows[L-1][pos]
    sup = [i for i in range(256) if row[i]]
    cons.append((name, sup, [row[i] for i in sup], b, L, r))
changed = True
while changed:
    changed = False
    for name, sup, co, b, L, r in cons:
        if len(sup) > 4: continue
        D = dom[name]
        sols = [x for x in itertools.product(*[sorted(D[i]) for i in sup]) if sum(c*v for c, v in zip(co, x)) % Q == b]
        if not sols: print("CONTRADICTION run", r, name, L); continue
        for k, i in enumerate(sup):
            nd = {x[k] for x in sols}
            if nd != D[i]: D[i] = nd; changed = True
for p in dom:
    print(p, "fixed", sum(len(d) == 1 for d in dom[p]), "partial", sum(1 < len(d) < 7 for d in dom[p]))
json.dump({p: [sorted(d) for d in dom[p]] for p in dom}, open('dom.json', 'w'))
