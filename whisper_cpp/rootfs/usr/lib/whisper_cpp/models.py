"""Which model to use, and its verified download. As a program: prints the path of the model file."""
import hashlib
import json
import logging
import subprocess
import sys
from pathlib import Path
from typing import NamedTuple

_LOGGER = logging.getLogger(__name__)
OPTIONS = Path("/data/options.json")
MODELS_DIR = Path("/data/models")
CUSTOM_DIR = Path("/config")


class Model(NamedTuple):
    url: str
    sha256: str
    min_audio_ctx: int  # 0: always the full 30 s window


def _german(size: str, file: str, sha256: str) -> Model:
    # Trained for a shortened window (ACFT), CC BY-NC-SA 4.0. A new training gets a new file name.
    return Model(f"https://huggingface.co/gitze/whisper-{size}-de-acft-ggml/resolve/main/{file}", sha256, 384)


def _original(file: str, sha256: str) -> Model:
    # OpenAI's models hallucinate with a shortened window
    return Model(f"https://huggingface.co/ggerganov/whisper.cpp/resolve/5359861c739e955e79d9a303bcbc70fb988958b1/{file}", sha256, 0)


MODELS = {
    "tuned-tiny-de": _german("tiny", "ggml-tiny-de-x5-acft-q8_0.bin", "50bbc76a8c0b01dd74a9b6c7d97836ab4bea3523278e3b1288859789292d2d15"),
    "tuned-base-de": _german("base", "ggml-base-de-x5-acft-q5_k.bin", "291fcf46f3fc0ef1b034521f3730d344839aab14b709259b9a532cb9599d1aa0"),
    "tuned-small-de": _german("small", "ggml-small-de-x5-acft-q5_k.bin", "04020822326bfaa5418e74c7a731f5e1f7da7251b3ed928a068ee9909f490c96"),
    "tuned-medium-de": _german("medium", "ggml-medium-de-x5-acft-q5_k.bin", "d4111ff17d6fd85484bde7f6c7177558dc28835188aa3516fa9f208a5a5a2bec"),
    "tuned-turbo-de": _german("large-v3-turbo", "ggml-large-v3-turbo-de-x5-acft-q5_k.bin", "1d73aaf919d7cc6c22d798dbd70e83d5ae5c353c919f15455f244f2bb8f011bb"),
    "original-tiny": _original("ggml-tiny-q8_0.bin", "c2085835d3f50733e2ff6e4b41ae8a2b8d8110461e18821b09a15c40c42d1cca"),
    "original-base": _original("ggml-base-q5_1.bin", "422f1ae452ade6f30a004d7e5c6a43195e4433bc370bf23fac9cc591f01a8898"),
    "original-small": _original("ggml-small-q5_1.bin", "ae85e4a935d7a567bd102fe55afc16bb595bdb618e11b2fc7591bc08120411bb"),
    "original-medium": _original("ggml-medium-q5_0.bin", "19fea4b380c3a618ec4723c3eef2eb785ffba0d0538cf43f8f235e7b3b34220f"),
    "original-turbo": _original("ggml-large-v3-turbo-q5_0.bin", "394221709cd5ad1f40c46e6031ca61bce88931e6e088c188294c6d5a55ffa7e2"),
    "original-large-v3": _original("ggml-large-v3-q5_0.bin", "d75795ecff3f83b5faa89d1900604ad8c780abd5739fae406de19f23ecd98ad1"),
}


def model_name(options: dict) -> str:
    """Resolve `auto`, refuse a German model for another language."""
    name, language = options["model"], options["language"]
    if name == "auto":
        return "tuned-medium-de" if language == "de" else "original-small"
    if name.endswith("-de") and language != "de":
        sys.exit(f"Model {name} only understands German, but the language is '{language}'. Choose another model or 'auto'.")
    return name


def min_audio_ctx(options: dict) -> int:
    name = model_name(options)
    return options.get("custom_audio_ctx") or 0 if name == "custom" else MODELS[name].min_audio_ctx


def _sha256(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def fetch(model: Model) -> Path:
    """Return the verified local file, download it when it is missing."""
    path = MODELS_DIR / model.url.rsplit("/", 1)[1]
    if path.exists():
        return path
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".part")
    # A complete .part would make curl fail on resume
    if not part.exists() or _sha256(part) != model.sha256:
        _LOGGER.info("Downloading %s", model.url)
        curl = ["curl", "-fsSL", "--retry", "5", "--retry-all-errors", "--connect-timeout", "20", "-C", "-", "-o", str(part), model.url]
        if (code := subprocess.run(curl, check=False).returncode) != 0:
            sys.exit(f"Download failed (curl error {code}). Check the internet connection and the free space, then start again.")
        if _sha256(part) != model.sha256:
            part.unlink()
            sys.exit("The downloaded model is damaged (wrong checksum) and was deleted. Start again.")
    part.rename(path)
    for old in MODELS_DIR.iterdir():
        if old != path:
            _LOGGER.info("Deleting unused model %s", old.name)
            old.unlink()
    return path


def model_path(options: dict) -> Path:
    name = model_name(options)
    if name != "custom":
        return fetch(MODELS[name])
    if not (file := options.get("custom_model")):
        sys.exit("Model 'custom' needs the option 'custom_model' (a file name).")
    if not (path := CUSTOM_DIR / file).is_file():
        sys.exit(f"{file} not found in the configuration folder of this app.")
    return path


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stderr)
    print(model_path(json.loads(OPTIONS.read_text())))
