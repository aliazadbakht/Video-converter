import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import subprocess
import os
import threading
import shutil
import sys

class VideoConverterApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Video Magic Converter")
        self.root.geometry("600x500")
        self.root.configure(bg="#f0f0f0")

        # Style customization
        style = ttk.Style()
        style.theme_use('clam')
        style.configure("TLabel", background="#f0f0f0", font=("Helvetica", 12))
        style.configure("TButton", font=("Helvetica", 12), padding=6)
        style.configure("Header.TLabel", font=("Helvetica", 18, "bold"), foreground="#333")

        # Variables
        self.input_file = tk.StringVar()
        self.output_format = tk.StringVar(value="mp4")
        self.volume_scale = tk.DoubleVar(value=1.0)
        self.quality_var = tk.StringVar(value="Normal") # Low, Normal, High
        self.status_var = tk.StringVar(value="Ready")

        # UI Layout
        self.create_widgets()

        # Check for FFmpeg on startup
        self.check_ffmpeg()

        # Initial Popup as requested
        self.show_welcome_message()

    def show_welcome_message(self):
        messagebox.showinfo("Welcome", "Welcome to Video Magic Converter!\nPlease select a video file to begin.")

    def check_ffmpeg(self):
        if shutil.which("ffmpeg") is None:
            messagebox.showerror("Error", "FFmpeg is not installed or not found in PATH.\nPlease install FFmpeg to use this tool.\n\nMac (Homebrew): brew install ffmpeg\nMac (Conda): conda install ffmpeg\nWindows: winget install ffmpeg")
            self.status_var.set("Error: FFmpeg missing")
            self.convert_btn.configure(state="disabled")
        else:
            # Check for available encoders
            self.encoder_config = self.detect_encoder_config()
            print(f"Using encoder config: {self.encoder_config}")

    def detect_encoder_config(self):
        # Default fallback
        config = {'encoder': 'libx264', 'has_crf': True, 'has_preset': True}
        
        try:
            # Run ffmpeg -encoders
            result = subprocess.run(['ffmpeg', '-encoders'], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            output = result.stdout
            
            if 'libx264' in output:
                return config
            elif 'h264_videotoolbox' in output:
                return {'encoder': 'h264_videotoolbox', 'has_crf': False, 'has_preset': False, 'param': 'q:v'}
            elif 'libopenh264' in output:
                # OpenH264 usually uses bitrate (-b:v) rather than CRF/quality in simple ffmpeg builds
                return {'encoder': 'libopenh264', 'has_crf': False, 'has_preset': False, 'param': 'b:v'}
        except Exception:
            pass
            
        return config

    def create_widgets(self):
        # Header
        header = ttk.Label(self.root, text="Video Converter & Editor", style="Header.TLabel")
        header.pack(pady=20)

        # File Selection Frame
        file_frame = ttk.Frame(self.root)
        file_frame.pack(fill="x", padx=20, pady=10)
        
        ttk.Label(file_frame, text="Selected File:").pack(anchor="w")
        
        entry_frame = ttk.Frame(file_frame)
        entry_frame.pack(fill="x", pady=5)
        
        self.file_entry = ttk.Entry(entry_frame, textvariable=self.input_file, state="readonly")
        self.file_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        
        select_btn = ttk.Button(entry_frame, text="Browse...", command=self.select_file)
        select_btn.pack(side="right")

        # Options Frame
        options_frame = ttk.LabelFrame(self.root, text="Conversion Options", padding=15)
        options_frame.pack(fill="x", padx=20, pady=10)

        # Grid layout for options
        # Format
        ttk.Label(options_frame, text="Output Format:").grid(row=0, column=0, sticky="w", pady=5)
        format_cb = ttk.Combobox(options_frame, textvariable=self.output_format, state="readonly")
        format_cb['values'] = ('mp4', 'avi', 'mkv', 'mov', 'mp3', 'wav', 'gif')
        format_cb.grid(row=0, column=1, sticky="ew", padx=10, pady=5)

        # Quality
        ttk.Label(options_frame, text="Quality:").grid(row=1, column=0, sticky="w", pady=5)
        quality_cb = ttk.Combobox(options_frame, textvariable=self.quality_var, state="readonly")
        quality_cb['values'] = ('Lowest', 'Low', 'Normal', 'High', 'Best')
        quality_cb.grid(row=1, column=1, sticky="ew", padx=10, pady=5)
        
        # Volume
        ttk.Label(options_frame, text="Volume:").grid(row=2, column=0, sticky="w", pady=5)
        vol_frame = ttk.Frame(options_frame)
        vol_frame.grid(row=2, column=1, sticky="ew", padx=10, pady=5)
        
        self.vol_slider = ttk.Scale(vol_frame, from_=0.0, to=4.0, variable=self.volume_scale, orient="horizontal", command=self.update_vol_label)
        self.vol_slider.pack(side="left", fill="x", expand=True)
        
        self.vol_label = ttk.Label(vol_frame, text="100%")
        self.vol_label.pack(side="right", padx=(10, 0))

        # Convert Button
        self.convert_btn = ttk.Button(self.root, text="Start Conversion", command=self.start_conversion)
        self.convert_btn.pack(pady=20)

        # Status
        status_lbl = ttk.Label(self.root, textvariable=self.status_var, font=("Helvetica", 10, "italic"))
        status_lbl.pack(side="bottom", pady=10)

    def update_vol_label(self, val):
        percent = int(float(val) * 100)
        self.vol_label.config(text=f"{percent}%")

    def select_file(self):
        filename = filedialog.askopenfilename(title="Select Video File", filetypes=[("Video files", "*.mp4 *.avi *.mkv *.mov *.flv *.wmv"), ("All files", "*.*")])
        if filename:
            self.input_file.set(filename)

    def get_output_filename(self, input_path, ext):
        directory, filename = os.path.split(input_path)
        name, _ = os.path.splitext(filename)
        new_name = f"{name}_converted.{ext}"
        return os.path.join(directory, new_name)

    def start_conversion(self):
        input_path = self.input_file.get()
        if not input_path:
            messagebox.showwarning("Warning", "Please select a file first.")
            return

        if not os.path.exists(input_path):
            messagebox.showerror("Error", "File not found.")
            return

        # Disable button
        self.convert_btn.state(['disabled'])
        self.status_var.set("Converting... Please wait.")
        
        # Threading to not freeze UI
        thread = threading.Thread(target=self.run_ffmpeg)
        thread.start()

    def run_ffmpeg(self):
        input_path = self.input_file.get()
        fmt = self.output_format.get()
        output_path = self.get_output_filename(input_path, fmt)
        
        volume = self.volume_scale.get()
        quality_setting = self.quality_var.get()
        
        cmd = ['ffmpeg', '-y', '-i', input_path]

        # Audio vs Video
        is_audio = fmt in ['mp3', 'wav']
        
        audio_filters = []
        if volume != 1.0:
            audio_filters.append(f'volume={volume}')

        if not is_audio:
            # Video encoding settings
            encoder_conf = getattr(self, 'encoder_config', {'encoder': 'libx264', 'has_crf': True})
            encoder = encoder_conf['encoder']
            
            # Base video flags
            cmd.extend(['-c:v', encoder])
            
            if encoder == 'libx264':
                # Standard x264 CRF map
                crf_map = {'Lowest': 35, 'Low': 28, 'Normal': 23, 'High': 18, 'Best': 15}
                crf = crf_map.get(quality_setting, 23)
                cmd.extend(['-crf', str(crf), '-preset', 'medium'])
                
            elif encoder == 'h264_videotoolbox':
                # Apple Hardware Encoder
                # Uses -q:v (quality) 0-100, where higher is better quality.
                # Mapping user's "Lowest" -> "Best" preferences
                q_map = {'Lowest': 40, 'Low': 55, 'Normal': 70, 'High': 85, 'Best': 95}
                q = q_map.get(quality_setting, 70)
                cmd.extend(['-q:v', str(q)])
                # Cannot use preset with videotoolbox
                
            elif encoder == 'libopenh264':
                # Cisco OpenH264
                # Often uses bitrate controlling. Let's use a rough bitrate estimate or maxrate.
                # Simplified: 1M, 2M, 5M, 8M, 15M
                b_map = {'Lowest': '1M', 'Low': '2M', 'Normal': '5M', 'High': '8M', 'Best': '15M'}
                bitrate = b_map.get(quality_setting, '5M')
                cmd.extend(['-b:v', bitrate])

            if fmt == 'gif':
                # Basic gif fallback
                 pass

        if audio_filters:
            cmd.extend(['-filter:a', ",".join(audio_filters)])
        
        cmd.append(output_path)

        try:
            # Run command
            # Hide console window on Windows
            startupinfo = None
            if os.name == 'nt':
                startupinfo = subprocess.STARTUPINFO()
                startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW

            process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, startupinfo=startupinfo)
            stdout, stderr = process.communicate()

            if process.returncode == 0:
                self.root.after(0, lambda: self.conversion_complete(output_path))
            else:
                self.root.after(0, lambda: self.conversion_error(stderr))

        except Exception as e:
            self.root.after(0, lambda: self.conversion_error(str(e)))

    def conversion_complete(self, output_path):
        self.status_var.set("Conversion Complete!")
        self.convert_btn.state(['!disabled'])
        messagebox.showinfo("Success", f"File converted successfully:\n{output_path}")

    def conversion_error(self, error_msg):
        self.status_var.set("Error occurred.")
        self.convert_btn.state(['!disabled'])
        # Show last few lines of error
        display_err = "\n".join(error_msg.split('\n')[-5:]) if error_msg else "Unknown error."
        messagebox.showerror("Conversion Failed", f"An error occurred:\n{display_err}")

if __name__ == "__main__":
    root = tk.Tk()
    app = VideoConverterApp(root)
    root.mainloop()
