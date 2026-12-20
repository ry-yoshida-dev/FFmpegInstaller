import hashlib
import io
import zipfile
from pathlib import Path

import pytest

from ffmpeg_installer import FFmpegBuild, FFmpegDownloader, FFmpegInstallation

BUILD_NAME = "ffmpeg-9.0.2-full_build-shared"


def archive_of(members: dict[str, bytes]) -> bytes:
    buffer: io.BytesIO = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as bundle:
        for name, content in members.items():
            bundle.writestr(name, content)
    return buffer.getvalue()


@pytest.fixture
def installation(tmp_path: Path) -> FFmpegInstallation:
    return FFmpegInstallation(tmp_path / "ffmpeg")


class TestFFmpegDownloader:
    """The archive is checked against its SHA-256, and only its ``bin`` folder and license are installed."""

    def downloader_of(self, tmp_path: Path, content: bytes, sha256: str | None = None) -> FFmpegDownloader:
        archive: Path = tmp_path / "served.zip"
        _ = archive.write_bytes(content)
        digest: str = hashlib.sha256(content).hexdigest() if sha256 is None else sha256
        build: FFmpegBuild = FFmpegBuild("9.0.2", archive.as_uri(), digest, len(content), "https://example.com", "GPL")
        return FFmpegDownloader(build)

    def test_default_build_is_downloaded_unless_chosen(self) -> None:
        assert FFmpegDownloader().build == FFmpegBuild.default()

    def test_bin_folder_and_license_are_installed(self, tmp_path: Path, installation: FFmpegInstallation) -> None:
        content: bytes = archive_of(
            {
                f"{BUILD_NAME}/bin/{FFmpegInstallation.EXECUTABLE_NAME}": b"exe",
                f"{BUILD_NAME}/bin/avcodec-62.dll": b"dll",
                f"{BUILD_NAME}/LICENSE": b"GPL",
                f"{BUILD_NAME}/include/libavcodec/avcodec.h": b"header",
            }
        )
        progress: list[int] = []
        self.downloader_of(tmp_path, content).download(installation, lambda received, _: progress.append(received))
        assert sorted(path.name for path in installation.bin_directory.iterdir()) == [
            "avcodec-62.dll",
            FFmpegInstallation.EXECUTABLE_NAME,
        ]
        assert (installation.directory / "LICENSE").read_bytes() == b"GPL"
        assert progress[-1] == len(content)
        assert sorted(path.name for path in installation.directory.iterdir()) == ["LICENSE", "bin"]

    def test_mismatching_archive_is_refused(self, tmp_path: Path, installation: FFmpegInstallation) -> None:
        content: bytes = archive_of({f"{BUILD_NAME}/bin/{FFmpegInstallation.EXECUTABLE_NAME}": b"exe"})
        with pytest.raises(ValueError, match="SHA-256"):
            self.downloader_of(tmp_path, content, "0" * 64).download(installation, lambda received, total: None)
        assert not installation.is_installed
        assert list(installation.directory.iterdir()) == []

    def test_archive_without_executable_is_refused(self, tmp_path: Path, installation: FFmpegInstallation) -> None:
        content: bytes = archive_of({f"{BUILD_NAME}/bin/avcodec-62.dll": b"dll"})
        with pytest.raises(ValueError, match=FFmpegInstallation.EXECUTABLE_NAME):
            self.downloader_of(tmp_path, content).download(installation, lambda received, total: None)
        assert not installation.is_installed
