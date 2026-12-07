import tkinter as tk
import tkinter.font as tkfont
import audio as aud
import time
import numpy as np
import math
from audio import Song
from tkinter import colorchooser

FONT_FAMILY = "Yu Gothic UI"

class App(tk.Tk):
    
    def __init__(self):
        super().__init__()

        # changing the default font for every tkinter widget
        for name in ("TkDefaultFont", "TkTextFont", "TkMenuFont", "TkHeadingFont", "TkCaptionFont"):
            tkfont.nametofont(name).configure(family=FONT_FAMILY, size=10)

        # intilization of the window
        self.title("Audio-Visualizer Generator")
        self.configure(background="#232327")
        self.minsize(500, 350)
        self._center()

        # variables for playback
        self._tick_id = None
        self._play_start = None
        self.AUDIO_LATENCY = 0.0
        self._pos = 0.0
        self.loaded_song = None

        # variables for visualizer
        self.N_BARS = 48
        self.attack = .6    # how fast bars rise (0-1)
        self.decay = .88    # how fast they drop (0-1)
        self.gain = 1       # sens
        self.color = "#0ca6a3"
        self.style = "Bars"
        self.levels = np.zeros(self.N_BARS)
        self.bars = []


        # setting protocol for closing the window
        self.protocol("WM_DELETE_WINDOW", self.on_close)


        self.widgets()

    def _center(self, width=None, height=None, scale=0.7):
        self.update_idletasks()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        width = width or int(sw * scale)
        height = height or int(sh * scale)
        
        x = (self.winfo_screenwidth() - width) // 2
        y = (self.winfo_screenheight() - height) // 2 - 30
        
        self.geometry(f"{width}x{height}+{x}+{y}")

    def widgets(self):
        self._button_widgets()
        self.waveform_widget = None

        self.graph_row = tk.Frame(self, background="#2F2F34")

        self.load_button.pack(pady=5, padx=5, side=tk.LEFT)
        self.title.pack(expand=True)

        self.time_label = tk.Label(
            self.graph_row,
            text="0:00:0\n/ 0.00:0",
            font=(FONT_FAMILY, 12),
            width = 8,
            justify = "center",
            bg = "#2F2F34",
            fg = "#e8e8e8"
        )
        self.time_label.pack(side=tk.LEFT, padx=(8, 4))

        self.status_label = tk.Label(
            self,
            text = "Loading...",
            font=(FONT_FAMILY, 24),
            bg = "#2F2F34",
            fg = "#e8e8e8"
        )

        self.viz = tk.Canvas(self, height=160, bg="#2f2f34", highlightthickness=0)
        self.viz.bind("<Configure>", self._make_bars)
        self._setting_widgets()

    def _button_widgets(self):

        # first row of buttons
        self.button_r1 = tk.Frame(self, background="#2F2F34")
        self.button_r1.pack(side="top", fill="x", pady = 3, padx = 3) 

        # first row
        self.load_button = tk.Button( 
                    self.button_r1,
                    text="Load Audio", 
                    command=self.on_load,
                    padx=18, pady = 6,
        )

        self.title = tk.Label(
            self.button_r1,
            text="Audio Visualizer Generator",
            font=(FONT_FAMILY, 18),
            fg = "#e8e8e8",
            background="#2F2F34"
        )

        # second row of buttons
        self.button_r2 = tk.Frame(self, background ="#2F2F34")
        
        self.play_button = tk.Button(
            self.button_r2, 
            text="Play Audio", 
            command=self.on_play,
            padx=18, pady = 6,
        )

        self.stop_button = tk.Button(
            self.button_r2,
            text="Stop Audio", 
            command=self.on_stop,
            padx=18, pady = 6,
        )

        self.reset_button = tk.Button(
            self.button_r2,
            text="Reset Audio",
            command=self.on_reset,
            padx=18, pady = 6,
        )

    def _setting_widgets(self):
        self.settings = tk.Frame(self, bg="#2f2f34")
        
        def slider(label, lo, hi, init, res, cmd):
            s = tk.Scale(self.settings, from_=lo, to=hi, resolution=res, label=label,
                            orient=tk.HORIZONTAL, length=110, command=cmd,
                            bg="#2f2f34", fg="#2E9C4F", troughcolor="#ffffff",
                            highlightthickness=0)

            s.set(init)
            s.pack(side="left", padx=4)
            return s

        slider("Attack", 0.1, 1.0, self.attack, 0.05, lambda v: setattr(self, "attack", float(v)))
        slider("Decay", 0.5, 0.98, self.decay, 0.01, lambda v: setattr(self, "decay", float(v)))
        slider("Gain", 0.5, 2.0, self.gain, 0.1, lambda v: setattr(self, "gain", float(v)))
        slider("Bars", 8, 96, self.N_BARS, 1, self.on_bar_count)

        tk.Button(self.settings, text="Color", command=self.on_color).pack(side="left")

    def _make_bars(self, event=None):
        c = self.viz
        c.delete("all")
        n = self.N_BARS
        
        self.bars = [c.create_rectangle(0, 0, 0 , 0, fill=self.color, width=0)
                    for _ in range(n)]

    def _update_bars(self, t):
        target = self.loaded_song.bands_at(t) if t is not None else None
        if target is None:
            target = np.zeros(len(self.loaded_song._spec) if self.loaded_song._spec is not None else self.N_BARS)

        target = np.interp(np.linspace(0, len(target) - 1, self.N_BARS), np.arange(len(target)), target)

        target = np.clip(target * self.gain, 0, 1)
        
        self.levels = np.where(target,
                               self.levels + (target - self.levels) * self.attack,
                               self.levels * self.decay)

        self._draw_levels()

    def _draw_levels(self):
        c = self.viz
        w, h = c.winfo_width(), c.winfo_height()
        n = self.N_BARS
        bw = w / n

        for k, bar in enumerate(self.bars):
            v = float(self.levels[k])
            c.coords(bar, k * bw + 1, h - v * h * .95, (k + 1) * bw - 1, h)

    def _fall(self):
        self._update_bars(None)
        if self.levels.max() > .01:
            self.after(30, self._fall)

    def on_load(self):
        self._cancel_tick()
        # stop playing audio when new song is loaded
        self._pos = 0.0
        if self.loaded_song is not None:
            self.loaded_song.stop()

        audio = aud.prompt_user()

        if audio is None:
            return

        self.loaded_song = Song(audio)
        #print(self.loaded_song)

        self.status_label.pack(pady=4)
        self.update_idletasks

        self.loaded_song.build_specto()

        self.status_label.forget()

        self._load_waveform()
        self.button_r2.pack(pady=4, padx=4)
        self.play_button.pack(side ="left", padx=2, pady=2)
        self.stop_button.pack(side ="left", padx=2, pady=2)
        self.reset_button.pack(side="left", padx=2, pady=2)


    def _load_waveform(self):
        #check if alr loaded, delete if so
        if self.waveform_widget is not None:
            self.waveform_widget.destroy()
            self.waveform_widget = None

        self.graph_row.pack(side=tk.TOP, fill = tk.X, pady=(0,4))

        waveform = self.loaded_song.draw_matplot(master=self.graph_row)
        self.waveform_widget = waveform.get_tk_widget()

        self.waveform_widget.pack(side=tk.LEFT, fill=tk.X, expand=True, pady=(0, 4))

        self.loaded_song.on_playhead = self._update_time
        self._update_time(0)

        self.settings.pack(side=tk.BOTTOM)
        self.viz.pack(side=tk.BOTTOM, fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

    def _update_time(self, t):
        def fmt(x):
            tenths = int(x * 10)
            return f"{tenths // 600}:{(tenths % 600)/ 10:04.1f}"

        total = self.loaded_song.duration_s
        self.time_label.config(text=f"{fmt(t)}\n{fmt(total)}")

        self._update_bars(t)

    def on_play(self):
        if self.loaded_song.is_play():
            return

        s, e = self.loaded_song.crop_range # jump to start if outside selection
        if not (s <= self._pos < e):
            self._pos = s
        
        self._cancel_tick()
        self.loaded_song.ffplay_play(start=self._pos)
        self._play_start = time.perf_counter() - self._pos

        self._pos_start = self._pos
        self._tick()
        
    def on_stop(self):
        self._cancel_tick()
        self.loaded_song.stop()
        self._pos = self.loaded_song.crop_range[0]
        self.loaded_song.set_playhead(self._pos)
        self._fall()

    def on_reset(self):
        self._cancel_tick()
        self.loaded_song.stop()
        self._pos = 0.0
        self.loaded_song.set_playhead(0)
        self._fall()

    def on_bar_count(self, v):
        self.N_BARS = int(float(v))
        self.levels = np.zeros(self.N_BARS)
        self._make_bars()

    def on_color(self):
        rgb, hex_ = colorchooser.askcolor(color=self.color)
        if hex_:
            self.color = hex_
            for item in self.bars:
                self.viz.itemconfig(item, fill=hex_)

    def _tick(self):
        elap = time.perf_counter() - self._play_start - self.AUDIO_LATENCY
        _, end = self.loaded_song.crop_range

        finished = elap >= end

        exited = elap > self._pos_start + 1.0 and not self.loaded_song.is_play()

        if finished or exited:
            self.on_reset() # rewind when song finished
            return

        self._pos = max(elap, 0.0)
        self.loaded_song.set_playhead(max(elap, 0))
        self._tick_id = self.after(30, self._tick)

    def _cancel_tick(self):
        if self._tick_id is not None:
            self.after_cancel(self._tick_id)
            self._tick_id = None

    def on_close(self):
        if self.loaded_song is not None:
            self.loaded_song.stop()

        self.destroy()

def main():

    app = App()
    app.mainloop()

if __name__ == "__main__":
    main()