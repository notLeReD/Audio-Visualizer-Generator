import tkinter as tk
import audio as aud
import time
from audio import Song

class App(tk.Tk):
    
    def __init__(self):
        super().__init__()
        self.title("Audio-Visualizer Generator")
        self.configure(background="#F4F4F4")
        self.minsize(350, 350)
        self.maxsize(850, 850)
        self.geometry("500x500+100+100")
        
        self._tick_id = None
        self._play_start = None
        self.AUDIO_LATENCY = 0.0
        self._pos = 0.0
        self.loaded_song = None

        self.protocol("WM_DELETE_WINDOW", self.on_close)

        self.widgets()

    def widgets(self):

        self._button_widgets()
        self.waveform_widget = None
        self.load_button.pack(pady=8, padx=4)

    def _button_widgets(self):

        # first row
        self.load_button = tk.Button(
                    self, 
                    text="Load Audio", 
                    command=self.on_load
                )

        # second row of buttons
        self.button_r2 = tk.Frame(self)
        
        self.play_button = tk.Button(
            self.button_r2, 
            text="Play Audio", 
            command=self.on_play
        )

        self.stop_button = tk.Button(
            self.button_r2,
            text="Stop Audio", 
            command=self.on_stop
        )

        self.reset_button = tk.Button(
            self.button_r2,
            text="Reset Audio",
            command=self.on_reset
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

        self.button_r2.pack(pady=4)
        self.play_button.pack(side ="left", padx=4)
        self.stop_button.pack(side ="left", padx=4)

        self._load_waveform()

    def _load_waveform(self):
        #check if alr loaded, delete if so
        if self.waveform_widget is not None:
            self.waveform_widget.destroy()
            self.waveform_widget = None

        waveform = self.loaded_song.draw_matplot(master=self)
        self.waveform_widget = waveform.get_tk_widget()
        self.waveform_widget.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

    def on_play(self):
        self._cancel_tick()
        self.loaded_song.ffplay_play(start=self._pos)
        self._play_start = time.perf_counter() - self._pos
        self._tick()
        
    def on_stop(self):
        self._cancel_tick()
        self.loaded_song.stop()

    def on_reset(self):
        self._cancel_tick()
        self.loaded_song.stop()
        self._pos = 0.0
        self.loaded_song.set_playhead(0)

    def _tick(self):
        elap = time.perf_counter() - self._play_start - self.AUDIO_LATENCY
        if elap >= self.loaded_song.duration:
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