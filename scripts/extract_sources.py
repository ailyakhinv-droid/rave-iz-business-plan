#!/usr/bin/env python3
import argparse
import csv
import hashlib
import html
import io
import re
import subprocess
import zipfile
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
FOLDER_ID = "1hO-9nWAJmUnyVVpKfHEdaAjmQxgmF-1a"
FOLDER_URL = f"https://drive.google.com/drive/folders/{FOLDER_ID}"


def inventory() -> list[dict[str, str]]:
    response = requests.get(FOLDER_URL, timeout=60)
    response.raise_for_status()
    text = response.text
    records = []
    seen = set()
    for match in re.finditer('data-id="([^"]+)"', text):
        file_id = match.group(1)
        if file_id in seen:
            continue
        chunk = text[match.start():match.start() + 700]
        name_match = re.search('data-tooltip="([^"]+)"', chunk)
        if not name_match:
            continue
        label = html.unescape(name_match.group(1))
        name = re.sub(r" (PDF|Microsoft Word|Image)$", "", label)
        if not re.search(r"\.(pdf|docx|png|jpe?g)$", name, re.I):
            continue
        seen.add(file_id)
        records.append({
            "source_id": f"drive-{file_id}",
            "drive_file_id": file_id,
            "name": name,
            "url": f"https://drive.google.com/file/d/{file_id}/view",
            "download_url": f"https://drive.usercontent.google.com/download?id={file_id}&export=download&confirm=t",
        })
    if len(records) != 50:
        raise RuntimeError(f"Ожидалось 50 файлов, получено {len(records)}")
    return records


def extract_text(path: Path, payload: bytes) -> tuple[str, str]:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        result = subprocess.run(
            ["pdftotext", "-layout", "-", "-"], input=payload,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True,
        )
        text = result.stdout.decode("utf-8", "replace")
        return text, "pdftotext" if text.strip("\f\n ") else "image_only"
    if suffix == ".docx":
        with zipfile.ZipFile(io.BytesIO(payload)) as archive:
            xml = archive.read("word/document.xml").decode("utf-8")
        xml = re.sub(r"</w:p[^>]*>", "\n", xml)
        xml = re.sub(r"<w:tab[^>]*/>", "\t", xml)
        return html.unescape(re.sub(r"<[^>]+>", "", xml)), "docx_xml"
    return "", "image"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--download", action="store_true")
    args = parser.parse_args()
    raw_dir = ROOT / "data" / "raw" / "drive"
    text_dir = ROOT / "data" / "extracted"
    if args.download:
        raw_dir.mkdir(parents=True, exist_ok=True)
        text_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for record in inventory():
        row = dict(record)
        row.update({"sha256": "", "bytes": "", "local_path": "", "extraction": "not_downloaded", "text_path": ""})
        if args.download:
            response = requests.get(record["download_url"], timeout=180)
            response.raise_for_status()
            payload = response.content
            suffix = Path(record["name"]).suffix.lower()
            local = raw_dir / f"{record['drive_file_id']}{suffix}"
            local.write_bytes(payload)
            text, method = extract_text(local, payload)
            text_path = text_dir / f"{record['drive_file_id']}.txt"
            text_path.write_text(text, encoding="utf-8")
            row.update({
                "sha256": hashlib.sha256(payload).hexdigest(),
                "bytes": str(len(payload)),
                "local_path": str(local.relative_to(ROOT)),
                "extraction": method,
                "text_path": str(text_path.relative_to(ROOT)),
            })
            print(method, record["name"])
        rows.append(row)
    output = ROOT / "data" / "source" / "manifest.csv"
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"Записано {len(rows)} файлов: {output}")


if __name__ == "__main__":
    main()
