# Audio Visualizer Generator

## Demo Link:
[Demo Link](https://youtu.be/VDc-3Pej8-g)
## Github Repo:
[Repo Link](https://github.com/notLeReD/Audio-Visualizer-Generator)

## Description
This program loads an audio file, shows its waveform, allows you to rop a section, and plays it with a live visualizer.

## Features
- Load MP3, WAV, AAC, FLAC, OGG, etc.
- Waveform view with playhead + time counter
- Dragable start/end markers to crop the selection
- Play / stop (pause) / reset buttons
- A live bar visualizer with the following attributes:
    - Attack: how fast bars rise
    - Decay: how fast bars lower
    - Gain: how sensitive the bars are
    - Bars: the amount of bars in the visualizer

## Dependencies:
- [Python 3.10+](https://www.python.org/downloads/)
- [Librosa](https://librosa.org/doc/latest/index.html#) 
- [Matplotlib](https://matplotlib.org/stable/install/index.html)
- [NumPy](https://numpy.org/install/)
- [Pydub](https://github.com/jiaaro/pydub)
- [audioop-lts](https://pypi.org/project/audioop-lts/) (if running on Python version >= "3.13)
- [FFmpeg](https://www.ffmpeg.org/download.html)

## Running the program
1. Ensure Python 3.10+ and FFmpeg are installed on your machine.
    - Check PATH to ensure 'ffmpeg' and 'ffplay' are in your PATH.
2. Ensure the dependencies are installed in your program.
    - Run `pip install -r requirements.txt`, or install dependencies seperately.
3. Start the app:<br>
``python src/project.py``
4. Click **Load Audio**, pick a file, then press **Play**.

Note: running audio.py and loading the audio will print attributes of the picked audio

## Features to add:
- Adding different visualizers
- Exporting visualizers to various applications
    - After Effects
    - DaVinci Resolve Fusion
    - etc.
- Adding song name/artist somewhere
- Ability to change bg of visualizer

#### Notes:
- This project was initally ran on Python 3.14.
- This project is a final project for ANGM 2305 - Programming for Digital Arts at UTD