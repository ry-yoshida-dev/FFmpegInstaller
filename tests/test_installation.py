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

    def test_folder_of_the_user_falls_back_to_the_user_cache(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.delenv("LOCALAPPDATA", raising=False)
        monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path))
        assert FFmpegInstallation.of_user("my-app").directory == tmp_path / "my-app" / "ffmpeg"
        monkeypatch.delenv("XDG_CACHE_HOME")
        assert FFmpegInstallation.of_user("my-app").directory == Path.home() / ".cache" / "my-app" / "ffmpeg"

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

    def test_declining_twice_in_a_new_application_folder_is_remembered(self, tmp_path: Path) -> None:
        installation: FFmpegInstallation = FFmpegInstallation(tmp_path / "application" / "ffmpeg")
        assert not installation.is_declined
        installation.remember_declined()
        installation.remember_declined()
        assert installation.is_declined

    def test_install_creates_the_application_folder(self, tmp_path: Path) -> None:
        installation: FFmpegInstallation = FFmpegInstallation(tmp_path / "application" / "ffmpeg")
        extracted: Path = tmp_path / "extracted"
        extracted.mkdir()
        (extracted / FFmpegInstallation.EXECUTABLE_NAME).touch()
        installation.install(extracted, None)
        assert installation.is_installed

    def test_install_without_executable_is_refused(self, tmp_path: Path, installation: FFmpegInstallation) -> None:
        with pytest.raises(ValueError, match=FFmpegInstallation.EXECUTABLE_NAME):
            installation.install(tmp_path, None)

    def test_expose_puts_the_build_first_on_the_search_path(
        self, installation: FFmpegInstallation, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("PATH", "elsewhere")
        installation.expose()
        assert os.environ["PATH"].split(os.pathsep) == [str(installation.bin_directory), "elsewhere"]

    def test_install_replaces_every_file_of_the_previous_build(
        self, tmp_path: Path, installation: FFmpegInstallation
    ) -> None:
        for version in ("61", "62"):
            extracted: Path = tmp_path / "extracted"
            extracted.mkdir()
            (extracted / FFmpegInstallation.EXECUTABLE_NAME).touch()
            (extracted / f"avcodec-{version}.dll").touch()
            license_file: Path = tmp_path / "LICENSE"
            _ = license_file.write_text(version)
            installation.install(extracted, license_file)
        assert sorted(path.name for path in installation.bin_directory.iterdir()) == [
            "avcodec-62.dll",
            FFmpegInstallation.EXECUTABLE_NAME,
        ]
        assert (installation.directory / "LICENSE").read_text() == "62"

    def test_refused_install_keeps_the_previous_build(self, tmp_path: Path, installation: FFmpegInstallation) -> None:
        installation.bin_directory.mkdir(parents=True)
        (installation.bin_directory / FFmpegInstallation.EXECUTABLE_NAME).touch()
        empty: Path = tmp_path / "empty"
        empty.mkdir()
        with pytest.raises(ValueError, match=FFmpegInstallation.EXECUTABLE_NAME):
            installation.install(empty, None)
        assert installation.is_installed

    @pytest.mark.parametrize("is_path_set", [True, False])
    def test_expose_adds_no_empty_entry(
        self, installation: FFmpegInstallation, monkeypatch: pytest.MonkeyPatch, is_path_set: bool
    ) -> None:
        # An empty entry would make the current folder part of the search path.
        monkeypatch.setenv("PATH", "")
        if not is_path_set:
            monkeypatch.delenv("PATH")
        installation.expose()
        assert os.environ["PATH"] == str(installation.bin_directory)
