import tkinter as tk
import tkinter.font as tkfont
import audio as aud
import time
from audio import Song

FONT_FAMILY = "Yu Gothic UI"

class App(tk.Tk):
    
    def __init__(self):
        super().__init__()

        
        for name in ("TkDefaultFont", "TkTextFont", "TkMenuFont", "TkHeadingFont", "TkCaptionFont"):
            tkfont.nametofont(name).configure(family=FONT_FAMILY, size=10)

        self.title("Audio-Visualizer Generator")
        self.configure(background="#4C4C4C")
        self.minsize(500, 350)
        self._center()
        
        self._tick_id = None
        self._play_start = None
        self.AUDIO_LATENCY = 0.0
        self._pos = 0.0
        self.loaded_song = None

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
        print(self.loaded_song)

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

    def _update_time(self, t):
        def fmt(x):
            tenths = int(x * 10)
            return f"{tenths // 600}:{(tenths % 600)/ 10:04.1f}"

        total = self.loaded_song.duration_s
        self.time_label.config(text=f"{fmt(t)}\n{fmt(total)}")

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

    def on_reset(self):
        self._cancel_tick()
        self.loaded_song.stop()
        self._pos = 0.0
        self.loaded_song.set_playhead(0)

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