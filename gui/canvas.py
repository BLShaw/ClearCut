import customtkinter as ctk
from PIL import Image, ImageTk

class ZoomableImageCanvas(ctk.CTkCanvas):
    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        self.pil_image = None
        self.tk_image = None
        self.image_id = None
        self.scale = 1.0
        self.offset_x = 0
        self.offset_y = 0
        self.last_x = 0
        self.last_y = 0

        self.bind("<ButtonPress-1>", self.on_mouse_down)
        self.bind("<B1-Motion>", self.on_mouse_drag)
        self.bind("<MouseWheel>", self.on_mouse_wheel) # Windows
        self.bind("<Button-4>", self.on_mouse_wheel)   # Linux Scroll Up
        self.bind("<Button-5>", self.on_mouse_wheel)   # Linux Scroll Down

    def set_image(self, pil_image):
        self.pil_image = pil_image
        self.scale = 1.0
        self.offset_x = 0
        self.offset_y = 0
        
        # Initial fit to canvas
        cw = self.winfo_width()
        ch = self.winfo_height()
        if cw > 1 and ch > 1:
            w_ratio = cw / pil_image.width
            h_ratio = ch / pil_image.height
            self.scale = min(w_ratio, h_ratio, 1.0)
            
            # Center image
            self.offset_x = (cw - pil_image.width * self.scale) / 2
            self.offset_y = (ch - pil_image.height * self.scale) / 2
            
        self.redraw()

    def redraw(self):
        if not self.pil_image:
            return
            
        w = int(self.pil_image.width * self.scale)
        h = int(self.pil_image.height * self.scale)
        
        if w <= 0 or h <= 0: return
        
        # Resize using Lanczos for quality
        resized = self.pil_image.resize((w, h), Image.Resampling.LANCZOS)
        self.tk_image = ImageTk.PhotoImage(resized)
        
        if self.image_id:
            self.delete(self.image_id)
            
        self.image_id = self.create_image(
            self.offset_x, self.offset_y, 
            anchor="nw", 
            image=self.tk_image
        )

    def on_mouse_down(self, event):
        self.last_x = event.x
        self.last_y = event.y

    def on_mouse_drag(self, event):
        dx = event.x - self.last_x
        dy = event.y - self.last_y
        self.offset_x += dx
        self.offset_y += dy
        self.last_x = event.x
        self.last_y = event.y
        self.coords(self.image_id, self.offset_x, self.offset_y)

    def on_mouse_wheel(self, event):
        if not self.pil_image: return

        # Determine zoom factor
        if event.num == 5 or event.delta < 0:
            factor = 0.9
        else:
            factor = 1.1

        # Zoom centered on mouse
        new_scale = self.scale * factor
        
        # Limit zoom
        if new_scale < 0.1: new_scale = 0.1
        if new_scale > 10.0: new_scale = 10.0
        
        # Adjust offset to zoom around mouse cursor
        self.offset_x = event.x - (event.x - self.offset_x) * (new_scale / self.scale)
        self.offset_y = event.y - (event.y - self.offset_y) * (new_scale / self.scale)
        
        self.scale = new_scale
        self.redraw()
