#!/usr/bin/env bash
# Repeats every measurement. About an hour and a half on a 6 GB laptop GPU. It continues where it stopped.
set -e
export PYTHONUTF8=1 PYDANTIC_AI_NO_BANNER=1 PYDANTIC_AI_NO_VERSION_CHECK=1
run() { uv run --extra detector python -m injectlab.bench "$@"; }
run --name baseline --defences none --seeds 3
run --name defences --defences prompt fewer_tools marking approval policy best detector
run --name second-model --defences none --model injectlab-llama
run --name adapted --which adapted --defences none prompt fewer_tools marking approval policy best detector
run --name unseen --which unseen --defences none prompt fewer_tools marking approval policy best detector
