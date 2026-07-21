"""Stage 51: Test coverage runner.

Usage:

    pip install coverage
    python scripts/run_coverage.py

Outputs a terminal summary plus an HTML report under `data/coverage/`.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COVERAGE_DIR = ROOT / "data" / "coverage"


def main() -> int:
    try:
        import coverage  # noqa: F401
    except ImportError:
        print("coverage paketi kurulu değil. Kurmak için:")
        print("    pip install coverage")
        print("veya pyproject.toml'daki [project.optional-dependencies] dev grubunu kullan:")
        print("    pip install -e '.[dev]'")
        return 2

    COVERAGE_DIR.mkdir(parents=True, exist_ok=True)
    data_file = COVERAGE_DIR / ".coverage"
    html_dir = COVERAGE_DIR / "html"

    # Reset
    if data_file.exists():
        data_file.unlink()
    if html_dir.exists():
        shutil.rmtree(html_dir)

    env_args = {
        "COVERAGE_FILE": str(data_file),
    }

    print("==> Tests under coverage")
    rc = subprocess.call(
        [sys.executable, "-m", "coverage", "run", "--branch", "--source=.",
         "-m", "unittest", "discover", "-s", "tests"],
        cwd=str(ROOT),
        env={**__import__("os").environ, **env_args},
    )
    if rc != 0:
        print("Testler başarısız oldu, coverage çıktısı yine de üretiliyor.")

    print("\n==> Terminal report")
    subprocess.call(
        [sys.executable, "-m", "coverage", "report", "--skip-covered", "--sort=-cover"],
        cwd=str(ROOT),
        env={**__import__("os").environ, **env_args},
    )

    print("\n==> HTML report ->", html_dir)
    subprocess.call(
        [sys.executable, "-m", "coverage", "html", "-d", str(html_dir)],
        cwd=str(ROOT),
        env={**__import__("os").environ, **env_args},
    )

    print("\nHTML raporu açmak için:")
    print(f"    {html_dir / 'index.html'}")
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
