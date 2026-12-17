# Resultados

Equipo: Intel Core i5-4460S (4C/4T, AVX2/FMA), 12 GB de RAM y SSD SATA, sin GPU. Debian 13.

## Velocidad

| Modelo (Q4_K_M) | Prompt 256 (tok/s) | Generación 64 (tok/s) | RAM máx. (GiB) |
|---|---:|---:|---:|
| Qwen3.5 2B | 76.21 | 9.75 | 2.23 |
| SmolLM3 3B | 44.02 | 9.69 | 3.74 |
| Ministral 3 3B Instruct | 40.63 | 8.32 | 4.34 |
| Qwen3 4B Instruct 2507 | 33.57 | 6.42 | 5.25 |
| Qwen3 4B (variante sin filtros) | 31.74 | 6.24 | 5.27 |
| Qwen3.5 4B | 30.34 | 4.92 | 5.11 |

## Calidad (muestra exploratoria)

- **Código:** ninguno pasó `ipv4_validas` sin corrección. Hubo tres tipos de fallo: olvidar `import ipaddress`, no filtrar las entradas inválidas y no capturar `ValueError`.
- **Qwen3.5 4B:** extrajo bien las tareas y propuso una corrección de SQL parametrizada útil. Elegido como modelo de **calidad**.
- **Qwen3.5 2B:** el más rápido y con el menor uso de memoria. Elegido como modelo **rápido**.
- **Variante sin filtros:** no mostró ventajas y llegó a conclusiones sin sustento al analizar registros. Queda descartada para producción.

## Decisión

Se usa un router con dos modelos y uno cargado a la vez. Las respuestas siempre pasan por revisión humana y el código generado no se ejecuta de forma automática.
