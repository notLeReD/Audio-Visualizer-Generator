#TODO:
# - lookup different audio systems/handlers for python
# - possible choices: (https://wiki.python.org/python/multimedia/Audio.html)
#   - pyAudio: bindings for PortAudio input/output
#   - pyDub: audio manipulation
#   - ffmpeg: decoder, encoder, transcoder, mux, streamer


import os
import subprocess
import tempfile
import tkinter as tk
import numpy as np
import librosa
import matplotlib.pyplot as plt
import matplotlib.animation as anim
from matplotlib.widgets import Slider
from matplotlib.ticker import ScalarFormatter
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from tkinter import filedialog
from pathlib import Path
from pydub import AudioSegment
from pydub.playback import play


#change these later when implementing
DIR_AUDIO = Path(__file__).resolve().parent.parent/"audio"
extensions = [".mp3", ".wav", ".aif", ".flac", ".alac", ".wma", ".aac", ".ogg"]
patterns = " ".join(f"*{ext}" for ext in extensions)
FILETYPES = [
    ("Audio files", patterns),
    ("MP3", "*.mp3"),
    ("WAV", "*.wav"),
    ("FLAC", "*.flac"),
    ("All files", "*.*"),
]

class Song():

    MIN_CROP = .05

    def __init__(self, audio):
        self.song = audio
        self.channels = audio.channels
        self.frame_rate = audio.frame_rate
        self.sample_width = audio.sample_width
        self.dBFS = audio.dBFS
        self.peak_amp = audio.max
        self.duration = len(audio)
        self.duration_s = self.duration / 1000
        self._proc = None
        self._tmp_path = None
        self.on_playhead = None
        self._spec = None
        self._hop = 512

    def __str__(self):
        return f"Channels:\t{self.channels}\nFrame Rate:\t{self.frame_rate}\nSample Width:\t{self.sample_width}\ndNFS:\t\t{self.dBFS}\nPeak Amp:\t{self.peak_amp}\nLength (ms):\t{self.duration}"

    """
    A custom ffplay wrapper to play audio files

    - PyDub has a common Windows bug with it's built in ffplay player 
    where tempfiles cannot be played due to a PermissionDenied error

    - To avoid this:
    1. Create temp file (mkstemp)
    2. Close Python's handle on it
    3. Write the audio onto it
    4. Play w/ ffplay
    5. Delete the temp file

    #param song: file to play
    #type Audiosegment
    """
    def ffplay_play(self, start = 0.0, volume = .35):
        self.stop()

        # Windows: close handle first or ffplay throws PermissionError
        fd, path = tempfile.mkstemp(suffix=".wav")
        os.close(fd)
        self._tmp_path = path

        _, end = self.crop_range
        self.song[int(start * 1000):int(end * 1000)].export(path, format="wav")
        self._proc = subprocess.Popen(["ffplay", "-nodisp", "-autoexit", "-loglevel", "error", "-af", f"volume={volume:.3f}", path])

    """
    This function closes the ffplay process when the program is stopped
    """
    def stop(self):
        #subprocess for ffplay exists
        if self._proc is not None and self._proc.poll() is None:
            self._proc.terminate()

            #if it still exists after terminating fully kill the process
            try:
                self._proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                self._proc.kill()
                self._proc.wait()

        self._proc = None

        # remove the tmp path for ffplay
        if self._tmp_path and os.path.exists(self._tmp_path):
            try:
                os.remove(self._tmp_path)
            except OSError:
                pass

        self._tmp_path = None

    def draw_matplot(self, master):
        samples, sr = self._to_librosa()
        dur = len(samples) / sr
        window_s = dur
        peak = np.abs(samples).max()

        fig = Figure(figsize=(4, 2), dpi=100)
        wav = FigureCanvasTkAgg(fig, master=master)
        ax = fig.add_subplot(111)

        ax.set_yticks([])
        fig.subplots_adjust(left=.05, right=.995, top=.97, bottom=.34)

        fig.set_facecolor("#2F2F34")
        ax.set_facecolor("#2E9C4F")

        cursor = ax.axvline(x=0, color="#EC4949", lw=2, animated=True)

        self._wav, self._fig, self._ax = wav, fig, ax
        self._cursor = cursor
        self._bg = None
        self._dur = dur
        self._scroll_slider = None
        self._zoom_slider = None

        librosa.display.waveshow(samples, sr=sr, ax=ax, linewidth=0.5, color="#e8e8e8")
        ax.set_xlim(0, window_s)
        ax.set_ylim(-peak * 1.1, peak * 1.1)

        self._crop_start = 0.0
        self._crop_end = dur
        self._drag = None

        self._start_line = ax.axvline(0, color="#3300ff")
        self._end_line = ax.axvline(0, color="#3300ff")

        tf = ax.get_xaxis_transform()
        self._shade_l = Rectangle((0, 0), 0, 1, transform=tf, color="#000000", alpha=.35, zorder=5)
        self._shade_r = Rectangle((0, 0), 0, 1, transform=tf, color="#000000", alpha=.35, zorder=5)

        ax.add_patch(self._shade_l)
        ax.add_patch(self._shade_r)

        wav.mpl_connect("button_press_event", self._on_press)
        wav.mpl_connect("motion_notify_event", self._on_motion)
        wav.mpl_connect("button_release_event", self._on_release)

        fmt = ScalarFormatter(useOffset=False)
        fmt.set_scientific(False)
        ax.xaxis.set_major_formatter(fmt)
        ax.set_xlabel("Time (s)", color="#e8e8e8")
        ax.tick_params(axis="both", color="#e8e8e8", labelcolor="#e8e8e8")

        if (dur > window_s):
            slider_ax = fig.add_axes([.15, .14, .7, .05])
            zoom_ax = fig.add_axes([.15, .05, .7, .05])
            
            self._scroll_slider = Slider(
                slider_ax, "Time (s)", 0, max(dur -.05, .05), valinit=0, valfmt="%.1f"
            )

            self._zoom_slider = Slider(
                zoom_ax, "Position", .05, dur, 30, valinit=dur, valfmt="%.2f"
            )

            def update(start):
                win = self._zoom_slider.val
                start = min(self._scroll_slider.val, dur - win)
                ax.set_xlim(start, start + win)
                fig.canvas.draw_idle()

            self._scroll_slider.on_changed(update)
            self._zoom_slider.on_changed(update)

        wav.mpl_connect("draw_event", self._on_draw)
        
        wav.draw()
        return wav  

    def _on_draw(self, event):
        self._bg = self._wav.copy_from_bbox(self._fig.bbox)
        self._ax.draw_artist(self._cursor)

    def _on_press(self, event):
        if event.inaxes is not self._ax or event.button != 1:
            return

        to_px = lambda x: self._ax.transData.transform((x, 0))[0]
        d_start = abs(to_px(self._crop_start) - event.x)
        d_end = abs(to_px(self._crop_end) - event.x)
        if min(d_start, d_end) <= 10:
            self._drag = "start" if d_start <= d_end else "end"

    def _on_motion(self, event):
        if self._drag is None or event.x is None:
            return

        x = self._ax.transData.inverted().transform((event.x, event.y))[0]
        
        if self._drag == "start":
            self._crop_start = min( max(x, 0.0), self._crop_end - self.MIN_CROP)
        else:
            self._crop_end = max( min(x, self._dur), self._crop_start + self.MIN_CROP)

        self._update_crop()

    def _on_release(self, event):
        self._drag = None

    def _update_crop(self):
        s, e = self._crop_start, self._crop_end

        self._start_line.set_xdata([s, s])
        self._end_line.set_xdata([e, e])
        self._shade_l.set_width(s)
        self._shade_r.set_x(e)
        self._shade_r.set_width(self._dur - e)
        self._wav.draw_idle()

    @property
    def crop_range(self):
        return self._crop_start, self._crop_end

    def cropped_seg(self):
        s, e = self.crop_range
        return self.song[int(s * 1000):int(e * 1000)]

    def set_playhead(self, t):
        if self.on_playhead:
            self.on_playhead(t)

        lo,hi = self._ax.get_xlim()
        if self._scroll_slider is not None and not (lo <= t <= hi):
            win = hi - lo
            start = min(max(t, 0), self.dur - win)
            self._scroll_slider.set_val(start)
            self._wav.draw()

        if self._bg is None:
            return

        self._cursor.set_xdata([t, t])
        self._wav.restore_region(self._bg)
        self._ax.draw_artist(self._cursor)
        self._wav.blit(self._fig.bbox)

    def _to_librosa(self):
        samples = np.array(self.song.get_array_of_samples(), dtype=np.float32)
        
        samples /= 2 ** (8 * self.song.sample_width - 1)

        if self.song.channels > 1:
            samples = samples.reshape((-1, self.song.channels)).T

            samples = librosa.to_mono(samples)

        sr = self.song.frame_rate

        return samples, sr

    def is_play(self):
        return self._proc is not None and self._proc.poll() is None

    def build_specto(self, n_bands = 48):
        samples, _ = self._to_librosa()

        mel = librosa.feature.melspectrogram(
            y = samples, sr = self.frame_rate, n_fft = 2048, hop_length= self._hop,
            n_mels = n_bands, fmax=(min(16000, self.frame_rate / 2))
        )

        db = librosa.power_to_db(mel, ref = np.max, top_db = 60)
        self._spec = (db + 60) / 60

    def bands_at(self, t):
        if self._spec is None:
            return None

        i = int(t * self.frame_rate / self._hop)
        i = min(max(i, 0), self._spec.shape[1] - 1)
        return self._spec[:, i]

"""
    This functon prompts the user for an audio file by opening their file explorer
"""
def prompt_user():
    root = tk.Tk()
    root.withdraw()

    file = filedialog.askopenfilename(title="Select a file", filetypes=FILETYPES)

    root.destroy()

    if file:
        return AudioSegment.from_file(file)

    return None

def main():
    song = Song(prompt_user())

    print(song)

    #song.draw_matplot()

    #song.ffplay_play()

    return()

if __name__ == '__main__':
    main()