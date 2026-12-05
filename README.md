# Aquaria

Aquaria is a little pixel-art water dragon for the Windows 11 desktop. She floats above other windows and gently bobs while she idles. Her sprite is drawn in Python and comes with no image files to download.

## Set up and run on Windows

Open **Anaconda Prompt** and change to the folder that contains `main.py`. Replace `<project-folder>` with that folder’s path, keeping the quotes. Then activate the existing `aquaria` environment.

```bat
cd /d "<project-folder>"
conda activate aquaria
python --version
```

You should see Python 3.12. If you haven't installed PySide6 in this environment yet, run:

```bat
python -m pip install -r requirements.txt
```

Start Aquaria from the same prompt:

```bat
python main.py
```

She starts near the bottom-right of the main display. Left-click and drag her to move her. Right-click her for **Say hello**, **Chat**, or **Quit**.

### Double-click or use a desktop shortcut

Once the `aquaria` Conda environment is set up, open the project folder in File Explorer and double-click `launch_aquaria.bat`. The launcher uses the existing environment and runs from the project folder. If it fails, read the error in the console before pressing a key to close it. If it cannot find Conda, run the launcher from an Anaconda or Miniconda Prompt.

To create a desktop shortcut, right-click `launch_aquaria.bat` and choose **Show more options** → **Send to** → **Desktop (create shortcut)**. Rename the shortcut **Aquaria** if you like, then double-click it to launch. Keep the `.bat` file in the project folder. [Microsoft’s desktop shortcut instructions](https://support.microsoft.com/en-us/windows/experience/personalization/customize-the-desktop-icons-in-windows)

## Chat with Aquaria

Choose **Chat** to open the panel beside Aquaria. The mode selector starts on **Local AI · qwen2.5:0.5b**. Type a message and press **Enter** or click **Send**. While Ollama is working, the panel shows **Aquaria is thinking…** and waits for the current reply before you can send another message. For each request, Aquaria sends your new message and up to two previous successful Local AI exchanges to Ollama. The Local AI input limit is 500 characters per message.

Switch to **Offline preset replies** for built-in responses to greetings, study, and tiredness, plus a general reply. Preset mode works with Ollama stopped, and preset conversations stay in the panel.

Close the panel to hide it. A pending reply can finish while the panel is hidden. Choose **Chat** again to see the same conversation while Aquaria is running. Choose **Quit** to cancel a pending request and close both windows.

### Set up Ollama on Windows

1. Install Ollama for Windows, then launch it from the Start menu. [Ollama for Windows documentation](https://docs.ollama.com/windows)
2. Open a new terminal and run `ollama pull qwen2.5:0.5b` to download the model. Then run `ollama list` and check that `qwen2.5:0.5b` appears. [Ollama model page](https://ollama.com/library/qwen2.5:0.5b)
3. Start Aquaria and send a message in **Local AI · qwen2.5:0.5b** mode. Aquaria sends chat requests only to `http://127.0.0.1:11434/api/chat`. After downloading the model, chat can run without internet access, API keys, or sign-in.

### Troubleshoot Local AI

- **Could not reach Ollama.** Launch Ollama from the Start menu, or run `ollama serve` in a separate terminal if Ollama is stopped. In PowerShell, `Invoke-RestMethod http://127.0.0.1:11434/api/tags` should return the local model list.
- **Model missing.** Run `ollama pull qwen2.5:0.5b`, then check the name with `ollama list` and send a new message.
- **Timed out or invalid reply.** Requests expire after 60 seconds. Try again after Ollama has had time to load the model. If the problem persists, restart Ollama and check that the local model responds with `ollama run qwen2.5:0.5b`.
- You can select **Offline preset replies** after a failed request and keep chatting without Ollama.

## Check on your desktop

1. Open a regular window behind Aquaria. Check that she stays above it and that you can see through the space around her sprite.
2. Watch her bob gently. Drag her to a new spot, then release and move your mouse away. She should stay where you dropped her.
3. Right-click Aquaria and choose **Say hello**, then dismiss the greeting. Drag Aquaria near a screen edge, choose **Chat**, and check that the entire panel stays visible. If you have a second display, try it there too.
4. With Ollama running, send `Hello` with **Enter**. While **Aquaria is thinking…** is visible, check that Aquaria still bobs and can be dragged. Press **Enter** again to confirm it starts no second request. Close and reopen Chat and check that the reply appears once.
5. Stop Ollama and send another message. Check that the panel says **Local AI is unavailable**. Switch to **Offline preset replies** and send `I am studying` with **Send**. Try `I feel tired` and `<b>How are you?</b>`, and check that the angle brackets appear literally. An empty or whitespace-only message should add nothing to the history.
6. Restart Ollama, switch back to Local AI, and send a message. Choose **Quit** while the request is pending. Both windows should close and the command prompt should return.
