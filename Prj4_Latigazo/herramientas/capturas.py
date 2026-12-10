"""Capturas de la web (y de cualquier HTML) con Microsoft Edge sin ventana: no toca la pantalla de nadie.

Uso como módulo:  captura(url, ancho, alto, salida_png, escala=1)
Uso directo:      python capturas.py <url> <ancho> <alto> <salida.png> [escala]
La web tiene que estar servida (herramientas/servir.py). Para capturar una partida a medias sin tocar el guardado
del navegador, la web acepta ?demo=2:11 (papel 2, semana 11) y ?demo=resultado:2.
"""
import os
import shutil
import subprocess
import sys
import tempfile

EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"


def captura(url: str, ancho: int, alto: int, salida: str, escala: float = 1, espera_ms: int = 2500) -> str:
    perfil = tempfile.mkdtemp(prefix="edge_captura_")
    try:
        os.makedirs(os.path.dirname(os.path.abspath(salida)), exist_ok=True)
        subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
                        f"--user-data-dir={perfil}", f"--window-size={ancho},{alto}", f"--force-device-scale-factor={escala}",
                        f"--virtual-time-budget={espera_ms}", f"--screenshot={os.path.abspath(salida)}", url],
                       check=True, capture_output=True, timeout=120)
    finally:
        shutil.rmtree(perfil, ignore_errors=True)
    return salida


if __name__ == "__main__":
    url, ancho, alto, salida = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    escala = float(sys.argv[5]) if len(sys.argv) > 5 else 1
    print(captura(url, ancho, alto, salida, escala))
