import os
import sys
import subprocess
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from tkinter import StringVar, IntVar
from pathlib import Path
import threading
import urllib.request
import zipfile
import shutil

class CompactVideoConverter:
    def __init__(self, root):
        self.root = root
        self.root.title("Video Converter - Compact")
        
        # Make window size adaptive to screen
        screen_width = root.winfo_screenwidth()
        screen_height = root.winfo_screenheight()
        
        # Use 80% of screen size, max 800x600
        width = min(int(screen_width * 0.8), 800)
        height = min(int(screen_height * 0.8), 600)
        
        self.root.geometry(f"{width}x{height}")
        self.root.minsize(600, 500)
        
        # Center window
        x = (screen_width - width) // 2
        y = (screen_height - height) // 2
        self.root.geometry(f"{width}x{height}+{x}+{y}")
        
        # Check/Download FFMPEG
        self.ffmpeg_path = self.ensure_ffmpeg()
        self.verify_ffmpeg_works()
        
        # Variables
        self.input_file = StringVar()
        self.output_format = StringVar(value="mp4")
        self.codec = StringVar(value="h264_videotoolbox" if sys.platform == "darwin" else "libx264")
        self.quality = IntVar(value=23)
        self.resize = StringVar(value="original")
        self.fps = StringVar(value="original")
        self.audio = StringVar(value="aac")
        
        self.create_widgets()
    
    def ensure_ffmpeg(self):
        """Check for ffmpeg or offer to download"""
        # Try system ffmpeg first (more reliable than bundled)
        ffmpeg_path = shutil.which("ffmpeg")
        if ffmpeg_path:
            return ffmpeg_path
        
        # Check local directory
        local_ffmpeg = "ffmpeg.exe" if sys.platform == "win32" else "ffmpeg"
        if os.path.exists(local_ffmpeg):
            return os.path.abspath(local_ffmpeg)
        
        # Check if running as bundled app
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
        """Create compact tabbed interface"""
        # Top frame for input file
        top_frame = tk.Frame(self.root, relief=tk.RAISED, borderwidth=1)
        top_frame.pack(fill="x", padx=5, pady=5)
        
        tk.Label(top_frame, text="📁 Input:", font=("Arial", 10, "bold")).pack(side="left", padx=5)
        tk.Entry(top_frame, textvariable=self.input_file, width=50, state="readonly").pack(side="left", padx=5, fill="x", expand=True)
        tk.Button(top_frame, text="Browse", command=self.select_file,
                 bg="#3498db", fg="white").pack(side="left", padx=5)
        
        # Create notebook for tabbed interface
        notebook = ttk.Notebook(self.root)
        notebook.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Tab 1: Format & Codec
        format_tab = ttk.Frame(notebook)
        notebook.add(format_tab, text="📹 Format & Codec")
        
        # Output formats
        format_frame = tk.LabelFrame(format_tab, text="Output Format", font=("Arial", 9, "bold"))
        format_frame.pack(fill="x", padx=10, pady=10)
        
        formats = [
            ["mp4", "avi", "mkv", "mov"],
            ["wmv", "flv", "webm", "m4v"],
            ["mpg", "gif", "mp3", "wav"]
        ]
        
        for row_idx, row_formats in enumerate(formats):
            row_frame = tk.Frame(format_frame)
            row_frame.pack()
            for fmt in row_formats:
                tk.Radiobutton(row_frame, text=fmt.upper(), variable=self.output_format,
                              value=fmt, width=8).pack(side="left", padx=5, pady=2)
        
        # Codecs
        codec_frame = tk.LabelFrame(format_tab, text="Video Codec", font=("Arial", 9, "bold"))
        codec_frame.pack(fill="x", padx=10, pady=10)
        
        if sys.platform == "darwin":
            codecs = [
                ("H.264 VideoToolbox (HW accelerated)", "h264_videotoolbox"),
                ("H.265 VideoToolbox (HW accelerated)", "hevc_videotoolbox"),
                ("H.264 OpenH264 (Software)", "libopenh264"),
                ("Copy (No re-encoding)", "copy"),
                ("MPEG-4", "mpeg4"),
            ]
        else:
            codecs = [
                ("H.264 (Best compatibility)", "libx264"),
                ("H.265 (Better compression)", "libx265"),
                ("Copy (No re-encoding)", "copy"),
                ("MPEG-4", "mpeg4"),
                ("VP9", "libvpx-vp9"),
            ]
        
        for name, value in codecs:
            tk.Radiobutton(codec_frame, text=name, variable=self.codec,
                          value=value).pack(anchor="w", padx=20, pady=2)
        
        # Tab 2: Quality
        quality_tab = ttk.Frame(notebook)
        notebook.add(quality_tab, text="🎨 Quality")
        
        # Quality slider
        quality_frame = tk.LabelFrame(quality_tab, text="Video Quality", font=("Arial", 9, "bold"))
        quality_frame.pack(fill="x", padx=10, pady=10)
        
        # Preset buttons
        preset_frame = tk.Frame(quality_frame)
        preset_frame.pack(pady=10)
        
        presets = [
            ("Low", 35, "#e74c3c"),
            ("Medium", 28, "#f39c12"),
            ("High", 23, "#3498db"),
            ("Very High", 18, "#2ecc71"),
            ("Lossless", 0, "#9b59b6")
        ]
        
        for name, value, color in presets:
            tk.Button(preset_frame, text=name, command=lambda v=value: self.quality.set(v),
                     bg=color, fg="white", width=10).pack(side="left", padx=5)
        
        # CRF Slider
        tk.Label(quality_frame, text="CRF Value (0=best, 51=worst):").pack()
        self.quality_scale = tk.Scale(quality_frame, from_=0, to=51, orient="horizontal",
                                     variable=self.quality, length=400, tickinterval=10)
        self.quality_scale.pack(pady=10)
        
        self.quality_label = tk.Label(quality_frame, text="Quality: High (23)", font=("Arial", 10))
        self.quality_label.pack()
        self.quality_scale.config(command=self.update_quality_label)
        
        # Tab 3: Advanced
        advanced_tab = ttk.Frame(notebook)
        notebook.add(advanced_tab, text="⚙️ Advanced")
        
        # Resolution
        res_frame = tk.LabelFrame(advanced_tab, text="Resolution", font=("Arial", 9, "bold"))
        res_frame.pack(fill="x", padx=10, pady=10)
        
        resolutions = ["original", "1920x1080 (1080p)", "1280x720 (720p)", 
                      "854x480 (480p)", "640x360 (360p)"]
        
        for res in resolutions:
            value = res.split()[0] if " " in res else res
            tk.Radiobutton(res_frame, text=res, variable=self.resize,
                          value=value).pack(anchor="w", padx=20, pady=2)
        
        # Frame rate
        fps_frame = tk.LabelFrame(advanced_tab, text="Frame Rate", font=("Arial", 9, "bold"))
        fps_frame.pack(fill="x", padx=10, pady=10)
        
        fps_options = ["original", "15", "24", "25", "30", "60"]
        fps_row = tk.Frame(fps_frame)
        fps_row.pack()
        
        for fps in fps_options:
            tk.Radiobutton(fps_row, text=f"{fps} fps" if fps != "original" else "Original",
                          variable=self.fps, value=fps, width=10).pack(side="left", padx=5, pady=5)
        
        # Audio
        audio_frame = tk.LabelFrame(advanced_tab, text="Audio", font=("Arial", 9, "bold"))
        audio_frame.pack(fill="x", padx=10, pady=10)
        
        audio_options = [
            ("AAC (Best)", "aac"),
            ("MP3", "mp3"),
            ("Copy original", "copy"),
            ("No audio", "none")
        ]
        
        for name, value in audio_options:
            tk.Radiobutton(audio_frame, text=name, variable=self.audio,
                          value=value).pack(anchor="w", padx=20, pady=2)
        
        # Bottom frame for controls
        bottom_frame = tk.Frame(self.root)
        bottom_frame.pack(fill="x", padx=5, pady=5)
        
        # Convert button
        self.convert_btn = tk.Button(bottom_frame, text="🚀 CONVERT VIDEO",
                                    command=self.start_conversion,
                                    bg="#27ae60", fg="white", font=("Arial", 11, "bold"),
                                    height=2, width=20)
        self.convert_btn.pack(side="left", padx=10)
        
        # Progress and status
        progress_frame = tk.Frame(bottom_frame)
        progress_frame.pack(side="left", fill="x", expand=True, padx=10)
        
        self.progress = ttk.Progressbar(progress_frame, length=300, mode='indeterminate')
        self.progress.pack(fill="x")
        
        self.status_label = tk.Label(progress_frame, text="Ready to convert", 
                                    font=("Arial", 9), fg="#555")
        self.status_label.pack()
        
        # FFMPEG status
        ffmpeg_status = "✅ FFMPEG OK" if self.ffmpeg_path else "❌ No FFMPEG"
        tk.Label(bottom_frame, text=ffmpeg_status, font=("Arial", 8),
                fg="green" if self.ffmpeg_path else "red").pack(side="right", padx=10)
    
    def update_quality_label(self, val):
        """Update quality label based on CRF value"""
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
    
    def select_file(self):
        """Select input video file"""
        filename = filedialog.askopenfilename(
            title="Select Video File",
            filetypes=[
                ("Common Video", "*.mp4 *.avi *.mkv *.mov *.wmv"),
                ("All Video", "*.mp4 *.avi *.mkv *.mov *.wmv *.flv *.webm *.m4v *.mpg *.mpeg"),
                ("All Files", "*.*")
            ]
        )
        if filename:
            self.input_file.set(filename)
            self.status_label.config(text=f"Ready: {Path(filename).name}")
    
    def start_conversion(self):
        """Start conversion in thread"""
        if not self.input_file.get():
            messagebox.showwarning("No Input", "Please select a video file first!")
            return
        
        self.convert_btn.config(state="disabled", text="Converting...")
        self.progress.start(10)
        self.status_label.config(text="Converting...")
        
        thread = threading.Thread(target=self.convert_video)
        thread.daemon = True
        thread.start()
    
    def convert_video(self):
        """Convert video using ffmpeg"""
        try:
            input_path = self.input_file.get()
            output_ext = self.output_format.get()
            
            # Validate input file exists
            if not os.path.exists(input_path):
                raise Exception(f"Input file not found: {input_path}")
            
            # Create output filename
            input_path_obj = Path(input_path)
            output_filename = f"{input_path_obj.stem}_converted.{output_ext}"
            output_path = str(input_path_obj.parent / output_filename)
            
            # Build ffmpeg command as list (subprocess handles quoting properly)
            cmd = [self.ffmpeg_path, "-i", input_path, "-map", "0:v?", "-map", "0:a?"]
            
            # Handle special formats
            if output_ext == "gif":
                # GIF conversion
                cmd.extend(["-vf", "fps=10,scale=480:-1"])
                cmd.extend(["-y", output_path])
            elif output_ext in ["mp3", "wav"]:
                # Audio only
                cmd.extend(["-vn"])  # No video
                if output_ext == "mp3":
                    cmd.extend(["-acodec", "libmp3lame", "-ab", "192k"])
                cmd.extend(["-y", output_path])
            else:
                # Video conversion
                codec = self.codec.get()
                
                # Video codec
                if codec != "copy":
                    cmd.extend(["-c:v", codec])
                    if codec in ["libx264", "libx265"]:
                        cmd.extend(["-crf", str(self.quality.get())])
                    elif codec in ["h264_videotoolbox", "hevc_videotoolbox"]:
                        # VideoToolbox uses -q:v (1-100, higher=better)
                        # Convert CRF (0-51, lower=better) to VT quality
                        crf = self.quality.get()
                        vt_quality = max(1, int(100 - (crf / 51 * 100)))
                        cmd.extend(["-q:v", str(vt_quality)])
                else:
                    cmd.extend(["-c:v", "copy"])
                
                # Resolution
                if self.resize.get() != "original":
                    cmd.extend(["-s", self.resize.get()])
                
                # FPS
                if self.fps.get() != "original":
                    cmd.extend(["-r", self.fps.get()])
                
                # Audio
                if self.audio.get() == "none":
                    cmd.extend(["-an"])  # No audio
                elif self.audio.get() != "copy":
                    cmd.extend(["-c:a", self.audio.get()])
                else:
                    cmd.extend(["-c:a", "copy"])
                
                cmd.extend(["-y", output_path])
            
            # Debug: print command to console
            print(f"DEBUG: Running command: {cmd}")
            print(f"DEBUG: FFmpeg path: {self.ffmpeg_path}")
            print(f"DEBUG: Input file exists: {os.path.exists(input_path)}")
            print(f"DEBUG: Input path: {input_path}")
            print(f"DEBUG: Output path: {output_path}")
            
            # Run ffmpeg directly without shell (subprocess handles spaces properly)
            # Use os.environ to ensure conda env is available
            process = subprocess.run(cmd, capture_output=True, text=True, env=os.environ.copy())
            
            if process.returncode == 0:
                self.root.after(0, lambda: self.conversion_complete(output_path))
            else:
                error_output = process.stderr if process.stderr else process.stdout
                print(f"DEBUG: FFmpeg stderr: {error_output}")
                # Strip the ffmpeg banner to show the actual error
                lines = error_output.splitlines()
                error_lines = [l for l in lines if not l.startswith(("ffmpeg version", "built with", "configuration:", "  lib", "  "))]
                clean_error = "\n".join(error_lines).strip()
                if not clean_error:
                    clean_error = error_output[-500:]
                raise Exception(f"FFMPEG Error:\n{clean_error[:800]}")
                
        except Exception as e:
            error_msg = str(e)
            self.root.after(0, lambda msg=error_msg: self.conversion_error(msg))
        finally:
            self.root.after(0, self.reset_ui)
    
    def test_ffmpeg(self):
        """Test if ffmpeg is working"""
        try:
            process = subprocess.run([self.ffmpeg_path, "-version"], capture_output=True, text=True, timeout=5)
            return process.returncode == 0
        except:
            return False
    
    def reset_ui(self):
        """Reset UI after conversion"""
        self.progress.stop()
        self.convert_btn.config(state="normal", text="🚀 CONVERT VIDEO")
    
    def conversion_complete(self, output_path):
        """Show success message"""
        self.status_label.config(text="✅ Conversion successful!")
        
        result = messagebox.askyesno(
            "Success!",
            f"Video converted successfully!\n\n"
            f"Saved as: {Path(output_path).name}\n\n"
            "Convert another video?"
        )
        
        if result:
            self.input_file.set("")
            self.status_label.config(text="Ready to convert")
        else:
            self.root.quit()
    
    def conversion_error(self, error):
        """Show error message"""
        self.status_label.config(text="❌ Conversion failed")
        messagebox.showerror("Error", f"Conversion failed:\n\n{error}")

def main():
    root = tk.Tk()
    app = CompactVideoConverter(root)
    
    # Set icon if available
    try:
        root.iconbitmap('video.ico')
    except:
        pass
    
    root.mainloop()

if __name__ == "__main__":
    main()