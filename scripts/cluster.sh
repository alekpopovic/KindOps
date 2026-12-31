#!/bin/bash
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
export KUBECONFIG="$PWD/KindOps/.local/kubeconfig"
exec python3 scripts/cluster.py
