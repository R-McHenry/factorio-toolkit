# from the processing units on: every later part again, in the order of building
cd /c/fk/tern; export PYTHONPATH='C:\fk'
for m in ${1:-make_pu make_pw make_eci make_rf2 make_coal4 make_slots make_progs make_smod make_guards make_ring}; do echo "== $m"; python $m.py 2>&1 | grep -v "^  bill\|seconds\|^b_\|^m_" | cut -c1-200 | tail -6; done
python make_mallreq.py
