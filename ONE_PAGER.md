# Call Check: A local warning during a suspicious call

Call Check uses a computer’s built-in microphone to flag warning signs such as gift-card demands, pressure to act, and requests for verification codes. The goal is to show a reason while the person still has time to pause, not to decide whether the caller is legitimate.

**Why it matters:** The [FBI’s 2025 Internet Crime Complaint Center report](https://www.ic3.gov/AnnualReport/Reports/2025_IC3Report.pdf) lists about $7.7 billion in reported losses among complainants age 60 and older. That figure covers reported internet crime losses broadly; it is not a phone-scam-only total.

## What runs now

The default path is **built-in microphone → offline Vosk recognition → short rolling text in RAM → phrase rules → terminal warning with reasons**. The browser version replays fictional text and does not access a mic. The prototype writes no audio or transcript files, and it does not connect to a phone line, place calls, or send alerts to another person.

## Results: synthetic inputs, cloud sandbox only

**These are not laptop results, recorded phone calls, or volunteer tests.** The optional Tripwire benchmark used eight Flite-generated English lines per configuration on a Linux x86-64 Intel Xeon sandbox with two recognition threads. The FP32 decoder was held constant; INT8 refers to the encoder and joiner.

| Zipformer configuration | Model size | 16 kHz WER / RTF | 8 kHz WER / RTF |
| --- | ---: | ---: | ---: |
| FP32 | 263.8 MB | 22.39% / 0.1776 | 43.28% / 0.2043 |
| INT8 encoder and joiner | 72.5 MB | 22.39% / 0.1384 | 44.78% / 0.1391 |

WER is word error rate; RTF is decode time divided by audio duration, not time to warning. INT8 used about 3.6× less model storage. Both configurations made more word errors at 8 kHz on these scripts. Downsampling alone does not reproduce a phone call’s codecs, noise, or room acoustics. These numbers measure optional Zipformer recognition, not the default Vosk path or scam-classification accuracy. [Speech CSV](bench/results/sandbox-speech.csv)

**Post-quantum experiment:** A same-process demo wrapped a fictional event with ML-KEM-768, HKDF, and AES-256-GCM. It recovered the event and rejected modified ciphertext. Across 1,000 sandbox iterations, median key generation, encapsulation, and decapsulation were 119.12 µs, 23.85 µs, and 35.85 µs, respectively. Those are local operation timings, not message delivery timings. The demo uses no quantum hardware and sends nothing. [Crypto CSV](bench/results/sandbox-crypto.csv)

## Limits and next test

The detector can miss unfamiliar wording or misheard speech, and normal calls can match its rules. The next useful test is to run the benchmark on a real laptop, then separately test scripted microphone calls with consenting volunteers and measure time to warning and false alerts. No live-device or volunteer results are claimed here.
