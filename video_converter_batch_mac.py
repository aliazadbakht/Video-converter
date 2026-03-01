import os
import sys
import subprocess
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from tkinter import StringVar, IntVar
from pathlib import Path
import threading
import shutil


class BatchVideoConverter:
    def __init__(self, root):
        self.root = root
        self.root.title("nuLabs Video Converter")

        # Make window size adaptive to screen
        screen_width = root.winfo_screenwidth()
        screen_height = root.winfo_screenheight()

        width = min(int(screen_width * 0.85), 900)
        height = min(int(screen_height * 0.85), 700)

        self.root.geometry(f"{width}x{height}")
        self.root.minsize(700, 550)

        # Center window
        x = (screen_width - width) // 2
        y = (screen_height - height) // 2
        self.root.geometry(f"{width}x{height}+{x}+{y}")

        # Check/Download FFMPEG
        self.ffmpeg_path = self.ensure_ffmpeg()
        self.verify_ffmpeg_works()

        # Variables
        self.file_list = []  # list of file paths
        self.output_format = StringVar(value="mp4")
        self.codec = StringVar(value="h264_videotoolbox" if sys.platform == "darwin" else "libx264")
        self.quality = IntVar(value=23)
        self.resize = StringVar(value="original")
        self.fps = StringVar(value="original")
        self.audio = StringVar(value="aac")
        self.output_dir = StringVar(value="")  # empty = same as source
        self.is_converting = False
        self.cancel_requested = False

        self.create_widgets()

    def ensure_ffmpeg(self):
        """Check for ffmpeg or offer to download"""
        ffmpeg_path = shutil.which("ffmpeg")
        if ffmpeg_path:
            return ffmpeg_path

        local_ffmpeg = "ffmpeg.exe" if sys.platform == "win32" else "ffmpeg"
        if os.path.exists(local_ffmpeg):
            return os.path.abspath(local_ffmpeg)

        if getattr(sys, 'frozen', False):
            bundle_dir = sys._MEIPASS
            ffmpeg_in_bundle = os.path.join(bundle_dir, "ffmpeg")
            if os.path.exists(ffmpeg_in_bundle):
                return ffmpeg_in_bundle

        result = messagebox.askyesno(
            "FFMPEG Required",
            "FFMPEG is required but not found.\n\n"
            "Would you like to:\n"
            "1. Click YES to get download instructions\n"
            "2. Click NO to exit"
        )

        if result:
            if sys.platform == "darwin":
                msg = ("Install FFMPEG on macOS:\n\n"
                       "Option 1 - Using Homebrew (recommended):\n"
                       "1. Open Terminal\n"
                       "2. Run: brew install ffmpeg\n\n"
                       "Option 2 - Using conda:\n"
                       "Run: conda install ffmpeg")
            elif sys.platform == "win32":
                msg = ("Please download FFMPEG:\n\n"
                       "1. Go to: https://ffmpeg.org/download.html\n"
                       "2. Download for your system\n"
                       "3. Extract ffmpeg.exe to this script's folder\n"
                       "4. Restart the program\n\n"
                       "For Windows: Download 'release essentials' build")
            else:
                msg = "Please install ffmpeg using your system package manager"
            messagebox.showinfo("Download FFMPEG", msg)
        sys.exit(0)

    def verify_ffmpeg_works(self):
        """Verify ffmpeg can run"""
        try:
            result = subprocess.run([self.ffmpeg_path, "-version"],
                                   capture_output=True, text=True, timeout=15)
            if result.returncode != 0:
                messagebox.showerror("FFmpeg Error",
                    f"FFmpeg found but not working.\n\nPath: {self.ffmpeg_path}\n\n"
                    f"Error: {result.stderr[:200]}")
                sys.exit(1)
        except Exception as e:
            messagebox.showerror("FFmpeg Error",
                f"Cannot execute FFmpeg.\n\nPath: {self.ffmpeg_path}\n\nError: {str(e)}")
            sys.exit(1)

    def create_widgets(self):
        """Create the batch converter interface"""
        # ── File list section (top) ──
        file_frame = tk.LabelFrame(self.root, text="Files to Convert", font=("Arial", 10, "bold"))
        file_frame.pack(fill="both", expand=True, padx=8, pady=(8, 4))

        # Buttons row
        btn_row = tk.Frame(file_frame)
        btn_row.pack(fill="x", padx=5, pady=5)

        tk.Button(btn_row, text="Add Files", command=self.add_files,
                  bg="#3498db", fg="white", width=10).pack(side="left", padx=3)
        tk.Button(btn_row, text="Add Folder", command=self.add_folder,
                  bg="#2980b9", fg="white", width=10).pack(side="left", padx=3)
        tk.Button(btn_row, text="Remove Selected", command=self.remove_selected,
                  bg="#e74c3c", fg="white", width=14).pack(side="left", padx=3)
        tk.Button(btn_row, text="Clear All", command=self.clear_all,
                  bg="#c0392b", fg="white", width=10).pack(side="left", padx=3)

        self.file_count_label = tk.Label(btn_row, text="0 files", font=("Arial", 9), fg="#555")
        self.file_count_label.pack(side="right", padx=10)

        # File listbox with scrollbar
        list_frame = tk.Frame(file_frame)
        list_frame.pack(fill="both", expand=True, padx=5, pady=(0, 5))

        scrollbar = tk.Scrollbar(list_frame)
        scrollbar.pack(side="right", fill="y")

        self.file_listbox = tk.Listbox(list_frame, selectmode=tk.EXTENDED,
                                        yscrollcommand=scrollbar.set, font=("Arial", 10))
        self.file_listbox.pack(fill="both", expand=True)
        scrollbar.config(command=self.file_listbox.yview)

        # ── Settings section (middle) ──
        notebook = ttk.Notebook(self.root)
        notebook.pack(fill="x", padx=8, pady=4)

        # Tab 1: Format & Codec
        format_tab = ttk.Frame(notebook)
        notebook.add(format_tab, text="Format & Codec")

        fmt_codec_row = tk.Frame(format_tab)
        fmt_codec_row.pack(fill="x", padx=5, pady=5)

        # Output formats (left)
        format_frame = tk.LabelFrame(fmt_codec_row, text="Output Format", font=("Arial", 9, "bold"))
        format_frame.pack(side="left", fill="both", expand=True, padx=(0, 5))

        formats = [
            ["mp4", "avi", "mkv", "mov"],
            ["wmv", "flv", "webm", "m4v"],
            ["mpg", "gif", "mp3", "wav"]
        ]

        for row_formats in formats:
            row_frame = tk.Frame(format_frame)
            row_frame.pack()
            for fmt in row_formats:
                tk.Radiobutton(row_frame, text=fmt.upper(), variable=self.output_format,
                               value=fmt, width=7).pack(side="left", padx=3, pady=1)

        # Codecs (right)
        codec_frame = tk.LabelFrame(fmt_codec_row, text="Video Codec", font=("Arial", 9, "bold"))
        codec_frame.pack(side="left", fill="both", expand=True, padx=(5, 0))

        if sys.platform == "darwin":
            codecs = [
                ("H.264 VideoToolbox (HW)", "h264_videotoolbox"),
                ("H.265 VideoToolbox (HW)", "hevc_videotoolbox"),
                ("H.264 OpenH264 (SW)", "libopenh264"),
                ("Copy (No re-encoding)", "copy"),
                ("MPEG-4", "mpeg4"),
            ]
        else:
            codecs = [
                ("H.264 (Best compat.)", "libx264"),
                ("H.265 (Better comp.)", "libx265"),
                ("Copy (No re-encoding)", "copy"),
                ("MPEG-4", "mpeg4"),
                ("VP9", "libvpx-vp9"),
            ]

        for name, value in codecs:
            tk.Radiobutton(codec_frame, text=name, variable=self.codec,
                           value=value).pack(anchor="w", padx=10, pady=1)

        # Tab 2: Quality & Advanced
        quality_tab = ttk.Frame(notebook)
        notebook.add(quality_tab, text="Quality & Advanced")

        qa_row = tk.Frame(quality_tab)
        qa_row.pack(fill="x", padx=5, pady=5)

        # Quality (left)
        quality_frame = tk.LabelFrame(qa_row, text="Video Quality", font=("Arial", 9, "bold"))
        quality_frame.pack(side="left", fill="both", expand=True, padx=(0, 5))

        preset_frame = tk.Frame(quality_frame)
        preset_frame.pack(pady=5)

        presets = [
            ("Low", 35, "#e74c3c"),
            ("Med", 28, "#f39c12"),
            ("High", 23, "#3498db"),
            ("V.High", 18, "#2ecc71"),
            ("Lossless", 0, "#9b59b6")
        ]

        for name, value, color in presets:
            tk.Button(preset_frame, text=name, command=lambda v=value: self.quality.set(v),
                      bg=color, fg="white", width=7).pack(side="left", padx=2)

        self.quality_scale = tk.Scale(quality_frame, from_=0, to=51, orient="horizontal",
                                      variable=self.quality, length=250, tickinterval=10)
        self.quality_scale.pack(pady=2)

        self.quality_label = tk.Label(quality_frame, text="Quality: High (23)", font=("Arial", 9))
        self.quality_label.pack()
        self.quality_scale.config(command=self.update_quality_label)

        # Advanced (right)
        adv_frame = tk.LabelFrame(qa_row, text="Advanced", font=("Arial", 9, "bold"))
        adv_frame.pack(side="left", fill="both", expand=True, padx=(5, 0))

        # Resolution
        tk.Label(adv_frame, text="Resolution:", font=("Arial", 9, "bold")).pack(anchor="w", padx=10, pady=(5, 0))
        res_row = tk.Frame(adv_frame)
        res_row.pack(anchor="w", padx=10)
        for res_label, res_val in [("Original", "original"), ("1080p", "1920x1080"),
                                    ("720p", "1280x720"), ("480p", "854x480")]:
            tk.Radiobutton(res_row, text=res_label, variable=self.resize,
                           value=res_val).pack(side="left", padx=3)

        # FPS
        tk.Label(adv_frame, text="Frame Rate:", font=("Arial", 9, "bold")).pack(anchor="w", padx=10, pady=(5, 0))
        fps_row = tk.Frame(adv_frame)
        fps_row.pack(anchor="w", padx=10)
        for fps in ["original", "24", "30", "60"]:
            label = fps if fps == "original" else f"{fps} fps"
            tk.Radiobutton(fps_row, text=label.capitalize(), variable=self.fps,
                           value=fps).pack(side="left", padx=3)

        # Audio
        tk.Label(adv_frame, text="Audio:", font=("Arial", 9, "bold")).pack(anchor="w", padx=10, pady=(5, 0))
        audio_row = tk.Frame(adv_frame)
        audio_row.pack(anchor="w", padx=10, pady=(0, 5))
        for name, value in [("AAC", "aac"), ("MP3", "mp3"), ("Copy", "copy"), ("None", "none")]:
            tk.Radiobutton(audio_row, text=name, variable=self.audio,
                           value=value).pack(side="left", padx=3)

        # Tab 3: Output
        output_tab = ttk.Frame(notebook)
        notebook.add(output_tab, text="Output")

        out_frame = tk.Frame(output_tab)
        out_frame.pack(fill="x", padx=10, pady=10)

        tk.Label(out_frame, text="Output Directory:", font=("Arial", 9, "bold")).pack(side="left", padx=5)
        tk.Entry(out_frame, textvariable=self.output_dir, width=50, state="readonly").pack(side="left", padx=5, fill="x", expand=True)
        tk.Button(out_frame, text="Browse", command=self.select_output_dir,
                  bg="#3498db", fg="white").pack(side="left", padx=5)
        tk.Button(out_frame, text="Reset (Same as Source)", command=lambda: self.output_dir.set(""),
                  bg="#95a5a6", fg="white").pack(side="left", padx=5)

        # ── Bottom controls ──
        bottom_frame = tk.Frame(self.root)
        bottom_frame.pack(fill="x", padx=8, pady=(4, 8))

        self.convert_btn = tk.Button(bottom_frame, text="CONVERT ALL",
                                     command=self.start_batch_conversion,
                                     bg="#27ae60", fg="white", font=("Arial", 11, "bold"),
                                     height=2, width=16)
        self.convert_btn.pack(side="left", padx=5)

        self.cancel_btn = tk.Button(bottom_frame, text="CANCEL",
                                    command=self.cancel_conversion,
                                    bg="#e74c3c", fg="white", font=("Arial", 11, "bold"),
                                    height=2, width=10, state="disabled")
        self.cancel_btn.pack(side="left", padx=5)

        progress_frame = tk.Frame(bottom_frame)
        progress_frame.pack(side="left", fill="x", expand=True, padx=10)

        self.progress = ttk.Progressbar(progress_frame, length=300, mode='determinate')
        self.progress.pack(fill="x")

        self.status_label = tk.Label(progress_frame, text="Ready - add files to begin",
                                     font=("Arial", 9), fg="#555")
        self.status_label.pack()

        ffmpeg_status = "FFMPEG OK" if self.ffmpeg_path else "No FFMPEG"
        tk.Label(bottom_frame, text=ffmpeg_status, font=("Arial", 8),
                 fg="green" if self.ffmpeg_path else "red").pack(side="right", padx=10)

    # ── File management ──

    def add_files(self):
        filenames = filedialog.askopenfilenames(
            title="Select Video Files",
            filetypes=[
                ("Common Video", "*.mp4 *.avi *.mkv *.mov *.wmv"),
                ("All Video", "*.mp4 *.avi *.mkv *.mov *.wmv *.flv *.webm *.m4v *.mpg *.mpeg *.ts *.m2ts"),
                ("All Files", "*.*")
            ]
        )
        for f in filenames:
            if f not in self.file_list:
                self.file_list.append(f)
                self.file_listbox.insert(tk.END, f"{Path(f).name}  ({Path(f).parent})")
        self._update_file_count()

    def add_folder(self):
        folder = filedialog.askdirectory(title="Select Folder with Videos")
        if not folder:
            return
        video_exts = {'.mp4', '.avi', '.mkv', '.mov', '.wmv', '.flv', '.webm',
                      '.m4v', '.mpg', '.mpeg', '.ts', '.m2ts'}
        added = 0
        for entry in sorted(Path(folder).iterdir()):
            if entry.is_file() and entry.suffix.lower() in video_exts:
                path_str = str(entry)
                if path_str not in self.file_list:
                    self.file_list.append(path_str)
                    self.file_listbox.insert(tk.END, f"{entry.name}  ({entry.parent})")
                    added += 1
        if added == 0:
            messagebox.showinfo("No Videos", "No video files found in the selected folder.")
        self._update_file_count()

    def remove_selected(self):
        selected = list(self.file_listbox.curselection())
        if not selected:
            return
        for idx in reversed(selected):
            self.file_listbox.delete(idx)
            del self.file_list[idx]
        self._update_file_count()

    def clear_all(self):
        self.file_list.clear()
        self.file_listbox.delete(0, tk.END)
        self._update_file_count()

    def _update_file_count(self):
        count = len(self.file_list)
        self.file_count_label.config(text=f"{count} file{'s' if count != 1 else ''}")

    def select_output_dir(self):
        folder = filedialog.askdirectory(title="Select Output Directory")
        if folder:
            self.output_dir.set(folder)

    def update_quality_label(self, val):
        crf = int(val)
        if crf == 0:
            quality = "Lossless"
        elif crf <= 18:
            quality = "Very High"
        elif crf <= 23:
            quality = "High"
        elif crf <= 28:
            quality = "Medium"
        elif crf <= 35:
            quality = "Low"
        else:
            quality = "Very Low"
        self.quality_label.config(text=f"Quality: {quality} ({crf})")

    # ── Conversion ──

    def start_batch_conversion(self):
        if not self.file_list:
            messagebox.showwarning("No Files", "Please add video files first!")
            return

        self.is_converting = True
        self.cancel_requested = False
        self.convert_btn.config(state="disabled", text="Converting...")
        self.cancel_btn.config(state="normal")
        self.progress['value'] = 0
        self.progress['maximum'] = len(self.file_list)

        thread = threading.Thread(target=self.convert_batch)
        thread.daemon = True
        thread.start()

    def cancel_conversion(self):
        self.cancel_requested = True
        self.cancel_btn.config(state="disabled", text="Cancelling...")

    def convert_batch(self):
        total = len(self.file_list)
        succeeded = 0
        failed = 0
        errors = []

        for i, input_path in enumerate(self.file_list):
            if self.cancel_requested:
                break

            filename = Path(input_path).name
            self.root.after(0, lambda idx=i, name=filename:
                           self._update_batch_status(idx, total, name))

            # Highlight current file in listbox
            self.root.after(0, lambda idx=i: self._highlight_current(idx))

            try:
                output_path = self._convert_single(input_path)
                succeeded += 1
                self.root.after(0, lambda idx=i: self._mark_file(idx, "done"))
            except Exception as e:
                failed += 1
                errors.append((filename, str(e)))
                self.root.after(0, lambda idx=i: self._mark_file(idx, "fail"))

            self.root.after(0, lambda v=i + 1: self.progress.configure(value=v))

        self.root.after(0, lambda: self._batch_complete(total, succeeded, failed, errors))

    def _convert_single(self, input_path):
        """Convert a single video file. Returns output path on success."""
        if not os.path.exists(input_path):
            raise Exception(f"File not found: {input_path}")

        output_ext = self.output_format.get()
        input_path_obj = Path(input_path)
        output_filename = f"{input_path_obj.stem}_converted.{output_ext}"

        if self.output_dir.get():
            output_path = str(Path(self.output_dir.get()) / output_filename)
        else:
            output_path = str(input_path_obj.parent / output_filename)

        cmd = [self.ffmpeg_path, "-i", input_path, "-map", "0:v?", "-map", "0:a?"]

        if output_ext == "gif":
            cmd.extend(["-vf", "fps=10,scale=480:-1"])
            cmd.extend(["-y", output_path])
        elif output_ext in ["mp3", "wav"]:
            cmd.extend(["-vn"])
            if output_ext == "mp3":
                cmd.extend(["-acodec", "libmp3lame", "-ab", "192k"])
            cmd.extend(["-y", output_path])
        else:
            codec = self.codec.get()

            if codec != "copy":
                cmd.extend(["-c:v", codec])
                if codec in ["libx264", "libx265"]:
                    cmd.extend(["-crf", str(self.quality.get())])
                elif codec in ["h264_videotoolbox", "hevc_videotoolbox"]:
                    crf = self.quality.get()
                    vt_quality = max(1, int(100 - (crf / 51 * 100)))
                    cmd.extend(["-q:v", str(vt_quality)])
            else:
                cmd.extend(["-c:v", "copy"])

            if self.resize.get() != "original":
                cmd.extend(["-s", self.resize.get()])

            if self.fps.get() != "original":
                cmd.extend(["-r", self.fps.get()])

            if self.audio.get() == "none":
                cmd.extend(["-an"])
            elif self.audio.get() != "copy":
                cmd.extend(["-c:a", self.audio.get()])
            else:
                cmd.extend(["-c:a", "copy"])

            cmd.extend(["-y", output_path])

        process = subprocess.run(cmd, capture_output=True, text=True, env=os.environ.copy())

        if process.returncode != 0:
            error_output = process.stderr or process.stdout or "Unknown error"
            lines = error_output.splitlines()
            error_lines = [l for l in lines if not l.startswith(("ffmpeg version", "built with", "configuration:", "  lib", "  "))]
            clean_error = "\n".join(error_lines).strip()
            if not clean_error:
                clean_error = error_output[-500:]
            raise Exception(clean_error[:400])

        return output_path

    # ── UI helpers (called via root.after) ──

    def _update_batch_status(self, current_idx, total, filename):
        self.status_label.config(text=f"Converting {current_idx + 1}/{total}: {filename}")

    def _highlight_current(self, idx):
        self.file_listbox.selection_clear(0, tk.END)
        self.file_listbox.selection_set(idx)
        self.file_listbox.see(idx)

    def _mark_file(self, idx, status):
        """Update the listbox entry with a status prefix"""
        current_text = self.file_listbox.get(idx)
        # Remove any existing prefix
        for prefix in ["[DONE] ", "[FAIL] ", "[...] "]:
            if current_text.startswith(prefix):
                current_text = current_text[len(prefix):]
                break
        if status == "done":
            self.file_listbox.delete(idx)
            self.file_listbox.insert(idx, f"[DONE] {current_text}")
            self.file_listbox.itemconfig(idx, fg="green")
        elif status == "fail":
            self.file_listbox.delete(idx)
            self.file_listbox.insert(idx, f"[FAIL] {current_text}")
            self.file_listbox.itemconfig(idx, fg="red")

    def _batch_complete(self, total, succeeded, failed, errors):
        self.is_converting = False
        self.convert_btn.config(state="normal", text="CONVERT ALL")
        self.cancel_btn.config(state="disabled", text="CANCEL")

        if self.cancel_requested:
            self.status_label.config(text=f"Cancelled. {succeeded} converted, {total - succeeded - failed} skipped.")
            return

        if failed == 0:
            self.status_label.config(text=f"All {succeeded} files converted successfully!")
            messagebox.showinfo("Batch Complete",
                                f"All {succeeded} files converted successfully!")
        else:
            self.status_label.config(text=f"Done: {succeeded} succeeded, {failed} failed")
            error_details = "\n".join(f"- {name}: {err[:100]}" for name, err in errors[:10])
            if len(errors) > 10:
                error_details += f"\n... and {len(errors) - 10} more"
            messagebox.showwarning("Batch Complete",
                                   f"Converted: {succeeded}/{total}\n"
                                   f"Failed: {failed}\n\n"
                                   f"Errors:\n{error_details}")


def main():
    root = tk.Tk()
    app = BatchVideoConverter(root)

    try:
        root.iconbitmap('video.ico')
    except:
        pass

    root.mainloop()


if __name__ == "__main__":
    main()
