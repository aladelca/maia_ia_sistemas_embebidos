# Data preparada para RitmoEdge

- 6 canciones emparejadas.
- Se exportaron todas las ventanas seguras no solapadas disponibles.
- Duración por fragmento: 5 s.
- Audio: WAV mono PCM 16-bit a 44100 Hz.
- Movimiento: CSV `timestamp,accX,accY,accZ` a 100 Hz.
- Los WAV y CSV con el mismo `segment_id` usan exactamente el mismo inicio.
- Split aleatorio reproducible: 80% Training y 20% Testing por canción.
- Se excluyeron ventanas que cruzan huecos o timestamps corruptos.
- Ningún corte se solapa con otro corte de la misma canción.

## Distribución final

| Género | Training | Testing | Total |
|---|---:|---:|---:|
| reggaeton | 37 | 9 | 46 |
| rock | 10 | 2 | 12 |
| salsa | 41 | 11 | 52 |
| **Total** | **88** | **22** | **110** |

El corpus usa toda la capacidad segura disponible y, por decisión del usuario, no se balanceó por género. El split se calculó por canción con semilla 42 y redondeo al entero más cercano; globalmente queda exactamente 80/20. Audio y movimiento del mismo `segment_id` conservan la misma asignación.

## Carga en Edge Impulse

Los 110 WAV de esta carpeta fueron cargados y validados originalmente en `ritmoedge-audio`, pero el 13 de agosto de 2026 fueron retirados del proyecto y reemplazados por las 247 muestras de `data_preparada_audio_m4a/`. Permanecen localmente como versión reproducible del dataset sincronizado con movimiento.

Los 110 CSV se cargaron correctamente, sin fallos, en [`ritmoedge-motion`](https://studio.edgeimpulse.com/studio/1083779). La verificación remota confirmó todas las etiquetas y categorías, ninguna muestra sin etiqueta, 100 Hz, 500 mediciones por muestra, 5 s y los ejes `accX`, `accY`, `accZ`. No fue necesario CSV Wizard porque el formato preparado fue reconocido directamente.
