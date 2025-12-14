import re

class TqdmToCallback:
    def __init__(self, original_stream, callback):
        self.original_stream = original_stream
        self.callback = callback
        self.last_percentage = 0

    def write(self, text):
        # Write to original stream so terminal still sees it
        if self.original_stream:
            self.original_stream.write(text)
        match = re.search(r'(\d+)%', text)
        if match:
            try:
                p = int(match.group(1))
                # Only update if meaningful change to reduce UI thrashing
                if p != self.last_percentage:
                    self.last_percentage = p
                    if self.callback:
                        self.callback(p)
            except ValueError:
                pass
    
    def flush(self):
        if self.original_stream:
            self.original_stream.flush()
