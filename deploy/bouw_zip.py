"""Pack the code for Scaleway into deploy/functie.zip.

    python deploy/bouw_zip.py

Dependencies are fetched for Linux and Python 3.12 (Scaleway's machines), also when you run
this on a Mac.
"""
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "deploy" / "functie.zip"
PYTHON = "3.12"


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        build = Path(tmp)
        subprocess.run([
            sys.executable, "-m", "pip", "install", "--quiet", "--target", str(build / "package"),
            "--platform", "manylinux2014_x86_64", "--implementation", "cp", "--python-version", PYTHON,
            "--only-binary=:all:", "-r", str(ROOT / "deploy" / "requirements-functie.txt"),
        ], check=True)
        shutil.copytree(ROOT / "loopjespost", build / "loopjespost",
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        shutil.copy(ROOT / "deploy" / "handler.py", build / "handler.py")
        shutil.copy(ROOT / "merk.yaml", build / "merk.yaml")
        OUT.unlink(missing_ok=True)
        with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
            for path in sorted(build.rglob("*")):
                if path.is_file() and "__pycache__" not in path.parts:
                    z.write(path, path.relative_to(build))
    print(f"Klaar: {OUT} ({OUT.stat().st_size // 1024} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
