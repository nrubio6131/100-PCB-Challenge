"""Add a project prefix to grouped KiCad BOM references."""

import csv
import json
from pathlib import Path
import re
import sys


def project_prefix(project_file: Path) -> str:
    project = json.loads(project_file.read_text(encoding="utf-8-sig"))
    project_variable = str(project.get("text_variables", {}).get("BOM_PREFIX", "")).strip()
    if project_variable.lower() in {"**prj**", "[review]", "[set_project_code]"}:
        raise ValueError("Set BOM_PREFIX to this project's short code before building the datapack")
    if project_variable:
        prefix = project_variable
    else:
        prefix = title_block_prefix(project_file)
    if not prefix or any(char in prefix for char in ":;,\r\n"):
        raise ValueError("BOM_PREFIX, PCB Comment2, or PCB Title must yield a short prefix without colon, comma or semicolon")
    return prefix


def title_block_prefix(project_file: Path) -> str:
    board_file = project_file.with_suffix(".kicad_pcb")
    board = board_file.read_text(encoding="utf-8-sig")
    title_block = re.search(r"\(title_block\s*(.*?)\n\s*\)", board, re.DOTALL)
    if not title_block:
        raise ValueError(f"No title block in {board_file}")

    def field(pattern: str) -> str:
        match = re.search(pattern, title_block.group(1))
        return match.group(1).strip() if match else ""

    explicit = field(r'\(comment\s+2\s+"((?:\\.|[^"\\])*)"\)')
    title = field(r'\(title\s+"((?:\\.|[^"\\])*)"\)')
    prefix = explicit or title.split("_", 1)[0] or project_file.stem.split("_", 1)[0]
    return prefix


def format_bom(csv_path: Path, project_file: Path) -> str:
    prefix = project_prefix(project_file)

    with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        headers = reader.fieldnames
        if not headers or "Reference" not in headers or "Qty" not in headers:
            raise ValueError("BOM must contain Reference and Qty columns")
        rows = list(reader)

    for row in rows:
        references = [ref.strip() for ref in row["Reference"].split(";") if ref.strip()]
        if len(references) != int(row["Qty"]):
            raise ValueError(f"Quantity mismatch for {row['Reference']}")
        row["Reference"] = f"{prefix}:{','.join(references)}"

    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=headers, quoting=csv.QUOTE_ALL)
        writer.writeheader()
        writer.writerows(rows)
    return prefix


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("Usage: python format_bom.py BOM.csv PROJECT.kicad_pro")
    print(format_bom(Path(sys.argv[1]), Path(sys.argv[2])))
