import json
import sys
from pathlib import Path


# --------------------------------------------------
# 1. Locate repository and Python module
# --------------------------------------------------

REPO_ROOT = Path(__file__).resolve().parents[3]

PYTHON_MODULE_DIR = REPO_ROOT / "software" / "python"

sys.path.insert(0, str(PYTHON_MODULE_DIR))

from event_serializer import serialize_event


# --------------------------------------------------
# 2. Load golden test vector
# --------------------------------------------------

VECTOR_FILE = (
    REPO_ROOT
    / "verification" / "vectors"
    / "golden_vectors"
    / "gv002_side_price_quantity.json"
)

with VECTOR_FILE.open("r", encoding="utf-8") as file:
    test_vector = json.load(file)


# --------------------------------------------------
# 3. Extract expected output
# --------------------------------------------------

expected = test_vector["expected"]

expected_hex = expected["serialized_hex"]

expected_bytes = bytes.fromhex(expected_hex)


# --------------------------------------------------
# 4. Generate actual output using our serializer
# --------------------------------------------------

actual_bytes = serialize_event(test_vector["input"])


# --------------------------------------------------
# 5. Basic validation
# --------------------------------------------------

assert len(expected_bytes) == expected["serialized_length_bytes"]

assert len(actual_bytes) == expected["serialized_length_bytes"]


# --------------------------------------------------
# 6. Compare actual output against golden output
# --------------------------------------------------

if actual_bytes != expected_bytes:

    print("GV002: SERIALIZATION FAILED")

    for index, (expected_byte, actual_byte) in enumerate(
        zip(expected_bytes, actual_bytes)
    ):

        if expected_byte != actual_byte:

            print(f"First mismatch at byte index: {index}")

            print(f"Expected: 0x{expected_byte:02X}")

            print(f"Actual:   0x{actual_byte:02X}")

            break

    sys.exit(1)


# --------------------------------------------------
# 7. Additional boundary checks
# --------------------------------------------------

assert actual_bytes[0] == 0x01

assert actual_bytes[17] == 0xD5

assert actual_bytes[18] == 0x55

assert actual_bytes[19] == 0x55

assert actual_bytes[20] == 0x55

assert actual_bytes[21] == 0x09

assert actual_bytes[22] == 0x1A

assert actual_bytes[23] == 0x2B

assert actual_bytes[24] == 0x3C


# --------------------------------------------------
# 8. Report results
# --------------------------------------------------

print(f"Test ID: {test_vector['test_id']}")

print(f"Serialized length: {len(actual_bytes)} bytes")

print("Boundary checks: PASSED")

print("Golden-vector comparison: PASSED")

print("GV002: ALL CHECKS PASSED")
