#!/bin/zsh
set -euo pipefail
cd "${0:A:h:h}"
py="${GOAL_PYTHON:-python3}"
export PYTHONPATH="$PWD/Source:$PWD/Scripts" PYTHONDONTWRITEBYTECODE=1
mkdir -p Web/Data Delivery/Review
"$py" Scripts/squad.py
"$py" Scripts/stadium.py
"$py" Scripts/tracking.py
