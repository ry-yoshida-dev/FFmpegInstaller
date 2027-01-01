import sys

import pytest

from ffmpeg_installer import OperatingSystem


class TestOperatingSystem:
    """Only Windows and macOS are told apart, and FFmpeg is downloaded on Windows alone."""

    @pytest.mark.parametrize(
        ("platform", "expected"),
        [
            ("win32", OperatingSystem.WINDOWS),
            ("darwin", OperatingSystem.MACOS),
            ("linux", OperatingSystem.LINUX),
            ("freebsd14", OperatingSystem.LINUX),
        ],
    )
    def test_current_follows_the_platform(
        self, monkeypatch: pytest.MonkeyPatch, platform: str, expected: OperatingSystem
    ) -> None:
        monkeypatch.setattr(sys, "platform", platform)
        assert OperatingSystem.current() is expected

    def test_ffmpeg_is_downloadable_on_windows_only(self) -> None:
        assert [system for system in OperatingSystem if system.is_ffmpeg_downloadable] == [OperatingSystem.WINDOWS]
