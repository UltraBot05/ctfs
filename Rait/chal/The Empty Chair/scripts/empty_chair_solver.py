from itertools import combinations

names = dict(zip("JAYREBMHCTK", [
    "Janowski", "Alekhine", "Yates", "Reti", "Edward Lasker",
    "Bogoljubow", "Marshall", "Emanuel Lasker", "Maroczy",
    "Capablanca", "Tartakower"
]))
cards = "JAYREBMHCTK"
stamps = "DDBWDBDWBWW"

# Round-by-round results, one line per round.
# Each token is White, Black, result (D=draw, W=white win, B=black win).
raw = """JTD YAB MRD ECD KBW
HTD CAB MKD EBD YJD
AHB BMW TED RCD KYW
JHB TAD BRW KCD YEW
HKD RTW MYD CBB EJB
HED TKW AJW CMW RYW
CHB TYW AMD REW BJB
BHB TCD ARW JMB KED
MHD BTB KAD JRB YCB
HRW MTD EAD YBB JKD
HYD ABD EMB CJW RKW
HJW ATD RBW CKD EYB
HBW CTB RAW MJW EKW
THW ACD KMW BEW JYB
TJW AYW RMB CEW BKW
RHB TMD AED BYW KJW
YHB BAD MED KRB JCW
HAD ETB MBW CRD YKW
EHB KTB JAB MCD YRW
HCW YTD ERW MAD JBB
KHB TRW YMB BCB JED
HMW TBW RJW CYW AKD"""
rounds = [line.split() for line in raw.splitlines()]
byes = {p: [] for p in cards}
for r, games in enumerate(rounds, 1):
    playing = {p for g in games for p in g[:2]}
    bye, = set(cards) - playing
    byes[bye].append(r)

solutions = []
for i, j in combinations(range(11), 2):
    if stamps[i] == stamps[j]:
        continue
    target = list(stamps)
    target[i], target[j] = target[j], target[i]
    choices = {}
    for p, result in zip(cards, target):
        choices[p] = [
            (p, r, g[0], g[1], g[2], next(n for n in byes[p] if n != r))
            for r in byes[p] for g in rounds[r - 1] if g[2] == result
        ]
    order = sorted(cards, key=lambda p: len(choices[p]))

    def search(k, picked, whites, blacks):
        if k == 11:
            edges = {g[2]: g for g in picked}
            start = next((g for g in picked if {g[2], g[3]} == {"E", "H"}), None)
            if start is None:
                return
            cycle = [start]
            while len(cycle) < 11:
                nxt = edges[cycle[-1][3]]
                if nxt in cycle:
                    return
                cycle.append(nxt)
            if cycle[-1][3] == start[2]:
                solutions.append((i + 1, j + 1, cycle))
            return
        for g in choices[order[k]]:
            _, _, w, b, _, _ = g
            if w not in whites and b not in blacks:
                search(k + 1, picked + [g], whites | {w}, blacks | {b})

    search(0, [], set(), set())

assert len(solutions) == 1, len(solutions)
i, j, cycle = solutions[0]
print(f"Swapped cards: {i:02d} and {j:02d}")

# Destination squares transcribed from the historical game scores,
# indexed by (chosen round, White, Black, move number).
score_squares = {
    (19, "E", "H", 6): "e3a5",
    (18, "H", "A", 3): "f4c5",
    (22, "A", "K", 9): "d3c5",
    (4, "K", "C", 12): "e2d6",
    (11, "C", "J", 17): "h2h5",
    (8, "J", "M", 13): "g5d7",
    (1, "M", "R", 15): "d1c7",
    (5, "R", "T", 21): "g7g7",
    (7, "T", "Y", 20): "c5c5",
    (10, "Y", "B", 16): "h3h5",
    (14, "B", "E", 2): "f3c6",
}
blocks = []
for holder, r, w, b, result, other in cycle:
    block = score_squares[r, w, b, other]
    print(f"{names[w]} vs {names[b]} | round {r} | move {other} | {block}")
    blocks.append(block)

print("RAITCTF{" + "_".join(blocks) + "}")

