import os
import re
import json
import pandas as pd
from bs4 import BeautifulSoup

INPUT_FILES = ["jobsps_raw.jsonl", "opensooq_raw.jsonl"]
OUTPUT_CSV = os.path.join("data", "jobs_clean.csv")
os.makedirs("data", exist_ok=True)

CITY_PATTERNS = [
    (r"ramallah|al-bireh|رام الله", "Ramallah & Al-Bireh"),
    (r"nablus|نابلس", "Nablus"),
    (r"hebron|الخليل", "Hebron"),
    (r"bethlehem|بيت لحم", "Bethlehem"),
    (r"jenin|جنين", "Jenin"),
    (r"tulkarm|طولكرم", "Tulkarm"),
    (r"qalqilya|قلقيلية", "Qalqilya"),
    (r"jerusalem|القدس|eizariya|abu dis|al-ram", "Jerusalem"),
    (r"jericho|أريحا", "Jericho"),
    (r"salfit|سلفيت", "Salfit"),
    (r"tubas|طوباس", "Tubas"),
    (r"gaza|غزة", "Gaza"),
    (r"west bank", "West Bank"),
]

EDU_ORDINAL = {
    "Unspecified": 0, "Other / Unspecified": 0, "High School": 1,
    "Diploma": 2, "Bachelor": 3, "Master": 4, "Doctorate": 5,
}


def parse_cached_tenders(raw_dir="raw_pages"):
    """قراءة العطاءات والفرص الاستشارية النشطة من الكاش المحلي (ps_t_*.html)"""
    records, abs_dir = [], os.path.abspath(raw_dir)
    if not os.path.exists(abs_dir):
        return records

    for fname in sorted(os.listdir(abs_dir)):
        if not (fname.startswith("ps_t_") and fname.endswith(".html")):
            continue
        fpath = ("\\\\?\\" + os.path.join(abs_dir, fname)) if os.name == "nt" else os.path.join(abs_dir, fname)
        with open(fpath, "r", encoding="utf-8") as f:
            soup = BeautifulSoup(f.read(), "html.parser")

        h1 = soup.find("h1")
        if not h1 or not h1.get_text(strip=True):
            continue

        text_all = soup.get_text(" ", strip=True)
        loc_match = re.search(r"(Ramallah|Nablus|Hebron|Bethlehem|Jenin|Tulkarm|Qalqilya|Jerusalem|Jericho|Salfit|Tubas|Gaza|West Bank)", text_all, re.I)
        records.append({
            "source": "jobs.ps", "job_id": fname[:-5], "title": h1.get_text(" ", strip=True),
            "category": "Consultancy & Tenders", "location": loc_match.group(1) if loc_match else "West Bank",
            "experience": None, "degree": "Bachelor", "contract_type": "Consultancy / Contract",
            "sector": "NGO / Non-Profit", "description": text_all[:1000],
        })
    return records


def load_active_records(filepaths):
    """تحميل السجلات النشطة واستبعاد الصفحات المؤرشفة التي تفتقر للحقول الوصفية"""
    records, archived_skipped = [], 0
    for path in filepaths:
        if not os.path.exists(path):
            raise FileNotFoundError(f"Missing intermediate file: {path}")
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                rec = json.loads(line)
                if "jobsps" in path.lower():
                    rec.setdefault("source", "jobs.ps")
                if rec.get("source") != "opensooq.com" and not any(rec.get(k) for k in ("location", "degree", "experience")):
                    archived_skipped += 1
                    continue
                records.append(rec)

    tenders = parse_cached_tenders("raw_pages")
    records.extend(tenders)
    print(f"Filtered out {archived_skipped} archived records; added {len(tenders)} cached consultancy records.")
    return pd.DataFrame(records)


def clean_city(val):
    if pd.isna(val) or not str(val).strip():
        return "Unspecified"
    low = str(val).strip().lower()
    for pattern, city_name in CITY_PATTERNS:
        if re.search(pattern, low):
            return city_name
    return str(val).strip().title()


def parse_exp_years(val):
    if pd.isna(val) or not str(val).strip():
        return -1.0
    s = str(val).lower().strip()
    if any(w in s for w in ("no experience", "fresh", "entry", "0", "بدون")):
        return 0.0
    nums = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", s)]
    return min(nums) if nums else -1.0


def clean_degree(val):
    if pd.isna(val) or not str(val).strip():
        return "Unspecified"
    s = str(val).lower()
    rules = [
        (("phd", "doctorate", "دكتوراه"), "Doctorate"),
        (("master", "ماجستير"), "Master"),
        (("bachelor", "bsc", "ba", "university", "بكالوريوس"), "Bachelor"),
        (("diploma", "associate", "دبلوم"), "Diploma"),
        (("high school", "secondary", "tawjihi", "ثانوية", "توجيهي"), "High School"),
    ]
    for keywords, label in rules:
        if any(k in s for k in keywords):
            return label
    return "Other / Unspecified"


def run_cleaning_pipeline():
    df = load_active_records(INPUT_FILES)
    df = df.drop_duplicates(subset=["job_id"]).copy()
    df["title_clean"] = df["title"].astype(str).str.strip().str.replace(r"\s+", " ", regex=True)
    df = df.drop_duplicates(subset=["source", "title_clean", "location"]).copy()

    df["city_standardized"] = df["location"].apply(clean_city)
    df["experience_min_years"] = df["experience"].apply(parse_exp_years)
    median_exp = df.loc[df["experience_min_years"] >= 0, "experience_min_years"].median()
    df["experience_years_imputed"] = df["experience_min_years"].replace(-1.0, median_exp if pd.notna(median_exp) else 1.0)
    df["experience_is_missing"] = (df["experience_min_years"] < 0).astype(int)

    df["degree_standardized"] = df["degree"].apply(clean_degree)
    df["degree_level_num"] = df["degree_standardized"].map(EDU_ORDINAL).fillna(0).astype(int)

    df["contract_type_clean"] = df["contract_type"].fillna("Not Specified").astype(str).str.strip().replace({"Consultancy": "Consultancy / Contract"})
    df["category_clean"] = df["category"].fillna("General / Other").astype(str).str.strip()
    df["sector_clean"] = df["sector"].fillna("Private Sector").astype(str).str.strip().replace({
        "Private / Commercial": "Private Sector",
        "International NGO": "NGO / Non-Profit",
        "Local NGO": "NGO / Non-Profit",
        "NGO / Development": "NGO / Non-Profit",
    })

    df["title_word_count"] = df["title_clean"].apply(lambda x: len(x.split()))
    df["desc_char_length"] = df["description"].fillna("").astype(str).apply(len)
    df["has_english_in_title"] = df["title_clean"].apply(lambda x: int(bool(re.search(r"[A-Za-z]", x))))
    df["has_arabic_in_title"] = df["title_clean"].apply(lambda x: int(bool(re.search(r"[\u0600-\u06FF]", x))))

    final_cols = [
        "job_id", "source", "title_clean", "category_clean", "city_standardized",
        "sector_clean", "contract_type_clean", "degree_standardized", "degree_level_num",
        "experience_min_years", "experience_years_imputed", "experience_is_missing",
        "title_word_count", "desc_char_length", "has_english_in_title", "has_arabic_in_title",
    ]
    df_clean = df[final_cols].reset_index(drop=True)
    df_clean.to_csv(OUTPUT_CSV, index=False, encoding="utf-8-sig")
    print(f"Cleaning complete: {len(df_clean)} active clean records saved to '{OUTPUT_CSV}'.")


if __name__ == "__main__":
    run_cleaning_pipeline()