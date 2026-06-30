# data/README.md — Dataset Guide

## Dataset Sources

The system uses the following datasets for ML training and knowledge base population.

---

## Training Data

### Option 1: IEEE-CIS Fraud Detection (Recommended)
**Source:** [Kaggle — IEEE-CIS Fraud Detection](https://www.kaggle.com/c/ieee-fraud-detection)
**License:** Competition dataset — Kaggle account required
**Size:** ~1 GB (train_transaction.csv + train_identity.csv)

**Download:**
```powershell
# Set your Kaggle credentials in .env first
pip install kaggle
kaggle competitions download -c ieee-fraud-detection -p data/raw/ieee_cis/
```

**Columns used:** TransactionAmt, TransactionDT, isFraud

---

### Option 2: PaySim Synthetic Financial Data
**Source:** [Kaggle — PaySim1](https://www.kaggle.com/datasets/ealaxi/paysim1)
**License:** CC BY-SA 4.0
**Size:** 470 MB

---

### Option 3: Built-in Synthetic Generator
If neither dataset is available, the trainer generates a minimal in-memory
synthetic dataset automatically. Results will be lower quality than real data
but sufficient for development and testing.

---

## Knowledge Base Documents

Place compliance policy PDFs in `data/compliance/`.
Run `python backend/app/scripts/ingest_compliance.py` to ingest them into the vector store.

---

## Generated Data

All files in `data/generated/` are created by seed scripts and are excluded from git.
Re-create them by running `scripts/seed.ps1`.
