#!/bin/sh
# Las librerias viven en un volumen, que no cambia solo: si package-lock.json cambio, las reinstala.
set -eu
marca=node_modules/.package-lock.installed
if ! cmp -s package-lock.json "$marca"; then
    npm ci --ignore-scripts --no-audit --no-fund
    cp package-lock.json "$marca"
fi
exec "$@"
