"""FFmpegBuild, a Windows build of the FFmpeg shared libraries to download."""

import re
from dataclasses import dataclass
from typing import ClassVar


@dataclass(frozen=True)
class FFmpegBuild:
    """
    Windows build of the FFmpeg shared libraries published as a ZIP archive.

    The archive holds one top folder with a ``bin`` folder of ``ffmpeg.exe`` and its DLLs, and optionally a
    ``LICENSE`` file. ``default`` gives the build downloaded unless another is chosen.

    Parameters
    ----------
    version : str
        Version shown to the user, such as ``"9.0.2"``.
    url : str
        Address of the ZIP archive.
    sha256 : str
        Expected SHA-256 of the archive in lowercase hexadecimal.
    size_bytes : int
        Size of the archive, shown before the download and used when the server sends no length.
    source_page : str
        Page where the user can read about the build.
    license_name : str
        License of the build, shown before the download, such as ``"GPL-3.0"``.

    Raises
    ------
    ValueError
        If ``sha256`` is not 64 lowercase hexadecimal digits or ``size_bytes`` is not positive.
    """

    SHA256_PATTERN: ClassVar[re.Pattern[str]] = re.compile(r"[0-9a-f]{64}")

    version: str
    url: str
    sha256: str
    size_bytes: int
    source_page: str
    license_name: str

    def __post_init__(self) -> None:
        """Check the digest and size."""
        if self.SHA256_PATTERN.fullmatch(self.sha256) is None:
            raise ValueError(f"The SHA-256 must be 64 lowercase hexadecimal digits, not {self.sha256!r}.")
        if self.size_bytes <= 0:
            raise ValueError(f"The archive size must be positive, not {self.size_bytes}.")

    @classmethod
    def default(cls) -> "FFmpegBuild":
        """
        Give the ``full_build-shared`` archive of gyan.dev, published at https://github.com/GyanD/codexffmpeg.

        It is a GPL build, which includes the H.264 encoder.

        Returns
        -------
        FFmpegBuild
            FFmpeg 9.0.2.
        """
        return cls(
            version="9.0.2",
            url="https://github.com/GyanD/codexffmpeg/releases/download/9.0.2/ffmpeg-9.0.2-full_build-shared.zip",
            sha256="8d31e162f1616e37aab3fa2db991b97e1b8dbeb1c8465fd81a81be16ff91b328",
            size_bytes=99_899_672,
            source_page="https://github.com/GyanD/codexffmpeg",
            license_name="GPL-3.0",
        )
