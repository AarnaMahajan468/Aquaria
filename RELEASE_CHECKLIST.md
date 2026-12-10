# Windows release checklist

The source beta is implemented. Complete these Windows-specific checks before calling a build released.

- [ ] Run setup_windows.bat on a Windows machine with Python 3.12.
- [ ] Run build_windows.bat and verify all tests pass there.
- [ ] Copy the entire generated folder to a second Windows computer without Python.
- [ ] Double-click Aquaria.exe and complete first-run setup.
- [ ] Test preset chat with Ollama absent; errors should explain AI setup without crashing.
- [ ] Install a local model, select it in Settings and confirm real AI chat.
- [ ] Stop and retry a reply; clear conversation; confirm old information is not included in subsequent context.
- [ ] Check the selected model's speed and answer quality on the target laptop.
- [ ] Verify drag versus click, screen edges and multiple monitors at 100%, 150% and 200% scaling.
- [ ] Verify right-click menu, manual states, launch greeting and sleeping quit.
- [ ] Confirm saved colour/name/personality settings survive restart.
- [ ] Verify reminders, quiet mode and unread indicators; use a short timer only in a development copy.
- [ ] Verify generic desktop alerts and behaviour with Windows notifications disabled.
- [ ] Confirm no reminders while sleeping or chatting, and no burst after system resume.
- [ ] Configure Ollama local-only mode and demonstrate offline chat after setup.
- [ ] Inspect actual Aquaria/Ollama traffic and confirm documented data handling.
- [ ] Include dependency notices, README and privacy limitations with the ZIP.
- [ ] Record the tested Windows version, hardware, model and any known issues.

This beta does not include a signed installer, Windows autostart, automatic updates, cloud accounts,
website protection, a therapy service or a trained emotion classifier.
