#!/bin/bash
cd ${WORK}/limbus_codex
for pid in $(pgrep -x codex); do kill $pid; done
sleep 2
mv codex_run.log codex_run_sandboxfail.log 2>/dev/null
mkdir -p out
timeout 1500 codex exec --skip-git-repo-check --dangerously-bypass-approvals-and-sandbox -C ${WORK}/limbus_codex \
  -i codex_ref/ref_chibi_idle.png -i codex_ref/ref_identity.png -i codex_ref/ref_official_style.png - < prompt.txt > codex_run.log 2>&1
echo EXIT=$? >> codex_run.log
