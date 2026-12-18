#!/bin/bash
# final stage: exact re-measure + same-recording checks for all 1,439 targets, 3 shards in parallel (resumable)
cd /tmp/claude-0/s/180215692131/scratchpad/srcid_ms
export SRCID_DIR=$PWD OMP_NUM_THREADS=1 PYTHONHASHSEED=0; unset SBM_ONLY
for k in 0 1 2; do SHARD=$k/3 python3 bm_all.py bm/all_$k.json all > bm/all_$k.log 2>&1 & done
wait
echo BMALL_DONE; tail -2 bm/all_*.log | cut -c1-200
