"""
Main Window - Central UI component coordinating all panels
"""
import ast
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QFileDialog, QMessageBox,
    QSplitter, QToolBar, QStatusBar, QPlainTextEdit, QFrame
)
from PyQt6.QtGui import QColor, QSyntaxHighlighter, QTextCharFormat, QFont
from PyQt6.QtCore import Qt, QRegularExpression
from PyQt6.QtCore import Qt, QTimer, QThreadPool, QRunnable, QObject, pyqtSignal
from PyQt6.QtGui import QAction, QPixmap, QImage, QTransform
import cv2
import numpy as np
import json

from ui.pipeline_editor import PipelineEditor
from ui.parameter_panel import ParameterPanel
from ui.image_viewer import ImageViewer
from core.pipeline_processor import Pipeline
from core.opencv_operations import OPERATIONS, CATEGORIES
from core.custom_params import CustomParamRegistry
from logic.code_mapper import pipeline_to_code, code_to_pipeline


class WorkerSignals(QObject):
    finished = pyqtSignal(object)  # emits (result, intermediates)
    error = pyqtSignal(str)


class PipelineWorker(QRunnable):
    """Runs pipeline processing in background"""
    def __init__(self, pipeline, image):
        super().__init__()
        self.pipeline = pipeline
        self.image = image
        self.signals = WorkerSignals()

    def run(self):
        try:
            result = self.pipeline.process(self.image)
            self.signals.finished.emit(result)
        except Exception as e:
            self.signals.error.emit(str(e))


