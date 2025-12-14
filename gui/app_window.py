import customtkinter as ctk
import tkinter as tk
from tkinter import filedialog, messagebox
from tkinterdnd2 import TkinterDnD, DND_FILES
from PIL import Image, ImageDraw
import threading
import os

from gui.canvas import ZoomableImageCanvas
from gui.batch_window import BatchProcessorWindow
from core.processor import ImageProcessor

# Configuration
ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")

class BackgroundRemoverApp(ctk.CTk, TkinterDnD.DnDWrapper):
    def __init__(self):
        super().__init__()
        
        # Initialize TkinterDnD
        self.TkdndVersion = TkinterDnD._require(self)

        # Core Logic
        self.processor = ImageProcessor()
        
        self.batch_window = None

        # Window setup
        self.title("ClearCut - AI Background Remover")
        self.geometry("1100x650")
        self.minsize(800, 600)

        # Data
        self.original_image = None
        self.processed_image = None
        self.file_path = None
        
        # UI State Variables
        self.alpha_matting = tk.BooleanVar(value=False)

        # Layout
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._init_sidebar()
        self._init_main_area()
        
        # Enable Drag and Drop
        self.drop_target_register(DND_FILES)
        self.dnd_bind('<<Drop>>', self.drop_image)

    def _init_sidebar(self):
        self.sidebar_frame = ctk.CTkFrame(self, width=200, corner_radius=0)
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew")
        self.sidebar_frame.grid_rowconfigure(8, weight=1)

        self.logo_label = ctk.CTkLabel(self.sidebar_frame, text="ClearCut", font=ctk.CTkFont(size=20, weight="bold"))
        self.logo_label.grid(row=0, column=0, padx=20, pady=(20, 10))

        self.btn_load = ctk.CTkButton(self.sidebar_frame, text="Open Image", command=self.select_image)
        self.btn_load.grid(row=1, column=0, padx=20, pady=10)

        self.btn_process = ctk.CTkButton(self.sidebar_frame, text="Remove Background", command=self.start_processing_thread, state="disabled", fg_color="transparent", border_width=2, text_color=("gray10", "#DCE4EE"))
        self.btn_process.grid(row=2, column=0, padx=20, pady=10)

        self.btn_save = ctk.CTkButton(self.sidebar_frame, text="Save Result", command=self.save_image, state="disabled", fg_color="green", hover_color="darkgreen")
        self.btn_save.grid(row=3, column=0, padx=20, pady=10)

        # Advanced Settings
        self.label_settings = ctk.CTkLabel(self.sidebar_frame, text="Advanced Settings", font=ctk.CTkFont(size=12, weight="bold"))
        self.label_settings.grid(row=4, column=0, padx=20, pady=(20, 5), sticky="w")

        self.combobox_model = ctk.CTkOptionMenu(self.sidebar_frame, values=["u2net", "u2netp", "u2net_human_seg", "isnet-general-use"], command=self.change_model)
        self.combobox_model.grid(row=5, column=0, padx=20, pady=5)
        self.combobox_model.set("u2net")

        self.switch_matting = ctk.CTkSwitch(self.sidebar_frame, text="Alpha Matting", variable=self.alpha_matting, command=self.toggle_matting_options)
        self.switch_matting.grid(row=6, column=0, padx=20, pady=10, sticky="w")

        self.frame_matting_opts = ctk.CTkFrame(self.sidebar_frame, fg_color="transparent")
        self.frame_matting_opts.grid(row=7, column=0, padx=20, pady=0, sticky="ew")
        self.frame_matting_opts.grid_remove() 

        # Matting Sliders
        self.label_fg_thresh = ctk.CTkLabel(self.frame_matting_opts, text="FG Threshold: 240", font=ctk.CTkFont(size=10))
        self.label_fg_thresh.pack(anchor="w")
        self.slider_fg_thresh = ctk.CTkSlider(self.frame_matting_opts, from_=0, to=255, number_of_steps=255, command=lambda v: self.label_fg_thresh.configure(text=f"FG Threshold: {int(v)}"))
        self.slider_fg_thresh.set(240)
        self.slider_fg_thresh.pack(fill="x", pady=(0, 10))

        self.label_bg_thresh = ctk.CTkLabel(self.frame_matting_opts, text="BG Threshold: 10", font=ctk.CTkFont(size=10))
        self.label_bg_thresh.pack(anchor="w")
        self.slider_bg_thresh = ctk.CTkSlider(self.frame_matting_opts, from_=0, to=255, number_of_steps=255, command=lambda v: self.label_bg_thresh.configure(text=f"BG Threshold: {int(v)}"))
        self.slider_bg_thresh.set(10)
        self.slider_bg_thresh.pack(fill="x", pady=(0, 10))

        self.label_erode = ctk.CTkLabel(self.frame_matting_opts, text="Erode Size: 10", font=ctk.CTkFont(size=10))
        self.label_erode.pack(anchor="w")
        self.slider_erode = ctk.CTkSlider(self.frame_matting_opts, from_=0, to=50, number_of_steps=50, command=lambda v: self.label_erode.configure(text=f"Erode Size: {int(v)}"))
        self.slider_erode.set(10)
        self.slider_erode.pack(fill="x", pady=(0, 10))
        
        self.btn_batch = ctk.CTkButton(self.sidebar_frame, text="Batch Processing", command=self.open_batch_window, fg_color="transparent", border_width=1, text_color=("gray10", "#DCE4EE"))
        self.btn_batch.grid(row=9, column=0, padx=20, pady=(10, 10), sticky="s")

        self.btn_reset = ctk.CTkButton(self.sidebar_frame, text="Clear / Reset", command=self.reset_app, fg_color="transparent", border_width=1, text_color=("gray10", "#DCE4EE"))
        self.btn_reset.grid(row=10, column=0, padx=20, pady=(0, 10), sticky="s")

        self.status_label = ctk.CTkLabel(self.sidebar_frame, text="Status: Idle", anchor="w", font=ctk.CTkFont(size=12))
        self.status_label.grid(row=11, column=0, padx=20, pady=(10, 20))

    def _init_main_area(self):
        self.main_frame = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        self.main_frame.grid(row=0, column=1, sticky="nsew", padx=20, pady=20)
        self.main_frame.grid_columnconfigure(0, weight=1)
        self.main_frame.grid_columnconfigure(1, weight=1)
        self.main_frame.grid_rowconfigure(0, weight=1)

        # Original Image Panel
        self.frame_original = ctk.CTkFrame(self.main_frame)
        self.frame_original.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        self.frame_original.grid_rowconfigure(1, weight=1)
        self.frame_original.grid_columnconfigure(0, weight=1)
        
        self.label_original_title = ctk.CTkLabel(self.frame_original, text="Original (Scroll to Zoom / Drag to Pan)", font=ctk.CTkFont(weight="bold"))
        self.label_original_title.grid(row=0, column=0, pady=5)
        
        self.canvas_original = ZoomableImageCanvas(self.frame_original, bg="#2b2b2b", highlightthickness=0)
        self.canvas_original.grid(row=1, column=0, sticky="nsew", padx=10, pady=10)

        # Processed Image Panel
        self.frame_processed = ctk.CTkFrame(self.main_frame)
        self.frame_processed.grid(row=0, column=1, sticky="nsew", padx=(10, 0))
        self.frame_processed.grid_rowconfigure(1, weight=1)
        self.frame_processed.grid_columnconfigure(0, weight=1)

        self.label_processed_title = ctk.CTkLabel(self.frame_processed, text="Processed (Scroll to Zoom / Drag to Pan)", font=ctk.CTkFont(weight="bold"))
        self.label_processed_title.grid(row=0, column=0, pady=5)

        self.canvas_processed = ZoomableImageCanvas(self.frame_processed, bg="#2b2b2b", highlightthickness=0)
        self.canvas_processed.grid(row=1, column=0, sticky="nsew", padx=10, pady=10)

        # Progress Bar
        self.progress_bar = ctk.CTkProgressBar(self.main_frame)
        self.progress_bar.configure(mode="indeterminnate")
        self.progress_bar.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(20, 0))
        self.progress_bar.grid_remove()

    # --- Logic Methods ---

    def drop_image(self, event):
        file_path = event.data
        if file_path:
            # Handle curly braces from TkinterDnD
            if file_path.startswith('{') and file_path.endswith('}'):
                file_path = file_path[1:-1]
            self.load_image_from_path(file_path)

    def select_image(self):
        file_path = filedialog.askopenfilename(
            title="Select Image",
            filetypes=[("Image Files", "*.jpg *.jpeg *.png *.bmp *.webp *.tiff")]
        )
        if file_path:
            self.load_image_from_path(file_path)

    def load_image_from_path(self, file_path):
        valid_exts = [".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tiff"]
        _, ext = os.path.splitext(file_path)
        if ext.lower() not in valid_exts:
            messagebox.showerror("Error", "Unsupported file format.")
            return

        self.file_path = file_path
        try:
            self.original_image = Image.open(self.file_path)
            self.canvas_original.update_idletasks()
            self.display_image(self.original_image, self.canvas_original)
            
            # Reset processed
            self.processed_image = None
            self.canvas_processed.delete("all")
            self.canvas_processed.pil_image = None
            
            self.btn_process.configure(state="normal", fg_color=ctk.ThemeManager.theme["CTkButton"]["fg_color"])
            self.btn_save.configure(state="disabled")
            self.status_label.configure(text="Status: Image Loaded")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to open image:\n{e}")

    def display_image(self, pil_image, canvas_widget):
        if pil_image.mode == 'RGBA':
            checkerboard = self.create_checkerboard(pil_image.size)
            checkerboard.alpha_composite(pil_image)
            display_img = checkerboard
        else:
            display_img = pil_image
        canvas_widget.set_image(display_img)

    def create_checkerboard(self, size, square_size=20):
        width, height = size
        checkerboard = Image.new('RGBA', size, (255, 255, 255, 255))
        draw = ImageDraw.Draw(checkerboard)
        gray_color = (220, 220, 220, 255)
        for y in range(0, height, square_size):
            for x in range(0, width, square_size):
                if (x // square_size + y // square_size) % 2 == 1:
                    draw.rectangle([x, y, x + square_size, y + square_size], fill=gray_color)
        return checkerboard

    def change_model(self, new_model):
        self.processor.set_model(new_model)
        self.status_label.configure(text=f"Status: Switched to {new_model}")

    def toggle_matting_options(self):
        if self.alpha_matting.get():
            self.frame_matting_opts.grid()
        else:
            self.frame_matting_opts.grid_remove()

    def update_download_progress(self, percentage):
        if not self.progress_bar.winfo_ismapped():
            self.progress_bar.grid()
        try:
            self.progress_bar.configure(mode="determinate")
        except: pass
        self.progress_bar.set(percentage / 100.0)
        self.status_label.configure(text=f"Status: Downloading AI Model... {percentage}%")

    def start_processing_thread(self):
        if not self.original_image:
            return

        self.btn_process.configure(state="disabled")
        self.btn_load.configure(state="disabled")
        self.progress_bar.grid()
        self.progress_bar.start()
        self.status_label.configure(text="Status: Removing Background...")
        
        thread = threading.Thread(target=self.process_image)
        thread.daemon = True
        thread.start()

    def process_image(self):
        try:
            # Collect args
            kwargs = {
                "alpha_matting": self.alpha_matting.get()
            }
            if self.alpha_matting.get():
                kwargs["alpha_matting_foreground_threshold"] = int(self.slider_fg_thresh.get())
                kwargs["alpha_matting_background_threshold"] = int(self.slider_bg_thresh.get())
                kwargs["alpha_matting_erode_size"] = int(self.slider_erode.get())

            # Ensure Session (handling download progress)
            def progress_cb(p):
                self.after(0, lambda: self.update_download_progress(p))
            
            self.processor.ensure_session(progress_callback=progress_cb)

            # Reset UI after potential download
            self.after(0, lambda: self.progress_bar.configure(mode="indeterminnate"))
            self.after(0, lambda: self.status_label.configure(text="Status: Removing Background..."))

            # Call processor
            result = self.processor.remove_background(self.original_image, **kwargs)
            
            self.processed_image = result
            self.after(0, self.processing_complete)
            
        except Exception as e:
            self.after(0, lambda err=str(e): self.processing_error(err))

    def processing_complete(self):
        self.progress_bar.stop()
        self.progress_bar.grid_remove()
        
        self.canvas_processed.update_idletasks()
        self.display_image(self.processed_image, self.canvas_processed)
        
        self.btn_load.configure(state="normal")
        self.btn_process.configure(state="normal")
        self.btn_save.configure(state="normal")
        self.status_label.configure(text="Status: Done!")

    def processing_error(self, error_msg):
        self.progress_bar.stop()
        self.progress_bar.grid_remove()
        self.btn_load.configure(state="normal")
        self.btn_process.configure(state="normal")
        self.status_label.configure(text="Status: Error")
        messagebox.showerror("Processing Error", f"An error occurred:\n{error_msg}")

    def save_image(self):
        if not self.processed_image:
            return
        save_path = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG file", "*.png")],
            title="Save Image"
        )
        if save_path:
            try:
                self.processed_image.save(save_path)
                self.status_label.configure(text="Status: Saved Successfully")
                messagebox.showinfo("Success", f"Image saved to:\n{save_path}")
            except Exception as e:
                messagebox.showerror("Save Error", f"Failed to save image:\n{e}")

    def reset_app(self):
        self.original_image = None
        self.processed_image = None
        self.file_path = None
        self.canvas_original.delete("all")
        self.canvas_original.pil_image = None
        self.canvas_processed.delete("all")
        self.canvas_processed.pil_image = None
        self.btn_load.configure(state="normal")
        self.btn_process.configure(state="disabled")
        self.btn_save.configure(state="disabled")
        self.progress_bar.stop()
        self.progress_bar.grid_remove()
        self.status_label.configure(text="Status: Idle")

    def open_batch_window(self):
        if self.batch_window is None or not self.batch_window.winfo_exists():
            self.batch_window = BatchProcessorWindow(self, self.processor)
            self.batch_window.focus()
        else:
            self.batch_window.focus()
