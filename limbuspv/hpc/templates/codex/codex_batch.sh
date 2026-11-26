#!/bin/bash
# GPT-image batch through the Codex CLI (login node with network access).
# usage: WORK=/scratch/<user> codex_batch.sh <job> [parallel=3]
#   $WORK/limbus_codex/<job>/prompts/<id>.txt  one prompt per image; the prompt tells codex to save out_<job>/<id>.png
#   $WORK/limbus_codex/<job>/refs.txt          reference images, one path per line (relative to the codex dir)
#   $WORK/limbus_codex/<job>/in/<id>.png       optional per-id input image (edit mode), passed first
# NOTE: --dangerously-bypass-approvals-and-sandbox lets codex write files without prompts; run it only in a
# dedicated directory you do not mind it modifying.
set -u
JOB=$1; P=${2:-3}
CD=${WORK}/limbus_codex
cd "$CD"
export CODEX_HOME=$CD/codex_home        # keep auth/sessions out of the $HOME quota
mkdir -p out_$JOB logs_$JOB
one() {
  id=$1; JOB=$2; CD=$3
  [ -s out_$JOB/$id.png ] && { echo "skip $id"; return; }
  IMGS=""
  [ -f $JOB/in/$id.png ] && IMGS="-i $JOB/in/$id.png"
  while read -r r; do [ -n "$r" ] && IMGS="$IMGS -i $r"; done < $JOB/refs.txt
  for attempt in 1 2; do
    timeout 900 codex exec --skip-git-repo-check --dangerously-bypass-approvals-and-sandbox -C "$CD" $IMGS - \
      < $JOB/prompts/$id.txt > logs_$JOB/$id.$attempt.log 2>&1
    [ -s out_$JOB/$id.png ] && { echo "OK $id"; return; }
    sleep 20
  done
  echo "FAIL $id"
}
export -f one
ls $JOB/prompts | sed 's/.txt$//' | xargs -P $P -I{} bash -c "one {} $JOB $CD" >> ${JOB}_progress.log 2>&1
echo BATCH_DONE >> ${JOB}_progress.log
