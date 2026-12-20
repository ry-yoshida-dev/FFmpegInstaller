# probes

## Overview

Implementations of `FFmpegProbe`, each telling whether FFmpeg is found the way one kind of application uses it.

## Components

| Component | Description |
|-----------|-------------|
| [executable.py](./executable.py) | `ExecutableProbe` looks for the `ffmpeg` command, or another, on `PATH`. |
| [torch_codec.py](./torch_codec.py) | `TorchCodecProbe` asks torchcodec, in a separate process, whether it loads the FFmpeg shared libraries. |
