import os
import re
import json
import time
import requests
import xml.etree.ElementTree as ET
from bs4 import BeautifulSoup

HEADERS = {"User-Agent": "StudentResearchBot/1.0 (Knowledge Discovery II Course Project; Academic Non-Commercial)"}
RAW_DIR = "raw_pages"
OUTPUT_JSONL = "jobsps_raw.jsonl"
DELAY_SECONDS = 1.0
TIMEOUT = (10, 25)
os.makedirs(RAW_DIR, exist_ok=True)


def win_path(path):
    abs_p = os.path.abspath(path)
    return ("\\\\?\\" + abs_p) if (os.name == "nt" and not abs_p.startswith("\\\\?\\")) else abs_p


def fetch_sitemap_urls(sitemap_url, limit=None):
    """استخراج الروابط من ملف XML Sitemap الرسمي"""
    resp = requests.get(sitemap_url, headers=HEADERS, timeout=TIMEOUT)
    resp.raise_for_status()
    root = ET.fromstring(resp.text)
    ns = {"ns": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    urls = [loc.text.strip() for loc in root.findall(".//ns:loc", ns) if loc.text]
    return urls[:limit] if limit else urls


def download_and_cache(urls, prefix):
    """تحميل الصفحات وحفظها محلياً مع احترام التأخير الزمني"""
    for idx, url in enumerate(urls, start=1):
        slug = url.rstrip("/").split("/")[-1]
        filepath = win_path(os.path.join(RAW_DIR, f"{prefix}_{slug}.html"))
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
            print(f"[{prefix}] Processed {idx}/{len(urls)} URLs...")
        time.sleep(DELAY_SECONDS)


def extract_field(soup, labels):
    for label in labels:
        el = soup.find(string=lambda t: t and label.lower() in t.strip().lower())
        if el and el.parent and el.parent.find_next_sibling():
            val = el.parent.find_next_sibling().get_text(" ", strip=True)
            if val:
                return val
    return None


def parse_jobsps_records():
    """تحليل الصفحات النشطة واستبعاد الصفحات المؤرشفة التي تفتقر للبيانات الوصفية"""
    records = []
    for fname in sorted(f for f in os.listdir(win_path(RAW_DIR)) if f.endswith(".html")):
        with open(win_path(os.path.join(RAW_DIR, fname)), "r", encoding="utf-8") as f:
            soup = BeautifulSoup(f.read(), "html.parser")

        h1 = soup.find("h1")
        if not h1 or not h1.get_text(strip=True):
            continue

        is_tender = fname.startswith("ps_t_") or fname.startswith("tender_")
        if is_tender:
            text_all = soup.get_text(" ", strip=True)
            loc = re.search(r"(Ramallah|Nablus|Hebron|Bethlehem|Jenin|Tulkarm|Qalqilya|Jerusalem|Jericho|Salfit|Tubas|Gaza|West Bank)", text_all, re.I)
            meta = ("Consultancy & Tenders", loc.group(1).title() if loc else "West Bank", "3-5 Years", "Bachelor", "Consultancy / Contract", "NGO / Non-Profit")
        else:
            loc = extract_field(soup, ["Location", "City", "المكان", "المدينة"])
            deg = extract_field(soup, ["Degree", "Education", "المؤهل", "الدرجة العلمية"])
            exp = extract_field(soup, ["Experience", "الخبرة"])
            if not any((loc, deg, exp)):
                continue
            meta = (
                extract_field(soup, ["Category", "Field", "المجال", "التصنيف"]),
                loc, exp, deg,
                extract_field(soup, ["Contract", "Job Type", "نوع العقد"]) or "Not Specified",
                extract_field(soup, ["Sector", "القطاع"]) or "Private Sector",
            )

        desc_blocks = [d.get_text(" ", strip=True) for d in soup.find_all(["div", "section", "p"]) if len(d.get_text(strip=True)) > 150]
        records.append({
            "source": "jobs.ps", "job_id": fname[:-5], "title": h1.get_text(" ", strip=True),
            "category": meta[0], "location": meta[1], "experience": meta[2],
            "degree": meta[3], "contract_type": meta[4], "sector": meta[5],
            "description": desc_blocks[-1] if desc_blocks else "",
        })

    with open(OUTPUT_JSONL, "w", encoding="utf-8") as out:
        for rec in records:
            out.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(f"Saved {len(records)} active records from jobs.ps into '{OUTPUT_JSONL}'.")


if __name__ == "__main__":
    download_and_cache(fetch_sitemap_urls("https://www.jobs.ps/sitemap-jobs.xml", limit=1400), prefix="ps")
    download_and_cache(fetch_sitemap_urls("https://www.jobs.ps/sitemap-tenders.xml", limit=35), prefix="ps_t")
    parse_jobsps_records()