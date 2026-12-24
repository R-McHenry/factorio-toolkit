# ci.sh MESSAGE: this run's own files, not what others put down here
cd /c/fk/spine; git add -A . ':!lab/loop'; git commit -q -m "$1" -m "Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>" -- .; git log --oneline -1 | cat
