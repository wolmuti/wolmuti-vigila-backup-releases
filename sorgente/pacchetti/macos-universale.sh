#!/bin/bash
# Sostituisce nell'ambiente attivo i componenti compilati con una versione che contiene Intel e Apple Silicon.
set -euo pipefail
T=$(mktemp -d)
PY=$(python -c 'import sys; print("%d.%d" % sys.version_info[:2])')
for nome in pydantic_core PyYAML MarkupSafe; do
  v=$(python -c "from importlib.metadata import version; print(version('$nome'))")
  mkdir -p "$T/$nome/arm" "$T/$nome/intel" "$T/$nome/tutti"
  pip download -q --no-deps --only-binary=:all: --python-version "$PY" --platform macosx_11_0_arm64 -d "$T/$nome/arm" "$nome==$v"
  pip download -q --no-deps --only-binary=:all: --python-version "$PY" --platform macosx_10_15_x86_64 --platform macosx_10_12_x86_64 \
    -d "$T/$nome/intel" "$nome==$v"
  delocate-merge -w "$T/$nome/tutti" "$T/$nome"/arm/*.whl "$T/$nome"/intel/*.whl
  pip install -q --force-reinstall --no-deps "$T/$nome"/tutti/*.whl
done
mkdir "$T/crypto"
v=$(python -c "from importlib.metadata import version; print(version('pycryptodome'))")
pip download -q --no-deps --only-binary=:all: --python-version "$PY" --platform macosx_10_9_universal2 -d "$T/crypto" "pycryptodome==$v"
pip install -q --force-reinstall --no-deps "$T"/crypto/*.whl
