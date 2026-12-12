"""Install the local voice engine dependencies and verify upstream voice assets."""
import hashlib
import subprocess
import sys
import urllib.request
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1"
ASSETS = {
    "kokoro-v1.0.onnx": (325505369, "beb0d1848dee9a49da392cc3df26958d46cfa35d321edf434f52949153f0df3a"),
    "voices-v1.0.bin": (28214398, "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d"),
}

def valid(path, size, digest):
    if not path.is_file() or path.stat().st_size != size:
        return False
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest() == digest

def main():
    if not ((3, 11) <= sys.version_info[:2] < (3, 14)):
        sys.exit("Use Python 3.11, 3.12, or 3.13. Python 3.12 is recommended.")
    environment = ROOT / ".venv"
    venv.EnvBuilder(with_pip=True).create(environment)
    python = environment / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
    subprocess.run([str(python), "-m", "pip", "install", "-r", str(ROOT / "requirements.txt")], check=True)
    assets = ROOT / "assets"
    assets.mkdir(exist_ok=True)
    for name, (size, digest) in ASSETS.items():
        path = assets / name
        if valid(path, size, digest):
            print(f"Verified existing asset: {name}")
            continue
        temp = path.with_suffix(path.suffix + ".part")
        try:
            print(f"Downloading {name}", flush=True)
            with urllib.request.urlopen(f"{BASE}/{name}", timeout=60) as response, temp.open("wb") as out:
                remaining = size
                while data := response.read(1024 * 1024):
                    remaining -= len(data)
                    if remaining < 0:
                        raise ValueError(f"Unexpected size: {name}")
                    out.write(data)
            if not valid(temp, size, digest):
                raise ValueError(f"Checksum or size mismatch: {name}")
            temp.replace(path)
        finally:
            temp.unlink(missing_ok=True)
    print("Suit Voice is ready. See README.md for playback and Rust integration.")

if __name__ == "__main__":
    main()
