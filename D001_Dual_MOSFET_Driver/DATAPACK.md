# Manufacturing datapack

Before generating the datapack, save the schematic and PCB. In KiCad, review **File → Board Setup → Physical Stackup**. This is where the design stores its layer count, thickness, materials, solder mask, silkscreen, and surface finish.

Edit `PCB_manufacturing_settings.txt` in the project directory. Check that its board data matches the final PCB, and replace every `[REVIEW...]` entry with the approved instruction or `None` where applicable. The build script copies this file into the datapack and includes it in the production ZIP. It does not calculate these values automatically.

The `User.2` layer can hold drawings or visible notes on the PCB. The build script does not read text from that layer. If you add a manufacturing note there, also record it in `PCB_manufacturing_settings.txt` for the manufacturer.

For the BOM reference prefix, set `BOM_PREFIX` under **Schematic Setup → Project → Text Variables**. If it is empty, the build script uses `Comment2` from the PCB title block or the first part of `Title`.

Run `python build_datapack.py` from the project directory. The script stops if `datapack_work` or today's dated datapack directory already exists, so it will not overwrite an earlier output.

Install InteractiveHtmlBom with KiCad 10's Plugin and Content Manager on each computer that will build the datapack. Run `python build_datapack.py --check-tools` to confirm that the script can find KiCad, its bundled Python, and InteractiveHtmlBom without generating any output. If KiCad or the plugin is installed in a custom location, set `KICAD_CLI` to the full path of `kicad-cli.exe` and/or `KICAD_IBOM_SCRIPT` to the full path of `generate_interactive_bom.py` before running the build.

For a BOM-only export, open the jobset in KiCad and run the **BOM only** destination. It writes BOM_only/bom.csv with grouped quantities and the project reference prefix. The full build script runs only the **Datapack** destination.

The Gerber job disables **Plot drawing sheet** so the page border and title block do not appear in fabrication layers. Before release, inspect the Gerbers and confirm that `Edge.Cuts` contains only the intended board outline.

The drill job exports PTH and NPTH Excellon files and maps separately. The assembly PDFs use automatic scaling, black and white, visible reference designators, and hidden footprint values. The bottom PDF is mirrored for viewing from the bottom side. Review the PDF layout and reference legibility before release.

The full datapack contains three manufacturing BOMs in `02_Manufacture/03_BOM`: `bom_grouped.csv` (full grouped fields), `bom_ungrouped.csv` (one reference per row), and `bom_purchasing.csv` (orderable parts grouped by manufacturer, MPN, and supplier codes). Only the purchasing BOM prefixes references with `BOM_PREFIX`. The separate **BOM only** destination remains unchanged. All three manufacturing BOMs are included in the production ZIP.
