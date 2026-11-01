# OmniaCMDs
[![created by](https://img.shields.io/badge/created%20by-Andrea%20Querci-555?style=flat-square)](https://github.com/pyquerci)
[![release](https://img.shields.io/github/v/release/pyquerci/OmniaCMDs?style=flat-square&color=007ec6)](https://github.com/pyquerci/OmniaCMDs/releases)
![platform](https://img.shields.io/badge/platform-Windows%2010%20%7C%2011-0078D6?style=flat-square)
![python](https://img.shields.io/badge/python-3.10%2B-3776AB?style=flat-square)
[![stars](https://img.shields.io/github/stars/pyquerci/OmniaCMDs?style=flat-square&color=dfb317)](https://github.com/pyquerci/OmniaCMDs/stargazers)
[![license](https://img.shields.io/github/license/pyquerci/OmniaCMDs?style=flat-square&color=97ca00)](LICENSE)
[![docs](https://img.shields.io/badge/docs-omniacmds.querci.ovh-1f7a3d?style=flat-square)](https://omniacmds.querci.ovh)

A powerful anti-idle and key mapping solution for Windows, with extra built-in tools for screen capture, OCR, and text encryption.

![OmniaCMDs demo](demo.png)

---

## Discaimer

This README provides a brief overview of the software and its core functionality, but does not cover every aspect in detail. For comprehensive documentation, additional details, and access to the precompiled executable (ready to run without requiring a Python installation), rather than just the source code, please visit the official [OmniCMDs](https://omniacmds.querci.ovh) website.

---

## Overview

OmniaCMDs is built around two main components, called modules:

- **Anti Idle** — simulates human-like input to keep sessions active in any environment where periodic user input is required to prevent inactivity or timeouts. It can run continuously or be configured to activate only when a specific window or application is in focus, ensuring it never interferes with the user's normal workflow.

- **Key Mapper** — assigns actions to ALT + any key of the keyboard and to the middle and side buttons of the mouse (type a text, press a shortcut, open a file, and more).

Both work through internal commands, most of them shared. Three are marked as *advanced* because they carry enough settings of their own to deserve a page in Settings:

| Command | What it does | Anti Idle | Key Mapper | Type |
| --- | --- | :---: | :---: | --- |
| `text` | Types the text you wrote | ✔ | ✔ | normal |
| `shortcut` | Presses a key combination | ✔ | ✔ | normal |
| `clock` | Types the date and time | ✔ | ✔ | normal |
| `load` | Types the contents of a text file | ✔ | ✔ | normal |
| `start` | Opens a file with the program Windows uses for it | | ✔ | normal |
| `clipboard` | Types the text saved in the clipboard | | ✔ | normal |
| `mouse` | Moves the pointer a little | ✔ | | normal |
| `decrypt` | Types a text that is stored encrypted | | ✔ | advanced |
| `screenshot` | Captures the screen and saves an image | | ✔ | advanced |
| `tesseract` | Captures the screen, reads the text and save it in the clipboard | | ✔ | advanced |

Advanced commands are also used by two standalone built-in tools:

- **Encryption** — Uses Fernet as its sole supported encryption algorithm, providing symmetric encryption based on AES-128-CBC with HMAC-SHA256 authentication. Encrypted values are returned as Base64-encoded strings. The `decrypt` command is part of this tool and is used by the Key Mapper module to retrieve the original plaintext from encrypted values. It helps protect sensitive information by ensuring that plaintext data is encrypted before being stored in the module configuration.

- **Snipping** — Powers the `screenshot` and `tesseract` commands. It allows users to select a specific area of the screen and either save it as an image (screenshot) or extract its text using Tesseract OCR (tesseract), automatically copying the recognized text to the clipboard. Both functions have dedicated configuration options available in the Settings.

---

## Requirements

- Python 3.10+ on Windows 10 or 11
- Standard libraries: `base64`, `copy`, `ctypes`, `datetime`, `hashlib`, `io`, `json`, `os`, `pathlib`, `random`, `re`, `sys`, `threading`, `time`, `webbrowser`
- Third-party packages: `PyQt6`, `ruamel.yaml`, `cryptography`, `keyboard`, `pynput`, `pyperclip`, `pyautogui`, `pygetwindow`, `pytesseract`, `Pillow`
- Tesseract OCR, only for the `tesseract` command, installed separately with the language packs you need. Download it from the [UB-Mannheim](https://github.com/UB-Mannheim/tesseract/wiki) repository, here on GitHub.

---

## Installation and Run

```
git clone https://github.com/pyquerci/OmniaCMDs.git
cd OmniaCMDs
pip install -r requirements.txt
pythonw main.pyw
```

Double-clicking `main.pyw` works too, and is the easier way to run the software. The app itself needs no installation. Tesseract OCR is installed separately, and only if you plan to use the `tesseract` command.

---

## License

This project is licensed under the **GNU General Public License v3.0 (GPLv3)**. You are free to use, modify, and distribute this software under the terms of that license. See the [LICENSE](https://github.com/pyquerci/OmniaCMDs/blob/main/LICENSE) file for the full license text.

---

## Donations

If you value the work and want to help support its development, feel free to make a donation. Your support will be greatly appreciated.

### PayPal and Buy Me a Coffee

The quick way, with a PayPal account or a credit/debit card through Buy Me a Coffee:

[![PayPal](https://img.shields.io/badge/PayPal-donate-00457C?style=for-the-badge&logo=paypal&logoColor=white)](https://paypal.me/pyquerci)
[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-support-FFDD00?style=for-the-badge&logo=buymeacoffee&logoColor=white&labelColor=404040)](https://buymeacoffee.com/pyquerci)

### Bank transfer

Another option is a bank transfer, where no platform takes a cut. Within the EU and the rest of the SEPA area it is usually free on both sides, depending on your bank, and every cent arrives:

| Field | Value |
| --- | --- |
| IBAN | `IT60Y0347501605000338088206` |
| BIC/SWIFT | `INGBITD1XXX` |
| Account holder | Andrea Querci |
