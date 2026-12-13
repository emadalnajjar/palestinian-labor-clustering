import os
import json
import time
import requests
from bs4 import BeautifulSoup

HEADERS = {"User-Agent": "StudentResearchBot/1.0 (Knowledge Discovery II Course Project; Academic Non-Commercial)"}
RAW_DIR = "raw_pages_opensooq"
OUTPUT_JSONL = "opensooq_raw.jsonl"
DELAY_SECONDS = 1.0
TIMEOUT = (10, 25)
os.makedirs(RAW_DIR, exist_ok=True)


def collect_vacancy_urls(max_pages=12):
    """جمع روابط الوظائف الشاغرة النشطة من صفحات التصفح الرئيسية والمدن"""
    base = "https://ps.opensooq.com/en"
    listing_pages = [
        f"{base}/jobs/job-vacancies" if p == 1 else f"{base}/jobs/job-vacancies?page={p}"
        for p in range(1, max_pages + 1)
    ] + [
        f"{base}/{city}/jobs/job-vacancies{suffix}"
        for city, suffix in [
            ("nablus", "?page=2"), ("ramallah", "?page=2"), ("bethlehem", ""),
            ("jenin", ""), ("jerusalem", ""), ("hebron", ""), ("tulkarm", ""), ("qalqilya", "")
        ]
    ]

    urls = []
    for list_url in listing_pages:
        try:
            resp = requests.get(list_url, headers=HEADERS, timeout=TIMEOUT)
            if resp.status_code == 200:
                soup = BeautifulSoup(resp.text, "html.parser")
                for a in soup.find_all("a", href=True):
                    if "/en/job-posters/" in a["href"]:
                        clean = ("https://ps.opensooq.com" + a["href"] if a["href"].startswith("/") else a["href"]).split("?")[0]
                        if clean.rstrip("/").split("/")[-1].isdigit() and clean not in urls:
                            urls.append(clean)
        except requests.RequestException:
            pass
        time.sleep(DELAY_SECONDS)
    return urls


def download_and_cache(urls):
    """تحميل صفحات الوظائف الخام وحفظها محلياً"""
    for idx, url in enumerate(urls, start=1):
        filepath = os.path.join(RAW_DIR, f"os_{url.rstrip('/').split('/')[-1]}.html")
        if os.path.exists(filepath) and os.path.getsize(filepath) > 1000:
            continue
        try:
            resp = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
            if resp.status_code == 200:
                with open(filepath, "w", encoding="utf-8") as f:
                    f.write(resp.text)
        except requests.RequestException:
            pass
        if idx % 50 == 0:
            print(f"[opensooq] Processed {idx}/{len(urls)} URLs...")
        time.sleep(DELAY_SECONDS)


def extract_os_field(soup, label):
    el = soup.find(string=lambda t: t and t.strip() == label)
    if el and el.parent and el.parent.parent:
        parts = [p.strip() for p in el.parent.parent.get_text("|", strip=True).split("|") if p.strip() not in ("", ":")]
        if len(parts) >= 2 and parts[0] == label:
            return parts[1]
    return None


def parse_opensooq_records():
    """تحليل الصفحات المحفوظة وتصديرها إلى JSONL"""
    records = []
    for fname in sorted(f for f in os.listdir(RAW_DIR) if f.endswith(".html")):
        with open(os.path.join(RAW_DIR, fname), "r", encoding="utf-8") as f:
            soup = BeautifulSoup(f.read(), "html.parser")

        h1 = soup.find("h1")
        if not h1 or not h1.get_text(strip=True):
            continue

        desc_blocks = [d.get_text(" ", strip=True) for d in soup.find_all(["div", "section", "p"]) if len(d.get_text(strip=True)) > 150]
        records.append({
            "source": "opensooq.com", "job_id": fname[:-5], "title": h1.get_text(" ", strip=True),
            "category": extract_os_field(soup, "Job Title"), "location": extract_os_field(soup, "City"),
            "experience": extract_os_field(soup, "Years of Experience"), "degree": extract_os_field(soup, "Education Level"),
            "contract_type": extract_os_field(soup, "Contract Type"), "sector": "Private Sector",
            "description": desc_blocks[-1] if desc_blocks else "",
        })

    with open(OUTPUT_JSONL, "w", encoding="utf-8") as out:
        for rec in records:
            out.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(f"Saved {len(records)} active records from opensooq.com into '{OUTPUT_JSONL}'.")


if __name__ == "__main__":
    urls = collect_vacancy_urls(max_pages=12)
    download_and_cache(urls)
    parse_opensooq_records()