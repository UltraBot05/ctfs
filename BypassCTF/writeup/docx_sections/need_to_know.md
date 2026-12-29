# Need to Know
category: Web
points: 250
author: devjr
file: none
flag: bypass{f1c7d2bb1aa2a930fc7bf031}
full: writeup/Need_To_Know_Writeup.txt

## Description
A regional ops dashboard that a few teams use to keep tabs on fleet status day to day. The page itself is tidy, a couple of stat tiles, nothing more. But browsers these days are handed a lot more than what actually gets drawn on screen, and not everyone who built this remembered that.

Somewhere in what your browser already downloaded is a function this dashboard would rather you not call yourself.

## Solution
The target server is offline now. This is the method we used, entirely from the browser.

### Overview
The dashboard hides its Admin Tools panel from accounts whose role is `operator`, but that is only a frontend check. The browser still downloads the admin JavaScript, which calls a Next.js server action named `rotateMasterKey`. Finding that action's id and calling it directly with our authenticated session returns the rotated master key, which is the flag. This is a broken access control bug: the server action does not check the caller's role.

### 1. Sign in and read the role
Signing in with the demo account shows user `ops_demo` with role `operator`. The page shows three fleet stats and nothing else.

### 2. Read the dashboard bundle
The post-login HTML loads a Next.js chunk under `/_next/static/chunks/app/dashboard/`. Opening it while logged in, or fetching it from the console, shows an Admin Tools component with two buttons. It is rendered only when the role is admin:

```
"admin" === c && (0, n.jsx)(d, {})
```

Our operator account never sees the buttons, but the code is still in the bundle.

### 3. Find the server action id
The `rotateMasterKey` function is registered through Next.js's server-reference helper. Its id is in the bundle:

```
607f7769e56d192f55e330682d03024a29b94c9d
```

### 4. Call the action directly
A Next.js server action is invoked with a POST carrying the `Next-Action` header, not an ordinary URL. From the console, still authenticated, we send the id with an empty argument list:

```
fetch(location.href, {method:"POST", credentials:"same-origin",
  headers:{"Accept":"text/x-component","Next-Action":"607f7769e56d192f55e330682d03024a29b94c9d"},
  body:"[]"})
```

The response returns `{"status":"rotated","masterKey":"..."}`, and the master key is the flag.

### Traps
- The flag format for this challenge is lowercase `bypass{...}`, not `BYPASS_CTF{...}`.
- `rotateMasterKey` changes server state, so we called it once and saved the response.
