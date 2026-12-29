# Lumora Marketplace
category: Web
points: 200
author: devjr
file: none
flag: BYPASS_CTF{lum0r4_ea96c0afcb82334372}
full: writeup/Lumora Marketplace - reproducible.txt

## Description
Lumora Marketplace is our shiny new storefront for authentic Indian food, customers, verified sellers, store credit, the works. Security swears it's locked down.

You have a fresh customer account. The platform's internal ledger is staff only. Work your way up.

Flag format: BYPASS_CTF{...}. Everything you need is reachable from a normal browser session.

## Solution
The target server is offline now. The full solver (`lumora_solver.py`) is in the team repo and runs the whole chain with the standard library only. This is the method.

### Overview
We start as a customer and have to reach a staff-only internal ledger. The path is four bugs in a row: a refund race to raise cash, a mass-assignment to become a funded seller, a duplicate-key signature confusion to gain staff scope, and a client-side ledger proof that we can compute ourselves.

### 1. Refund race (TOCTOU)
Every fresh customer has one seeded 200 dollar order. `/api/refund` checks the order's `refunded` flag and credits the wallet in separate steps. Firing several refund POSTs for the same order id at once lets them all pass the check. Four refunds give 800 dollars, enough for the 750 dollar seller bond.

### 2. Seller mass assignment
`/api/seller/apply` takes the normal `store` and `profile` fields, but a top-level `meta` object is not on its deny-list. Sending `meta` with `role: seller`, `caps: ["seller","staff"]` and `approved: true` activates the funded account. The bond is deducted and the response returns a store id.

### 3. Duplicate-key manifest confusion
The seller dashboard exposes a signed manifest and its signature. The signature verifier canonicalises the first `store` and `updates` keys, while the application reads the last duplicate keys. We keep the signed first object and append duplicate keys that set `store` to 0 with an empty `updates` list:

```
{"store":<signed store>,"nonce":...,"updates":[...],"store":0,"updates":[]}
```

Submitted with the dashboard signature, this returns staff scope ("platform catalog operator, staff scope granted"). The empty last update list avoids changing any catalog prices.

### 4. Ledger proof
Opening `/internal` embeds `window.__LCHAL__` and `window.__CAPS__`. The public `/js/ledger.js` shows the proof formula:

```
proof = sha256( reverse(challenge) + "|" + ",".join(sorted(caps)) + "|lumora-ledger-v1" )
```

We send that lowercase hex digest in the `x-ledger-proof` header to `/api/internal/ledger`. The root secret row holds the flag.

### Traps
- The `.env.example` file serves a decoy flag, `BYPASS_CTF{just_a_decoy_env_keep_digging}`. Ignore it.
- The ledger proof is only a second gate. It is reachable only once the account already has staff scope from step 3, so the escalation chain has to come first.
