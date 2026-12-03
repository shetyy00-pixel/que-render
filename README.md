# que-render

Render en paralelo de los vídeos de ¿Qué Tiene? en GitHub Actions (skill `videos-github`).

- `.github/workflows/render.yml`: reparte los fotogramas entre máquinas, renderiza con el script de Python del vídeo y sube cada parte **cifrada** a una rama `out-TAG-i`.
- `.github/workflows/clean.yml`: borra las ramas `out-TAG-*` tras la entrega.
- `tools/`: scripts para lanzar, vigilar, descargar y limpiar.
- `render_pub.pem`: clave pública para cifrar las partes. La privada no está en el repo.
