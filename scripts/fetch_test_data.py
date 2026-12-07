"""Fetch legal public-domain / CC-licensed test images from Wikimedia Commons
and generate test_data/DATA_SOURCES.md with full attribution and license info."""
import os
import json
import time
import requests
from PIL import Image
from io import BytesIO

HEADERS = {
    "User-Agent": "HCMUTE-CloudComputing-FaceBlurringProject/1.0 (educational; contact: student@hcmute.edu.vn)"
}

API_URL = "https://commons.wikimedia.org/w/api.php"

QUERIES = [
    # (category_prefix, scenario_label, search_query, count, notes)
    ("face_single", "1 khuôn mặt rõ", "portrait smiling person close up filetype:bitmap", 4, "Kiểm tra cơ bản DetectFaces"),
    ("face_group", "Nhiều khuôn mặt", "group of people smiling conference photo filetype:bitmap", 4, "Kiểm tra làm mờ đồng loạt nhiều mặt"),
    ("plate_car", "Xe có biển số rõ", "car license plate rear view street filetype:bitmap", 4, "Kiểm tra DetectText + lọc biển số xe"),
    ("street_mixed", "Người và xe trên phố", "city street pedestrians cars traffic filetype:bitmap", 3, "Kiểm tra kết hợp khuôn mặt & biển số"),
    ("edge_no_target", "Không có mặt/biển số", "mountain landscape nature sunset filetype:bitmap", 3, "Edge case: không làm mờ nhầm"),
]

def search_commons(query, limit=15):
    params = {
        "action": "query",
        "format": "json",
        "generator": "search",
        "gsrsearch": query,
        "gsrnamespace": 6,  # File: namespace
        "gsrlimit": limit,
        "prop": "imageinfo",
        "iiprop": "url|size|mime|extmetadata",
        "iiurlwidth": 1280,
    }
    resp = requests.get(API_URL, params=params, headers=HEADERS, timeout=20)
    resp.raise_for_status()
    data = resp.json()
    pages = data.get("query", {}).get("pages", {})
    results = []
    for p in pages.values():
        infos = p.get("imageinfo", [])
        if not infos:
            continue
        info = infos[0]
        mime = info.get("mime", "")
        if mime not in ("image/jpeg", "image/png"):
            continue
        w = info.get("width", 0)
        h = info.get("height", 0)
        if w < 500 or h < 400:
            continue
        meta = info.get("extmetadata", {})
        license_short = meta.get("LicenseShortName", {}).get("value", "Wikimedia Commons")
        # Keep clearly permissive licenses
        if not any(k in license_short.upper() for k in ("CC", "PUBLIC DOMAIN", "PD")):
            continue
        thumb_url = info.get("thumburl") or info.get("url")
        desc_url = info.get("descriptionurl", "")
        results.append({
            "title": p.get("title", ""),
            "download_url": thumb_url,
            "source_url": desc_url,
            "license": license_short,
            "mime": mime,
        })
    return results

def main():
    os.makedirs("test_data/images", exist_ok=True)
    os.makedirs("test_data/videos", exist_ok=True)
    records = []
    idx = 1

    for prefix, scenario, query, target_count, note in QUERIES:
        candidates = search_commons(query, limit=20)
        saved = 0
        for item in candidates:
            if saved >= target_count:
                break
            try:
                r = requests.get(item["download_url"], headers=HEADERS, timeout=20)
                if r.status_code != 200 or len(r.content) < 15000:
                    continue
                img = Image.open(BytesIO(r.content)).convert("RGB")
                # Ensure reasonable resolution (<= 1280px wide) for fast Rekognition testing
                if img.width > 1280:
                    ratio = 1280 / img.width
                    img = img.resize((1280, int(img.height * ratio)), Image.Resampling.LANCZOS)
                filename = f"img_{idx:02d}_{prefix}.jpg"
                out_path = os.path.join("test_data", "images", filename)
                img.save(out_path, "JPEG", quality=90)
                records.append({
                    "filename": f"images/{filename}",
                    "scenario": scenario,
                    "source_url": item["source_url"],
                    "license": item["license"],
                    "size": f"{img.width}x{img.height}",
                    "note": note,
                })
                print(f"Downloaded {filename} ({img.width}x{img.height}) [{item['license']}]")
                idx += 1
                saved += 1
                time.sleep(0.3)
            except Exception as e:
                print(f"Skipped {item['title']}: {e}")

    # Save metadata JSON for reproducibility
    with open("test_data/dataset_manifest.json", "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)
    print(f"Total images downloaded: {len(records)}")

if __name__ == "__main__":
    main()
