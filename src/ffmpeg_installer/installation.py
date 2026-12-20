"""FFmpegInstallation, the folder of the downloaded build."""

import os
import shutil
from pathlib import Path
from typing import ClassVar


class FFmpegInstallation:
    """
    Folder holding a downloaded build of the FFmpeg shared libraries.

    ```text
    ffmpeg/
    ├── bin/      # ffmpeg.exe and its DLLs
    ├── LICENSE   # license of the downloaded build
    └── declined  # present once the user declined the download
    ```
    """

    SHARED_APPLICATION_DIRECTORY_NAME: ClassVar[str] = "ffmpeg-installer"
    DIRECTORY_NAME: ClassVar[str] = "ffmpeg"
    BIN_DIRECTORY_NAME: ClassVar[str] = "bin"
    EXECUTABLE_NAME: ClassVar[str] = "ffmpeg.exe"
    DECLINED_MARKER_NAME: ClassVar[str] = "declined"

    def __init__(self, directory: Path) -> None:
        """
        Use a folder, whether or not a build is in it yet.

        Parameters
        ----------
        directory : Path
            Folder holding the downloaded build.
        """
        self._directory: Path = directory

    @classmethod
    def of_user(cls, application_directory_name: str = SHARED_APPLICATION_DIRECTORY_NAME) -> "FFmpegInstallation":
        r"""
        Folder in the local application data of the user, or in the user cache outside Windows.

        Applications keeping the default share one download and one answer to the download offer.

        Parameters
        ----------
        application_directory_name : str, optional
            Folder of the application in the local application data; the folder shared by every application
            using this package by default.

        Returns
        -------
        FFmpegInstallation
            ``%LOCALAPPDATA%\<application_directory_name>\ffmpeg`` on Windows.

        Raises
        ------
        ValueError
            If ``application_directory_name`` is empty or is not a single folder name.
        """
        if application_directory_name in {"", ".", ".."} or Path(application_directory_name).name != (
            application_directory_name
        ):
            raise ValueError(
                f"The application folder must be a single folder name, not {application_directory_name!r}."
            )
        local_application_data: str | None = os.environ.get("LOCALAPPDATA") or os.environ.get("XDG_CACHE_HOME")
        base: Path = Path.home() / ".cache" if local_application_data is None else Path(local_application_data)
        return cls(base / application_directory_name / cls.DIRECTORY_NAME)

    @property
    def directory(self) -> Path:
        """
        Folder holding the downloaded build.

        Returns
        -------
        Path
            Folder, which may not exist yet.
        """
        return self._directory

    @property
    def bin_directory(self) -> Path:
        """
        Folder of the executable and its DLLs.

        Returns
        -------
        Path
            ``bin`` of the folder.
        """
        return self._directory / self.BIN_DIRECTORY_NAME

    @property
    def is_installed(self) -> bool:
        """
        Whether a downloaded build is present.

        Returns
        -------
        bool
            ``True`` when the executable exists.
        """
        return (self.bin_directory / self.EXECUTABLE_NAME).is_file()

    @property
    def is_declined(self) -> bool:
        """
        Whether the user declined the download, so it is not offered at every start.

        Returns
        -------
        bool
            ``True`` once declined until a build is downloaded.
        """
        return (self._directory / self.DECLINED_MARKER_NAME).is_file()

    def remember_declined(self) -> None:
        """Remember that the user declined the download."""
        self._directory.mkdir(parents=True, exist_ok=True)
        (self._directory / self.DECLINED_MARKER_NAME).touch()

    def install(self, bin_directory: Path, license_file: Path | None) -> None:
        """
        Move an extracted build into the folder, replacing a previous one.

        Parameters
        ----------
        bin_directory : Path
            Extracted folder of the executable and its DLLs, on the same drive as the folder.
        license_file : Path | None
            Extracted license of the build; ``None`` when the archive holds none.

        Raises
        ------
        ValueError
            If ``bin_directory`` holds no FFmpeg executable.
        """
        if not (bin_directory / self.EXECUTABLE_NAME).is_file():
            raise ValueError(f"The downloaded FFmpeg holds no {self.EXECUTABLE_NAME}.")
        self._directory.mkdir(parents=True, exist_ok=True)
        shutil.rmtree(self.bin_directory, ignore_errors=True)
        _ = bin_directory.replace(self.bin_directory)
        if license_file is not None:
            _ = license_file.replace(self._directory / license_file.name)
        (self._directory / self.DECLINED_MARKER_NAME).unlink(missing_ok=True)

    def expose(self) -> None:
        """
        Put the downloaded build first on ``PATH`` of this process.

        Libraries such as torchcodec look for the FFmpeg DLLs there when imported, so call this before importing them.
        """
        search_path: str = os.environ.get("PATH", "")
        os.environ["PATH"] = os.pathsep.join(part for part in (str(self.bin_directory), search_path) if part != "")
