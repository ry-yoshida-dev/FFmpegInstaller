"""Makes FFmpeg available when an application starts, offering to download it on Windows."""

from .build import FFmpegBuild
from .downloader import FFmpegDownloader
from .installation import FFmpegInstallation
from .operating_system import OperatingSystem
from .probe import FFmpegProbe
from .probes import ExecutableProbe, TorchCodecProbe
from .startup_messages import StartupMessages
from .startup_preparer import FFmpegStartupPreparer

__all__ = [
    "ExecutableProbe",
    "FFmpegBuild",
    "FFmpegDownloader",
    "FFmpegInstallation",
    "FFmpegProbe",
    "FFmpegStartupPreparer",
    "OperatingSystem",
    "StartupMessages",
    "TorchCodecProbe",
]
