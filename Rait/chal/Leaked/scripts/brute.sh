#!/bin/bash
cd /c/hashcat/hashcat-7.1.2
H=/c/Data/Education/ctfs/Rait/chal/Leaked/scripts
POT=$H/bf.pot
run(){ local m=$1; shift; echo "### mode $m mask $* ###"; ./hashcat.exe -m $m -a 3 -d 1 --quiet $H/hash.txt "$@" --potfile-path $POT 2>&1 | grep -iE 'Status\.|Recovered|Cracked'; if [ -s "$POT" ]; then echo "!!! CRACKED !!!"; cat "$POT"; exit 0; fi; }
for m in 1410 1420; do
  run $m ?a?a?a?a?a?a --increment --increment-min 1   # all printable 1-6
  run $m ?d?d?d?d?d?d?d?d?d?d?d?d --increment --increment-min 11  # digits 11-12
  run $m ?l?l?l?l?l?l?l?l --increment --increment-min 7          # lower 7-8
  run $m ?l?l?l?l?l?l?l?d --increment --increment-min 7          # lower+trailing digit-ish
  run $m ?s?s?s?s --increment --increment-min 1                 # symbols short (cheap)
done
# heaviest last: lower+digit length 7 then 8, both modes
for m in 1410 1420; do
  run $m -1 ?l?d ?1?1?1?1?1?1?1    # ld len7
  run $m -1 ?l?d ?1?1?1?1?1?1?1?1  # ld len8
done
echo "=== BRUTE CAMPAIGN DONE ==="; cat "$POT" 2>/dev/null || echo "NO CRACK"
