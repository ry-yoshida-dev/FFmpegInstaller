"""FFmpegProbe, the check of whether the application finds FFmpeg."""

from abc import ABC, abstractmethod


class FFmpegProbe(ABC):
    """Tells whether the application finds FFmpeg with the current environment variables."""

    @abstractmethod
    def is_available(self) -> bool:
        """
        Whether FFmpeg is found.

        Returns
        -------
        bool
            ``True`` when FFmpeg can be used.
        """
