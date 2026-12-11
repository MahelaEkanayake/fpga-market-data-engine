#!/usr/bin/env python3
"""PROT-006: DMA batch framing with per-event TLAST."""
from common import load_json, vector_dir, serialize_with_project, make_slot, make_axi_beats, require, main_guard

def run():
    path = vector_dir("prot006") / "prot006_dma_batches.json"
    vector = load_json(path)
    total_slots = 0
    for batch_index, batch in enumerate(vector["batches"]):
        slots = []
        tlast_sequence = []
        for event in batch["events"]:
            image = serialize_with_project(event)
            slots.append(make_slot(image))
            tlast_sequence.extend(beat["tlast"] for beat in make_axi_beats(image))
        batch_bytes = b"".join(slots)
        require(len(slots) == batch["expected_slot_count"],
                f"batch {batch_index}: slot count mismatch")
        require(len(batch_bytes) == batch["expected_batch_length_bytes"],
                f"batch {batch_index}: byte length mismatch")
        require(tlast_sequence == batch["expected_tlast_sequence"],
                f"batch {batch_index}: TLAST must remain per event")
        total_slots += len(slots)
    return f"{len(vector['batches'])} batches and {total_slots} slots checked; TLAST sequence is per event"

if __name__ == "__main__":
    raise SystemExit(main_guard("PROT-006", run))
