"""Download and verify VERITAS AI model weights during deployment."""

import hashlib
import io
import os
import urllib.request
import zipfile
from pathlib import Path

RELEASE_URL = (
    "https://github.com/vanshi2910yadav-coder/VERITAS-AI/"
    "releases/download/models-v1.0.0/veritas-models-v1.0.0.zip"
)

EXPECTED_ZIP_SHA256 = (
    "03BD87845F3719D775E8F83530ED57FB7DA5FCE3F2CAE6A6397DCE06267043B8"
)

EXPECTED_MODELS = {
    "deepfake_efficientnet_b2.bin": (
        93_167_278,
        "444EFD63DD3A312EE3515B608AC238C7B748C75A1E7D9CD3B9C19343694A2279",
    ),
    "imager_1_tiny_official.pth": (
        94_371_929,
        "80E01B0A5C180ED2391C5763ACCBC2B9B4821C5F12299F95B08FCBE09442BD8D",
    ),
}

ARTIFACT_DIR = (
    Path(__file__).resolve().parent
    / "app"
    / "ml"
    / "artifacts"
)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def install_retinaface_weights():
    destination = Path.home() / ".deepface" / "weights" / "retinaface.pth"
    destination.parent.mkdir(parents=True, exist_ok=True)

    if destination.is_file() and destination.stat().st_size > 100_000_000:
        print("RetinaFace weights already installed.")
        return

    url = (
        "https://github.com/serengil/deepface_models/"
        "releases/download/v1.0/retinaface.pth"
    )

    temporary = destination.with_suffix(".pth.tmp")
    print("Installing RetinaFace weights during deployment...")

    try:
        urllib.request.urlretrieve(url, temporary)

        if temporary.stat().st_size < 100_000_000:
            raise RuntimeError("RetinaFace weights download is incomplete.")

        os.replace(temporary, destination)
        print("RetinaFace weights installed.")
    finally:
        temporary.unlink(missing_ok=True)


def main() -> None:
    install_retinaface_weights()
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)

    print("Downloading VERITAS AI model release...")
    request = urllib.request.Request(
        RELEASE_URL,
        headers={"User-Agent": "VERITAS-AI-model-installer/1.0"},
    )

    with urllib.request.urlopen(request, timeout=180) as response:
        archive_data = response.read()

    actual_zip_hash = sha256(archive_data)
    if actual_zip_hash != EXPECTED_ZIP_SHA256:
        raise RuntimeError("Model ZIP SHA-256 verification failed.")

    print("ZIP checksum verified.")

    with zipfile.ZipFile(io.BytesIO(archive_data)) as archive:
        entries = {
            Path(info.filename).name: info
            for info in archive.infolist()
            if not info.is_dir()
        }

        if set(entries) != set(EXPECTED_MODELS):
            raise RuntimeError("Unexpected files in model archive.")

        for filename, (expected_size, expected_hash) in EXPECTED_MODELS.items():
            info = entries[filename]

            if info.file_size != expected_size:
                raise RuntimeError(f"Unexpected file size: {filename}")

            data = archive.read(info)

            if sha256(data) != expected_hash:
                raise RuntimeError(f"SHA-256 verification failed: {filename}")

            destination = ARTIFACT_DIR / filename
            temporary = destination.with_suffix(destination.suffix + ".tmp")

            try:
                temporary.write_bytes(data)
                os.replace(temporary, destination)
            finally:
                temporary.unlink(missing_ok=True)

            print(f"Verified and installed: {filename}")

    print("All VERITAS AI model weights are ready.")


if __name__ == "__main__":
    main()
