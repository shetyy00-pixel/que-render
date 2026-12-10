#!/bin/bash
# Aplica el mapa de relieve (océano turquesa, tierras verdes/desierto) al motor NumMap de atlas-render.
# Uso: bash aplicar.sh /ruta/a/atlas-render      (idempotente: si ya está aplicado, no hace nada)
set -e
R=${1:-/home/claude/atlas-render}
M=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$R/public/relief"
cp -r "$M/public-relief/." "$R/public/relief/"
cp "$M/src/num/Relief.ts" "$R/src/num/Relief.ts"
if grep -q "drawRelief" "$R/src/num/NumMap.tsx"; then
  echo "NumMap.tsx ya usa el mapa de relieve"
else
  cd "$R"
  git apply --include='src/num/NumMap.tsx' "$M/NumMap-relieve.patch" || git apply --3way --include='src/num/NumMap.tsx' "$M/NumMap-relieve.patch"
  echo "NumMap.tsx parcheado"
fi
grep -q "drawRelief" "$R/src/num/NumMap.tsx" && echo "OK: mapa de relieve aplicado"
