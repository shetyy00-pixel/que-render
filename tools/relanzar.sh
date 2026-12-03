#!/bin/bash
# Relanza solo algunos tramos con el mismo tag (el código ya está subido). Uso: relanzar.sh NOMBRE 3,17
. $(dirname $0)/_args.sh "$1"
gh api -X POST repos/$REPO/actions/workflows/render.yml/dispatches -f ref=$BR \
  -f "inputs[dirs]=$DIRS" -f "inputs[main]=$(basename $PROJ)" -f "inputs[script]=$SCRIPT" \
  -f "inputs[frames]=$TOTAL" -f "inputs[fps]=$FPS" -f "inputs[jobs]=$JOBS" -f "inputs[par]=$PAR" \
  -f "inputs[tag]=$TAG" -f "inputs[only]=$2" && echo "relanzados los tramos $2 de $TAG"
