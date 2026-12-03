#!/bin/bash
# Borra las ramas out-TAG* tras una entrega correcta (lo hace el workflow clean.yml). Uso: limpiar.sh NOMBRE
. $(dirname $0)/_args.sh "$1"
gh api -X POST repos/$REPO/actions/workflows/clean.yml/dispatches -f ref=$BR -f "inputs[tag]=$TAG" && echo "limpieza lanzada para out-$TAG*"
