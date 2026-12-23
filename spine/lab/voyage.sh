# fly the bench's ship and write down each two minutes, and each ten seconds on the last leg, saved every two (edge_N): bash lab/voyage.sh MINUTES
cd /c/fk/spine; export PYTHONPATH=C:/fk L='C:\fk\.game\spine-lab'; P=$(cat $TMP/ship); B="--sim --folder $L"
for i in $(seq 1 $(($1 / 2))); do
  O=$(python -m fk game --file lab/flight.lua $P $B)
  echo "$O" | cut -c1-420
  echo "$O" | grep -q "^[0-9]" || break
  if echo "$O" | grep -q "aquilo-solar"; then
    python -m fk sim save edge_$i --folder $L > /dev/null      # to go back to: a ship that is lost leaves nothing to look at
    for k in 1 2 3 4 5 6 7 8 9 10 11 12; do python -m fk sim run 10s --folder $L > /dev/null; python -m fk game --file lab/close.lua $P $B | cut -c1-900; done
  else
    python -m fk sim run 2m --folder $L > /dev/null
  fi
done
