import json
import sys
import builtins
from pathlib import Path

# --------------------------------------------------
# 1. Locate repository and import serializer
# --------------------------------------------------

REPO_ROOT = Path(__file__).resolve().parents[3]

PYTHON_MODULE_DIR = REPO_ROOT / "software" / "python"
sys.path.insert(0, str(PYTHON_MODULE_DIR))

from event_serializer import pack_event_payload


# --------------------------------------------------
# 2. Load negative test vector
# --------------------------------------------------

VECTOR_FILE = (
    REPO_ROOT
    / "verification" / "vectors"
    / "negative_test_vectors"
    / "nt001_event_type_overflow.json"
)

with VECTOR_FILE.open("r", encoding="utf-8") as file:
    test_vector = json.load(file)


# --------------------------------------------------
# 3. Extract test information
# --------------------------------------------------

test_id = test_vector["test_id"]
description = test_vector["description"]

event = test_vector["input"]

expected = test_vector["expected"]

expected_exception_name = expected["exception"]
expected_message = expected["error_message_contains"]


# --------------------------------------------------
# 4. Resolve expected exception class
# --------------------------------------------------

expected_exception = getattr(
    builtins,
    expected_exception_name,
    None
)

if (
    not isinstance(expected_exception, type)
    or not issubclass(expected_exception, Exception)
):
    raise ValueError(
        f"Invalid expected exception: {expected_exception_name}"
    )


# --------------------------------------------------
# 5. Execute negative test
# --------------------------------------------------

try:

    pack_event_payload(event)

except Exception as error:

    if not isinstance(error, expected_exception):

        print(f"{test_id}: FAIL")
        print(f"Expected: {expected_exception_name}")
        print(f"Actual:   {type(error).__name__}")

        sys.exit(1)

    if expected_message not in str(error):

        print(f"{test_id}: FAIL")
        print("Exception message does not match.")
        print(f"Expected message containing: {expected_message}")
        print(f"Actual message: {error}")

        sys.exit(1)

    print(f"{test_id}: PASS")
    print(f"Description: {description}")
    print(f"Expected exception: {expected_exception_name}")
    print(f"Actual exception: {type(error).__name__}")
    print(f"Error message: {error}")

else:

    print(f"{test_id}: FAIL")
    print("Invalid input was accepted by the serializer.")

    sys.exit(1)


# --------------------------------------------------
# 6. Final result
# --------------------------------------------------

print(f"{test_id}: NEGATIVE TEST PASSED")
