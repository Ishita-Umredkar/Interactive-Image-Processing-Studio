# Quick Start Guide

Get up and running with Interactive Image Processing Studio in 5 minutes!

## Installation

### Step 1: Ensure Python is Installed
Check if Python 3.8+ is installed:
```bash
python --version
```

If not installed, download from [python.org](https://www.python.org/downloads/)

### Step 2: Create Project Directory
```bash
mkdir ImageProcessingStudio
cd ImageProcessingStudio
```

### Step 3: Create Virtual Environment (Recommended)
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS/Linux
python3 -m venv venv
source venv/bin/activate
```

### Step 4: Install Dependencies
```bash
pip install pyqt6 opencv-python numpy
```

Or use the requirements.txt:
```bash
pip install -r requirements.txt
```

## Project Structure

Create the following folder structure:

```
ImageProcessingStudio/
├── main.py
├── requirements.txt
├── README.md
├── ui/
│   ├── __init__.py
│   ├── main_window.py
│   ├── pipeline_editor.py
│   ├── parameter_panel.py
│   └── image_viewer.py
├── core/
│   ├── __init__.py
│   ├── pipeline.py
│   └── opencv_functions.py
└── examples/
    ├── edge_detection.json
    ├── artistic_blur.json
    └── sharpen_enhance.json
```

Copy the provided code files into their respective locations.

## Running the Application

From the project root directory:
```bash
python main.py
```

## First-Time Usage

### 1. Open an Image
- Click the "📁 Open Image" button in the toolbar
- Select any JPG, PNG, or BMP image from your computer
- The original image appears in the left viewer

### 2. Add Your First Processing Step
- In the left panel, select "GaussianBlur" from the dropdown
- Click "➕ Add Step"
- The step appears in the pipeline list

### 3. Adjust Parameters
- Click on "GaussianBlur" in the pipeline list
- The right panel shows parameter controls
- Move the sliders to adjust the blur effect
- **The preview updates instantly!**

### 4. Add More Steps
Try building this simple pipeline:
1. GaussianBlur (ksize: 5, sigma: 1.5)
2. Sharpen (amount: 3)
3. Brightness (value: 10)

### 5. Navigate Through Steps
- Click "Previous Step" to see the result after each operation
- Click "Next Step" to move forward
- Click "Reset to Original" to see the final result

### 6. Save Your Work
- **Save Result**: Exports the processed image as PNG/JPG
- **Save Pipeline**: Saves your workflow configuration as JSON
- **Load Pipeline**: Restores a previously saved workflow

## Example Workflows

### Portrait Enhancement
1. CLAHE (clipLimit: 2.0, tileGridSize: 8)
2. BilateralFilter (d: 9, sigmaColor: 75, sigmaSpace: 75)
3. Sharpen (amount: 2)
4. Brightness (value: 5)

### Sketch Effect
1. ConvertToGray
2. GaussianBlur (ksize: 5, sigma: 2.0)
3. InvertColors
4. Threshold (thresh: 200, maxval: 255)

### Detail Enhancement
1. CLAHE (clipLimit: 3.0, tileGridSize: 8)
2. Sharpen (amount: 4)
3. Contrast (alpha: 1.2)

## Tips for Success

### Performance
- For large images (> 2000px), add "Resize" as the first step with scale: 0.5
- Disable steps you're not using with the checkbox instead of removing them

### Experimentation
- Try extreme parameter values to understand each operation
- Combine operations in unexpected ways for creative effects
- Save interesting combinations as pipeline presets

### Navigation
- Use keyboard shortcuts (coming soon!) for faster workflow
- The status bar shows which step you're currently viewing
- Checkbox next to each step enables/disables it temporarily

## Troubleshooting

### "ModuleNotFoundError: No module named 'PyQt6'"
```bash
pip install pyqt6
```

### "cv2 not found" or "No module named 'cv2'"
```bash
pip install opencv-python
```

### Image Not Loading
- Ensure the file format is supported (JPG, PNG, BMP, TIFF)
- Check that the file isn't corrupted
- Try a different image

### Application Won't Start
- Make sure you're in the correct directory
- Check that all files are in the right folders
- Verify Python version (3.8+)

### Slow Performance
- Reduce image size using the Resize operation
- Disable complex operations like BilateralFilter when not needed
- Close other resource-intensive applications

## Next Steps

1. **Explore All Operations**: Try each operation to understand what it does
2. **Load Example Pipelines**: Check the `examples/` folder for pre-made workflows
3. **Build Complex Pipelines**: Combine 5+ operations for advanced effects
4. **Save Your Favorites**: Save pipelines you use frequently
5. **Extend the Application**: Add your own custom operations (see README.md)

## Getting Help

- **Built-in Help**: Click "❓ Help" in the toolbar
- **README.md**: Comprehensive documentation
- **Examples**: Pre-configured pipelines in `examples/` folder

## Advanced: Creating an Executable

To share the app with others who don't have Python:

```bash
# Install PyInstaller
pip install pyinstaller

# Create executable
pyinstaller --onefile --windowed --name "ImageProcessingStudio" main.py
```

The standalone executable will be in the `dist/` folder.

---

**You're all set! Start processing images! 🎨✨**