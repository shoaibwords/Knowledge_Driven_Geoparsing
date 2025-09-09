"""
=====================================================================
   TSV to spaCy Dataset Converter (Entity Annotation Pipeline)
=====================================================================

Author: [Your Name]
Date:   [Current Date]

DESCRIPTION:
------------
This script converts a tab-separated values (TSV) file containing
geospatial entities (QIDs, labels, aliases, coordinates, and NER classes)
into a spaCy-compatible binary dataset (.spacy format). The resulting
dataset can be used directly for training or evaluating spaCy NER models.

KEY FEATURES:
-------------
1. **Input Source**
   - TSV file with columns:
       [QID, Label, Alias, Latitude, Longitude, NER_Class]
   - Each row represents one entity mapping derived from Wikidata.

2. **Entity Construction**
   - Uses only the "alias" column as the text input.
   - Creates a spaCy `Doc` object for each alias.
   - Annotates the entire alias span with the given `NER_Class`.

3. **Output**
   - Serializes all annotated `Doc` objects into a spaCy `DocBin`.
   - Saves the dataset in `.spacy` binary format for efficiency.
   - Output file is specified via `OUTPUT_SPACY`.

4. **NER Classes**
   - Custom classes (e.g., LOC, GPE, FAC, ORG) defined in the TSV file.
   - Supports expansion for geoparsing or general entity-linking tasks.

5. **Data Cleaning**
   - Skips rows with fewer than 6 fields.
   - Ignores empty aliases.
   - Validates entity spans before adding them.

6. **Integration**
   - Creates evaluation or training sets compatible with spaCy pipelines.
   - Useful for custom NER fine-tuning with geospatial data.

USE CASES:
----------
- Convert Wikidata-derived TSV mappings into spaCy training format.
- Build geospatial NER datasets for entity recognition experiments.
- Create evaluation benchmarks for location-aware NLP systems.

DEPENDENCIES:
-------------
- spaCy (for tokenization and DocBin serialization)
- Python standard library: csv

USAGE:
------
1. Place the TSV dataset at the path specified in `INPUT_TSV`.
2. Adjust `OUTPUT_SPACY` path for saving the .spacy dataset.
3. Run the script:
       python tsv_to_spacy.py
4. The `.spacy` dataset file will be generated and ready for use.

OUTPUT:
-------
[INFO] Saved evaluation set to D:/wikidata/dataset/spacy/dataset.spacy

=====================================================================
"""


import spacy
from spacy.tokens import DocBin
import csv

# Input file

INPUT_TSV = "D:/wikidata/dataset/qid_class_map_expanded.tsv"
OUTPUT_SPACY = "D:/wikidata/dataset/spacy/dataset.spacy"


nlp = spacy.blank("en")  # no model, just tokenizer
doc_bin = DocBin()

with open(INPUT_TSV, "r", encoding="utf-8") as f:
    reader = csv.reader(f, delimiter="\t")
    for row in reader:
        if len(row) < 6:
            continue
        qid, label, alias, lat, lon, ner_class = row
        text = alias.strip()
        if not text:
            continue

        # Create doc
        doc = nlp.make_doc(text)

        # Add entity span
        span = doc.char_span(0, len(text), label=ner_class)
        if span:
            doc.ents = [span]
            doc_bin.add(doc)

doc_bin.to_disk(OUTPUT_SPACY)
print(f"[INFO] Saved evaluation set to {OUTPUT_SPACY}")
