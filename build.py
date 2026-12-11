# SPDX-License-Identifier: GPL-3.0-or-later

import argparse
import concurrent.futures
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "libSceLibcInternal"))

import manifest
import prx

FREEBSD_REPOSITORY = "https://github.com/freebsd/freebsd-src.git"


def run(command, **kwargs):
    result = subprocess.run(command, capture_output=True, text=True, **kwargs)
    if result.returncode != 0:
        shown = " ".join(str(part) for part in command)
        raise RuntimeError(f"{shown[:400]}\n{result.stdout}{result.stderr}")
    return result.stdout


def find_tool(explicit, names):
    if explicit:
        return explicit
    for name in names:
        found = shutil.which(name)
        if found:
            return found
    sys.exit(f"build: none of {', '.join(names)} is on PATH")


def fetch_freebsd(destination):
    if (destination / "lib" / "libc").is_dir():
        return
    destination.parent.mkdir(parents=True, exist_ok=True)
    run(["git", "clone", "--quiet", "-c", "core.autocrlf=false", "--depth", "1", "--filter=blob:none", "--sparse",
         "--branch", manifest.FREEBSD_TAG, FREEBSD_REPOSITORY, str(destination)])
    run(["git", "-C", str(destination), "sparse-checkout", "set", *manifest.FREEBSD_PATHS])


def apply_patches(freebsd):
    for patch in manifest.PATCHES:
        patch_path = ROOT / patch
        touched = [line.split("\t")[2] for line in run(["git", "-C", str(freebsd), "apply", "--numstat", str(patch_path)]).splitlines()]
        run(["git", "-C", str(freebsd), "checkout", "--", *touched])
        run(["git", "-C", str(freebsd), "apply", str(patch_path)])


def stub_names(nm, stub):
    names = set()
    for line in run([nm, "-D", "--defined-only", str(stub)]).splitlines():
        parts = line.split()
        if len(parts) >= 3:
            names.add(parts[-1])
    return names


def defined_globals(nm, files):
    names = set()
    for line in run([nm, "--defined-only", "--extern-only", "--format=just-symbols", *map(str, files)]).splitlines():
        line = line.strip()
        if line and not line.endswith(":"):
            names.add(line)
    return names


def compile_one(job):
    command, source, output = job
    output.parent.mkdir(parents=True, exist_ok=True)
    result = subprocess.run([*command, "-c", str(source), "-o", str(output)], capture_output=True, text=True)
    return source, output, result.returncode, result.stdout + result.stderr


