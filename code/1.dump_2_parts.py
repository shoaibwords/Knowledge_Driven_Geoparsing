"""
=====================================================================
   Wikidata Geospatial Extractor (Geo Entities with P31 / P279)
=====================================================================

Author: [Your Name]
Date:   [Current Date]

DESCRIPTION:
------------
This script extracts geospatial information (entities with coordinates)
from the massive Wikidata JSON dump file (latest-all.json.bz2). It is
designed to be fault-tolerant, resumable, and scalable for large-scale
knowledge graph construction and geoparsing projects.

KEY FEATURES:
-------------
1. **Input Handling**
   - Reads Wikidata dump in streaming mode directly from .bz2 file.
   - Processes line by line to avoid memory overload.

2. **Entity Filtering**
   - Processes only valid Wikidata items (QIDs starting with "Q").
   - Retains only entities with geographic coordinates (P625).

3. **Data Extraction**
   - Coordinates (latitude, longitude) → stored in `coord_partN.tsv`.
   - Entity English label mappings → stored in `qid_labels_partN.tsv`.
   - "Instance of" (P31) relations → stored in `truthy_p31_partN.tsv`.
   - "Subclass of" (P279) relations → stored in `truthy_p279_partN.tsv`.

4. **Chunked Output**
   - Each part file stores up to MAX_LINES_PER_PART (default: 2M lines).
   - Automatically rolls over to new files when the limit is reached.

5. **Checkpointing**
   - Maintains a JSON checkpoint with:
       * last processed line in dump
       * total entities processed
       * number of geospatial entities found
       * current output file index
       * line count within the current file
   - Allows seamless resumption after interruptions.

6. **Logging**
   - Logs every major event with timestamps (start, rollover, errors).
   - Progress logged every 10,000 processed entities.
   - Errors captured with line numbers for debugging.

7. **Error Handling**
   - Wraps JSON parsing and extraction with try/except.
   - Skips malformed entities but continues processing.
   - Saves checkpoint after errors to minimize reprocessing.

8. **Scalability**
   - Handles multi-million entity dumps efficiently.
   - Low memory footprint (streaming line-by-line).
   - Splits output into multiple TSVs for parallel downstream use.

USE CASES:
----------
- Building geospatial knowledge bases.
- Preparing datasets for GeoNLP / geoparsing.
- Mapping QIDs to coordinates for geographic reasoning tasks.
- Large-scale entity linking using Wikidata.

OUTPUT FILES (per part index N):
--------------------------------
- coord_partN.tsv       → [label, latitude, longitude, QID]
- qid_labels_partN.tsv  → [QID, label]
- truthy_p31_partN.tsv  → [QID, P31, class QID]
- truthy_p279_partN.tsv → [QID, P279, superclass QID]

DEPENDENCIES:
-------------
- Python standard library only: bz2, json, os, datetime

USAGE:
------
1. Set INPUT_FILE to the Wikidata dump (latest-all.json.bz2).
2. Set OUT_DIR for output TSV files and logs.
3. Run the script:
       python extract_geodata.py
4. Resume automatically if interrupted (checkpoint.json).

=====================================================================
"""


import bz2, json, os
from datetime import datetime

INPUT_FILE  = "D:/wikidata/latest-all.json.bz2"
OUT_DIR     = "D:/wikidata/output"

# max lines per part file before rolling over
MAX_LINES_PER_PART = 2_000_000  

FILES = {
    "log": os.path.join(OUT_DIR, "extract_geo.log"),
    "checkpoint": os.path.join(OUT_DIR, "checkpoint.json")
}

# --- logging ---
def log(msg):
    with open(FILES["log"], "a", encoding="utf-8") as f:
        f.write(f"[{datetime.now()}] {msg}\n")
    print(msg)

def load_checkpoint():
    """Return last processed line + counters if checkpoint exists"""
    if os.path.exists(FILES["checkpoint"]):
        try:
            with open(FILES["checkpoint"], "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return {"line": 0, "count": 0, "geo_count": 0,
                    "part_idx": 1, "part_line": 0}
    return {"line": 0, "count": 0, "geo_count": 0,
            "part_idx": 1, "part_line": 0}

