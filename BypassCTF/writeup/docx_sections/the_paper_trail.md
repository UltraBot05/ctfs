# The Paper trail
category: Web
points: 250
author: devjr
file: none
flag: bypass{f5b39799929fb13f268d5c13}
full: writeup/Paper_Trail_Writeup.txt

## Description
Vantage Markets is a small paper-trading demo, sign up, buy and sell. Everything you can do in the UI, you can also do with a slightly different request.

Somewhere past the login wall is a settings page that isn't meant for people like you.

## Solution
The target server is offline now. The full script (`paper_trail.py`) is in the team repo; this is the method.

### Overview
The settings page fetches `/api/admin/flag`, which is gated server-side and returns 403 for a normal user. Reaching it needs an admin session, which we build from three bugs: mass assignment on registration, a blind SQL injection in an activation probe, and a hidden activation endpoint.

### 1. Mass assignment on register
`POST /api/register` honours a `role` field, so sending `{"role":"admin"}` creates an admin account. Admin accounts are created inactive, though, so login returns "account not active".

### 2. Blind SQL injection (the paper trail)
On an inactive account, the login page polls `POST /api/activation-probe` with a `probe` field that is concatenated into a query of the form `... WHERE username = '<u>' AND (<probe>)`. It is read-only and always returns ok, so it is a blind, time-based oracle:

```
probe = "1=1 AND (SELECT CASE WHEN (<cond>) THEN (SELECT SLEEP(3)) ELSE 1 END)"
```

The sleep only fires when the probe username matches a real row, so we probe our own account. With this oracle we read our account's 32-hex `activation_token` from the `users` table one nibble at a time, in parallel to beat the periodic DB reset.

### 3. Activate and read the flag
A hidden `POST /api/activate` with the recovered token flips `is_active` to 1. We log in (now active and admin), then request the admin flag endpoint:

```
POST /api/activate   {username, token}
POST /api/login      {username, password}
GET  /api/admin/flag
```

The flag comes from the server environment, not the database, which is why an admin session is needed rather than just SQL read access.

### Traps
- The flag format for this challenge is lowercase `bypass{...}`, not `BYPASS_CTF{...}`.
- Only the exact string `admin` is honoured by the role field; any other value is stored as a normal user.
- The backend restarts and re-seeds every so often, so the whole chain has to finish inside one window.
