import os
from pathlib import Path

import pytest

from ffmpeg_installer import FFmpegInstallation


@pytest.fixture
def installation(tmp_path: Path) -> FFmpegInstallation:
    return FFmpegInstallation(tmp_path / "ffmpeg")


class TestFFmpegInstallation:
    """
    The folder is named after the application, and an installed build clears a decline.

    Exposing the build puts it first on ``PATH``.
    """

    def test_folder_of_the_user_is_named_after_the_application(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
        assert FFmpegInstallation.of_user("my-app").directory == tmp_path / "my-app" / "ffmpeg"
        assert FFmpegInstallation.of_user().directory == (
            tmp_path / FFmpegInstallation.SHARED_APPLICATION_DIRECTORY_NAME / "ffmpeg"
        )

    @pytest.mark.parametrize("name", ["", ".", "..", "a/b"])
    def test_application_folder_must_be_a_single_name(self, name: str) -> None:
        with pytest.raises(ValueError, match="single folder name"):
            _ = FFmpegInstallation.of_user(name)

    def test_install_clears_a_decline(self, tmp_path: Path, installation: FFmpegInstallation) -> None:
        installation.remember_declined()
        extracted: Path = tmp_path / "extracted"
        extracted.mkdir()
        (extracted / FFmpegInstallation.EXECUTABLE_NAME).touch()
        installation.install(extracted, None)
        assert installation.is_installed
        assert not installation.is_declined

    def test_install_without_executable_is_refused(self, tmp_path: Path, installation: FFmpegInstallation) -> None:
        with pytest.raises(ValueError, match=FFmpegInstallation.EXECUTABLE_NAME):
            installation.install(tmp_path, None)

    def test_expose_puts_the_build_first_on_the_search_path(
        self, installation: FFmpegInstallation, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("PATH", "elsewhere")
        installation.expose()
        assert os.environ["PATH"].split(os.pathsep) == [str(installation.bin_directory), "elsewhere"]
