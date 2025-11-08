"""
logic/code_mapper.py - Bidirectional pipeline <-> Python code conversion
"""

import ast
from typing import List, Dict, Tuple, Optional
from core.opencv_operations import OPERATIONS


# ---------------------- CV2 Function Mapping ---------------------- #

# Map OpenCV function names to internal operation names
CV2_TO_OPERATION = {
    "GaussianBlur": "GaussianBlur",
    "medianBlur": "MedianBlur",
    "blur": "BoxFilter",
    "bilateralFilter": "BilateralFilter",
    "fastNlMeansDenoisingColored": "NonLocalMeansDenoising",
    "convertScaleAbs": ["Brightness", "Contrast"],  # Ambiguous - depends on params
    "equalizeHist": "HistogramEqualization",
    "createCLAHE": "CLAHE",
    "Canny": "Canny",
    "Sobel": "Sobel",
    "Laplacian": "Laplacian",
    "Scharr": "Scharr",
    "threshold": "Threshold",
    "adaptiveThreshold": "AdaptiveThreshold",
    "erode": "Erode",
    "dilate": "Dilate",
    "morphologyEx": ["MorphOpen", "MorphClose", "TopHat", "BlackHat"],
    "resize": "Resize",
    "getRotationMatrix2D": "Rotate",
    "warpAffine": "Rotate",
    "flip": "Flip",
    "cvtColor": ["ConvertToGray", "ConvertToHSV"],
    "bitwise_not": "InvertColors",
    "applyColorMap": "ApplyColorMap",
}


# ---------------------- Pipeline to Code ---------------------- #

def pipeline_to_code(pipeline_steps: List[Dict], image_path: Optional[str] = None) -> str:
    """
    Generate clean, runnable Python OpenCV code from pipeline steps.
    
    Args:
        pipeline_steps: List of step dicts with 'name', 'params', 'enabled'
        image_path: Optional path to image file
        
    Returns:
        Executable Python code as string
    """
    if image_path:
        img_line = f"image_path = r'{image_path}'"
    else:
        img_line = "image_path = 'your_image.jpg'  # Set path here"
    lines = [
        "#!/usr/bin/env python3",
        '"""',
        "Generated OpenCV Pipeline",
        '"""',
        "",
        "import cv2",
        "import numpy as np",
        "",
        "# Load image",
        img_line,
        "img = cv2.imread(image_path)",
        "",
        "if img is None:",
        "    raise FileNotFoundError(f'Image not found: {image_path}')",
        "",
        "# Processing pipeline",
    ]
    
    for i, step in enumerate(pipeline_steps, 1):
        if not step.get("enabled", True):
            lines.append(f"# Step {i}: {step['name']} (disabled)")
            continue
        
        op_name = step["name"]
        params = step["params"]
        
        if op_name not in OPERATIONS:
            lines.append(f"# Step {i}: {op_name} (unknown operation)")
            continue
        
        op_def = OPERATIONS[op_name]
        lines.append(f"# Step {i}: {op_name}")
        
        # Generate function call based on operation
        code_line = _generate_opencv_call(op_name, params)
        lines.append(code_line)
        lines.append("")
    
    lines += [
        "# Save result",
        "cv2.imwrite('output.jpg', img)",
        "print('✅ Processing complete: output.jpg')",
    ]
    
    return "\n".join(lines)


