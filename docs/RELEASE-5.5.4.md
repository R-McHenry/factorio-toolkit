# 5.5.4: a stopped build says so where the verdict is read (2026-12-12)

- **A build a step refuses** (exp11 friction 10: `route --cost pipe-to-ground=200`) prints
  `error: ...` and `verdict: none (the build stopped: ...)` as its last lines on stdout, not only
  the error on stderr. The `out\judge.txt` an earlier build left gets that verdict as its last
  line too ("the lines above are an earlier build's"), so a script that reads the verdict there no
  longer takes the last build's.
- **A picture after a killed one** no longer waits 600 s: a viewer start whose process is gone
  (its starter killed mid-start) leaves a lock that is stale at once.

Not in this release: a route price for pipes and pipes-to-ground (friction 10's second part) is
a change to the router's cost model.

Tests: `test_build_stopped`, `test_picture_lock`.
