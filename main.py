import subprocess
import sys
from pathlib import Path


if __name__ == "__main__":
    proje = Path(__file__).resolve().parent
    yorumlayici = proje / ".venv/Scripts/python.exe"
    if not yorumlayici.is_file():
        raise SystemExit("Python ortami bulunamadi. Once proje klasorunde uv sync --locked calistirin.")
    modul = "dsl_guvenlik.ornek_calistirma"
    komut = [str(yorumlayici), "-X", "utf8", "-m", modul]
    sonuc = subprocess.run(komut, cwd=proje, check=False)
    sys.exit(sonuc.returncode)
