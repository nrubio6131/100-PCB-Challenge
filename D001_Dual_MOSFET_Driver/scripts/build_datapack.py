"""Run the KiCad 10 jobset and assemble the company datapack."""

from datetime import datetime
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

from format_bom import make_manufacturing_boms, project_prefix


def find_kicad_cli() -> Path:
    candidates = []
    if os.environ.get("KICAD_CLI"):
        candidates.append(Path(os.environ["KICAD_CLI"]))
    on_path = shutil.which("kicad-cli")
    if on_path:
        candidates.append(Path(on_path))
    for root_name in ("ProgramFiles", "ProgramFiles(x86)"):
        if os.environ.get(root_name):
            candidates.append(Path(os.environ[root_name]) / "KiCad" / "10.0" / "bin" / "kicad-cli.exe")
    for candidate in candidates:
        if candidate.is_file():
            return candidate.resolve()
    sys.exit("KiCad 10 CLI not found. Set KICAD_CLI to the full path of kicad-cli.exe.")


def windows_documents() -> Path | None:
    if os.name != "nt":
        return None
    import ctypes

    buffer = ctypes.create_unicode_buffer(32768)
    if ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, buffer) == 0:
        return Path(buffer.value)
    return None


def find_ibom_script() -> Path:
    override = os.environ.get("KICAD_IBOM_SCRIPT")
    if override:
        script = Path(override)
        if script.is_file():
            return script.resolve()
        sys.exit(f"KICAD_IBOM_SCRIPT does not exist: {script}")

    roots = []
    for var_name in ("KICAD10_3RD_PARTY", "KICAD_DOCUMENTS_HOME"):
        if os.environ.get(var_name):
            root = Path(os.environ[var_name])
            roots.extend((root, root / "10.0" / "3rdparty"))

    config_file = Path(os.environ.get("APPDATA", "")) / "kicad" / "10.0" / "kicad_common.json"
    if config_file.is_file():
        config = json.loads(config_file.read_text(encoding="utf-8-sig"))
        configured = config.get("environment", {}).get("vars", {}).get("KICAD10_3RD_PARTY")
        if configured:
            roots.append(Path(configured))

    documents = windows_documents()
    if documents:
        roots.append(documents / "KiCad" / "10.0" / "3rdparty")
    roots.extend((
        Path.home() / "Documents" / "KiCad" / "10.0" / "3rdparty",
        Path.home() / ".local" / "share" / "kicad" / "10.0" / "3rdparty",
    ))

    for root in roots:
        script = root / "plugins" / "org_openscopeproject_InteractiveHtmlBom" / "generate_interactive_bom.py"
        if script.is_file():
            return script.resolve()
    sys.exit("InteractiveHtmlBom was not found. Install it with KiCad's Plugin and Content Manager, or set KICAD_IBOM_SCRIPT to generate_interactive_bom.py.")


project = Path(__file__).resolve().parent.parent
project_files = list(project.glob("*.kicad_pro"))
if len(project_files) != 1:
    sys.exit("Expected exactly one .kicad_pro file in the project directory.")
project_file = project_files[0]
name = project_file.stem
jobset = project / "datapack.kicad_jobset"
settings_source = project / "PCB_manufacturing_settings.txt"
cli = find_kicad_cli()
kicad_python = cli.with_name("python.exe")
ibom_script = find_ibom_script()
work = project / "datapack_work"
destination = project / f"{name}_datapack_{datetime.now():%Y%m%d}"

if not kicad_python.is_file():
    sys.exit(f"KiCad Python not found next to kicad-cli: {kicad_python}")
if sys.argv[1:] == ["--check-tools"]:
    print(f"KiCad CLI: {cli}\nKiCad Python: {kicad_python}\nInteractiveHtmlBom: {ibom_script}")
    sys.exit(0)
if not project_file.is_file() or not jobset.is_file() or not settings_source.is_file():
    sys.exit("Missing project, jobset, or manufacturing settings.")
project_prefix(project_file)
if work.exists() or destination.exists():
    sys.exit("Output already exists. Move or remove it before running again.")

result = subprocess.run([str(cli), "jobset", "run", "--file", str(jobset), "--output", "Datapack", str(project_file)])
if result.returncode:
    sys.exit(result.returncode)
if not work.is_dir():
    sys.exit("Jobset did not create datapack_work.")

sch = work / f"{name}.pdf"
sch_dir = work / "01_DOC" / "01_SCH"
sch_dir.mkdir(parents=True, exist_ok=True)
if sch.is_file():
    sch.rename(sch_dir / sch.name)

for folder in ("01_DOC/03_documentation", "02_Manufacture/05_production_package"):
    (work / folder).mkdir(parents=True, exist_ok=True)

ibom_dir = work / "02_Manufacture" / "04_manual_placement"
ibom_result = subprocess.run([
    str(kicad_python), str(ibom_script), str(project / f"{name}.kicad_pcb"),
    "--no-browser", "--dest-dir", str(ibom_dir),
    "--name-format", f"{name}_ibom",
    "--extra-fields", "manufacturer,mpn,digikey#,mouser#,lcsc#",
])
if ibom_result.returncode or not (ibom_dir / f"{name}_ibom.html").is_file():
    sys.exit("InteractiveHtmlBom generation failed.")

make_manufacturing_boms(work / "02_Manufacture" / "03_BOM" / "bom_grouped.csv", project_file)

gerbers = work / "02_Manufacture" / "01_gerber"
with zipfile.ZipFile(gerbers / f"{name}_gerbers.zip", "w", zipfile.ZIP_DEFLATED) as archive:
    for path in sorted(gerbers.iterdir()):
        if path.is_file() and path.suffix.lower() != ".zip":
            archive.write(path, path.name)

settings = work / "02_Manufacture" / "PCB_manufacturing_settings.txt"
shutil.copyfile(settings_source, settings)
if "[REVIEW" in settings.read_text(encoding="utf-8"):
    print("WARNING: PCB_manufacturing_settings.txt contains [REVIEW] entries.")

manufacture = work / "02_Manufacture"
production_zip = manufacture / "05_production_package" / f"{name}_production.zip"
with zipfile.ZipFile(production_zip, "w", zipfile.ZIP_DEFLATED) as archive:
    for folder in ("01_gerber", "02_pnp", "03_BOM", "04_manual_placement"):
        for path in sorted((manufacture / folder).rglob("*")):
            if path.is_file() and not (folder == "01_gerber" and path.suffix.lower() == ".zip"):
                archive.write(path, path.relative_to(manufacture))
    archive.write(settings, settings.name)

shutil.move(str(work), str(destination))
print(destination)
print("Review manufacturing settings and add user documentation before release.")
