# Común: carga los argumentos de un render. Uso: . _args.sh NOMBRE
REPO=${REPO:-shetyy00-pixel/que-render}; BR=${BR:-$(cat ~/.quetiene/br_$1 2>/dev/null || echo codigo)}
P=$(cat ~/.quetiene/proj_$1 2>/dev/null) || { echo "ERROR: no hay render con nombre $1"; exit 1; }
read RUN TOTAL AUDIO OUT JOBS TAG PROJ FPS DIRS SCRIPT PAR < $P/out/ghrun_args_$1.txt
