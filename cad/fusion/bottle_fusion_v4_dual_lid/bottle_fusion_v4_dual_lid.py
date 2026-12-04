"""Smart Water Bottle V4 (dual-lid revision) - parametric Fusion 360 generator.

RUN: Fusion 360 > Utilities > Add-Ins > Scripts and Add-Ins > "+" > Script or add-in from device
     > select this folder (cad/fusion/bottle_fusion_v4_dual_lid) > Run.

The script creates a new design named SMART_WATER_BOTTLE_V4, builds every
component in assembled position (Z up, millimetres, front = -Y), verifies the
geometry and writes the exports:

    out/fusion   native archive (.f3d)
    out/step     assembly and individual printed parts
    out/stl      printable parts, cartridge variants, test coupons
    out/renders  views, sections and the exploded view
    documentation/INTERFERENCE_REPORT.md and out/validation_results.json
    logs/generation.log

Parameters live in design_parameters.json (see modules/parameters.py).  Change a
value and run the script again; the model is regenerated from the parameters.
Create an empty file named ``quiet.flag`` next to this script to suppress the
final message box.
"""
import importlib.util
import json
import os
import sys
import time
import traceback
import types

import adsk.core
import adsk.fusion

HERE = os.path.dirname(os.path.realpath(__file__))
PACKAGE = "swb_v4dl_modules"
STATE = "_swb_v4_state"
PHASES = ["build", "validate", "export", "images"]


def _load_package():
    """Load ./modules as a uniquely named package so it cannot clash with other add-ins."""
    for name in [name for name in sys.modules if name == PACKAGE or name.startswith(PACKAGE + ".")]:
        del sys.modules[name]
    folder = os.path.join(HERE, "modules")
    spec = importlib.util.spec_from_file_location(PACKAGE, os.path.join(folder, "__init__.py"),
                                                  submodule_search_locations=[folder])
    package = importlib.util.module_from_spec(spec)
    sys.modules[PACKAGE] = package
    spec.loader.exec_module(package)
    return package


def _module(name):
    return importlib.import_module(PACKAGE + "." + name)


def _state():
    return sys.modules.setdefault(STATE, types.ModuleType(STATE))


def _write_log(lines, phase):
    os.makedirs(os.path.join(HERE, "logs"), exist_ok=True)
    mode = "w" if phase == "build" else "a"
    with open(os.path.join(HERE, "logs", "generation.log"), mode, encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")


def _write_status(phase, ok, detail):
    with open(os.path.join(HERE, "logs", "phase_status.json"), "w", encoding="utf-8") as handle:
        json.dump({"phase": phase, "ok": ok, "detail": detail, "time": time.strftime("%Y-%m-%d %H:%M:%S")}, handle, indent=2)


def phase_build(lines):
    app = adsk.core.Application.get()
    state = _state()
    parameters = _module("parameters")
    assembly = _module("assembly")

    json_path = os.path.join(HERE, "design_parameters.json")
    values = parameters.load(json_path)
    parameters.save(values, json_path)

    previous = getattr(state, "doc", None)
    document = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
    if previous is not None:
        try:
            if previous.isValid:
                previous.close(False)       # only ever a document this script created
        except Exception:
            pass
    state.doc = document
    design = adsk.fusion.Design.cast(app.activeProduct)
    design.designType = adsk.fusion.DesignTypes.ParametricDesignType
    design.fusionUnitsManager.distanceDisplayUnits = adsk.fusion.DistanceUnits.MillimeterDistanceUnits

    lines.append("Smart Water Bottle V4 dual-lid build - %s - Fusion %s" % (time.strftime("%Y-%m-%d %H:%M:%S"), app.version))
    ctx = assembly.Context(design, values, lines)
    for key, value in parameters.summary(ctx.d).items():
        lines.append("  %-24s %s" % (key, value))
    assembly.build_all(ctx)
    state.ctx = ctx
    try:
        app.activeViewport.fit()
    except Exception:
        pass
    lines.append("build failures: %s" % (ctx.failures or "none"))
    return not ctx.failures


def phase_validate(lines):
    ctx = _state().ctx
    ctx.lines = lines
    validation = _module("validation")
    results = validation.run(ctx, HERE, lines)
    _state().results = results
    return results["summary"]["ok"]


def phase_export(lines):
    ctx = _state().ctx
    ctx.lines = lines
    export = _module("export")
    return export.export_cad(ctx, HERE, lines)


def phase_images(lines):
    ctx = _state().ctx
    ctx.lines = lines
    export = _module("export")
    return export.export_images(ctx, HERE, lines)


def phase_save(lines):
    """Optional: save the generated design to the active Fusion project (not part of the default run)."""
    app = adsk.core.Application.get()
    document = _state().doc
    project = app.data.activeProject
    if document is None or not document.isValid or project is None:
        lines.append("nothing to save, or no active project")
        return False
    name = "SMART_WATER_BOTTLE_V4_DUAL_LID"
    ok = document.saveAs(name, project.rootFolder, "Smart Water Bottle V4 dual-lid revision, generated by bottle_fusion_v4_dual_lid.py", "")
    lines.append("saved as %s in project %s: %s" % (name, project.name, ok))
    if ok:
        _state().doc = None          # a saved design is never closed by a later regeneration
    return bool(ok)


def run_phase(phase):
    """Run one phase; used for staged execution and by run()."""
    lines = ["", "===== phase: %s =====" % phase]
    ok = False
    try:
        if phase == "build":
            _load_package()
        ok = {"build": phase_build, "validate": phase_validate, "export": phase_export,
              "images": phase_images, "save": phase_save}[phase](lines)
    except Exception:
        lines.append("EXCEPTION in phase %s\n%s" % (phase, traceback.format_exc()))
    _write_log(lines, phase)
    _write_status(phase, ok, lines[-12:])
    return ok, lines


def run(context):
    app = adsk.core.Application.get()
    report = []
    for phase in PHASES:
        ok, lines = run_phase(phase)
        report.append("%-9s %s" % (phase, "ok" if ok else "CHECK LOG"))
    if not os.path.exists(os.path.join(HERE, "quiet.flag")):
        app.userInterface.messageBox("\n".join(report) + "\n\nSee logs/generation.log", "Smart Water Bottle V4 dual lid")
