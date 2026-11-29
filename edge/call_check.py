"""Stream local PCM to Vosk and print rule categories, not transcripts."""

import argparse
import json
import re
import sys
from collections import deque
from pathlib import Path

RULE_FILE = Path(__file__).resolve().parents[1] / "site" / "rules.json"


def words(text):
    return re.findall(r"[a-z0-9']+", text.lower().replace("’", "'"))


def classify(text, rules):
    normalized = " ".join(words(text))
    padded = f" {normalized} "
    hits = []
    for rule in rules:
        if any(f" {phrase} " in padded for phrase in rule["phrases"]):
            hits.append(rule)
    return sum(rule["weight"] for rule in hits), hits


def report(text, rules, previous):
    score, hits = classify(text, rules)
    signature = tuple(rule["id"] for rule in hits)
    if signature and signature != previous:
        label = "PAUSE AND VERIFY" if score >= 3 else "CAUTION"
        reasons = ", ".join(rule["label"] for rule in hits)
        print(f"{label}: {reasons}", flush=True)
    return signature


def listen(recognizer, read, block_size, sample_rate, rules):
    history = deque(maxlen=12)
    previous = ()
    elapsed = 0.0
    segment_started = 0.0

    while chunk := read(block_size):
        elapsed += len(chunk) / (sample_rate * 2)  # mono signed 16-bit PCM
        while history and elapsed - history[0][0] > 20:
            history.popleft()
        if recognizer.AcceptWaveform(chunk):
            text = json.loads(recognizer.Result()).get("text", "")
            if text:
                history.append((elapsed, text[-350:]))
            partial = ""
            segment_started = elapsed
        else:
            partial = json.loads(recognizer.PartialResult()).get("partial", "")[-350:]
            if elapsed - segment_started >= 15:
                if partial:
                    history.append((elapsed, partial))
                partial = ""
                recognizer.Reset()
                segment_started = elapsed
        joined = " ".join([snippet for _, snippet in history] + [partial])
        previous = report(joined, rules, previous)
    text = json.loads(recognizer.FinalResult()).get("text", "")[-350:]
    report(" ".join([snippet for _, snippet in history] + [text]), rules, previous)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, default=Path("models/vosk-model-small-en-us-0.15"),
                        help="Unpacked local Vosk model folder")
    parser.add_argument("--device", type=int, help="Input number from --list-inputs")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--mic", action="store_true", help="Start the microphone with consent")
    mode.add_argument("--stdin-pcm", action="store_true", help="Read test audio: 16 kHz, s16le mono")
    mode.add_argument("--list-inputs", action="store_true", help="List microphone inputs")
    args = parser.parse_args()
    if args.list_inputs:
        import sounddevice as sd

        for number, device in enumerate(sd.query_devices()):
            if device["max_input_channels"]:
                print(f"{number}: {device['name']}")
        return
    if not args.model.is_dir():
        parser.error("Choose an unpacked local Vosk model directory")

    from vosk import KaldiRecognizer, Model, SetLogLevel

    SetLogLevel(-1)
    rules = json.loads(RULE_FILE.read_text())
    model = Model(str(args.model))
    try:
        if args.stdin_pcm:
            rate = 16000
            listen(KaldiRecognizer(model, rate), lambda n: sys.stdin.buffer.read(2 * n),
                   rate // 4, rate, rules)
        else:
            import sounddevice as sd

            mic_info = sd.query_devices(args.device, "input")
            rate = int(mic_info["default_samplerate"])
            block = rate // 4
            recognizer = KaldiRecognizer(model, rate)
            with sd.RawInputStream(device=args.device, samplerate=rate, blocksize=block,
                                   channels=1, dtype="int16") as stream:
                print(f"Listening locally on {mic_info['name']}. Ctrl+C to stop.", flush=True)

                def read(size):
                    data, overflowed = stream.read(size)
                    if overflowed:
                        print("Microphone overrun; some words may have been missed.", file=sys.stderr)
                    return bytes(data)

                listen(recognizer, read, block, rate, rules)
    except KeyboardInterrupt:
        print("\nStopped.", flush=True)


if __name__ == "__main__":
    main()
