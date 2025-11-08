"""
Pipeline Editor - Left sidebar for managing processing steps
"""

from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
                             QListWidget, QListWidgetItem, QComboBox, QLabel,
                             QCheckBox, QFrame)
from PyQt6.QtCore import Qt, pyqtSignal
from core.opencv_operations import OPERATIONS, CATEGORIES


class PipelineStepItem(QWidget):
    """Custom widget for displaying a pipeline step with checkbox"""
    
    toggled = pyqtSignal(bool)
    
    def __init__(self, step_name, enabled=True):
        super().__init__()
        layout = QHBoxLayout()
        layout.setContentsMargins(5, 2, 5, 2)
        
        self.checkbox = QCheckBox()
        self.checkbox.setChecked(enabled)
        self.checkbox.stateChanged.connect(lambda: self.toggled.emit(self.checkbox.isChecked()))
        
        self.label = QLabel(step_name)
        
        layout.addWidget(self.checkbox)
        layout.addWidget(self.label)
        layout.addStretch()
        
        self.setLayout(layout)


class PipelineEditor(QWidget):
    """Widget for editing the image processing pipeline"""
    
    step_selected = pyqtSignal(int)
    step_added = pyqtSignal(str)
    step_removed = pyqtSignal(int)
    step_toggled = pyqtSignal(int, bool)
    steps_reordered = pyqtSignal(int, int)
    
    def __init__(self):
        super().__init__()
        self.setMinimumWidth(250)
        self.init_ui()
        
    def init_ui(self):
        """Initialize the pipeline editor UI"""
        layout = QVBoxLayout()
        layout.setContentsMargins(10, 10, 10, 10)
        
        # Title
        title = QLabel("Processing Pipeline")
        title.setStyleSheet("font-size: 14pt; font-weight: bold;")
        layout.addWidget(title)
        
        # Add operation section
        add_layout = QVBoxLayout()
        add_label = QLabel("Add Operation:")
        # Populate operations grouped by category
        self.operation_combo = QComboBox()
        self.operation_combo.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)

        for category, ops in CATEGORIES.items():
            # Add a visual separator label for the category
            self.operation_combo.addItem(f"── {category} ──")
            self.operation_combo.model().item(self.operation_combo.count() - 1).setEnabled(False)
            # Add actual operations under it
            for op_name in sorted(ops):
                self.operation_combo.addItem(op_name)

        self.add_btn = QPushButton("➕ Add Step")
        self.add_btn.clicked.connect(self.add_step)
        
        add_layout.addWidget(add_label)
        add_layout.addWidget(self.operation_combo)
        add_layout.addWidget(self.add_btn)
        layout.addLayout(add_layout)
        
        # Separator
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setFrameShadow(QFrame.Shadow.Sunken)
        layout.addWidget(line)
        
        # Pipeline steps list
        steps_label = QLabel("Current Steps:")
        layout.addWidget(steps_label)
        
        self.steps_list = QListWidget()
        self.steps_list.setDragDropMode(QListWidget.DragDropMode.InternalMove)
        self.steps_list.currentRowChanged.connect(self.on_step_selected)
        self.steps_list.model().rowsMoved.connect(self.on_rows_moved)
        layout.addWidget(self.steps_list)
        
        # Control buttons
        btn_layout = QHBoxLayout()
        self.remove_btn = QPushButton("🗑 Remove")
        self.move_up_btn = QPushButton("⬆")
        self.move_down_btn = QPushButton("⬇")
        
        self.remove_btn.clicked.connect(self.remove_step)
        self.move_up_btn.clicked.connect(self.move_step_up)
        self.move_down_btn.clicked.connect(self.move_step_down)
        
        btn_layout.addWidget(self.remove_btn)
        btn_layout.addWidget(self.move_up_btn)
        btn_layout.addWidget(self.move_down_btn)
        layout.addLayout(btn_layout)
        
        # Info label
        self.info_label = QLabel("No steps in pipeline")
        self.info_label.setStyleSheet("color: gray; font-style: italic;")
        layout.addWidget(self.info_label)
        
        layout.addStretch()
        self.setLayout(layout)
        
        self.update_buttons()
        
    def add_step(self):
        """Add a new step to the pipeline"""
        operation = self.operation_combo.currentText()
        self.step_added.emit(operation)
        
    def remove_step(self):
        """Remove the selected step from the pipeline"""
        current_row = self.steps_list.currentRow()
        if current_row >= 0:
            self.step_removed.emit(current_row)
            
    def move_step_up(self):
        """Move the selected step up in the pipeline"""
        current_row = self.steps_list.currentRow()
        if current_row > 0:
            self.steps_reordered.emit(current_row, current_row - 1)
            self.steps_list.setCurrentRow(current_row - 1)
            
    def move_step_down(self):
        """Move the selected step down in the pipeline"""
        current_row = self.steps_list.currentRow()
        if current_row >= 0 and current_row < self.steps_list.count() - 1:
            self.steps_reordered.emit(current_row, current_row + 1)
            self.steps_list.setCurrentRow(current_row + 1)
            
    def on_step_selected(self, row):
        """Handle step selection in the list"""
        if row >= 0:
            self.step_selected.emit(row)
        self.update_buttons()
        
    def on_rows_moved(self, parent, start, end, destination, row):
        """Handle drag-and-drop reordering"""
        # Calculate new position
        if row > start:
            new_pos = row - 1
        else:
            new_pos = row
        self.steps_reordered.emit(start, new_pos)
        
    def refresh_pipeline(self, steps):
        """Refresh the displayed pipeline steps"""
        self.steps_list.clear()
        
        for i, step in enumerate(steps):
            item = QListWidgetItem(self.steps_list)
            step_widget = PipelineStepItem(step['name'], step.get('enabled', True))
            step_widget.toggled.connect(lambda enabled, idx=i: self.step_toggled.emit(idx, enabled))
            
            item.setSizeHint(step_widget.sizeHint())
            self.steps_list.addItem(item)
            self.steps_list.setItemWidget(item, step_widget)
        
        # Update info label
        if len(steps) == 0:
            self.info_label.setText("No steps in pipeline")
        else:
            self.info_label.setText(f"{len(steps)} step(s) in pipeline")
        
        self.update_buttons()
        
    def select_step(self, index):
        """Programmatically select a step"""
        if 0 <= index < self.steps_list.count():
            self.steps_list.setCurrentRow(index)
            
    def update_buttons(self):
        """Update button enabled states based on selection"""
        current_row = self.steps_list.currentRow()
        has_selection = current_row >= 0
        
        self.remove_btn.setEnabled(has_selection)
        self.move_up_btn.setEnabled(has_selection and current_row > 0)
        self.move_down_btn.setEnabled(
            has_selection and current_row < self.steps_list.count() - 1
        )