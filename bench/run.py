"""Run both Tripwire benchmarks and keep the results together."""

import argparse
import json
import platform
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DEFAULT_MODEL = ROOT / "models" / "sherpa-onnx-streaming-zipformer-en-2023-06-26"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="A new results directory")
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL)
    parser.add_argument("--threads", type=int, choices=range(1, 17), default=2)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a new results directory so previous measurements stay intact.")
    if not args.model.is_dir():
        parser.error("Model folder not found. Follow the model download in bench/README.md.")
    try:
        packages = {name: version(name) for name in ("sherpa-onnx", "numpy", "cryptography")}
    except PackageNotFoundError as error:
        parser.error(f"Missing {error.name}. Install both benchmark requirements files.")
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        parser.error("Install FFmpeg with the Flite audio filter.")
    filters = subprocess.check_output([ffmpeg, "-hide_banner", "-filters"], text=True)
    if not any("flite" in line.split()[:2] for line in filters.splitlines()):
        parser.error("This FFmpeg build does not include the Flite audio filter.")
    ffmpeg_version = subprocess.check_output([ffmpeg, "-version"], text=True).splitlines()[0]

    details = {
        "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "input": "eight fictional Flite utterances; fictional crypto event",
        "os": platform.system(),
        "os_release": platform.release(),
        "architecture": platform.machine(),
        "python": platform.python_version(),
        "packages": packages,
        "ffmpeg": ffmpeg_version,
        "recognizer_threads": args.threads,
        "crypto_rounds": 1000,
    }
    with TemporaryDirectory() as directory:
        scratch = Path(directory)
        subprocess.run([sys.executable, str(HERE / "speech.py"), "--model", str(args.model),
                        "--threads", str(args.threads), "--csv", str(scratch / "speech.csv")],
                       check=True)
        subprocess.run([sys.executable, str(HERE / "family_alert.py"), "--rounds", "1000",
                        "--csv", str(scratch / "crypto.csv")], check=True)
        args.output.mkdir(parents=True, exist_ok=False)
        for filename in ("speech.csv", "crypto.csv"):
            shutil.copyfile(scratch / filename, args.output / filename)
        (args.output / "run.json").write_text(json.dumps(details, indent=2) + "\n", encoding="utf-8")
    print(f"Results: {args.output}")


if __name__ == "__main__":
    main()
