"""ExecutableProbe, looking for the ffmpeg command on PATH."""

import shutil
from typing import override

from ..probe import FFmpegProbe


class ExecutableProbe(FFmpegProbe):
    """Tells whether an FFmpeg executable is on ``PATH``, for applications running the ``ffmpeg`` command."""

    def __init__(self, executable_name: str = "ffmpeg") -> None:
        """
        Choose the executable to look for.

        Parameters
        ----------
        executable_name : str, optional
            Command to look for, such as ``"ffprobe"``; ``"ffmpeg"`` by default.

        Raises
        ------
        ValueError
            If ``executable_name`` is empty.
        """
        if executable_name.strip() == "":
            raise ValueError("The executable name must not be empty.")
        self._executable_name: str = executable_name

    @override
    def is_available(self) -> bool:
        """
        Whether the executable is found on ``PATH`` of this process.

        Returns
        -------
        bool
            ``True`` when the executable is found.
        """
        return shutil.which(self._executable_name) is not None
