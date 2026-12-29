#!/usr/bin/env bash
# Separate environment for exp14: borrows truckidme's packages, adds two models.
set -euo pipefail
ENV_DIR="$HOME/.venvs/truckidme-tsfm"
"$HOME/anaconda3/envs/truckidme/bin/python" -m venv --system-site-packages "$ENV_DIR"
"$ENV_DIR/bin/pip" install \
  "git+https://github.com/Forgis-Labs/Saturn@ec8bcd53733269be8572d021abebbb129415add5" \
  "git+https://github.com/moment-timeseries-foundation-model/moment@38f7310ad594100747ca2a8357e9c7ca7d323e0e"
"$ENV_DIR/bin/pip" freeze --local > "$(dirname "$0")/requirements.lock.txt"
