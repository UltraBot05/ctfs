#!/bin/bash
cd /c/hashcat/hashcat-7.1.2
H=/c/Data/Education/ctfs/Rait/chal/Leaked/scripts
POT=$H/gost.pot; rm -f $POT
WLF=/c/Users/B3ast/AppData/Local/Temp/claude/s/121996512730/scratchpad/wl/crackstation-full.txt
try(){ local m=$1 r=$2 wl=$3
  echo "### mode $m rule ${r:-none} wl $(basename $wl) $(date +%T) ###"
  if [ -z "$r" ]; then
    out=$(./hashcat.exe -m $m -a 0 -d 1 $H/nosalt.txt "$wl" --potfile-path $POT 2>&1)
  else
    out=$(./hashcat.exe -m $m -a 0 -d 1 $H/nosalt.txt "$wl" -r $H/$r.rule --potfile-path $POT 2>&1)
  fi
  echo "$out" | grep -iE 'Status\.|Recovered|allocatable|not a valid|Unknown'
  if [ -s "$POT" ]; then echo "!!! CRACKED mode $m rule $r !!!"; cat "$POT"; exit 0; fi
}
for m in 11700 6900; do
  try $m "" /c/hashcat/rockyou.txt
  try $m prepend_salt /c/hashcat/rockyou.txt
  try $m append_salt /c/hashcat/rockyou.txt
done
# then full list, prepend only (hint = prepend), both algos
for m in 11700 6900; do try $m prepend_salt "$WLF"; done
echo "=== gost done $(date +%T) ==="
