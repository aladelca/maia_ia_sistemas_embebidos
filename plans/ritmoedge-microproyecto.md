# RitmoEdge: plan del microproyecto de clasificación musical

## Source Request

Este plan parte del enunciado `MaIA_IASE-S1LTAP1-microP-S1 (1).pdf`. La actividad, realizada en pareja, pide construir y comparar clasificadores de género musical en Edge Impulse a partir de dos fuentes independientes:

1. Audio de canciones.
2. Acelerómetro de un smartphone mientras una persona baila.

El resultado final debe condensarse en un documento Word de máximo una página que responda cuatro puntos: arquitectura del sistema; inferencia continua; tres iteraciones por cada señal; y viabilidad de fusionar ambos sensores.

## Goals

- Crear dos bases de datos balanceadas, trazables y sin contaminación entre entrenamiento y prueba: una de audio y otra de acelerómetro.
- Entrenar y documentar al menos tres iteraciones controladas por modalidad, seis modelos en total.
- Comparar los modelos con métricas por segmento, métricas de inferencia continua y métricas de ejecución en el smartphone.
- Ejecutar los mejores modelos localmente en el teléfono mediante el cliente web de Edge Impulse.
- Conservar evidencia completa de los experimentos y sintetizarla en un entregable de una página.
- Proponer, sin necesidad de implementarla en esta primera actividad, una estrategia técnicamente viable de fusión audio-acelerómetro.

## Non-Goals

- Construir una aplicación móvil nativa.
- Implementar en esta fase la fusión multimodal completa.
- Buscar una taxonomía exhaustiva de géneros o un modelo listo para producción.
- Subir al repositorio canciones protegidas por derechos de autor, credenciales de Edge Impulse o datos personales sin autorización.
- Copiar literalmente los scripts del PDF: deben reescribirse de forma segura y verificable durante la implementación.

## Assumptions

