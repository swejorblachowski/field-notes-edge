"""Optional Zipformer experiment for Call Check."""

import argparse
import json
import sys
from collections import deque
from pathlib import Path

from call_check import RULE_FILE, classify

MODEL_TAG = "epoch-99-avg-1-chunk-16-left-128"
WINDOW = 35
CHUNK_SECONDS = 0.1


class Monitor:
    """Forget old lines and require two consecutive high readings to alert."""

    def __init__(self, rules):
        self.rules = rules
        self.lines = deque(maxlen=24)
        self.high = 0
        self.active = False

    def check(self, now, text, final=False):
        while self.lines and now - self.lines[0][0] >= WINDOW:
            self.lines.popleft()
        text = text[-500:]
        context = [line for _, line in self.lines] + [text]
        if final and text:
            self.lines.append((now, text))
        score, hits = classify(" ".join(context), self.rules)
        if score < 3:
            self.high = 0
        else:
            self.high += 1
        if score <= 1:
            self.active = False
        if self.high == 2 and not self.active:
            self.active = True
            return [rule["label"] for rule in hits]
        return []


def model_files(folder, precision):
    suffix = ".int8.onnx" if precision == "int8" else ".onnx"
    return {
        "tokens": folder / "tokens.txt",
        "encoder": folder / f"encoder-{MODEL_TAG}{suffix}",
        "decoder": folder / f"decoder-{MODEL_TAG}.onnx",
        "joiner": folder / f"joiner-{MODEL_TAG}{suffix}",
    }


def make_recognizer(folder, precision, threads):
    import sherpa_onnx

    files = model_files(folder, precision)
    for path in files.values():
        if not path.is_file():
            raise FileNotFoundError(path)
    return sherpa_onnx.OnlineRecognizer.from_transducer(
        **{name: str(path) for name, path in files.items()},
        num_threads=threads, sample_rate=16000, feature_dim=80,
        decoding_method="greedy_search", provider="cpu", enable_endpoint_detection=True,
    )


def decode(recognizer, stream):
    while recognizer.is_ready(stream):
        recognizer.decode_stream(stream)
    return recognizer.get_result(stream)


def listen(recognizer, chunks, rate, monitor, warn):
    stream = recognizer.create_stream()
    samples = 0
    segment_start = 0.0
    for block in chunks:
        samples += len(block)
        now = samples / rate
        stream.accept_waveform(rate, block)
        text = decode(recognizer, stream)
        final = recognizer.is_endpoint(stream) or now - segment_start >= 12
        reasons = monitor.check(now, text, final)
        if reasons:
            warn(reasons, now)
        if final:
            recognizer.reset(stream)
            segment_start = now
    stream.input_finished()
    reasons = monitor.check(samples / rate, decode(recognizer, stream), final=True)
    if reasons:
        warn(reasons, samples / rate)


def stdin_blocks():
    import numpy as np

    while data := sys.stdin.buffer.read(3200):
        yield np.frombuffer(data[:len(data) // 2 * 2], dtype="<i2").astype("float32") / 32768


def warning(reasons, _):
    print("\nTHIS CALL MAY BE A SCAM", flush=True)
    print("Why: " + ", ".join(reasons), flush=True)
    print("Don't send money or share a code. Hang up and call a number you trust.", flush=True)


def listen_to_mic(recognizer, monitor, device):
    import sounddevice as sd

    info = sd.query_devices(device, "input")
    rate = int(info["default_samplerate"])
    block_size = round(rate * CHUNK_SECONDS)

    with sd.InputStream(device=device, channels=1, samplerate=rate,
                        blocksize=block_size, dtype="float32") as mic:
        print(f"Listening locally on {info['name']}. Ctrl+C stops. Audio is not saved.",
              flush=True)

        def microphone_blocks():
            while True:
                samples, overflow = mic.read(block_size)
                if overflow:
                    print("Microphone overrun; part of the call was missed.", file=sys.stderr)
                yield samples[:, 0]

        listen(recognizer, microphone_blocks(), rate, monitor, warning)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--mic", action="store_true", help="Listen only with everyone’s consent")
    mode.add_argument("--stdin-pcm", action="store_true", help="Read mono 16 kHz s16le for tests")
    mode.add_argument("--list-inputs", action="store_true", help="List computer microphone inputs")
    parser.add_argument("--device", type=int, help="Input number from --list-inputs")
    parser.add_argument("--model", type=Path, default=Path("models/sherpa-onnx-streaming-zipformer-en-2023-06-26"))
    parser.add_argument("--precision", choices=("int8", "fp32"), default="int8")
    parser.add_argument("--threads", type=int, choices=range(1, 17), default=2)
    args = parser.parse_args()

    if args.list_inputs:
        import sounddevice as sd

        for number, device in enumerate(sd.query_devices()):
            if device["max_input_channels"]:
                print(f"{number}: {device['name']}")
        return
    try:
        recognizer = make_recognizer(args.model, args.precision, args.threads)
    except FileNotFoundError as error:
        parser.error(f"Missing model file: {error}. See the README for setup.")
    monitor = Monitor(json.loads(RULE_FILE.read_text(encoding="utf-8")))
    try:
        if args.mic:
            listen_to_mic(recognizer, monitor, args.device)
        else:
            listen(recognizer, stdin_blocks(), 16000, monitor, warning)
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
