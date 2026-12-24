# waits until the bench's play has pasted the marks or ended
for i in $(seq 1 100); do if grep -q "marks.fkp\|ended\|record:" $TMP/ahead.txt; then break; fi; sleep 10; done; tail -4 $TMP/ahead.txt | cut -c1-160
