#!/bin/sh
set -eu
exec python3 /usr/local/bin/warm-ordo-cache.py "$@"
