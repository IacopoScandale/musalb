# musalb
## Fast TUI / CLI editor for local music album metadata

<!-- Badges -->
![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue) ![Platform](https://img.shields.io/badge/platform-Linux,%20Windows,%20macOS-green) ![Textual](https://img.shields.io/badge/UI-Textual-critical) [![uv](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json)](https://github.com/astral-sh/uv)

**musalb** is a command-line tool and Terminal User Interface (TUI) designed to easily edit, format, and manage local music album metadata. It features an interactive TUI built with Textual that dynamically generates its color theme based on the album's cover image.

![img/tui1.png](img/tui1.png)
![img/tui2.png](img/tui2.png)
![img/tui3.png](img/tui3.png)
![img/tui4.png](img/tui4.png)

## Table of Contents

- [Commands](#commands)
  - [Examples](#examples)
    - [TUI Editor](#tui-editor)
    - [Info](#info)
    - [Init](#init)
    - [Reformat](#reformat)
- [Download](#download)
  - [Base Env (Easier)](#base-env-easier)
  - [Virtual Env (Recommended)](#virtual-env-recommended)
    - [1. Dependencies](#1-dependencies)
      - [uv](#uv)
      - [pip](#pip)
    - [2. musalb bin file](#2-musalb-bin-file)
      - [Linux and macOS](#linux-and-macos)
      - [Windows](#windows)

# Commands
Show command usages
```sh
musalb --help

usage: musalb [-h] [-d [DIR]] {init,reformat,info} ...

Fast TUI / CLI editor for local music album metadata

positional arguments:
  {init,reformat,info}
    init                initialize a music album folder
    reformat            refreshes music album metadata to all files according to init data
    info                show current musalb metadata

options:
  -h, --help            show this help message and exit
  -d [DIR], --dir [DIR] path of the album directory (default: current directory)
```

| Subcommand | Description |
| - | - |
|| Launches the interactive TUI to edit album metadata and tracks visually |
| `init` | Initialize a music album folder with standard metadata tags |
| `reformat` | Refreshes music album metadata to all files according to init data |
| `info` | Show current musalb metadata for the target directory |

> **Note:** All commands support the `-d` / `--dir` flag to specify the target album directory. If omitted, the current working directory is used.

## Examples

### TUI Editor
Launch the interactive Terminal User Interface in the current directory. The TUI features a visual cover preview, a track editor table, and **dynamically adapts its UI color theme** to match the album's cover image!
```sh
musalb
```
Launch the TUI for a specific directory:
```sh
musalb -d ~/Music/ELO-Out_of_the_Blue
```

### Info
Show current musalb metadata saved in the directory
```sh
musalb info -d ~/Music/ELO-Out_of_the_Blue

Album   Out of the Blue
Artist  Electric Light Orchestra
Year    1977
Genre   Rock
Cover   cover.jpg
```

### Init
Initialize a music album folder by setting the metadata for the entire album (use commas to separate eventual multiple fields).
```sh
musalb init --artist "Electric Light Orchestra" --album "Out of the Blue" --year "1977"
```

### Reformat
Apply and refresh the music album metadata to all audio files in the folder according to the initialized data.
```sh
musalb reformat -d ~/Music/ELO-Out_of_the_Blue
```

# Download
There are two different ways, choose one:
- [Base Env (Easier)](#base-env-easier)
- [Virtual Env (Recommended)](#virtual-env-recommended)

## Base Env (Easier)
You can install this package (if compatible with python version and other dependencies) in your main python installation with pip. Just open a shell in the main project and type:
```sh
pip install -e .  # -e for editable mode
```
Uninstall:
```sh
pip uninstall .
```

## Virtual Env (Recommended)

### 1. Dependencies
#### [uv](https://github.com/astral-sh/uv)
```sh
uv sync
```
or
```sh
# create virtual env
uv venv

# activate env
source .venv/bin/activate  # linux or mac
.venv\Scripts\activate  # windows

# install requirements
uv pip install -e .  # -e for editable mode
```
#### pip
```sh
# create virtual env
python -m venv .venv

# activate env
source .venv/bin/activate  # linux or mac
.venv\Scripts\activate  # windows

# install requirements
pip install -e .  # -e for editable mode
```

### 2. musalb bin file
Once step 1. is done, the following bin file (the actual terminal command) will be created:
```sh
.venv/bin/musalb  # linux or mac
.venv\Scripts\musalb.exe  # windows
```
To have it ready-to-use in every shell you should have to copy it and paste in a directory on `PATH`. The following directories are suggested, depending on your os:

#### Linux and macOS
```sh
# current user
cp .venv/bin/musalb ~/.local/bin/

# or system wide:
sudo cp .venv/bin/musalb /usr/local/bin/
```

#### Windows
An advice is to create the linux-equivalent: `"%USERPROFILE%\.local\bin"` directory and then add it on user `PATH`.
```sh
# for current user:

# create folder
mkdir "%USERPROFILE%\.local\bin"

# add it to user path
# do it through windows settings to avoid problems...

# copy the .exe file into it
copy .venv\Scripts\musalb.exe "%USERPROFILE%\.local\bin\"
```
Otherwise you can copy the .exe file into some other folders that are already on `PATH`, as for example `"%USERPROFILE%\AppData\Local\Microsoft\WindowsApps\"`.
