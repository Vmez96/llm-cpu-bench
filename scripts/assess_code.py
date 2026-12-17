#!/usr/bin/env python3
"""Evalúa la respuesta 'codigo' de cada modelo sin ejecutar código arbitrario.

1. Extrae el bloque de código de la respuesta.
2. Lo valida con ast: solo se permite importar ipaddress, definir funciones y usar llamadas de una lista cerrada.
3. Si pasa, lo ejecuta en un proceso aislado (python -I) con límite de 3 s, junto con aserciones de prueba.
"""
import ast
import json
import re
import subprocess
import sys
from pathlib import Path

ALLOWED_CALLS = {"IPv4Address", "ipaddress.IPv4Address", "isinstance", "str", "validas.append", "resultado.append"}
TEST = """
assert ipv4_validas(['192.168.1.1', '8.8.8.8', 'bad', '256.1.1.1', '::1']) == ['192.168.1.1', '8.8.8.8']
assert ipv4_validas([]) == []
print('PASS')
"""


def check(code):
    tree = ast.parse(code)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import) and [a.name for a in node.names] != ["ipaddress"]:
            raise ValueError("Import no permitido")
        if isinstance(node, ast.ImportFrom) and node.module != "ipaddress":
            raise ValueError("Import no permitido")
        if isinstance(node, ast.Call) and ast.unparse(node.func) not in ALLOWED_CALLS:
            raise ValueError("Llamada no permitida: " + ast.unparse(node.func))
    if any(not isinstance(n, (ast.Import, ast.ImportFrom, ast.FunctionDef)) for n in tree.body):
        raise ValueError("Sentencia de nivel superior no permitida")


def assess(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    result = {"model": data["model"], "error": data.get("error"),
              "speed": [{"prompt": b["n_prompt"], "gen": b["n_gen"], "tokens_s": round(b["avg_ts"], 2)} for b in data.get("bench", [])],
              "memory": data.get("vm_status")}
    for test in data.get("tests", []):
        if test["test"] != "codigo":
            continue
        content = test["response"]["choices"][0]["message"]["content"]
        match = re.search(r"```(?:python)?\s*(.*?)```", content, re.S)
        code = match.group(1) if match else content
        try:
            check(code)
            run = subprocess.run([sys.executable, "-I", "-c", code + TEST], capture_output=True, text=True, timeout=3)
            result["code_pass"] = run.returncode == 0
            result["code_detail"] = (run.stdout + run.stderr)[-700:]
        except Exception as exc:
            result["code_pass"] = False
            result["code_detail"] = str(exc)
    return result


if __name__ == "__main__":
    folder = Path(sys.argv[1] if len(sys.argv) > 1 else "results/raw")
    records = [assess(p) for p in sorted(folder.glob("*.gguf.json"))]
    out = folder.parent / "summary.json"
    out.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(records, ensure_ascii=False, indent=2))
