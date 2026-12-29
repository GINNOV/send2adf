# send2adf

Lightweight C99 command-line utility for packaging host files and folder trees into bootable 880 KiB OFS Amiga Disk File (`.adf`) images on macOS and Linux.

[![Changelog](https://img.shields.io/badge/Changelog-What's%20New-0969da?style=for-the-badge)](CHANGELOG.md) [![Build Guide](https://img.shields.io/badge/Docs-Build%20Guide-ff6b35?style=for-the-badge)](docs/build_adflib.md) [![ginnov.github.io](https://img.shields.io/badge/Website-ginnov.github.io-6e40c9?style=for-the-badge)](https://ginnov.github.io)

![send2adf](docs/screenshot.png)

## Quick Usage

There is currently no supported public binary download — build locally using the agent prompt below.

```bash
send2adf -o work.adf -N Workbench -B 1.3 demo.exe assets
```

Flags: `-o` / `--output <file.adf>` (required), `-N` / `--volname <name>` (required), `-B` / `--bootblock <none|1.3|2.0>` (default `1.3`), `-v` / `-vv` (verbose/debug), `-h` / `--help`.

## Want to build or tweak the code yourself?

Give this to your coding agent to get `send2adf` built and tested locally if you want to massage the code yourself:

```text
Clone https://github.com/GINNOV/send2adf, follow docs/build_adflib.md to stage the verified ADFlib dependency and build/test with cmake --preset ci && cmake --build --preset ci && ctest --preset ci --output-on-failure (or make build && make test), and let me know when it's ready to edit.
```

<details>
<summary>Available Make targets</summary>

<!-- documented-command -->
```bash
make help
```

</details>

## More in the Amiga Suite

Part of the open-source Amiga tools collection at [ginnov.github.io](https://ginnov.github.io):

| Project | What it does |
| --- | --- |
| [ADFinder](https://github.com/GINNOV/ADFinder) | Finder-style macOS manager for ADF/HDF disks — X-Copy Pro, NDOS trackloaders, DD/HD & RDB partitions, Bootblock Manager & Edit in PixDeluxe |
| [AmigaROMExplorer](https://github.com/GINNOV/AmigaROMExplorer) | macOS Kickstart ROM workbench, custom ROM builder, visual KS 1.3 boot screen editor, split-chip/EPROM prep, Quick Look & MCP server |
| [AuDeluxe](https://github.com/GINNOV/AuDeluxe) | macOS tracker player with ProTracker 2.3D view & Paula scope, IFF 8SVX, ADF audio extractor, WAV export & playable Quick Look |
| [PixDeluxe](https://github.com/GINNOV/PixDeluxe) | macOS Amiga pixel-art editor, IFF/ILBM/PBM viewer, folder browser, batch PNG/JPEG converter & built-in Finder Quick Look |
| [IFFViewer](https://github.com/GINNOV/IFFViewer) | Standalone macOS Finder thumbnails & Spacebar Quick Look previews for Amiga IFF images |
| [AmigaPlayground](https://github.com/GINNOV/AmigaPlayground) | Native macOS 68k assembly IDE with local Apple Silicon MLX AI, `vasm`, ADF export & emulator integration |
| [AmigaLoginScreen](https://github.com/GINNOV/AmigaLoginScreen) | Universal macOS droplet & CLI for classic Kickstart boot screens or pixel art on desktop & macOS 14+ lock screen |
| [swiftlibIFF](https://github.com/GINNOV/swiftlibIFF) | Memory-safe zero-dependency Swift Package (`CSafeIFF` + `SwiftLibIFF`) for decoding Amiga IFF/ILBM/PBM images |
| [aMiLa](https://github.com/GINNOV/aMiLa) | Amiga 68k AI fine-tuning pipeline, MLX runtime, verified ASM/C dataset corpus & vAmigaWeb MCP server |
| [amiga-tutorials](https://github.com/GINNOV/amiga-tutorials) | Commodore Amiga 68k assembly tutorials, *Total Amiga Assembler* archive & NDK 3.9 starter project |

## Links & License

- [Build guide](docs/build_adflib.md) · [Releasing contract](docs/releasing.md) · [Learned lessons](docs/learned_lesson.md) · [CHANGELOG.md](CHANGELOG.md) · [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)
- License: [LICENSE](LICENSE) (MIT source; `GPL-2.0-or-later` for statically linked ADFlib builds)
