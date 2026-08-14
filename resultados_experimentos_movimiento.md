# Experimentos de clasificación de movimiento

Fecha de ejecución: 14 de agosto de 2026

Proyecto Edge Impulse: `ritmoedge-motion` (ID `1083779`)

## Datos y configuración común

- Señal: acelerómetro triaxial (`accX`, `accY`, `accZ`) a 100 Hz.
- Archivos fuente: 110 CSV de 5 segundos, etiquetados como `reggaeton`, `rock` y `salsa`.
- División por archivos: 88 para entrenamiento y 22 para prueba.
- Entrenamiento: 50 épocas, Adam, learning rate `0.0005`, batch size `32` y 20% de validación.
- Se activaron pesos automáticos de clase debido a que `rock` tiene menos muestras.
- Preprocesamiento: Spectral Analysis, FFT de 16 puntos y 39 características.
- Evaluación y perfilado: modelo cuantizado INT8.
- Avance de ventana: 500 ms para simular inferencia continua mediante ventana deslizante.

Los archivos CSV fuente no se solapan entre sí. Las ventanas internas de Edge Impulse sí se solapan intencionalmente, tal como recomienda el enunciado para reconocimiento continuo.

## Iteraciones

| Iteración | Cambio controlado | Ventana | Red | Ventanas train/test | Accuracy validación INT8 | Accuracy prueba INT8 | F1 ponderado prueba | AUC prueba | RAM / Flash |
|---|---|---:|---|---:|---:|---:|---:|---:|---:|
| M1 | Línea base | 2 s | 39-20-10-3 | 616 / 154 | 63.7% | 55.8% | 0.66 | 0.81 | 1.4 KB / 15.1 KB |
| M2 | Aumenta el contexto temporal | 3 s | 39-20-10-3 | 440 / 110 | 79.5% | 60.0% | 0.75 | 0.80 | 1.4 KB / 15.1 KB |
| M3 | Aumenta la capacidad de la red | 3 s | 39-32-16-8-3 | 440 / 110 | 77.3% | **64.5%** | **0.80** | **0.88** | 1.6 KB / 16.2 KB |

La latencia estimada por Edge Impulse para las tres iteraciones es de 1 ms en Cortex-M4F a 80 MHz.

## Interpretación

M2 muestra que una ventana de 3 segundos captura mejor el patrón temporal del baile que una ventana de 2 segundos. M3 conserva esa ventana y mejora el resultado de prueba al usar una red más profunda. Aunque su accuracy de validación es 2.2 puntos menor que M2, aumenta 4.5 puntos en prueba, eleva el F1 ponderado de 0.75 a 0.80 y el AUC de 0.80 a 0.88. Por ello, M3 es la mejor configuración de estas tres iteraciones.

El costo de M3 sigue siendo pequeño: aproximadamente 0.2 KB más de RAM y 1.1 KB más de Flash que la red base, sin aumento en la latencia estimada.

## Limitaciones y siguiente validación

- El conjunto de prueba contiene solo dos archivos fuente de `rock`; sus ventanas internas no sustituyen diversidad de grabaciones independientes.
- Las métricas por ventanas solapadas son útiles para comparar modelos, pero las ventanas vecinas están correlacionadas.
- Falta ejecutar y documentar una prueba continua con el iPhone usando M3. Debe reproducirse cada género durante un intervalo fijo y registrar predicción, confianza, estabilidad temporal y tiempo hasta una predicción correcta.
