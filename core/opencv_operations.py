"""
core/opencv_operations.py - Normalized, type-safe OpenCV operations
All operations return 3-channel BGR images for consistency.
"""

import cv2
import numpy as np
from .param_types import Param, OperationDef


# ---------------------- Basic Utilities ---------------------- #

def make_odd(value: int) -> int:
    """Ensure kernel size is odd."""
    value = int(value)
    return value if value % 2 == 1 else value + 1


# ---------------------- FILTERING / SMOOTHING ---------------------- #

def gaussian_blur(img, ksize, sigma):
    return cv2.GaussianBlur(img, (make_odd(ksize), make_odd(ksize)), sigma)

def median_blur(img, ksize):
    return cv2.medianBlur(img, make_odd(ksize))

def box_filter(img, ksize):
    return cv2.blur(img, (make_odd(ksize), make_odd(ksize)))

def bilateral_filter(img, d, sigmaColor, sigmaSpace):
    return cv2.bilateralFilter(img, int(d), int(sigmaColor), int(sigmaSpace))

def nlmeans_denoise(img, h):
    return cv2.fastNlMeansDenoisingColored(img, None, float(h), float(h), 7, 21)


# ---------------------- ENHANCEMENT ---------------------- #

def brightness(img, value):
    return cv2.convertScaleAbs(img, alpha=1.0, beta=int(value))

def contrast(img, alpha):
    return cv2.convertScaleAbs(img, alpha=float(alpha), beta=0)

def gamma_correction(img, gamma):
    inv_gamma = 1.0 / float(gamma)
    table = np.array([(i / 255.0) ** inv_gamma * 255 for i in range(256)]).astype("uint8")
    return cv2.LUT(img, table)

def histogram_equalization(img):
    if len(img.shape) == 2:  # grayscale
        return cv2.equalizeHist(img)
    ycrcb = cv2.cvtColor(img, cv2.COLOR_BGR2YCrCb)
    ycrcb[:, :, 0] = cv2.equalizeHist(ycrcb[:, :, 0])
    return cv2.cvtColor(ycrcb, cv2.COLOR_YCrCb2BGR)

def clahe(img, clipLimit, tileGridSize):
    clahe_obj = cv2.createCLAHE(clipLimit=float(clipLimit), tileGridSize=(int(tileGridSize), int(tileGridSize)))
    if len(img.shape) == 2:
        return clahe_obj.apply(img)
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    lab[:, :, 0] = clahe_obj.apply(lab[:, :, 0])
    return cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)

def white_balance(img, r_gain, g_gain, b_gain):
    if len(img.shape) == 2:
        return img
    b, g, r = cv2.split(img)
    b = np.clip(b * float(b_gain), 0, 255).astype(np.uint8)
    g = np.clip(g * float(g_gain), 0, 255).astype(np.uint8)
    r = np.clip(r * float(r_gain), 0, 255).astype(np.uint8)
    return cv2.merge([b, g, r])


# ---------------------- EDGE DETECTION ---------------------- #

def canny(img, threshold1, threshold2):
    gray = img if len(img.shape) == 2 else cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    return cv2.Canny(gray, int(threshold1), int(threshold2))

def sobel(img, dx, dy, ksize):
    gray = img if len(img.shape) == 2 else cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    ksize = make_odd(ksize)
    sobel_out = cv2.Sobel(gray, cv2.CV_64F, int(dx), int(dy), ksize=ksize)
    return cv2.convertScaleAbs(sobel_out)

def laplacian(img, ksize):
    gray = img if len(img.shape) == 2 else cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    ksize = make_odd(ksize)
    lap = cv2.Laplacian(gray, cv2.CV_64F, ksize=ksize)
    return cv2.convertScaleAbs(lap)

def scharr(img, dx, dy):
    gray = img if len(img.shape) == 2 else cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    out = cv2.Scharr(gray, cv2.CV_64F, int(dx), int(dy))
    return cv2.convertScaleAbs(out)


# ---------------------- THRESHOLDING ---------------------- #

def threshold(img, thresh, maxval):
    gray = img if len(img.shape) == 2 else cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    _, result = cv2.threshold(gray, int(thresh), int(maxval), cv2.THRESH_BINARY)
    return result

