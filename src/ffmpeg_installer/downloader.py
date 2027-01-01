"""FFmpegDownloader, which downloads, checks and installs a build."""

import hashlib
import shutil
import zipfile
from collections.abc import Callable
from http.client import HTTPResponse
from pathlib import Path, PurePosixPath
from typing import ClassVar, cast
from urllib.request import urlopen

from .build import FFmpegBuild
from .installation import FFmpegInstallation


class FFmpegDownloader:
    """
    Downloads and installs a Windows build of the FFmpeg shared libraries.

    The archive is checked against its SHA-256 before its ``bin`` folder and license are installed.
    """

    LICENSE_FILE_NAME: ClassVar[str] = "LICENSE"
    CHUNK_BYTES: ClassVar[int] = 1 << 20
    TIMEOUT_SECONDS: ClassVar[float] = 60.0

    def __init__(self, build: FFmpegBuild | None = None) -> None:
        """
        Choose the build to download.

        Parameters
        ----------
        build : FFmpegBuild | None, optional
            Build to download; ``FFmpegBuild.default()`` when ``None``.
        """
        self._build: FFmpegBuild = FFmpegBuild.default() if build is None else build

    @property
    def build(self) -> FFmpegBuild:
        """
        Build this downloader installs.

        Returns
        -------
        FFmpegBuild
            Chosen build.
        """
        return self._build

    def download(self, installation: FFmpegInstallation, on_progress: Callable[[int, int], None]) -> None:
        """
        Download, check and install the build.

        Parameters
        ----------
        installation : FFmpegInstallation
            Folder receiving the build.
        on_progress : Callable[[int, int], None]
            Called with the received and total byte counts after every chunk.

        Raises
        ------
        ValueError
            If the archive does not match its SHA-256, is no ZIP archive or holds no FFmpeg executable.
        OSError
            If the archive cannot be downloaded or written.
        """
        installation.directory.mkdir(parents=True, exist_ok=True)
        archive: Path = installation.directory / ".download.zip"
        staging: Path = installation.directory / ".staging"
        try:
            self._fetch(archive, on_progress)
            shutil.rmtree(staging, ignore_errors=True)
            license_file: Path | None = self._extract(archive, staging)
            installation.install(staging / FFmpegInstallation.BIN_DIRECTORY_NAME, license_file)
        except zipfile.BadZipFile as error:
            raise ValueError("The downloaded FFmpeg is no ZIP archive.") from error
        finally:
            archive.unlink(missing_ok=True)
            shutil.rmtree(staging, ignore_errors=True)

    def _fetch(self, archive: Path, on_progress: Callable[[int, int], None]) -> None:
        # urlopen is typed as returning Any; for an http or https address it is an HTTPResponse.
        response: HTTPResponse = cast(HTTPResponse, urlopen(self._build.url, timeout=self.TIMEOUT_SECONDS))
        with response, archive.open("wb") as file:
            total_bytes: int = int(response.headers.get("Content-Length", self._build.size_bytes))
            received_bytes: int = 0
            while chunk := response.read(self.CHUNK_BYTES):
                _ = file.write(chunk)
                received_bytes += len(chunk)
                on_progress(received_bytes, total_bytes)
        with archive.open("rb") as file:
            digest: str = hashlib.file_digest(file, "sha256").hexdigest()
        if digest != self._build.sha256:
            raise ValueError(f"The downloaded FFmpeg does not match its SHA-256 {self._build.sha256}.")

    def _extract(self, archive: Path, staging: Path) -> Path | None:
        bin_directory: Path = staging / FFmpegInstallation.BIN_DIRECTORY_NAME
        bin_directory.mkdir(parents=True)
        license_file: Path | None = None
        with zipfile.ZipFile(archive) as bundle:
            for member in bundle.infolist():
                if member.is_dir():
                    continue
                parts: tuple[str, ...] = PurePosixPath(member.filename).parts
                is_binary: bool = len(parts) == 3 and parts[1] == FFmpegInstallation.BIN_DIRECTORY_NAME
                is_license: bool = len(parts) == 2 and parts[1] == self.LICENSE_FILE_NAME
                if not is_binary and not is_license:
                    continue
                target: Path = (bin_directory if is_binary else staging) / parts[-1]
                with bundle.open(member) as source, target.open("wb") as destination:
                    shutil.copyfileobj(source, destination)
                if is_license:
                    license_file = target
        return license_file
