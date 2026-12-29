#!/bin/bash
cd /c/hashcat/hashcat-7.1.2
H=/c/Data/Education/ctfs/Rait/chal/Leaked/scripts
WL=/c/Users/B3ast/AppData/Local/Temp/claude/s/121996512730/scratchpad/wl/crackstation-full.txt
POT=$H/csfull.pot
for m in 1410 1420; do
  echo "### crackstation-full mode $m $(date +%T) ###"
  ./hashcat.exe -m $m -a 0 -d 1,2 --quiet $H/hash.txt "$WL" --potfile-path $POT 2>&1 | grep -iE 'Cracked|Exhausted'
  if [ -s "$POT" ]; then echo "!!! CRACKED mode $m !!!"; cat "$POT"; exit 0; fi
done
echo "=== csfull done $(date +%T) ==="; cat "$POT" 2>/dev/null || echo "NO CRACK"
