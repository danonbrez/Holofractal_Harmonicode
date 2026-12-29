from __future__ import annotations

from pathlib import Path
import shutil
import subprocess

import pytest


ROOT = Path(__file__).resolve().parents[1]
HELPER = ROOT / "tools" / "pass219" / "build_exact_abi_link_support.sh"
OUTPUTS = (
    "hhs_hash216.o",
    "hhs_pass219_vm81_pqc_cell_wall.o",
)


@pytest.mark.skipif(
    shutil.which("gcc") is None or shutil.which("g++") is None,
    reason="C/C++ compilers unavailable",
)
def test_full_exact_abi_link_support_builds_inherited_objects(tmp_path: Path):
    completed = subprocess.run(
        ["bash", str(HELPER), str(tmp_path), "full"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    assert "mode=full" in completed.stdout
    for name in OUTPUTS:
        artifact = tmp_path / name
        assert artifact.is_file(), name
        assert artifact.stat().st_size > 0, name
