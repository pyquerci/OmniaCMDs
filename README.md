# OmniaCMDs

A Windows desktop app that keeps a session awake and turns ALT + a key, or a mouse button, into any command you choose.

---

## Overview

`OmniaCMDs` has two modules. **Anti Idle** repeats a list of actions at a set interval, so a session is never considered idle; it can wait for a given window to be in front and stays quiet while you work elsewhere. **Key Mapper** listens for ALT + key and for the middle and side buttons of the mouse, and runs the command bound to them.

Both share the same commands: type a text, paste the clipboard, press a shortcut, write the date and time, type the contents of a file, open a file, capture the screen, read the text inside it. Two tools complete it: **Snipping**, which captures an area and saves it or reads its text with Tesseract, and **Encryption**, which stores a password encrypted so a key can type it without keeping it in the open.

Nothing is installed and nothing is written outside its own folder, so it runs from a USB stick as well as from `C:\`.

---

## Documentation

**[omniacmds.example.com](https://omniacmds.example.com)** — full documentation and the compiled Windows executable.

This repository holds the source. The website covers every command, every message the app can write, the settings and the configuration files, in English, Italian and Spanish.

---

## Features

- Two modules, started from the Dashboard or with a keyboard shortcut from anywhere
- Eleven commands, shared between the modules, bound to keys and to five mouse buttons
- Groups of mappings, switched while the module runs
- Passwords stored encrypted, with one key asked at start and kept in memory only
- Screen capture, by area or full screen, with text recognition through Tesseract
- Settings in plain YAML files, editable in the app or in a text editor
- Three languages, icon sets and sound sets, all replaceable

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

A compiled executable, built with PyInstaller, is available on the [website](https://omniacmds.example.com) and needs no Python at all.

---

## Usage

The app has four pages: **Dashboard**, to start and stop the modules; **Settings**, for the app, the modules and their commands; **Tools**, for Snipping and Encryption by hand; **About**, for version and links.

A module has to be stopped before its settings can be changed, and the app refuses to close while one is running.

---

## Configuration

Five files in `config/`, next to the app, written in YAML with comments:

| File | What it holds |
| --- | --- |
| `app.ini` | language, icon set, side menu, tray icon, window size |
| `anti_idle.yaml` | shortcuts, repetition, windows to watch, actions, waits |
| `key_mapper.yaml` | shortcut, active group, sounds, every group of mappings |
| `screenshot.yaml` | the `screenshot` command and its options |
| `tesseract.yaml` | the `tesseract` command, its language and its options |

The app writes them the first time it starts. Delete any of them and a fresh copy appears on the next start.

---

## Known Issues

- Settings are not checked before they run. A command that cannot do its job types a message where you are typing — `KM_MODULE_FILE_NOT_FOUND`, `KM_MODULE_DECRYPT_FAILED` and the like — or quietly does nothing. The website lists them all.
- `clock` passes your format straight to `strftime`: known codes are replaced, anything else is copied as it is, so a mistake in the format prints the mistake.
- A Tesseract language pack that is not installed raises no error; the reading is simply poor.
- The encryption key is derived from a single fast hash of the password, with no salt. It keeps a password out of a plain text file; it is not meant to resist someone who has the encrypted text and time to try millions of guesses.
- While a long text is being typed, a left click stops it. This is intentional.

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
