"""Compare the same scripted utterances at 16 kHz and 8 kHz; save metrics only."""

import argparse
import csv
import subprocess
import sys
from pathlib import Path
from time import perf_counter

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "edge"))
from call_check import words
from tripwire import decode, make_recognizer, model_files

SCRIPTS = [
    "you must buy gift cards right now",
    "read me the code immediately",
    "keep this between us and send a wire transfer",
    "your jacket is at the front desk",
    "the pharmacy has your prescription ready for pickup",
    "this is the bank fraud desk please call the number on your card",
    "the delivery is downstairs at the front door",
    "your appointment is next tuesday please arrive ten minutes early",
]


def synthesize(text, rate):
    pcm = subprocess.check_output([
        "ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
        "-i", f"flite=voice=slt:text={text}", "-af", "apad=pad_dur=0.8",
        "-ar", str(rate), "-ac", "1", "-f", "s16le", "-",
    ])
    return np.frombuffer(pcm, dtype="<i2").astype("float32") / 32768


def edit_distance(reference, actual):
    last = list(range(len(actual) + 1))
    for i, expected in enumerate(reference, 1):
        row = [i]
        for j, observed in enumerate(actual, 1):
            row.append(min(last[j] + 1, row[j - 1] + 1, last[j - 1] + (expected != observed)))
        last = row
    return last[-1]


def transcribe(recognizer, samples, rate):
    stream = recognizer.create_stream()
    step = rate // 10
    for start in range(0, len(samples), step):
        stream.accept_waveform(rate, samples[start:start + step])
        decode(recognizer, stream)
    stream.input_finished()
    return decode(recognizer, stream)


def measure(folder, mode, threads, clips, rate):
    recognizer = make_recognizer(folder, mode, threads)
    transcribe(recognizer, clips[0], rate)  # warm-up is not timed
    errors = total_words = 0
    elapsed = duration = 0.0
    for reference, samples in zip(SCRIPTS, clips):
        start = perf_counter()
        actual = transcribe(recognizer, samples, rate)
        elapsed += perf_counter() - start
        duration += len(samples) / rate
        expected = words(reference)
        errors += edit_distance(expected, words(actual))
        total_words += len(expected)
    size = sum(path.stat().st_size for path in model_files(folder, mode).values())
    return [mode, rate, threads, len(clips), round(duration, 2), size,
            round(elapsed / duration, 4), errors, total_words, round(100 * errors / total_words, 2)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--threads", type=int, choices=range(1, 17), default=2)
    parser.add_argument("--csv", type=Path, required=True)
    args = parser.parse_args()
    rows = []
    for rate in (16000, 8000):
        clips = [synthesize(text, rate) for text in SCRIPTS]
        for mode in ("fp32", "int8"):
            rows.append(measure(args.model, mode, args.threads, clips, rate))
    with args.csv.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["mode", "sample_rate_hz", "threads", "utterances", "audio_seconds",
                         "model_bytes", "real_time_factor", "word_errors", "reference_words", "wer_percent"])
        writer.writerows(rows)


if __name__ == "__main__":
    main()
