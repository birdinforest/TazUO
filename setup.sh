#!/bin/sh
# Mac bootstrap for the Expedition checkout. No network or shared disk required.
set -eu
cd "$(dirname "$0")"
[ "$(uname -s)" = Darwin ] || exit 0
[ -d .git ] || [ -f .git ] || exit 0
[ "$(git branch --show-current)" = expedition-client-dev ] || exit 0
exec python3 -B tools/uo_docs.py --install-hook
