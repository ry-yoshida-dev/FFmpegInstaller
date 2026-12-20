"""TorchCodecProbe, asking torchcodec whether it loads FFmpeg."""

import subprocess
import sys
from typing import ClassVar, override

from ..probe import FFmpegProbe


class TorchCodecProbe(FFmpegProbe):
    """
    Tells whether torchcodec finds the FFmpeg shared libraries, checked in a separate Python process.

    torchcodec looks for FFmpeg only once per process, when imported, so the check must not import it in this process
    before FFmpeg has been made available. torchcodec is not a dependency of this package; without it, FFmpeg is not
    available.
    """

    SCRIPT: ClassVar[str] = "import sys, torchcodec; sys.exit(0 if torchcodec.ffmpeg_major_version is not None else 1)"

    @override
    def is_available(self) -> bool:
        """
        Whether torchcodec loads FFmpeg with the current environment variables.

        Returns
        -------
        bool
            ``True`` when torchcodec reports an FFmpeg version.
        """
        completed: subprocess.CompletedProcess[bytes] = subprocess.run(
            [sys.executable, "-c", self.SCRIPT], capture_output=True, check=False
        )
        return completed.returncode == 0
