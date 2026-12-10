# Aquaria — desktop companion beta

A customizable pixel-art water dragon with local AI chat, expressive states,
optional check-ins and a Windows build script. Based on your original three-file app.

## Start on Windows

Keep your original project as a backup. Extract this entire project into a new folder.

### Run the source version

1. Use **64-bit Python 3.10–3.15**. Python 3.12 is the tested recommendation, not an exact requirement. Install it from https://www.python.org/downloads/ only if necessary.
2. Double-click **setup_windows.bat**. It creates a private `.venv` and installs the pinned Qt dependency. An internet connection is required for this step.
3. Double-click **launch_aquaria.bat**.
4. Choose a name, colour palette and personality. For an immediate no-model trial, turn off **Use local AI** on the Chat tab. Preset replies are limited, not an AI model.

The scripts are independent of your old launcher and Anaconda environment.
If launching fails, open a terminal in this folder and run:

```bat
.venv\Scripts\python.exe main.py
```

This keeps the error visible instead of closing the launch window.

If setup fails, read the stage-specific error and `setup.log`. If Python is available only
in Anaconda, open Anaconda Prompt, change to this project folder with `cd /d "YOUR_FOLDER"`,
and run `setup_windows.bat` there. Do not install another Python just because a package download failed.

### Enable local AI

1. Install and start Ollama: https://ollama.com/download
2. For a lightweight starting model, run:

```bat
ollama pull qwen2.5:0.5b
```

3. Open Aquaria's **Settings → Chat → Check installed models**.
4. Choose a supported local model, enable local AI and save.

The original `qwen2.5:0.5b` remains the default so an existing installation can be reused.
It is a small model and can produce weak or incorrect answers. You can separately install
and select a larger local GGUF model supported by your Ollama installation and hardware.
No claim is made that a particular larger model has been benchmarked on your laptop.
Aquaria does not bundle Ollama, download model weights or use an online AI fallback.

For local-only Ollama configuration, see **PRIVACY.md** before using sensitive information.
Initial Python/Ollama/model downloads require a connection; the installed local model can then run offline.

## Controls

| Action | Result |
| --- | --- |
| Left-click dragon or tray icon | Open/focus chat; wake if sleeping |
| Drag dragon | Move it; releasing does not open chat |
| Right-click dragon/tray | Controls, settings, quiet mode, celebration, clear and quit |
| Sleep | Pause animated bobbing/reminders, stop pending reply, hide chat |
| Wake up | Brief wake transition, then idle |
| Smile / curious / concerned | Temporary expression |
| Celebrate a completed goal | Add a celebration for a goal you explicitly report |
| Stop reply | Cancel the client request without adding it to model history |
| Clear conversation | Cancel pending reply; clear visible chat, draft, unread count and model context |
| Quit | Brief sleeping pose, then clean shutdown |

Aquaria does not know your screen, browser, progress or feelings. Expression rules are
simple keyword/question-mark checks, not a trained emotion classifier. Startup greetings use
the laptop's local clock. Windows forced shutdowns cannot guarantee a farewell animation.

## Reminders and unread messages

Reminders are **off by default**. Enable them in Settings and choose 15–180 minutes.
They alternate between breaks and friendly check-ins. Quiet mode pauses proactive messages.
Reminders are skipped while sleeping, chatting, generating, configuring the app or just after
an interaction; skipped reminders do not accumulate. No messages are generated while the app is closed.

Unread messages appear as a badge on the dragon and a dot on the tray icon. Clicking chat clears
the badge. Messages only last for this running session. Desktop alerts are separately opt-in
and contain a generic notification rather than names, chat contents or goal text.
Desktop notifications depend on OS settings. There is no Windows taskbar badge integration.

## Conversation behaviour

- Chat UI retains at most 400 text blocks, in memory only.
- The model sees up to six completed turns, capped at 10,000 history characters.
- Messages are limited to 2,000 characters; generation uses a 4,096-token context request and a 512-token output limit.
- The character cap is not an exact token count; long/multilingual input can still approach the model's context limit.
- Long responses can be cut off by the generation limit.
- Changing settings resets model context; the UI explains that visible messages remain until cleared.
- Local-model metadata is checked before each chat request. Known cloud aliases, remote records and redirects are rejected.
- Supportive instructions do not guarantee safe or correct model behaviour. This is not a therapy product.

## Build a downloadable Windows app

After setup, double-click **build_windows.bat**. It installs build/test dependencies, runs the tests,
creates the icon and builds an executable with PyInstaller.

The result is:

```text
dist/Aquaria/Aquaria.exe
```

Distribute **the entire `dist/Aquaria` folder**, including `_internal`, as a ZIP.
The recipient extracts it and double-clicks `Aquaria.exe`; they do not need Python.
Ollama and its selected model are still separate prerequisites for AI chat.

The build script must run on Windows. The supplied source ZIP is **not a prebuilt Windows executable**.
The current verification was performed on Linux with offscreen Qt. A Linux PyInstaller build
does not establish Windows compatibility. Follow **RELEASE_CHECKLIST.md** before publishing a Windows beta.
Code signing and an installer are not included; Windows may show an unsigned-app warning.

## Development and tests

```bat
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.venv\Scripts\python.exe -m pytest -q
```

Tests use temporary preferences and a loopback mock Ollama server; no model is downloaded.
For a short launch-and-exit check with temporary preferences and no AI requests:

```bat
.venv\Scripts\python.exe main.py --smoke-test
```

## Compare models without collecting user chats

Install your chosen models first. Then, for example:

```bat
.venv\Scripts\python.exe evaluate_models.py --models qwen2.5:0.5b qwen2.5:3b --output comparison.csv
```

This explicitly requested utility sends 12 fixed synthetic questions to each model and writes
response times, answers and errors to the named CSV. It never reads Aquaria's chat or preferences.
It refuses to overwrite an existing file. Score each answer manually: **0 = wrong/unhelpful,
1 = partly correct/useful, 2 = correct/useful**, using the expected-answer column.
Report failed requests, average/median latency and quality separately. First-generation model
loading affects latency; note hardware, model tags, date and warm/cold conditions when comparing.
This is a small exploratory evaluation, not a comprehensive safety benchmark.

## File map for learning

| File | Responsibility |
| --- | --- |
| `main.py` | Character, mouse events, state transitions, reminders and shutdown |
| `sprites.py` | Original pixel art, palettes, expressions and icon drawing |
| `chat_dialog.py` | Chat controls, history, busy state and unread signals |
| `ollama_client.py` | Local HTTP requests, model checks, history limits and cancellation |
| `settings_dialog.py` | Setup, customization and model-selection UI |
| `config.py` | Typed preferences and QSettings persistence |
| `behavior.py` | Greetings, explicit reaction rules and personality instructions |
| `replies.py` | Limited offline preset responses |
| `evaluate_models.py` | Optional synthetic model-comparison utility |

SQL, user analytics, browser monitoring, accounts, persistent chat history and the optional
trained emotion classifier are outside this beta. See **TEST_RESULTS.md** for verification details.
