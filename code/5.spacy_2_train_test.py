import spacy
from spacy.tokens import DocBin
import random
from collections import defaultdict, Counter

# Input / output
INPUT_SPACY = "D:/wikidata/dataset/spacy/dataset.spacy"
TRAIN_FILE  = "D:/wikidata/dataset/spacy/train.spacy"
DEV_FILE    = "D:/wikidata/dataset/spacy/dev.spacy"
TEST_FILE   = "D:/wikidata/dataset/spacy/test.spacy"

# Split ratios
TRAIN_RATIO = 0.8
DEV_RATIO   = 0.1
TEST_RATIO  = 0.1

random.seed(42)  # reproducibility
nlp = spacy.blank("en")

# --- Step 1: Load documents ---
print("[INFO] Loading spaCy dataset...")
doc_bin = DocBin().from_disk(INPUT_SPACY)
docs = list(doc_bin.get_docs(nlp.vocab))
print(f"[INFO] Loaded {len(docs):,} documents")

# --- Step 2: Group docs by entity text+label (or QID if available) ---
# Here we use (doc.text, ent.label_) as the grouping key
groups = defaultdict(list)
for doc in docs:
    if not doc.ents:
        continue
    ent = doc.ents[0]
    key = (doc.text.strip().lower(), ent.label_)  # change to QID if stored
    groups[key].append(doc)

print(f"[INFO] Unique groups: {len(groups)}")

# --- Step 3: Split groups into train/dev/test ---
keys = list(groups.keys())
random.shuffle(keys)

n_total = len(keys)
n_train = int(n_total * TRAIN_RATIO)
n_dev   = int(n_total * DEV_RATIO)

train_keys = set(keys[:n_train])
dev_keys   = set(keys[n_train:n_train+n_dev])
test_keys  = set(keys[n_train+n_dev:])

def make_docbin(keyset):
    db = DocBin()
    for key in keyset:
        for doc in groups[key]:
            db.add(doc)
    return db

train_db = make_docbin(train_keys)
dev_db   = make_docbin(dev_keys)
test_db  = make_docbin(test_keys)

# --- Step 4: Save splits ---
train_db.to_disk(TRAIN_FILE)
dev_db.to_disk(DEV_FILE)
test_db.to_disk(TEST_FILE)

print(f"[INFO] Saved Train={len(train_keys)} groups, Dev={len(dev_keys)}, Test={len(test_keys)}")
print(f"[INFO] Files written:\n - {TRAIN_FILE}\n - {DEV_FILE}\n - {TEST_FILE}")

# --- Step 5: Report class distribution ---
def count_classes(keyset):
    counts = Counter()
    for key in keyset:
        _, label = key
        counts[label] += 1
    return counts

print("\n=== Class Distribution per Split ===")
print("Train:", dict(count_classes(train_keys)))
print("Dev  :", dict(count_classes(dev_keys)))
print("Test :", dict(count_classes(test_keys)))
