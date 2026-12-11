#!/usr/bin/env python3
"""PROT-004: 256-bit AXI4-Stream byte-lane mapping."""
from common import load_json, vector_dir, serialize_with_project, make_axi_beats, require, main_guard

def run():
    path = vector_dir("prot004") / "prot004_axi_mapping.json"
    vector = load_json(path)
    actual_image = serialize_with_project(vector["input"])
    expected_beats = vector["expected"]["beats"]
    actual_beats = make_axi_beats(actual_image)

    require(len(actual_beats) == 2, "one event must produce exactly two AXI beats")
    for index, (actual, expected) in enumerate(zip(actual_beats, expected_beats)):
        require(actual["byte_lane_order"].hex().upper() == expected["byte_lane_order_hex"],
                f"beat {index}: byte-lane order mismatch")
        require(actual["tkeep"] == int(expected["tkeep"], 16),
                f"beat {index}: TKEEP mismatch")
        require(actual["tlast"] == expected["tlast"],
                f"beat {index}: TLAST mismatch")
    require(actual_beats[0]["byte_lane_order"][0] == actual_image[0],
            "lane 0 must carry serialized byte 0")
    return "two-beat mapping, lane order, TKEEP and per-event TLAST match the golden reference"

if __name__ == "__main__":
    raise SystemExit(main_guard("PROT-004", run))
