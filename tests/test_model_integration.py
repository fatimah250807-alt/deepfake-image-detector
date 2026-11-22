"""Integration test with the REAL Hugging Face model (slow).

Skipped by default. Run it on its own with:   pytest -m slow
It needs the model files (python -m scripts.download_model).
Checks FR-11/FR-12 with the real model and NFR-P1 (result within 10 seconds).
"""
import time

import pytest
from PIL import Image

from app.config import Config
from app.services.detector import load_model, predict_image


@pytest.mark.slow
def test_fr11_fr12_nfr_p1_real_model_returns_label_within_10_seconds():
    classifier = load_model(Config.MODEL_NAME)
    assert classifier is not None, "Model could not be loaded - run scripts/download_model.py"

    # A 1024x1024 gradient image stands in for an uploaded photo.
    image = Image.linear_gradient("L").resize((1024, 1024)).convert("RGB")

    start = time.perf_counter()
    prediction = predict_image(classifier, image, Config.MODEL_LABEL_MAP)
    elapsed = time.perf_counter() - start

    assert prediction.label in {"Real", "Fake"}
    assert 0.0 <= prediction.confidence <= 100.0
    assert elapsed < 10, f"Analysis took {elapsed:.1f} s (limit 10 s)"
