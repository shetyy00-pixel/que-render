# Mapa de relieve para NumMap (vídeos país por país)

Sustituye el diseño del mapa del motor `src/num/NumMap.tsx` de atlas-render (océano en degradado + cuadrícula + países grises)
por un mapa físico de relieve: océano turquesa con batimetría, tierras verdes/desierto, Groenlandia blanca.
Todo lo demás (cámara, tarjetas, banderas, caras, HUD, intro, cierre, miniaturas) queda igual.

- `public-relief/`: relieve en la misma proyección que `src/mcd/geo.json` (Natural Earth I), en 3 niveles:
  `world.jpg` (1 px/unidad), `1/` (2 px/unidad) y `2/` (4 px/unidad) en teselas de 1024 que se cargan bajo demanda.
- `src/num/Relief.ts`: dibujo del relieve y carga de teselas.
- `NumMap-relieve.patch`: cambios en NumMap.tsx (fondo, países decididos con su color translúcido, recoloreado que destapa el relieve, miniaturas).
- `aplicar.sh RUTA_ATLAS_RENDER`: lo aplica todo (idempotente).
- `tools/make_map.py` + `tools/make_ne1_tiles.py`: regeneran el relieve desde Natural Earth (HYP_HR_SR_OB_DR + ne_10m_land/lakes/minor_islands, dominio público).
