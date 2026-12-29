# Triple Threat
category: Miscellaneous
points: 100
author: devjr
file: none
flag: BYPASS_CTF{thr33_g4m3s_0n3_cr0wn_15df}
full: writeup/triple_threat.txt

## Description
Triple Threat — three arcade machines, one crown. Clear all three games in order (Buggy Racing → Ravi Follows → Rhythm Master) and the full flag assembles itself on the final win.

Every machine must be genuinely beaten — no shortcuts, nothing to inspect but your own skill. Your run is yours alone; progress never leaks between teams.

Flag format: BYPASS_CTF{...}

https://games.isdf.tech

## Solution
### Overview
The site holds three browser games behind one gauntlet page. Each cleared stage secures a fragment, and once all three show "CLEARED" the page shows the flag with a "COPY FLAG" button. Stage 1 could not be finished by playing because the car stalls in a tunnel, but its gate events are reported by the client and trusted by the server. Stages 2 and 3 were played normally. The site is now offline, so these steps can only be followed, not rerun. In our run the stages did not have to be cleared in order.

### 1. Buggy Racing
The goal is to cross START, CHECKPOINT and FINISH before the clock runs out. In a fair run the car drops to 0 mph and stops responding at a tunnel while the timer keeps going. DevTools showed that gate detection happens in the browser, and the server records whatever event it is sent:

- `POST /api/racing/start` with `{"restart": true}` returns a `sessionId` and a `revision`.
- `POST /api/racing/input` with `sessionId`, `revision`, a random `batchId` and `event` set to `start`, `checkpoint` or `finish`.

We opened the stage so a session existed, then ran this in the game frame's console:

```
let { sessionId, revision } = await post('start', { restart: true });
for (const [event, delay] of [['start', 2], ['checkpoint', 25], ['finish', 25]]) {
  await wait(delay);
  const data = await post('input', { sessionId, revision,
                                     batchId: crypto.randomUUID(), event });
  revision = data.revision ?? revision;
}
```

`post` is a small `fetch` wrapper sending JSON to `/api/racing/<path>`. The delays guard against a minimum lap time. After all three calls returned 200, a hard reload showed Stage 01 as "CLEARED".

### 2. Ravi Follows
The level has a ghost version of Ravi Kishan that chases the player, and getting caught resets progress. We avoided it, found the real Ravi Kishan NPC, and asked "What do you think about the NEET paper leak?". The check is on the topic, not the exact wording. The dialogue resolved and the stage cleared.

### 3. Rhythm Master
A four-lane rhythm game on the D, F, J and K keys, played over "Never Gonna Give You Up". Missed notes only play a sting sound and do not end the run, so playing the track to the end, not perfectly, cleared the stage.

### Traps
- The description says there are no shortcuts, but Buggy Racing cannot be finished honestly because of the tunnel stall. Sending the client-trusted gate events is how we cleared it.
- If the game loads in an iframe, the console has to be switched to that frame, or the `fetch` calls go to the wrong origin.
