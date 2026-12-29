# The Empty Chair
category: OSINT
board: OSINT
points:
author:
file: the-empty-chair.pdf
flag: RAITCTF{e3a5_f4c5_d3c5_e2d6_h2h5_g5d7_d1c7_g7g7_c5c5_h3h5_f3c6}

## Description
The handout was `the-empty-chair.pdf`: a briefing about a 1924 chess tournament with eleven cropped player portraits, each carrying a printed result stamp.

## Solution
### Overview
The PDF points to the 1924 New York International Chess Masters Tournament. Each portrait carries a result stamp and the player's two bye rounds. Two stamps were swapped. We find the swap, chain the chosen games into one cycle, and read a pair of destination squares from each game.

### 1. Identify the tournament
The PDF mentions the Japanese Room, eleven players, two byes per player, and a former world champion taking first prize. That is the 1924 New York tournament at the Alamac Hotel, won by Emanuel Lasker, a double round-robin of 22 rounds. We matched the cropped portraits against the original group photo and its caption.

![The 1924 International Chess Masters Tournament group photo at the Alamac Hotel. | This is the source image the eleven portraits were cropped from.](../assets/The Empty Chair/01.png)

### 2. Find the swap and the cycle
We took the round-by-round results from OlimpBase; the absent player each round had the bye. For each portrait we looked at games in its two bye rounds and filtered them by its stamp. Because exactly two stamps had been swapped, we tried every swap and picked one game per portrait by backtracking, requiring each player once as White and once as Black, with the chosen games forming a single directed cycle through all eleven players that starts at the Lasker versus Lasker game. The only valid arrangement swaps cards 02 and 08, correcting Alekhine to White wins and Emanuel Lasker to a draw.

### 3. Read the moves
Following the cycle from Edward Lasker versus Emanuel Lasker, each portrait holder's unused bye round is the move number to read in that game. We took the destination squares of both moves at that number. There are two Laskers in the field, Edward and Emanuel, so we kept them apart by bye round.

| Game (White vs Black) | Round | Move no. | Moves |
|---|---|---:|---|
| Edward Lasker vs Emanuel Lasker | 19 | 6 | e3 Qa5 |
| Emanuel Lasker vs Alekhine | 18 | 3 | Bf4 c5 |
| Alekhine vs Tartakower | 22 | 9 | Bd3 c5 |
| Tartakower vs Maroczy | 4 | 12 | Be2 Nd6 |
| Maroczy vs Janowski | 11 | 17 | Nh2 Bh5 |
| Janowski vs Marshall | 8 | 13 | Ng5 Bd7 |
| Marshall vs Reti | 1 | 15 | Nd1 Qc7 |
| Reti vs Capablanca | 5 | 21 | Bxg7 Kxg7 |
| Capablanca vs Yates | 7 | 20 | Qc5 Qxc5 |
| Yates vs Bogoljubow | 10 | 16 | h3 Bh5 |
| Bogoljubow vs Edward Lasker | 14 | 2 | Nf3 Nc6 |

### Joining rule
Each game gives a four-character block: the destination square of White's move followed by the destination square of Black's move. The eleven blocks, in cycle order, joined by `_`, form the flag.

![Solver output listing each game, round, move number and destination-square block. | Running it reproduces the eleven blocks that form the flag.](../assets/The Empty Chair/02.png)

### Traps
- Only swapping cards 02 and 08 yields a single valid cycle; other swaps fail.
- Read destination squares only, and real repeats happen; both moves at move 21 of Reti vs Capablanca land on g7.
- The move number is the holder's other bye round, not the round the chosen game was played in.
