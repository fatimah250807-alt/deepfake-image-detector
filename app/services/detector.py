"""AI detection service: everything related to the pretrained model.

Related requirements: FR-11, FR-12, FR-13, FR-15, FR-16, NFR-P2, NFR-M4.

The rest of the system only calls three functions:
    load_model()          - once, when the server starts
    predict_image()       - for every valid uploaded image
    classify_confidence() - decides what to DISPLAY (Real / Fake / Uncertain)
"""
import logging
import threading
from dataclasses import dataclass
from typing import Callable, Optional

from PIL import Image

logger = logging.getLogger(__name__)

# The Hugging Face pipeline is not documented as thread-safe, so only one
# image is analysed at a time. One analysis takes about 1 second on a CPU,
# so 5 users at once still get their results well within 10 s (NFR-P1, NFR-P3).
_model_lock = threading.Lock()

UNCERTAIN = "Uncertain"


class AnalysisError(Exception):
    """Raised when the model is missing or cannot analyse an image (FR-16)."""


@dataclass
class Prediction:
    """The model's answer for one image."""

    label: str          # "Real" or "Fake" (always binary, stored in the DB)
    confidence: float   # percentage between 0.00 and 100.00


def load_model(model_name: str) -> Optional[Callable]:
    """Load the pretrained image classifier ONCE at server start (NFR-P2).

    Returns the classifier, or None if it could not be loaded (for example,
    no internet on first run). The website keeps working without the model
    and shows "Analysis failed. Please try again" for uploads (NFR-R3).
    """
    try:
        from transformers import pipeline  # heavy import, only done here

        classifier = pipeline("image-classification", model=model_name, device=-1)  # -1 = CPU
        logger.info("Model '%s' loaded", model_name)
        return classifier
    except Exception:  # any failure here must not stop the website
        logger.exception("Could not load model '%s'", model_name)
        return None


def preprocess_image(image: Image.Image) -> Image.Image:
    """Convert the image to 3-channel RGB, the format the model expects.

    PNG files may have transparency (RGBA) or be grayscale. Resizing to the
    model's input size (224 x 224) is done by the pipeline's image processor.
    """
    return image.convert("RGB")


def predict_image(classifier: Optional[Callable], image: Image.Image,
                  label_map: dict[str, str]) -> Prediction:
    """Run the model on one image and return its Real/Fake label and confidence.

    FR-11 / FR-12. ``label_map`` translates model labels (e.g. "Deepfake")
    into our labels ("Fake"); it comes from config.MODEL_LABEL_MAP (NFR-M4).
    Raises AnalysisError on any failure, so the caller never shows a result
    that does not exist (FR-16).
    """
    if classifier is None:
        raise AnalysisError("Model is not loaded")
    try:
        with _model_lock:
            outputs = classifier(preprocess_image(image))
        best = max(outputs, key=lambda item: item["score"])  # highest score wins
    except Exception as exc:
        raise AnalysisError("Model failed to analyse the image") from exc

    label = label_map.get(best["label"])
    if label is None:
        raise AnalysisError(f"Unknown model label: {best['label']}")
    # Rounded to 2 decimals so it matches the DECIMAL(5,2) column exactly.
    confidence = round(float(best["score"]) * 100, 2)
    return Prediction(label=label, confidence=confidence)


def classify_confidence(label: str, confidence: float, threshold: float) -> str:
    """Return the label to DISPLAY for a scan (FR-13, FR-15).

    Below the threshold (60%) the display status is "Uncertain"; at or above
    it, the model's own label ("Real" or "Fake") is shown. The stored label
    in the database is never changed - "Uncertain" is display-only.

    Examples (threshold 60): 59.99 -> "Uncertain", 60.00 -> label.
    """
    return UNCERTAIN if confidence < threshold else label
