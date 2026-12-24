. ./env.sh
for a in "12 1 1 2" "12 2 1 2" "24 1 2" "24 2 2 1" "48 1 2f 3 2" "48 2 2f 3 2"; do python3.12 roughplans.py $a; done
