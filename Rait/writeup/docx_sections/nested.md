# nested
category: Web
board: Web
points: 200
author:
file: none
flag: RAITCTF{nested-9EHwaxuD5t50ubQCUF3SqiBvOoav1n9bg5lwRZ7ClFGb4CGGXM}

## Description
A web challenge given as a bare IP with an Apache service on port 6508, no archive and no description. The name Nested describes every layer: nested virtual hosts, nested directories, and a filter defeated with a nested payload.

## Solution
### Overview
Port 6508 is an Apache reverse proxy that returns a padded "Not available" 404 for the raw IP, which hints the real content lives on name-based virtual hosts. We fuzz the Host header to find a `space` vhost, walk its directories to a template viewer, and use that viewer to leak the source of an admin control page. The source shows a blacklist built on non-recursive `str_replace` run over four passes. We craft a payload nested four levels deep so each pass rebuilds the forbidden endpoint name instead of stripping it, which grants admin in the session and redirects us, with the cookie carried, to the flag.

### 1. Find the hidden vhosts
The default host answers every request with a dark 404 padded by a random `ref:HEX` and a random comment, so response length cannot fingerprint anything. Fuzzing the Host header with single-label names reveals three vhosts: `space`, `esales`, and `workshops`. Only `space` has depth. This is why the challenge could not be opened from a browser address bar, which cannot send `Host: space` to an IP.

```bash
curl -s -H 'Host: space' http://65.2.178.199:6508/
```

### 2. Reach the template viewer
Content discovery under `space` finds `/skel` (a template catalogue) and nested under it `/skel/account`, an account portal that loads a file named by `?template=`. Loading `index.php` leaks two hints pointing at a separate admin control PHP file. Path traversal, `php://filter`, and encoded variants are all blocked; the loader only reads plain filenames in its own directory, which is still enough to read the hinted file.

### 3. Leak the filter source
Requesting the admin control page through the loader discloses its source.

![The template viewer leaking admin_control.php source and its nested filter functions. | Reveals the endpoint name and the non-recursive str_replace blacklist guarding it.](../assets/Web - nested/01-breakthrough-source-leak.png)

The real endpoint is `admin_control_panel_root_access_granted.php`, which is just the five blacklisted tokens overlapped. `processTemplate` runs four identical passes that each strip those tokens, so the name can never be sent through directly.

### 4. Build the nested bypass
`str_replace` is non-recursive: when it deletes a match, the characters that close the gap are not re-scanned. So a token can be reconstructed at the junction.

```php
str_replace('access_granted', '', 'access_access_grantedgranted')
// -> 'access_' + 'granted' = 'access_granted'  survives
```

Because the filter runs four passes, we take a one-pass pre-image four times, wrapping every token in that junction-reforming bomb at each level. The result is a 191-character string `X` where `processTemplate(X)` equals the real endpoint name.

### 5. Carry the granted session to the flag
Sending `X` to the loader returns a 302 that sets a `PHPSESSID` cookie and redirects to the blocked endpoint. The loader rebuilds the name, grants admin in the session, and only the session cookie unlocks the target. Following the redirect without the cookie returns 403 again. With a cookie jar and redirect follow, the endpoint renders the flag.

![The Access Granted admin panel rendering the flag after the nested bypass. | Shows the four-pass pre-image reconstructed the name and the carried cookie released the flag.](../assets/Web - nested/02-flag-access-granted.png)

### Traps
- A browser cannot set `Host: space` against an IP, so the pages were viewed through a small local proxy that rewrites the Host header and passes cookies and redirects through.
- Rebuilding the name only grants the session; dropping the cookie on the redirect loses admin and returns 403.
