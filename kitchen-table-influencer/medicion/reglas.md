# Medición y regla de cambio

**Embudo:** vistas → visitas al perfil → clics al enlace → diagnósticos iniciados → diagnósticos completos → pruebas → pagos.
Una fila por pieza y red en `tablero.csv`, llenada al día siguiente de publicar (5 min).

**Enlaces con marca de origen** (uno por red, en la bio):
- `…/diagnostico?utm_source=tiktok&utm_medium=bio&utm_campaign=hexo14`
- `…/diagnostico?utm_source=instagram&utm_medium=bio&utm_campaign=hexo14`
- `…/diagnostico?utm_source=youtube&utm_medium=bio&utm_campaign=hexo14`

**Plazo y regla:**
| Momento | Si pasa esto | Entonces |
|---|---|---|
| Pieza 7 | Promedio < 300 vistas o retención a 3 s < 40 % | Cambiar el gancho (primeros 2 s), no el personaje. |
| Día 14 | Clics al enlace < 1 % de las visitas al perfil | Cambiar la llamada a la acción y la bio. |
| Día 14 | 0 diagnósticos completos | Cambiar formato o personaje. |
| Día 14 | Sketch (días impares) vs. explicación (días pares): el que tenga más diagnósticos completos por cada 1,000 vistas | Se queda como formato único para los siguientes 14 días. Empate → manda la retención a 3 s. |
| Día 14 | Hay diagnósticos completos pero 0 pruebas | El problema está en la app, no en el video. |

La métrica que manda es **diagnósticos completos**, no seguidores.

**Formato A/B:** días pares = Hexo explica a cámara (formato A, 15–20 s). Días impares = mini-sketch con el cuaderno y la mamá fuera de cámara (formato B, ~25 s). Columna `formato` en el tablero.
