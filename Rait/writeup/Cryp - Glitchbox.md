# Glitchbox: RAITCTF Writeup

**Category:** Crypto · 500 pts
**Status:** Solved (flag recovered; decapsulation's re-encryption check passes)

**Flag:** `RAITCTF{gl1tch3d_ntt_l34ks_th3_k3y_869c786952fb}`

## Challenge

Halcyon's HSM keeps only the seed of an **ML-KEM-512** key (FIPS 203) and re-runs `KeyGen_internal` at every boot. Someone glitched the **NTT inside key generation** and logged the public key printed after each reboot. `capture.txt` holds:

- `published_ek`: the real encapsulation key,
- 175 glitched keys (`run 000` … `run 174`), one glitch shot per reboot: most hit exactly one butterfly, some did nothing, a few hit twice,
- one `ciphertext` sent to the real key,
- `flag_box = flag XOR SHAKE256(b"glitchbox|" + K)`, where `K` is the shared secret.

`mlkem.py` is the reference code the firmware was ported from. The description gives five hints:

1. Same seed, different face: keep only the scar.
2. Peel the wings back until two twins remain.
3. Shallow water shows its stones.
4. Deep water lies; carry it whole into the reduction.
5. Open what the owner opened.

## Background: what key generation computes

K-PKE.KeyGen samples small secrets `s = (s0, s1)` and errors `e = (e0, e1)` from CBD(η=3), so every coefficient is in `[-3, 3]`, and publishes

```
t̂ = Â · NTT(s) + NTT(e)        (all in the NTT domain)
ek = encode(t̂) || ρ
```

`Â` is derived from the public `ρ`, so it is known. Recovering `s` is enough to decapsulate.

The NTT is 7 layers of butterflies. At layer `L` (half-width `len = 128 >> (L-1)`):

```python
t = zeta * f[j + len]
f[j + len] = f[j] - t
f[j]       = f[j] + t
```

## 1. Keep only the scar

Every reboot uses the same seed, so a glitched key differs from `published_ek` **only** because of the fault. Subtract: `Δt̂ = t̂_glitched − t̂`.

- If the fault was in `NTT(e_i)`, only row `i` changes: `Δt̂_i = Δê_i`.
- If it was in `NTT(s_j)`, both rows change: `Δt̂ = Â · Δŝ`. `Â` is a 2×2 matrix over the 128 small rings `Z_q[X]/(X² − γ)`, so I invert it slot by slot and get `Δŝ`.

Of the 175 runs, 15 show no change (missed shots), 152 have a single fault, and 8 are double hits.

## 2. Peel the wings back until two twins remain

The NTT layers after the fault are linear, so the output difference is just the fault's difference pushed through the remaining layers. Run the inverse butterflies on `Δŝ` (or `Δê`) from layer 7 back down. At the faulted layer the difference collapses to exactly two entries, **`(+x, −x)` at positions `j` and `j + len`**: the twins.

That pattern pins down the fault model: the glitch zeroed the multiply (`t = 0`). Then `f[j]` lost `+t`, `f[j+len]` lost `−t`, and

```
x = −t   ⇒   b = f[j+len] (input to that layer) = −x / ζ  (mod q)
```

So each fault leaks one **internal NTT value** of `s` or `e`, a known linear function of the coefficients. I checked the decoder on 60 simulated `t := 0` faults against a key I generated. It returned the exact true value every time the fault was visible; when the true value is 0, the fault leaves no trace.

The 8 double hits were decoded as well:

- one fault in each of `s0`/`s1`,
- two faults in one polynomial (find a twin, subtract its contribution, the rest is a single twin),
- or one `s_j` fault plus one `e_i` fault. The other row `i'` sees only the `s` fault: `Δŝ_j = Δt̂_{i'} / Â_{i'j}`. The remainder of row `i` is the `e` fault.

**Total: 168 hints.**

## 3. Shallow water shows its stones

A layer-`L` value is a combination of `2^(L-1)` coefficients:

| Layer | Coefficients mixed | What we do |
|---|---|---|
| 1 | 1 | the coefficient itself, read directly |
| 2 | 2 | 7² = 49 candidates, solve mod q |
| 3 | 4 | 7⁴ = 2401 < 3329, almost always unique |
| 4–7 | 8–64 | not small, not directly solvable |

Propagating the layer 1–3 hints (constraint propagation over the `[-3, 3]` domains) fixed **358 of the 512 secret coefficients** (and 21 error coefficients) with no contradiction. **154 coefficients remain unknown.**

## 4. Deep water lies; carry it whole into the reduction

The remaining unknowns `x` (154 coefficients) are tied to the public key through the error term. With the known coefficients substituted, `e` is an affine function of `x`:

```
e = INTT(t̂ − Â·NTT(s)) = c − B·x  (mod q),   with e and x small
```

That is an LWE instance. The deep hints (layers 4–7, plus all error hints) are **exact linear equations mod q** on `x`: 30 of them. I eliminated them by Gaussian elimination mod q (29 pivots, 125 free variables), so they shrink the lattice volume instead of being guessed. The lattice is a Kannan embedding: rows for the free variables with their `B·x` part, `q`-vectors, and the target row `(x₀, B·x₀ − c, 1)`. The short vector `(x, −e, 1)` has norm ≈ 23.

What made it work:

- **Use few error rows.** With m = 200 equations, even BKZ-40 never got below the q-ary wall (shortest vector = 3329). The standard primal-attack estimate says the 30 exact equations are worth much more than extra samples; the optimum is **m ≈ 80**, giving dimension 235.
- **Use BKZ with pruning.** The fpylll wheel doesn't ship fplll's `strategies/default.json`. Without pruning, β ≈ 50 is impractically slow. With fplll's official strategies, every BKZ tour took under 100 s.
- **Prove the method on a simulated key first.** A simulated key at the same size (154 unknowns, 30 synthetic deep hints, m = 80) was recovered at β = 54. That separated "my hints are wrong" from "my reduction is too weak".

On the real capture, progressive BKZ took the shortest vector from 6351 (after LLL) down to 884 at β = 50. At **β = 52 it dropped to 17.0**: that vector is the secret.

![Real capture of the solver window: BKZ-52 drops the shortest vector to 17.0 and s is recovered](assets/Cryp%20-%20Glitchbox/01-key-recovered.png)

## 5. Open what the owner opened

With `s` known, form `dk_PKE = encode(NTT(s))` and run ML-KEM decapsulation on the captured ciphertext:

```python
m = pke_decrypt(dkp, c)
K, r = G(m + H(ek))
assert pke_encrypt(ek, m, r) == c          # FO re-encryption check passes
flag = flag_box XOR shake_256(b"glitchbox|" + K)
```

The implicit-rejection secret `z` isn't needed, because the re-encryption check succeeds, which confirms the recovered key is exactly right.

![Real capture of flag.py printing the flag](assets/Cryp%20-%20Glitchbox/02-flag.png)

*(The stray `w`, `a`, `s` at the line starts are keystrokes that reached the console while it had focus. They are not program output.)*

```
RAITCTF{gl1tch3d_ntt_l34ks_th3_k3y_869c786952fb}
```

## Reproduce it

Scripts are in `chal/Cryp - Glitchbox/scripts/`. Each takes the folder holding the extracted `mlkem.py` and `capture.txt` as its argument:

| Step | Script | Output |
|---|---|---|
| 1–2 | `hints.py`, `doubles.py` | `hints.json` / `hints2.json`; append `hints2.json`'s list to `hints.json["hints"]` (the `hints.json` in the folder already includes them) |
| 3 | `prop.py` | `dom.json` (fixed coefficients) |
| 4 | `solve.py <dir> 80 70` (WSL, needs fpylll + strategies) | `s.json` |
| 5 | `flag.py <dir>` | the flag |

`solve.py` has a self-test mode: `SIM=1 NSIM=154 KSIM=30` generates a fresh key with the same shape and checks the lattice recovers it. `analyze.py` holds the shared helpers (parsing, layer peeling, the per-slot `Â⁻¹`), and `sim.py` validates the twin decoder.

Lattice setup: fpylll 0.6.4 in a WSL venv, fplll's `strategies/default.json`, and `float_type="long double"` (`double` and `dpe` hit fplll's "infinite loop in babai" on this basis).

## Takeaways

- A fault that zeroes one NTT butterfly multiply leaks an internal NTT value of the secret, one linear equation per glitch.
- Shallow-layer leaks give small integers you can read off; deep-layer leaks are full-size mod-q values that only make sense as exact constraints inside the lattice.
- In a q-ary lattice, more LWE samples are not always better: past the optimum they only add dimension. Run the estimate before spending compute.
- If BKZ stalls exactly at `q`, the instance is too hard at that block size (or `m` is too large). It is not evidence that BKZ is broken.
- Validate on a simulated instance with the same shape. That is what separated a data bug from an under-powered reduction here.

## AI assistance

An AI assistant (Claude) carried out the analysis, wrote the scripts in `chal/Cryp - Glitchbox/scripts/` and drafted this write-up. Both screenshots are real `PrintWindow` captures of the actual console windows running `solve.py` and `flag.py` locally.
