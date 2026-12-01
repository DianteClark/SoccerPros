#!/bin/bash
# Re-export every sprite set in parallel (~5 min), then hair, portraits and showcases.
cd "$(dirname "$0")"
./run_all.sh base celebrations set_pieces shots > /tmp/ex1.log 2>&1 &
./run_all.sh dribbles control defense keeper passes > /tmp/ex2.log 2>&1 &
(python3 export2.py moves13; python3 export2.py moves14; python3 export2.py moves15; for m in moves16 moves17 moves18 moves19 moves20 moves21; do python3 export2.py $m; done) > /tmp/ex4.log 2>&1 &
python3 export2.py moves12 > /tmp/ex3.log 2>&1
wait
grep -hv " OK$" /tmp/ex1.log /tmp/ex2.log /tmp/ex3.log /tmp/ex4.log
python3 export2.py hair
python3 portrait.py
python3 ball.py
python3 showcase.py > /dev/null
python3 showcase_all.py
(cd ../pitch && python3 pitch.py); (cd ../crests && python3 crests.py); (cd ../patterns && python3 patterns.py); (cd ../stadium && python3 stadium.py)
