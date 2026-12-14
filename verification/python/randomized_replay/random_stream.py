"""Versioned SHA-256 counter stream used by M0.3.4 randomized replay.

Algorithm: sha256-domain-counter-v1

For each 64-bit unsigned seed and 64-bit unsigned block counter, one block is
SHA256(DOMAIN || seed_be64 || counter_be64). Blocks are consumed from left to
right. Integer sampling uses rejection sampling over a 64-bit unsigned word,
so ``randbelow(n)`` is unbiased for every positive n <= 2**64.
"""
from __future__ import annotations

import hashlib

ALGORITHM_ID = "sha256-domain-counter-v1"
ALGORITHM_VERSION = "1.0.0"
DOMAIN = b"fpga-market-data-engine/random-stream/sha256-domain-counter-v1\0"
_U64_LIMIT = 1 << 64


class SHA256CounterStream:
    """Small deterministic byte stream with a fully specified seed mapping."""

    def __init__(self, seed: int) -> None:
        if isinstance(seed, bool) or not isinstance(seed, int) or not 0 <= seed < _U64_LIMIT:
            raise ValueError("seed must be an unsigned 64-bit integer")
        self.seed = seed
        self.counter = 0
        self._buffer = b""
        self._offset = 0

    def _next_block(self) -> bytes:
        if self.counter >= _U64_LIMIT:
            raise OverflowError("SHA-256 counter exhausted")
        block = hashlib.sha256(
            DOMAIN + self.seed.to_bytes(8, "big") + self.counter.to_bytes(8, "big")
        ).digest()
        self.counter += 1
        return block

    def bytes(self, count: int) -> bytes:
        if isinstance(count, bool) or not isinstance(count, int) or count < 0:
            raise ValueError("byte count must be a non-negative integer")
        output = bytearray()
        while len(output) < count:
            if self._offset >= len(self._buffer):
                self._buffer = self._next_block()
                self._offset = 0
            take = min(count - len(output), len(self._buffer) - self._offset)
            output.extend(self._buffer[self._offset : self._offset + take])
            self._offset += take
        return bytes(output)

    def u64(self) -> int:
        return int.from_bytes(self.bytes(8), "big")

    def randbelow(self, upper_bound: int) -> int:
        """Return an unbiased integer in [0, upper_bound)."""
        if (
            isinstance(upper_bound, bool)
            or not isinstance(upper_bound, int)
            or not 1 <= upper_bound <= _U64_LIMIT
        ):
            raise ValueError("upper_bound must be an integer in 1..2**64")
        limit = (_U64_LIMIT // upper_bound) * upper_bound
        while True:
            value = self.u64()
            if value < limit:
                return value % upper_bound

    def randint(self, minimum: int, maximum: int) -> int:
        if (
            isinstance(minimum, bool) or isinstance(maximum, bool)
            or not isinstance(minimum, int) or not isinstance(maximum, int)
            or maximum < minimum
        ):
            raise ValueError("invalid inclusive integer range")
        return minimum + self.randbelow(maximum - minimum + 1)


def known_answer_checks() -> list[tuple[int, str]]:
    """Return fixed seed/block-zero answers that guard algorithm compatibility."""
    return [
        (0, "3ff405a0a079411aff48537ce160c7f278e3432a9c31372e3242e4aa84c381b4"),
        (20261215, "cbff1309a566195f45c37709d7ff1624fb9e1efffe8bfea6b851a25bdda96b03"),
        (20261214, "d6dfe4285fe57ac4ca20a133b1414edecd397a89d9853459e735a78077615cc0"),
        (20261216, "08f41a87cf402ddbc7232b52dbd4e15db010e64e9d3189f68e7d1311180ba75a"),
    ]


def verify_known_answers() -> None:
    for seed, expected_hex in known_answer_checks():
        actual = hashlib.sha256(
            DOMAIN + seed.to_bytes(8, "big") + (0).to_bytes(8, "big")
        ).hexdigest()
        if actual != expected_hex:
            raise AssertionError(
                f"{ALGORITHM_ID} known-answer mismatch for seed {seed}: {actual}"
            )
