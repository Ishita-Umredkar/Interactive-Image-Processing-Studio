# Interactive Image Processing Studio

A professional desktop application for interactive image processing using PyQt6 and OpenCV. Build custom image processing pipelines with real-time parameter adjustment and visual feedback.

## Features

- **Visual Pipeline Editor**: Add, remove, reorder, and enable/disable processing steps
- **Dynamic Parameter Controls**: Auto-generated sliders and inputs for each operation
- **Real-time Preview**: See results instantly as you adjust parameters
- **Step Navigation**: View intermediate results after each processing step
- **Save & Load Pipelines**: Store your workflows as JSON for reuse
- **Modular Architecture**: Easy to extend with new operations
- **20+ Built-in Operations**: Blur, threshold, edge detection, morphology, and more

## Installation

### Requirements

- Python 3.8 or higher
- PyQt6
- OpenCV (opencv-python)
- NumPy

### Setup

1. Clone or download this repository

2. Install dependencies:
```bash
pip install -r requirements.txt
```

Or install manually:
```bash
pip install pyqt6 opencv-python numpy
```

## Usage

### Starting the Application

Run the main script:
```bash
python main.py
```

### Basic Workflow

1. **Open an Image**: Click "📁 Open Image" in the toolbar
2. **Add Processing Steps**:
   - Select an operation from the dropdown in the left panel
   - Click "➕ Add Step" to add it to the pipeline
3. **Adjust Parameters**:
   - Click on a step in the pipeline to select it
   - Use the parameter controls in the right panel
   - Changes apply instantly
4. **Navigate Results**:
   - Use "Previous Step" and "Next Step" buttons to view intermediate results
   - Click "Reset to Original" to view the final output
5. **Save Your Work**:
   - "💾 Save Result" - Export the processed image
   - "📄 Save Pipeline" - Save your workflow configuration
   - "📂 Load Pipeline" - Restore a saved workflow

### Pipeline Management

- **Enable/Disable Steps**: Use the checkbox next to each step
- **Reorder Steps**: Drag and drop steps or use ⬆/⬇ buttons
- **Remove Steps**: Select a step and click "🗑 Remove"

## Available Operations

### Blur & Smoothing
- **GaussianBlur**: Smooth blur with Gaussian kernel
- **MedianBlur**: Noise reduction preserving edges
- **BilateralFilter**: Edge-preserving smoothing

### Thresholding
- **Threshold**: Simple binary threshold
- **AdaptiveThreshold**: Adaptive threshold for varying lighting

### Edge Detection
- **Canny**: Multi-stage edge detection
- **Sobel**: Gradient-based edge detection
- **Laplacian**: Second derivative edge detection

### Morphological Operations
- **Erode**: Shrink bright regions
- **Dilate**: Expand bright regions
- **MorphOpen**: Remove small noise (erode + dilate)
- **MorphClose**: Fill small holes (dilate + erode)

### Enhancement
- **Sharpen**: Increase image sharpness
- **Brightness**: Adjust image brightness
- **Contrast**: Adjust image contrast
- **Histogram Equalization**: Improve contrast globally
- **CLAHE**: Adaptive contrast enhancement

### Transformations
- **Resize**: Scale image up or down
- **Rotate**: Rotate image by angle

### Color
- **ConvertToGray**: Convert to grayscale
- **InvertColors**: Invert all colors

## Project Structure

```
ImageProcessingStudio/
├── main.py                      # Application entry point
├── ui/
│   ├── __init__.py
│   ├── main_window.py          # Main window and orchestration
│   ├── pipeline_editor.py      # Left panel: pipeline steps
│   ├── parameter_panel.py      # Right panel: parameter controls
│   └── image_viewer.py         # Image display widget
├── core/
│   ├── __init__.py
│   ├── pipeline.py             # Pipeline logic and processing
│   └── opencv_functions.py     # Operation definitions
├── examples/                   # Sample pipeline configurations
│   ├── edge_detection.json
│   ├── artistic_blur.json
│   └── sharpen_enhance.json
├── requirements.txt
└── README.md
```

## Example Pipelines

### Edge Detection Pipeline
```json
[
  {"name": "GaussianBlur", "params": {"ksize": 5, "sigma": 1.5}, "enabled": true},
  {"name": "ConvertToGray", "params": {}, "enabled": true},
  {"name": "Canny", "params": {"threshold1": 50, "threshold2": 150}, "enabled": true}
]
```

