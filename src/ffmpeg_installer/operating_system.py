"""OperatingSystem, deciding whether FFmpeg is downloaded."""

import sys
from enum import Enum


class OperatingSystem(Enum):
    """
    Operating system family, deciding how FFmpeg is made available.

    Attributes
    ----------
    WINDOWS : str
        Windows, where the application downloads FFmpeg itself.
    MACOS : str
        macOS, where FFmpeg comes from Homebrew.
    LINUX : str
        Linux and other systems, where FFmpeg comes from the package manager.
    """

    WINDOWS = "windows"
    MACOS = "macos"
    LINUX = "linux"

    @classmethod
    def current(cls) -> "OperatingSystem":
        """
        Family of the running system.

        Returns
        -------
        OperatingSystem
            ``WINDOWS``, ``MACOS`` or ``LINUX``.
        """
        if sys.platform == "win32":
            return cls.WINDOWS
        if sys.platform == "darwin":
            return cls.MACOS
        return cls.LINUX

    @property
    def is_ffmpeg_downloadable(self) -> bool:
        """
        Whether the application downloads FFmpeg itself on this system.

        Returns
        -------
        bool
            ``True`` on Windows only.
        """
        match self:
            case OperatingSystem.WINDOWS:
                return True
            case OperatingSystem.MACOS | OperatingSystem.LINUX:
                return False
