"""Compile and execute every multi-language implementation.

Nothing in the Learn Mode code tabs is shown to a reader until it has been
compiled and run here against randomised inputs. Code presented as
authoritative but never executed is the exact failure mode this project
refuses elsewhere.

    python tools/verify_implementations.py [--lang cpp] [--slug merge-sort]
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from algogenesis.learn.implementations import (  # noqa: E402
    HARNESS,
    IMPL,
    LANGUAGES,
    LANGUAGE_LABEL,
)

TIMEOUT = 120


def java_tools() -> tuple[str | None, str | None]:
    """Locate javac and the java that belongs to the *same* JDK.

    On Windows it is common for PATH to carry an old Oracle JRE shim while a
    modern JDK supplies javac. Compiling with javac 25 and running on JRE 8
    fails with an unhelpful class-loading error, so the runtime is resolved
    from the compiler's own bin directory rather than from PATH.
    """
    javac = shutil.which("javac")
    if not javac:
        return None, None
    sibling = Path(javac).with_name("java.exe" if sys.platform == "win32" else "java")
    if sibling.exists():
        return javac, str(sibling)
    return javac, shutil.which("java")


JAVAC, JAVA = java_tools()


def toolchain_available(lang: str) -> bool:
    return {
        "python": True,
        "cpp": shutil.which("g++") is not None,
        "java": bool(JAVAC and JAVA),
    }.get(lang, False)


def build_source(lang: str, kind: str, code: str) -> str:
    template = HARNESS[lang][kind]
    if lang == "python":
        return template.replace("{CODE}", code)
    # C++ and Java harnesses use str.format, so their own braces are doubled.
    return template.format(CODE=code)


def run_case(lang: str, slug: str, kind: str, code: str) -> tuple[bool, str]:
    source = build_source(lang, kind, code)

    with tempfile.TemporaryDirectory(prefix=f"ag-{lang}-") as tmp:
        work = Path(tmp)
        try:
            if lang == "python":
                path = work / "main.py"
                path.write_text(source, encoding="utf-8")
                proc = subprocess.run(
                    [sys.executable, str(path)],
                    capture_output=True, text=True, timeout=TIMEOUT,
                )
            elif lang == "cpp":
                path = work / "main.cpp"
                path.write_text(source, encoding="utf-8")
                binary = work / "main.exe"
                build = subprocess.run(
                    ["g++", "-O2", "-std=c++17", str(path), "-o", str(binary)],
                    capture_output=True, text=True, timeout=TIMEOUT,
                )
                if build.returncode != 0:
                    return False, "compile error: " + (build.stderr or "")[-400:]
                proc = subprocess.run(
                    [str(binary)], capture_output=True, text=True, timeout=TIMEOUT
                )
            elif lang == "java":
                path = work / "Main.java"
                path.write_text(source, encoding="utf-8")
                build = subprocess.run(
                    [JAVAC, "-d", str(work), str(path)],
                    capture_output=True, text=True, timeout=TIMEOUT,
                )
                if build.returncode != 0:
                    return False, "compile error: " + (build.stderr or "")[-400:]
                proc = subprocess.run(
                    [JAVA, "-cp", str(work), "Main"],
                    capture_output=True, text=True, timeout=TIMEOUT,
                )
            else:
                return False, f"unknown language {lang}"
        except subprocess.TimeoutExpired:
            return False, f"timed out after {TIMEOUT}s"
        except FileNotFoundError as exc:
            return False, f"toolchain missing: {exc}"

    output = (proc.stdout or "").strip()
    if proc.returncode != 0:
        return False, f"exit {proc.returncode}: {(proc.stderr or output)[-300:]}"
    if "OK" not in output:
        return False, f"self-test failed: {output[-300:]}"
    return True, "OK"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--lang", choices=LANGUAGES)
    parser.add_argument("--slug")
    args = parser.parse_args()

    languages = [args.lang] if args.lang else list(LANGUAGES)
    slugs = [args.slug] if args.slug else list(IMPL.keys())

    available = {lang: toolchain_available(lang) for lang in languages}
    for lang, ok in available.items():
        if not ok:
            print(f"  (skipping {LANGUAGE_LABEL[lang]} — toolchain not installed)")

    failures = 0
    checked = 0
    print(f"\nVerifying {len(slugs)} algorithm(s) across {len(languages)} language(s)\n")

    for slug in slugs:
        entry = IMPL.get(slug)
        if not entry:
            print(f"  ??  {slug}: not in the implementation table")
            failures += 1
            continue
        kind = entry.get("kind", "sort")
        line = f"  {slug:<18}"
        for lang in languages:
            if not available[lang] or lang not in entry:
                line += f"  {LANGUAGE_LABEL[lang]}: --    "
                continue
            ok, detail = run_case(lang, slug, kind, entry[lang])
            checked += 1
            failures += not ok
            line += f"  {LANGUAGE_LABEL[lang]}: {'OK' if ok else 'FAIL'}  "
            if not ok:
                line += f"\n        └─ {detail}"
        print(line)

    print()
    if failures:
        print(f"{failures} failure(s) across {checked} compiled-and-run checks")
        return 1
    print(f"All {checked} implementation(s) compiled and passed their self-tests.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