### Artistic Blur
```json
[
  {"name": "BilateralFilter", "params": {"d": 9, "sigmaColor": 75, "sigmaSpace": 75}, "enabled": true},
  {"name": "Contrast", "params": {"alpha": 1.2}, "enabled": true}
]
```

### Enhancement Pipeline
```json
[
  {"name": "CLAHE", "params": {"clipLimit": 2.0, "tileGridSize": 8}, "enabled": true},
  {"name": "Sharpen", "params": {"amount": 3}, "enabled": true},
  {"name": "Brightness", "params": {"value": 10}, "enabled": true}
]
```

## Creating an Executable

To package the application as a standalone executable:

```bash
# Install PyInstaller
pip install pyinstaller

# Create executable
pyinstaller --onefile --windowed --name "ImageProcessingStudio" main.py

# The executable will be in the 'dist' folder
```

For a more complete package with icons and resources:
```bash
pyinstaller --onefile --windowed --name "ImageProcessingStudio" \
    --add-data "ui:ui" \
    --add-data "core:core" \
    main.py
```

## Extending the Application

### Adding New Operations

To add a new image processing operation, edit `core/opencv_functions.py`:

```python
opencv_functions["MyOperation"] = {
    "params": {
        "param1": (min_value, max_value, default_value),
        "param2": (min_value, max_value, default_value),
    },
    "function": lambda img, param1, param2: your_processing_function(img, param1, param2)
}
```

The operation will automatically appear in the UI with appropriate controls.

### Future Extensions

Some ideas for extending the application:

1. **Video Processing**: Add support for processing video files frame by frame
2. **Batch Processing**: Process multiple images with the same pipeline
3. **AI Filters**: Integrate deep learning models for:
   - Image segmentation (DeepLab, U-Net)
   - Style transfer
   - Super-resolution
   - Object detection
4. **Histogram Visualization**: Add real-time histogram display
5. **Custom Filters**: Allow users to write custom Python functions
6. **Plugins System**: Load operations from external Python files
7. **Export Formats**: Support for more output formats (TIFF, WebP)
8. **Undo/Redo**: Add history management
9. **Presets**: Save and load favorite parameter combinations
10. **Comparison View**: Side-by-side comparison of multiple pipeline results

### Adding AI-Based Filters (Future)

Structure for AI operation:

```python
def ai_segmentation(image, model_name, threshold):
    """AI-based semantic segmentation"""
    # Load model
    model = load_model(model_name)
    
    # Preprocess
    input_tensor = preprocess(image)
    
    # Inference
    output = model.predict(input_tensor)
    
    # Post-process
    result = postprocess(output, threshold)
    
    return result

opencv_functions["AISegmentation"] = {
    "params": {
        "threshold": (0.0, 1.0, 0.5)
    },
    "function": lambda img, threshold: ai_segmentation(img, "deeplabv3", threshold)
}
```

## Keyboard Shortcuts

- **Ctrl+O**: Open image
- **Ctrl+S**: Save result
- **Ctrl+←**: Previous step
- **Ctrl+→**: Next step
- **Delete**: Remove selected step

## Troubleshooting

### Image Not Displaying
- Ensure the image format is supported (JPG, PNG, BMP, TIFF)
- Check file permissions

### Pipeline Processing Errors
- Some operations require specific image formats (grayscale/color)
- Check parameter ranges are within valid limits
- Disable problematic steps to isolate issues

### Performance Issues
- Large images may process slowly
- Consider using "Resize" as the first step to reduce image size
- Disable unused steps instead of removing them

## Contributing

Contributions are welcome! Areas for contribution:
- New image processing operations
- UI improvements
- Performance optimizations
- Documentation
- Bug fixes

## License

MIT License - Feel free to use and modify for your projects.

## Credits

Built with:
- [PyQt6](https://www.riverbankcomputing.com/software/pyqt/) - GUI framework
- [OpenCV](https://opencv.org/) - Computer vision library
- [NumPy](https://numpy.org/) - Numerical computing

## Support

For issues, questions, or suggestions:
- Check the documentation above
- Review example pipelines
- Experiment with different parameter combinations

---

**Enjoy building amazing image processing pipelines!** 🎨✨