# Trapiche manuscript: processing workflow

## 0. Project Layout

All commands assume you start in the **Trapiche project root directory**.


## 1. Input samples

The 412 curated sample accessions are in `DATA/curated_ext_sample_ids.txt` (see `DATA_SELECTION.md`).
Sample and study metadata and taxonomy files: `ANALYSIS/samples_curated_ds_metadata.ndjson`.

---

## 2. Run Trapiche 

### Environment

```bash
git clone https://github.com/Finn-Lab/trapiche.git
conda create -n trapiche_cpu python=3.10 -y
conda activate trapiche_cpu
cd trapiche
pip install .[cpu]
```

### Variables

```bash
TRAPICHE_ANALYSIS_OUTPUT=ANALYSIS/trapiche_analysis_output.ndjson
```

### Commands

Run with CPU (default):

```bash
sbatch --time=2-00 --mem=76G --wrap="trapiche $SAMPLES_METADATA_NDJSON -o $TRAPICHE_ANALYSIS_OUTPUT --disable-minimal-result --sample-study-text-heuristic"
```


---

## 3. Run ONN4MST

### Environment Setup

```bash
# Clone into the TOOLS directory
mkdir -p TOOLS
cd TOOLS
git clone https://github.com/HUST-NingKang-Lab/ONN4MST.git
cd ONN4MST
# Make sure scripts are executable
chmod +x src/*.py

# Get pre-trained models and ontology config
wget -c https://github.com/HUST-NingKang-Lab/ONN4MST/releases/download/v0.2/config.tar.gz
tar zxvf config.tar.gz
# Create conda environment
# As environment.yaml uses anaconda channel (needs licence), we create the env with pip requirements only

conda create -n onn4mst python=3.7 -y
conda activate onn4mst
pip install -r TOOLS/AD_HOC/02_onn4mst_requirements.txt
```

---

### Prepare MGnify TSVs

We will symlink or copy MGnify-style TSVs (species abundances) from the Trapiche taxonomy results.

```bash
mkdir -p SCRATCH/onn4mst_input/unknown
ORI_DIR=SCRATCH/trapiche_tmp
DEST_DIR=SCRATCH/onn4mst_input/unknown

find "$ORI_DIR" -type f -name "*.tsv" -exec bash -c '
DEST_DIR="$1"; shift
for f; do
  parent=$(basename "$(dirname "$f")")
  base=$(basename "$f")
  ln -sf "$f" "$DEST_DIR/${parent}_${base}"
done
' bash "$DEST_DIR" {} +
```

---

### Sanity Check of Input TSVs

```bash
MY_DATA=SCRATCH/onn4mst_input

# Typical MGnify TSVs have one header line
TOOLS/ONN4MST/src/preprocess.py check -i $MY_DATA --header 1
```

Check `tmp/error_list` for any malformed files.

---

### Convert TSVs → NPZ (Model Input)

```bash
mkdir -p SCRATCH/onn4mst_npz
MY_DATA=SCRATCH/onn4mst_input
OUT_NPZ=SCRATCH/onn4mst_npz

N_FILES=$(find $MY_DATA -name "*.tsv" | wc -l)
BATCH_SIZE=50
N_BATCHES=$(( (N_FILES + BATCH_SIZE - 1) / BATCH_SIZE ))

echo "Total files: $N_FILES; Batch size: $BATCH_SIZE; Batches: $N_BATCHES"

for BATCH_INDEX in $(seq 0 $((N_BATCHES - 1))); do
  sbatch --time=01:59:00 --mem=4G --output=SCRATCH/logs/npz_batch_${BATCH_INDEX}.log \
    --wrap="python TOOLS/ONN4MST/src/src/preprocess.py convert \
      -i $MY_DATA \
      -t TOOLS/ONN4MST/src/config/microbiome.tree \
      -o $OUT_NPZ \
      --header 1 \
      --batch_size $BATCH_SIZE \
      --batch_index $BATCH_INDEX \
      --n_jobs 1"
done
```


### Predict Biomes

```bash
OUTPUT_DIR=ANALYSIS/onn4mst_results
mkdir -p $OUTPUT_DIR


for NPZ_FILE in SCRATCH/onn4mst_npz/batch_*.npz; do
  BASE=$(basename $NPZ_FILE .npz)
  TXT_FILE=${NPZ_FILE%.npz}.txt
  OUTPUT_FILE=$OUTPUT_DIR/results_${BASE}.txt

  sbatch --time=01:59:00 --mem=36G --output=SCRATCH/logs/predict_${BASE}.log \
    --wrap="python TOOLS/ONN4MST/src/src/searching.py \
      $NPZ_FILE \
      $OUTPUT_FILE \
      -g 0 \
      -s 0 \
      -t TOOLS/ONN4MST/src/config/microbiome.tree \
      -m TOOLS/ONN4MST/src/config/model_df.json \
      -th 0 -of 2 -mp $TXT_FILE"
done
```

## Summary

- Starting with a list of sample accessions, we downloaded taxonomy files and collected metadata.
- We ran Trapiche analyses and saved results to `ANALYSIS/trapiche_analysis_output.ndjson`.
- We prepared input files for ONN4MST from Trapiche taxonomy results.
- We ran ONN4MST analyses and saved results to `ANALYSIS/onn4mst_results/*.txt`.
