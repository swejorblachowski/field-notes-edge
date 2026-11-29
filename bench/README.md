# Optional Tripwire experiments

These are additions to Call Check, not a new required setup. Call Check still uses Vosk by default. The experiments use only a computer CPU; the audio benchmark uses a synthesized voice and does not need a microphone.

## Run on your laptop

From the repository root, set up Python 3.12, download the Zipformer files as shown below, and install FFmpeg with Flite. Install both requirements files and run:

```sh
python -m pip install -r edge/requirements-tripwire.txt -r bench/requirements-crypto.txt
python bench/run.py --output bench/results/laptop
```

This writes `speech.csv`, `crypto.csv`, and `run.json` into the new directory. It does not record audio, read a microphone, or submit anything to GitHub. Only use the `laptop` folder name when the command ran on your laptop. The runner refuses to overwrite an existing directory; use a new name for repeats. Review the files before committing them. The laptop run still uses synthetic speech, so label its hardware and its input separately.

To put a completed local run in the repository:

```sh
git add bench/results/laptop
git commit -m "Add Tripwire laptop benchmark results"
git push
```

## Streaming recognition

```sh
python -m pip install -r edge/requirements-tripwire.txt
mkdir -p models
curl -fL https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-streaming-zipformer-en-2023-06-26.tar.bz2 -o models/zipformer.tar.bz2
tar -xjf models/zipformer.tar.bz2 -C models
python edge/tripwire.py --mic
```

With a built-in mic, read a staged request and then an ordinary line. This version uses two CPU threads by default, streaming endpoint detection, and the same phrase matcher as Call Check. A rolling window keeps finalized snippets for up to 35 seconds after their end in RAM. Warnings start after two high readings and do not repeat until the score drops to at most one. No separate Silero VAD, embedding model, trained classifier, or live family delivery is enabled.

To compare the models, install FFmpeg with the Flite filter:

```sh
python bench/speech.py --model models/sherpa-onnx-streaming-zipformer-en-2023-06-26 \
  --threads 2 --csv /tmp/asr.csv
```

The FP32 decoder is the same in both configurations. “INT8” refers to the encoder and joiner. The script runs eight short fictional utterances through each configuration at 16 kHz and 8 kHz, computes word error rate using edit distance, and divides the decode time by clip duration for real-time factor. It excludes model load and speech synthesis. It does not emulate telephone codecs, background noise, or physical mic latency. It writes aggregate metrics only.

[Sample speech results](results/sandbox-speech.csv) are from a Linux x86-64 Intel Xeon sandbox, using two recognizer threads, Python 3.12 and sherpa-onnx 1.13.8. The INT8 setup used 72.5 MB (decimal) versus 263.8 MB for FP32. On these particular synthetic lines, both had 22.39% WER at 16 kHz. At 8 kHz, INT8 had 44.78% and FP32 43.28%. That is a reason to test with more realistic audio, not a claim about real calls or microphone performance.

## Fictional family alert

```sh
python -m pip install -r bench/requirements-crypto.txt
python bench/family_alert.py --rounds 1000 --csv /tmp/crypto.csv
```

The demo generates an ephemeral recipient key on the same computer, encapsulates a secret with ML-KEM-768, derives a 256-bit key with HKDF-SHA256, and uses AES-GCM to encrypt a hard-coded event and reason codes. It verifies decryption and rejects a modified ciphertext. The timing CSV measures KEM operations, not network latency. X25519 appears as a public-key size reference only.

[Sample timings](results/sandbox-crypto.csv) are from the same sandbox with cryptography 50.0.2. Run it on your own computer before making device-specific timing claims.

This is post-quantum cryptography, not quantum computing. It has no accounts, network transport, sender authentication, key enrollment, or replay protection. A real recipient would need to verify the sender and trust the public key before deployment. No microphone data is passed to this script.

References: [Sherpa streaming Python example](https://github.com/k2-fsa/sherpa-onnx/blob/master/python-api-examples/speech-recognition-from-microphone.py), [NIST FIPS 203](https://csrc.nist.gov/pubs/fips/203/final), and [cryptography ML-KEM documentation](https://cryptography.io/en/stable/hazmat/primitives/asymmetric/mlkem/).