def adaptive_threshold(img, blockSize, C):
    gray = img if len(img.shape) == 2 else cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    return cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                 cv2.THRESH_BINARY, make_odd(blockSize), int(C))

def otsu_threshold(img):
    gray = img if len(img.shape) == 2 else cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    _, result = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return result


# ---------------------- MORPHOLOGY ---------------------- #

def erode(img, ksize, iterations):
    kernel = np.ones((int(ksize), int(ksize)), np.uint8)
    return cv2.erode(img, kernel, iterations=int(iterations))

def dilate(img, ksize, iterations):
    kernel = np.ones((int(ksize), int(ksize)), np.uint8)
    return cv2.dilate(img, kernel, iterations=int(iterations))

def morph_open(img, ksize):
    kernel = np.ones((int(ksize), int(ksize)), np.uint8)
    return cv2.morphologyEx(img, cv2.MORPH_OPEN, kernel)

def morph_close(img, ksize):
    kernel = np.ones((int(ksize), int(ksize)), np.uint8)
    return cv2.morphologyEx(img, cv2.MORPH_CLOSE, kernel)

def top_hat(img, ksize):
    kernel = np.ones((int(ksize), int(ksize)), np.uint8)
    return cv2.morphologyEx(img, cv2.MORPH_TOPHAT, kernel)

def black_hat(img, ksize):
    kernel = np.ones((int(ksize), int(ksize)), np.uint8)
    return cv2.morphologyEx(img, cv2.MORPH_BLACKHAT, kernel)


# ---------------------- GEOMETRIC TRANSFORMS ---------------------- #

def resize(img, scale):
    return cv2.resize(img, None, fx=float(scale), fy=float(scale), interpolation=cv2.INTER_LINEAR)

