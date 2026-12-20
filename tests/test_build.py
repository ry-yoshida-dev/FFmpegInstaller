import pytest

from ffmpeg_installer import FFmpegBuild


def build_with(sha256: str = "0" * 64, size_bytes: int = 1) -> FFmpegBuild:
    return FFmpegBuild("1.0", "https://example.com/ffmpeg.zip", sha256, size_bytes, "https://example.com", "LGPL-2.1")


class TestFFmpegBuild:
    """The digest must be lowercase hexadecimal of SHA-256 length, and the size positive."""

    def test_default_build_is_valid(self) -> None:
        build: FFmpegBuild = FFmpegBuild.default()
        assert build.url.endswith(".zip")
        assert build.size_bytes > 0

    @pytest.mark.parametrize("sha256", ["", "0" * 63, "A" * 64, "g" * 64])
    def test_malformed_digest_is_refused(self, sha256: str) -> None:
        with pytest.raises(ValueError, match="SHA-256"):
            _ = build_with(sha256=sha256)

    @pytest.mark.parametrize("size_bytes", [0, -1])
    def test_non_positive_size_is_refused(self, size_bytes: int) -> None:
        with pytest.raises(ValueError, match="size"):
            _ = build_with(size_bytes=size_bytes)