- Se usarán dos proyectos separados de Edge Impulse, uno para audio y otro para acelerómetro. Esto simplifica los distintos muestreos y hace clara la comparación de tres iteraciones por sensor.
- Los géneros confirmados para esta entrega son `salsa`, `rock` y `reggaeton`, con dos canciones y una grabación de movimiento sincronizada por canción. Todavía no existe una clase de rechazo (`other_or_noise`/`idle_or_other`).
- El smartphone dispone de micrófono, acelerómetro y navegador moderno. Edge Impulse permite adquirir datos de esos sensores y ejecutar el modelo localmente desde el navegador mediante WebAssembly: [Mobile phone](https://docs.edgeimpulse.com/hardware/devices/mobile-phone).
- Para esta base se usa el formato indicado por el script del enunciado: WAV mono PCM de 16 bits a 44.1 kHz. Se mantiene idéntico en las 110 muestras.
- Las capturas de Physics Toolbox tienen una cadencia nominal observada de 100 Hz. Los segmentos se remuestrean a 100 Hz y se exportan como `timestamp,accX,accY,accZ`.
- Audio y movimiento arrancaron simultáneamente. Cada par preparado utiliza el mismo `start_seconds`; el final aprovechable queda limitado por el CSV y por sus intervalos de timestamps confiables.
- La base final usa todas las ventanas seguras no solapadas disponibles, seleccionadas con semilla 42. El split se realiza 80/20 por fuente con redondeo; audio y movimiento comparten el mismo split. Por decisión del usuario, se acepta el desbalance resultante entre géneros.
- La cantidad de datos inicial seguirá los órdenes de magnitud recomendados por los tutoriales actuales de Edge Impulse: alrededor de cinco minutos por clase de audio y tres minutos por clase de movimiento, con diversidad de fuentes y condiciones: [Sound recognition](https://docs.edgeimpulse.com/tutorials/end-to-end/sound-recognition) y [Motion recognition](https://docs.edgeimpulse.com/tutorials/end-to-end/motion-recognition).
- La clase que se intenta predecir en el acelerómetro es el género que se está bailando, no un paso de baile concreto. Esto se debe explicar porque el movimiento puede depender más de la persona, intensidad o ubicación del teléfono que del género.

## Open Questions

- Confirmar los géneros definitivos antes de la primera grabación; se recomiendan tres para mantener el alcance manejable.
- Confirmar modelo y sistema operativo del smartphone, y verificar qué frecuencias ofrece su acelerómetro.
- Definir una ubicación reproducible del teléfono: bolsillo delantero, cintura o mano. La recomendación es bolsillo delantero o cintura por seguridad y repetibilidad.
- Confirmar cuántas personas pueden aportar movimientos. Dos personas es el mínimo recomendado para medir generalización; si solo participa una, separar sesiones y días.
- Confirmar con el docente si las evidencias o capturas pueden anexarse fuera de la página. Mientras tanto, conservar toda la evidencia y preparar una síntesis autosuficiente de una página.

## Analysis Of The Brief

- La creación de datos no es opcional: es uno de los resultados de aprendizaje y precede al entrenamiento.
- Se necesitan dos conjuntos de datos y dos flujos de procesamiento distintos, no un único archivo con ambas señales.
- “Tres iteraciones” significa tres configuraciones de audio y tres de acelerómetro. Cada corrida debe registrar qué cambió, qué permaneció fijo y por qué.
- El resultado de validación de Edge Impulse no basta. El PDF exige pruebas con segmentos reservados y pruebas continuas en el smartphone.
- La evaluación premia el razonamiento: no basta mostrar accuracy; hay que justificar ventanas, filtros, red, hiperparámetros, arquitectura y protocolo de validación continua.
- El sistema desarrollado es híbrido durante el ciclo de vida: Edge Impulse Studio en la nube para gestión/entrenamiento y el smartphone como endpoint o dispositivo de borde para inferencia local. El diagrama final debe distinguir esas dos fases.
- Existe una contradicción en el script del PDF: `duracion_segmento = 500` representa 0.5 s, mientras el comentario y el mensaje final dicen 5 s. La implementación debe usar una configuración explícita y, si se eligen cinco segundos, fijar `5000` ms.
- El script de ejemplo elimina WAV de entrada y borra completamente `dataout`. La versión de trabajo no debe borrar datos originales ni sobrescribir salidas sin una opción explícita.
- El ejemplo de ruido blanco no debe considerarse una clase negativa suficiente. La clase de rechazo debe contener principalmente audio real de silencio, conversación, ruido ambiente y música fuera de las clases; el ruido sintético solo puede ser una fracción documentada.
- El pedido de “todos los resultados” y el límite de una página se resuelven con un registro completo de experimentos más una tabla muy condensada en el entregable.

## Current Repo Context

- El repositorio todavía no tiene commits. El usuario autorizó trabajar en la rama actual sin crear una rama porque no existe una historia desde la cual ramificar.
- Los WAV/CSV originales permanecen intactos bajo `data/`; los resultados reproducibles están bajo `data_preparada/`.
- La estructura implementada para esta fase es:

```text
config/
  dataset.json
data/
  <genero>/*.wav
  <genero>/*.csv
data_preparada/
  audio/<genero>/*.wav
  acelerometro/<genero>/*.csv
  manifest.csv
  quality_report.json
  README.md
scripts/
  prepare_activity_data.py
  prepare_audio.py
  prepare_accelerometer.py
  validate_dataset.py
tests/
experiments/
  audio-runs.csv
  accelerometer-runs.csv
  continuous-tests.csv
docs/
  evidence/            # capturas y exportaciones seleccionadas
deliverables/
```

## Backend/API Integration

- No se requiere backend propio, autenticación propia ni base de datos.
- Edge Impulse es el servicio externo de adquisición, entrenamiento, prueba y despliegue. Crear un proyecto por modalidad y conectar el teléfono desde `Devices > Connect a new device > Mobile phone`.
- La carga de acelerómetro puede hacerse directamente desde el teléfono o con CSV Wizard. El asistente permite declarar series temporales, timestamp, columnas de señal, etiquetas y longitud de cada muestra: [CSV Wizard](https://docs.edgeimpulse.com/studio/projects/data-acquisition/csv-wizard).
- Para el primer ciclo se prefiere carga manual controlada. Automatizar con CLI/API solo si el volumen vuelve el proceso repetitivo.
- Las claves o tokens de Edge Impulse, si después se usa CLI/API, deben permanecer en variables de entorno y fuera de Git.

## Data Model And Persistence

- No hay migraciones ni base de datos. La trazabilidad se conserva mediante archivos de manifiesto versionables.
- `sources.csv` debe incluir como mínimo:

```text
source_id,modality,label,participant_or_artist,session_or_song,recorded_at,device,placement,source_path,split,notes
```

- `segments.csv` debe incluir como mínimo:

```text
segment_id,source_id,label,start_ms,duration_ms,sample_rate,channels,split,output_path,checksum
```

- Separar `train` y `test` por `source_id` antes de segmentar:
  - Audio: una misma canción nunca aparece en ambos conjuntos, aunque se hayan extraído ventanas diferentes.
  - Acelerómetro: una misma toma continua nunca aparece en ambos conjuntos. Idealmente el test contiene una persona o sesión no vista.
- Aplicar solapamiento únicamente dentro de cada partición. Nunca crear primero todos los fragmentos y luego repartirlos al azar.
- Mantener balance por clase, canción/sesión y participante. Evitar que una sola canción o una sola persona genere la mayoría de ejemplos.
- Propuesta de división: reservar 20% de canciones y sesiones completas para `test`; usar el resto como `training` en Edge Impulse, que genera su validación interna. La selección final debe dar prioridad al test reservado, aunque se reporte también la validación requerida por la actividad.
- Los medios crudos y procesados permanecen locales o en almacenamiento autorizado. Git conserva manifiestos, configuración, scripts y evidencia liviana.

## Recommended Data Protocol

### Audio

1. Elegir al menos 8 a 10 canciones distintas por género, de varios artistas y producciones.
2. Reunir al menos cinco minutos útiles por clase después del recorte; balancear la duración entre clases.
3. Evitar intros silenciosas, anuncios, duplicados, remixes de la misma grabación y fragmentos con etiqueta dudosa.
4. Convertir todas las fuentes a WAV mono, PCM 16-bit y una única frecuencia de muestreo.
5. Dividir por canción y después extraer ventanas. Punto de partida recomendado: 5 s por muestra, sin solapamiento en los archivos exportados; el solapamiento para entrenamiento se controla en `Window increase` dentro de Edge Impulse.
6. Crear `other_or_noise` con condiciones reales y diversas. No sustituirla por tres archivos idénticos de ruido blanco.
7. Verificar duración, frecuencia, canales, amplitud, etiqueta, duplicados y ausencia de clipping antes de cargar.

### Acelerómetro

1. Fijar teléfono, app, unidades, frecuencia y ubicación del dispositivo antes de recolectar.
2. Grabar tomas continuas de aproximadamente 10 s; la documentación de Edge Impulse recomienda movimiento continuo porque luego se divide en ventanas.
3. Acumular al menos tres minutos por clase, repartidos entre personas, sesiones, velocidades y canciones.
4. Incluir `idle_or_other`: quietud, caminar o movimientos no asociados a los géneros objetivo.
5. Mantener `timestamp,x,y,z`; documentar si los valores están en `g` o `m/s²` y no mezclar unidades.
6. Revisar frecuencia efectiva, timestamps monótonos, huecos, saturación y valores faltantes; remuestrear de manera reproducible si la app entrega intervalos irregulares.
7. Importar un CSV piloto con CSV Wizard y descargar su configuración JSON antes de procesar el resto.

## Experimental Design

### Reglas comunes

- Duplicar/versionar el experimento antes de cada cambio.
- Cambiar un grupo lógico de variables por iteración; conservar las demás para poder atribuir el resultado.
- Registrar semilla, ventana, incremento, bloque DSP, todos sus parámetros, arquitectura de la red, epochs, learning rate, tamaño del conjunto, augmentation, precisión de modelo (`float32` o `int8`), accuracy, macro-F1 calculado, matriz de confusión, latencia, RAM y tamaño/flash.
- Inspeccionar Feature Explorer y ejemplos mal clasificados antes de ajustar parámetros.
- Elegir el ganador con el test reservado y el comportamiento continuo, no solo por accuracy de validación.

### Tres iteraciones de audio

| Corrida | Cambio controlado | Configuración inicial sugerida | Pregunta que responde |
|---|---|---|---|
| A1: baseline | Ninguno; referencia reproducible | Ventana 5 s, incremento 1 s, Audio MFE con defaults registrados, red Keras por defecto | ¿Qué logra el pipeline estándar? |
| A2: DSP/ventana | Ventana y parámetros MFE | Probar ventana 3 s o 5 s según estabilidad; usar DSP Autotuner o ajustar frame length/stride, FFT en potencia de 2, bandas y noise floor con evidencia del espectrograma | ¿Mejora la separación espectral sin aumentar demasiado la latencia? |
| A3: red/optimización | Arquitectura y regularización sobre el mejor DSP | Comparar una red más compacta o regularizada; documentar capas, neuronas/filtros, dropout, epochs y learning rate; evaluar `float32` e `int8` sin cambiar el test | ¿Se conserva desempeño con menor costo y mejor generalización? |

MFE es un buen punto de partida para audio no vocal y expone frame length, stride, número de filtros, FFT, bandas y noise floor: [Audio MFE](https://docs.edgeimpulse.com/studio/projects/processing-blocks/blocks/audio-mfe). Si el Feature Explorer no separa los géneros, Spectrogram puede ser una alternativa explícita, pero debe contarse como el cambio principal de una corrida.

### Tres iteraciones de acelerómetro

| Corrida | Cambio controlado | Configuración inicial sugerida | Pregunta que responde |
|---|---|---|---|
| M1: baseline | Ninguno; referencia reproducible | Ventana 2 s, incremento 0.5 s, Spectral Analysis con parámetros registrados, red Keras por defecto | ¿Las frecuencias y amplitudes de movimiento separan las clases? |
| M2: ventana/filtro | Contexto temporal y filtrado | Comparar 2 s frente a 3 s; ajustar filtro y rango espectral a partir de las gráficas, manteniendo la red | ¿Más contexto o menos ruido mejora clases parecidas? |
| M3: robustez/red | Representación o arquitectura | Sobre el mejor DSP, añadir magnitud vectorial como variable reproducible o ajustar una red compacta/regularizada; probar orientación o participante no visto | ¿El modelo generaliza y reduce dependencia de la orientación/persona? |

El tutorial actual de movimiento usa Spectral Analysis y parte de ventanas de 2 s; también recomienda alrededor de tres minutos por clase y tomas continuas de unos 10 s: [Motion recognition](https://docs.edgeimpulse.com/tutorials/end-to-end/motion-recognition).

## Continuous-Inference Protocol

1. Congelar modelo, umbral y suavizado antes del ensayo final.
2. Comparar dos salidas: probabilidades crudas y una regla temporal reproducible, por ejemplo promedio móvil o voto mayoritario de las últimas cinco inferencias más un umbral de confianza.
3. Audio:
   - Crear una secuencia con canciones completamente no vistas, segmentos de 20 a 30 s, transiciones conocidas y bloques de `other_or_noise`.
   - Repetir con al menos dos niveles de volumen, dos distancias/orientaciones y una condición con ruido ambiente.
4. Acelerómetro:
   - Ejecutar bloques de baile de 20 a 30 s en orden aleatorio, con transiciones e intervalos `idle_or_other`.
   - Repetir por persona y sesión; mantener la ubicación principal y reservar una prueba de cambio de orientación como estrés.
5. Registrar la verdad-terreno con tiempos de inicio/fin y capturar la secuencia de predicciones o un video de pantalla con reloj visible.
6. Repetir cada escenario al menos tres veces sin ajustar el modelo entre repeticiones.
7. Reportar:
   - Accuracy y macro-F1 por ventana en la secuencia continua.
   - Precision/recall por género y matriz de confusión.
   - Retardo mediano desde una transición hasta una predicción estable correcta.
   - Tasa de cambios falsos de etiqueta por minuto.
   - Estabilidad: porcentaje del intervalo estable con la etiqueta correcta.
   - Cobertura: porcentaje de ventanas que superan el umbral; falsos positivos sobre `other`.
   - Latencia de inferencia, RAM y tamaño/flash estimados por Edge Impulse; el tiempo de inferencia debe ser menor que el incremento efectivo de ventana.
8. Explicar la posible diferencia entre test por segmentos y continuo: fronteras de ventana, transiciones, ruido, orientación, drift, correlación temporal y falta de ejemplos representativos.

Edge Impulse usa slices, FIFO y promediado para evitar huecos y reducir falsos positivos en audio continuo; estas decisiones justifican medir retardo y estabilidad además de accuracy: [Continuous audio sampling](https://docs.edgeimpulse.com/tutorials/topics/inference/sample-audio-continuously).

## Architecture And Fusion Answer

### Diagrama que debe producirse

```text
ENTRENAMIENTO
Canciones -> normalización/segmentación ---------+
                                                  +-> Edge Impulse Studio -> modelos/versiones
Baile -> acelerómetro x,y,z -> CSV/segmentación -+

INFERENCIA EN EL BORDE
Micrófono -> buffer/ventana -> MFE -> modelo audio -----+
                                                         +-> umbral/suavizado -> género/other
Acelerómetro -> buffer/ventana -> espectral -> modelo ---+
                    Smartphone: inferencia local en navegador/WebAssembly
```

- Topología: entrenamiento/gestión en cloud y clasificación en edge/endpoint sobre el smartphone.
- Ventajas del borde: menor latencia y ancho de banda, operación sin conexión, mejor privacidad y respuesta continua.
- Desventajas: límites de batería, temperatura, memoria y cómputo; menor facilidad para actualizar; variabilidad entre teléfonos.
- Alternativas comparables: inferencia cloud, un gateway cercano, o un microcontrolador dedicado. Comparar accuracy/macro-F1, latencia extremo a extremo, MB transmitidos por hora, RAM, tamaño del modelo, energía y disponibilidad sin red.

### Respuesta propuesta sobre ambos sensores

- Sí tiene sentido si audio y movimiento son simultáneos, están sincronizados y ambos aportan información complementaria.
- La opción de menor riesgo para esta actividad es fusión tardía: ejecutar los dos modelos y combinar probabilidades con pesos o usar uno para rechazar predicciones poco confiables del otro.
- La fusión temprana requiere ventanas alineadas, etiquetas idénticas, normalización por modalidad y manejo de frecuencias muy diferentes (por ejemplo, 16 kHz frente a 50 Hz). Una arquitectura razonable usa una rama MFE/embedding para audio, una rama espectral para acelerómetro, concatena ambas representaciones y alimenta un clasificador final.
- Edge Impulse documenta que la fusión audio-acelerómetro mediante embeddings es avanzada y requiere preparar muestras multisensor, proyectos intermedios y bloques DSP personalizados: [Sensor fusion with embeddings](https://docs.edgeimpulse.com/tutorials/topics/feature-extraction/use-embeddings-sensor-fusion). Por eso se propone como evolución y no como requisito de las seis corridas base.
- La comparación justa debe enfrentar audio solo, acelerómetro solo y fusión usando exactamente los mismos intervalos de test; medir mejora en macro-F1 contra aumento de latencia, RAM, tamaño, energía y complejidad de adquisición.

## Implementation Tasks

1. [ ] Cerrar las decisiones experimentales mínimas.
   - Files: `config/dataset.json`, `data_preparada/README.md`
   - Notes: ya se confirmaron iPhone, tres géneros, dos canciones por género, 44.1 kHz, 100 Hz y ventanas de 5 s. La base final contiene todas las ventanas seguras no solapadas disponibles. Siguen pendientes pareja, clase de rechazo, ubicación exacta del teléfono, unidades del acelerómetro y derechos de uso de los audios.

2. [ ] Crear dos proyectos vacíos en Edge Impulse y conectar el smartphone.
   - Files: `data/README.md`
   - Notes: nombrar los proyectos `ritmoedge-audio` y `ritmoedge-motion`; probar permisos de micrófono/movimiento y anotar las frecuencias que ofrece el dispositivo.

3. [ ] Ejecutar un piloto corto de adquisición antes de construir la base completa.
   - Files: `data/manifests/sources.csv`, `docs/evidence/`
   - Notes: capturar 30 a 60 s por clase/modalidad, cargar un archivo de cada tipo y verificar formas de onda, ejes, etiquetas, unidades, duración y ejecución en el cliente móvil.

4. [x] Implementar preparación segura de audio.
   - Files: `scripts/prepare_audio.py`, `scripts/prepare_activity_data.py`, `config/dataset.json`, `tests/test_prepare_audio.py`
   - Notes: se generaron 110 WAV de exactamente 5 s, mono, PCM 16-bit y 44.1 kHz. Se usó semilla 42, se preservaron los originales, se corrigió la discrepancia `500`/`5000` ms y se registraron checksums SHA-256.

5. [x] Implementar preparación segura de acelerómetro.
   - Files: `scripts/prepare_accelerometer.py`, `tests/test_prepare_accelerometer.py`
   - Notes: se validaron los timestamps de Physics Toolbox, se excluyeron huecos/ráfagas corruptas y se remuestrearon 110 ventanas sincronizadas y no solapadas a 100 Hz, con 500 filas por CSV. La unidad física original todavía debe documentarse.

6. [x] Implementar el validador y cerrar la base de datos preparada.
   - Files: `scripts/validate_dataset.py`, `data_preparada/manifest.csv`, `data_preparada/quality_report.json`, `tests/test_validate_dataset.py`
   - Notes: valida formato y duración de cada WAV, 500 filas/timestamps/ejes de cada CSV, pares faltantes, IDs/inicios duplicados, no solapamiento y split 80/20 por fuente. Resultado: 110 pares; 46 reggaetón, 12 rock y 52 salsa; 88 Training y 22 Testing.

7. [ ] Cargar los conjuntos definitivos en Edge Impulse.
   - Files: `docs/evidence/`, `experiments/audio-runs.csv`, `experiments/accelerometer-runs.csv`
   - Notes: ambos conjuntos ya fueron cargados y verificados: `ritmoedge-audio` (ID 1083774) y `ritmoedge-motion` (ID 1083779), cada uno con 88 Training, 22 Testing, ninguna muestra sin etiqueta y cero fallos. Los CSV fueron reconocidos directamente a 100 Hz con `accX,accY,accZ`, por lo que no requirieron CSV Wizard. Falta tomar capturas de distribución, Feature Explorer y ejemplos por clase.

8. [ ] Ejecutar A1-A3 con control de cambios.
   - Files: `experiments/audio-runs.csv`, `docs/evidence/`
   - Notes: versionar cada corrida, registrar configuración completa, validación, test, matriz de confusión y costo on-device. No seleccionar por validation accuracy solamente.

9. [ ] Ejecutar M1-M3 con control de cambios.
   - Files: `experiments/accelerometer-runs.csv`, `docs/evidence/`
   - Notes: repetir la misma disciplina; incluir al menos una evaluación por persona/sesión u orientación no vista.

10. [ ] Desplegar los dos ganadores en el smartphone y ejecutar el protocolo continuo.
    - Files: `experiments/continuous-tests.csv`, `docs/evidence/`
    - Notes: usar `Switch to classification mode`; fijar umbral/suavizado; medir desempeño crudo y suavizado con verdad-terreno y tres repeticiones.

11. [ ] Construir el diagrama y el entregable de una página.
    - Files: `deliverables/ritmoedge-actividad-1.docx`, `docs/evidence/`
    - Notes: usar una página apaisada o dos columnas: diagrama/arquitectura; protocolo y métricas continuas; tabla compacta de seis corridas; propuesta de fusión. Incluir los números obtenidos, no afirmaciones genéricas.

12. [ ] Aplicar literalmente la lista de chequeo del PDF antes de entregar.
    - Files: `deliverables/ritmoedge-actividad-1.docx`
    - Notes: comprobar los cuatro criterios, límite de una página, legibilidad y coherencia entre la corrida declarada ganadora y las tablas de evidencia.

## Tests And Scenarios

- Unit tests:
  - Audio de duración menor que la ventana debe rechazarse con un mensaje claro.
  - Conversión debe producir frecuencia, canal, ancho de muestra y duración configurados.
  - Segmentación con una misma semilla debe ser reproducible y no salir de los límites.
  - CSV debe rechazar timestamps no monótonos, ejes faltantes, NaN y unidades desconocidas.
  - El validador debe detectar `source_id` compartido entre train/test y duplicados por checksum.
- Integration tests:
  - Ejecutar el pipeline sobre dos audios pequeños y dos CSV sintéticos; producir manifiestos consistentes sin modificar las entradas.
  - Importar al menos un WAV y un CSV piloto en Edge Impulse antes de procesar el corpus completo.
- UI/E2E scenarios:
  - Smartphone conectado, permisos concedidos, adquisición visible y clasificación local activa incluso al desconectar la red después de cargar el modelo.
  - Probar audio continuo, baile continuo, transición entre clases, clase `other`, volumen bajo y cambio de orientación.
- Regression scenarios:
  - Volver a ejecutar no borra datos crudos ni cambia splits existentes.
  - Ninguna mejora de una corrida cambia inadvertidamente el conjunto de test.
  - El modelo ganador mantiene latencia menor que el paso de inferencia y no empeora de forma desproporcionada en `int8`.

## Validation Commands

Comandos implementados para reproducir y validar esta fase:

```bash
python3 -m unittest discover -s tests -v
python3 -m scripts.prepare_activity_data --config config/dataset.json
python3 -c 'import csv; from collections import Counter; from pathlib import Path; from scripts.validate_dataset import validate_prepared_dataset; root=Path("data_preparada"); rows=list(csv.DictReader((root / "manifest.csv").open())); expected=dict(Counter(row["source_id"] for row in rows)); print(validate_prepared_dataset(root, duration_seconds=5, audio_rate_hz=44100, motion_rate_hz=100, segments_per_song=None, expected_segments_by_source=expected, test_fraction=.2, require_non_overlapping=True, require_balanced_labels=False))'
```

Validaciones manuales obligatorias:

```text
Edge Impulse > Data acquisition: etiquetas, balance, Training/Testing y formas de onda
Edge Impulse > Feature explorer: separación de clases y posibles etiquetas erróneas
Edge Impulse > Model testing: accuracy, matriz de confusión y test reservado
Edge Impulse > Deployment / Mobile client: latencia, RAM/tamaño y clasificación continua
```

## Risks And Rollback

- Risk: fuga de datos al repartir fragmentos de la misma canción o toma entre entrenamiento y prueba.
  Mitigation: asignar split por `source_id` antes de segmentar y validarlo automáticamente.
  Rollback: descartar los resultados contaminados, reconstruir manifiestos y repetir las seis corridas con el split corregido.
- Risk: el acelerómetro aprende a reconocer persona, ubicación del teléfono o intensidad en lugar del género.
  Mitigation: diversidad de participantes/sesiones, posición controlada y test por grupo no visto.
  Rollback: reducir clases ambiguas o recolectar datos balanceados adicionales sin tocar el test final.
- Risk: los géneros tienen fronteras musicales ambiguas o las canciones son demasiado similares.
  Mitigation: seleccionar géneros contrastantes y documentar criterios de etiquetado antes de recolectar.
  Rollback: relabeling solo con regla escrita y luego regenerar todas las particiones/resultados.
- Risk: la clase negativa sintética produce buenos números pero falla en el mundo real.
  Mitigation: usar principalmente condiciones reales y reservar ruido sintético como augmentación menor.
  Rollback: reemplazarla por capturas reales y reentrenar.
- Risk: permisos o sensores del navegador móvil fallan.
  Mitigation: ejecutar el piloto en la primera sesión; en Android revisar permisos de Motion sensors. Physics Toolbox + CSV es el respaldo para acelerómetro.
  Rollback: adquirir offline y cargar por CSV/WAV manteniendo el smartphone como objetivo de inferencia si es compatible.
- Risk: scripts del PDF eliminan o sobrescriben datos.
  Mitigation: entradas de solo lectura, `--dry-run`, directorios de salida versionados y sin borrado por defecto.
  Rollback: conservar siempre originales y regenerar procesados desde manifiestos.
- Risk: no cabe evidencia suficiente en una página.
  Mitigation: tabla de seis filas, diagrama compacto y cifras clave; guardar evidencia completa por separado.
  Rollback: reducir texto narrativo, no las métricas ni justificaciones esenciales, y confirmar la política de anexos.

## First Working Session

Objetivo de la primera sesión, antes de escribir scripts extensos:

1. Elegir géneros, clase de rechazo y ubicación del teléfono.
2. Crear los dos proyectos de Edge Impulse y conectar el móvil.
3. Grabar un piloto de 30 a 60 s por clase para audio y movimiento.
4. Importar un WAV y un CSV; verificar frecuencia, duración, ejes, etiquetas y permisos.
5. Entrenar un baseline diminuto solo como prueba técnica, no como resultado final.
6. Cerrar `dataset.yaml` y el formato de manifiestos con lo aprendido.
7. Solo entonces recolectar el corpus completo.

## Handoff Notes

- El corpus final prioriza usar toda la información segura sobre el balance: 46 muestras de reggaetón, 12 de rock y 52 de salsa. Este desbalance debe considerarse al interpretar la matriz de confusión y macro-F1.
- El split 80/20 por fuente ya está congelado en `manifest.csv`. No volver a repartir los archivos desde Edge Impulse.
- No implementar los seis modelos antes de aprobar el piloto: cambiar formato o frecuencia después obligaría a repetir la adquisición.
- La primera prioridad de código es el manifiesto y el validador, no la red neuronal.
- Conservar el conjunto de test congelado desde el principio y no usarlo para ajustar hiperparámetros.
- Tomar captura de cada configuración antes de modificarla; Edge Impulse puede cambiar defaults y el informe debe citar los valores realmente usados.
- En el entregable, distinguir claramente `validation`, `model testing` y prueba `continuous/on-device`.
- Para la cuarta pregunta, presentar la fusión tardía como alternativa inmediata y la fusión por embeddings como evolución más completa, señalando sus costos de sincronización y cómputo.
