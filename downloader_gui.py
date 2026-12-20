"""Desktop downloader for macOS; uses locally installed FFmpeg and yt-dlp."""
import os
import queue
import shutil
import subprocess
import threading
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from urllib.parse import urlsplit
from uuid import uuid4

MODES = {
    "Видео MP4 (yt-dlp)": "video",
    "Аудио MP3 (yt-dlp)": "audio",
    "Прямая ссылка M3U8 / MP4 (FFmpeg)": "direct",
}
# Finder-launched applications may not inherit the shell's Homebrew PATH.
TOOL_PATH = os.pathsep.join([
    "/opt/homebrew/bin", "/usr/local/bin",
    os.environ.get("PATH", os.defpath),
])
ENV = dict(os.environ, PATH=TOOL_PATH)


def executable(name):
    result = shutil.which(name, path=TOOL_PATH)
    if not result:
        raise ValueError(f"Не найден {name}. Установи: brew install {name}")
    return result


def make_command(mode, url, folder):
    try:
        parts = urlsplit(url)
        valid = parts.scheme in ("https", "http") and bool(parts.hostname)
    except ValueError:
        valid = False
    if not valid or any(ch.isspace() for ch in url):
        raise ValueError("Вставь полную ссылку, начинающуюся с https:// или http://.")
    if not folder.is_dir():
        raise ValueError("Выбери существующую папку для сохранения.")
    if mode == "direct":
        name = f"video_{datetime.now():%Y%m%d_%H%M%S}_{uuid4().hex[:6]}.mp4"
        return [executable("ffmpeg"), "-nostdin", "-n", "-i", url,
                "-c", "copy", str(folder / name)]
    if mode not in ("video", "audio"):
        raise ValueError("Выбери формат.")
    ffmpeg = executable("ffmpeg")
    command = [executable("yt-dlp"), "--ignore-config", "--no-playlist",
               "--newline", "--no-overwrites", "--ffmpeg-location", ffmpeg,
               "-P", str(folder)]
    if mode == "video":
        command += ["-t", "mp4"]
    else:
        command += ["-x", "--audio-format", "mp3"]
    return command + ["--", url]


