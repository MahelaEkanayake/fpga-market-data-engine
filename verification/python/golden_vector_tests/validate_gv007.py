import json
import sys
from pathlib import Path


# --------------------------------------------------
# 1. Locate repository and import the serializer
# --------------------------------------------------

REPO_ROOT = Path(__file__).resolve().parents[3]
PYTHON_MODULE_DIR = REPO_ROOT / "software" / "python"
sys.path.insert(0, str(PYTHON_MODULE_DIR))

from event_serializer import serialize_event


# --------------------------------------------------
# 2. Load the golden test vector
# --------------------------------------------------

VECTOR_FILE = REPO_ROOT / "verification" / "vectors" / "golden_vectors" / "gv007_mixed_bit_patterns.json"

with VECTOR_FILE.open("r", encoding="utf-8") as file:
    test_vector = json.load(file)


# --------------------------------------------------
# 3. Decode the independently specified expected bytes
# --------------------------------------------------

expected = test_vector["expected"]
expected_bytes = bytes.fromhex(expected["serialized_hex"])


# --------------------------------------------------
# 4. Generate actual bytes using the implementation
# --------------------------------------------------

actual = serialize_event(test_vector["input"])


# --------------------------------------------------
# 5. Basic length checks
# --------------------------------------------------

def require(condition, message):
    if not condition:
        raise SystemExit(f"FAIL: {message}")


require(
    len(expected_bytes) == expected["serialized_length_bytes"],
    "Golden vector has an unexpected serialized length"
)

require(
    len(actual) == expected["serialized_length_bytes"],
    "Serializer produced an unexpected serialized length"
)


# --------------------------------------------------
# 6. Full byte-for-byte comparison
# --------------------------------------------------

if actual != expected_bytes:
    print(f"{test_vector['test_id']}: SERIALIZATION FAILED")

    limit = min(len(actual), len(expected_bytes))
    mismatch_found = False

    for index in range(limit):
        if actual[index] != expected_bytes[index]:
            print(f"First mismatch at byte index: {index}")
            print(f"Expected: 0x{expected_bytes[index]:02X}")
            print(f"Actual:   0x{actual[index]:02X}")
            mismatch_found = True
            break

    if not mismatch_found:
        print(f"Expected length: {len(expected_bytes)}")
        print(f"Actual length:   {len(actual)}")

    sys.exit(1)


# --------------------------------------------------
# 7. Test-specific checks
# --------------------------------------------------
require(actual[0] == 0xA5, "Event type byte should be 0xA5")
require(actual[1:9] == bytes.fromhex("8000000000000001"),
        "Order reference number should be serialized MSB-first")
require(actual[9:17] == bytes.fromhex("0123456789ABCDEF"),
        "New order reference number should be serialized MSB-first")
require(actual[58] == 0x00,
        "The final payload bit and seven padding bits should be zero for this vector")

# --------------------------------------------------
# 8. Report results
# --------------------------------------------------

print(f"Test ID: {test_vector['test_id']}")
print(f"Serialized length: {len(actual)} bytes")
print("Golden-vector comparison: PASSED")
print("Test-specific checks: PASSED")
print(f"{test_vector['test_id']}: ALL CHECKS PASSED")
