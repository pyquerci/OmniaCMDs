# OmniaCMDs

A powerful anti-idle and key mapping solution for Windows, with extra built-in tools for screen capture, OCR, and text encryption.

---

## Overview

OmniaCMDs is built around two main components, called modules, powered by a flexible set of basic and advanced internal commands. It also includes two built-in tools, powered by advanced commands and fully usable as standalone utilities.

---

## Modules

There are two of them, each with a job of its own:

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

---

## Tools

Each tool stands behind one or more advanced commands and has a page of its own:

- **Encryption** — stands behind `decrypt`, and goes one step further; the command only decrypts, the tool also encrypts, which is how you prepare a text to store in a mapping. Fernet: AES-128-CBC signed with HMAC-SHA256, a key derived from the SHA-256 of your password, base64 output. There is nothing to configure; the algorithm is fixed.

- **Snipping** — stands behind `screenshot` and `tesseract`. Select an area of the screen and it either saves it as an image or reads its text with Tesseract and puts it in the clipboard.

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

- Windows 10 or 11
- Python 3.11+
- Third-party packages: `PyQt6`, `ruamel.yaml`, `cryptography`, `keyboard`, `pynput`, `pyperclip`, `pyautogui`, `pygetwindow`, `pytesseract`, `Pillow`
- [Tesseract OCR](https://github.com/UB-Mannheim/tesseract/wiki), only for the `tesseract` command, installed separately with the language packs you need

---

## Installation

```
git clone https://github.com/pyquerci/OmniaCMDs.git
cd OmniaCMDs
pip install PyQt6 ruamel.yaml cryptography keyboard pynput pyperclip pyautogui pygetwindow pytesseract Pillow
```

No installation required. Run it with:

```
pythonw main.pyw
```

The app writes its configuration in `config/` the first time it starts. Delete any of those files and a fresh copy appears on the next start.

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

- PayPal: <https://paypal.me/pyquerci>
- Bank transfer, with no fees on either side:
  - IBAN: `IT60Y0347501605000338088206`
  - BIC/SWIFT: `INGBITD1XXX`
  - Account holder: Andrea Querci
