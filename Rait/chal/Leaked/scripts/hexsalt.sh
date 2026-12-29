#!/bin/bash
cd /c/hashcat/hashcat-7.1.2
H=/c/Data/Education/ctfs/Rait/chal/Leaked/scripts
POT=$H/hexsalt.pot; rm -f $POT
WLF=/c/Users/B3ast/AppData/Local/Temp/claude/s/121996512730/scratchpad/wl/crackstation-full.txt
# hashfile with hex salt in format hash:salt (salt already hex) + --hex-salt treats salt as hex bytes
echo "416b07d9b02754e9cccefe9448b399971745a101760536e6265edd753fed337d:8ebb65" > $H/hs.txt
run(){ local m=$1 wl=$2 rule=$3
  echo "### mode $m hexsalt wl $(basename $wl) rule ${rule:-none} $(date +%T) ###"
  if [ -z "$rule" ]; then
    out=$(./hashcat.exe -m $m -a 0 -d 1,2 --hex-salt $H/hs.txt "$wl" --potfile-path $POT 2>&1)
  else
    out=$(./hashcat.exe -m $m -a 0 -d 1,2 --hex-salt $H/hs.txt "$wl" -r $H/../scripts/$rule --potfile-path $POT 2>&1)
  fi
  echo "$out" | grep -iE 'Status\.|Recovered|allocatable'
  if [ -s "$POT" ]; then echo "!!! CRACKED mode $m !!!"; cat "$POT"; exit 0; fi
}
for m in 1420 1410; do run $m "$WLF"; done
for m in 1420 1410; do run $m /c/hashcat/rockyou.txt /c/hashcat/hashcat-7.1.2/rules/dive.rule 2>/dev/null; done
# dive path fix:
echo "=== hexsalt full done $(date +%T) ==="
