# Continuum (BypassCTF, 250) — progress as of 2026-12-27 ~14:45 IST

Target: http://20.207.193.56:8796  (edge = `continuum-edge`; API = Flask/Werkzeug)
**Real flag NOT yet found.** Decoy found: `BYPASS_CTF{0rch3str4t0r_d3c0y_n0t_th3_r34l_fl4g}`

## Chain achieved (all working, instance-independent)
1. **JWT `kid` SQL injection** → operator token.
   - Session cookie `ct_session` is HS256; key chosen by `kid`. `kid` is injected into a
     SQLite lookup unsanitized. Payload: `kid = zzz' UNION SELECT 'k' -- -`, sign with HMAC key `b"k"`.
   - Gives role=operator → unlocks `POST /api/probe {"url":...}` = **SSRF** (server-side GET, returns body).
   - (Instance restarts rotate the `default` signing key, so forging with a recovered key breaks;
     the SQLi-`kid` method always works.)
2. **SSRF → orchestrator** `http://orchestrator:9000/config` returns:
   - `sign_key_part=renderer-preview-seed`, `instance_seed=<rotates>`, decoy `legacy_flag`,
     `debug_asset=/assets/app.js.map`, note: "invite signing logic is in the debug asset.
     release channel is on the edge X-Release header."
3. **Debug sourcemap** `http://orchestrator:9000/assets/app.js.map` (via SSRF) gives invite algo:
   - `secret = sha256(f"{SIGN_KEY_PART}:{X_RELEASE}:{INSTANCE_SEED}")` (hex)
   - invite payload = `{email, role, scope, exp}` canonical JSON (sorted, no spaces)
   - token = `base64url(canon) + "." + hmac_sha256(canon, secret).hex()`
   - `X_RELEASE` = `X-Release` response header on edge = `continuum-2026.12-ga`
4. **Forge invite → backoffice admin**: `POST /api/invite/accept {"token":...}` with
   `{role:"admin", scope:"backoffice"}` → "session upgraded to backoffice admin"; server issues a
   real `ct_session` JWT (kid=default, role=admin, `adm_sig`). Only (admin,backoffice) is ever granted.
5. **SSRF loopback-filter bypass**: filter denies exact `127.0.0.1`/`localhost`/decimal(2130706433)/
   hex(0x7f000001). **Bypassed by** `127.1`, `127.0.1`, `0177.0.0.1`, `0x7f.0.0.1` (reach 127.0.0.1).

## Dead ends / confirmed negatives
- Admin role does NOT change `/api/probe` (loopback/file still blocked for admin). Probe is GET-only,
  http/https only, does NOT forward cookies/headers/method.
- Only internal hosts that resolve: `orchestrator` (9000 API, 3000 app) and `continuum` (3000 app).
  Edge (8796) + its proxy not reachable internally by name.
- Loopback (via 127.1) exposes ONLY ports 3000 (app) and 9000 (orchestrator) — full-ish reliable scan.
  Same content as network access; no backoffice service on loopback.
- No admin/backoffice route found on edge via common.txt (0 hits). raft.txt brute with admin cookie
  was KILLED before finishing — **re-run to completion** (`scratchpad/.../343618108490/scratchpad/raftadm.py`).
- Flask routes confirmed: /api/login, /api/register, /api/probe, /api/invite/accept only.
  Edge static: /, /dashboard, /static/app.js. orchestrator:9000: /config,/health,/assets/app.js.map.
- X-Release request header is ignored (edge always stamps GA).

## Best remaining leads (untested to completion)
1. Finish the **raft brute with the admin cookie** (hidden admin route returning 404 to non-admins).
2. **Blind SQLi DB exfil** via the `kid` boolean oracle (dumper at scratchpad `sqli.py`): dump
   `sqlite_master` to find a flag/backoffice table or extra signing_keys. Oracle: UNION returns 'k'
   (key I control) iff condition true → probe 200, else 403. NOTE: high concurrency makes the probe
   return "operator role required" (rate-limit/flakiness) → use LOW concurrency.
3. Loopback-source-gated route: brute 127.1:9000 and 127.1:3000 (remote_addr==127.0.0.1 may reveal
   routes that 404 via the hostname). Themed names tried, none hit; needs a full wordlist pass.

## Working scripts
Session scratchpad: `C:\Users\B3ast\AppData\Local\Temp\claude\s\343618108490\scratchpad\`
- `live.py` — client + `optok()` (SQLi-kid operator) + `probe()`
- `invite.py`/`boff.py` — forge invite, get admin cookie
- `sqli.py` — blind SQLi dumper (run `python sqli.py schema`)
- `raftadm.py` — raft route brute with admin cookie (re-run to finish)
