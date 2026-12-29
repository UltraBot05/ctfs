#!/bin/bash
cd /c/hashcat/hashcat-7.1.2
H=/c/Data/Education/ctfs/Rait/chal/Leaked/scripts
POT=$H/bf.pot
run(){ local m=$1; shift; echo "### mode $m $* ###"; ./hashcat.exe -m $m -a 3 -d 1,2 --quiet $H/hash.txt "$@" --potfile-path $POT 2>&1 | grep -iE 'Cracked|Exhausted'; if [ -s "$POT" ]; then echo "!!! CRACKED !!!"; cat "$POT"; exit 0; fi; }
for m in 1410 1420; do
  run $m -1 ?l?d ?1?1?1?1?1?1?1?1          # lower+digit len8
  run $m -1 ?l?u?d ?1?1?1?1?1?1?1          # mixed-case+digit len7
  run $m ?u?l?l?l?l?l?d?d                  # Capitalized+2digit len8
  run $m ?u?l?l?l?l?d?d?d?d                # Capitalized5+4digit
done
echo "=== brute2 done ==="; cat "$POT" 2>/dev/null || echo "NO CRACK"
