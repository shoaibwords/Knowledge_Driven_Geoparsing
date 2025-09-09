"""
=====================================================================
   QID-to-Class Mapper and Expanded Geospatial Entity Builder
=====================================================================

Author: [Your Name]
Date:   [Current Date]

DESCRIPTION:
------------
This script processes Wikidata truthy statements and builds a
geospatially-aware dataset for Named Entity Recognition (NER) and
geoparsing. It maps Wikidata entities (QIDs) to high-level NER classes
(GPE, FAC, ORG, LOC) using the P31 (instance of) and P279 (subclass of)
hierarchy, then filters entities with coordinates and labels to produce
a clean, expanded TSV dataset.

PIPELINE STEPS:
---------------
1. **Build QID → Class Mapping**
   - Uses P31 (instance of) statements combined with P279 (subclass of)
     hierarchy to assign each entity to one of four top-level classes:
       * GPE (Geopolitical Entities: countries, cities, districts, etc.)
       * FAC (Facilities: buildings, airports, schools, etc.)
       * ORG (Organizations: companies, universities, parties, etc.)
       * LOC (Natural Locations: rivers, mountains, forests, etc.)
   - Recursively resolves subclass chains to find the nearest top-level
     category.
   - Stores the mapping in JSON for reuse.

2. **Expand with Coordinates and Labels**
   - Joins QID → Class mappings with:
       * Coordinates (from coord.tsv, containing lat/lon per QID).
       * English Labels (from qid_labels.tsv).
   - Produces a final expanded TSV file with schema:
       QID | Title | Label | Latitude | Longitude | Class
   - Filters out entities without coordinates.

KEY FEATURES:
-------------
- Large-scale processing of millions of Wikidata entities.
- Recursive subclass traversal to infer top-level NER categories.
- Extensible dictionary of "seed classes" for mapping.
- Efficient memory usage with streaming file reads.
- Progress logs printed every 1M rows for long-running tasks.

INPUT FILES:
------------
- truthy_p31.tsv      : QID → P31 → Class QID
- truthy_p279.tsv     : QID → P279 → Parent QID
- coord.tsv           : QID → latitude/longitude
- qid_labels.tsv      : QID → English label

OUTPUT FILES:
-------------
- qid_to_class.json   : Mapping of QID → top-level class (GPE/FAC/ORG/LOC)
- qid_class_map_expanded.tsv : Expanded dataset with QIDs, labels,
                               coordinates, and NER class

USE CASES:
----------
- Building custom NER training/evaluation datasets.
- Creating Wikidata-derived geospatial knowledge bases.
- Preparing labeled entity corpora for geoparsing tasks.
- Enabling knowledge graph enrichment with location-aware types.

DEPENDENCIES:
-------------
- Python standard library only: json, collections (defaultdict)

USAGE:
------
1. Ensure that the required input TSV files are present in the `final/` directory.
2. Update file paths if necessary.
3. Run the script:
       python qid_to_class_builder.py
4. Outputs will be saved into the `final/` directory.

=====================================================================
"""


import json
from collections import defaultdict

