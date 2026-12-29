# Containment Breach
category: Web
board: Web
points: 400
author:
file: none
flag: RAITCTF{C0N741NM3N7-BR34CH-PGFOxB63QGtrS196KCK2OwOmE0ZNQ1O57GUI9wglnS88xk}

## Description
A single machine at `16.112.223.94:5555` with an exposed web service. Status: ready. The goal is remote code execution, then a two-stage escalation to the warden vault.

## Solution
### Overview
The service is a Next.js app with a React Server Components endpoint that can be tricked into running JavaScript as the `occupant` user. That gives command execution. From there the flag comes in two stages: a global occupant flag read straight off disk, then a per-team final flag released by an override console after we rebuild its unlock sequence from four manifest fragments.

### 1. Find the POST handler
`GET /` is an ordinary page, but `POST /` returns `{"error":"Unauthorized"}` and `OPTIONS /` confirms `POST` is allowed. That unusual root POST handler is the React Server Components (RSC) action entry point.

### 2. Get code execution through the RSC action
The handler feeds a `_prefix` field into `eval`. We send a multipart form with fields `0`, `1`, `2`, where field `0` carries a crafted Flight reply envelope. The injected code runs a command, base64 encodes the output, then throws a `NEXT_REDIRECT` error whose `digest` the server parses and returns in `leaked_data`.

```javascript
var cp = process.mainModule.require('child_process');
var out = cp.execSync('id').toString();
var b64 = Buffer.from(out).toString('base64');
throw Object.assign(new Error('NEXT_REDIRECT'),
  {digest: 'NEXT_REDIRECT;push;/login?a=' + b64 + ';307;'});
```

A working request returns `303 See Other` with `leaked_data` holding the base64 command output. We wrapped this in `containment-breach-exploit.py`, which takes any shell command as its argument.

### 3. Read the occupant flag (stage 1)
Inside the container the process runs as `occupant` (uid 1001). `/app/final_flag.txt` is readable:

```bash
python3 containment-breach-exploit.py 'cat /app/final_flag.txt'
```

This returns `RAITCTF{L3_y0rff_1aPP20226C1}`. The challenge text calls this the stage 1 occupant record, a global flag shared by all teams, not the per-team final flag. We have to pass through it to reach stage 2.

![Stage 1: the exploit runs `cat /app/final_flag.txt` and the server leaks the occupant flag. | This is a real capture and proves code execution works. The occupant flag is global, so the solve continues.](../assets/Web - Containment Breach/01-stage1-occupant-flag.jpg)

### 4. Rebuild the override sequence
`/opt/breach/README` describes stage 2: run `/usr/local/bin/lockdown_override <OVERRIDE_SEQUENCE>` where the sequence is `<PREFIX>-<SECTOR>-<ZONE>-<ACTION>-<LOCKDOWN_ID>`. The four manifest fragments under `/opt/breach/manifest/` give the parts:

| Fragment | Field | Value |
|---|---|---|
| A | prefix | BREACH |
| B | sector, zone | 7, CORE |
| C | action | OVERRIDE |
| D | lockdown_id | base64 `OUYyQQ==` decodes to `9F2A` |

Combined and uppercased, joined by hyphens: `BREACH-7-CORE-OVERRIDE-9F2A`.

### 5. Unlock the warden vault (stage 2)
Running the override console as `occupant` accepts the sequence and prints the per-team final flag:

```bash
python3 containment-breach-exploit.py '/usr/local/bin/lockdown_override BREACH-7-CORE-OVERRIDE-9F2A'
```

![The decode of fragment D and the override command with its accepted output, rendered from the solver's run log. | The console returns the per-team final flag after the sequence is accepted.](../assets/Web - Containment Breach/02-final-override-from-log.png)

### Traps
- The decoded lockdown id is `9F2A`, not `8F2A`. A misread there makes the console reject the sequence.
- `RAITCTF{L3_y0rff_1aPP20226C1}` looks like the answer but is the shared occupant flag, not the per-team final flag.
