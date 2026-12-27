# ffmpeg_installer

## Overview

Makes FFmpeg available when an application starts: uses a downloaded build, checks the FFmpeg of the computer, and offers to download one on Windows.

## Components

| Component | Description |
|-----------|-------------|
| [probes/](./probes/README.md) | Implementations of `FFmpegProbe` for torchcodec and for the `ffmpeg` command. |
| [build.py](./build.py) | `FFmpegBuild`, the address, digest and license of a Windows build, and the default one. |
| [downloader.py](./downloader.py) | `FFmpegDownloader` downloads a build, checks its SHA-256 and installs its `bin` folder and license. |
| [installation.py](./installation.py) | `FFmpegInstallation`, the folder of the downloaded build and of a declined download, which puts the build on `PATH`. |
| [operating_system.py](./operating_system.py) | `OperatingSystem` decides whether FFmpeg is downloaded. |
| [probe.py](./probe.py) | `FFmpegProbe`, the abstract check of whether the application finds FFmpeg. |
| [startup_preparer.py](./startup_preparer.py) | `FFmpegStartupPreparer` uses, checks, offers and downloads FFmpeg at start. |
| [startup_messages.py](./startup_messages.py) | `StartupMessages`, the application-specific wording of the startup preparation. |
| [py.typed](./py.typed) | Marker that the package ships type information. |