def rotate(img, angle):
    h, w = img.shape[:2]
    M = cv2.getRotationMatrix2D((w // 2, h // 2), float(angle), 1.0)
    return cv2.warpAffine(img, M, (w, h))

def flip(img, mode):
    return cv2.flip(img, int(mode))


# ---------------------- COLOR SPACE ---------------------- #

def convert_to_gray(img):
    return cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

def invert_colors(img):
    return cv2.bitwise_not(img)

def convert_to_hsv(img):
    if len(img.shape) == 2:
        img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
    return cv2.cvtColor(img, cv2.COLOR_BGR2HSV)

def apply_colormap(img, colormap):
    gray = img if len(img.shape) == 2 else cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    return cv2.applyColorMap(gray, int(colormap))


# ---------------------- Operation Registry ---------------------- #

from .param_types import Param, OperationDef

OPERATIONS = {
    "GaussianBlur": OperationDef(
        name="GaussianBlur",
        category="Filtering",
        params=[
            Param("ksize", "int", min=1, max=31, default=5, step=2, description="Kernel size (must be odd)"),
            Param("sigma", "float", min=0.0, max=10.0, default=1.0, step=0.1, description="Gaussian kernel standard deviation"),
        ],
        function=gaussian_blur,
        description="Smooth image with Gaussian kernel",
        opencv_doc="https://docs.opencv.org/4.x/d4/d86/group__imgproc__filter.html#gaabe8c836e97159a9193fb0b11ac52cf1"
    ),
    
    "MedianBlur": OperationDef(
        name="MedianBlur",
        category="Filtering",
        params=[
            Param("ksize", "int", min=3, max=31, default=5, step=2, description="Aperture size (must be odd)"),
        ],
        function=median_blur,
        description="Noise reduction using median filter",
        opencv_doc="https://docs.opencv.org/4.x/d4/d86/group__imgproc__filter.html#ga564869aa33e58769b4469101aac458f9"
    ),
    
    "BoxFilter": OperationDef(
        name="BoxFilter",
        category="Filtering",
        params=[
            Param("ksize", "int", min=1, max=31, default=5, step=2),
        ],
        function=box_filter,
        description="Simple average blur",
        opencv_doc="https://docs.opencv.org/4.x/d4/d86/group__imgproc__filter.html#ga8c45db9afe636703801b0b2e440fce37"
    ),
    
    "BilateralFilter": OperationDef(
        name="BilateralFilter",
        category="Filtering",
        params=[
            Param("d", "int", min=1, max=15, default=9, description="Diameter of pixel neighborhood"),
            Param("sigmaColor", "int", min=10, max=150, default=75, description="Filter sigma in color space"),
            Param("sigmaSpace", "int", min=10, max=150, default=75, description="Filter sigma in coordinate space"),
        ],
        function=bilateral_filter,
        description="Edge-preserving smoothing",
        opencv_doc="https://docs.opencv.org/4.x/d4/d86/group__imgproc__filter.html#ga9d7064d478c95d60003cf839430689ed"
    ),
    
    "NonLocalMeansDenoising": OperationDef(
        name="NonLocalMeansDenoising",
        category="Filtering",
        params=[
            Param("h", "float", min=1.0, max=30.0, default=10.0, description="Filter strength"),
        ],
        function=nlmeans_denoise,
        description="Advanced denoising algorithm",
        opencv_doc="https://docs.opencv.org/4.x/d1/d79/group__photo__denoise.html#ga03aa4189fc3e31dafd638d90de335617"
    ),
    
    "Brightness": OperationDef(
        name="Brightness",
        category="Enhancement",
        params=[
            Param("value", "int", min=-100, max=100, default=0, description="Brightness adjustment"),
        ],
        function=brightness,
        description="Adjust image brightness",
        opencv_doc="https://docs.opencv.org/4.x/d2/de8/group__core__array.html#ga3460e9c9f37b563ab9dd550c4d8c4e7d"
    ),
    
    "Contrast": OperationDef(
        name="Contrast",
        category="Enhancement",
        params=[
            Param("alpha", "float", min=0.5, max=3.0, default=1.0, step=0.1, description="Contrast multiplier"),
        ],
        function=contrast,
        description="Adjust image contrast",
        opencv_doc="https://docs.opencv.org/4.x/d2/de8/group__core__array.html#ga3460e9c9f37b563ab9dd550c4d8c4e7d"
    ),
    
    "GammaCorrection": OperationDef(
        name="GammaCorrection",
        category="Enhancement",
        params=[
            Param("gamma", "float", min=0.1, max=5.0, default=1.0, step=0.1, description="Gamma value"),
        ],
        function=gamma_correction,
        description="Gamma correction for brightness/contrast",
        opencv_doc="https://docs.opencv.org/4.x/d2/de8/group__core__array.html#gab55b8d062b7f5587720ede032d34156f"
    ),
    
    "HistogramEqualization": OperationDef(
        name="HistogramEqualization",
        category="Enhancement",
        params=[],
        function=histogram_equalization,
        description="Global contrast enhancement",
        opencv_doc="https://docs.opencv.org/4.x/d6/dc7/group__imgproc__hist.html#ga7e54091f0c937d49bf84152a16f76d6e"
    ),
    
    "CLAHE": OperationDef(
        name="CLAHE",
        category="Enhancement",
        params=[
            Param("clipLimit", "float", min=1.0, max=10.0, default=2.0, step=0.1, description="Contrast limiting threshold"),
            Param("tileGridSize", "int", min=2, max=16, default=8, description="Grid size for local equalization"),
        ],
        function=clahe,
        description="Adaptive histogram equalization",
        opencv_doc="https://docs.opencv.org/4.x/d6/dc7/group__imgproc__hist.html#gad689d2607b7b3889453804f414ab1018"
    ),
    
    "WhiteBalance": OperationDef(
        name="WhiteBalance",
        category="Enhancement",
        params=[
            Param("r_gain", "float", min=0.5, max=2.0, default=1.0, step=0.1, label="Red Gain"),
            Param("g_gain", "float", min=0.5, max=2.0, default=1.0, step=0.1, label="Green Gain"),
            Param("b_gain", "float", min=0.5, max=2.0, default=1.0, step=0.1, label="Blue Gain"),
        ],
        function=white_balance,
        description="Adjust RGB channel gains",
    ),
    
    "Canny": OperationDef(
        name="Canny",
        category="Edges",
        params=[
            Param("threshold1", "int", min=0, max=255, default=50, description="Lower threshold"),
            Param("threshold2", "int", min=0, max=255, default=150, description="Upper threshold"),
        ],
        function=canny,
        description="Multi-stage edge detection",
        opencv_doc="https://docs.opencv.org/4.x/dd/d1a/group__imgproc__feature.html#ga04723e007ed888ddf11d9ba04e2232de"
    ),
    
    "Sobel": OperationDef(
        name="Sobel",
        category="Edges",
        params=[
            Param("dx", "int", min=0, max=2, default=1, description="Derivative order in x"),
            Param("dy", "int", min=0, max=2, default=0, description="Derivative order in y"),
            Param("ksize", "int", min=1, max=7, default=3, step=2, description="Kernel size"),
        ],
        function=sobel,
        description="Gradient-based edge detection",
        opencv_doc="https://docs.opencv.org/4.x/d4/d86/group__imgproc__filter.html#gacea54f142e81b6758cb6f375ce782c8d"
    ),
    
    "Laplacian": OperationDef(
        name="Laplacian",
        category="Edges",
        params=[
            Param("ksize", "int", min=1, max=7, default=3, step=2, description="Aperture size"),
        ],
        function=laplacian,
        description="Second derivative edge detection",
        opencv_doc="https://docs.opencv.org/4.x/d4/d86/group__imgproc__filter.html#gad78703e4c8fe703d479c1860d76429e6"
    ),
    
    "Scharr": OperationDef(
        name="Scharr",
        category="Edges",
        params=[
            Param("dx", "int", min=0, max=1, default=1),
            Param("dy", "int", min=0, max=1, default=0),
        ],
        function=scharr,
        description="Enhanced Sobel operator",
        opencv_doc="https://docs.opencv.org/4.x/d4/d86/group__imgproc__filter.html#gaa13106761eedf14798f37aa2d60404c9"
    ),
    
    "Threshold": OperationDef(
        name="Threshold",
        category="Segmentation",
        params=[
            Param("thresh", "int", min=0, max=255, default=127, description="Threshold value"),
            Param("maxval", "int", min=0, max=255, default=255, description="Maximum value"),
        ],
        function=threshold,
        description="Binary threshold",
        opencv_doc="https://docs.opencv.org/4.x/d7/d1b/group__imgproc__misc.html#gae8a4a146d1ca78c626a53577199e9c57"
    ),
    
    "AdaptiveThreshold": OperationDef(
        name="AdaptiveThreshold",
        category="Segmentation",
        params=[
            Param("blockSize", "int", min=3, max=51, default=11, step=2, description="Neighborhood size"),
            Param("C", "int", min=0, max=20, default=2, description="Constant subtracted from mean"),
        ],
        function=adaptive_threshold,
        description="Adaptive threshold for varying lighting",
        opencv_doc="https://docs.opencv.org/4.x/d7/d1b/group__imgproc__misc.html#ga72b913f352e4a1b1b397736707afcde3"
    ),
    
    "OtsuThreshold": OperationDef(
        name="OtsuThreshold",
        category="Segmentation",
        params=[],
        function=otsu_threshold,
        description="Automatic threshold using Otsu's method",
        opencv_doc="https://docs.opencv.org/4.x/d7/d1b/group__imgproc__misc.html#gae8a4a146d1ca78c626a53577199e9c57"
    ),
    
    "Erode": OperationDef(
        name="Erode",
        category="Morphology",
        params=[
            Param("ksize", "int", min=1, max=21, default=3, description="Kernel size"),
            Param("iterations", "int", min=1, max=10, default=1, description="Number of iterations"),
        ],
        function=erode,
        description="Morphological erosion",
        opencv_doc="https://docs.opencv.org/4.x/d4/d86/group__imgproc__filter.html#gaeb1e0c1033e3f6b891a25d0511362aeb"
    ),
    
    "Dilate": OperationDef(
        name="Dilate",
        category="Morphology",
        params=[
            Param("ksize", "int", min=1, max=21, default=3, description="Kernel size"),
            Param("iterations", "int", min=1, max=10, default=1, description="Number of iterations"),
        ],
        function=dilate,
        description="Morphological dilation",
        opencv_doc="https://docs.opencv.org/4.x/d4/d86/group__imgproc__filter.html#ga4ff0f3318642c4f469d0e11f242f3b6c"
    ),
    
    "MorphOpen": OperationDef(
        name="MorphOpen",
        category="Morphology",
        params=[
            Param("ksize", "int", min=1, max=21, default=3),
        ],
        function=morph_open,
        description="Opening (erosion + dilation)",
        opencv_doc="https://docs.opencv.org/4.x/d4/d86/group__imgproc__filter.html#ga67493776e3ad1a3df63883829375201f"
    ),
    
    "MorphClose": OperationDef(
        name="MorphClose",
        category="Morphology",
        params=[
            Param("ksize", "int", min=1, max=21, default=3),
        ],
        function=morph_close,
        description="Closing (dilation + erosion)",
        opencv_doc="https://docs.opencv.org/4.x/d4/d86/group__imgproc__filter.html#ga67493776e3ad1a3df63883829375201f"
    ),
    
    "TopHat": OperationDef(
        name="TopHat",
        category="Morphology",
        params=[
            Param("ksize", "int", min=1, max=21, default=3),
        ],
        function=top_hat,
        description="Top hat transform",
        opencv_doc="https://docs.opencv.org/4.x/d4/d86/group__imgproc__filter.html#ga67493776e3ad1a3df63883829375201f"
    ),
    
    "BlackHat": OperationDef(
        name="BlackHat",
        category="Morphology",
        params=[
            Param("ksize", "int", min=1, max=21, default=3),
        ],
        function=black_hat,
        description="Black hat transform",
        opencv_doc="https://docs.opencv.org/4.x/d4/d86/group__imgproc__filter.html#ga67493776e3ad1a3df63883829375201f"
    ),
    
    "Resize": OperationDef(
        name="Resize",
        category="Geometric",
        params=[
            Param("scale", "float", min=0.1, max=2.0, default=1.0, step=0.1, description="Scale factor"),
        ],
        function=resize,
        description="Resize image",
        opencv_doc="https://docs.opencv.org/4.x/da/d54/group__imgproc__transform.html#ga47a974309e9102f5f08231edc7e7529d"
    ),
    
    "Rotate": OperationDef(
        name="Rotate",
        category="Geometric",
        params=[
            Param("angle", "float", min=0, max=360, default=0, description="Rotation angle (degrees)"),
        ],
        function=rotate,
        description="Rotate image",
        opencv_doc="https://docs.opencv.org/4.x/da/d54/group__imgproc__transform.html#gafbbc470ce83812914a70abfb604f4326"
    ),
    
    "Flip": OperationDef(
        name="Flip",
        category="Geometric",
        params=[
            Param("mode", "int", min=-1, max=1, default=1, description="0=vertical, 1=horizontal, -1=both"),
        ],
        function=flip,
        description="Flip image",
        opencv_doc="https://docs.opencv.org/4.x/d2/de8/group__core__array.html#gaca7be533e3dac7feb70fc60635adf441"
    ),
    
    "ConvertToGray": OperationDef(
        name="ConvertToGray",
        category="ColorSpace",
        params=[],
        function=convert_to_gray,
        description="Convert to grayscale",
        opencv_doc="https://docs.opencv.org/4.x/d8/d01/group__imgproc__color__conversions.html#ga397ae87e1288a81d2363b61574eb8cab"
    ),
    
    "InvertColors": OperationDef(
        name="InvertColors",
        category="ColorSpace",
        params=[],
        function=invert_colors,
        description="Invert all colors",
        opencv_doc="https://docs.opencv.org/4.x/d2/de8/group__core__array.html#ga0002cf8b418479f4cb49a75442baee2f"
    ),
    
    "ConvertToHSV": OperationDef(
        name="ConvertToHSV",
        category="ColorSpace",
        params=[],
        function=convert_to_hsv,
        description="Convert to HSV color space",
        opencv_doc="https://docs.opencv.org/4.x/d8/d01/group__imgproc__color__conversions.html#ga397ae87e1288a81d2363b61574eb8cab"
    ),
    
    "ApplyColorMap": OperationDef(
        name="ApplyColorMap",
        category="ColorSpace",
        params=[
            Param("colormap", "int", min=0, max=21, default=2, description="Colormap ID"),
        ],
        function=apply_colormap,
        description="Apply false color map",
        opencv_doc="https://docs.opencv.org/4.x/d3/d50/group__imgproc__colormap.html#gadf478a5e5ff49d8aa24e726ea6f65d15"
    ),
}


# Group operations by category
CATEGORIES = {}
for op_name, op_def in OPERATIONS.items():
    category = op_def.category
    if category not in CATEGORIES:
        CATEGORIES[category] = []
    CATEGORIES[category].append(op_name)