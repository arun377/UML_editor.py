import math
from typing import Optional, List
from PyQt5.QtWidgets import (
    QGraphicsView, QGraphicsScene, QGraphicsRectItem, QGraphicsTextItem,
    QGraphicsLineItem, QGraphicsPolygonItem, QGraphicsItem, QInputDialog,
    QMessageBox
)
from PyQt5.QtGui import QBrush, QColor, QPen, QFont, QPainter, QPolygonF
from PyQt5.QtCore import Qt, QPointF, QRectF, QLineF

from uml_model import UMLModel, UMLClass, Relation




class UMLBox(QGraphicsRectItem):
    """Visual representation of a UML class"""
    
    def __init__(self, name: str, x=0, y=0, width=160, height=120):
        super().__init__(0, 0, width, height)
        self.class_name = name
        self.setPos(x, y)
        self.setBrush(QBrush(QColor("#e3f2fd")))
        self.setPen(QPen(QColor("#1976d2"), 2))
        self.setFlags(
            QGraphicsRectItem.ItemIsSelectable |
            QGraphicsRectItem.ItemIsMovable |
            QGraphicsRectItem.ItemSendsGeometryChanges
        )
        
        
        
        # Create text sections
        self.name_text = QGraphicsTextItem(self)
        self.name_text.setFont(QFont("Arial", 11, QFont.Bold))
        self.name_text.setDefaultTextColor(QColor("#000000"))
        self.name_text.setPlainText(name)
        
        self.attrs_text = QGraphicsTextItem(self)
        self.attrs_text.setFont(QFont("Arial", 9))
        self.attrs_text.setDefaultTextColor(QColor("#424242"))
        
        self.methods_text = QGraphicsTextItem(self)
        self.methods_text.setFont(QFont("Arial", 9))
        self.methods_text.setDefaultTextColor(QColor("#424242"))
        
        self.update_layout()
        
        # Store connected lines
        self.connected_lines: List['Arrow'] = []

    def update_content(self, attributes: List[str], methods: List[str]):
        """Update the displayed attributes and methods"""
        attrs_str = "\n".join(attributes) if attributes else ""
        methods_str = "\n".join(methods) if methods else ""
        
        self.attrs_text.setPlainText(attrs_str)
        self.methods_text.setPlainText(methods_str)
        self.update_layout()

    def update_layout(self):
        """Recalculate text positions and box size"""
        padding = 8
        section_spacing = 5
        
        # Position name at top
        self.name_text.setPos(padding, padding)
        name_height = self.name_text.boundingRect().height()
        
        # Position attributes
        y_pos = padding + name_height + section_spacing
        self.attrs_text.setPos(padding, y_pos)
        attrs_height = self.attrs_text.boundingRect().height()
        
        # Position methods
        y_pos += attrs_height + section_spacing
        self.methods_text.setPos(padding, y_pos)
        methods_height = self.methods_text.boundingRect().height()
        
        # Calculate required size
        max_width = max(
            self.name_text.boundingRect().width(),
            self.attrs_text.boundingRect().width(),
            self.methods_text.boundingRect().width()
        )
        
        new_width = max(160, max_width + 2 * padding)
        new_height = max(120, padding * 2 + name_height + attrs_height + 
                        methods_height + section_spacing * 2)
        
        self.setRect(0, 0, new_width, new_height)

    def itemChange(self, change, value):
        """Handle item changes (like position updates)"""
        if change == QGraphicsItem.ItemPositionHasChanged:
            # Update all connected arrows
            for line in self.connected_lines:
                line.update_position()
        return super().itemChange(change, value)

    def add_connected_line(self, line):
        """Register a connected arrow"""
        if line not in self.connected_lines:
            self.connected_lines.append(line)

    def remove_connected_line(self, line):
        """Unregister a connected arrow"""
        if line in self.connected_lines:
            self.connected_lines.remove(line)

    def get_center(self) -> QPointF:
        """Get the center point of the box in scene coordinates"""
        rect = self.rect()
        center = QPointF(rect.width() / 2, rect.height() / 2)
        return self.mapToScene(center)

    def get_connection_point(self, target_point: QPointF) -> QPointF:
        """Get the best connection point on the box edge towards target"""
        center = self.get_center()
        rect = self.sceneBoundingRect()
        
        # Calculate angle to target
        dx = target_point.x() - center.x()
        dy = target_point.y() - center.y()
        
        if dx == 0 and dy == 0:
            return center
        
        # Determine which edge to use
        angle = math.atan2(dy, dx)
        
        # Calculate intersection with rectangle edges
        hw = rect.width() / 2
        hh = rect.height() / 2
        
        tan_angle = math.tan(angle) if dx != 0 else float('inf')
        
        if abs(dx) * hh > abs(dy) * hw:
            # Intersects left or right edge
            x = center.x() + (hw if dx > 0 else -hw)
            y = center.y() + (hw if dx > 0 else -hw) * tan_angle
        else:
            # Intersects top or bottom edge
            y = center.y() + (hh if dy > 0 else -hh)
            x = center.x() + (hh if dy > 0 else -hh) / tan_angle if tan_angle != 0 else center.x()
        
        return QPointF(x, y)
    
    
