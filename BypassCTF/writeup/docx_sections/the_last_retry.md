# The Last Retry
category: Miscellaneous
points: 200
author: jasuskixd
file: none
flag: BYPASS_CTF{e2621e83763cad62ce2ae36f6c51}
full: writeup/The Last Retry.txt

## Description
Clear 24 rounds of hand gestures in 88 seconds. One wrong move and it is back to day one. Your webcam is the controller - allow camera access and keep your nerve.

Requires a webcam and camera permission (HTTPS).

https://lastretry.isdf.tech

## Solution
### Overview
The game is a webcam reflex game, but all gesture recognition runs in the browser. MediaPipe turns the camera image into 21 hand landmarks, and the client only POSTs that pose geometry to `/api/run`. The server checks the geometry, not the video. So we built synthetic hand landmarks that the site's own recognizer accepts and sent them straight to the API, with no webcam. The site is now offline, so this can only be followed, not rerun. The scripts `hands.mjs` and `play.mjs` are in `writeup/The Last Retry.txt`.

### 1. Get the recognizer
The recognizer is plain JavaScript served by the site.

```
curl -s "https://lastretry.isdf.tech/gestures.js?v=8"  -o gestures.mjs
curl -s "https://lastretry.isdf.tech/tracking.js?v=8"  -o tracking.mjs
```

`gestures.js` exports `features(...)`, which normalises each hand, and `recognizeDetailed(features, target)`, which returns a label and a confidence. `GESTURES` holds about 22 single-hand poses (palm, fist, peace, point, thumbs, rock, okay, the pinch variants, shaka and others) plus `dual_*` two-hand pairs. Each finger is scored as extended or folded, and thumb-to-fingertip contacts count as pinches.

### 2. Build a fake hand
`hands.mjs` lays out an idealised hand: a wrist, a thumb chain, and four finger chains starting from fixed knuckle positions. An extended finger points away from the palm. A folded finger curls in. For a pinch, the pinched fingertip bends to meet the thumb tip. The frames get small rotation, drift and noise, and pass through the site's own `features()` with a 16:9 aspect.

The hard part is the neutral pose. Folded fingers and a tucked thumb must not register as extended or as a pinch. We ran a short random search over the folded-finger offsets and the tucked thumb tip (`a`, `b`, `c`, `t3`, `t4`) until one placement made every single and dual gesture recognise with high confidence. Running `node hands.mjs` tests each gesture 200 times and must end with `bad 0`.

### 3. Play through the API
`play.mjs` sends `{action:'start'}`, then for each stage generates frames for the requested target until it has 6 that `recognizeDetailed` labels correctly with confidence at least 0.85, and posts them with the stage token.

```
const n = await api({action:'answer', token:d.token, samples, recoveryMs:0});
```

The reverse, memory and dual stages still only check the recognised gesture, so the same loop clears them. All 24 stages took about 40 seconds, inside the 88-second limit, and the final response was `{"won":true,"flag":...}`.

### Traps
- A loose neutral pose makes some gestures read as a pinch or an extra extended finger. If any gesture falls below 0.85, re-tune the five offsets until the self-test shows `bad 0`.
- The server answers some posts with `retry`. Wait briefly and resend the same stage instead of starting over.
