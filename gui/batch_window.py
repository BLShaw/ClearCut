import customtkinter as ctk
import tkinter as tk
from tkinter import filedialog, messagebox
import threading
import os
from PIL import Image

class BatchProcessorWindow(ctk.CTkToplevel):
    def __init__(self, parent, processor):
        super().__init__(parent)
        self.parent = parent
        self.processor = processor
        
        self.title("Batch Processing")
        self.geometry("600x500")
        self.minsize(500, 400)
        
        # Layout
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1) # Log area expands

        # --- Input Folder ---
        self.frame_input = ctk.CTkFrame(self)
        self.frame_input.grid(row=0, column=0, sticky="ew", padx=20, pady=(20, 10))
        self.frame_input.grid_columnconfigure(1, weight=1)
        
        ctk.CTkLabel(self.frame_input, text="Input Folder:").grid(row=0, column=0, padx=10, pady=10)
        self.entry_input = ctk.CTkEntry(self.frame_input)
        self.entry_input.grid(row=0, column=1, sticky="ew", padx=10, pady=10)
        ctk.CTkButton(self.frame_input, text="Browse", width=60, command=self.browse_input).grid(row=0, column=2, padx=10, pady=10)

        # --- Output Folder ---
        self.frame_output = ctk.CTkFrame(self)
        self.frame_output.grid(row=1, column=0, sticky="ew", padx=20, pady=0)
        self.frame_output.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(self.frame_output, text="Output Folder:").grid(row=0, column=0, padx=10, pady=10)
        self.entry_output = ctk.CTkEntry(self.frame_output)
        self.entry_output.grid(row=0, column=1, sticky="ew", padx=10, pady=10)
        ctk.CTkButton(self.frame_output, text="Browse", width=60, command=self.browse_output).grid(row=0, column=2, padx=10, pady=10)

        # --- Controls ---
        self.frame_controls = ctk.CTkFrame(self, fg_color="transparent")
        self.frame_controls.grid(row=2, column=0, sticky="ew", padx=20, pady=20)
        self.frame_controls.grid_columnconfigure(0, weight=1)
        
        self.btn_start = ctk.CTkButton(self.frame_controls, text="Start Batch Process", command=self.start_batch, height=40, font=ctk.CTkFont(size=14, weight="bold"))
        self.btn_start.grid(row=0, column=0, sticky="ew")

        self.progress_bar = ctk.CTkProgressBar(self.frame_controls)
        self.progress_bar.grid(row=1, column=0, sticky="ew", pady=(10, 0))
        self.progress_bar.set(0)

        # --- Log Area ---
        self.textbox_log = ctk.CTkTextbox(self, width=400, font=ctk.CTkFont(family="Consolas", size=12))
        self.textbox_log.grid(row=3, column=0, sticky="nsew", padx=20, pady=(0, 20))
        self.log("Ready to process.")
        
        # State
        self.is_processing = False

    def browse_input(self):
        path = filedialog.askdirectory(title="Select Input Folder")
        if path:
            self.entry_input.delete(0, "end")
            self.entry_input.insert(0, path)
            
            # Auto-set output folder if empty
            if not self.entry_output.get():
                out_path = os.path.join(path, "processed")
                self.entry_output.insert(0, out_path)

    def browse_output(self):
        path = filedialog.askdirectory(title="Select Output Folder")
        if path:
            self.entry_output.delete(0, "end")
            self.entry_output.insert(0, path)

    def log(self, message):
        self.textbox_log.configure(state="normal")
        self.textbox_log.insert("end", message + "\n")
        self.textbox_log.see("end")
        self.textbox_log.configure(state="disabled")

    def start_batch(self):
        input_dir = self.entry_input.get()
        output_dir = self.entry_output.get()
        
        if not input_dir or not os.path.isdir(input_dir):
            messagebox.showerror("Error", "Invalid input directory.")
            return
            
        if not output_dir:
            messagebox.showerror("Error", "Please specify an output directory.")
            return

        self.is_processing = True
        self.btn_start.configure(state="disabled", text="Processing...")
        self.progress_bar.set(0)
        self.log("-" * 40)
        self.log(f"Starting batch process...")
        self.log(f"Model: {self.processor.current_model_name}")
        
        thread = threading.Thread(target=self.run_batch, args=(input_dir, output_dir))
        thread.daemon = True
        thread.start()

    def run_batch(self, input_dir, output_dir):
        try:
            # Create output dir
            if not os.path.exists(output_dir):
                os.makedirs(output_dir)
                self.after(0, lambda: self.log(f"Created output directory: {output_dir}"))

            # List images
            valid_exts = {'.jpg', '.jpeg', '.png', '.bmp', '.webp', '.tiff'}
            files = [f for f in os.listdir(input_dir) if os.path.splitext(f)[1].lower() in valid_exts]
            total = len(files)
            
            if total == 0:
                self.after(0, lambda: self.log("No valid images found in input folder."))
                self.after(0, self.finish_batch)
                return

            self.after(0, lambda: self.log(f"Found {total} images."))

            # Ensure Session (Model Download)
            self.processor.ensure_session()

            # Process Loop
            for i, filename in enumerate(files):
                if not self.is_processing: break # Cancel support
                
                img_path = os.path.join(input_dir, filename)
                
                # Update UI
                self.after(0, lambda p=i/total, f=filename: self.update_status(p, f))
                
                try:
                    # Load
                    img = Image.open(img_path)
                    
                    # Process
                    alpha_matting = self.parent.alpha_matting.get()
                    kwargs = {"alpha_matting": alpha_matting}
                    if alpha_matting:
                         kwargs["alpha_matting_foreground_threshold"] = int(self.parent.slider_fg_thresh.get())
                         kwargs["alpha_matting_background_threshold"] = int(self.parent.slider_bg_thresh.get())
                         kwargs["alpha_matting_erode_size"] = int(self.parent.slider_erode.get())
                    
                    result = self.processor.remove_background(img, **kwargs)
                    
                    # Save
                    out_name = os.path.splitext(filename)[0] + ".png"
                    out_path = os.path.join(output_dir, out_name)
                    result.save(out_path)
                    
                    self.after(0, lambda f=filename: self.log(f"Processed: {f}"))
                    
                except Exception as e:
                    self.after(0, lambda f=filename, err=str(e): self.log(f"Error {f}: {err}"))

            self.after(0, self.finish_batch)

        except Exception as e:
            self.after(0, lambda e=str(e): self.log(f"Batch Error: {e}"))
            self.after(0, self.finish_batch)

    def update_status(self, progress, filename):
        self.progress_bar.set(progress)
        self.log(f"Processing: {filename}...")

    def finish_batch(self):
        self.is_processing = False
        self.progress_bar.set(1)
        self.btn_start.configure(state="normal", text="Start Batch Process")
        self.log("Batch processing complete.")