class Arrow(QGraphicsLineItem):
    """Arrow connector between UML boxes"""
    
    def __init__(self, src_box: UMLBox, dst_box: UMLBox, rel_type="association"):
        super().__init__()
        self.src_box = src_box
        self.dst_box = dst_box
        self.rel_type = rel_type
        
        # Visual properties
        self.setPen(QPen(QColor("#424242"), 2))
        self.setZValue(-1)  # Draw behind boxes
        self.setFlag(QGraphicsLineItem.ItemIsSelectable, True)
        
        # Arrow head
        self.arrow_head = QGraphicsPolygonItem(self)
        self.arrow_head.setBrush(QBrush(QColor("#424242")))
        self.arrow_head.setPen(QPen(QColor("#424242"), 2))
        self.arrow_head.setFlag(QGraphicsPolygonItem.ItemIsSelectable, False)
        
        # Label for relationship type - positioned independently
        self.label = QGraphicsTextItem(self)
        self.label.setFont(QFont("Arial", 8))
        self.label.setDefaultTextColor(QColor("#666666"))
        self.label.setPlainText(rel_type)
        self.label.setFlag(QGraphicsTextItem.ItemIsSelectable, False)
        
        # Register with boxes
        src_box.add_connected_line(self)
        dst_box.add_connected_line(self)
        
        self.update_position()
    
    def paint(self, painter, option, widget):
        """Custom paint to show selection"""
        if self.isSelected():
            # Highlight when selected
            pen = QPen(QColor("#f44336"), 3)
            self.setPen(pen)
            self.arrow_head.setPen(pen)
            self.arrow_head.setBrush(QBrush(QColor("#f44336")))
            self.label.setDefaultTextColor(QColor("#f44336"))
        else:
            # Normal colors
            color = self._get_color_for_type()
            pen = QPen(color, 2)
            self.setPen(pen)
            self.arrow_head.setPen(pen)
            self.arrow_head.setBrush(QBrush(color))
            self.label.setDefaultTextColor(QColor("#666666"))
        
        super().paint(painter, option, widget)
    
    def _get_color_for_type(self) -> QColor:
        """Get color based on relationship type"""
        colors = {
            "association": QColor("#424242"),
            "inheritance": QColor("#2196F3"),
            "composition": QColor("#4CAF50"),
            "aggregation": QColor("#FF9800")
        }
        return colors.get(self.rel_type, QColor("#424242"))

    def update_position(self):
        """Recalculate line position and arrow head"""
        src_center = self.src_box.get_center()
        dst_center = self.dst_box.get_center()
        
        # Get connection points on box edges
        src_point = self.src_box.get_connection_point(dst_center)
        dst_point = self.dst_box.get_connection_point(src_center)
        
        # Set line
        self.setLine(QLineF(src_point, dst_point))
        
        # Update arrow head and label
        self.update_arrow_head(dst_point, src_point)

    def update_arrow_head(self, tip: QPointF, base: QPointF):
        """Draw arrow head at the destination"""
        # Calculate angle
        line = QLineF(base, tip)
        angle = math.atan2(-line.dy(), line.dx())
        
        # Update label position (center of line, perpendicular offset)
        mid_point = QPointF((base.x() + tip.x()) / 2, (base.y() + tip.y()) / 2)
        
        # Calculate perpendicular offset for label
        perp_angle = angle + math.pi / 2
        label_offset = 15
        label_pos = QPointF(
            mid_point.x() + math.cos(perp_angle) * label_offset,
            mid_point.y() - math.sin(perp_angle) * label_offset
        )
        
        # Center the label text on the calculated position
        label_rect = self.label.boundingRect()
        self.label.setPos(
            label_pos.x() - label_rect.width() / 2,
            label_pos.y() - label_rect.height() / 2
        )
        
        arrow_size = 12
        
        if self.rel_type == "inheritance":
            # Empty triangle for inheritance
            self.arrow_head.setBrush(QBrush(Qt.white))
            p1 = tip
            p2 = tip + QPointF(
                math.cos(angle + math.pi - math.pi / 6) * arrow_size,
                -math.sin(angle + math.pi - math.pi / 6) * arrow_size
            )
            p3 = tip + QPointF(
                math.cos(angle + math.pi + math.pi / 6) * arrow_size,
                -math.sin(angle + math.pi + math.pi / 6) * arrow_size
            )
            polygon = QPolygonF([p1, p2, p3])
            self.arrow_head.setPolygon(polygon)
            
        elif self.rel_type == "composition":
            # Filled diamond for composition
            self.arrow_head.setBrush(QBrush(QColor("#424242")))
            offset = arrow_size * 1.5
            p1 = tip
            p2 = tip + QPointF(
                math.cos(angle + math.pi - math.pi / 4) * offset,
                -math.sin(angle + math.pi - math.pi / 4) * offset
            )
            p3 = tip + QPointF(
                math.cos(angle + math.pi) * offset * 1.5,
                -math.sin(angle + math.pi) * offset * 1.5
            )
            p4 = tip + QPointF(
                math.cos(angle + math.pi + math.pi / 4) * offset,
                -math.sin(angle + math.pi + math.pi / 4) * offset
            )
            polygon = QPolygonF([p1, p2, p3, p4])
            self.arrow_head.setPolygon(polygon)
            
        else:  # association or aggregation
            # Simple arrow
            self.arrow_head.setBrush(QBrush(QColor("#424242")))
            p1 = tip
            p2 = tip + QPointF(
                math.cos(angle + math.pi - math.pi / 6) * arrow_size,
                -math.sin(angle + math.pi - math.pi / 6) * arrow_size
            )
            p3 = tip + QPointF(
                math.cos(angle + math.pi + math.pi / 6) * arrow_size,
                -math.sin(angle + math.pi + math.pi / 6) * arrow_size
            )
            polygon = QPolygonF([p1, p2, p3])
            self.arrow_head.setPolygon(polygon)

    def remove(self):
        """Clean up before deletion"""
        self.src_box.remove_connected_line(self)
        self.dst_box.remove_connected_line(self)
    
    