class MainWindow(QMainWindow):
    """Main application window containing all UI components"""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Interactive Image Processing Studio")
        self.setGeometry(100, 100, 1400, 900)

        self.parameter_update_timer = QTimer()
        self.parameter_update_timer.setSingleShot(True)
        self.parameter_update_timer.timeout.connect(self.process_pipeline_threaded)

        self.thread_pool = QThreadPool()
        self.is_updating_from_code = False
  
        # Core data
        self.original_image = None
        self.current_image = None
        self.parameter_panel = ParameterPanel()
        self.custom_param_registry = CustomParamRegistry()          
        self.parameter_panel.set_custom_registry(self.custom_param_registry)  

        self.pipeline = Pipeline(custom_registry=self.custom_param_registry)
        self.current_step_index = -1  # -1 means showing final result
        
        self.init_ui()
        self.show_welcome_screen()
        
    def init_ui(self):
        """Initialize the user interface components"""
        # Create toolbar
        self.create_toolbar()

        # === Central Widget ===
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)

        # === Main Splitter (Left | Center | Right) ===
        main_splitter = QSplitter(Qt.Orientation.Horizontal)

        # -------------------------------------------------
        # LEFT COLUMN: Pipeline Editor + Parameter Panel
        # -------------------------------------------------
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(10, 10, 10, 10)
        left_layout.setSpacing(8)

        # Pipeline Editor (top)
        self.pipeline_editor = PipelineEditor()
        self.pipeline_editor.step_selected.connect(self.on_step_selected)
        self.pipeline_editor.step_added.connect(self.on_step_added)
        self.pipeline_editor.step_removed.connect(self.on_step_removed)
        self.pipeline_editor.step_toggled.connect(self.on_step_toggled)
        self.pipeline_editor.steps_reordered.connect(self.on_steps_reordered)

        # Parameter Panel (bottom)
        self.parameter_panel.parameter_changed.connect(self.on_parameter_changed)

        # Separator between pipeline and parameters
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setFrameShadow(QFrame.Shadow.Sunken)

        left_layout.addWidget(self.pipeline_editor, 3)
        left_layout.addWidget(line)
        left_layout.addWidget(self.parameter_panel, 2)
        main_splitter.addWidget(left_widget)

        # -------------------------------------------------
        # CENTER COLUMN: Image Viewers + Navigation
        # -------------------------------------------------
        center_widget = QWidget()
        center_layout = QVBoxLayout(center_widget)

        image_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.original_viewer = ImageViewer("Original Image")
        self.processed_viewer = ImageViewer("Processed Image")
        image_splitter.addWidget(self.original_viewer)
        image_splitter.addWidget(self.processed_viewer)
        center_layout.addWidget(image_splitter)

        # Connect for synchronized zoom/fit
        self.original_viewer.fit_completed.connect(self.equal_fit)
        self.processed_viewer.fit_completed.connect(self.equal_fit)

        # Navigation
        nav_layout = QHBoxLayout()
        self.prev_btn = QPushButton("← Previous Step")
        self.next_btn = QPushButton("Next Step →")
        self.reset_btn = QPushButton("Reset to Original")

        self.prev_btn.clicked.connect(self.show_previous_step)
        self.next_btn.clicked.connect(self.show_next_step)
        self.reset_btn.clicked.connect(self.reset_view)

        nav_layout.addWidget(self.prev_btn)
        nav_layout.addWidget(self.reset_btn)
        nav_layout.addWidget(self.next_btn)
        center_layout.addLayout(nav_layout)

        main_splitter.addWidget(center_widget)

        # -------------------------------------------------
        # RIGHT COLUMN: Sleek Python Code Editor Panel with Buttons
        # -------------------------------------------------
        class PythonHighlighter(QSyntaxHighlighter):
            """Simple syntax highlighter for Python code"""
            def __init__(self, document):
                super().__init__(document)

                def make_format(color, bold=False, italic=False):
                    fmt = QTextCharFormat()
                    fmt.setForeground(QColor(color))
                    if bold:
                        fmt.setFontWeight(QFont.Weight.Bold)
                    if italic:
                        fmt.setFontItalic(True)
                    return fmt

                self.rules = [
                    (r"\b(def|class|if|else|elif|for|while|try|except|import|from|as|return|lambda|with|in|is|not|and|or|pass|break|continue|global|nonlocal|yield|assert|del)\b",
                    make_format("#569CD6", bold=True)),
                    (r"[+\-*/%=<>!]+", make_format("#DCDCAA")),
                    (r"\".*?\"|'.*?'", make_format("#CE9178")),
                    (r"\b[0-9]+(\.[0-9]+)?\b", make_format("#B5CEA8")),
                    (r"#.*", make_format("#6A9955", italic=True)),
                ]

            def highlightBlock(self, text):
                for pattern, fmt in self.rules:
                    expression = QRegularExpression(pattern)
                    matches = expression.globalMatch(text)
                    while matches.hasNext():
                        match = matches.next()
                        self.setFormat(match.capturedStart(), match.capturedLength(), fmt)


        # === Code Editor Container ===
        code_container = QWidget()
        code_layout = QVBoxLayout(code_container)
        code_layout.setContentsMargins(12, 12, 12, 12)
        code_layout.setSpacing(6)

        # Header label
        header = QLabel("🧠  Generated Python Code")
        header.setAlignment(Qt.AlignmentFlag.AlignLeft)
        header.setStyleSheet("""
            QLabel {
                font-size: 13pt;
                font-weight: bold;
                color: #FFFFFF;
                background-color: #2b2b2b;
                border-top-left-radius: 8px;
                border-top-right-radius: 8px;
                padding: 6px 10px;
            }
        """)
        code_layout.addWidget(header)

        # Framed editor background
        editor_frame = QFrame()
        editor_frame.setStyleSheet("""
            QFrame {
                background-color: #1E1E1E;
                border: 1px solid #3C3C3C;
                border-bottom-left-radius: 8px;
                border-bottom-right-radius: 8px;
            }
        """)
        editor_layout = QVBoxLayout(editor_frame)
        editor_layout.setContentsMargins(6, 6, 6, 6)

        # Code editor widget
        self.code_panel = QPlainTextEdit()
        self.code_panel.setStyleSheet("""
            QPlainTextEdit {
                background-color: #1E1E1E;
                color: #DCDCDC;
                font-family: Consolas, 'Courier New', monospace;
                font-size: 11pt;
                border: none;
                padding: 6px;
            }
            QScrollBar:vertical {
                background: #252526;
                width: 10px;
                margin: 0px;
                border-radius: 5px;
            }
            QScrollBar::handle:vertical {
                background: #3E3E42;
                border-radius: 5px;
            }
            QScrollBar::handle:vertical:hover {
                background: #5A5A5E;
            }
        """)
        self.code_panel.setPlainText("# Generated Python code will appear here")
        PythonHighlighter(self.code_panel.document())

        editor_layout.addWidget(self.code_panel)
        code_layout.addWidget(editor_frame)

        # === Output Console (below code block) ===
        self.output_console = QPlainTextEdit()
        self.output_console.setReadOnly(True)
        self.output_console.setPlaceholderText("Program output will appear here...")
        self.output_console.setStyleSheet("""
            QPlainTextEdit {
                background-color: #111111;
                color: #A0FFA0;
                font-family: Consolas, 'Courier New', monospace;
                font-size: 10pt;
                border: 1px solid #333333;
                border-radius: 6px;
                padding: 6px;
            }
        """)
        self.output_console.setFixedHeight(200)  # roughly 1/3 of right column
        code_layout.addWidget(self.output_console)


        # --- Buttons Below the Code Block ---
        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)

        btn_style = """
            QPushButton {
                background-color: #3C3C3C;
                color: #FFFFFF;
                border: 1px solid #5A5A5A;
                border-radius: 6px;
                padding: 6px 12px;
                font-size: 10pt;
            }
            QPushButton:hover {
                background-color: #4E4E4E;
            }
            QPushButton:pressed {
                background-color: #2D2D2D;
            }
        """

        self.clear_code_btn = QPushButton("🧹 Clear")
        self.update_pipeline_btn = QPushButton("🔄 Update Pipeline")
        self.run_code_btn = QPushButton("▶ Run")

        for btn in (self.clear_code_btn, self.update_pipeline_btn, self.run_code_btn):
            btn.setStyleSheet(btn_style)
            btn_row.addWidget(btn)

        code_layout.addLayout(btn_row)

        main_splitter.addWidget(code_container)

        # -------------------------------------------------
        # BUTTON FUNCTIONALITY
        # -------------------------------------------------
        # def on_clear_code():
        #     """Clear code editor text (does not affect pipeline)."""
        #     self.code_panel.clear()

        # def on_update_pipeline(self):
        #     """Validate and apply user-edited code to update the pipeline.
        #     This attempts to map cv2.* calls to the internal pipeline where possible.
        #     """
        #     code_text = self.code_panel.toPlainText().strip()
        #     if not code_text:
        #         QMessageBox.warning(self, "Empty Code", "Code editor is empty!")
        #         return

        #     # Syntax check
        #     try:
        #         compile(code_text, "<string>", "exec")
        #     except SyntaxError as e:
        #         QMessageBox.critical(
        #             self,
        #             "Syntax Error",
        #             f"Error on line {e.lineno}: {e.msg}\n\n{e.text}"
        #         )
        #         return

        #     # Parse AST and extract cv2 calls
        #     calls, err = self._ast_extract_cv2_calls(code_text)
        #     if err == "SyntaxError" or calls is None:
        #         QMessageBox.critical(self, "Parse Error", "Failed to parse code for cv2 calls.")
        #         return

        #     if not calls:
        #         QMessageBox.information(self, "No cv2 Calls", "No recognizable cv2.* calls found to build a pipeline.")
        #         return

        #     # Map cv2 calls -> pipeline steps (best-effort)
        #     mapped_steps = []
        #     unsupported = []
        #     for fname, args, kwargs in calls:
        #         # GaussianBlur(cv2): args: ( (k,k), sigmaX )
        #         if fname == "GaussianBlur":
        #             k = None
        #             sigma = None
        #             if args:
        #                 first = args[0]
        #                 if isinstance(first, tuple):
        #                     k = int(first[0])
        #                 elif isinstance(first, int):
        #                     k = int(first)
        #                 if len(args) > 1 and isinstance(args[1], (int, float)):
        #                     sigma = float(args[1])
        #             mapped_steps.append({"name": "GaussianBlur", "params": {"ksize": k or 5, "sigma": sigma or 1.0}, "enabled": True})

        #         elif fname == "medianBlur" or fname == "MedianBlur":
        #             k = args[0] if args and isinstance(args[0], int) else 5
        #             mapped_steps.append({"name": "MedianBlur", "params": {"ksize": int(k)}, "enabled": True})

        #         elif fname == "bilateralFilter" or fname == "BilateralFilter":
        #             d = int(args[0]) if args and isinstance(args[0], int) else int(kwargs.get("d", 9) or 9)
        #             sc = int(args[1]) if len(args) > 1 and isinstance(args[1], int) else int(kwargs.get("sigmaColor", 75) or 75)
        #             ss = int(args[2]) if len(args) > 2 and isinstance(args[2], int) else int(kwargs.get("sigmaSpace", 75) or 75)
        #             mapped_steps.append({"name": "BilateralFilter", "params": {"d": d, "sigmaColor": sc, "sigmaSpace": ss}, "enabled": True})

        #         elif fname.lower() == "canny":
        #             t1 = int(args[0]) if args and isinstance(args[0], int) else int(kwargs.get("threshold1", 50) or 50)
        #             t2 = int(args[1]) if len(args) > 1 and isinstance(args[1], int) else int(kwargs.get("threshold2", 150) or 150)
        #             mapped_steps.append({"name": "Canny", "params": {"threshold1": t1, "threshold2": t2}, "enabled": True})

        #         elif fname == "threshold":
        #             # threshold(src, thresh, maxval, type)
        #             thresh = int(args[1]) if len(args) > 1 and isinstance(args[1], int) else int(kwargs.get("thresh", 127) or 127)
        #             maxval = int(args[2]) if len(args) > 2 and isinstance(args[2], int) else int(kwargs.get("maxval", 255) or 255)
        #             mapped_steps.append({"name": "Threshold", "params": {"thresh": thresh, "maxval": maxval}, "enabled": True})

        #         elif fname == "convertScaleAbs":
        #             # convertScaleAbs(src, alpha=?, beta=?)
        #             alpha = kwargs.get("alpha", None)
        #             beta = kwargs.get("beta", None)
        #             # choose Brightness or Contrast if possible
        #             if beta is not None and (alpha is None or float(alpha) == 1.0):
        #                 mapped_steps.append({"name": "Brightness", "params": {"value": int(beta)}, "enabled": True})
        #             elif alpha is not None and float(alpha) != 1.0:
        #                 mapped_steps.append({"name": "Contrast", "params": {"alpha": float(alpha)}, "enabled": True})
        #             else:
        #                 unsupported.append(fname)

        #         elif fname == "bitwise_not":
        #             mapped_steps.append({"name": "InvertColors", "params": {}, "enabled": True})

        #         elif fname == "resize":
        #             # resize(src, dsize, fx=?, fy=?)
        #             fx = kwargs.get("fx", None) or (args[1] if len(args) > 1 and isinstance(args[1], (int, float)) else None)
        #             if fx is None:
        #                 # if first arg is dsize tuple and not None, we cannot easily map -> skip
        #                 unsupported.append("resize")
        #             else:
        #                 mapped_steps.append({"name": "Resize", "params": {"scale": float(fx)}, "enabled": True})

        #         elif fname in ("warpAffine",):
        #             # Could be rotation or other affine; skip for now
        #             unsupported.append(fname)

        #         elif fname in ("createCLAHE",):
        #             # The actual CLAHE usage is usually via clahe.apply; skip
        #             unsupported.append(fname)

        #         else:
        #             unsupported.append(fname)

        #     if not mapped_steps:
        #         QMessageBox.information(self, "No Mappable Steps", "No cv2 calls could be mapped to pipeline steps.")
        #         return

        #     # Warn about unsupported calls but let user choose to proceed
        #     if unsupported:
        #         msg = "The following cv2 calls could not be mapped automatically:\n\n" + ", ".join(sorted(set(unsupported)))
        #         msg += "\n\nMapped steps will be applied. Continue?"
        #         reply = QMessageBox.question(self, "Unsupported Calls", msg, QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        #         if reply != QMessageBox.StandardButton.Yes:
        #             return

        #     # Build pipeline from mapped steps
        #     new_pipeline = []
        #     for s in mapped_steps:
        #         # sanitize params to have defaults if None
        #         params = {}
        #         for k, v in s["params"].items():
        #             if v is None:
        #                 # fallback to reasonable defaults from opencv_functions when available
        #                 if k == "ksize":
        #                     params[k] = 3
        #                 elif k in ("sigma", "alpha"):
        #                     params[k] = 1.0
        #                 else:
        #                     params[k] = 0
        #             else:
        #                 params[k] = v
        #         new_pipeline.append({"name": s["name"], "params": params, "enabled": True})

        #     # Apply to self.pipeline
        #     try:
        #         # Build pipeline object from list
        #         self.pipeline.from_dict(new_pipeline)
        #         self.pipeline_editor.refresh_pipeline(self.pipeline.steps)
        #         self.parameter_panel.clear()
        #         # Re-run pipeline
        #         self.process_pipeline_threaded()
        #         self.update_code_panel()  # keep generator in sync
        #         QMessageBox.information(self, "Pipeline Updated", "Pipeline successfully updated from code.")
        #     except Exception as e:
        #         QMessageBox.critical(self, "Pipeline Error", f"Failed to update pipeline: {e}")


        # def on_run_code(self):
        #     """Run the code on the current image without changing the pipeline.
        #     If the code reads `image_path` via cv2.imread(...) we attempt to load that path.
        #     Otherwise 'img' is provided as a copy of self.original_image.
        #     """
        #     if self.original_image is None:
        #         QMessageBox.warning(self, "No Image", "Please open an image first!")
        #         return

        #     code_text = self.code_panel.toPlainText().strip()
        #     if not code_text:
        #         QMessageBox.warning(self, "Empty Code", "No code to run.")
        #         return

        #     # Syntax check before running
        #     try:
        #         compile(code_text, "<string>", "exec")
        #     except SyntaxError as e:
        #         QMessageBox.critical(self, "Syntax Error", f"Syntax error on line {e.lineno}: {e.msg}")
        #         return

        #     # Prepare local namespace safely (best-effort)
        #     local_vars = {"cv2": cv2, "np": np}

        #     # Prefer to let user-specified cv2.imread run if they set a valid path.
        #     # Provide a default 'img' pointing to the currently opened image.
        #     local_vars["img"] = self.original_image.copy()

        #     # If the code sets/depends on 'image_path', let them; otherwise running cv2.imread will probably fail.
        #     # We'll attempt execution and catch exceptions.
        #     try:
        #         exec(code_text, {}, local_vars)
        #     except Exception as e:
        #         QMessageBox.critical(self, "Execution Error", f"Error while running code:\n\n{str(e)}")
        #         return

        #     result_img = local_vars.get("img", None)
        #     if isinstance(result_img, np.ndarray):
        #         self.processed_viewer.display_image(result_img)
        #         self.status_bar.showMessage("Code executed successfully ✅")
        #     else:
        #         QMessageBox.warning(self, "No Output", "Code ran but 'img' variable was not set to an image (numpy.ndarray).")

        # Connect signals
        self.clear_code_btn.clicked.connect(self.on_clear_code)
        self.update_pipeline_btn.clicked.connect(self.on_update_pipeline)
        self.run_code_btn.clicked.connect(self.on_run_code)


        # -------------------------------------------------
        # FINALIZE LAYOUT
        # -------------------------------------------------
        main_splitter.setSizes([350, 800, 450])
        main_layout.addWidget(main_splitter)


        # -------------------------------------------------
        # STATUS BAR
        # -------------------------------------------------
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Ready")

        self.toggle_sync(self.sync_action.isChecked())
        self.update_navigation_buttons()


    def on_clear_code(self):
        """Clear code editor text (does not affect pipeline)."""
        if hasattr(self, "code_panel") and self.code_panel:
            self.code_panel.clear()
            self.status_bar.showMessage("Code editor cleared 🧹")


    def on_update_pipeline(self):
        """Apply edited Python code to update the internal pipeline."""
        code_text = self.code_panel.toPlainText().strip()
        if not code_text:
            QMessageBox.warning(self, "Empty Code", "Please write some OpenCV code first.")
            return

        steps, error = code_to_pipeline(code_text)
        if error:
            QMessageBox.critical(self, "Code Parse Error", error)
            return

        if not steps:
            QMessageBox.information(self, "No Steps Found", "No cv2.* operations were detected.")
            return

        # Apply to pipeline
        self.pipeline.from_dict(steps)
        self.pipeline_editor.refresh_pipeline(self.pipeline.steps)
        self.parameter_panel.clear()

        if self.pipeline.steps:
            self.pipeline_editor.select_step(0)
            self.parameter_panel.set_operation(self.pipeline.steps[0]["name"],
                                            self.pipeline.steps[0]["params"])

        self.process_pipeline_threaded()
        self.update_code_panel()
        self.status_bar.showMessage("Pipeline updated from code ✅")



    def on_run_code(self):
        """Execute current code safely on the loaded image and display result."""
        if self.original_image is None:
            QMessageBox.warning(self, "No Image", "Open an image before running code.")
            return

        code = self.code_panel.toPlainText().strip()
        if not code:
            QMessageBox.warning(self, "Empty Code", "No code to execute.")
            return

        import io, contextlib
        buffer = io.StringIO()
        ns = {"cv2": cv2, "np": np, "img": self.original_image.copy()}
        # inject custom params
        if getattr(self, "custom_param_registry", None):
            for p in self.custom_param_registry.all_params():
                ns[p.name] = self.custom_param_registry.get_value(p.name)

        try:
            with contextlib.redirect_stdout(buffer):
                exec(code, ns)
            output = ns.get("img", None)
            if isinstance(output, np.ndarray):
                self.processed_viewer.display_image(output)
                self.status_bar.showMessage("Code executed successfully ✅")
            else:
                QMessageBox.warning(self, "No Output", "'img' not modified or invalid output.")
        except Exception as e:
            QMessageBox.critical(self, "Execution Error", str(e))
        finally:
            self.output_console.setPlainText(buffer.getvalue() or "✅ Code executed.")

     
    def create_toolbar(self):
        """Create the top toolbar with main actions"""
        toolbar = QToolBar("Main Toolbar")
        toolbar.setMovable(False)
        self.addToolBar(toolbar)

        # Open Image
        open_action = QAction("📁 Open Image", self)
        open_action.triggered.connect(self.open_image)
        toolbar.addAction(open_action)

        toolbar.addSeparator()

        # Save Result
        save_result_action = QAction("💾 Save Result", self)
        save_result_action.triggered.connect(self.save_result)
        toolbar.addAction(save_result_action)

        toolbar.addSeparator()

        # Save/Load Pipeline
        save_pipeline_action = QAction("📄 Save Pipeline", self)
        save_pipeline_action.triggered.connect(self.save_pipeline)
        toolbar.addAction(save_pipeline_action)

        load_pipeline_action = QAction("📂 Load Pipeline", self)
        load_pipeline_action.triggered.connect(self.load_pipeline)
        toolbar.addAction(load_pipeline_action)

        toolbar.addSeparator()

        # 🔗 Sync toggle
        self.sync_action = QAction("🔗 Sync Viewers", self)
        self.sync_action.setCheckable(True)
        self.sync_action.setChecked(True)
        self.sync_action.toggled.connect(self.toggle_sync)
        toolbar.addAction(self.sync_action)

        toolbar.addSeparator()

        # Help
        help_action = QAction("❓ Help", self)
        help_action.triggered.connect(self.show_help)
        toolbar.addAction(help_action)
        
    def show_welcome_screen(self):
        """Display welcome message in the image viewers"""
        welcome_text = "Welcome to Image Processing Studio\n\n" \
                      "Click 'Open Image' to get started\n" \
                      "or 'Load Pipeline' to restore a saved workflow"
        self.original_viewer.show_text(welcome_text)
        self.processed_viewer.show_text("Results will appear here")

    def update_code_panel(self):
        """Generate code using new mapper"""
        from logic.code_mapper import pipeline_to_code
        code_text = pipeline_to_code(self.pipeline.steps, getattr(self, "image_path", None))

        # Build custom param header
        if getattr(self, "custom_param_registry", None):
            header_lines = ["# --- Custom parameters (auto-generated) ---"]
            for p in self.custom_param_registry.all_params():
                val = self.custom_param_registry.get_value(p.name)
                header_lines.append(f"{p.name} = {repr(val)}  # type={p.type}")
            header_lines.append("")  # blank line
            code_text = "\n".join(header_lines) + code_text

        self.code_panel.setPlainText(code_text)

        
    def open_image(self):
        """Open an image file dialog and load the selected image"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Open Image",
            "",
            "Image Files (*.png *.jpg *.jpeg *.bmp *.tiff);;All Files (*)"
        )
        
        if file_path:
            try:
                # Load image with OpenCV
                image = cv2.imread(file_path)
                if image is None:
                    raise ValueError("Failed to load image")
                self.image_path = file_path
                self.original_image = image.copy()
                self.current_image = image.copy()
                
                # Display original image
                self.original_viewer.display_image(self.original_image)
                
                # Process pipeline
                self.process_pipeline_threaded()

                # ✅ refresh code panel now that image path is known
                self.update_code_panel()
                
                self.status_bar.showMessage(f"Loaded: {file_path}")
                
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to open image:\n{str(e)}")
                
    def process_pipeline_threaded(self):
        """Run the image pipeline in background using QThreadPool"""
        if self.original_image is None:
            return

        self.status_bar.showMessage("Processing pipeline in background...")

        worker = PipelineWorker(self.pipeline, self.original_image)
        worker.signals.finished.connect(self.on_pipeline_finished)
        worker.signals.error.connect(lambda e: self.status_bar.showMessage(f"Error: {e}"))

        self.thread_pool.start(worker)

        if self.pipeline.has_errors():
            errors = self.pipeline.log.get_errors()
            msg = "\n".join(f"Step {e['step_index']}: {e['message']}" for e in errors)
            self.status_bar.showMessage(f"⚠️ {len(errors)} error(s) - check log")


    def on_pipeline_finished(self, result):
        """Update UI after threaded processing completes"""
        try:
            result_img, intermediates = result
            self.current_image = result_img
            if self.current_step_index == -1:
                self.processed_viewer.display_image(result_img)
            else:
                self.show_step_result(self.current_step_index)
            self.status_bar.showMessage("Pipeline updated ✅")
        except Exception as e:
            self.status_bar.showMessage(f"Processing error: {e}")

            
    def on_step_selected(self, index):
        """Handle step selection in pipeline editor"""
        if 0 <= index < len(self.pipeline.steps):
            step = self.pipeline.steps[index]
            self.parameter_panel.set_operation(step['name'], step['params'])
            self.current_step_index = index
            self.show_step_result(index)
            self.update_navigation_buttons()
        
    def on_step_added(self, operation_name):
        # Ignore category dividers
        if operation_name.startswith("──"):
            return

        if operation_name not in OPERATIONS:
            QMessageBox.warning(self, "Invalid Operation",
                                f"'{operation_name}' is not a recognized function.")
            return

        # ✅ Use flattened dictionary for params
        op_def = OPERATIONS[operation_name]
        default_params = op_def.get_default_params()

        # Add step to pipeline
        self.pipeline.add_step(operation_name, default_params)
        self.pipeline_editor.refresh_pipeline(self.pipeline.steps)
        self.process_pipeline_threaded()
        self.update_code_panel()

            
    def on_step_removed(self, index):
        """Handle removing a step from the pipeline"""
        self.pipeline.remove_step(index)
        self.pipeline_editor.refresh_pipeline(self.pipeline.steps)
        self.parameter_panel.clear()
        self.current_step_index = -1
        self.process_pipeline_threaded()
        self.update_navigation_buttons()
        self.update_code_panel()
        
    def on_step_toggled(self, index, enabled):
        """Handle enabling/disabling a step"""
        self.pipeline.toggle_step(index, enabled)
        self.process_pipeline_threaded()
        self.update_code_panel()
        
    def on_steps_reordered(self, old_index, new_index):
        """Handle reordering steps in the pipeline"""
        self.pipeline.reorder_step(old_index, new_index)
        self.pipeline_editor.refresh_pipeline(self.pipeline.steps)
        self.process_pipeline_threaded()
        self.update_code_panel()
        
    def on_parameter_changed(self, param_name, value):
        """Handle parameter changes with debounce + incremental update."""
        if getattr(self, "is_updating_from_code", False):
            return

                # If this is a custom param, update registry & trigger reprocess
        if self.custom_param_registry and self.custom_param_registry.has_param(param_name):
            # set registry value
            try:
                self.custom_param_registry.set_value(param_name, value)
            except Exception as e:
                QMessageBox.warning(self, "Invalid parameter value", str(e))
                return

            # --- NEW: bind pipeline step params with same name to this custom param ---
            # This makes those step params resolve to the registry value at runtime.
            # for step in self.pipeline.steps:
            #     # If the operation actually defines this parameter, bind it.
            #     op_def = OPERATIONS.get(step['name'])
            #     if op_def and op_def.get_param(param_name):
            #         current = step['params'].get(param_name)
            #         # If not already a reference string, set it to the param name (resolver accepts 'name' or '$name')
            #         if not (isinstance(current, str) and (current == param_name or current == f"${param_name}")):
            #             step['params'][param_name] = param_name

            # Similar to changing step param: update preview & schedule full pipeline
            if self.original_image is not None:
                # process up to current step if viewing an intermediate
                if 0 <= self.current_step_index < len(self.pipeline.steps):
                    result = self.pipeline.process_until_step(self.original_image, self.current_step_index)
                    self.processed_viewer.display_image(result)
                else:
                    # show final with quick re-run in background
                    self.process_pipeline_threaded()
            self.parameter_update_timer.start(150)
            self.update_code_panel()
            return

        # else it is an operation parameter (existing behavior)
        if 0 <= self.current_step_index < len(self.pipeline.steps):
            self.pipeline.update_step_params(self.current_step_index, {param_name: value})
            if self.original_image is not None:
                result = self.pipeline.process_until_step(self.original_image, self.current_step_index)
                self.processed_viewer.display_image(result)
            self.parameter_update_timer.start(150)
            self.update_code_panel()


    def show_step_result(self, step_index):
        """Display the result after a specific step"""
        if self.original_image is None:
            return
        
        try:
            _, intermediate_results = self.pipeline.process(self.original_image)
            if 0 <= step_index < len(intermediate_results):
                self.processed_viewer.display_image(intermediate_results[step_index])
                step_name = self.pipeline.steps[step_index]['name']
                self.status_bar.showMessage(f"Viewing step {step_index + 1}: {step_name}")
        except Exception as e:
            self.status_bar.showMessage(f"Error displaying step: {str(e)}")
            
    def show_previous_step(self):
        """Navigate to the previous step in the pipeline"""
        if self.current_step_index > 0:
            self.current_step_index -= 1
            self.show_step_result(self.current_step_index)
            self.pipeline_editor.select_step(self.current_step_index)
        elif self.current_step_index == 0:
            # Show original
            self.current_step_index = -1
            self.processed_viewer.display_image(self.original_image)
            self.status_bar.showMessage("Viewing original image")
        self.update_navigation_buttons()
        
    def show_next_step(self):
        """Navigate to the next step in the pipeline"""
        if self.current_step_index < len(self.pipeline.steps) - 1:
            self.current_step_index += 1
            self.show_step_result(self.current_step_index)
            self.pipeline_editor.select_step(self.current_step_index)
        elif self.current_step_index == len(self.pipeline.steps) - 1:
            # Show final result
            self.current_step_index = -1
            self.processed_viewer.display_image(self.current_image)
            self.status_bar.showMessage("Viewing final result")
        self.update_navigation_buttons()
        
    def reset_view(self):
        """Reset view to show final result"""
        self.current_step_index = -1
        if self.current_image is not None:
            self.processed_viewer.display_image(self.current_image)
            self.status_bar.showMessage("Viewing final result")
        self.update_navigation_buttons()
        
    def update_navigation_buttons(self):
        """Enable/disable navigation buttons based on current state"""
        has_steps = len(self.pipeline.steps) > 0
        self.prev_btn.setEnabled(self.current_step_index >= 0)
        self.next_btn.setEnabled(has_steps and self.current_step_index < len(self.pipeline.steps) - 1)
        self.reset_btn.setEnabled(has_steps and self.current_step_index != -1)
        
    def save_result(self):
        """Save the processed image to disk"""
        if self.current_image is None:
            QMessageBox.warning(self, "No Image", "No processed image to save")
            return
        
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Save Processed Image",
            "",
            "PNG Image (*.png);;JPEG Image (*.jpg);;BMP Image (*.bmp);;All Files (*)"
        )
        
        if file_path:
            try:
                cv2.imwrite(file_path, self.current_image)
                self.status_bar.showMessage(f"Saved: {file_path}")
                QMessageBox.information(self, "Success", "Image saved successfully!")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to save image:\n{str(e)}")
                
    def save_pipeline(self):
        """Save the current pipeline configuration to JSON"""
        if len(self.pipeline.steps) == 0:
            QMessageBox.warning(self, "Empty Pipeline", "No pipeline to save")
            return
        
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Save Pipeline",
            "",
            "JSON Files (*.json);;All Files (*)"
        )
        
        if file_path:
            try:
                with open(file_path, 'w') as f:
                    data = {
                        "pipeline": self.pipeline.to_dict(),
                        "custom_params": self.custom_param_registry.to_dict()
                    }
                    json.dump(data, f, indent=2)
                self.status_bar.showMessage(f"Pipeline saved: {file_path}")
                QMessageBox.information(self, "Success", "Pipeline saved successfully!")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to save pipeline:\n{str(e)}")
                
    def load_pipeline(self):
        """Load a pipeline configuration from JSON"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Load Pipeline",
            "",
            "JSON Files (*.json);;All Files (*)"
        )
        
        if file_path:
            try:
                with open(file_path, 'r') as f:
                    pipeline_data = json.load(f)
                
                self.pipeline.from_dict(pipeline_data)
                self.pipeline_editor.refresh_pipeline(self.pipeline.steps)
                self.parameter_panel.clear()
                self.current_step_index = -1
                self.update_code_panel()
                
                if self.original_image is not None:
                    self.process_pipeline_threaded()
                
                self.status_bar.showMessage(f"Pipeline loaded: {file_path}")
                QMessageBox.information(self, "Success", "Pipeline loaded successfully!")
                
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to load pipeline:\n{str(e)}")
                
    def show_help(self):
        """Display help information"""
        help_text = """
        <h2>Image Processing Studio - Quick Guide</h2>
        
        <h3>Getting Started:</h3>
        <ol>
            <li><b>Open Image</b>: Load an image to process</li>
            <li><b>Add Operations</b>: Use the left panel to add processing steps</li>
            <li><b>Adjust Parameters</b>: Select a step and modify parameters in the right panel</li>
            <li><b>Navigate Steps</b>: Use Previous/Next buttons to view intermediate results</li>
            <li><b>Save</b>: Save your processed image or pipeline configuration</li>
        </ol>
        
        <h3>Features:</h3>
        <ul>
            <li>Real-time parameter adjustment with instant preview</li>
            <li>Reorder, enable/disable, or remove pipeline steps</li>
            <li>Save and load pipeline configurations</li>
            <li>View results after each processing step</li>
        </ul>
        
        <h3>Tips:</h3>
        <ul>
            <li>Click on a step in the pipeline to view and edit its parameters</li>
            <li>Use the checkbox next to each step to temporarily disable it</li>
            <li>Drag steps to reorder them in the pipeline</li>
        </ul>
        """
        
        QMessageBox.about(self, "Help", help_text)

    
    # ---------- Viewer Synchronization ----------

    def link_viewers(self):
        """Synchronize zoom, rotation, and pan between viewers."""
        # Disconnect existing connections first (if toggling sync)
        try:
            self.original_viewer.zoom_changed.disconnect()
            self.processed_viewer.zoom_changed.disconnect()
            self.original_viewer.rotation_changed.disconnect()
            self.processed_viewer.rotation_changed.disconnect()
            self.original_viewer.pan_changed.disconnect()
            self.processed_viewer.pan_changed.disconnect()
        except Exception:
            pass

        # Zoom: when source changes, copy scale and center on same scene point
        self.original_viewer.zoom_changed.connect(
            lambda z, anchor: self.precise_sync_zoom(self.original_viewer, self.processed_viewer, anchor)
        )
        self.processed_viewer.zoom_changed.connect(
            lambda z, anchor: self.precise_sync_zoom(self.processed_viewer, self.original_viewer, anchor)
        )

        # Rotation: keep as-is
        self.original_viewer.rotation_changed.connect(
            lambda a: self.sync_rotation(self.processed_viewer, a)
        )
        self.processed_viewer.rotation_changed.connect(
            lambda a: self.sync_rotation(self.original_viewer, a)
        )

        # Pan: use scene-center mapping to avoid scrollbar-range mismatches
        self.original_viewer.pan_changed.connect(
            lambda dx, dy: self.sync_by_center(self.original_viewer, self.processed_viewer)
        )
        self.processed_viewer.pan_changed.connect(
            lambda dx, dy: self.sync_by_center(self.processed_viewer, self.original_viewer)
        )

    def precise_sync_zoom(self, src_viewer, dst_viewer, anchor=None):
        """
        Synchronize zoom from src to dst precisely by:
        1. Using the provided scene anchor (mouse focus point) if available,
            else falling back to the src viewport center.
        2. Setting dst's scale to match src.
        3. Centering dst on the same scene coordinate.
        """
        # --- Early exits ---
        if dst_viewer.pixmap_item is None or src_viewer.pixmap_item is None:
            return
        if dst_viewer._ignore_sync:
            return

        dst_viewer._ignore_sync = True

        # --- Determine anchor point ---
        if anchor is None:
            # Use the center of the source viewport if no anchor provided
            viewport_center = src_viewer.view.viewport().rect().center()
            anchor = src_viewer.view.mapToScene(viewport_center)

        # --- Apply same scale ---
        dst_viewer.view.resetTransform()
        dst_viewer.view.scale(src_viewer.scale_factor, src_viewer.scale_factor)
        dst_viewer.scale_factor = src_viewer.scale_factor

        # --- Center destination on the same scene anchor ---
        dst_viewer.view.centerOn(anchor)

        # --- Update info & unlock ---
        dst_viewer.update_info()
        dst_viewer._ignore_sync = False


    def sync_rotation(self, target_viewer, angle):
        if target_viewer.pixmap_item is None:
            return
        transform = QTransform()
        transform.rotate(angle)
        target_viewer.view.setTransform(transform)
        target_viewer.rotation_angle = angle
        target_viewer.update_info()

    def sync_by_center(self, src_viewer, dst_viewer):
        """
        Synchronize panning by mapping the source viewport center into scene
        coordinates and centering the destination on that same scene coordinate.
        This is robust to differences in scroll ranges / viewports.
        """
        if dst_viewer.pixmap_item is None or src_viewer.pixmap_item is None:
            return

        if dst_viewer._ignore_sync:
            return

        dst_viewer._ignore_sync = True

        src_viewport_center = src_viewer.view.viewport().rect().center()
        scene_center = src_viewer.view.mapToScene(src_viewport_center)

        # Ensure dst has same scale applied first (if needed)
        # If scales differ, centering will still align the same scene coordinate.
        dst_viewer.view.centerOn(scene_center)

        dst_viewer.update_info()
        dst_viewer._ignore_sync = False

    def toggle_sync(self, enabled):
        """Enable or disable synchronization dynamically"""
        self.sync_enabled = enabled
        if enabled:
            self.link_viewers()
            self.status_bar.showMessage("Viewers synchronized ✅")
        else:
            # Disconnect all sync signals safely
            try:
                self.original_viewer.zoom_changed.disconnect()
                self.processed_viewer.zoom_changed.disconnect()
                self.original_viewer.rotation_changed.disconnect()
                self.processed_viewer.rotation_changed.disconnect()
                self.original_viewer.pan_changed.disconnect()
                self.processed_viewer.pan_changed.disconnect()
            except Exception:
                pass
            self.status_bar.showMessage("Viewers independent ❌")

    def equal_fit(self, scale_value):
        """Ensure both viewers have equal fit after image load"""
        if self.original_viewer.pixmap_item and self.processed_viewer.pixmap_item:
            for viewer in (self.original_viewer, self.processed_viewer):
                viewer.view.resetTransform()
                viewer.view.scale(scale_value, scale_value)
                viewer.scale_factor = scale_value
                # center them on the scene center so both start aligned
                viewer.view.centerOn(viewer.scene.sceneRect().center())
                viewer.update_info()