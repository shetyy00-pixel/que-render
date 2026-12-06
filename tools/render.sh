#!/bin/bash
# Lanza el render de un vídeo de ¿Qué Tiene? (render.py / render_*.py en Python) en GitHub Actions.
# Uso: render.sh NOMBRE PROYECTO SCRIPT FOTOGRAMAS AUDIO SALIDA [JOBS]
#   NOMBRE     nombre corto sin espacios (p. ej. volcanes, series-short)
#   PROYECTO   carpeta del proyecto en /home/claude (p. ej. /home/claude/fr o /home/claude/volcanes)
#   SCRIPT     script de render relativo al proyecto (render.py, tools/render_mb.py...) con modo "video OUT t0 t1"
#   FOTOGRAMAS total exacto (duración × FPS)
#   AUDIO      mezcla final relativa al proyecto (out/audio.wav) o "-" si se mete luego
#   SALIDA     mp4 final relativo al proyecto (out/Mi_Video.mp4)
#   JOBS       máquinas en paralelo (por defecto 1 por cada ~1500 fotogramas, entre 4 y 20)
# Variables: EXTRA="/home/claude/qt" (otras carpetas que el script lee por ruta absoluta), FPS=60, PAR=2
set -e
NAME=$1; PROJ=${2%/}; SCRIPT=$3; TOTAL=$4; AUDIO=$5; OUT=$6
[ -n "$OUT" ] || { echo "Uso: render.sh NOMBRE PROYECTO SCRIPT FOTOGRAMAS AUDIO SALIDA [JOBS]"; exit 2; }
JOBS=${7:-$(python3 -c "print(max(4,min(20,round($TOTAL/1500))))")}
FPS=${FPS:-60}; PAR=${PAR:-2}
# cada vídeo en su propia rama (codigo-NOMBRE), así dos sesiones no se pisan el código ni la clave
REPO=${REPO:-shetyy00-pixel/que-render}; BR=${BR:-codigo-$NAME}
R=${R:-/home/claude/que-render}
[ -d $R/.git ] || git clone -q https://github.com/$REPO $R
cd $R; git fetch -q --depth 1 origin "+refs/heads/codigo:refs/remotes/origin/codigo"
if git fetch -q --depth 1 origin "+refs/heads/$BR:refs/remotes/origin/$BR" 2>/dev/null; then git checkout -q -B $BR origin/$BR; else git checkout -q -B $BR origin/codigo; fi
# los workflows siempre al día con los de codigo
git checkout -q origin/codigo -- .github/workflows 2>/dev/null || true
echo "[1/3] Sincronizando código ($NAME: $TOTAL fotogramas, $JOBS máquinas)"
rm -rf $R/dirs; mkdir -p $R/dirs
DIRS=""
for d in $PROJ $EXTRA; do
  b=$(basename $d); DIRS="$DIRS,$b"
  mkdir -p $R/dirs/$b
  tar -C $d --exclude='.git' --exclude='out/gh_*' --exclude='*.mp4' --exclude='*.mov' --exclude='*.wav' \
      --exclude='*.mp3' --exclude='*.m4a' --exclude='map*.npy' --exclude='ne1.*' --exclude='__pycache__' --exclude='node_modules' -cf - . | tar -C $R/dirs/$b -xf -
done
DIRS=${DIRS#,}
# clave pública de ESTA sesión dentro de la carpeta del proyecto (el workflow la usa antes que render_pub.pem)
openssl pkey -in ~/.quetiene/render_priv.pem -pubout -out $R/dirs/$(basename $PROJ)/.render_pub.pem
# GitHub no admite archivos de más de 100 MB: se trocean y el workflow los vuelve a unir
find $R/dirs -type f -size +90M | while read f; do split -b 90M -d -a 3 "$f" "$f.part-"; rm "$f"; done
[ -f $R/deps.txt ] || printf 'numpy\nopencv-python-headless\npillow\nshapely\nscipy\ntifffile\nimagecodecs\ncairosvg\nsoundfile\n' > $R/deps.txt
git add -A
git -c user.name=quetiene -c user.email=quetiene@users.noreply.github.com commit -qm "render $NAME" || true
ok=0; for t in 1 2 3; do timeout 600 git push -q origin HEAD:$BR && { ok=1; break; }; sleep 10; done
[ $ok = 1 ] || { echo "ERROR: no se pudo subir el código"; exit 1; }
TAG=$NAME-$(date +%m%d-%H%M)
echo "[2/3] Lanzando el workflow (tag $TAG)"
gh api -X POST repos/$REPO/actions/workflows/render.yml/dispatches -f ref=$BR \
  -f "inputs[dirs]=$DIRS" -f "inputs[main]=$(basename $PROJ)" -f "inputs[script]=$SCRIPT" \
  -f "inputs[frames]=$TOTAL" -f "inputs[fps]=$FPS" -f "inputs[jobs]=$JOBS" -f "inputs[par]=$PAR" -f "inputs[tag]=$TAG"
sleep 12
RUN=$(gh api "repos/$REPO/actions/workflows/render.yml/runs?per_page=1&branch=$BR" -q '.workflow_runs[0].id')
mkdir -p $PROJ/out
echo "$RUN $TOTAL $AUDIO $OUT $JOBS $TAG $PROJ $FPS $DIRS $SCRIPT $PAR" > $PROJ/out/ghrun_args_$NAME.txt
mkdir -p ~/.quetiene && echo "$PROJ" > ~/.quetiene/proj_$NAME && echo "$BR" > ~/.quetiene/br_$NAME
echo "[3/3] RUN $RUN  TAG $TAG  -> argumentos en $PROJ/out/ghrun_args_$NAME.txt"
echo "Siguiente: estado.sh $NAME (progreso) y fetch.sh $NAME (descarga y QA)"
