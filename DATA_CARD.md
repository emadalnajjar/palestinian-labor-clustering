# Data Card: Palestinian Labor Market Job Postings Dataset

## 1. Dataset Overview
* **Dataset Name:** `jobs_clean.csv`
* **Course / Context:** Knowledge Discovery II — Course Project (*"Discovering Hidden Patterns in the Palestinian Labor Market: An Unsupervised Clustering Analysis of Job Postings"*)
* **Instructor:** Dr. Esraa Ferwana
* **Records & Features:** **506** active, verified job postings × **16** engineered features (0 missing values, 0 duplicates).
* **Geographic Scope:** Palestine (West Bank, Gaza Strip, Jerusalem, and Remote roles).
* **Languages Covered:** Arabic and English (bilingual titles and metadata).

---

## 2. Data Sources & Collection Methodology
To capture the dual structure of the Palestinian labor market without platform bias, records were ethically collected from two complementary public portals:

1. **`jobs.ps` (Formal, Institutional & NGO Sector — 203 records / 40.1%)**
   * **Mechanism:** Parsed official public XML sitemaps (`sitemap-jobs.xml` and `sitemap-tenders.xml`).
   * **Characteristics:** Primarily formal corporate positions, international/local NGOs, and consultancy tenders requiring structured academic degrees and documented experience.
2. **`opensooq.com` — Palestine (`ps.opensooq.com`) (Commercial, Retail & Service Sector — 303 records / 59.9%)**
   * **Mechanism:** Parsed public job vacancy listing pages across major Palestinian governorates (Ramallah, Hebron, Nablus, Bethlehem, Jenin, Jerusalem, Tulkarm, Qalqilya).
   * **Characteristics:** Predominantly Arabic-language postings for sales, hospitality, logistics, technical trades, and local SMEs.

### Ethical Compliance & Excluded Sources
* **Rate Limiting & Identification:** All HTTP requests included a transparent academic `User-Agent` header (`StudentResearchBot/1.0`) with a strict **1.0-second delay** between requests and local HTML caching to prevent redundant server load.
* **Excluded Source (`foras.ps`):** Preliminary inspection revealed HTTP `401 Unauthorized` access restrictions on vacancy endpoints. In strict adherence to web scraping ethics and `robots.txt` policies, `foras.ps` was excluded.
* **Privacy & PII Removal:** Raw full-text job descriptions, employer phone numbers, email addresses, and personal contact details were stripped prior to generating `jobs_clean.csv`.

---

## 3. Data Filtering & Quality Assurance Pipeline
1. **Raw HTML Acquisition:** Downloaded and cached **1,698** raw web pages (`1,395` from `jobs.ps` + `303` from `opensooq.com`).
2. **Archived Page Removal:** Filtered out **1,192** expired/archived `jobs.ps` pages whose metadata fields (location, education, experience) had been removed by platform administrators.
3. **Deduplication:** Removed exact `job_id` duplicates and cross-listing duplicates sharing identical `(source, title_clean, location)`.
4. **Standardization:** Unified bilingual city names and suburbs into **13 canonical geographic regions**, consolidated sectors into **2 primary categories** (`Private Sector`, `NGO / Non-Profit`), and mapped academic qualifications into a **6-level ordinal scale** (`0` to `5`).

---

## 4. Schema & Feature Dictionary (16 Columns)

| # | Column Name | Data Type | Description & Encoding Rules |
|---|---|---|---|
| 1 | `job_id` | String | Unique record identifier (`ps_*` for jobs, `ps_t_*` for tenders, `os_*` for OpenSooq). |
| 2 | `source` | Categorical | Origin portal (`opensooq.com` or `jobs.ps`). |
| 3 | `title_clean` | String | Whitespace-normalized job title (Arabic, English, or bilingual). |
| 4 | `category_clean` | Categorical | Standardized functional job domain or title category. |
| 5 | `city_standardized` | Categorical | Standardized governorate/region (13 values: e.g., `Ramallah & Al-Bireh`, `Hebron`, `Nablus`, `Gaza`, `Jerusalem`). |
| 6 | `sector_clean` | Categorical | Employment sector (`Private Sector`: 444; `NGO / Non-Profit`: 62). |
| 7 | `contract_type_clean` | Categorical | Employment arrangement (`Full Time`, `Not Specified`, `Freelance`, `Part Time`, `Consultancy / Contract`, `Limited`, `Internship`). |
| 8 | `degree_standardized` | Categorical | Standardized minimum education (`Unspecified`, `High School`, `Diploma`, `Bachelor`, `Master`, `Doctorate`). |
| 9 | `degree_level_num` | Integer | Ordinal encoding of `degree_standardized` (`0` = Unspecified/Other up to `5` = Doctorate). |
| 10 | `experience_min_years` | Float | Extracted minimum required experience in years (`-1.0` denotes unstated requirement). |
| 11 | `experience_years_imputed` | Float | Minimum experience with unstated values imputed using the dataset median (`1.0` year). |
| 12 | `experience_is_missing` | Binary | Missingness indicator (`1` if experience was originally unstated, `0` otherwise). |
| 13 | `title_word_count` | Integer | Number of space-delimited tokens in `title_clean`. |
| 14 | `desc_char_length` | Integer | Character length of the original vacancy description (complexity proxy). |
| 15 | `has_english_in_title` | Binary | `1` if `title_clean` contains Latin/English characters, `0` otherwise. |
| 16 | `has_arabic_in_title` | Binary | `1` if `title_clean` contains Arabic script characters, `0` otherwise. |

---

## 5. Summary Statistics & Distributions
* **Geographic Distribution:** Ramallah & Al-Bireh (`186`, 36.8%), Hebron (`103`, 20.4%), Nablus (`66`, 13.0%), Gaza (`51`, 10.1%), Jerusalem (`29`, 5.7%), Bethlehem (`23`, 4.5%), Jenin (`20`, 4.0%), Other/Remote (`28`, 5.5%).
* **Education Distribution:** Bachelor (`269`, 53.2%), Other/Unspecified (`146`, 28.9%), Diploma (`43`, 8.5%), High School (`36`, 7.1%), Master (`11`, 2.2%), Doctorate (`1`, 0.2%).
* **Experience Metrics:** Mean imputed experience = `1.88` years ($\text{SD} = 1.62$), Median = `1.0` year, Range = `0.0` to `15.0` years (`20.8%` originally unspecified).

---

## 6. Known Limitations & Potential Biases
1. **Cross-Sectional Snapshot:** Data reflects active postings captured during the collection window and does not model seasonal hiring fluctuations.
2. **Digital Divide Bias:** Informal day-labor and micro-enterprise roles advertised exclusively via offline networks or closed social media groups are underrepresented compared to formal online portals.
3. **Salary Omission:** Because salary figures are rarely disclosed publicly in Palestinian job postings, compensation is inferred indirectly through sector, degree level, and required experience.