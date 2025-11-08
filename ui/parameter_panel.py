"""
ui/parameter_panel.py - Auto-generates UI from parameter metadata
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QSlider, QSpinBox, QDoubleSpinBox, QCheckBox,QScrollArea, QFrame, 
    QGroupBox, QDialog, QFormLayout, QLineEdit, QComboBox, QDialogButtonBox, QMessageBox, QPushButton
)
from PyQt6.QtCore import Qt, pyqtSignal
from core.opencv_operations import OPERATIONS
from core.param_types import Param
from core.custom_params import CustomParamRegistry


class AddCustomParamDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Add Custom Parameter")
        self.setMinimumWidth(380)
        layout = QFormLayout(self)

        self.name_input = QLineEdit()
        self.type_combo = QComboBox()
        self.type_combo.addItems(["int", "float", "bool", "enum"])
        self.min_input = QLineEdit()
        self.max_input = QLineEdit()
        self.default_input = QLineEdit()
        self.step_input = QLineEdit()
        self.choices_input = QLineEdit()
        layout.addRow("Name", self.name_input)
        layout.addRow("Type", self.type_combo)
        layout.addRow("Min (optional)", self.min_input)
        layout.addRow("Max (optional)", self.max_input)
        layout.addRow("Default", self.default_input)
        layout.addRow("Step (optional)", self.step_input)
        layout.addRow("Choices (comma separated, for enum)", self.choices_input)

        self.buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        layout.addRow(self.buttons)

    def get_values(self):
        name = self.name_input.text().strip()
        typ = self.type_combo.currentText()
        def_raw = self.default_input.text().strip()
        # Parser helpers
        def _to_num(s):
            try:
                if '.' in s: return float(s)
                return int(s)
            except:
                return None
        minv = _to_num(self.min_input.text().strip()) if self.min_input.text().strip() else None
        maxv = _to_num(self.max_input.text().strip()) if self.max_input.text().strip() else None
        step = _to_num(self.step_input.text().strip()) if self.step_input.text().strip() else None
        if typ == "bool":
            default = def_raw.lower() in ("1","true","yes","on")
        elif typ == "int":
            default = int(def_raw) if def_raw else (minv if minv is not None else 0)
        elif typ == "float":
            default = float(def_raw) if def_raw else (minv if minv is not None else 0.0)
        else:  # enum
            default = def_raw
        choices = None
        if typ == "enum" and self.choices_input.text().strip():
            choices = [s.strip() for s in self.choices_input.text().split(",") if s.strip()]
        return {
            "name": name,
            "type": typ,
            "min": minv,
            "max": maxv,
            "default": default,
            "step": step or (1 if typ=="int" else 0.1),
            "choices": choices
        }
    

class ParameterPanel(QWidget):
    """
    Dynamic parameter panel that auto-builds UI from OperationDef metadata.
    
    Features:
    - Automatically generates appropriate widgets (slider, spinbox, checkbox)
    - Respects min/max/step constraints from Param definitions
    - Shows parameter descriptions and labels
    - Validates input values
    """
    
    parameter_changed = pyqtSignal(str, object)  # (param_name, value)
    
    def __init__(self, custom_registry=None):
        super().__init__()
        self.setMinimumWidth(300)
        self.current_operation = None
        self.param_widgets = {}
        self.custom_registry = custom_registry
        self.init_ui()
    
    def init_ui(self):
        """Initialize the parameter panel UI"""
        layout = QVBoxLayout()
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)
        
        # Title
        self.title_label = QLabel("Parameters")
        self.title_label.setStyleSheet("font-size: 14pt; font-weight: bold; color: #333;")
        layout.addWidget(self.title_label)
        
        # Operation info
        self.operation_label = QLabel("No operation selected")
        self.operation_label.setStyleSheet("color: gray; font-style: italic; padding: 5px;")
        layout.addWidget(self.operation_label)
        
        # Documentation link (if available)
        self.doc_label = QLabel("")
        self.doc_label.setStyleSheet("color: #0066cc; font-size: 9pt; padding: 2px;")
        self.doc_label.setOpenExternalLinks(True)
        self.doc_label.setVisible(False)
        layout.addWidget(self.doc_label)
        
        # Separator
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setFrameShadow(QFrame.Shadow.Sunken)
        layout.addWidget(line)
        
        # Scroll area for parameters
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        scroll_area.setStyleSheet("QScrollArea { border: none; background: transparent; }")
        
        self.params_container = QWidget()
        self.params_layout = QVBoxLayout(self.params_container)
        self.params_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.params_layout.setSpacing(15)
        
        scroll_area.setWidget(self.params_container)
        layout.addWidget(scroll_area)

        # --- Custom parameter controls ---
        custom_header_layout = QHBoxLayout()
        custom_label = QLabel("Custom Parameters")
        custom_label.setStyleSheet("font-weight:bold;")
        custom_header_layout.addWidget(custom_label)
        custom_header_layout.addStretch()
        self.add_custom_btn = QPushButton("＋ Add Custom")
        self.add_custom_btn.setFixedWidth(110)
        custom_header_layout.addWidget(self.add_custom_btn)
        layout.addLayout(custom_header_layout)

        # Container for custom params (vertical)
        self.custom_params_container = QWidget()
        self.custom_params_layout = QVBoxLayout(self.custom_params_container)
        self.custom_params_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        layout.addWidget(self.custom_params_container)

        # Connect add button
        self.add_custom_btn.clicked.connect(self._on_add_custom_clicked)
        
        self.setLayout(layout)
    
    def set_operation(self, operation_name: str, current_params: dict):
        """Set the operation and display its parameters"""
        self.current_operation = operation_name
        self.operation_label.setText(f"<b>{operation_name}</b>")
        
        # Clear existing widgets
        self.clear_params()
        
        if operation_name not in OPERATIONS:
            self.operation_label.setText(f"Unknown operation: {operation_name}")
            return
        
        op_def = OPERATIONS[operation_name]
        
        # Show description
        if op_def.description:
            desc_label = QLabel(op_def.description)
            desc_label.setWordWrap(True)
            desc_label.setStyleSheet("color: #666; font-size: 10pt; padding: 5px; background: #f5f5f5; border-radius: 4px;")
            self.params_layout.addWidget(desc_label)
        
        # Show documentation link
        if op_def.opencv_doc:
            self.doc_label.setText(f'<a href="{op_def.opencv_doc}">📚 OpenCV Documentation</a>')
            self.doc_label.setVisible(True)
        else:
            self.doc_label.setVisible(False)
        
        # Create parameter widgets
        if not op_def.params:
            no_params_label = QLabel("No parameters for this operation")
            no_params_label.setStyleSheet("color: #999; font-style: italic; padding: 10px;")
            self.params_layout.addWidget(no_params_label)
        else:
            for param in op_def.params:
                # Resolve if current value is a custom param reference (string)
                val = current_params.get(param.name, param.default)
                if isinstance(val, str) and self.custom_registry and self.custom_registry.has_param(val):
                    val = self.custom_registry.get_value(val)
                self.add_parameter_widget(param, val)
    
    def clear_params(self):
        """Clear all parameter widgets"""
        while self.params_layout.count():
            child = self.params_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()
        self.param_widgets.clear()
    
    def clear(self):
        """Clear the entire panel"""
        self.current_operation = None
        self.operation_label.setText("No operation selected")
        self.doc_label.setVisible(False)
        self.clear_params()
    
    def add_parameter_widget(self, param: Param, current_value):
        """Create and add appropriate widget for a parameter"""
        group = QGroupBox(param.label)
        group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 1px solid #ddd;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
        """)
        
        layout = QVBoxLayout()
        layout.setSpacing(8)
        
        # Description
        if param.description:
            desc_label = QLabel(param.description)
            desc_label.setWordWrap(True)
            desc_label.setStyleSheet("color: #666; font-size: 9pt; font-weight: normal;")
            layout.addWidget(desc_label)
        
        # Create widget based on type
        if param.type == "int":
            widget = self._create_int_widget(param, current_value)
        elif param.type == "float":
            widget = self._create_float_widget(param, current_value)
        elif param.type == "bool":
            widget = self._create_bool_widget(param, current_value)
        elif param.type == "enum":
            widget = self._create_enum_widget(param, current_value)
        else:
            widget = QLabel(f"Unsupported type: {param.type}")
        
        layout.addWidget(widget)
        
        # Range info (for numeric types)
        if param.type in ("int", "float") and param.min is not None and param.max is not None:
            range_label = QLabel(f"Range: {param.min} – {param.max}")
            range_label.setStyleSheet("color: #999; font-size: 8pt; font-weight: normal;")
            layout.addWidget(range_label)
        
        group.setLayout(layout)
        self.params_layout.addWidget(group)
    
    def _create_int_widget(self, param: Param, current_value) -> QWidget:
        """Create integer parameter widget (slider + spinbox)"""
        container = QWidget()
        layout = QHBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        
        slider = QSlider(Qt.Orientation.Horizontal)
        slider.setMinimum(param.min if param.min is not None else 0)
        slider.setMaximum(param.max if param.max is not None else 100)
        slider.setValue(current_value if current_value is not None else param.default)
        slider.setSingleStep(param.step if param.step else 1)
        
        spinbox = QSpinBox()
        spinbox.setMinimum(param.min if param.min is not None else 0)
        spinbox.setMaximum(param.max if param.max is not None else 100)
        spinbox.setValue(current_value if current_value is not None else param.default)
        spinbox.setSingleStep(param.step if param.step else 1)
        spinbox.setMinimumWidth(80)
        
        # Connect signals
        slider.valueChanged.connect(spinbox.setValue)
        spinbox.valueChanged.connect(slider.setValue)
        spinbox.valueChanged.connect(
            lambda v: self.parameter_changed.emit(param.name, v)
        )
        
        layout.addWidget(slider, 3)
        layout.addWidget(spinbox, 1)
        
        self.param_widgets[param.name] = spinbox
        return container
    
    def _create_float_widget(self, param: Param, current_value) -> QWidget:
        """Create float parameter widget (slider + double spinbox)"""
        container = QWidget()
        layout = QHBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Scale slider to work with integers
        slider_scale = 10 if param.step >= 0.1 else 100
        
        slider = QSlider(Qt.Orientation.Horizontal)
        slider.setMinimum(int((param.min if param.min is not None else 0) * slider_scale))
        slider.setMaximum(int((param.max if param.max is not None else 10) * slider_scale))
        slider.setValue(int((current_value if current_value is not None else param.default) * slider_scale))
        
        spinbox = QDoubleSpinBox()
        spinbox.setMinimum(param.min if param.min is not None else 0.0)
        spinbox.setMaximum(param.max if param.max is not None else 10.0)
        spinbox.setValue(current_value if current_value is not None else param.default)
        spinbox.setSingleStep(param.step if param.step else 0.1)
        spinbox.setDecimals(2 if param.step < 0.1 else 1)
        spinbox.setMinimumWidth(80)
        
        # Connect signals
        slider.valueChanged.connect(
            lambda v: spinbox.setValue(v / slider_scale)
        )
        spinbox.valueChanged.connect(
            lambda v: slider.setValue(int(v * slider_scale))
        )
        spinbox.valueChanged.connect(
            lambda v: self.parameter_changed.emit(param.name, v)
        )
        
        layout.addWidget(slider, 3)
        layout.addWidget(spinbox, 1)
        
        self.param_widgets[param.name] = spinbox
        return container
    
    def _create_bool_widget(self, param: Param, current_value) -> QWidget:
        """Create boolean parameter widget (checkbox)"""
        checkbox = QCheckBox("Enable" if not param.label else param.label)
        checkbox.setChecked(current_value if current_value is not None else param.default)
        checkbox.stateChanged.connect(
            lambda state: self.parameter_changed.emit(param.name, state == Qt.CheckState.Checked)
        )
        
        self.param_widgets[param.name] = checkbox
        return checkbox
    
    def _create_enum_widget(self, param: Param, current_value) -> QWidget:
        """Create enum parameter widget (combobox)"""
        from PyQt6.QtWidgets import QComboBox
        
        combobox = QComboBox()
        if param.choices:
            combobox.addItems([str(c) for c in param.choices])
            if current_value in param.choices:
                combobox.setCurrentText(str(current_value))
        
        combobox.currentTextChanged.connect(
            lambda text: self.parameter_changed.emit(param.name, text)
        )
        
        self.param_widgets[param.name] = combobox
        return combobox
    
    def get_parameter_value(self, param_name: str):
        """Get the current value of a parameter"""
        if param_name in self.param_widgets:
            widget = self.param_widgets[param_name]
            if isinstance(widget, (QSpinBox, QDoubleSpinBox)):
                return widget.value()
            elif isinstance(widget, QCheckBox):
                return widget.isChecked()
            elif hasattr(widget, 'currentText'):
                return widget.currentText()
        return None
    
    def set_custom_registry(self, registry):
        """Attach a CustomParamRegistry so we can show custom params"""
        self.custom_registry = registry
        # build existing custom UI
        self.refresh_custom_params()

    def _on_add_custom_clicked(self):
        """Handle Add Custom button click — open dialog, add parameter."""
        dlg = AddCustomParamDialog(self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return

        values = dlg.get_values()
        if not values["name"]:
            QMessageBox.warning(self, "Invalid", "Parameter must have a name")
            return

        # Build Param object
        from core.param_types import Param
        param = Param(
            name=values["name"],
            type=values["type"],
            min=values.get("min"),
            max=values.get("max"),
            default=values.get("default"),
            step=values.get("step", 1),
            label=None,
            description="",
            choices=values.get("choices")
        )

        if not getattr(self, "custom_registry", None):
            QMessageBox.critical(self, "Error", "Custom parameter registry not set.")
            return

        try:
            self.custom_registry.add_param(param)
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))
            return

        # Refresh the UI
        self.refresh_custom_params()

        # Emit signal so MainWindow knows parameter changed
        self.parameter_changed.emit(param.name, self.custom_registry.get_value(param.name))

    def refresh_custom_params(self):
        # clear existing custom widgets
        while self.custom_params_layout.count():
            child = self.custom_params_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

        if not self.custom_registry:
            return

        for param in self.custom_registry.all_params():
            # reuse add_parameter_widget to create UI for custom param:
            # add_parameter_widget adds the group to self.params_layout;
            # we want it in custom_params_layout, so we'll copy logic with slight change:
            group = self._make_group_for_param(param, self.custom_registry.get_value(param.name))
            self.custom_params_layout.addWidget(group)

    def _make_group_for_param(self, param, current_value):
        """Used internally to create a groupbox widget for custom params.
           This follows same visual style as add_parameter_widget."""
        from PyQt6.QtWidgets import QGroupBox
        group = QGroupBox(param.label)
        layout = QVBoxLayout()
        if param.description:
            desc_label = QLabel(param.description)
            desc_label.setWordWrap(True)
            desc_label.setStyleSheet("color: #666; font-size: 9pt;")
            layout.addWidget(desc_label)

        # create widget with existing helpers but we need it to return widget not add to params_layout
        if param.type == "int":
            w = self._create_int_widget(param, current_value)
        elif param.type == "float":
            w = self._create_float_widget(param, current_value)
        elif param.type == "bool":
            w = self._create_bool_widget(param, current_value)
        elif param.type == "enum":
            w = self._create_enum_widget(param, current_value)
        else:
            w = QLabel(f"Unsupported type: {param.type}")

        layout.addWidget(w)
        if param.type in ("int", "float") and param.min is not None and param.max is not None:
            range_label = QLabel(f"Range: {param.min} – {param.max}")
            range_label.setStyleSheet("color: #999; font-size: 8pt;")
            layout.addWidget(range_label)

        group.setLayout(layout)
        return group
