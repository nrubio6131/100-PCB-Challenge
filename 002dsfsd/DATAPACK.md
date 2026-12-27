# Manufacturing datapack

Before generating the datapack, save the schematic and PCB. In KiCad, review **File → Board Setup → Physical Stackup**. This is where the design stores its layer count, thickness, materials, solder mask, silkscreen, and surface finish.

Edit `PCB_manufacturing_settings.txt` in the project directory. Check that its board data matches the final PCB, and replace every `[REVIEW...]` entry with the approved instruction or `None` where applicable. The build script copies this file into the datapack and includes it in the production ZIP. It does not calculate these values automatically.

The `User.2` layer can hold drawings or visible notes on the PCB. The build script does not read text from that layer. If you add a manufacturing note there, also record it in `PCB_manufacturing_settings.txt` for the manufacturer.

For the BOM reference prefix, set `BOM_PREFIX` under **Schematic Setup → Project → Text Variables**. If it is empty, the build script uses `Comment2` from the PCB title block or the first part of `Title`.
The template value `**prj**` is a placeholder. Replace it with the new project's short code before generating a datapack.

Run `python scripts/build_datapack.py` from the project directory. The script stops if `datapack_work` or today's dated datapack directory already exists, so it will not overwrite an earlier output.
On Windows, double-click `build_datapack.cmd` to run the same build and keep the result visible in the command window. Double-click `export_bom.cmd` to run only the **BOM only** jobset destination. It stops if `BOM_only` already exists; move or remove that folder before another export. Both command files must stay next to the project's `.kicad_pro` file.
Keep `datapack.kicad_jobset` and `PCB_manufacturing_settings.txt` next to the project's `.kicad_pro` file, and keep `build_datapack.py` and `format_bom.py` together in `scripts/`. The script uses the `.kicad_pro` filename as the project name.

Install InteractiveHtmlBom with KiCad 10's Plugin and Content Manager on each computer that will build the datapack. Run `python scripts/build_datapack.py --check-tools` to confirm that the script can find KiCad, its bundled Python, and InteractiveHtmlBom without generating any output. If KiCad or the plugin is installed in a custom location, set `KICAD_CLI` to the full path of `kicad-cli.exe` and/or `KICAD_IBOM_SCRIPT` to the full path of `generate_interactive_bom.py` before running the build.

For a BOM-only export, open `datapack.kicad_jobset` in KiCad and run the **BOM only** destination. It writes `BOM_only/bom.csv` with grouped quantities and the project reference prefix. The full build script runs only the **Datapack** destination.

To add this workflow to an existing KiCad project, copy the `scripts/` folder, `datapack.kicad_jobset`, `build_datapack.cmd`, `export_bom.cmd`, `PCB_manufacturing_settings.txt`, and this guide into the folder containing its `.kicad_pro` file. Set `BOM_PREFIX` for that project and review the manufacturing settings before building. Keep exactly one `.kicad_pro` file in that folder.