class UMLCanvas(QGraphicsView):
    """Interactive canvas for drawing UML diagrams"""
    
    def __init__(self, model: UMLModel, parent=None):
        super().__init__(parent)
        self.model = model
        self.scene = QGraphicsScene()
        self.setScene(self.scene)
        
        # Visual settings
        self.setRenderHint(QPainter.Antialiasing)
        self.setRenderHint(QPainter.TextAntialiasing)
        self.setBackgroundBrush(QColor("#fafafa"))
        self.setDragMode(QGraphicsView.NoDrag)
        self.setInteractive(True)
        
        # State for drawing connections
        self.boxes: dict[str, UMLBox] = {}
        self.arrows: List[Arrow] = []
        self._drawing_connection = False
        self._connection_line: Optional[QGraphicsLineItem] = None
        self._connection_src: Optional[UMLBox] = None
        
    def wheelEvent(self, event):
        """Handle mouse wheel for zooming"""
        # Only zoom with Ctrl key pressed (optional - remove condition to always zoom)
        if event.modifiers() == Qt.ControlModifier:
            zoom_factor = 1.15
            if event.angleDelta().y() > 0:
                # Zoom in
                self.scale(zoom_factor, zoom_factor)
            else:
                # Zoom out
                self.scale(1 / zoom_factor, 1 / zoom_factor)
            event.accept()
        else:
            super().wheelEvent(event)    

    def add_class_box(self, name: str, x: float = None, y: float = None):
        """Add a new class box to the canvas"""
        if x is None or y is None:
            # Auto-position
            x = 50 + len(self.boxes) * 200
            y = 50
        
        box = UMLBox(name, x, y)
        self.scene.addItem(box)
        self.boxes[name] = box
        
        # Add to model
        if name not in self.model.classes:
            uml_class = UMLClass(name, x=x, y=y)
            self.model.add_class(uml_class)
        
        return box

    def update_class_box(self, name: str):
        """Update a class box from the model"""
        if name in self.boxes and name in self.model.classes:
            box = self.boxes[name]
            uml_class = self.model.classes[name]
            box.update_content(uml_class.attributes, uml_class.methods)

    def remove_class_box(self, name: str):
        """Remove a class box and its connections"""
        if name in self.boxes:
            box = self.boxes[name]
            
            # Remove connected arrows
            for arrow in box.connected_lines[:]:
                self.remove_arrow(arrow)
            
            self.scene.removeItem(box)
            del self.boxes[name]
            self.model.remove_class(name)

    def add_connection(self, src_name: str, dst_name: str, rel_type: str = "association"):
        """Add a connection between two boxes"""
        if src_name in self.boxes and dst_name in self.boxes:
            src_box = self.boxes[src_name]
            dst_box = self.boxes[dst_name]
            
            arrow = Arrow(src_box, dst_box, rel_type)
            self.scene.addItem(arrow)
            self.arrows.append(arrow)
            
            # Add to model
            try:
                self.model.add_relation(Relation(src_name, dst_name, rel_type))
            except ValueError:
                pass

    def remove_arrow(self, arrow: Arrow):
        """Remove an arrow from the canvas"""
        if arrow in self.arrows:
            arrow.remove()
            self.scene.removeItem(arrow)
            self.arrows.remove(arrow)
            self.model.remove_relation(arrow.src_box.class_name, 
                                    arrow.dst_box.class_name)

    def clear_canvas(self):
        """Clear all items from canvas"""
        self.scene.clear()
        self.boxes.clear()
        self.arrows.clear()
        self.model.clear()

    def mousePressEvent(self, event):
        """Handle mouse press for creating connections"""
        if event.button() == Qt.RightButton:
            scene_pos = self.mapToScene(event.pos())
            item = self.scene.itemAt(scene_pos, self.transform())
            
            src_box = self._find_box_from_item(item)
            
            if src_box:
                self._drawing_connection = True
                self._connection_src = src_box
                
                self._connection_line = QGraphicsLineItem()
                self._connection_line.setPen(QPen(QColor("#f44336"), 3, Qt.DashLine))
                self.scene.addItem(self._connection_line)
                
                start = self._connection_src.get_center()
                self._connection_line.setLine(start.x(), start.y(), start.x(), start.y())
                
                event.accept()
                return
        
        super().mousePressEvent(event)
    
    def _find_box_from_item(self, item) -> Optional[UMLBox]:
        """Find the UMLBox from any clicked item"""
        if item is None:
            return None
        
        if isinstance(item, UMLBox):
            return item
        
        current = item
        for _ in range(10):
            if current is None:
                break
            if isinstance(current, UMLBox):
                return current
            if hasattr(current, 'parentItem'):
                current = current.parentItem()
            else:
                break
        
        return None

    def mouseMoveEvent(self, event):
        """Update temporary connection line"""
        if self._drawing_connection and self._connection_line and self._connection_src:
            start = self._connection_src.get_center()
            end = self.mapToScene(event.pos())
            self._connection_line.setLine(QLineF(start, end))
        
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        """Finalize connection creation"""
        if self._drawing_connection and self._connection_line:
            scene_pos = self.mapToScene(event.pos())
            
            dst_box = None
            items_at_pos = self.scene.items(scene_pos)
            
            for item in items_at_pos:
                if isinstance(item, UMLBox):
                    dst_box = item
                    break
                if hasattr(item, 'parentItem'):
                    parent = item.parentItem()
                    if isinstance(parent, UMLBox):
                        dst_box = parent
                        break
            
            if dst_box is None:
                for name, box in self.boxes.items():
                    if box.sceneBoundingRect().contains(scene_pos):
                        dst_box = box
                        break
            
            if dst_box and dst_box != self._connection_src:
                items = ["association", "inheritance", "composition", "aggregation"]
                rel_type, ok = QInputDialog.getItem(
                    None, "Relationship Type", 
                    f"Create connection:\n{self._connection_src.class_name} → {dst_box.class_name}\n\nSelect relationship type:",
                    items,
                    0, False
                )
                
                if ok and rel_type:
                    self.add_connection(
                        self._connection_src.class_name,
                        dst_box.class_name,
                        rel_type
                    )
                    QMessageBox.information(None, "Success", 
                        f"Connection created:\n{self._connection_src.class_name} → {dst_box.class_name}")
                    
            elif dst_box == self._connection_src:
                QMessageBox.warning(None, "Error", "Cannot connect a class to itself")
            else:
                QMessageBox.information(None, "Info", 
                    "No connection created.\n\nMake sure to:\n1. Drag from one class box\n2. Release on another class box")
            
            if self._connection_line in self.scene.items():
                self.scene.removeItem(self._connection_line)
            self._connection_line = None
            self._connection_src = None
            self._drawing_connection = False
            
            event.accept()
            return
        
        super().mouseReleaseEvent(event)


