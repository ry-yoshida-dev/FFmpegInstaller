"""StartupMessages, the application-specific wording of the startup preparation."""

from dataclasses import dataclass

from .operating_system import OperatingSystem


@dataclass(frozen=True)
class StartupMessages:
    """
    Application-specific wording of what ``FFmpegStartupPreparer`` prints.

    Parameters
    ----------
    application_name : str
        Name of the application, such as ``"OVIR GUI"``.
    download_request : str
        How the user asks the application for the download, completed by "to download it." in the messages, such as
        ``'Start OVIR GUI with "ovir-gui --download-ffmpeg"'``.
    missing_consequence : str
        What happens without FFmpeg, completing "FFmpeg was not found, so ...", such as
        ``"videos the browser cannot play are shown as still frames"``.

    Raises
    ------
    ValueError
        If a field is empty.
    """

    application_name: str
    download_request: str
    missing_consequence: str

    def __post_init__(self) -> None:
        """Check that every field is given."""
        for name, value in (
            ("application_name", self.application_name),
            ("download_request", self.download_request),
            ("missing_consequence", self.missing_consequence),
        ):
            if value.strip() == "":
                raise ValueError(f"The startup message {name} must not be empty.")

    def install_hint(self, operating_system: OperatingSystem) -> str:
        """
        How the user makes FFmpeg available.

        Parameters
        ----------
        operating_system : OperatingSystem
            System the user runs.

        Returns
        -------
        str
            Sentence for the terminal and the interface.
        """
        match operating_system:
            case OperatingSystem.WINDOWS:
                return f"{self.download_request} to download it."
            case OperatingSystem.MACOS:
                return f'Install it with "brew install ffmpeg" and start {self.application_name} again.'
            case OperatingSystem.LINUX:
                return (
                    'Install it with your package manager, such as "sudo apt install ffmpeg", '
                    + f"and start {self.application_name} again."
                )
