#!/usr/bin/env python3
"""Mide modelos GGUF con llama-bench y prueba respuestas con un llama-server temporal.

Variables: LLAMA_BIN (carpeta de binarios), MODELS_DIR, OUT_DIR (por defecto results/raw),
THREADS (4), PORT (8091). El servidor temporal escucha solo en 127.0.0.1.
"""
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

BIN = Path(os.environ.get("LLAMA_BIN", "/opt/llama.cpp/build/bin"))
MODELS = Path(os.environ.get("MODELS_DIR", "/srv/models"))
OUT = Path(os.environ.get("OUT_DIR", Path(__file__).resolve().parents[1] / "results" / "raw"))
THREADS = os.environ.get("THREADS", "4")
PORT = int(os.environ.get("PORT", "8091"))
SYSTEM = "Responde en español con precisión y concisión. No inventes hechos."
PROMPTS = [
    ("ip", "Explica qué es una IP privada y en qué se diferencia de una pública. Máximo 3 frases."),
    ("diagnostico", "Un servidor Debian no tiene Internet. Indica cinco comandos de diagnóstico de solo lectura, en orden."),
    ("codigo", "Escribe una función Python ipv4_validas(cadenas) que devuelva solo las IPv4 válidas, usando ipaddress. Solo el código."),
    ("extraccion", "Extrae las tareas pendientes como lista: 'Revisar backup del lunes, cambiar tóner de la impresora y llamar al proveedor de Internet'."),
]


def wait_health(proc, seconds=90):
    for _ in range(seconds):
        if proc.poll() is not None:
            raise RuntimeError(f"llama-server terminó con código {proc.returncode}")
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{PORT}/health", timeout=2)
            return
        except OSError:
            time.sleep(1)
    raise RuntimeError("llama-server no respondió /health a tiempo")


def chat(prompt):
    body = {"messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}],
            "temperature": 0.2, "max_tokens": 280}
    req = urllib.request.Request(f"http://127.0.0.1:{PORT}/v1/chat/completions",
                                 data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    start = time.monotonic()
    with urllib.request.urlopen(req, timeout=180) as r:
        answer = json.load(r)
    return round(time.monotonic() - start, 3), answer


def run(name):
    model = MODELS / name
    out = OUT / f"{name}.json"
    if not model.is_file():
        print("SKIP, no existe:", model, flush=True)
        return
    if out.exists():
        print("SKIP, ya medido:", name, flush=True)
        return
    rec = {"model": name, "tests": []}
    try:
        bench = subprocess.run([str(BIN / "llama-bench"), "-m", str(model), "-t", THREADS, "-p", "256", "-n", "64",
                                "-r", "3", "-ngl", "0", "-o", "json"], capture_output=True, text=True, timeout=1800)
        if bench.returncode:
            raise RuntimeError("llama-bench falló: " + bench.stderr[-1500:])
        rec["bench"] = json.loads(bench.stdout)
        with open(OUT / f"{name}.server.log", "w") as log:
            proc = subprocess.Popen([str(BIN / "llama-server"), "-m", str(model), "--host", "127.0.0.1",
                                     "--port", str(PORT), "--ctx-size", "8192", "--parallel", "1", "-t", THREADS],
                                    stdout=log, stderr=subprocess.STDOUT)
            try:
                wait_health(proc)
                for label, prompt in PROMPTS:
                    seconds, answer = chat(prompt)
                    rec["tests"].append({"test": label, "seconds": seconds, "response": answer})
                    print(name, label, seconds, flush=True)
                status = Path(f"/proc/{proc.pid}/status")
                if status.exists():
                    rec["vm_status"] = [l.strip() for l in status.read_text().splitlines() if l.startswith(("VmRSS:", "VmHWM:"))]
            finally:
                proc.terminate()
                try:
                    proc.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
    except Exception as exc:  # se registra el error y se sigue con el siguiente modelo
        rec["error"] = str(exc)
        print(name, "ERROR", exc, flush=True)
    out.write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("Uso: bench_models.py MODELO.gguf [MODELO.gguf ...]")
    OUT.mkdir(parents=True, exist_ok=True)
    for model_name in sys.argv[1:]:
        run(model_name)
