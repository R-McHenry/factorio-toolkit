# fly the bench's ship and write down each two minutes: bash lab/voyage.sh MINUTES
cd /c/fk/spine; export PYTHONPATH=C:/fk L='C:\fk\.game\spine-lab'; P=$(cat $TMP/ship)
for i in $(seq 1 $(($1 / 2))); do
  python -m fk sim run 2m --folder $L > /dev/null
  python -m fk game --file lab/flight.lua $P --sim --folder $L | cut -c1-420
  python -m fk game --file lab/toll.lua $P --sim --folder $L
done
