# Dataset de audio grabado

Creado exclusivamente a partir de los seis archivos M4A nuevos.

- 247 ventanas no solapadas de 5 s.
- WAV mono PCM 16-bit a 44100 Hz.
- Training: 199.
- Testing: 48.
- Reggaeton: 72.
- Rock: 93.
- Salsa: 82.
- El split es reproducible con semilla 42 y se calcula por grabación.
- Los audios originales y `data_preparada/` no fueron modificados.

## Edge Impulse

Este dataset reemplazó las 110 muestras anteriores del proyecto [`ritmoedge-audio`](https://studio.edgeimpulse.com/studio/1083774). Se cargaron 247/247 WAV sin fallos. La verificación remota confirmó 199 muestras Training, 48 Testing, 247 nombres únicos, ninguna muestra sin etiqueta, 44.1 kHz y 5 s por muestra.
