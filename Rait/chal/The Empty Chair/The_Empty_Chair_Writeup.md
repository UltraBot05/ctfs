# The Empty Chair — RAITCTF Writeup

**Category:** OSINT  
**Status:** Solved (flag accepted)

## 1. Identifying the tournament

The PDF mentioned the Japanese Room, eleven players, two byes per player, and a former world champion winning the first prize. These details led to the 1924 New York International Chess Tournament, held at the Alamac Hotel and won by Emanuel Lasker. It was a double round-robin event with 22 rounds.

I matched the cropped photographs against the [original group photo](https://upload.wikimedia.org/wikipedia/en/9/94/NewYoukChessTournament1924.jpg) and its [caption](https://en.chessbase.com/newsroom/post/new-york-1924-live-2).

| Card | Player | Printed stamp | Bye rounds |
|---|---|---|---|
| 01 | Dawid Janowski | Draw | 3, 18 |
| 02 | Alexander Alekhine | Draw | 5, 21 |
| 03 | Fred Yates | Black wins | 8, 13 |
| 04 | Richard Réti | White wins | 2, 14 |
| 05 | Edward Lasker | Draw | 9, 22 |
| 06 | Efim Bogoljubow | Black wins | 6, 19 |
| 07 | Frank Marshall | Draw | 4, 12 |
| 08 | Emanuel Lasker | White wins | 1, 15 |
| 09 | Géza Maróczy | Black wins | 10, 16 |
| 10 | José Raúl Capablanca | White wins | 11, 17 |
| 11 | Savielly Tartakower | White wins | 7, 20 |

**Screenshot 1:** Capture the round-by-round results at [OlimpBase](https://www.olimpbase.org/ind-varia/it-newyork1924.html), or the original photo and its caption.

## 2. Reconstructing the games

I copied the 22 rounds from [OlimpBase](https://www.olimpbase.org/ind-varia/it-newyork1924.html). The missing player in each round had the bye. For each portrait, I considered games played during either bye round and filtered them by its result stamp. Because exactly two different stamps had been swapped, I tried every possible swap and selected one game per portrait using backtracking.

Every player had to appear once as White and once as Black. The selected games also had to form one directed cycle containing all eleven players, starting at the Lasker-vs-Lasker game. The only valid arrangement swapped cards **02 and 08**, correcting Alekhine's stamp to White wins and Emanuel Lasker's to a draw.

## 3. Extracting the flag

I followed the cycle from Edward Lasker vs Emanuel Lasker. For each selected game, the portrait holder's unused bye round was the move number to read. I used the actual moves from the linked game scores, taking their destination squares only.

| Portrait holder | Game (White – Black) | Chosen round | Move no. | Actual moves | Block |
|---|---|---:|---:|---|---|
| Bogoljubow | [Edward Lasker – Emanuel Lasker](https://www.chessage.com/books/new-york-1924/ed-lasker-vs-lasker) | 19 | 6 | e3 Qa5 | `e3a5` |
| Janowski | [Lasker – Alekhine](https://www.chessage.com/books/new-york-1924/lasker-vs-alekhine) | 18 | 3 | Bf4 c5 | `f4c5` |
| Lasker | [Alekhine – Tartakower](https://www.chessage.com/books/new-york-1924/alekhine-vs-tartakower) | 22 | 9 | Bd3 c5 | `d3c5` |
| Marshall | [Tartakower – Maróczy](https://www.chessage.com/books/new-york-1924/tartakower-vs-maroczy) | 4 | 12 | Be2 Nd6 | `e2d6` |
| Capablanca | [Maróczy – Janowski](https://www.chessage.com/books/new-york-1924/maroczy-vs-janowski) | 11 | 17 | Nh2 Bh5 | `h2h5` |
| Yates | [Janowski – Marshall](https://www.chessage.com/books/new-york-1924/janowski-vs-marshall) | 8 | 13 | Ng5 Bd7 | `g5d7` |
| Lasker | [Marshall – Réti](https://www.chessage.com/books/new-york-1924/marshall-vs-reti) | 1 | 15 | Nd1 Qc7 | `d1c7` |
| Alekhine | [Réti – Capablanca](https://www.chessage.com/books/new-york-1924/reti-vs-capablanca) | 5 | 21 | Bxg7 Kxg7 | `g7g7` |
| Tartakower | [Capablanca – Yates](https://www.chessage.com/books/new-york-1924/capablanca-vs-yates) | 7 | 20 | Qc5 Qxc5 | `c5c5` |
| Maróczy | [Yates – Bogoljubow](https://www.chessage.com/books/new-york-1924/yates-vs-bogoljubow) | 10 | 16 | h3 Bh5 | `h3h5` |
| Réti | [Bogoljubow – Lasker](https://www.chessage.com/books/new-york-1924/bogoljubow-vs-ed-lasker) | 14 | 2 | Nf3 Nc6 | `f3c6` |

Repeated destinations are intentional; for instance, at move 21 in Réti vs Capablanca, both moves land on g7.

## 4. Reproducing the solution

Save the following as `empty_chair_solver.py` and execute `python3 empty_chair_solver.py` (or `python empty_chair_solver.py` on Windows). It needs only Python's standard library. Round data and the eleven move destinations are transcribed from the linked historical records, so it does not need network access.

```python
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
```

### Verification output

```text
Swapped cards: 02 and 08
Edward Lasker vs Emanuel Lasker | round 19 | move 6 | e3a5
Emanuel Lasker vs Alekhine | round 18 | move 3 | f4c5
Alekhine vs Tartakower | round 22 | move 9 | d3c5
Tartakower vs Maroczy | round 4 | move 12 | e2d6
Maroczy vs Janowski | round 11 | move 17 | h2h5
Janowski vs Marshall | round 8 | move 13 | g5d7
Marshall vs Reti | round 1 | move 15 | d1c7
Reti vs Capablanca | round 5 | move 21 | g7g7
Capablanca vs Yates | round 7 | move 20 | c5c5
Yates vs Bogoljubow | round 10 | move 16 | h3h5
Bogoljubow vs Edward Lasker | round 14 | move 2 | f3c6
RAITCTF{e3a5_f4c5_d3c5_e2d6_h2h5_g5d7_d1c7_g7g7_c5c5_h3h5_f3c6}
```

**Screenshot 2 (final):** Run the script and take a screenshot showing the terminal output, including the recovered flag. The flag was accepted on the challenge platform.

## Flag

```
RAITCTF{e3a5_f4c5_d3c5_e2d6_h2h5_g5d7_d1c7_g7g7_c5c5_h3h5_f3c6}
```

