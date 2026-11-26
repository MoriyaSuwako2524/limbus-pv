#!/bin/bash
# usage: run_batch.sh  (runs from ${WORK}/limbus_codex)
cd ${WORK}/limbus_codex
mkdir -p out logs
cp -n out/skill1_cast.png codex_ref/ref_chibi_cast.png 2>/dev/null
one() {
  id=$1
  [ -s out/$id.png ] && { echo "skip $id"; return; }
  for attempt in 1 2; do
    timeout 900 codex exec --skip-git-repo-check --dangerously-bypass-approvals-and-sandbox -C ${WORK}/limbus_codex \
      -i codex_ref/ref_chibi_idle.png -i codex_ref/ref_chibi_cast.png -i codex_ref/ref_identity.png -i codex_ref/ref_official_style.png - \
      < batch/prompts/$id.txt > logs/$id.$attempt.log 2>&1
    [ -s out/$id.png ] && { echo "OK $id"; return; }
    sleep 20
  done
  echo "FAIL $id"
}
export -f one
ls batch/prompts | sed 's/.txt$//' | xargs -P 3 -I{} bash -c 'one {}' >> batch_progress.log 2>&1
echo BATCH_DONE >> batch_progress.log
