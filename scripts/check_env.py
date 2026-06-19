import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.startup_checks import executar_preflight, executar_verificacao_banco

if __name__ == "__main__":
    comando = sys.argv[1] if len(sys.argv) > 1 else "all"

    if comando == "preflight":
        raise SystemExit(executar_preflight())
    if comando == "database":
        raise SystemExit(executar_verificacao_banco())

    codigo = executar_preflight()
    if codigo != 0:
        raise SystemExit(codigo)
    raise SystemExit(executar_verificacao_banco())
