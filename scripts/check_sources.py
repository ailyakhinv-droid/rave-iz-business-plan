#!/usr/bin/env python3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data" / "source" / "manifest.csv"
REQUIRED = ["source_id", "drive_file_id", "name", "url", "download_url", "sha256", "bytes", "extraction"]


def main() -> None:
    frame = pd.read_csv(MANIFEST)
    missing = set(REQUIRED) - set(frame.columns)
    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")
    if len(frame) != 50 or frame["drive_file_id"].nunique() != 50:
        raise ValueError("Manifest must contain 50 unique Drive files")
    if frame["source_id"].duplicated().any() or frame["name"].isna().any():
        raise ValueError("Duplicate source IDs or missing names")
    if (frame["sha256"].str.len() != 64).any() or (frame["bytes"] <= 0).any():
        raise ValueError("Every source must have SHA-256 and non-zero size")
    duplicates = frame.groupby("sha256")["name"].agg(list)
    duplicates = duplicates[duplicates.str.len() > 1]
    lines = [
        "# Инвентарь исходных документов",
        "",
        "Дата загрузки и контрольных сумм: 01.12.2026. Оригиналы не публикуются в Git.",
        "",
        f"- Файлов: **{len(frame)}**; уникальных по SHA-256: **{frame['sha256'].nunique()}**.",
        f"- Групп побайтовых дублей: **{len(duplicates)}**.",
        f"- PDF без текстового слоя: **{(frame['extraction'] == 'image_only').sum()}**; их ключевые страницы проверены визуально по отдельным слайдам.",
        "- Базовая концепция: **«Рейв-Из» (от слова «рейв»)**. Найденные в PDF версии «Арктической синергии» и Polar Business & Vitality Hub — исходные материалы, не самостоятельные базовые проекты.",
        "",
        "## Дубли",
        "",
    ]
    for names in duplicates:
        lines.append("- " + " = ".join(names))
    lines.extend(["", "## Файлы", "", "| source_id | Файл | Извлечение | Байт |", "|---|---|---:|---:|"])
    for row in frame.itertuples(index=False):
        lines.append(f"| `{row.source_id}` | {row.name} | {row.extraction} | {row.bytes} |")
    output = ROOT / "docs" / "audit" / "document_inventory.md"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"OK: 50 файлов, {frame['sha256'].nunique()} уникальных, {len(duplicates)} группы дублей")


if __name__ == "__main__":
    main()
