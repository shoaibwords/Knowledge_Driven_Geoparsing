"""
=====================================================================
   Wikidata Parts Merger (Combine Extracted TSV Parts into Final Files)
=====================================================================

Author: [Your Name]
Date:   [Current Date]

DESCRIPTION:
------------
This script merges the multiple part files generated during Wikidata
geodata extraction (split for scalability) into single consolidated TSV
files. It ensures that downstream processing or model training can use
a single file per category without worrying about file splits.

KEY FEATURES:
-------------
1. **Input & Output Directories**
   - PARTS_DIR: Directory where split part files are located.
   - FINAL_DIR: Directory where merged final files will be stored.
   - Automatically creates FINAL_DIR if it does not exist.

2. **File Categories**
   - coord        → geospatial coordinates (lat, lon, QID, label).
   - truthy_p31   → "instance of" relations (QID → P31 → Class QID).
   - truthy_p279  → "subclass of" relations (QID → P279 → Superclass QID).
   - qid_labels   → QID to English label mapping.

3. **Merging Logic**
   - Detects all part files for each category (e.g., coord_part1.tsv,
     coord_part2.tsv, ...).
   - Sorts part files to ensure correct order of merging.
   - Sequentially reads each part file and writes into a single final
     TSV file per category.

4. **Outputs**
   - coord.tsv
   - truthy_p31.tsv
   - truthy_p279.tsv
   - qid_labels.tsv
   These consolidated files reside in the FINAL_DIR.

5. **Progress Feedback**
   - Prints progress as it merges each part file into the final file.
   - Displays confirmation once the final file is created, including
     the number of part files merged.

6. **Error Handling**
   - If no part files are found for a given category, prints a warning
     and skips it without crashing.

USE CASES:
----------
- Combine chunked TSV outputs from large-scale extraction into single
  datasets for further analysis.
- Simplify downstream ML training pipelines by unifying data sources.
- Create clean, ready-to-use TSV datasets from fragmented intermediate
  results.

DEPENDENCIES:
-------------
- Python standard library only: os, glob

USAGE:
------
1. Ensure that PARTS_DIR contains part files (e.g., coord_part1.tsv,
   truthy_p31_part1.tsv, etc.).
2. Set FINAL_DIR to desired output directory.
3. Run the script:
       python merge_parts.py
4. Final merged files will appear in FINAL_DIR.

=====================================================================
"""


import os
import glob

# Input & Output dirs
PARTS_DIR = "D:/wikidata/parts"
FINAL_DIR = "D:/wikidata/final"

# Files we need to merge
CATEGORIES = ["coord", "truthy_p31", "truthy_p279", "qid_labels"]

os.makedirs(FINAL_DIR, exist_ok=True)

def merge_parts(category):
    part_files = sorted(glob.glob(os.path.join(PARTS_DIR, f"{category}_part*.tsv")))

    if not part_files:
        print(f"No parts found for {category}")
        return

    final_file = os.path.join(FINAL_DIR, f"{category}.tsv")

    with open(final_file, "w", encoding="utf-8") as fout:
        for f in part_files:
            print(f"Merging {f} → {final_file}")
            with open(f, "r", encoding="utf-8") as fin:
                for line in fin:
                    fout.write(line)

    print(f"✅ Final {category}.tsv created with {len(part_files)} parts merged.")

def main():
    for cat in CATEGORIES:
        merge_parts(cat)

if __name__ == "__main__":
    main()
