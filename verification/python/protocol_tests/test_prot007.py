#!/usr/bin/env python3
"""PROT-007: deterministic AXI stream backpressure stimulus/reference model.

This verifies the Python reference source model and generated TREADY stimulus.
It does NOT prove an RTL or production software source implementation.
"""
from common import load_json, vector_dir, serialize_with_project, make_axi_beats, require, main_guard

def run():
    path = vector_dir("prot007") / "prot007_backpressure.json"
    vector = load_json(path)
    image = serialize_with_project(vector["input"])
    beats = make_axi_beats(image)

    # Cross-check the generated reference beats against the vector's beat metadata.
    for index, (beat, expected) in enumerate(zip(beats, vector["beats"])):
        require(beat["byte_lane_order"].hex().upper() == expected["tdata_lane_order_hex"],
                f"beat {index}: TDATA lane-order mismatch")
        require(beat["tkeep"] == int(expected["tkeep"], 16),
                f"beat {index}: TKEEP mismatch")
        require(beat["tlast"] == expected["tlast"],
                f"beat {index}: TLAST mismatch")
    ready = vector["ready_pattern"]
    accepted = []
    beat_index = 0
    held_beat = None

    for cycle, tready in enumerate(ready):
        if beat_index >= len(beats):
            break
        current = beats[beat_index]
        # When stalled, the current beat remains selected and all payload fields remain unchanged.
        if not tready:
            if held_beat is None:
                held_beat = current.copy()
            else:
                require(current == held_beat, f"cycle {cycle}: payload changed while stalled")
        else:
            if held_beat is not None:
                require(current == held_beat, f"cycle {cycle}: payload changed before handshake")
            accepted.append(beat_index)
            beat_index += 1
            held_beat = None

    require(accepted == vector["expected"]["accepted_beats_in_order"],
            f"ready pattern did not accept expected beat order: {accepted}")
    require(beat_index == len(beats), "ready pattern ended before all beats were accepted")
    return f"reference handshake model accepted {len(accepted)} beats in order under {len(ready)} TREADY cycles"

if __name__ == "__main__":
    raise SystemExit(main_guard("PROT-007", run))
