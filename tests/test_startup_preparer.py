import io
import os
import sys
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


class FailingDownloader(RecordingDownloader):
    """Downloader whose connection breaks."""

    @override
    def download(self, installation: FFmpegInstallation, on_progress: Callable[[int, int], None]) -> None:
        raise ConnectionError("the connection broke")


class ProgressDownloader(RecordingDownloader):
    """Downloader reporting given byte counts of a two-megabyte build before installing it."""

    TOTAL_BYTES: int = 2_000_000

    def __init__(self, received_counts: list[int]) -> None:
        super().__init__()
        self.received_counts: list[int] = received_counts

    @override
    def download(self, installation: FFmpegInstallation, on_progress: Callable[[int, int], None]) -> None:
        for received_bytes in self.received_counts:
            on_progress(received_bytes, self.TOTAL_BYTES)
        super().download(installation, lambda received, total: None)


class TerminalInput(io.StringIO):
    """Standard input holding answers, which is or is not a terminal."""

    def __init__(self, answers: str, is_terminal: bool) -> None:
        super().__init__(answers)
        self.is_terminal: bool = is_terminal

    @override
    def isatty(self) -> bool:
        return self.is_terminal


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

    def test_requested_download_of_an_installed_build_is_not_repeated(
        self, installation: FFmpegInstallation, capsys: pytest.CaptureFixture[str]
    ) -> None:
        installation.bin_directory.mkdir(parents=True)
        (installation.bin_directory / FFmpegInstallation.EXECUTABLE_NAME).touch()
        downloader: RecordingDownloader = RecordingDownloader()
        self.preparer(installation, FixedProbe([]), downloader).run(is_download_requested=True)
        assert downloader.call_count == 0
        assert f"already downloaded to {installation.directory}" in capsys.readouterr().out

    def test_requested_download_outside_windows_is_explained(
        self, installation: FFmpegInstallation, capsys: pytest.CaptureFixture[str]
    ) -> None:
        downloader: RecordingDownloader = RecordingDownloader()
        probe: FixedProbe = FixedProbe([True])
        self.preparer(installation, probe, downloader, OperatingSystem.MACOS).run(is_download_requested=True)
        assert downloader.call_count == 0
        output: str = capsys.readouterr().out
        assert "only on Windows" in output
        assert MESSAGES.install_hint(OperatingSystem.MACOS) in output
        assert MESSAGES.missing_consequence not in output

    @pytest.mark.parametrize(
        ("answer", "is_accepted"),
        [("", True), ("y", True), (" YES ", True), ("n", False), ("no", False), ("yep", False), (None, False)],
    )
    def test_only_yes_or_an_empty_answer_accepts(
        self,
        installation: FFmpegInstallation,
        monkeypatch: pytest.MonkeyPatch,
        answer: str | None,
        is_accepted: bool,
    ) -> None:
        # None stands for a terminal closed without an answer.
        monkeypatch.setattr(sys, "stdin", io.StringIO("" if answer is None else f"{answer}\n"))
        downloader: RecordingDownloader = RecordingDownloader()
        self.preparer(installation, FixedProbe([False, True]), downloader).run()
        assert downloader.call_count == int(is_accepted)
        assert installation.is_declined != is_accepted

    def test_failed_download_is_reported_with_the_install_hint(
        self, installation: FFmpegInstallation, capsys: pytest.CaptureFixture[str]
    ) -> None:
        search_path: str = os.environ["PATH"]
        self.preparer(installation, FixedProbe([]), FailingDownloader()).run(is_download_requested=True)
        output: str = capsys.readouterr().out
        assert "could not be downloaded: the connection broke" in output
        assert MESSAGES.install_hint(OperatingSystem.WINDOWS) in output
        assert os.environ["PATH"] == search_path

    def test_progress_is_drawn_once_per_percent(
        self, installation: FFmpegInstallation, capsys: pytest.CaptureFixture[str]
    ) -> None:
        downloader: ProgressDownloader = ProgressDownloader([0, 1_000_000, 1_000_001, 2_000_000, 2_100_000])
        self.preparer(installation, FixedProbe([True]), downloader).run(is_download_requested=True)
        lines: list[str] = capsys.readouterr().out.split("\r")[1:]
        assert [line.splitlines()[0].split("MB  ")[1] for line in lines] == [
            f"[{'-' * 30}]   0%",
            f"[{'#' * 15}{'-' * 15}]  50%",
            f"[{'#' * 30}] 100%",
        ]
        assert "1.0 / 2.0 MB" in lines[1]

    @pytest.mark.parametrize("is_terminal", [True, False])
    def test_preparer_of_this_process_asks_only_in_a_terminal(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
        is_terminal: bool,
    ) -> None:
        monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
        monkeypatch.setattr(sys, "platform", "win32")
        monkeypatch.setattr(sys, "stdin", TerminalInput("n\n", is_terminal))
        FFmpegStartupPreparer.of_current_process(MESSAGES, probe=FixedProbe([False])).run()
        assert FFmpegInstallation.of_user().is_declined == is_terminal
        # The size of the default build, rounded to ten megabytes.
        assert ("about 100 MB" in capsys.readouterr().out) == is_terminal

    def test_preparer_of_this_process_uses_the_given_parts(
        self, installation: FFmpegInstallation, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(sys, "platform", "win32")
        monkeypatch.setattr(sys, "stdin", TerminalInput("y\n", is_terminal=True))
        downloader: RecordingDownloader = RecordingDownloader()
        probe: FixedProbe = FixedProbe([False, True])
        FFmpegStartupPreparer.of_current_process(MESSAGES, probe, installation, downloader).run()
        assert downloader.call_count == 1
        assert installation.is_installed
        assert probe.call_count == 2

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
