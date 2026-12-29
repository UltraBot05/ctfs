# Internal Ops Panel
category: Web
points: 250
author: devjr
file: none
flag: BYPASS{a467b86e5e3d1704f2da33c8cf45f2ef}
full: writeup/Internal_Ops_Panel.txt

## Description
A small internal tool some ops teams use to trigger automated jobs from a web form, instead of SSHing in by hand.

Find out what it trusts that it really shouldn't.

## Solution
The target was a per-team instance and is offline now. The flag was seeded per deployment, so the value above is from our instance. The full script (`Internal_Ops_Panel`) is in the team repo and re-pulls the flag from a live instance.

### Overview
The app is AnsibleForms 6.2.0. Two bugs chain into remote code execution as root: an authentication bypass from a hard-coded JWT fallback secret, and a command injection in the repository clone job. The flag lives at /root/flag.txt.

### 1. Confirm the version
The version endpoint is unauthenticated:

```
curl -s http://<host>:<port>/api/v2/version   # {"version":"6.2.0",...}
```

### 2. Forge an admin token (CVE-2026-73969)
The server signs and verifies JWTs with `$ACCESS_TOKEN_SECRET`, but when that variable is unset it falls back to a hard-coded value baked into the source, `j6fz%Q9S2YJC?x|u`. The verifier only checks that the payload has a truthy `access` field and trusts the roles claimed inside the token. We sign an HS256 token with that secret and a payload claiming `roles: ["public","admin"]`.

### 3. Inject a command (CVE-2026-73968)
As admin we create a repository. The clone job builds its shell command by concatenating the user-controlled `branch` field without sanitising it:

```
git clone -b <branch> --verbose <uri> <name>
```

Setting the branch to `main;cat /root/flag.txt #` breaks out of the clone and runs our command as root. The job's captured output comes back in the repository record's `output` field.

### 4. Read the flag
Create the repo with the injected branch, trigger the clone, then read the repository list back. The `output` field holds the flag.

```
POST /api/v2/repository            # create, branch = main;cat /root/flag.txt #
POST /api/v2/repository/pwn/clone/ # run the clone, injection fires
GET  /api/v2/repository            # output field holds the flag
```

### Traps
- The role claim is trusted straight from the token. The verifier never reloads the user from the database, so a self-signed admin claim is enough.
