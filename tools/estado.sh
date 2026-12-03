#!/bin/bash
# Progreso del render en %: partes ya subidas como ramas out-TAG-i y jobs fallidos. Uso: estado.sh NOMBRE
. $(dirname $0)/_args.sh "$1"
done_=$(git ls-remote --heads https://github.com/$REPO "out-$TAG-*" 2>/dev/null | wc -l)
st=$(gh api repos/$REPO/actions/runs/$RUN -q '.status+" "+(.conclusion//"")' 2>/dev/null)
fail=$(gh api "repos/$REPO/actions/runs/$RUN/jobs?per_page=100" -q '[.jobs[]|select(.conclusion=="failure")|.name]|join(", ")' 2>/dev/null)
echo "RENDER $TAG: $(( done_ * 100 / JOBS ))% ($done_/$JOBS partes)  estado: $st"
[ -n "$fail" ] && echo "FALLIDOS: $fail  -> relanzar solo esos con: relanzar.sh $1 i,j"
[ $done_ -ge $JOBS ] && echo "LISTO para fetch.sh $1"
exit 0
