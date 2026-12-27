import os
from collections.abc import Callable
from pathlib import Path
from typing import override

import pytest

from ffmpeg_installer import (
    FFmpegDownloader,
    FFmpegInstallation,
    FFmpegProbe,
    FFmpegStartupPreparer,
    OperatingSystem,
    StartupMessages,
)

MESSAGES = StartupMessages(
    application_name="Example App",
    download_request='Start Example App with "example --download-ffmpeg"',
    missing_consequence="some videos cannot be opened",
)


class FixedProbe(FFmpegProbe):
    """Probe answering in turn from a list of availabilities."""

    def __init__(self, availabilities: list[bool]) -> None:
        self.availabilities: list[bool] = availabilities
        self.call_count: int = 0

    @override
    def is_available(self) -> bool:
        self.call_count += 1
        return self.availabilities.pop(0)


class RecordingDownloader(FFmpegDownloader):
    """Downloader installing an empty executable instead of fetching a build."""

    def __init__(self) -> None:
        super().__init__()
        self.call_count: int = 0

    @override
    def download(self, installation: FFmpegInstallation, on_progress: Callable[[int, int], None]) -> None:
        self.call_count += 1
        staging: Path = installation.directory.parent / "staging-bin"
        staging.mkdir(parents=True)
        (staging / FFmpegInstallation.EXECUTABLE_NAME).touch()
        on_progress(1, 1)
        installation.install(staging, None)


@pytest.fixture
def installation(tmp_path: Path) -> FFmpegInstallation:
    return FFmpegInstallation(tmp_path / "ffmpeg")


@pytest.fixture(autouse=True)
def restore_search_path(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PATH", os.environ.get("PATH", ""))


class TestFFmpegStartupPreparer:
    """
    A downloaded build is used without probing, and a missing FFmpeg is offered only on Windows in a terminal.

    A declined download is not offered again until requested.
    """

    def preparer(
        self,
        installation: FFmpegInstallation,
        probe: FixedProbe,
        downloader: RecordingDownloader,
        operating_system: OperatingSystem = OperatingSystem.WINDOWS,
        is_interactive: bool = True,
    ) -> FFmpegStartupPreparer:
        return FFmpegStartupPreparer(MESSAGES, installation, downloader, probe, operating_system, is_interactive)

    def test_downloaded_build_is_put_first_on_the_search_path(self, installation: FFmpegInstallation) -> None:
        installation.bin_directory.mkdir(parents=True)
        (installation.bin_directory / FFmpegInstallation.EXECUTABLE_NAME).touch()
        probe: FixedProbe = FixedProbe([])
        self.preparer(installation, probe, RecordingDownloader()).run()
        assert os.environ["PATH"].split(os.pathsep)[0] == str(installation.bin_directory)
        assert probe.call_count == 0

    def test_ffmpeg_of_the_computer_needs_no_question(
        self, installation: FFmpegInstallation, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr("builtins.input", self.refuse_question)
        downloader: RecordingDownloader = RecordingDownloader()
        self.preparer(installation, FixedProbe([True]), downloader).run()
        assert downloader.call_count == 0

    def test_offer_describes_the_build_and_the_consequence(
        self, installation: FFmpegInstallation, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        monkeypatch.setattr("builtins.input", self.decline_question)
        downloader: RecordingDownloader = RecordingDownloader()
        self.preparer(installation, FixedProbe([False]), downloader).run()
        output: str = capsys.readouterr().out
        assert MESSAGES.missing_consequence in output
        assert downloader.build.version in output
        assert downloader.build.license_name in output
        assert str(installation.directory) in output

    def test_accepted_download_is_installed_and_verified(
        self, installation: FFmpegInstallation, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        monkeypatch.setattr("builtins.input", self.accept_question)
        downloader: RecordingDownloader = RecordingDownloader()
        self.preparer(installation, FixedProbe([False, True]), downloader).run()
        assert downloader.call_count == 1
        assert installation.is_installed
        assert "FFmpeg is ready." in capsys.readouterr().out

    def test_download_that_cannot_be_loaded_is_reported(
        self, installation: FFmpegInstallation, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        monkeypatch.setattr("builtins.input", self.accept_question)
        self.preparer(installation, FixedProbe([False, False]), RecordingDownloader()).run()
        assert "cannot be loaded" in capsys.readouterr().out

    def test_declined_download_is_not_offered_again(
        self, installation: FFmpegInstallation, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        monkeypatch.setattr("builtins.input", self.decline_question)
        downloader: RecordingDownloader = RecordingDownloader()
        self.preparer(installation, FixedProbe([False]), downloader).run()
        assert installation.is_declined
        monkeypatch.setattr("builtins.input", self.refuse_question)
        self.preparer(installation, FixedProbe([False]), downloader).run()
        assert downloader.call_count == 0
        assert "--download-ffmpeg" in capsys.readouterr().out

    def test_requested_download_follows_a_decline(self, installation: FFmpegInstallation) -> None:
        installation.remember_declined()
        downloader: RecordingDownloader = RecordingDownloader()
        self.preparer(installation, FixedProbe([True]), downloader).run(is_download_requested=True)
        assert downloader.call_count == 1
        assert not installation.is_declined

    @pytest.mark.parametrize(
        ("operating_system", "is_interactive"),
        [(OperatingSystem.WINDOWS, False), (OperatingSystem.MACOS, True), (OperatingSystem.LINUX, True)],
    )
    def test_nothing_is_asked_without_terminal_or_outside_windows(
        self,
        installation: FFmpegInstallation,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
        operating_system: OperatingSystem,
        is_interactive: bool,
    ) -> None:
        monkeypatch.setattr("builtins.input", self.refuse_question)
        downloader: RecordingDownloader = RecordingDownloader()
        self.preparer(installation, FixedProbe([False]), downloader, operating_system, is_interactive).run()
        assert downloader.call_count == 0
        assert not installation.is_declined
        assert MESSAGES.install_hint(operating_system) in capsys.readouterr().out

    @staticmethod
    def accept_question(_prompt: str) -> str:
        return ""

    @staticmethod
    def decline_question(_prompt: str) -> str:
        return "n"

    @staticmethod
    def refuse_question(prompt: str) -> str:
        raise AssertionError(f"Unexpected question: {prompt}")


class TestStartupMessages:
    """The install hint names the download request on Windows and the package manager elsewhere."""

    def test_install_hint_follows_the_system(self) -> None:
        assert MESSAGES.install_hint(OperatingSystem.WINDOWS).startswith(MESSAGES.download_request)
        assert "brew install ffmpeg" in MESSAGES.install_hint(OperatingSystem.MACOS)
        assert MESSAGES.application_name in MESSAGES.install_hint(OperatingSystem.LINUX)

    def test_empty_message_is_refused(self) -> None:
        with pytest.raises(ValueError, match="missing_consequence"):
            _ = StartupMessages("Example App", "Run example --download-ffmpeg", " ")
