"""FFmpegStartupPreparer, making FFmpeg available at start."""

import sys
from typing import ClassVar

from .downloader import FFmpegDownloader
from .installation import FFmpegInstallation
from .operating_system import OperatingSystem
from .probe import FFmpegProbe
from .probes import TorchCodecProbe
from .startup_messages import StartupMessages


class FFmpegStartupPreparer:
    """
    Makes FFmpeg available when the application starts, before the libraries looking for it are imported.

    The build downloaded earlier is used, else the FFmpeg of the computer is checked and, on Windows, a download is
    offered in the terminal. A declined download is not offered again until requested, and without a terminal to
    answer in nothing is asked.
    """

    PROGRESS_BAR_WIDTH: ClassVar[int] = 30
    BYTES_PER_MEGABYTE: ClassVar[float] = 1_000_000.0

    def __init__(
        self,
        messages: StartupMessages,
        installation: FFmpegInstallation,
        downloader: FFmpegDownloader,
        probe: FFmpegProbe,
        operating_system: OperatingSystem,
        is_interactive: bool,
    ) -> None:
        """
        Combine the parts of the preparation; ``of_current_process`` gives the usual ones.

        Parameters
        ----------
        messages : StartupMessages
            Application-specific wording of the printed messages.
        installation : FFmpegInstallation
            Folder of the downloaded build.
        downloader : FFmpegDownloader
            Source of the build.
        probe : FFmpegProbe
            Check of the FFmpeg the application finds.
        operating_system : OperatingSystem
            Running system.
        is_interactive : bool
            Whether the user can answer in a terminal.
        """
        self._messages: StartupMessages = messages
        self._installation: FFmpegInstallation = installation
        self._downloader: FFmpegDownloader = downloader
        self._probe: FFmpegProbe = probe
        self._operating_system: OperatingSystem = operating_system
        self._is_interactive: bool = is_interactive
        self._shown_percent: int = -1

    @classmethod
    def of_current_process(
        cls,
        messages: StartupMessages,
        probe: FFmpegProbe | None = None,
        installation: FFmpegInstallation | None = None,
        downloader: FFmpegDownloader | None = None,
    ) -> "FFmpegStartupPreparer":
        """
        Prepare for the system and terminal of this process.

        Parameters
        ----------
        messages : StartupMessages
            Application-specific wording of the printed messages.
        probe : FFmpegProbe | None, optional
            Check of the FFmpeg the application finds; ``TorchCodecProbe`` when ``None``.
        installation : FFmpegInstallation | None, optional
            Folder of the downloaded build; ``FFmpegInstallation.of_user()``, shared by applications, when ``None``.
        downloader : FFmpegDownloader | None, optional
            Source of the build; the default build when ``None``.

        Returns
        -------
        FFmpegStartupPreparer
            Preparer asking in the terminal when standard input is one.
        """
        return cls(
            messages,
            FFmpegInstallation.of_user() if installation is None else installation,
            FFmpegDownloader() if downloader is None else downloader,
            TorchCodecProbe() if probe is None else probe,
            OperatingSystem.current(),
            sys.stdin.isatty(),
        )

    def run(self, is_download_requested: bool = False) -> None:
        """
        Make FFmpeg available, downloading it when asked or accepted.

        Parameters
        ----------
        is_download_requested : bool, optional
            Whether the user asked for the download, so it starts without a question even after a decline.
        """
        if self._installation.is_installed:
            self._installation.expose()
            if is_download_requested:
                print(f"FFmpeg is already downloaded to {self._installation.directory}.", flush=True)
            return
        if is_download_requested and self._operating_system.is_ffmpeg_downloadable:
            self._download()
            return
        if is_download_requested:
            print(f"FFmpeg is downloaded only on Windows. {self._install_hint()}", flush=True)
        if self._probe.is_available():
            return
        if not self._is_offered():
            print(
                f"FFmpeg was not found, so {self._messages.missing_consequence}. {self._install_hint()}",
                flush=True,
            )
            return
        print(self._offer(), flush=True)
        if self._is_accepted():
            self._download()
            return
        self._installation.remember_declined()
        print(f"Skipped. {self._install_hint()}", flush=True)

    def _install_hint(self) -> str:
        return self._messages.install_hint(self._operating_system)

    def _is_offered(self) -> bool:
        is_downloadable: bool = self._operating_system.is_ffmpeg_downloadable
        return is_downloadable and self._is_interactive and not self._installation.is_declined

    def _offer(self) -> str:
        size_megabytes: float = round(self._downloader.build.size_bytes / self.BYTES_PER_MEGABYTE, -1)
        return (
            f"FFmpeg was not found. Without it, {self._messages.missing_consequence}.\n\n"
            + f"Download FFmpeg {self._downloader.build.version} (about {size_megabytes:.0f} MB) "
            + f"from {self._downloader.build.source_page} ?\n"
            + f"It is licensed under {self._downloader.build.license_name} and is saved to\n"
            + f"{self._installation.directory} (delete that folder to remove it)."
        )

    def _is_accepted(self) -> bool:
        try:
            answer: str = input("[Y/n] ")
        except EOFError:
            return False
        return answer.strip().lower() in {"", "y", "yes"}

    def _download(self) -> None:
        self._shown_percent = -1
        try:
            self._downloader.download(self._installation, self._show_progress)
        except (OSError, ValueError) as error:
            print(f"\nFFmpeg could not be downloaded: {error}\n{self._install_hint()}", flush=True)
            return
        print("", flush=True)
        self._installation.expose()
        if self._probe.is_available():
            print("FFmpeg is ready.", flush=True)
            return
        print(
            f"FFmpeg was downloaded to {self._installation.directory}, but it cannot be loaded, "
            + f"so {self._messages.missing_consequence}.",
            flush=True,
        )

    def _show_progress(self, received_bytes: int, total_bytes: int) -> None:
        fraction: float = min(1.0, received_bytes / max(1, total_bytes))
        percent: int = int(100 * fraction)
        if percent == self._shown_percent:
            return
        self._shown_percent = percent
        filled_width: int = int(self.PROGRESS_BAR_WIDTH * fraction)
        bar: str = "#" * filled_width + "-" * (self.PROGRESS_BAR_WIDTH - filled_width)
        received_megabytes: float = received_bytes / self.BYTES_PER_MEGABYTE
        total_megabytes: float = total_bytes / self.BYTES_PER_MEGABYTE
        print(
            f"\rDownloading FFmpeg  {received_megabytes:5.1f} / {total_megabytes:.1f} MB  [{bar}] {percent:3d}%",
            end="",
            flush=True,
        )