def _generate_opencv_call(op_name: str, params: Dict) -> str:
    """Generate single-line cv2 call for each operation"""

    if op_name == "GaussianBlur":
        return f"img = cv2.GaussianBlur(img, ({params.get('ksize',5)}, {params.get('ksize',5)}), {params.get('sigma',1.0)})"

    elif op_name == "MedianBlur":
        return f"img = cv2.medianBlur(img, {params.get('ksize',5)})"

    elif op_name == "BoxFilter":
        return f"img = cv2.blur(img, ({params.get('ksize',5)}, {params.get('ksize',5)}))"

    elif op_name == "BilateralFilter":
        return f"img = cv2.bilateralFilter(img, {params.get('d',9)}, {params.get('sigmaColor',75)}, {params.get('sigmaSpace',75)})"

    elif op_name == "Brightness":
        return f"img = cv2.convertScaleAbs(img, alpha=1.0, beta={params.get('value',0)})"

    elif op_name == "Contrast":
        return f"img = cv2.convertScaleAbs(img, alpha={params.get('alpha',1.0)}, beta=0)"

    elif op_name == "GammaCorrection":
        return f"img = np.clip(255 * (img / 255.0) ** (1.0 / {params.get('gamma',1.0)}), 0, 255).astype(np.uint8)"

    elif op_name == "HistogramEqualization":
        return "img[:, :, 0] = cv2.equalizeHist(img[:, :, 0])"

    elif op_name == "CLAHE":
        clip, tile = params.get('clipLimit',2.0), params.get('tileGridSize',8)
        return f"img[:, :, 0] = cv2.createCLAHE(clipLimit={clip}, tileGridSize=({tile},{tile})).apply(img[:, :, 0])"

    elif op_name == "WhiteBalance":
        r,g,b = params.get('r_gain',1.0), params.get('g_gain',1.0), params.get('b_gain',1.0)
        return f"b,g,r = cv2.split(img); img = cv2.merge([np.clip(b*{b},0,255), np.clip(g*{g},0,255), np.clip(r*{r},0,255)]).astype(np.uint8)"

    elif op_name == "Canny":
        return f"img = cv2.Canny(img, {params.get('threshold1',50)}, {params.get('threshold2',150)})"

    elif op_name == "Sobel":
        return f"img = cv2.convertScaleAbs(cv2.Sobel(img, cv2.CV_64F, {params.get('dx',1)}, {params.get('dy',0)}, ksize={params.get('ksize',3)}))"

    elif op_name == "Laplacian":
        return f"img = cv2.convertScaleAbs(cv2.Laplacian(img, cv2.CV_64F, ksize={params.get('ksize',3)}))"

    elif op_name == "Scharr":
        return f"img = cv2.convertScaleAbs(cv2.Scharr(img, cv2.CV_64F, {params.get('dx',1)}, {params.get('dy',0)}))"

    elif op_name == "Threshold":
        return f"_, img = cv2.threshold(img, {params.get('thresh',127)}, {params.get('maxval',255)}, cv2.THRESH_BINARY)"

    elif op_name == "AdaptiveThreshold":
        return f"img = cv2.adaptiveThreshold(img, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, {params.get('blockSize',11)}, {params.get('C',2)})"

    elif op_name == "OtsuThreshold":
        return "_, img = cv2.threshold(img, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)"

    elif op_name in ("Erode","Dilate","MorphOpen","MorphClose","TopHat","BlackHat"):
        op_map = {
            "Erode":"cv2.erode", "Dilate":"cv2.dilate",
            "MorphOpen":"cv2.MORPH_OPEN", "MorphClose":"cv2.MORPH_CLOSE",
            "TopHat":"cv2.MORPH_TOPHAT", "BlackHat":"cv2.MORPH_BLACKHAT"
        }
        k = params.get('ksize',3); it = params.get('iterations',1)
        if op_name in ("Erode","Dilate"):
            return f"img = {op_map[op_name]}(img, np.ones(({k},{k}), np.uint8), iterations={it})"
        return f"img = cv2.morphologyEx(img, {op_map[op_name]}, np.ones(({k},{k}), np.uint8))"

    elif op_name == "Resize":
        return f"img = cv2.resize(img, None, fx={params.get('scale',1.0)}, fy={params.get('scale',1.0)}, interpolation=cv2.INTER_LINEAR)"

    elif op_name == "Rotate":
        a = params.get('angle',0)
        return f"img = cv2.warpAffine(img, cv2.getRotationMatrix2D(((img.shape[1]//2),(img.shape[0]//2)), {a}, 1.0), (img.shape[1], img.shape[0]))"

    elif op_name == "Flip":
        return f"img = cv2.flip(img, {params.get('mode',1)})"

    elif op_name == "ConvertToGray":
        return "img = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)"

    elif op_name == "InvertColors":
        return "img = cv2.bitwise_not(img)"

    elif op_name == "ConvertToHSV":
        return "img = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)"

    elif op_name == "ApplyColorMap":
        return f"img = cv2.applyColorMap(img, {params.get('colormap',2)})"

    return f"# TODO: {op_name}"



# ---------------------- Code to Pipeline ---------------------- #

def code_to_pipeline(code_text: str) -> Tuple[List[Dict], Optional[str]]:
    """
    Parse Python code and extract pipeline steps.
    
    Returns:
        (pipeline_steps, error_message)
        pipeline_steps: List of step dicts or empty list on error
        error_message: None on success, error string on failure
    """
    try:
        tree = ast.parse(code_text)
    except SyntaxError as e:
        return [], f"Syntax error on line {e.lineno}: {e.msg}"
    
    pipeline_steps = []
    
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            step = _parse_cv2_call(node)
            if step:
                pipeline_steps.append(step)
    
    if not pipeline_steps:
        return [], "No recognizable cv2.* operations found"
    
    return pipeline_steps, None