def build_qid_to_class(p31_file, p279_file, output_json):
    """
    Step 1: Build a mapping QID -> top-level class (GPE, FAC, LOC, ORG)
    using P31 and P279 hierarchy.
    """
    # Define top-level categories (extendable)
    top_classes = {
        # ================== 🌍 GPE: Geopolitical Entities ==================
    "Q515": "GPE",        # city
    "Q532": "GPE",        # village
    "Q6256": "GPE",       # country
    "Q70208": "GPE",      # province
    "Q35657": "GPE",      # administrative territorial entity
    "Q15284": "GPE",      # municipality
    "Q185441": "GPE",     # district
    "Q10864048": "GPE",   # neighborhood
    "Q855697": "GPE",     # county
    "Q13220204": "GPE",   # subdistrict
    "Q56061": "GPE",      # state of a country
    "Q755707": "GPE",     # township
    "Q1907114": "GPE",    # parish
    "Q2074737": "GPE",    # borough
    "Q1187580": "GPE",    # capital
    "Q15241312": "GPE",   # metropolitan area
    "Q12813115": "GPE",   # rural area
    "Q589557": "GPE",     # region

    # ================== 🏢 FAC: Facilities & Infrastructure ==================
    "Q5153359": "FAC",    # building
    "Q41176": "FAC",      # bridge
    "Q22698": "FAC",      # facility
    "Q1248784": "FAC",    # stadium
    "Q33506": "FAC",      # hospital
    "Q466": "FAC",        # school
    "Q83620": "FAC",      # library
    "Q45564": "FAC",      # museum building
    "Q4989906": "FAC",    # airport
    "Q719456": "FAC",     # railway station
    "Q700645": "FAC",     # seaport
    "Q1065735": "FAC",    # prison
    "Q294440": "FAC",     # government building
    "Q335783": "FAC",     # military base
    "Q41253": "FAC",      # power plant
    "Q3914": "FAC",       # dam
    "Q913794": "FAC",     # hotel
    "Q4970": "FAC",       # church
    "Q571": "FAC",        # theatre

    # ================== 🏛 ORG: Organizations ==================
    "Q618123": "ORG",     # organization
    "Q43229": "ORG",      # political party
    "Q23002054": "ORG",   # company
    "Q783794": "ORG",     # university
    "Q875538": "ORG",     # bank
    "Q327333": "ORG",     # trade union
    "Q3918": "ORG",       # newspaper
    "Q215380": "ORG",     # NGO
    "Q79913": "ORG",      # sports club
    "Q15265344": "ORG",   # research institute
    "Q4830453": "ORG",    # business enterprise
    "Q16887380": "ORG",   # startup
    "Q12973014": "ORG",   # military unit
    "Q190245": "ORG",     # church organization
    "Q11032": "ORG",      # media organization
    "Q16630165": "ORG",   # cultural organization
    "Q179700": "ORG",     # trade organization
    "Q327245": "ORG",     # religious order
    "Q783819": "ORG",     # medical organization
    "Q7210356": "ORG",    # foundation
    "Q1312690": "ORG",    # museum organization
    "Q255032": "ORG",     # religious organization
    "Q312537": "ORG",     # sports federation
    "Q40266": "ORG",      # international organization

    # ================== 🏞 LOC: Natural Features ==================
    "Q82794": "LOC",      # geographic location
    "Q8502": "LOC",       # mountain
    "Q4022": "LOC",       # river
    "Q12323": "LOC",      # island
    "Q23413": "LOC",      # forest
    "Q54050": "LOC",      # desert
    "Q46831": "LOC",      # valley
    "Q38882": "LOC",      # canyon
    "Q40080": "LOC",      # bay
    "Q12280": "LOC",      # sea
    "Q32489": "LOC",      # ocean
    "Q9430": "LOC",       # peninsula
    "Q12757": "LOC",      # continent
    "Q34763": "LOC",      # hill
    "Q37813": "LOC",      # plain
    "Q133442": "LOC",     # plateau
    "Q271669": "LOC",     # cave
    "Q23397": "LOC",      # lake
    "Q191086": "LOC",     # jungle
    "Q180859": "LOC",     # volcano
    "Q1093829": "LOC",    # glacier
    "Q4167836": "LOC"     # geographical region
    }


    # Load subclass-of (P279)
    subclass_of = defaultdict(list)
    with open(p279_file, "r", encoding="utf-8") as f:
        for line in f:
            try:
                child, _, parent = line.strip().split("\t")
                subclass_of[child].append(parent)
            except ValueError:
                continue

    resolved = {}

    def resolve_class(qid, seen=None):
        if qid in resolved:
            return resolved[qid]
        if qid in top_classes:
            resolved[qid] = top_classes[qid]
            return resolved[qid]
        if seen is None:
            seen = set()
        if qid in seen:
            return None
        seen.add(qid)
        for parent in subclass_of.get(qid, []):
            cls = resolve_class(parent, seen)
            if cls:
                resolved[qid] = cls
                return cls
        return None

    qid_to_class = {}
    with open(p31_file, "r", encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            try:
                entity, _, class_qid = line.strip().split("\t")
            except ValueError:
                continue
            label = resolve_class(class_qid)
            if label:
                qid_to_class[entity] = label
            if i % 1_000_000 == 0:
                print(f"[INFO] Processed {i:,} P31 rows...")

    with open(output_json, "w", encoding="utf-8") as f:
        json.dump(qid_to_class, f)

    print(f"[INFO] Saved {len(qid_to_class):,} QID->class mappings to {output_json}")
    return qid_to_class


def expand_with_classes(qid_to_class, coord_file, label_file, output_file):
    """
    Step 2: Expand with coordinates + labels, only for aligned QIDs.
    """
    print("[INFO] Loading coordinates...")
    coord_map = {}
    with open(coord_file, "r", encoding="utf-8") as f:
        for line in f:
            try:
                title, lat, lon, qid = line.strip().split("\t")
                coord_map[qid] = (lat, lon)
            except ValueError:
                continue
    print(f"[INFO] Loaded {len(coord_map):,} coordinates")

    print("[INFO] Loading labels...")
    labels = {}
    with open(label_file, "r", encoding="utf-8") as f:
        for line in f:
            try:
                qid, label = line.strip().split("\t")
                labels[qid] = label
            except ValueError:
                continue
    print(f"[INFO] Loaded {len(labels):,} labels")

    print("[INFO] Writing expanded mapping...")
    kept = 0
    with open(output_file, "w", encoding="utf-8") as out:
        out.write("QID\tTitle\tLabel\tLat\tLon\tClass\n")
        for qid, label in qid_to_class.items():
            if qid not in coord_map:
                continue
            lat, lon = coord_map[qid]
            name = labels.get(qid, "")
            out.write(f"{qid}\t{name}\t{name}\t{lat}\t{lon}\t{label}\n")
            kept += 1

    print(f"[INFO] Remaining after coord filter: {kept:,}")
    print(f"[INFO] Saved expanded mapping to {output_file}")


if __name__ == "__main__":
    # Input files
    P31_FILE   = "D:/wikidata/final/truthy_p31.tsv"
    P279_FILE  = "D:/wikidata/final/truthy_p279.tsv"
    COORD_FILE = "D:/wikidata/final/coord.tsv"
    LABEL_FILE = "D:/wikidata/final/qid_labels.tsv"

    # Outputs
    QID_TO_CLASS_JSON = "D:/wikidata/final/qid_to_class.json"
    FINAL_MAP         = "D:/wikidata/final/qid_class_map_expanded.tsv"

    # Run both steps
    qid_to_class = build_qid_to_class(P31_FILE, P279_FILE, QID_TO_CLASS_JSON)
    expand_with_classes(qid_to_class, COORD_FILE, LABEL_FILE, FINAL_MAP)
