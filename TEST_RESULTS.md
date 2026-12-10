# Verification report

## Environment

- Python 3.12.16, Linux x86-64.
- Fresh virtual environment using only requirements-dev.txt and its dependencies.
- PySide6-Essentials 6.12.1, pytest 9.2.0, PyInstaller 6.22.3.
- Qt offscreen rendering; no physical Windows desktop or GPU inference.

## Completed

| Check | Result |
| --- | --- |
| Automated test suite | **20 passed in 8.24 seconds** in the clean environment |
| Source launch/normal quit smoke test | Passed |
| PyInstaller one-folder Linux build | Completed with the minimal dependency set |
| Packaged Linux launch/normal quit smoke test | Exit code 0 |
| Chat and all settings tabs rendered | Inspected offscreen; text and controls visible |
| Existing sprite and new expressions | Rendered and inspected |
| Model-comparison CLI | 24 rows from two mock models; context reset per question; quality ratings left blank |

The suite exercises click versus drag, sleeping/waking/quitting, preference round-trips and
validation, opt-in reminders, quiet/sleep/dialog/chat suppression, unread clearing,
preset replies, settings changes, clearing context, preference-file chat exclusion,
valid mock AI requests, bounded history, missing/cloud/remote models, redirects,
invalid/incomplete replies, HTTP errors, malformed encoding, connection failures,
cancellation and timeout recovery.

Offscreen Qt emitted expected platform messages such as "This plugin does not support raise()".
These do not verify real Windows window activation, tray integration or notifications.

## Not verified here

- Windows .bat execution, Windows executable build or operation on a second Windows laptop.
- Real Ollama generation, model quality, GPU compatibility, installation experience or timing.
- Actual Windows desktop notification behaviour, multiple monitors and high-DPI layouts.
- A real Aquaria/Ollama network capture, independent security review or full dependency-license audit.
- Clinical safety: the system prompt is a behavioural instruction, not a certified safeguard.

No Windows executable or real model-comparison scores are included. The archive is a tested
source beta with Windows build scripts. Follow RELEASE_CHECKLIST.md before public release.

## Installer diagnostic revision

The setup script now distinguishes Python discovery, environment creation, pip, package-download
and Qt-import failures. It checks the dependency metadata version range (Python 3.10–3.15, 64-bit),
tries both py and python, and saves setup.log. This batch revision was statically checked only;
Windows execution and diagnosis of the reported setup failure still require the user’s error output.
