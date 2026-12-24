#!/usr/bin/env bash
set -eu
# Compatibility entry point. gtklock is part of the Niri profile.
exec "$(dirname "$0")/../setup.sh" check
