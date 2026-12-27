# FFmpegInstaller

## Overview

FFmpegInstaller (`ffmpeg_installer`) makes FFmpeg available when a Python application starts, before libraries such as torchcodec look for it. It has no dependencies.

| System | When FFmpeg is not found |
|--------|--------------------------|
| Windows | Offers in the terminal to download a pinned build of the FFmpeg shared libraries, checks its SHA-256, and puts it on `PATH` of the process. A declined offer is not repeated until the application requests the download. |
| macOS | Prints how to install it with Homebrew. |
| Linux | Prints how to install it with the package manager. |

The default build is the GPL-3.0 `full_build-shared` archive of [gyan.dev](https://github.com/GyanD/codexffmpeg), saved to `%LOCALAPPDATA%\ffmpeg-installer\ffmpeg` and shared by every application using the default folder. Choose another build with `FFmpegBuild`, or another folder with `FFmpegInstallation.of_user`.

Whether FFmpeg is found is decided by an `FFmpegProbe`: `TorchCodecProbe` (default) asks torchcodec in a separate process, and `ExecutableProbe` looks for the `ffmpeg` command.

## Installation

```bash
pip install git+https://github.com/ry-yoshida-dev/FFmpegInstaller.git
```

## Usage

Run the preparation before importing torchcodec, or anything that imports it:

```python
from ffmpeg_installer import FFmpegStartupPreparer, StartupMessages

messages = StartupMessages(
    application_name="Example App",
    download_request='Start Example App with "example --download-ffmpeg"',
    missing_consequence="videos cannot be opened",
)
FFmpegStartupPreparer.of_current_process(messages).run(is_download_requested=False)

import torchcodec  # finds the downloaded build on Windows
```

Pass `is_download_requested=True` when the user asks for the download, such as with a command-line option, to download without a question even after a decline.

For an application running the `ffmpeg` command, with its own folder:

```python
from ffmpeg_installer import ExecutableProbe, FFmpegInstallation, FFmpegStartupPreparer

FFmpegStartupPreparer.of_current_process(
    messages, probe=ExecutableProbe(), installation=FFmpegInstallation.of_user("example-app")
).run()
```
