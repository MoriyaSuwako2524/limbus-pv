#!/bin/bash
cd ${WORK}/limbus_codex
mkdir -p out_hb logs_hb
one() {
  id=$1
  [ -s out_hb/$id.png ] && { echo "skip $id"; return; }
  if [ -f hb/in/$id.png ]; then IMGS="-i hb/in/$id.png -i hb/headband_ref.png"
  elif [ -f out/$id.png ] && [ "$id" != "s3_3d_land" ] && [ "${id%_regen}" == "$id" ]; then IMGS="-i out/$id.png -i hb/headband_ref.png"
  else IMGS="-i codex_ref/ref_chibi_idle.png -i codex_ref/ref_chibi_cast.png -i codex_ref/ref_identity.png -i codex_ref/ref_official_style.png -i hb/headband_ref.png"; fi
  for attempt in 1 2; do
    timeout 900 codex exec --skip-git-repo-check --dangerously-bypass-approvals-and-sandbox -C ${WORK}/limbus_codex $IMGS - < hb/prompts/$id.txt > logs_hb/$id.$attempt.log 2>&1
    [ -s out_hb/$id.png ] && { echo "OK $id"; return; }
    sleep 20
  done
  echo "FAIL $id"
}
export -f one
rm -f hb_progress.log
ls hb/prompts | sed 's/.txt$//' | xargs -P 3 -I{} bash -c 'one {}' >> hb_progress.log 2>&1
echo BATCH_DONE >> hb_progress.log