class Downloader:
    def __init__(self, root):
        self.root = root
        self.events = queue.Queue()
        self.running = False
        root.title("Media Downloader")
        root.geometry("680x530")
        root.minsize(540, 440)
        root.protocol("WM_DELETE_WINDOW", self.close)

        self.url = tk.StringVar()
        self.mode = tk.StringVar(value=next(iter(MODES)))
        self.folder = tk.StringVar(value=str(Path.home() / "Downloads"))
        self.status = tk.StringVar(value="Готово к скачиванию")

        frame = ttk.Frame(root, padding=24)
        frame.pack(fill="both", expand=True)
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(8, weight=1)

        ttk.Label(frame, text="Media Downloader",
                  font=("TkDefaultFont", 20, "bold")).grid(row=0, column=0, sticky="w")
        ttk.Label(frame, text="YouTube · Pinterest · прямые медиассылки").grid(
            row=1, column=0, sticky="w", pady=(3, 18))
        ttk.Label(frame, text="Ссылка на видео").grid(row=2, column=0, sticky="w")
        url_entry = ttk.Entry(frame, textvariable=self.url)
        url_entry.grid(row=3, column=0, sticky="ew", pady=(5, 14))
        url_entry.focus_set()

        def paste_url(event=None):
            try:
                self.url.set(root.clipboard_get().strip())
            except tk.TclError:
                pass
            return "break"

        url_entry.bind("<Command-v>", paste_url)
        url_entry.bind("<Control-v>", paste_url)

        ttk.Button(frame, text="Вставить",
                   command=paste_url).grid(
                       row=3, column=1, padx=(8, 0)
                   )


        ttk.Label(frame, text="Формат и способ скачивания").grid(row=4, column=0, sticky="w")
        ttk.Combobox(frame, textvariable=self.mode, values=list(MODES),
                     state="readonly").grid(row=5, column=0, sticky="ew", pady=(5, 14))

        folder_row = ttk.Frame(frame)
        folder_row.grid(row=6, column=0, sticky="ew", pady=(0, 12))
        folder_row.columnconfigure(0, weight=1)
        ttk.Label(folder_row, text="Папка сохранения").grid(row=0, column=0, sticky="w")
        ttk.Entry(folder_row, textvariable=self.folder, state="readonly").grid(
            row=1, column=0, sticky="ew", pady=(5, 0))
        ttk.Button(folder_row, text="Выбрать…", command=self.choose_folder).grid(
            row=1, column=1, padx=(8, 0), pady=(5, 0))

        self.button = ttk.Button(frame, text="Скачать", command=self.start)
        self.button.grid(row=7, column=0, sticky="ew", pady=(0, 12))

        log_frame = ttk.Frame(frame)
        log_frame.grid(row=8, column=0, sticky="nsew")
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        self.log = tk.Text(log_frame, height=6, wrap="word", state="disabled",
                           font=("TkFixedFont", 11))
        self.log.grid(row=0, column=0, sticky="nsew")
        scroll = ttk.Scrollbar(log_frame, orient="vertical", command=self.log.yview)
        scroll.grid(row=0, column=1, sticky="ns")
        self.log.configure(yscrollcommand=scroll.set)

        footer = ttk.Frame(frame)
        footer.grid(row=9, column=0, sticky="ew", pady=(12, 0))
        footer.columnconfigure(0, weight=1)
        ttk.Label(footer, textvariable=self.status, wraplength=420).grid(
            row=0, column=0, sticky="w")
        ttk.Button(footer, text="Открыть папку", command=self.open_folder).grid(
            row=0, column=1, sticky="e")
        self.root.after(100, self.poll)

    def choose_folder(self):
        value = filedialog.askdirectory(initialdir=self.folder.get())
        if value:
            self.folder.set(value)

    def open_folder(self):
        try:
            subprocess.Popen(["/usr/bin/open", self.folder.get()])
        except OSError as exc:
            messagebox.showerror("Не удалось открыть папку", str(exc))

    def append(self, text):
        self.log.configure(state="normal")
        self.log.insert("end", text)
        self.log.see("end")
        self.log.configure(state="disabled")

    def start(self):
        if self.running:
            return
        try:
            command = make_command(MODES[self.mode.get()], self.url.get().strip(),
                                   Path(self.folder.get()).expanduser())
        except (ValueError, KeyError) as exc:
            messagebox.showerror("Проверь данные", str(exc))
            return
        self.log.configure(state="normal")
        self.log.delete("1.0", "end")
        self.log.configure(state="disabled")
        self.running = True
        self.button.configure(state="disabled")
        self.status.set("Скачивание…")
        threading.Thread(target=self.worker, args=(command,), daemon=True).start()

    def worker(self, command):
        try:
            with subprocess.Popen(command, env=ENV, stdin=subprocess.DEVNULL,
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                  text=True, encoding="utf-8", errors="replace",
                                  bufsize=1) as process:
                for line in process.stdout:
                    self.events.put(("log", line))
                self.events.put(("done", process.wait()))
        except OSError as exc:
            self.events.put(("log", str(exc) + "\n"))
            self.events.put(("done", -1))

    def poll(self):
        try:
            for _ in range(100):
                kind, value = self.events.get_nowait()
                if kind == "log":
                    self.append(value)
                else:
                    self.running = False
                    self.button.configure(state="normal")
                    self.status.set("Готово! Проверь папку." if value == 0
                                    else "Ошибка. Проверь журнал скачивания.")
        except queue.Empty:
            pass
        self.root.after(100, self.poll)

    def close(self):
        if self.running:
            messagebox.showinfo("Идёт скачивание", "Дождись завершения скачивания.")
        else:
            self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    Downloader(root)
    root.mainloop()
