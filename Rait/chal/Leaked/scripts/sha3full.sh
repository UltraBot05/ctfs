#!/bin/bash
cd /c/hashcat/hashcat-7.1.2
H=/c/Data/Education/ctfs/Rait/chal/Leaked/scripts
POT=$H/sha3full.pot; rm -f $POT
WLF=/c/Users/B3ast/AppData/Local/Temp/claude/s/121996512730/scratchpad/wl/crackstation-full.txt
for wl in /c/hashcat/rockyou.txt "$WLF"; do
 for r in prepend_salt append_salt; do
  echo "### sha3-256 rule $r wl $(basename $wl) $(date +%T) ###"
  out=$(./hashcat.exe -m 17400 -a 0 -d 1 $H/nosalt.txt "$wl" -r $H/$r.rule --potfile-path $POT 2>&1)
  echo "$out" | grep -iE 'Status\.|Recovered|allocatable'
  if [ -s "$POT" ]; then echo "!!! CRACKED sha3 rule $r !!!"; cat "$POT"; exit 0; fi
 done
done
echo "=== sha3full done no match $(date +%T) ==="
