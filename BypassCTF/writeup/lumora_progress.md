# Lumora Marketplace — web (200) — IN PROGRESS

Target: http://20.207.193.56:8800  (Node/Express, MongoDB — 24-hex ObjectId uids)
Goal: reach staff-only **internal ledger** → flag. "Work your way up" from customer.

## ★★★ BREAKTHROUGH — ledger gate is a CLIENT-SIDE proof (/js/ledger.js)
The seller/bond/manifest chain is a RED HERRING. The /internal ledger page loads **/js/ledger.js**
which computes an `x-ledger-proof` header entirely in-browser, algorithm disclosed in the bundle:
```
LEDGER_SALT = "lumora-ledger-v1"
proof = sha256hex( reverse(challenge) + "|" + caps.slice().sort().join(",") + "|" + LEDGER_SALT )
challenge = window.__LCHAL__ || ""   ;  caps = window.__CAPS__ || []
GET /api/internal/ledger  with header  x-ledger-proof: <proof>
```
Pure-HTTP solve: get challenge+caps (injected into /internal page as window.__LCHAL__/__CAPS__,
or challenge issued by the API), compute proof, send header. caps likely client-asserted → claim staff caps.

### State of the proof attack
- /api/internal/ledger (customer cookie, NO proof) → 200 `{"ok":false,"error":"staff scope required"}`.
  NO challenge in body/headers, NO Set-Cookie. So no challenge handshake from the API.
- /internal page → 403 bare "Forbidden / Staff scope required" shell: does NOT load ledger.js, has NO
  __LCHAL__/__CAPS__. RBAC-bypass attempts on /internal (XFF/X-Original-URL/path-case/method) ALL 403/404.
- So __LCHAL__/__CAPS__ are injected ONLY into the real staff /internal page (unreachable).
- Static brute of proof FAILED so far: 44 combos (challenge∈{"",uid,lumora,ledger,staff,salt,...} ×
  caps∈{[],["staff"],["ledger:read"],...}) all "staff scope required". Broad caps-string brute running (b7gynsb4f):
  7 challenges × 46 cap-strings.
- RESOLVED: ledger is **ROLE-GATED** (needs staff session role), proof is a SECOND gate only reachable as staff.
  Evidence: ledger no-cookie→401 "not signed in"; customer-cookie→200 "staff scope required" (same as bulk,
  which is provably role-gated: non-json body still →"seller scope required", i.e. scope checked before body).
  ~730 proof brutes failed: challenge∈{"",uid,token,sig,payload,dates,email,salt,lumora,ledger,staff,...} ×
  caps∈{40+ strings}. challenge+caps are per-staff values injected ONLY into staff /internal page (403 for me,
  bare Forbidden shell, no ledger.js). NOT in any accessible page/sourcemap/config. So ledger.js is NOT the bypass.
  salt="lumora-ledger-v1". proof=sha256(reverse(challenge)+"|"+caps.sort().join(",")+"|"+salt).

## CRUX: need STAFF (or seller→staff) ROLE. All role-escalations tried & FAILED:
- Cookie forge: HMAC strong; uid server-assigned (mass-assign _id/uid ignored, no NoSQL-operator injection).
- Admin login /api/admin/login: bcrypt, ~1400 pw + type-juggling/NoSQLi all fail. (testing username timing enum)
- User signin /signin: bcrypt, NoSQLi/type-juggle all 401. No takeover of seeded @lumora.market accts.
- Signup mass-assign (JSON): caps/scope/role/isStaff/isSeller/type/roles/permissions ALL silently ignored.
- Apply mass-assign: fields go to inert application doc; 25+ scope fields + 16 auto-approve triggers → never activates.
- Refund mass-assign: ignored. No approve/activate endpoint (fuzzed ~20 paths, all 404). Only 5 APIs exist.
- Seller approval: no bot (24min), no cron (≤15min), no endpoint. apply always "not activated", /seller stays apply-form.
- NEXT IDEAS: admin username timing enum (bwxl6kvh2) → focused pw brute; long cron wait; broad /api fuzz;
  browser recon; re-examine seller→staff via bulk manifest once seller reachable.

## Session cookie
`lsid = base64url({"uid":"<24hex>"}) + "." + <43char base64url sig>` (HMAC-SHA256-sized).
Signup: POST /signup (email,password) → sets lsid. Role is server-side keyed by uid (cookie holds only uid).

## Routes / APIs found
- Pages: / /shop /product/N /cart(dead) /account /seller /signin /signup /admin /internal /contact
- /admin → 200, login form (user/pass) → **POST /api/admin/login** (admin/admin fails; NoSQLi JSON+form bracket all "invalid credentials")
- /internal → 403 "Staff scope required."  ← the target (ledger)
- /.env.example → FLAG=BYPASS_CTF{just_a_decoy_env_keep_digging}  (DECOY). robots: Disallow /admin, /.env.example
- No source/.env/.git/package.json leaks. No /js/admin.js.
- /js/account.js → refund; /js/seller.js → apply + bulk

