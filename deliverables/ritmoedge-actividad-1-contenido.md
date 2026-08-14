# Actividad 1 — Reconocimiento de género musical con Edge Impulse

**Integrantes:** ________________________________

**Sistema:** iPhone + Edge Impulse · **Clases:** reggaetón, rock y salsa · **Base inicial:** 110 muestras por modalidad (88 training / 22 testing)

## 1. Caracterización del sistema y arquitectura

Durante el entrenamiento se emplea una arquitectura híbrida: las canciones y los CSV de acelerómetro se segmentan, etiquetan y cargan a Edge Impulse Studio, donde se ejecutan el DSP, el entrenamiento y el versionamiento en la nube. En inferencia, el micrófono y el acelerómetro del iPhone alimentan ventanas deslizantes; MFE/CNN procesa audio y Spectral Analysis/DNN procesa movimiento. Los modelos INT8 se ejecutan localmente, por lo que el teléfono funciona como dispositivo **Edge/Endpoint**.

La inferencia en el borde reduce latencia, tráfico y exposición de audio/movimiento, y puede funcionar sin conexión. Sus desventajas son límites de batería, RAM, almacenamiento y actualización, además de variación entre micrófonos, frecuencia de muestreo, posición del teléfono y personas. Una alternativa cloud permite modelos mayores, pero aumenta latencia, ancho de banda y riesgo de privacidad; un gateway local ofrece un punto intermedio. Deben compararse accuracy/macro-F1, latencia extremo a extremo, RAM/Flash, energía y datos transmitidos.

## 2. Reconocimiento continuo

El desempeño continuo no fue igual al obtenido con segmentos. El mejor audio logró 99.1% de accuracy y F1 0.99 en testing, pero solo 18/36 ventanas (50%) en la ronda móvil reciente: rock 9/9, reggaetón 9/9 y salsa 0/18, con errores de alta confianza. El mejor modelo de movimiento obtuvo 64.5% y F1 0.80 en testing; en móvil, rock y salsa fueron estables, reggaetón fue confundido con salsa y se obtuvieron 17/25 aciertos entre predicciones con confianza ≥0.60 (68%; cobertura 25/33). La diferencia se explica por ruido, altavoz/micrófono, orientación, transiciones, muestreo móvil (audio 16 kHz; acelerómetro 62.5 Hz frente a 100 Hz de entrenamiento) y por un split optimista: hay fragmentos de una misma canción en training y testing.

Para una evaluación reproducible se propone: tres repeticiones aleatorias de 20–30 s por género y modalidad, posición/volumen documentados, verdad-terreno temporal, ventana cada 0.5 s, umbral fijo 0.60 y comparación de salida cruda frente a voto/promedio de cinco ventanas. Reportar accuracy y macro-F1 por ventana, precisión/recall por género, cobertura, estabilidad temporal, retardo hasta acierto estable y cambios falsos por minuto. Las canciones/sesiones deben separarse completamente entre training y test.

## 3. Iteraciones y optimización

| ID | Ventana y DSP | Red / cambio principal | Entrenamiento | Val. / Test / F1 test | Latencia; RAM; Flash | Justificación y hallazgo |
|---|---|---|---|---|---|---|
| A1 | 1 s/0.5 s; MFE40, FFT512, 44.1 kHz | CNN 8–16, dropout 0.25 | 100 ep; LR .005 | 98.6 / 97.5 / .98 | 335 ms; 24.5K; 31.8K | Línea base: MFE conserva energía espectral musical. |
| **A2*** | Igual A1 | CNN 16–32–64; dropout .25/.25/.30 | 100 ep; LR .003; B32 | **99.4 / 99.1 / .99** | 335 ms; 24.5K; 42.9K | Más capacidad y menor LR: mejor audio offline. |
| A3 | 1 s/0.5 s; MFE40, FFT256, 16 kHz | MobileNetV1 0.1 preentrenada | 50 ep; LR .001; B32 | 61.0 / 37.0 / .65 | 499 ms; 36.5K; 109.8K | La transferencia no se adaptó y aumentó el costo. |
| A4 | 1 s/0.5 s; MFCC13, FFT512 | CNN 8–16, dropout .25 | 100 ep; LR .005; B32 | 93.0 / 87.0 / .90 | **5 ms; 5.1K; 31.2K** | MFCC comprime mejor, con pérdida de accuracy. |
| M1 | 2 s/0.5 s; Spectral FFT16 | DNN 20–10 | 50 ep; LR .0005; B32; pesos | 63.7 / 55.8 / .66 | 1 ms; 1.4K; 15.1K | Línea base espectral para periodicidad del baile. |
| M2 | 3 s/0.5 s; Spectral FFT16 | DNN 20–10 | Igual M1 | **79.5** / 60.0 / .75 | 1 ms; 1.4K; 15.1K | Más contexto mejora la validación. |
| **M3*** | 3 s/0.5 s; Spectral FFT16 | DNN 32–16–8 | Igual M1 | 77.3 / **64.5 / .80** | 1 ms; 1.6K; 16.2K | Mejor generalización con costo mínimo adicional. |

`*` Modelo elegido para pruebas móviles. A2 es también el mejor por validación. En movimiento, M2 obtiene la mayor validación, pero se elige M3 por mejor testing/F1. El MobileNet y el desempeño continuo muestran que mayor complejidad o buen resultado segmentado no garantizan generalización.

## 4. Integración de audio y acelerómetro

Sí tiene sentido si ambas señales están sincronizadas, comparten etiqueta y aportan información complementaria. La opción más viable es **fusión tardía**: calibrar y combinar probabilidades `p = wₐp_audio + wₘp_movimiento`, dar más peso al sensor confiable y rechazar resultados cuando ambos discrepan o no superan el umbral. Requiere ventanas alineadas, frecuencias/unidades normalizadas, manejo de datos faltantes y evaluación audio solo vs. movimiento solo vs. fusión sobre los mismos intervalos. La fusión temprana —dos ramas DSP/embedding concatenadas y un clasificador final— puede aprender interacciones, pero demanda más datos sincronizados, RAM, cómputo y control de sobreajuste. La mejora en macro-F1 y estabilidad debe justificar el aumento de latencia, memoria y energía.
