"""AI benchmark for TC-SYS-04 (STS) and SDD 3.3.1.

Runs the SAME model, pre-processing and label map as the website on a locked
set of labelled images, then reports accuracy, false-positive rate and
false-negative rate. The 60% threshold is NOT used for these metrics and is
NOT tuned: the stored label (Real / Fake) is compared with the true label.

Folder layout (create it next to run.py):
    benchmark/real/   100 real images  (.jpg .jpeg .png)
    benchmark/fake/   100 fake images  (.jpg .jpeg .png)

Run from the project folder, with the virtual environment active:
    python scripts/benchmark.py

Outputs (written into the benchmark folder):
    manifest.csv   file, true label, SHA-256 of the file (the locked set)
    results.csv    file, true label, predicted label, confidence, status
    summary.txt    the numbers to copy into the STS
"""
import argparse
import csv
import hashlib
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PIL import Image  # noqa: E402

from app.config import Config  # noqa: E402
from app.services.detector import AnalysisError, load_model, predict_image  # noqa: E402

EXTENSIONS = {".jpg", ".jpeg", ".png"}
MIN_ACCURACY = 85.0
MAX_ERROR_RATE = 15.0


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def collect(folder: Path, true_label: str):
    if not folder.is_dir():
        sys.exit(f"Folder not found: {folder}")
    files = sorted(p for p in folder.iterdir() if p.suffix.lower() in EXTENSIONS)
    return [(p, true_label) for p in files]


def pct(part: int, whole: int) -> float:
    return round(100.0 * part / whole, 2) if whole else 0.0


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--dir", default=str(ROOT / "benchmark"),
                        help="benchmark folder with real/ and fake/ (default: ./benchmark)")
    args = parser.parse_args()
    base = Path(args.dir)

    items = collect(base / "real", "Real") + collect(base / "fake", "Fake")
    n_real = sum(1 for _, t in items if t == "Real")
    n_fake = len(items) - n_real
    print(f"Found {n_real} real and {n_fake} fake images.")
    if not items:
        sys.exit("No images found.")
    if (n_real, n_fake) != (100, 100):
        print("WARNING: the STS defines 100 Real + 100 Fake images.")

    print(f"Loading model {Config.MODEL_NAME} ...")
    classifier = load_model(Config.MODEL_NAME)
    if classifier is None:
        sys.exit("The model could not be loaded (check the internet connection).")

    manifest_rows, result_rows = [], []
    tp = tn = fp = fn = failed = uncertain = 0   # "positive" = Fake
    total_time = 0.0
    for index, (path, truth) in enumerate(items, 1):
        manifest_rows.append([path.name, truth, sha256(path)])
        status, predicted, confidence = "ok", "", ""
        try:
            with Image.open(path) as image:
                image.load()
                start = time.perf_counter()
                prediction = predict_image(classifier, image, Config.MODEL_LABEL_MAP)
                total_time += time.perf_counter() - start
            predicted, confidence = prediction.label, prediction.confidence
            if confidence < Config.CONFIDENCE_THRESHOLD:
                uncertain += 1
            if truth == "Fake":
                tp, fn = (tp + 1, fn) if predicted == "Fake" else (tp, fn + 1)
            else:
                tn, fp = (tn + 1, fp) if predicted == "Real" else (tn, fp + 1)
        except (AnalysisError, OSError) as exc:
            failed += 1
            status = f"failed: {exc}"
        result_rows.append([path.name, truth, predicted, confidence, status])
        if index % 20 == 0 or index == len(items):
            print(f"  {index}/{len(items)} done")

    processed = len(items) - failed
    correct = tp + tn
    accuracy = pct(correct, len(items))
    fpr = pct(fp, n_real)      # real images predicted Fake
    fnr = pct(fn, n_fake)      # fake images predicted Real
    avg_time = round(total_time / processed, 2) if processed else 0.0

    with open(base / "manifest.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["file", "true_label", "sha256"])
        writer.writerows(manifest_rows)
    with open(base / "results.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["file", "true_label", "predicted_label", "confidence", "status"])
        writer.writerows(result_rows)

    ok_accuracy = accuracy >= MIN_ACCURACY
    ok_fpr = fpr <= MAX_ERROR_RATE
    ok_fnr = fnr <= MAX_ERROR_RATE
    ok_failed = failed == 0
    verdict = "PASS" if (ok_accuracy and ok_fpr and ok_fnr and ok_failed) else "FAIL"
    lines = [
        f"Images: {len(items)} ({n_real} Real, {n_fake} Fake)",
        f"Correct: {correct}   Failed to process: {failed}",
        f"Confusion matrix (Fake = positive): TP={tp}  TN={tn}  FP={fp}  FN={fn}",
        f"Accuracy: {accuracy}%   (required >= {MIN_ACCURACY}%)  -> {'ok' if ok_accuracy else 'MISSED'}",
        f"False-positive rate (Real predicted Fake): {fpr}%   (required <= {MAX_ERROR_RATE}%)  -> {'ok' if ok_fpr else 'MISSED'}",
        f"False-negative rate (Fake predicted Real): {fnr}%   (required <= {MAX_ERROR_RATE}%)  -> {'ok' if ok_fnr else 'MISSED'}",
        f"Images that would display as Uncertain (< {Config.CONFIDENCE_THRESHOLD}%): {uncertain}",
        f"Average analysis time: {avg_time} s per image",
        f"Result: {verdict}",
    ]
    (base / "summary.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n" + "\n".join(lines))
    print(f"\nFiles written to: {base}")


if __name__ == "__main__":
    main()
