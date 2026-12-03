#!/bin/bash
# Baja las partes cifradas (ramas git), las descifra, une, mete el audio y hace QA.
# Uso (siempre en segundo plano):  nohup fetch.sh NOMBRE > /tmp/fetch_NOMBRE.log 2>&1 &
set -e
. $(dirname $0)/_args.sh "$1"
K=~/.quetiene/render_priv.pem
[ -f $K ] || { echo "ERROR: falta $K (ver SKILL.md, Claves)"; exit 1; }
M=$PROJ; D=$M/out/gh_$RUN; rm -rf $D; mkdir -p $D; cd $D
echo "PROGRESO 5% descargando partes de out-$TAG*"
git init -q g; cd g
ok=0; for t in 1 2 3 4; do
  timeout 900 git fetch -q --depth 1 https://github.com/$REPO "+refs/heads/out-$TAG-*:refs/remotes/o/out-$TAG-*" && { ok=1; break; }
  echo "  fetch falló (intento $t), reintento"; sleep $((t*15)); done
[ $ok = 1 ] || { echo "ERROR: no se pudieron bajar las ramas"; exit 1; }
for b in $(git for-each-ref --format='%(refname:short)' refs/remotes/o/); do git archive $b | tar -x -C .. ; done
cd ..; rm -rf g
n_seg=$(ls -d seg-* | wc -l)
[ $n_seg = $JOBS ] || { echo "ERROR: hay $n_seg partes de $JOBS (¿render sin acabar o jobs fallidos? usa estado.sh)"; exit 1; }
echo "PROGRESO 35% descifrando $n_seg partes"
for d in $(ls -d seg-* | sort -t- -k2 -n); do
  openssl pkeyutl -decrypt -inkey $K -in $d/k.enc -out k.txt
  openssl enc -d -aes-256-cbc -pbkdf2 -pass file:k.txt -in $d/seg.bin -out $d.mp4; rm k.txt $d/seg.bin
  echo "file '$d.mp4'" >> list.txt
done
echo "PROGRESO 50% comprobando fotogramas"
tot=0; for f in seg-*.mp4; do n=$(ffprobe -v error -count_packets -select_streams v -show_entries stream=nb_read_packets -of csv=p=0 $f); tot=$((tot+n)); done
[ $tot = $TOTAL ] || { echo "QA FALLO: $tot fotogramas de $TOTAL"; exit 1; }
echo "PROGRESO 60% uniendo vídeo + audio"
DUR=$(python3 -c "print($TOTAL/$FPS)")
mkdir -p $(dirname $M/$OUT)
if [ "$AUDIO" = "-" ]; then
  ffmpeg -v error -y -f concat -safe 0 -i list.txt -c copy -movflags +faststart $M/$OUT
elif [ "${RECODE:-0}" = 1 ]; then
  ffmpeg -v error -y -f concat -safe 0 -i list.txt -i $M/$AUDIO -map 0:v -map 1:a -c:v libx264 -preset medium -crf 20 -maxrate 8M -bufsize 16M -pix_fmt yuv420p -c:a aac -b:a 256k -t $DUR -movflags +faststart $M/$OUT
else
  ffmpeg -v error -y -f concat -safe 0 -i list.txt -i $M/$AUDIO -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -t $DUR -movflags +faststart $M/$OUT
fi
echo "PROGRESO 85% QA final"
n=$(ffprobe -v error -count_packets -select_streams v -show_entries stream=nb_read_packets -of csv=p=0 $M/$OUT)
[ $n = $TOTAL ] || { echo "QA FALLO: final con $n fotogramas de $TOTAL"; exit 1; }
ffmpeg -v error -i $M/$OUT -an -vf "fps=2,scale=64:36,format=gray" -f framemd5 - | grep -v "^#" | awk -F, '{print $6}' > h.txt
python3 -I - <<'P'
h=[l.strip() for l in open('h.txt')]; idx={}; r=[]
for i in range(len(h)-4):
    k=tuple(h[i:i+4])
    if k in idx and i-idx[k]>4 and len(set(k))>1: r.append((idx[k]/2,i/2))
    idx.setdefault(k,i)
print('QA repeticiones:', r if r else 'ninguna')
if r: raise SystemExit(1)
P
cd $M; rm -rf $D
SZ=$(du -m $M/$OUT | cut -f1)
echo "PROGRESO 100% QA OK $OUT ($n fotogramas, ${SZ} MB)"
[ $SZ -gt 400 ] && echo "AVISO: pesa más de 400 MB; entrégalo en partes (SKILL.md, paso 6) o repite con RECODE=1"
exit 0