def _parse_cv2_call(call_node: ast.Call) -> Optional[Dict]:
    """Parse a single cv2.* function call into a pipeline step"""
    
    # Check if it's cv2.function(...)
    if not isinstance(call_node.func, ast.Attribute):
        return None
    
    if not isinstance(call_node.func.value, ast.Name):
        return None
    
    if call_node.func.value.id != "cv2":
        return None
    
    func_name = call_node.func.attr
    
    # Map to internal operation
    if func_name not in CV2_TO_OPERATION:
        return None
    
    op_mapping = CV2_TO_OPERATION[func_name]
    
    # Handle ambiguous mappings
    if isinstance(op_mapping, list):
        op_name = _resolve_ambiguous_operation(func_name, call_node)
    else:
        op_name = op_mapping
    
    if op_name not in OPERATIONS:
        return None
    
    # Extract parameters
    params = _extract_parameters(op_name, call_node)
    
    return {
        "name": op_name,
        "params": params,
        "enabled": True
    }


def _resolve_ambiguous_operation(func_name: str, call_node: ast.Call) -> str:
    """Resolve operations that map to multiple internal operations"""
    
    if func_name == "convertScaleAbs":
        # Check alpha and beta parameters
        kwargs = {kw.arg: _extract_value(kw.value) for kw in call_node.keywords}
        alpha = kwargs.get("alpha", 1.0)
        beta = kwargs.get("beta", 0)
        
        if beta != 0 and alpha == 1.0:
            return "Brightness"
        elif alpha != 1.0:
            return "Contrast"
        return "Brightness"
    
    elif func_name == "cvtColor":
        # Check conversion code
        if len(call_node.args) >= 2:
            conv_code = _extract_value(call_node.args[1])
            if "GRAY" in str(conv_code):
                return "ConvertToGray"
            elif "HSV" in str(conv_code):
                return "ConvertToHSV"
    
    elif func_name == "morphologyEx":
        # Check morph operation type
        if len(call_node.args) >= 2:
            morph_op = _extract_value(call_node.args[1])
            morph_str = str(morph_op)
            if "OPEN" in morph_str:
                return "MorphOpen"
            elif "CLOSE" in morph_str:
                return "MorphClose"
            elif "TOPHAT" in morph_str:
                return "TopHat"
            elif "BLACKHAT" in morph_str:
                return "BlackHat"
    
    # Default to first option
    return CV2_TO_OPERATION[func_name][0] if isinstance(CV2_TO_OPERATION[func_name], list) else CV2_TO_OPERATION[func_name]


def _extract_parameters(op_name: str, call_node: ast.Call) -> Dict:
    """Extract parameters from function call and fill defaults"""
    
    op_def = OPERATIONS[op_name]
    params = op_def.get_default_params()
    
    # Extract positional args (skip first arg which is always 'img')
    args = [_extract_value(arg) for arg in call_node.args[1:]]
    
    # Extract keyword args
    kwargs = {kw.arg: _extract_value(kw.value) for kw in call_node.keywords}
    
    # Map extracted values to parameter names
    if op_name == "GaussianBlur" and args:
        if isinstance(args[0], tuple) and len(args[0]) >= 1:
            params["ksize"] = args[0][0]
        if len(args) > 1:
            params["sigma"] = args[1]
    
    elif op_name == "MedianBlur" and args:
        params["ksize"] = args[0]
    
    elif op_name == "BilateralFilter" and len(args) >= 3:
        params["d"] = args[0]
        params["sigmaColor"] = args[1]
        params["sigmaSpace"] = args[2]
    
    elif op_name == "Canny" and len(args) >= 2:
        params["threshold1"] = args[0]
        params["threshold2"] = args[1]
    
    elif op_name == "Threshold" and len(args) >= 2:
        params["thresh"] = args[0]
        params["maxval"] = args[1]
    
    elif op_name == "Resize":
        fx = kwargs.get("fx", None)
        if fx is not None:
            params["scale"] = fx
    
    # Override with explicit kwargs
    for key, value in kwargs.items():
        if key in params:
            params[key] = value
    
    return params


def _extract_value(node: ast.AST):
    """Extract literal value from AST node"""
    if isinstance(node, ast.Constant):
        return node.value
    elif isinstance(node, ast.Num):  # Python <3.8
        return node.n
    elif isinstance(node, ast.Tuple):
        return tuple(_extract_value(el) for el in node.elts)
    elif isinstance(node, ast.List):
        return [_extract_value(el) for el in node.elts]
    elif isinstance(node, ast.Name):
        return node.id
    elif isinstance(node, ast.Attribute):
        return f"{node.value.id}.{node.attr}" if isinstance(node.value, ast.Name) else node.attr
    return None