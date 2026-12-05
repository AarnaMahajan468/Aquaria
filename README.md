# Aquaria

Aquaria is a little pixel-art water dragon for the Windows 11 desktop. She floats above other windows and gently bobs while she idles. Her sprite is drawn in Python and comes with no image files to download.

## Set up and run on Windows

Open **Anaconda Prompt**, change to the project folder, and activate the existing `aquaria` environment. Adjust the path if your project is in a different folder.

```bat
cd /d "%USERPROFILE%\OneDrive\AARNA\PLACEMENTS\Project Aquaria"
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

## Chat with Aquaria

Choose **Chat** to open a panel beside Aquaria. Type a message and press **Enter** or click **Send**. The panel is labeled **Offline preset replies**. Aquaria has built-in responses for greetings, study, and tiredness, plus a general reply. The chat runs entirely offline.

Close the panel to hide it. Choose **Chat** again to see the same conversation while Aquaria is running. Choose **Quit** to close both the panel and Aquaria.

## Check on your desktop

1. Open a regular window behind Aquaria. Check that she stays above it and that you can see through the space around her sprite.
2. Watch her bob gently. Drag her to a new spot, then release and move your mouse away. She should stay where you dropped her.
3. Right-click Aquaria and choose **Say hello**, then dismiss the greeting. Drag Aquaria near a screen edge, choose **Chat**, and check that the entire panel stays visible. If you have a second display, try it there too.
4. Send `Hello` with **Enter** and `I am studying` with **Send**. Try `I feel tired` and a general message such as `<b>How are you?</b>`. Check that you get a reply to each and that the angle brackets appear literally. Try an empty or whitespace-only message and check that it adds nothing to the history.
5. Close the chat panel and check that Aquaria stays on screen. Open **Chat** again and check that the same conversation is there. With the panel open, choose **Quit** and check that both windows close and the command prompt returns.