def main():
    parser = argparse.ArgumentParser(description="Build libSceLibcInternal.prx.")
    parser.add_argument("--sdk", default=os.environ.get("PS5_PAYLOAD_SDK"), help="ps5-payload-sdk root")
    parser.add_argument("--freebsd", type=Path, default=ROOT / "build" / "freebsd-src")
    parser.add_argument("--out", type=Path, default=ROOT / "build")
    parser.add_argument("--cc")
    parser.add_argument("--ld")
    parser.add_argument("--ar")
    parser.add_argument("--nm")
    parser.add_argument("--jobs", type=int, default=os.cpu_count() or 4)
    arguments = parser.parse_args()
    if not arguments.sdk:
        sys.exit("build: pass --sdk or set PS5_PAYLOAD_SDK")

    sdk = Path(arguments.sdk)
    sysroot = sdk / "target"
    cc = find_tool(arguments.cc, ["clang-18", "clang"])
    ld = find_tool(arguments.ld, ["ld.lld-18", "ld.lld"])
    ar = find_tool(arguments.ar, ["llvm-ar-18", "llvm-ar"])
    nm = find_tool(arguments.nm, ["llvm-nm-18", "llvm-nm"])
    freebsd = arguments.freebsd.resolve()
    fetch_freebsd(freebsd)
    apply_patches(freebsd)
    out = arguments.out.resolve()
    objects_root = out / "obj"

    jobs = []
    archives = []
    for component in manifest.components(ROOT, freebsd, sysroot):
        flags = [cc, *manifest.COMMON_FLAGS, "-isystem", str(sysroot / "include"),
                 *(f"-I{path}" for path in component.includes), *component.flags]
        members = []
        for source in component.sources:
            relative = source.relative_to(freebsd) if source.is_relative_to(freebsd) else source.relative_to(ROOT)
            digest = hashlib.sha1(str(relative).encode()).hexdigest()[:8]
            output = objects_root / component.name / f"{source.stem}-{digest}.o"
            language = ["-x", "assembler-with-cpp"] if source.suffix == ".S" else []
            jobs.append(([*flags, *language], source, output))
            members.append(output)
        archives.append((component, members))

    failures = []
    with concurrent.futures.ThreadPoolExecutor(arguments.jobs) as pool:
        for source, _, code, log in pool.map(compile_one, jobs):
            if code != 0:
                failures.append(f"== {source}\n{log}")
    if failures:
        sys.exit("build: compilation failed\n" + "\n".join(failures))

    archive_paths = []
    whole_objects = []
    for component, members in archives:
        if component.whole:
            whole_objects += members
            continue
        archive = out / "lib" / f"lib{component.name}.a"
        archive.parent.mkdir(parents=True, exist_ok=True)
        archive.unlink(missing_ok=True)
        run([ar, "rcs", str(archive), *map(str, members)])
        archive_paths.append(archive)
    prebuilt = [sysroot / "lib" / name for name in manifest.SDK_ARCHIVES]

    candidates = stub_names(nm, sysroot / "lib" / manifest.EXPORT_STUB) | set(manifest.EXTRA_EXPORTS)
    defined = defined_globals(nm, [*whole_objects, *archive_paths, *prebuilt])
    exports = sorted((candidates & defined) - set(manifest.EXPORT_EXCLUDE))
    package = out / "modules" / manifest.MODULE
    package.mkdir(parents=True, exist_ok=True)
    exports_file = package / "exports.txt"
    exports_file.write_text("\n".join(exports) + "\n", newline="\n")
    version_script = out / "exports.ver"
    version_script.write_text("{\n  global:\n" + "".join(f"    \"{name}\";\n" for name in exports) +
                              "  local: *;\n};\n")

    shared = out / f"{manifest.MODULE}.so"
    import_stubs = [sysroot / "lib" / stub for _, _, stub in manifest.IMPORTS]
    link = [ld, "-m", "elf_x86_64", "-shared", "-soname", manifest.MODULE, "-z", "now", "-z", "max-page-size=0x4000",
            "-z", "defs", "--hash-style=sysv", "--eh-frame-hdr", "--gc-sections", "-nostdlib", "--no-dependent-libraries", "--error-limit=0",
            "--version-script", str(version_script), "-init", manifest.INIT_SYMBOL, "-o", str(shared)]
    for script in manifest.LINKER_SCRIPTS:
        link.append(str(ROOT / script))
    for name in exports:
        link += ["-u", name]
    link += [*map(str, whole_objects), "--start-group", *map(str, archive_paths), *map(str, prebuilt),
             "--end-group", *map(str, import_stubs)]
    run(link)

    visible = prx.defined_dynamic_names(shared)
    hidden = sorted(set(exports) - visible)
    (out / "hidden.txt").write_text("".join(f"{name}\n" for name in hidden))
    exports = sorted(set(exports) & visible)
    exports_file.write_text("\n".join(exports) + "\n", newline="\n")

    imports = [(module, library, prx.defined_dynamic_names(sysroot / "lib" / stub))
               for module, library, stub in manifest.IMPORTS]
    try:
        image, exported = prx.convert(shared.read_bytes(), manifest.MODULE, manifest.LIBRARY, set(exports), imports,
                                      f"{manifest.MODULE}.prx")
        prx.verify(image, exported)
    except prx.ConversionError as error:
        sys.exit(f"build: {error}")
    module_path = package / f"{manifest.MODULE}.prx"
    module_path.write_bytes(image)

    report = {
        "module": manifest.MODULE,
        "exports": len(exported),
        "candidates": len(candidates),
        "hidden": hidden,
        "freebsd": manifest.FREEBSD_TAG,
    }
    (package / "report.json").write_text(json.dumps(report, indent=2) + "\n", newline="\n")
    print(f"build: {module_path} exports {len(exported)} of {len(candidates)} libSceLibcInternal symbols")


if __name__ == "__main__":
    main()
