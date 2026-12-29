#!/bin/bash
cd /c/hashcat/hashcat-7.1.2
H=/c/Data/Education/ctfs/Rait/chal/Leaked/scripts
POT=$H/hintcrack.pot
WLF=/c/Users/B3ast/AppData/Local/Temp/claude/s/121996512730/scratchpad/wl/crackstation-full.txt
rm -f $POT
run(){ local m=$1 r=$2 wl=$3
  echo "### mode $m rule $r wl $(basename $wl) $(date +%T) ###"
  ./hashcat.exe -m $m -a 0 -d 1,2 $H/nosalt.txt "$wl" -r $H/$r.rule --potfile-path $POT --quiet >/dev/null 2>&1
  while pgrep -f hashcat.exe >/dev/null 2>&1; do sleep 1; done
  if [ -s "$POT" ]; then echo "!!! CRACKED (mode $m rule $r) !!!"; cat "$POT"; exit 0; fi
}
for wl in /c/hashcat/rockyou.txt "$WLF"; do
  for m in 17800 17400; do
    for r in prepend_salt append_salt; do run $m $r "$wl"; done
  done
done
echo "=== hintcrack done, no match $(date +%T) ==="
