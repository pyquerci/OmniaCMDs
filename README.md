# OmniaCMDs

A Windows desktop app featuring:

- **Anti-Idle**: Simulates human-like input activity to keep sessions awake across RDP, SSH, Windows, and other environments.
- **Keyboard & Mouse Mapping**: Assign custom actions to ALT + any key or mouse button.
- **Custom Actions**: Type text, trigger keyboard shortcuts, execute commands, and automate repetitive tasks.
- **Built-in Tools**: Use integrated utilities such as screenshots, encryption/decryption, and OCR, either standalone or directly through keyboard and mouse mappings.

---

## Overview

`OmniaCMDs` has two modules. **Anti Idle** repeats a list of actions at a set interval, so a session is never considered idle, and can wait for a given window to be in front. **Key Mapper** listens for ALT + key and for the middle and side buttons of the mouse, and runs the command bound to them.

Both share the same commands: type a text, paste the clipboard, press a shortcut, write the date and time, pour a file into a form, open a file, capture the screen, read the text inside it. Passwords can be stored encrypted, so a key types them without keeping them in the open.

Nothing is installed and nothing is written outside its own folder, so it runs from a USB stick as well as from `C:\`.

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
