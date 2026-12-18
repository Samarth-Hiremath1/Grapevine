"""The README is also the PyPI page, where relative links do not resolve."""

from __future__ import annotations

import re
from pathlib import Path

REPO = "https://github.com/Samarth-Hiremath1/Grapevine/"
RAW = "https://raw.githubusercontent.com/Samarth-Hiremath1/Grapevine/main/"
LINK = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)\)")


def test_every_link_is_absolute_and_points_at_a_file_in_the_repository() -> None:
    text = Path("README.md").read_text(encoding="utf-8")
    targets = LINK.findall(text)
    assert targets
    for target in targets:
        if target.startswith("#"):
            continue
        assert target.startswith(("https://", "http://")), f"relative link: {target}"
        for prefix in (REPO + "blob/main/", REPO + "tree/main/", RAW):
            if target.startswith(prefix):
                path = target[len(prefix):].split("#")[0]
                assert Path(path).exists(), f"{target} points at {path}, which does not exist"


def _block_after(text: str, heading: str, language: str) -> str:
    section = text.split(heading, 1)[1]
    return section.split(f"```{language}\n", 1)[1].split("```", 1)[0]


def test_the_own_data_snippet_runs_alone_and_prints_what_the_readme_says(tmp_path: Path) -> None:
    import subprocess
    import sys

    text = Path("README.md").read_text(encoding="utf-8")
    code = _block_after(text, "## Check your own data", "python")
    expected = _block_after(text, "## Check your own data", "text")
    assert len(code.strip().splitlines()) <= 15
    script = tmp_path / "snippet.py"
    script.write_text(code, encoding="utf-8")
    out = subprocess.run([sys.executable, str(script)], cwd=tmp_path, capture_output=True,
                         text=True, check=True, timeout=60)
    assert out.stdout == expected


def test_the_readme_states_the_training_boundary() -> None:
    text = Path("README.md").read_text(encoding="utf-8")
    assert "GRPO integration, smoke-tested. No training results in this release." in text
