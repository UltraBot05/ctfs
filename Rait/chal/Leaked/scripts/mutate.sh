#!/bin/bash
cd /c/hashcat/hashcat-7.1.2
H=/c/Data/Education/ctfs/Rait/chal/Leaked/scripts
R=/c/hashcat/hashcat-7.1.2/rules
POT=$H/mutate.pot; rm -f $POT
echo "416b07d9b02754e9cccefe9448b399971745a101760536e6265edd753fed337d:8ebb65" > $H/hs.txt
ok(){ if [ -s "$POT" ]; then echo "!!! CRACKED: $1 !!!"; cat "$POT"; exit 0; fi; }
# sha3-256 + salt + dive mutations (stacked rules), both orders, rockyou
for r in prepend_salt append_salt; do
  echo "### sha3 dive+$r rockyou $(date +%T) ###"
  ./hashcat.exe -m 17400 -a 0 -d 1 $H/nosalt.txt /c/hashcat/rockyou.txt -r $R/dive.rule -r $H/$r.rule --potfile-path $POT 2>&1 | grep -iE 'Status\.|Recovered|allocatable'
  ok "sha3 dive+$r"
done
# sha256 hex-decoded salt, prepend(1420)/append(1410), full 1.5B
WLF=/c/Users/B3ast/AppData/Local/Temp/claude/s/121996512730/scratchpad/wl/crackstation-full.txt
for m in 1420 1410; do
  echo "### sha256 hexsalt m$m crackstation-full $(date +%T) ###"
  ./hashcat.exe -m $m -a 0 -d 1,2 --hex-salt $H/hs.txt "$WLF" --potfile-path $POT 2>&1 | grep -iE 'Status\.|Recovered|allocatable'
  ok "sha256 hexsalt m$m full"
done
# sha256 hex-decoded salt + dive, rockyou
for m in 1420 1410; do
  echo "### sha256 hexsalt m$m +dive rockyou $(date +%T) ###"
  ./hashcat.exe -m $m -a 0 -d 1,2 --hex-salt $H/hs.txt /c/hashcat/rockyou.txt -r $R/dive.rule --potfile-path $POT 2>&1 | grep -iE 'Status\.|Recovered|allocatable'
  ok "sha256 hexsalt m$m dive"
done
echo "=== mutate done no match $(date +%T) ==="
