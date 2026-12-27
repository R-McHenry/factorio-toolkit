# compile every block the Fulgora base stands on (from the repository root)
for k in "scrap 2" "packs 1" "maker 1" "accu 1" "fuel 1" "yard 2" "export 1" "export 2" "export 3" "mine 1" "mine 2" "mine 3" "rodpower 1" "reserve 1" "split 1"; do python3.12 keystone/bench/fulg_make.py $k; done
