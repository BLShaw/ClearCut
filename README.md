# ClearCut - AI Background Remover

A simple, high-quality image background remover built with Python, CustomTkinter, and Rembg.

## Features
- **High Precision:** Uses the U^2-Net AI model for detailed background removal.
- **Modern UI:** Dark-mode compatible interface using CustomTkinter.
- **Format Support:** JPG, PNG, BMP, WEBP, TIFF.
- **Transparency:** Saves results as high-quality PNGs with transparent backgrounds.

## Installation

1. Ensure you have Python installed (3.8+ recommended).
2. Install the required dependencies:

   ```bash
   pip install -r requirements.txt
   ```

   *Note: If you are on Linux, you might need to install `python3-tk` using your package manager.*

## Usage

1. Run the application:

   ```bash
   python app.py
   ```

2. Click **"Open Image"** to select a file.
3. Click **"Remove Background"**.
   * **Important:** The first time you run this, the application will download the necessary AI model (~170MB). This may take a few minutes depending on your internet speed. Please be patient; the UI might show a loading bar during this time.
4. Once processed, preview the result and click **"Save Result"** to save the transparent PNG.

## Troubleshooting

- **First run is slow:** This is normal. The AI model is being downloaded.
- **Error "No module named tkinter":** Ensure Python's Tkinter library is installed on your system.
