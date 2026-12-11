import json
from pathlib import Path
import sys

# Locate the repository root
REPO_ROOT = Path(__file__).resolve().parents[3]

# Add the Python implementation directory to the module search path.
PYTHON_MODULE_DIR = REPO_ROOT / "software" / "python"
sys.path.insert(0, str(PYTHON_MODULE_DIR))

from event_serializer import serialize_event

# Locate the golden test vector
VECTOR_FILE = REPO_ROOT / "verification" / "vectors" / "golden_vectors" / "gv001_add_zero.json"

# Load the JSON data
with VECTOR_FILE.open("r", encoding="utf-8") as file:
    test_vector = json.load(file)

# Extract the expected output
expected = test_vector["expected"]

# Convert hexadecimal string into bytes
expected_hex = expected["serialized_hex"]
expected_bytes = bytes.fromhex(expected_hex)

# Generate the actual serialized output.
actual_bytes = serialize_event(test_vector["input"])

# Inspect the decoded test vector
print(f"Test ID: {test_vector['test_id']}")
print(f"Expected hexadecimal characters: {len(expected_hex)}")
print(f"Decoded byte count: {len(expected_bytes)}")

print(f"First byte: 0x{expected_bytes[0]:02X}")
print(f"Last byte: 0x{expected_bytes[-1]:02X}")

print(f"Decoded bytes: {expected_bytes.hex(' ').upper()}")

# Verification checks

# Check 1: Serialized length
assert len(expected_bytes) == expected["serialized_length_bytes"]

# Check 2: First byte must contain the event type
assert expected_bytes[0] == test_vector["input"]["event_type"]

# Check 3: All remaining bytes must be zero
assert all(byte == 0 for byte in expected_bytes[1:])

print("GV001: ALL CHECKS PASSED")

# Verify the actual serializer output.
assert len(actual_bytes) == expected["serialized_length_bytes"]

assert actual_bytes == expected_bytes, (
    f"Serialization mismatch!\n"
    f"Expected: {expected_bytes.hex()}\n"
    f"Actual:   {actual_bytes.hex()}"
)

print("GV001: SERIALIZATION PASSED")
