# Glitchbox
category: Cryptography
board: Crypto
points: 500
author:
file: glitchbox.zip
flag: RAITCTF{gl1tch3d_ntt_l34ks_th3_k3y_869c786952fb}

## Description
The handout is glitchbox.zip, holding the reference implementation mlkem.py and a capture.txt log. An HSM stores only the seed of an ML-KEM-512 key and re-runs key generation at every boot. Someone glitched the NTT inside key generation and logged the public key printed after each reboot. capture.txt holds the real encapsulation key, 175 glitched keys from single glitch shots, one ciphertext sent to the real key, and flag_box, the flag XORed with SHAKE256 of the shared secret.

## Solution
### Overview
Every reboot uses the same seed, so each glitched public key differs from the real one only because of the fault. Each fault that zeroes one NTT butterfly multiply leaks one internal NTT value of the secret, which is a linear equation on its coefficients. We collect enough of these leaks to pin most of the secret, then finish the rest with a lattice reduction, rebuild the decapsulation key, and unbox the flag.

### 1. Keep only the scar
We subtract each glitched key from the real one to get the difference in the NTT domain. A fault in NTT(e_i) changes only row i. A fault in NTT(s_j) changes both rows through the known matrix A, which we invert slot by slot to recover the secret difference. Of 175 runs, 15 missed, 152 are single faults, and 8 are double hits.

### 2. Peel the layers back to the twins
The NTT layers after the fault are linear, so we run the inverse butterflies on the difference from layer 7 down. At the faulted layer the difference collapses to exactly two entries, a plus x and minus x pair at positions j and j + len. That pattern shows the glitch zeroed the multiply, and the input value b = -x / zeta is a known linear function of the secret coefficients. Decoding the single and double hits gives 168 leaks in total.

### 3. Read the shallow leaks
A layer-L value mixes 2^(L-1) coefficients, so shallow layers are solvable directly.

| Layer | Coefficients mixed | What we do |
|---|---|---|
| 1 | 1 | read the coefficient directly |
| 2 | 2 | 49 candidates, solve mod q |
| 3 | 4 | 2401 candidates, almost always unique |
| 4-7 | 8-64 | keep as exact constraints for the lattice |

Constraint propagation over the small [-3, 3] domains fixed 358 of the 512 secret coefficients with no contradiction, leaving 154 unknown.

### 4. Finish with a lattice
With the known coefficients substituted, the error is an affine function of the 154 unknowns, an LWE instance. The deep leaks give 30 exact equations mod q, which we remove by Gaussian elimination so they shrink the lattice volume. We build a Kannan embedding and run progressive BKZ with fplll's pruning strategies. Using few error rows (m near 80) rather than many keeps the instance off the q-ary wall.

![BKZ at block size 52 drops the shortest vector to 17.0 and recovers the secret s row. | The short vector is the secret, so the recovered key is exact.](../assets/Cryp - Glitchbox/01-key-recovered.png)

### 5. Open what the owner opened
With the secret known we form the decapsulation key and run ML-KEM decapsulation on the captured ciphertext. The re-encryption check passes, confirming the key is right, and XORing flag_box with SHAKE256 of the shared secret returns the flag.

![flag.py decapsulates with the recovered key and unboxes the flag. | The re-encryption check succeeding confirms the recovered secret is exact.](../assets/Cryp - Glitchbox/02-flag.png)

### Traps
- Deep-layer leaks are full mod-q values, not small integers. Reading them like shallow leaks fails. They only make sense as exact constraints inside the lattice.
- More LWE samples are not better. Past the optimum they only add dimension and stall BKZ exactly at q.
