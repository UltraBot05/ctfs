# Dead air II
category: Miscellaneous
points: 250
author: jasuskixd
file: none
flag: BYPASS_CTF{l00k_f0r_th3_l1ght_2681223f8e107bd48991f56509b8737dd3a61ca27262cf5e}
full: writeup/dead_air_2.txt

## Description
Twenty years after the Cordyceps outbreak, a long-abandoned FEDRA evacuation terminal mysteriously comes back online.

Every dusk, the voice of a dead officer echoes through the quarantine zone, drawing the infected closer to twelve survivors awaiting a Firefly rescue.

The last Firefly operator left behind a fractured system, conflicting testimonies and one final transmission.

Silence the broadcast before nightfall. And when you're lost in the darkness, look for the light.

Dead Air II https://16.178.198.97:8444/enter

## Solution
### Overview
The link opened a browser terminal with eight apps (circuits), each a logic puzzle. The apps cross-reference each other: Radio explains the Power switches, Memory names the replayed callers in Dispatch, and six work orders describe the final Shut down input. Each terminal had its own data and the flag carries an instance hash, so the values below are for our terminal (8EBE007931). We chose the WEST stairwell, which changes several rules. We solved it live, and every value below is specific to our terminal.

| Circuit | Our input |
|---|---|
| Power | 254426526662463 |
| Dispatch | ECHDBAGF |
| Floor plan | WSSNSSEEWSSNE |
| Radio | 541236142633125 |
| Console | DDIIIGDEHHIGDEHHGGCEEAAFCCAAFFCBBBBF |
| Memory | KQNHEJDLMAPBFCG |
| Isolation | EFGNR |
| Shut down | ICBDIDIGIFBHBDI |

### 1. Power
Six switches update five lamps mod 7, using the previous state and wrapping at the ends. Radio lists six possible jobs. We tried all 720 job assignments to switches A to F and kept the one that passed both worked examples (A: `6-x`, B: next lamp, C: `x + 2*next`, D: `x*x+1`, E: `x + previous`, F: `6-x` on even sockets). Applying the three given switch strings and joining the outputs, leading zeros kept, gave the input.

### 2. Dispatch
Arrivals 2, 5 and 8 are replays, and a replayed speaker's statement is inverted. For each of the 40320 orders of A to H we checked all 16 statements (same parity, distance at most two, distance exactly one, earlier). Only `ECHDBAGF` fits, which makes C, B and F the replays.

### 3. Floor plan
Two runners move on one grid. Mira follows the current command, Dev follows the previous command after reflection and dial rotation, so Dev's direction is `(dial - previous) mod 4` with N, E, S, W as 0 to 3. A BFS over (positions, dial, bars, last command) handled blocked moves, `+` squares toggling the bars and `*` squares turning the dial. Collisions and swaps are discarded. 13 commands reached the goal. Committing WEST here fixed the direction rules for later apps.

### 4. Radio and Console
Radio: walk the callers backwards from E (`EFGABDHC`), reverse the tapes of replayed callers, and for pulse i read tape index `(Power[i] + i) mod 7`. Console: nine plates, each reflected about its anchor and rotated, packed into a 6x6 rack by backtracking. The rack read row by row is the input.

### 5. Memory and Isolation
Memory: fix K at socket 1 of a 15-socket ring. WEST sends clues counterclockwise, so `pos[Y] = (pos[X] - n) mod 15`, with endpoints swapped for replayed speakers. Isolation: find five HOT lines among A to Y. For WEST the meter equals `(HOT count + Pad I - Pad II) mod 36`, so each group's count is `(meter - Pad I + Pad II) mod 36`. A brute force over all 53130 five-letter sets returns only `EFGNR`.

### 6. Shut down
The last app had live action rounds (follow the marked light, hold input during a wave), which we played by hand, then asked for 15 rack letters built from the six work orders. In the loop below, `callers` is the Dispatch answer, `replays` is `CBF`, `radio` is the Radio answer, `ring` is Memory, `hot` is Isolation, `rack` is Console and `lines` is A to Y. It reproduces our input:

```
socket, direction, text = 15, -1, ""
for b in range(15):
    if callers[b % 8] in replays: direction = -direction
    hop = int(radio[b]) + 1
    socket = (socket - 1 + direction * hop) % 15 + 1
    line = lines[(int(ring[socket - 1], 36) + b) % 25]
    step = hop if line in hot else -hop
    text += rack[(socket - 1 + step) % 36]
```

Committing `ICBDIDIGIFBHBDI` showed OFF AIR at 18:43 and the flag.

### Traps
- Radio walks the callers backwards, but Shut down cycles Dispatch in its original order. Only the bead movement starts backwards.
- In Isolation, row 22 has a transcription trap. Reading one letter of group ABFGNP as M instead of N leaves the row inconsistent. With N, the group needs exactly three HOT lines (F, G and N).
- The stairwell choice changes the rules. The formulas here are for WEST.
