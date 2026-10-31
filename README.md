# OmniaCMDs

A powerful anti-idle and key mapping solution for Windows, with extra built-in tools for screen capture, OCR, and text encryption.

---

## Overview

OmniaCMDs is built around two main components, called modules, powered by a flexible set of basic and advanced internal commands. It also includes two built-in tools, powered by advanced commands and fully usable as standalone utilities.

---

## Features

it features with two main modules:

- **Anti Idle** — simulates human-like input to keep sessions awake across RDP, SSH, Windows and anything else. It can run continuously or be configured to activate only when a specific window or application is in focus, ensuring it never interferes with the user normal workflow.

- **Key Mapper** — assigns actions to ALT + any key and to the middle and side buttons of the mouse: type a text, press a shortcut, open a file, and more.


Both work through internal commands, most of them shared. Three are marked *advanced*: they carry enough settings of their own to deserve a page in Settings, and a tool with its own interface.

| Command | What it does | Anti Idle | Key Mapper | Type |
| --- | --- | :---: | :---: | --- |
| `text` | Types the text you wrote | ● | ● | normal |
| `shortcut` | Presses a key combination | ● | ● | normal |
| `clock` | Types the date and time | ● | ● | normal |
| `load` | Types the contents of a text file | ● | ● | normal |
| `start` | Opens a file with the program Windows uses for it | | ● | normal |
| `clipboard` | Types whatever is in the clipboard | | ● | normal |
| `mouse` | Moves the pointer a little | ● | | normal |
| `decrypt` | Types a text that is stored encrypted | | ● | advanced |
| `screenshot` | Captures the screen and saves an image | | ● | advanced |
| `tesseract` | Captures the screen, reads the text, copies it | | ● | advanced |

Advanced commands are also used by two built-in tools:

- **Encryption** — it uses `decrypt` command to dencrypt bit it is able also to encrypt which is how you prepare a text to store in a mapping. it uses Fernet AES-128-CBC signed with HMAC-SHA256 blablabla

- **Snipping** — stands behind `screenshot` and `tesseract` commands. Select an area of the screen and it either saves it as an image or reads its text with Tesseract and puts it in the clipboard.

---

## Examples

Short videos, one job each:

| Video | What it shows |
| --- | --- |
| [Keeping a remote session awake](https://youtube.com/) | Anti Idle, from first run to a working setup |
| [Logging in with two keys](https://youtube.com/) | user name and encrypted password on ALT + 1 and ALT + 2 |
| [Reading text off the screen](https://youtube.com/) | the tesseract command, and what to set before using it |
| [Groups of mappings](https://youtube.com/) | one set per application, switched while the module runs |

---

## Requirements

- Python 3.10+ on Windows 10 or 11
- Uses standard library modules (xxxxxxxx) plus the following third-party package: `PyQt6`, `ruamel.yaml`, `cryptography`, `keyboard`, `pynput`, `pyperclip`, `pyautogui`, `pygetwindow`, `pytesseract`, `Pillow`
- [Tesseract OCR](https://github.com/UB-Mannheim/tesseract/wiki), only for the `tesseract` command, installed separately with the language packs you need.

---

## Installation

```
git clone https://github.com/pyquerci/OmniaCMDs.git
cd OmniaCMDs
```

Install the third-party packages via pip and run it directly with Python.

---

## Documentation

**[omniacmds.example.com](https://omniacmds.example.com)**

Every command, every setting, every message the app can write, in English, Italian and Spanish — and the **compiled Windows executable**, which needs no Python at all.

---

## License

This project is licensed under the **GNU General Public License v3.0 (GPLv3)**. You are free to use, modify, and distribute this software under the terms of that license. See the [LICENSE](LICENSE) file for the full license text.

---

## Donations

If you value the work and want to help support its development, feel free to make a donation. Your support will be greatly appreciated:

- PayPal: https://paypal.me/pyquerci
- Buy Me a Coffee: https://buymeacoffee.com/pyquerci
- Bank transfer (no fees):
  - IBAN: `IT60Y0347501605000338088206`
  - BIC/SWIFT: `INGBITD1XXX`
  - Account holder: Andrea Querci
