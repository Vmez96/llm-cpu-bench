# llm-cpu-bench

Evaluación y despliegue de modelos de lenguaje **locales en un PC sin GPU**: un Intel Core i5 de 4.ª generación (4 núcleos, AVX2) con 12 GB de RAM y Debian 13. Usa [llama.cpp](https://github.com/ggml-org/llama.cpp) y [Open WebUI](https://github.com/open-webui/open-webui).

## Problema

Se buscaba un asistente de IA para tareas de soporte TI sin enviar datos a la nube y sin comprar hardware. La duda era si un equipo de oficina reutilizado podía responder con una velocidad aceptable y qué modelo convenía.

## Qué hice

- Diagnostiqué el equipo antes de instalar: CPU, instrucciones, RAM, salud SMART del SSD y temperatura. Respaldé la configuración.
- Compilé llama.cpp para CPU y medí **6 modelos GGUF Q4_K_M** con `llama-bench` (3 repeticiones), con verificación SHA-256 de cada archivo.
- Hice preguntas de soporte reales a cada modelo y probé el código que generaba **sin ejecutar código arbitrario**: primero lo valida con `ast` contra una lista de importaciones y llamadas permitidas, y luego lo ejecuta aislado (`python -I`, con límite de tiempo).
- Dejé dos modelos como servicio `systemd` sin privilegios (`NoNewPrivileges`, `ProtectSystem=strict`, `UMask=0077`), con un router que carga un solo modelo a la vez. El servicio escucha solo en `127.0.0.1` y se publica mediante nginx con HTTPS.
- Corregí una falla de arranque tras reiniciar: nginx intentaba escuchar en una IP que DHCP aún no había asignado.

## Resultado

| Modelo (Q4_K_M) | Procesa prompt (tok/s) | Genera (tok/s) | RAM máx. (GiB) |
|---|---:|---:|---:|
| Qwen3.5 2B | 76.21 | 9.75 | 2.23 |
| SmolLM3 3B | 44.02 | 9.69 | 3.74 |
| Ministral 3 3B Instruct | 40.63 | 8.32 | 4.34 |
| Qwen3 4B Instruct 2507 | 33.57 | 6.42 | 5.25 |
| Qwen3.5 4B | 30.34 | 4.92 | 5.11 |

Condiciones: CPU con 4 hilos, prompt de 256 tokens, generación de 64 y 3 repeticiones. La RAM es el pico del proceso (`VmHWM`).

- Quedaron en uso un modelo **rápido** (2B, unas 10 tok/s) y uno de **calidad** (4B, unas 5 tok/s), que se pueden cambiar desde la interfaz.
- Ningún modelo pasó la prueba de código sin corrección. Por eso las respuestas se usan **con revisión humana** y no se ejecutan de forma automática.
- La muestra es exploratoria: una respuesta por tarea y modelo. No es un ranking estadístico.

## Contenido

| Ruta | Qué hace |
|---|---|
| `scripts/bench_models.py` | Por cada modelo: `llama-bench`, `llama-server` temporal en loopback, preguntas de prueba y uso de memoria. Guarda un JSON por modelo |
| `scripts/assess_code.py` | Revisa con `ast` el código generado por cada modelo y luego lo ejecuta aislado |
| `deploy/llama.service` | Unidad `systemd` reforzada de ejemplo |
| `deploy/models.ini.example` | Configuración del router de modelos de llama.cpp |
| `results/summary.md` | Resultados y observaciones de calidad |

## Uso

```bash
export LLAMA_BIN=/opt/llama.cpp/build/bin
export MODELS_DIR=/srv/models
python3 scripts/bench_models.py Qwen3.5-2B-Q4_K_M.gguf Qwen3.5-4B-Q4_K_M.gguf
python3 scripts/assess_code.py results/raw
```

No expongas `llama-server` ni Open WebUI directamente a Internet. Para administrar el equipo, usa SSH en la red local o una VPN.

## Tecnologías

Debian 13 · llama.cpp · GGUF · Open WebUI · systemd · nginx · Python

Autor: [Victor Manuel Meza León](https://www.vm3z.com) · Licencia MIT