def save_checkpoint(state):
    with open(FILES["checkpoint"], "w", encoding="utf-8") as f:
        json.dump(state, f)

def open_part_files(part_idx):
    """Open new part files for writing"""
    return {
        "p31": open(os.path.join(OUT_DIR, f"truthy_p31_part{part_idx}.tsv"), "a", encoding="utf-8"),
        "p279": open(os.path.join(OUT_DIR, f"truthy_p279_part{part_idx}.tsv"), "a", encoding="utf-8"),
        "coord": open(os.path.join(OUT_DIR, f"coord_part{part_idx}.tsv"), "a", encoding="utf-8"),
        "labels": open(os.path.join(OUT_DIR, f"qid_labels_part{part_idx}.tsv"), "a", encoding="utf-8")
    }

def close_part_files(handles):
    for f in handles.values():
        f.close()

def extract_geodata():
    state = load_checkpoint()
    log(f"Resuming from line {state['line']} (count={state['count']}, geo={state['geo_count']}, part={state['part_idx']})")

    fout = open_part_files(state["part_idx"])

    with bz2.open(INPUT_FILE, "rt", encoding="utf-8") as fin:
        for i, line in enumerate(fin):
            if i < state["line"]:
                continue  # skip already processed

            line = line.strip()
            if not line or line in ["[", "]", ","]:
                continue
            if line.endswith(","):
                line = line[:-1]

            try:
                data = json.loads(line)
                qid = data.get("id")
                if not qid or not qid.startswith("Q"):
                    continue

                claims = data.get("claims", {})
                if "P625" not in claims:  # keep only coord‑based entities
                    continue

                wrote_geo = False

                # --- coordinates ---
                for claim in claims["P625"]:
                    dv = claim.get("mainsnak", {}).get("datavalue", {})
                    if dv.get("type") == "globecoordinate":
                        lat = dv["value"]["latitude"]
                        lon = dv["value"]["longitude"]
                        label = data.get("labels", {}).get("en", {}).get("value", "")
                        fout["coord"].write(f"{label}\t{lat}\t{lon}\t{qid}\n")
                        fout["labels"].write(f"{qid}\t{label}\n")
                        state["geo_count"] += 1
                        wrote_geo = True
                        break

                if not wrote_geo:
                    continue  # skip non-geoparsable items

                # --- P31 ---
                if "P31" in claims:
                    for claim in claims["P31"]:
                        dv = claim.get("mainsnak", {}).get("datavalue", {})
                        if dv.get("type") == "wikibase-entityid":
                            cls = "Q" + str(dv["value"]["numeric-id"])
                            fout["p31"].write(f"{qid}\tP31\t{cls}\n")

                # --- P279 ---
                if "P279" in claims:
                    for claim in claims["P279"]:
                        dv = claim.get("mainsnak", {}).get("datavalue", {})
                        if dv.get("type") == "wikibase-entityid":
                            sup = "Q" + str(dv["value"]["numeric-id"])
                            fout["p279"].write(f"{qid}\tP279\t{sup}\n")

                state["count"] += 1
                state["part_line"] += 1

                # rollover part files
                if state["part_line"] >= MAX_LINES_PER_PART:
                    close_part_files(fout)
                    state["part_idx"] += 1
                    state["part_line"] = 0
                    fout = open_part_files(state["part_idx"])
                    log(f"Rolled over to part {state['part_idx']}")

                # progress + checkpoint
                if state["count"] % 10000 == 0:
                    log(f"Processed {state['count']} entities, Geo entities: {state['geo_count']}")
                    state["line"] = i
                    save_checkpoint(state)

            except Exception as e:
                log(f"Error at line {i}: {e}")
                state["line"] = i
                save_checkpoint(state)
                continue

    close_part_files(fout)
    state["line"] = i
    save_checkpoint(state)
    log(f"Finished! Total processed={state['count']}, Geo={state['geo_count']}, Parts={state['part_idx']}")

if __name__ == "__main__":
    os.makedirs(OUT_DIR, exist_ok=True)
    extract_geodata()
