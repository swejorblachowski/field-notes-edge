"""Local-only example of encrypting a fictional event, not a messaging service."""

import argparse
import csv
import json
import os
from statistics import median
from time import perf_counter_ns

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric.mlkem import MLKEM768PrivateKey, MLKEM768PublicKey
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

CONTEXT = b"tripwire/example-alert/v1"
EXAMPLE = {"event": "possible_scam", "reasons": ["payment", "urgency"]}


def cipher(secret):
    key = HKDF(algorithm=hashes.SHA256(), length=32, salt=None, info=CONTEXT).derive(secret)
    return AESGCM(key)


def seal(public_key, event):
    secret, capsule = public_key.encapsulate()
    nonce = os.urandom(12)
    data = json.dumps(event, separators=(",", ":")).encode()
    return capsule, nonce, cipher(secret).encrypt(nonce, data, CONTEXT + capsule)


def unseal(private_key, envelope):
    capsule, nonce, ciphertext = envelope
    secret = private_key.decapsulate(capsule)
    return json.loads(cipher(secret).decrypt(nonce, ciphertext, CONTEXT + capsule))


def benchmark(rounds):
    times = [[], [], []]
    for _ in range(rounds):
        start = perf_counter_ns()
        recipient = MLKEM768PrivateKey.generate()
        public = recipient.public_key()
        generated = perf_counter_ns()
        secret, capsule = public.encapsulate()
        encapsulated = perf_counter_ns()
        received = recipient.decapsulate(capsule)
        finished = perf_counter_ns()
        if secret != received:
            raise RuntimeError("Key round-trip failed")
        for group, elapsed in zip(times, (generated - start, encapsulated - generated,
                                          finished - encapsulated)):
            group.append(elapsed / 1000)
    return [round(median(group), 2) for group in times]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rounds", type=int, default=1000)
    parser.add_argument("--csv", help="Optional destination for timing results")
    args = parser.parse_args()
    if args.rounds < 1:
        parser.error("--rounds must be positive")

    recipient = MLKEM768PrivateKey.generate()
    public_bytes = recipient.public_key().public_bytes_raw()
    public = MLKEM768PublicKey.from_public_bytes(public_bytes)
    envelope = seal(public, EXAMPLE)
    if unseal(recipient, envelope) != EXAMPLE:
        raise RuntimeError("Event round-trip failed")
    capsule, nonce, ciphertext = envelope
    try:
        unseal(recipient, (capsule, nonce, ciphertext[:-1] + bytes([ciphertext[-1] ^ 1])))
    except InvalidTag:
        pass
    else:
        raise RuntimeError("Modified ciphertext was accepted")
    x25519_bytes = len(X25519PrivateKey.generate().public_key().public_bytes_raw())
    print(f"Recovered fictional event: {EXAMPLE}; modified ciphertext rejected.")
    print(f"ML-KEM public key: {len(public_bytes)} B; capsule: {len(capsule)} B.")
    print(f"X25519 public key: {x25519_bytes} B (size reference, not a KEM benchmark).")
    row = [args.rounds, *benchmark(args.rounds), len(public_bytes), len(capsule), x25519_bytes]
    print("Rounds, keygen µs, encapsulation µs, decapsulation µs, public key B, capsule B, X25519 key B")
    print(*row, sep=", ")
    if args.csv:
        with open(args.csv, "w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(["rounds", "keygen_median_us", "encap_median_us", "decap_median_us",
                             "mlkem_public_bytes", "mlkem_capsule_bytes", "x25519_public_bytes"])
            writer.writerow(row)


if __name__ == "__main__":
    main()
