# Author: Emad Al-Najjar
# Copyright (c) 2026 Emad Al-Najjar. All rights reserved.

# Discovering Hidden Patterns in the Palestinian Labor Market: An Unsupervised Clustering Analysis of Job Postings

**Course:** Knowledge Discovery II  
**Supervisor:** Dr. Esraa Ferwana  

---

## 1. Project Overview
This project investigates the latent structural segments of the Palestinian labor market using unsupervised machine learning. By combining job advertisements from both the formal institutional portal (**jobs.ps**) and the commercial/service marketplace (**OpenSooq Palestine**), we construct a clean, bilingual dataset of **506 active job postings** across **16 engineered features** and apply clustering algorithms (**K-Means** and **Agglomerative Hierarchical Clustering**) to uncover distinct hiring archetypes.

---

## 2. Repository Structure

```text
palestinian-labor-clustering/
├── data/
│   └── jobs_clean.csv              # Final cleaned & standardized dataset (506 rows × 16 cols)
├── src/
│   ├── 01_scrape_jobs_ps.py        # Sitemap parser & scraper for jobs.ps (jobs & tenders)
│   ├── 02_scrape_opensooq.py       # Listing & vacancy scraper for ps.opensooq.com
│   ├── 03_clean_and_merge.py       # Deduplication, standardization & feature engineering pipeline
│   └── 04_eda_and_clustering.py    # Exploratory Data Analysis, K-Means, Hierarchical & PCA
├── outputs/                        # Generated plots, cluster profiles, and evaluation metrics
├── DATA_CARD.md                    # Comprehensive dataset documentation & schema dictionary
├── README.md                       # Project overview & execution instructions
└── requirements.txt                # Python package dependencies
```

---

## 3. Installation & Setup

1. Ensure **Python 3.10+** is installed.
2. Install the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```

---

## 4. Execution Pipeline

### Stage 1: Data Acquisition & Cleaning *(Completed — `data/jobs_clean.csv` included)*
To reproduce the data collection and preprocessing pipeline from scratch:
```bash
python src/01_scrape_jobs_ps.py
python src/02_scrape_opensooq.py
python src/03_clean_and_merge.py
```
*Note: Scripts `01` and `02` cache raw HTML pages locally and enforce a 1-second polite crawl delay. Script `03` filters out archived listings, unifies Arabic/English geographic and educational labels, imputes missing experience with the median, and exports `data/jobs_clean.csv`.*

### Stage 2: Exploratory Data Analysis & Unsupervised Clustering
Run the modeling and visualization pipeline on the cleaned dataset:
```bash
python src/04_eda_and_clustering.py
```

---

## 5. Methodology Summary
* **Feature Preprocessing:** One-Hot Encoding for categorical attributes (`city_standardized`, `sector_clean`, `contract_type_clean`) combined with `StandardScaler` normalization for ordinal and numerical features (`degree_level_num`, `experience_years_imputed`, `title_word_count`, `desc_char_length`, and language indicators).
* **Model Selection:** Evaluates cluster counts `k` from 2 to 8 using **Inertia (Elbow Method)** and **Silhouette Score**.
* **Clustering & Validation:** Compares **K-Means** partitions against **Agglomerative Hierarchical Clustering (Ward linkage)** and projects cluster separability into 2D space via **Principal Component Analysis (PCA)**.