#!/usr/bin/env bash
# Rebuild the isolated validation toolchain used by the authoring-readiness campaign.
#
# Usage: setup-scratch-env.sh SCRATCH_DIR HERMENEIA_CHECKOUT COMPOSITOR_CHECKOUT
#
# Creates, under SCRATCH_DIR/env:
#   venv-herm   Hermeneia installed editable
#   venv-comp   Publication Compositor installed editable (Compositor's own Python)
#   typst-x/... Typst 0.15.1 (the version Compositor's capability gate names)
#   fonts/      Liberation Serif + FreeSerif copies (the families the 6x9 reading profiles name)
#
# Nothing here touches a workspace, a manuscript or either repository's history.
set -euo pipefail
S="${1:?scratch dir}"; HERM="${2:?Hermeneia checkout}"; COMP="${3:?Compositor checkout}"
mkdir -p "$S/env/fonts" "$S/env/typst-x"
python3 -m venv "$S/env/venv-herm" && "$S/env/venv-herm/bin/pip" install -q -e "$HERM" pytest
python3 -m venv "$S/env/venv-comp" && "$S/env/venv-comp/bin/pip" install -q -e "$COMP" pytest
if [ ! -x "$S/env/typst-x/typst-x86_64-unknown-linux-musl/typst" ]; then
  curl -fsSL -o "$S/env/typst.tar.xz" \
    https://github.com/typst/typst/releases/download/v0.15.1/typst-x86_64-unknown-linux-musl.tar.xz
  tar -xJf "$S/env/typst.tar.xz" -C "$S/env/typst-x"
fi
"$S/env/typst-x/typst-x86_64-unknown-linux-musl/typst" --version
cp /usr/share/fonts/truetype/liberation/LiberationSerif-*.ttf "$S/env/fonts/"
cp /usr/share/fonts/truetype/freefont/FreeSerif*.ttf "$S/env/fonts/"
cat <<EOF
export HERMENEIA_COMPOSITOR_PYTHON=$S/env/venv-comp/bin/python
export HERMENEIA_COMPOSITOR_PATH=$COMP/src
export HERMENEIA_TYPST=$S/env/typst-x/typst-x86_64-unknown-linux-musl/typst
export HERMENEIA_COMPOSITOR_FONTS=$S/env/fonts
# HERMENEIA_COMPOSITOR_PROFILE=<a 6x9 profile JSON>, e.g. evidence/fixture/profile-*.json
EOF
