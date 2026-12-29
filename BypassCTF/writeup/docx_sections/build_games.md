# Build Games
category: Web
points: 100
author: devjr
file: none
flag: BYPASS_CTF{1d0r_pl4y3r_l0ck3r_1d_sw4p}
full: writeup/build-games.md

## Description
Build Games is our brand-new browser arcade, sign in, climb the leaderboard, and play.

Demo account: priya / priya123

Flag format: BYPASS_CTF{...}

## Solution
The target server is offline now. This is the method we used.

### Overview
Build Games is a browser arcade. After signing in as the demo user `priya`, the page shows three embedded games, an honour-system score form and a leaderboard of 15 players. The bug is an insecure direct object reference on the player card pages. The games, score form and leaderboard are decoys.

### 1. Find the player cards
Each leaderboard row links to `/player/<id>`. Our own card at `/player/8` has a private vault section that reads "Private locker for priya, nothing shared here". The top player, `BuildGamesStaff`, is marked private.

### 2. Swap the id
`/player/<id>` renders the target's private vault with no check that the logged-in user owns that id. Logged in as player 8, we request the staff card:

```
GET http://<target>:8081/player/1
```

The staff player's private vault renders the flag as the "Staff arcade master code".

### Traps
- The score form, the games and the leaderboard lead nowhere. The only working path is changing the id in the player-card URL.
