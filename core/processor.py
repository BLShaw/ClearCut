import rembg
from rembg import new_session
import sys
from gui.utils import TqdmToCallback

class ImageProcessor:
    def __init__(self):
        self.session = None
        self.current_model_name = "u2net"

    def set_model(self, model_name):
        if self.current_model_name != model_name:
            self.current_model_name = model_name
            self.session = None # Invalidate session

    def ensure_session(self, progress_callback=None):
        """
        Ensures the session is initialized. Downloads model if necessary.
        """
        if self.session is None:
            print(f"[-] Initializing AI session ({self.current_model_name})...")
            
            if progress_callback:
                # Redirect stderr to capture tqdm progress
                old_stderr = sys.stderr
                sys.stderr = TqdmToCallback(old_stderr, progress_callback)
            
            try:
                self.session = new_session(self.current_model_name)
            finally:
                if progress_callback:
                    sys.stderr = sys.stderr.original_stream

            print("[-] Session initialized.")

    def remove_background(self, image, **kwargs):
        """
        Processes the image to remove the background.
        Assumes ensure_session has been called or handles auto-init without callbacks.
        """
        if self.session is None:
             self.ensure_session()

        return rembg.remove(image, session=self.session, **kwargs)
