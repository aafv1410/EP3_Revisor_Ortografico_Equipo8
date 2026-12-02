from pathlib import Path
from secrets import token_urlsafe

archivo = Path(__file__).resolve().parents[1] / ".env"
if archivo.exists():
    print("Ya existe .env. Se conserva la configuración.")
else:
    with archivo.open("x") as f:
        f.write(f"API_KEY={token_urlsafe(32)}\nLIMITE_POR_MINUTO=60\n")
    archivo.chmod(0o600)
    print("Configuración creada.")
