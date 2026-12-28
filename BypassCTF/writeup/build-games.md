# Build Games — 100 (web, IDOR)

Flag: `BYPASS_CTF{1d0r_pl4y3r_l0ck3r_1d_sw4p}`

Target: http://20.207.193.56:8081 · Demo account: `priya` / `priya123`

## Recon

Browser arcade. After login as `priya`, the arcade page shows three embedded
games, an honour-system "Log a score" form, and a live leaderboard of 15
players. Top of the board is `BuildGamesStaff` — marked **private**, favourite
`—`, best `999,999`.

Each player row links to a card at `/player/<id>`. My own card
(`/player/8`) has a **🔒 Private vault** section reading
"Private locker for priya — nothing shared here."

## Vulnerability

IDOR. `/player/<id>` renders the target's private vault with no check that the
logged-in user owns that id. The score form, games, and leaderboard are decoys.

## Exploit

Logged in as player #8, change the URL id to #1 (BuildGamesStaff):

    GET http://20.207.193.56:8081/player/1

The private vault renders:

    Staff arcade master code: BYPASS_CTF{1d0r_pl4y3r_l0ck3r_1d_sw4p}

## Fix

Gate the vault on session identity: only serve `/player/<id>`'s private
section when `id == session.user_id` (or the viewer is staff).
