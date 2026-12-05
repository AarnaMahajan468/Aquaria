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

She starts near the bottom-right of the main display. Left-click and drag her to move her. Right-click her for **Say hello** or **Quit**.

## Check on your desktop

1. Open a regular window behind Aquaria. Check that she stays above it and that you can see through the space around her sprite.
2. Watch her bob gently. Drag her to a new spot, then release and move your mouse away. She should stay where you dropped her.
3. Right-click Aquaria and choose **Say hello**. Dismiss the greeting, then choose **Quit**. The dragon should disappear and the command prompt should return.
