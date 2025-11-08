"""
High-Resolution Image Viewer with Zoom, Pan, Rotate, and Sync Support
"""

from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QGraphicsView, QGraphicsScene, QGraphicsPixmapItem
from PyQt6.QtCore import Qt, QPointF, pyqtSignal, QRectF
from PyQt6.QtGui import QImage, QPixmap, QTransform, QWheelEvent, QPainter
import cv2
import numpy as np


class ImageViewer(QWidget):
    """Viewer supporting fit-to-view, zoom, pan, rotate, and sync"""

    zoom_changed = pyqtSignal(float, QPointF) 
    rotation_changed = pyqtSignal(float)
    pan_changed = pyqtSignal(float, float)
    fit_completed = pyqtSignal(float)   # 🔹 new signal when initial fit done

    def __init__(self, title="Image"):
        super().__init__()
        self.title = title
        self.current_image = None
        self.scale_factor = 1.0
        self.rotation_angle = 0
        self.last_mouse_pos = None
        self._ignore_sync = False
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(5, 5, 5, 5)

        self.title_label = QLabel(self.title)
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.title_label.setStyleSheet("font-weight: bold; padding: 5px;")
        layout.addWidget(self.title_label)

        self.scene = QGraphicsScene()
        self.view = QGraphicsView(self.scene)
        self.view.setTransformationAnchor(QGraphicsView.ViewportAnchor.NoAnchor)
        self.view.setResizeAnchor(QGraphicsView.ViewportAnchor.NoAnchor)
        self.view.setRenderHints(
            QPainter.RenderHint.Antialiasing |
            QPainter.RenderHint.SmoothPixmapTransform 
        )
        self.view.setViewportUpdateMode(QGraphicsView.ViewportUpdateMode.FullViewportUpdate)
        self.view.setOptimizationFlag(QGraphicsView.OptimizationFlag.DontSavePainterState, True)
        self.view.setOptimizationFlag(QGraphicsView.OptimizationFlag.DontAdjustForAntialiasing, False)
        self.view.setRenderHint(self.view.renderHints())
        # self.view.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.view.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        layout.addWidget(self.view)

        self.info_label = QLabel("")
        self.info_label.setStyleSheet("color: gray; font-size: 9pt; padding: 3px;")
        self.info_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.info_label)

        self.setLayout(layout)
        self.pixmap_item = None
        self.view.viewport().installEventFilter(self)

    # ---------- Image Display ----------

    def display_image(self, image):
        """Display image and fit both viewers equally"""
        if image is None:
            self.show_text("No image")
            return

        try:
            if len(image.shape) == 3:
                rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            else:
                rgb_image = cv2.cvtColor(image, cv2.COLOR_GRAY2RGB)

            h, w, _ = rgb_image.shape
            bytes_per_line = 3 * w
            q_image = QImage(rgb_image.data, w, h, bytes_per_line, QImage.Format.Format_RGB888)

            pixmap = QPixmap.fromImage(q_image)
            self.scene.clear()
            self.pixmap_item = QGraphicsPixmapItem(pixmap)
            self.scene.addItem(self.pixmap_item)
            self.scene.setSceneRect(QRectF(pixmap.rect()))

            self.current_image = image
            self.rotation_angle = 0

            # Fit image initially
            self.view.resetTransform()
            self.view.fitInView(self.pixmap_item, Qt.AspectRatioMode.KeepAspectRatio)
            self.scale_factor = self._get_current_scale()
            self.update_info()

            # 🔹 Emit signal with the computed fit scale for sync
            center_anchor = self.view.mapToScene(self.view.viewport().rect().center())
            self.zoom_changed.emit(self.scale_factor, center_anchor)


        except Exception as e:
            self.show_text(f"Error displaying image:\n{str(e)}")

    def _get_current_scale(self):
        m = self.view.transform()
        return (m.m11() + m.m22()) / 2.0

    # ---------- Interactions ----------

    def wheelEvent(self, event: QWheelEvent):
        """Pixel-accurate zoom: the point under the cursor stays fixed on screen."""
        if self.pixmap_item is None:
            return

        # Scene position of the mouse BEFORE zoom
        cursor_view_pos = event.position().toPoint()
        scene_pos_before = self.view.mapToScene(cursor_view_pos)

        # Compute zoom step
        delta = event.angleDelta().y()
        if delta == 0:
            return

        # Choose zoom speed — tweak 0.0015 for desired smoothness
        zoom_speed = 0.0008
        zoom_factor = 1 + (delta * zoom_speed)
        if zoom_factor <= 0:
            return

        # Compute absolute new scale
        new_scale = self.scale_factor * zoom_factor
        MIN_ZOOM, MAX_ZOOM = 0.05, 20.0
        new_scale = max(MIN_ZOOM, min(MAX_ZOOM, new_scale))

        # Reset transform completely (removes cumulative float errors)
        self.view.resetTransform()
        self.view.scale(new_scale, new_scale)

        # Scene position of the mouse AFTER zoom (with new transform)
        scene_pos_after = self.view.mapToScene(cursor_view_pos)

        # Difference between where it was and where it moved
        offset = scene_pos_after - scene_pos_before

        # Translate view to keep the scene point under cursor fixed
        self.view.translate(offset.x(), offset.y())

        # Store new scale and update info
        self.scale_factor = new_scale
        self.update_info()

        # Emit zoom event with the anchored point for syncing
        self.zoom_changed.emit(self.scale_factor, scene_pos_before)
        event.accept()


    def mouseDoubleClickEvent(self, event):
        if self.pixmap_item is not None:
            self.view.resetTransform()
            self.view.fitInView(self.pixmap_item, Qt.AspectRatioMode.KeepAspectRatio)
            self.scale_factor = self._get_current_scale()
            self.rotation_angle = 0
            self.update_info()
            center_anchor = self.view.mapToScene(self.view.viewport().rect().center())
            self.zoom_changed.emit(self.scale_factor, center_anchor)
            center_anchor = self.view.mapToScene(self.view.viewport().rect().center())
            self.zoom_changed.emit(self.scale_factor, center_anchor)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_R:
            self.rotate(90)
        elif event.key() == Qt.Key.Key_L:
            self.rotate(-90)
        else:
            super().keyPressEvent(event)

    def rotate(self, angle):
        if self.pixmap_item is None:
            return
        self.rotation_angle = (self.rotation_angle + angle) % 360
        transform = QTransform()
        transform.rotate(self.rotation_angle)
        self.view.setTransform(transform)
        self.update_info()
        center_anchor = self.view.mapToScene(self.view.viewport().rect().center())
        self.zoom_changed.emit(self.scale_factor, center_anchor)


    def eventFilter(self, source, event):
        if source == self.view.viewport() and self.pixmap_item:
            if event.type() == event.Type.MouseButtonPress and event.button() == Qt.MouseButton.LeftButton:
                self.last_mouse_pos = event.pos()
            elif event.type() == event.Type.MouseMove and event.buttons() == Qt.MouseButton.LeftButton and self.last_mouse_pos:
                delta = event.pos() - self.last_mouse_pos
                self.last_mouse_pos = event.pos()
                self.pan_changed.emit(delta.x(), delta.y())
        return super().eventFilter(source, event)

    # ---------- Utility ----------

    def show_text(self, text):
        self.scene.clear()
        self.scene.addText(text).setDefaultTextColor(Qt.GlobalColor.lightGray)
        self.info_label.setText("")

    def update_info(self):
        if self.current_image is not None:
            h, w = self.current_image.shape[:2]
            self.info_label.setText(
                f"{w} × {h} px | {int(self.scale_factor * 100)}% zoom | {self.rotation_angle}° rotation"
            )

    def clear(self):
        self.scene.clear()
        self.info_label.setText("")
        self.current_image = None
        self.scale_factor = 1.0
        self.rotation_angle = 0
