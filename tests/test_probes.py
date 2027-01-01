import os
import stat
import subprocess
import sys
from pathlib import Path

import pytest

from ffmpeg_installer import ExecutableProbe, TorchCodecProbe


class TestExecutableProbe:
    """The executable is looked for on ``PATH`` of this process."""

    def test_executable_on_the_search_path_is_found(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        executable: Path = tmp_path / ("ffmpeg.exe" if sys.platform == "win32" else "ffmpeg")
        executable.touch()
        executable.chmod(executable.stat().st_mode | stat.S_IXUSR)
        monkeypatch.setenv("PATH", str(tmp_path))
        assert ExecutableProbe().is_available()

    def test_missing_executable_is_not_found(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("PATH", str(tmp_path))
        assert not ExecutableProbe().is_available()
        assert os.environ["PATH"] == str(tmp_path)

    def test_another_executable_can_be_looked_for(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        executable: Path = tmp_path / ("ffprobe.exe" if sys.platform == "win32" else "ffprobe")
        executable.touch()
        executable.chmod(executable.stat().st_mode | stat.S_IXUSR)
        monkeypatch.setenv("PATH", str(tmp_path))
        assert ExecutableProbe("ffprobe").is_available()
        assert not ExecutableProbe().is_available()

    def test_empty_name_is_refused(self) -> None:
        with pytest.raises(ValueError, match="empty"):
            _ = ExecutableProbe(" ")


class TestTorchCodecProbe:
    """The FFmpeg version torchcodec reports in a separate process decides the answer."""

    @pytest.mark.parametrize(
        ("module", "is_available"),
        [
            ("ffmpeg_major_version = 9", True),
            ("ffmpeg_major_version = None", False),
            ("raise RuntimeError('FFmpeg was not found')", False),
        ],
    )
    def test_answer_follows_the_reported_version(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, module: str, is_available: bool
    ) -> None:
        _ = (tmp_path / "torchcodec.py").write_text(module)
        monkeypatch.setenv("PYTHONPATH", str(tmp_path))
        assert TorchCodecProbe().is_available() == is_available
        assert "torchcodec" not in sys.modules


class TestImports:
    """The package loads without torchcodec, which looks for FFmpeg only when imported."""

    def test_torchcodec_is_not_imported(self) -> None:
        script: str = "import sys, ffmpeg_installer; sys.exit(1 if 'torchcodec' in sys.modules else 0)"
        completed: subprocess.CompletedProcess[bytes] = subprocess.run(
            [sys.executable, "-c", script], capture_output=True, check=False
        )
        assert completed.returncode == 0, completed.stderr.decode()
