"""Unit tests for the AI detection service (FR-11..FR-16).

The real model is replaced by tiny fake functions, so these tests run in
milliseconds and do not need the model files.
"""
import pytest
from PIL import Image

from app.services.detector import (
    UNCERTAIN, AnalysisError, classify_confidence, predict_image, preprocess_image,
)

LABEL_MAP = {"Realism": "Real", "Deepfake": "Fake"}
THRESHOLD = 60.0


def fake_classifier(label: str, score: float):
    """Build a fake model that always answers with the given label/score."""
    def classify(_image):
        other = "Realism" if label == "Deepfake" else "Deepfake"
        return [{"label": label, "score": score}, {"label": other, "score": 1 - score}]
    return classify


@pytest.fixture
def image():
    return Image.new("RGB", (32, 32), "white")


# ---------- classify_confidence (FR-13, FR-15) ----------

def test_fr15_confidence_59_99_is_uncertain():
    assert classify_confidence("Fake", 59.99, THRESHOLD) == UNCERTAIN


def test_fr13_confidence_60_00_shows_model_label():
    assert classify_confidence("Fake", 60.00, THRESHOLD) == "Fake"
    assert classify_confidence("Real", 60.00, THRESHOLD) == "Real"


def test_fr13_fr15_extreme_values():
    assert classify_confidence("Real", 0.0, THRESHOLD) == UNCERTAIN
    assert classify_confidence("Real", 100.0, THRESHOLD) == "Real"


# ---------- predict_image (FR-11, FR-12, FR-16) ----------

def test_fr12_deepfake_label_maps_to_fake(image):
    result = predict_image(fake_classifier("Deepfake", 0.9312), image, LABEL_MAP)
    assert result.label == "Fake"
    assert result.confidence == 93.12


def test_fr12_realism_label_maps_to_real(image):
    result = predict_image(fake_classifier("Realism", 0.75), image, LABEL_MAP)
    assert result.label == "Real"
    assert result.confidence == 75.0


def test_fr12_highest_score_wins_even_if_not_first(image):
    unordered = lambda _img: [{"label": "Deepfake", "score": 0.2},
                              {"label": "Realism", "score": 0.8}]
    assert predict_image(unordered, image, LABEL_MAP).label == "Real"


def test_fr12_confidence_rounded_to_two_decimals(image):
    # 0.599996 -> 60.00 (rounded first), so it is displayed as Fake, not Uncertain
    result = predict_image(fake_classifier("Deepfake", 0.599996), image, LABEL_MAP)
    assert result.confidence == 60.0
    assert classify_confidence(result.label, result.confidence, THRESHOLD) == "Fake"


def test_fr16_model_not_loaded_raises(image):
    with pytest.raises(AnalysisError):
        predict_image(None, image, LABEL_MAP)


def test_fr16_model_crash_raises_analysis_error(image):
    def broken(_img):
        raise RuntimeError("out of memory")
    with pytest.raises(AnalysisError):
        predict_image(broken, image, LABEL_MAP)


def test_fr16_unknown_label_raises(image):
    with pytest.raises(AnalysisError):
        predict_image(fake_classifier("Cat", 0.99), image, LABEL_MAP)


def test_preprocess_converts_rgba_and_grayscale_to_rgb():
    assert preprocess_image(Image.new("RGBA", (8, 8))).mode == "RGB"
    assert preprocess_image(Image.new("L", (8, 8))).mode == "RGB"
