"""Download the pretrained model files ONCE, before the first run.

Usage (from the project folder):   python -m scripts.download_model

Only the files the app needs are downloaded (about 350 MB): the model
weights, its configuration and the image pre-processing settings. The
training checkpoints stored in the same Hugging Face repository are skipped.
Files are kept in the Hugging Face cache, so the app works offline afterwards.
"""
import json
import os

from huggingface_hub import snapshot_download

from app.config import Config

NEEDED_FILES = ["config.json", "preprocessor_config.json", "model.safetensors"]


def download_model(model_name: str) -> str:
    """Download the needed model files and return the local folder path."""
    return snapshot_download(model_name, allow_patterns=NEEDED_FILES)


if __name__ == "__main__":
    folder = download_model(Config.MODEL_NAME)
    with open(os.path.join(folder, "config.json"), encoding="utf-8") as file:
        labels = json.load(file)["id2label"]
    print(f"Model saved in: {folder}")
    print(f"Model labels:   {labels}")
    print(f"Label map used: {Config.MODEL_LABEL_MAP}")