## Account
- One pre-seeded order "Welcome Thali combo $200". Store credit $0. Verified-seller bond = $750.
- **POST /api/refund {orderId}** → credits caller wallet = order value ($200). Replay="already refunded".
  user-scoped (no IDOR; other users' orderId => "order not found"). amount not client-controlled.

## ✅ EXPLOIT 1 — refund race (TOCTOU)
Fresh acct, fire ~15 parallel POST /api/refund for its single order → "already refunded" check races →
wallet credited multiple times. Got **$800** (4×$200). Clears the $750 bond.

## Stage 2 blocker — seller activation
- **POST /api/seller/apply {store, profile:{description}, ...}**. Field DENYLIST (checked before bond):
  `role, wallet, staff, admin, isAdmin` → "field not allowed". Accepted (merge harmlessly): isStaff, roles,
  type, tier, verified, approved, status, isSeller, seller, credits, balance, bond... (none escalate).
- With bond<750: "insufficient store credit". With $800: **"application received; account is not yet an
  activated seller"**. Bond NOT deducted. No activation/approval endpoint found (only apply + bulk exist).
  Mass-assigning approved/activated/status/isSeller/active = still "not activated".
- **POST /api/seller/bulk {manifest:<STRING>, sig}** → "seller scope required" (need activated seller).
  Hint in seller.js: "manifest is sent as a raw STRING so the exact signed bytes are preserved." ← signature/
  parser-differential vuln is almost certainly the seller→staff escalation, but gated behind activation.

## ★ Seeded privileged accounts EXIST (new)
Signup POST /signup: random@lumora.market -> **302 (created)**, but these -> **409 (already exists)**:
admin@ staff@ seller@ ledger@ devjr@ owner@ finance@ support@ ops@ help@ info@ sales@ hello@ contact@ root@ (all @lumora.market).
=> real seeded accounts. Path likely = take over / log into a seller or staff one.
- Weak-password + targeted NoSQLi login sweep on these: RUNNING (task bslicrk4d).
- IF strong pw: try signup case/normalization takeover (register `Admin@lumora.market`, trailing dot/space,
  unicode) to collide with case-insensitive login; or password-reset/forgot flow (not yet probed).

## Account takeover attempts — DEAD
- Seeded-account login: no weak password (20 pw × 10 accts), no NoSQLi (JSON $ne/$gt/$regex + form bracket) — all 401.
- Email normalization: caps/space/dot/`ADMIN@`/trailing-dot ALL -> 409 (app normalizes to seeded acct, can't collide).
  `admin\x00@lumora.market` (null byte) -> creates a DISTINCT customer acct (uid random), NO privilege
  (ledger/bulk still scope-denied). urllib chokes on \x00 in request → use raw sockets. Dead end.
- No forgot/reset/OTP/magic-link flow in /signin or /signup HTML (plain email+password only).

## More DEAD (funded + raw-socket, VALID this time)
- **Funded mass-assign on apply**: wallet 2800, applied with each of 25 scope fields (isSeller/seller/scope/
  sellerScope/verified/approved/activated/status/roles/scopes/type/tier/.../applicationStatus) → all
  "application received", bulk STAYS "seller scope required". Extra fields go to the application doc (inert,
  no approval). NOTE: earlier unfunded apply tests were INVALID (bail at bond check before field assignment).
- **Bulk check order** (authenticated, raw socket): not-signed-in → bad-request(non-JSON) → seller-scope.
  Scope is a USER role gate checked after JSON-parse, before manifest/sig. Manifest content/sig NEVER reached
  as customer. /api/seller/{manifest,sign,token,pay,bond,activate,...} all 404 — only apply+bulk exist.
- **Cookie sig**: raw-socket tamper tests — empty sig / no sig / garbage / tampered payload / random uid all
  → logged out (302 /signin). Only exact payload.sig works. Enforced. Secret not in curated Node/Lumora list
  either (keyboard cat, secret, lumora*, j6fz%Q9S2YJC?x|u, etc.). sig=32B HMAC-SHA256 over raw_json `{"uid":..}`.
- uid 4945aa8c... decodes to 2008 as a timestamp ⇒ RANDOM hex, not ObjectId. Can't predict seeded uids.
- Refund response = `{"ok":true,"credited":200,"wallet":200}` — NO signed receipt/token to reuse.
- shop?q= reflected but HTML-escaped (no XSS/SSTI); q[$ne] not injectable. No /api/account|me|orders (404).

## FINAL dead-ends (all confirmed)
- Signup mass-assign (role/scope/staff, form+JSON+nested): no escalation.
- Manifest-secret brute: 936 signed scope-claim manifests × candidate secrets × 3 encodings → bulk unchanged
  ("seller scope required"). ⇒ scope is a USER role gate, NOT a manifest-sig check. Manifest = product data.
- **apply auto-approve**: seller.js expects `{ok:true, storeId}` ("Approved! Store #X") but server NEVER
  returns it. 20× single-packet (last-byte-sync) concurrent applies on a funded acct → all "not activated",
  bulk locked, wallet unchanged. apply is terminal/pending; ok:true needs admin approval that never fires.
- No purchase/checkout endpoint (buy buttons are dead). /.env.example = only decoy flag + APP_ENV + SESSION_TTL.
- No WebSocket/socket.io/notifications endpoints. admin login JSON-parsed but bcrypt (not NoSQLi), strong pw.

## BLOCKER (summary): customer→staff requires SELLER ACTIVATION or STAFF, both gated on an ADMIN APPROVAL
that is unreachable black-box (strong admin pw, no bot/cron/approval-endpoint, no self-service field/race).
Need: challenge SOURCE to find the exact auto-approve condition, OR a Burp single-packet attack, OR a missed endpoint.
## Last endpoint brute: task b83b7q0hl.

## TODO next surfaces (unexplored)
- **/shop?q=** search param (GET form name="q") — NoSQLi / SSTI / reflection candidate.
- **/contact** form — stored content a staff member may view (XSS) or injection.
- **Manifest-issuing endpoint** fuzz RUNNING (task b5u4hkgil): /api/seller/{manifest,sign,token,template,
  pay,bond,activate,...}. seller.js: user TYPES manifest+sig (no client signing) ⇒ a legit seller must GET a
  signed manifest from somewhere. Find that endpoint → tamper (parser differential) without cracking secret.

## Timing theories — DEAD
- XSS review-bot: 2 polls (6min + 18min = 24min) ZERO callbacks to webhook.site. No bot, or egress blocked.
- Server-side auto-approver cron: 15min watch, bulk never unlocked. No cron.
- Admin login: ~1400 combos (JSON + form-encoded, generic + menu/CTF-themed) all "invalid credentials".
- Cookie HMAC: full rockyou (14.3M) exhausted, no crack. Strong secret. Forging dead (uids random anyway).
- Source leak via path traversal (/js/../server.js etc.): all 404.
- Order-detail IDOR (/api/order/<id>, /api/orders, /api/transactions): all 404. No seller token in apply headers.

## Exhaustively RULED OUT (all tested, all fail)
- Mass-assignment: body / nested `profile` / query-string, on signup, apply, refund — all inert or denied.
- Denylist bypass on apply: case (`Role`), unicode (`\u006c`), trailing space, dup-key, `__proto__`,
  `constructor.prototype` — pass the denylist but never escalate (apply persists nothing to the user).
- NoSQLi on /signin and /api/admin/login (JSON `$ne/$gt/$regex` + form bracket) — invalid credentials.
- Refund IDOR (other users' orderIds) — "order not found" (user-scoped). Refund amount server-computed.
- Cookie forge: HMAC-SHA256 (32B), tampering uid/adding role → logged out (sig verified). Secret NOT in
  112k list (JWT-secrets 104k + top-10k) → strong secret, not crackable. uids are RANDOM 24-hex (not
  timestamped ObjectIds) → can't guess a staff uid. Sig is not keyless.
- Admin brute: 696 user×pass combos, 0 hits.
- Endpoint discovery (threaded wordlist + manual): surface COMPLETE — no activation/approval endpoint exists.
  Only mutating APIs: /api/refund, /api/seller/apply (terminal), /api/seller/bulk (scope-gated).
- Apply NEVER activates: clean, double, raced (30 parallel), bond-payment fields — always "not activated",
  bond never deducted. No in-app seller-activation trigger found.
- Bulk scope check is FIRST (even `not-json` manifest → "seller scope required"; cookie-as-manifest same).
  So bulk is a hard user-scope gate, not a manifest-content check.
- Ledger access-control bypass: `/api/internal/ledger` vs XFF 127.0.0.1 / X-Staff / X-Internal / host /
  case / trailing-slash / method(HEAD/PUT/OPTIONS) — all still "staff scope required".
- No source attachment in challenge folder. No HTML comments / headers / source maps / extra JS leak creds.

## LEADING HYPOTHESIS (testing) — blind stored XSS via seller-application review
Clue: "Tell us about your store — **our team reviews every application**." → a staff/admin reviewer (bot)
views pending applications. If `profile.description` (or `store`) is rendered unsanitized in the staff
review panel, injected JS runs with STAFF scope → fetch `/api/internal/ledger` and exfil the flag.
Fits ALL clues: refund race funds the $750 bond → application is "received"(stored) → staff bot views it →
XSS reads the staff-only ledger. (This is why Burp Collaborator matters.)
- Catcher used: https://webhook.site/237421ad-fd0f-4448-85e2-55b6b00d478e  (confirmed working via self-test)
- Submitted 4 payloads (img onerror exfil, script, svg onload, store-name) on one funded account.
- As of ~2min: NO bot callback. Longer 6-min background poll running (task bvrecmt3v).
  If no bot fires: bot may be slow / egress-blocked / applications not actually persisted — OR XSS is wrong
  and activation needs a trick still unseen. devjr pattern (Internal_Ops_Panel sibling): servers that TRUST
  role claims inside a signed token — reinforces a signing/claim-trust bug, but Lumora's secret isn't weak.
- devjr flag format for THIS challenge: BYPASS_CTF{...} (sibling AnsibleForms used BYPASS{hex}).
