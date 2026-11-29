# Field Notes

Two edge-AI experiments: a camera that keeps counts instead of video, and a call checker that forgets the conversation. The browser demos use fictional data so either project can be shown without a camera, microphone, or model download.

## Try the demos

From the repo root:

```sh
python3 -m http.server 8000 --directory site
```

Open [localhost:8000](http://localhost:8000). Use a local server rather than double-clicking the HTML file.

For the application, see the [Call Check one-pager](ONE_PAGER.md) and [60-second scripted video outline](CALL_CHECK_DEMO_SCRIPT.md).

| Demo | What to try | What is real? |
| --- | --- | --- |
| Curb Watch | Play the close pass, then the one-frame glitch. Try a different hotspot or load a counts export. | The browser calculates proximity from scripted tracks. The separate Python tool runs YOLO and ByteTrack on approved input. |
| Call Check | Play the gift-card call, then the ordinary callback. Type a made-up line to try the same phrase rules. | The browser uses scripted or typed text. The separate Python tool streams PCM through Vosk and applies the same rule list. |
| Quantum labs | Run the reporting experiment; then switch on interception in BB84 and compare the error rates. | Both are state-vector simulations running on a classical CPU. Neither is part of the safety decision path. |

## Curb Watch on a computer

Use Python 3.12 in a virtual environment. Try a staged clip first. For live capture, put the laptop on a stable surface and use its built-in webcam in a permitted location. Allow camera access in the computer's settings if prompted. The script does not write images, audio, or video. Dependencies and weights are downloaded during setup.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r edge/requirements-curb.txt
curl -fL https://github.com/ultralytics/assets/releases/download/v8.3.0/yolo11n.pt -o yolo11n.pt
python edge/curb_watch.py --clip staged.mp4 --uncalibrated
```

`--uncalibrated` is an image-space demo, not a real distance measurement. To use metres, copy `edge/example-calibration.json` and replace the sample values. Choose four picture points along a measured flat rectangle on the ground: top left, top right, bottom right, bottom left as seen in the frame, using fractions of frame width and height. Fill in the measured rectangle dimensions. Accurate calibration requires a fixed camera and mostly flat ground.

```sh
python edge/curb_watch.py --camera 0 --calibration my-calibration.json --output camera-counts.json
```

- **Detection:** YOLO finds people and motor vehicles. ByteTrack associates detections across frames. The code estimates the ground position using the bottom centre of each box.
- **Counting:** A tracked pair must first be getting closer and stay within the threshold for two consecutive frames. A cooldown suppresses immediate duplicate flags for that pair.
- **Output:** When a clip ends or you stop capture with Ctrl+C, load the JSON in the browser using “Load local counts.” The file has a schema version, a grid size and row-major counts. It contains no frames, timestamps, GPS or track IDs. A single file shows the heatmap of one camera frame.
- **Limits:** A flag is a proximity proxy, not a confirmed near miss. Low frame rate, occlusion, camera movement, and tracking ID changes can all distort counts. Counts alone can still reveal patterns at a quiet site, so keep exports local unless there is an approved release plan. Do not film the public for a first test; stage a safe scene with consenting participants.

To plot several sites, use the same file picker with a separate site-list JSON. Add locations you have permission to use and the sum of each site's camera-cell counts. Replace the illustrative coordinates below with the verified coordinates of your chosen sites. The plot shows north-up locations on a plain grid; it never requests a map tile or uploads locations. Compare sites with similar observation durations, or treat counts as raw totals, not measurements of comparative risk.

```json
{
  "version": 1,
  "kind": "sites",
  "sites": [
    {"name": "Crossing A", "lat": 34.0, "lon": -118.0, "count": 4},
    {"name": "Crossing B", "lat": 34.001, "lon": -118.001, "count": 2}
  ]
}
```

## Call Check on a computer

The mic mode uses the computer's built-in microphone to hear nearby speech. It does not connect to a phone line. For a fully computer-only demo, read the script aloud or play staged speech from your computer speakers. Use consenting participants only. Select the built-in microphone in system settings and grant your terminal microphone access if prompted. Depending on the OS, you may need PortAudio.

```sh
source .venv/bin/activate
python -m pip install -r edge/requirements-call.txt
curl -fLO https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip
mkdir -p models
unzip vosk-model-small-en-us-0.15.zip -d models
python edge/call_check.py --mic
```

Say “Read me the code right now” for a positive example, or “Your jacket is at the front desk” for a comparison. Only rule categories are printed. The program holds recent transcript text in RAM for up to roughly 20 seconds after a segment is finalized (and caps long live segments); it never intentionally writes audio or transcript files. It does not control OS swap or terminal logging. This is a phrase matcher, not a trained fraud model. Benign conversations can trigger it, and speech recognition or unfamiliar phrasing can miss a scam.

If the wrong input is selected, run `python edge/call_check.py --list-inputs`, then `python edge/call_check.py --mic --device N` with the number for the built-in microphone. Once setup is complete, disconnect your network and run the demo again to check that it works offline on your machine.

The `--stdin-pcm` mode accepts raw 16 kHz, mono, signed 16-bit little-endian audio. For example, on an FFmpeg build with Flite, this runs a synthetic utterance without writing an audio file:

```sh
ffmpeg -hide_banner -loglevel error -f lavfi \
  -i "flite=voice=slt:text=you must buy gift cards right now" \
  -af apad=pad_dur=1 -ar 16000 -ac 1 -f s16le - |
  python edge/call_check.py --stdin-pcm --model models/vosk-model-small-en-us-0.15
```

## What the quantum parts actually do

- **Curb Watch:** The simulator applies a Hadamard gate to a fresh zero state, then samples the resulting 50/50 measurement probabilities. Two independent draws flip a yes/no report one quarter of the time. If the true yes rate is \(p\), the expected reported rate is \(0.25+0.5p\). The demo estimates \(p\) from the observed rate. This is an educational randomized-response experiment, not a privacy guarantee for exported footage or counts; an ordinary random coin gives the same statistics.
- **Call Check:** The BB84 demo models preparing and measuring a bit in the Z or X basis. It compares all matching-basis measurements to show errors, rather than keeping any bits as a key. In the ideal, noiseless scenario there are no mismatches without Eve. When Eve intercepts and resends every state, she uses the wrong basis half the time, and half of those matching-basis bits change on average. The demo never encrypts, protects or transmits a real message.

## Optional Call Check experiments

[Tripwire benchmarks](bench/README.md) adds a computer-only Zipformer comparison and a separate, local post-quantum encryption exercise. They do not change the Vosk quickstart, the browser demos, or what information Call Check retains.

## Read and test the code

```sh
node --test tests/logic.test.mjs
python3 -m unittest discover -s tests -v
```

Start with `site/logic.mjs`, `site/rules.json`, or `edge/near_miss.py`. The web code is plain HTML, CSS and JavaScript with no build step. Reference material: [Ultralytics tracking guide](https://docs.ultralytics.com/modes/track), [Vosk microphone example](https://github.com/alphacep/vosk-api/blob/master/python/example/test_microphone.py), and [IBM Quantum’s BB84 lesson](https://quantum.cloud.ibm.com/learning/en/modules/computer-science/quantum-key-distribution). The schematic is original and fictional. DM Sans and IBM Plex Mono are served locally; their license files are in `site/fonts/`.
