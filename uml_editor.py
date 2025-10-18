import sys
import math
from typing import Optional, List
from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QListWidget, QLabel,
    QLineEdit, QTextEdit, QPushButton, QFormLayout, QComboBox, QMessageBox,
    QGraphicsView, QGraphicsScene, QGraphicsRectItem, QGraphicsTextItem,
    QGraphicsLineItem, QTabWidget, QInputDialog, QGraphicsPolygonItem,
    QListWidgetItem, QGraphicsItem, QSplitter, QFileDialog
)
from PyQt5.QtGui import (
    QBrush, QColor, QPen, QPixmap, QImage, QFont, QPainter, QPolygonF
)
from PyQt5.QtCore import Qt, QPointF, QRectF, QLineF

# Import the model
from uml_model import UMLModel, UMLClass, Relation
from uml_graphics import UMLBox, Arrow, UMLCanvas



# ========== MAIN WINDOW ==========

class UMLEditorWindow(QWidget):
    """Main application window"""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("UML Diagram Editor")
        self.resize(1400, 800)
        
        # Create two separate models for split view
        self.model1 = UMLModel()
        self.model2 = UMLModel()
        self.active_model = self.model1  # Track which model is active
        
        self.setup_ui()

    def setup_ui(self):
        """Build the user interface"""
        main_layout = QVBoxLayout(self)
        
        # Add toolbar for split view control
        toolbar = QHBoxLayout()
        self.split_btn = QPushButton("Split View")
        self.split_btn.setCheckable(True)
        self.split_btn.clicked.connect(self.toggle_split_view)
        toolbar.addWidget(self.split_btn)
        
        self.active_label = QLabel("Active: Editor 1")
        self.active_label.setStyleSheet("font-weight: bold; padding: 5px;")
        toolbar.addWidget(self.active_label)
        toolbar.addStretch()
        
        main_layout.addLayout(toolbar)
        
        # Create main content area with splitter
        content_layout = QHBoxLayout()
        
        # Create splitter for editors
        self.splitter = QSplitter(Qt.Horizontal)
        
        # Create second editor (initially hidden) - appears on LEFT when shown
        self.editor2_widget = QWidget()
        self.editor2_layout = QVBoxLayout(self.editor2_widget)
        self.editor2_layout.setContentsMargins(0, 0, 0, 0)
        self.tabs2 = QTabWidget()
        self.editor2_layout.addWidget(self.tabs2)
        
        # Add click detection to editor 2
        self.editor2_widget.mousePressEvent = lambda e: self.set_active_editor(2)
        
        self.splitter.addWidget(self.editor2_widget)
        self.editor2_widget.hide()
        
        # Create first editor with control panel - appears on RIGHT
        self.editor1_widget = QWidget()
        self.editor1_layout = QVBoxLayout(self.editor1_widget)
        self.editor1_layout.setContentsMargins(0, 0, 0, 0)
        self.tabs1 = QTabWidget()
        self.editor1_layout.addWidget(self.tabs1)
        
        # Add click detection to editor 1
        self.editor1_widget.mousePressEvent = lambda e: self.set_active_editor(1)
        
        self.splitter.addWidget(self.editor1_widget)
        
        content_layout.addWidget(self.splitter, stretch=1)
        
        # Create tabs for both editors
        self.create_canvas_tab()
        self.create_graphviz_tab()
        
        main_layout.addLayout(content_layout)
        
        self.active_editor = 1
        
    
    
    def toggle_split_view(self):
        """Toggle split view on/off"""
        if self.split_btn.isChecked():
            self.editor2_widget.show()
            self.splitter.setSizes([self.width()//2, self.width()//2])
        else:
            self.editor2_widget.hide()

    def set_active_editor(self, editor_num):
        """Set the active editor (1 or 2)"""
        self.active_editor = editor_num
        self.active_model = self.model1 if editor_num == 1 else self.model2
        self.active_label.setText(f"Active: Editor {editor_num}")
        
        # Update control panel with active editor's data
        self.refresh_canvas_list()
        self.refresh_gv_list()
        
        # Highlight active editor
        if editor_num == 1:
            self.editor1_widget.setStyleSheet("border: 2px solid #C7C9CC;")
            self.editor2_widget.setStyleSheet("")
        else:
            self.editor2_widget.setStyleSheet("border: 2px solid #C7C9CC;")
            self.editor1_widget.setStyleSheet("")
    
    

    def create_canvas_tab(self):
        """Create the interactive canvas tab"""
        # Create for Editor 1 (with control panel on right)
        canvas_widget1 = QWidget()
        layout1 = QHBoxLayout(canvas_widget1)
        
        self.canvas1 = UMLCanvas(self.model1)
        
        # Create for Editor 2 (without control panel)
        canvas_widget2 = QWidget()
        layout2 = QVBoxLayout(canvas_widget2)
        layout2.setContentsMargins(0, 0, 0, 0)
        
        self.canvas2 = UMLCanvas(self.model2)
        
        control_panel = QWidget()
        control_layout = QVBoxLayout(control_panel)
        control_panel.setMaximumWidth(300)
        
        control_layout.addWidget(QLabel("<b>File Operations</b>"))
        file_btn_layout = QHBoxLayout()
        
        save_btn = QPushButton("Save Diagram")
        save_btn.clicked.connect(self.save_diagram)
        file_btn_layout.addWidget(save_btn)
        
        load_btn = QPushButton("Load Diagram")
        load_btn.clicked.connect(self.load_diagram)
        file_btn_layout.addWidget(load_btn)
        
        control_layout.addLayout(file_btn_layout)
        control_layout.addWidget(self.create_separator())
        
        control_layout.addWidget(QLabel("<b>Classes</b>"))
        self.canvas_class_list = QListWidget()
        self.canvas_class_list.itemClicked.connect(self.load_class_details)
        control_layout.addWidget(self.canvas_class_list)
        
        form = QFormLayout()
        self.canvas_name = QLineEdit()
        self.canvas_attrs = QTextEdit()
        self.canvas_attrs.setMaximumHeight(100)
        self.canvas_methods = QTextEdit()
        self.canvas_methods.setMaximumHeight(100)
        
        form.addRow("Name:", self.canvas_name)
        form.addRow("Attributes:", self.canvas_attrs)
        form.addRow("Methods:", self.canvas_methods)
        control_layout.addLayout(form)
        
        btn_layout = QVBoxLayout()
        
        add_btn = QPushButton("Add Class")
        add_btn.clicked.connect(self.add_canvas_class)
        btn_layout.addWidget(add_btn)
        
        update_btn = QPushButton("Update Class")
        update_btn.clicked.connect(self.update_canvas_class)
        btn_layout.addWidget(update_btn)
        
        delete_btn = QPushButton("Delete Class")
        delete_btn.clicked.connect(self.delete_canvas_class)
        btn_layout.addWidget(delete_btn)
        
        btn_layout.addWidget(QLabel("<i>Right-click and drag<br/>to create connections</i>"))
        
        delete_arrow_btn = QPushButton("Delete Selected Arrow")
        delete_arrow_btn.clicked.connect(self.delete_selected_arrow)
        btn_layout.addWidget(delete_arrow_btn)
        
        clear_btn = QPushButton("Clear All")
        clear_btn.clicked.connect(self.clear_canvas)
        btn_layout.addWidget(clear_btn)
        
        control_layout.addLayout(btn_layout)
        control_layout.addStretch()
        
        layout1.addWidget(self.canvas1, stretch=1)
        layout1.addWidget(control_panel)
        
        layout2.addWidget(self.canvas2)
        
        self.tabs1.addTab(canvas_widget1, "Interactive Canvas")
        self.tabs2.addTab(canvas_widget2, "Interactive Canvas")
        
    def create_separator(self):
        """Create a visual separator line"""
        line = QWidget()
        line.setFixedHeight(2)
        line.setStyleSheet("background-color: #ccc;")
        return line    

    def create_graphviz_tab(self):
        """Create the Graphviz rendering tab"""
        # Create for Editor 1 (with control panel on right)
        graph_widget1 = QWidget()
        layout1 = QHBoxLayout(graph_widget1)
        
        # Create for Editor 2 (without control panel)
        graph_widget2 = QWidget()
        layout2 = QVBoxLayout(graph_widget2)
        layout2.setContentsMargins(0, 0, 0, 0)
        
        control_panel = QWidget()
        control_layout = QVBoxLayout(control_panel)
        control_panel.setMaximumWidth(300)
        
        control_layout.addWidget(QLabel("<b>Classes</b>"))
        self.gv_class_list = QListWidget()
        self.gv_class_list.itemClicked.connect(self.load_gv_class_details)
        control_layout.addWidget(self.gv_class_list)
        
        form = QFormLayout()
        self.gv_name = QLineEdit()
        self.gv_attrs = QTextEdit()
        self.gv_attrs.setMaximumHeight(80)
        self.gv_methods = QTextEdit()
        self.gv_methods.setMaximumHeight(80)
        
        form.addRow("Name:", self.gv_name)
        form.addRow("Attributes:", self.gv_attrs)
        form.addRow("Methods:", self.gv_methods)
        control_layout.addLayout(form)
        
        add_btn = QPushButton("Add/Update Class")
        add_btn.clicked.connect(self.add_gv_class)
        control_layout.addWidget(add_btn)
        
        del_btn = QPushButton("Delete Class")
        del_btn.clicked.connect(self.delete_gv_class)
        control_layout.addWidget(del_btn)
        
        control_layout.addWidget(QLabel("<b>Relationships</b>"))
        rel_form = QFormLayout()
        self.rel_src = QComboBox()
        self.rel_dst = QComboBox()
        self.rel_type = QComboBox()
        self.rel_type.addItems(["association", "inheritance", "composition", "aggregation"])
        
        rel_form.addRow("From:", self.rel_src)
        rel_form.addRow("To:", self.rel_dst)
        rel_form.addRow("Type:", self.rel_type)
        control_layout.addLayout(rel_form)
        
        add_rel_btn = QPushButton("Add Relationship")
        add_rel_btn.clicked.connect(self.add_gv_relationship)
        control_layout.addWidget(add_rel_btn)
        
        render_btn = QPushButton("Render Diagram")
        render_btn.clicked.connect(self.render_graphviz)
        control_layout.addWidget(render_btn)
        
        export_btn = QPushButton("Export as PNG")
        export_btn.clicked.connect(self.export_diagram)
        control_layout.addWidget(export_btn)
        
        control_layout.addStretch()
        
        self.gv_image1 = QLabel("Diagram will appear here")
        self.gv_image1.setAlignment(Qt.AlignCenter)
        self.gv_image1.setStyleSheet("background-color: white; border: 1px solid #ccc;")
        
        self.gv_image2 = QLabel("Diagram will appear here")
        self.gv_image2.setAlignment(Qt.AlignCenter)
        self.gv_image2.setStyleSheet("background-color: white; border: 1px solid #ccc;")
        
        layout1.addWidget(self.gv_image1, stretch=1)
        layout1.addWidget(control_panel)
        
        layout2.addWidget(self.gv_image2)
        
        self.tabs1.addTab(graph_widget1, "Graphviz View")
        self.tabs2.addTab(graph_widget2, "Graphviz View")

    # ========== CANVAS TAB METHODS ==========
    
    def add_canvas_class(self):
        """Add a new class to the canvas"""
        name = self.canvas_name.text().strip()
        if not name:
            QMessageBox.warning(self, "Error", "Please enter a class name")
            return
        
        # Get active canvas
        active_canvas = self.canvas1 if self.active_editor == 1 else self.canvas2
        
        if name in active_canvas.boxes:
            QMessageBox.warning(self, "Error", f"Class '{name}' already exists")
            return
        
        attrs = [line.strip() for line in self.canvas_attrs.toPlainText().split('\n') if line.strip()]
        methods = [line.strip() for line in self.canvas_methods.toPlainText().split('\n') if line.strip()]
        
        uml_class = UMLClass(name, attrs, methods)
        self.active_model.add_class(uml_class)
        
        active_canvas.add_class_box(name)
        active_canvas.update_class_box(name)
        
        self.canvas_name.clear()
        self.canvas_attrs.clear()
        self.canvas_methods.clear()
        self.refresh_canvas_list()

    def update_canvas_class(self):
        """Update an existing class"""
        current_item = self.canvas_class_list.currentItem()
        if not current_item:
            QMessageBox.warning(self, "Error", "Please select a class to update")
            return
        
        old_name = current_item.text()
        new_name = self.canvas_name.text().strip()
        
        if not new_name:
            QMessageBox.warning(self, "Error", "Class name cannot be empty")
            return
        
        # Get active editor
        active_canvas = self.canvas1 if self.active_editor == 1 else self.canvas2
        
        attrs = [line.strip() for line in self.canvas_attrs.toPlainText().split('\n') if line.strip()]
        methods = [line.strip() for line in self.canvas_methods.toPlainText().split('\n') if line.strip()]
        
        uml_class = UMLClass(new_name, attrs, methods)
        try:
            self.active_model.update_class(old_name, uml_class)
        except ValueError as e:
            QMessageBox.warning(self, "Error", str(e))
            return
        
        if old_name != new_name:
            if old_name in active_canvas.boxes:
                box = active_canvas.boxes[old_name]
                box.class_name = new_name
                box.name_text.setPlainText(new_name)
                active_canvas.boxes[new_name] = box
                del active_canvas.boxes[old_name]
        
        active_canvas.update_class_box(new_name)
        self.refresh_canvas_list()
        QMessageBox.information(self, "Success", "Class updated successfully")
        
        

    def delete_canvas_class(self):
        """Delete a class from the canvas"""
        current_item = self.canvas_class_list.currentItem()
        if not current_item:
            QMessageBox.warning(self, "Error", "Please select a class to delete")
            return
        
        name = current_item.text()
        reply = QMessageBox.question(
            self, "Confirm Delete",
            f"Delete class '{name}' and all its connections?",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            # Get active editor
            active_canvas = self.canvas1 if self.active_editor == 1 else self.canvas2
            
            active_canvas.remove_class_box(name)
            self.canvas_name.clear()
            self.canvas_attrs.clear()
            self.canvas_methods.clear()
            self.refresh_canvas_list()

    def delete_selected_arrow(self):
        """Delete the currently selected arrow"""
        # Get active editor
        active_canvas = self.canvas1 if self.active_editor == 1 else self.canvas2
        
        selected_items = active_canvas.scene.selectedItems()
        
        arrow_to_delete = None
        for item in selected_items:
            if isinstance(item, Arrow):
                arrow_to_delete = item
                break
            if isinstance(item, (QGraphicsPolygonItem, QGraphicsTextItem)):
                parent = item.parentItem()
                if isinstance(parent, Arrow):
                    arrow_to_delete = parent
                    break
        
        if arrow_to_delete:
            reply = QMessageBox.question(
                self, "Confirm Delete",
                f"Delete connection:\n{arrow_to_delete.src_box.class_name} → {arrow_to_delete.dst_box.class_name}?",
                QMessageBox.Yes | QMessageBox.No
            )
            
            if reply == QMessageBox.Yes:
                active_canvas.remove_arrow(arrow_to_delete)
                QMessageBox.information(self, "Success", "Connection deleted")
        else:
            QMessageBox.information(self, "Info", "No arrow selected.\n\nClick on an arrow to select it, then click this button.")
    
    
    def load_class_details(self, item):
        """Load class details into the form"""
        name = item.text()
        if name in self.active_model.classes:
            uml_class = self.active_model.classes[name]
            self.canvas_name.setText(name)
            self.canvas_attrs.setPlainText('\n'.join(uml_class.attributes))
            self.canvas_methods.setPlainText('\n'.join(uml_class.methods))

    def clear_canvas(self):
        """Clear the entire canvas"""
        reply = QMessageBox.question(
            self, "Confirm Clear",
            "Clear all classes and connections?",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            # Get active editor
            active_canvas = self.canvas1 if self.active_editor == 1 else self.canvas2
            
            active_canvas.clear_canvas()
            self.canvas_name.clear()
            self.canvas_attrs.clear()
            self.canvas_methods.clear()
            self.refresh_canvas_list()


    def refresh_canvas_list(self):
        """Refresh the class list"""
        self.canvas_class_list.clear()
        for name in sorted(self.active_model.classes.keys()):
            self.canvas_class_list.addItem(name)
        
        self.refresh_gv_list()   
    
    def save_diagram(self):
        """Save the current diagram to a file"""
        if not self.active_model.classes:
            QMessageBox.information(self, "Info", "No diagram to save")
            return
        
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Save UML Diagram",
            "my_diagram.uml",
            "UML Diagram (*.uml);;JSON Files (*.json);;All Files (*)"
        )
        
        if not file_path:
            return
        
        try:
            # Get active editor
            active_canvas = self.canvas1 if self.active_editor == 1 else self.canvas2
            
            # Update model with current positions from canvas
            for name, box in active_canvas.boxes.items():
                if name in self.active_model.classes:
                    pos = box.pos()
                    self.active_model.classes[name].x = pos.x()
                    self.active_model.classes[name].y = pos.y()
            
            # Save to file
            self.active_model.save_to_file(file_path)
            
            QMessageBox.information(
                self, "Success",
                f"Diagram saved successfully to:\n{file_path}"
            )
        except Exception as e:
            QMessageBox.critical(
                self, "Save Error",
                f"Failed to save diagram:\n{str(e)}"
            )

    def load_diagram(self):
        """Load a diagram from a file"""
        if self.active_model.classes:
            reply = QMessageBox.question(
                self, "Confirm Load",
                "Loading will replace the current diagram in this editor.\nDo you want to continue?",
                QMessageBox.Yes | QMessageBox.No
            )
            if reply != QMessageBox.Yes:
                return
        
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Load UML Diagram",
            "",
            "UML Diagram (*.uml);;JSON Files (*.json);;All Files (*)"
        )
        
        if not file_path:
            return
        
        try:
            # Get active editor
            active_canvas = self.canvas1 if self.active_editor == 1 else self.canvas2
            
            # Clear current diagram
            active_canvas.clear_canvas()
            
            # Load model from file
            self.active_model.load_from_file(file_path)
            
            # Recreate canvas elements
            for name, uml_class in self.active_model.classes.items():
                box = active_canvas.add_class_box(name, uml_class.x, uml_class.y)
                active_canvas.update_class_box(name)
            
            # Recreate relationships
            for relation in self.active_model.relations:
                active_canvas.add_connection(
                    relation.src,
                    relation.dst,
                    relation.rel_type
                )
            
            # Refresh UI
            self.refresh_canvas_list()
            
            QMessageBox.information(
                self, "Success",
                f"Diagram loaded successfully from:\n{file_path}"
            )
        except Exception as e:
            QMessageBox.critical(
                self, "Load Error",
                f"Failed to load diagram:\n{str(e)}"
            )    

    # ========== GRAPHVIZ TAB METHODS ==========
    
    def add_gv_class(self):
        """Add or update a class in Graphviz mode"""
        name = self.gv_name.text().strip()
        if not name:
            QMessageBox.warning(self, "Error", "Please enter a class name")
            return
        
        attrs = [line.strip() for line in self.gv_attrs.toPlainText().split('\n') if line.strip()]
        methods = [line.strip() for line in self.gv_methods.toPlainText().split('\n') if line.strip()]
        
        uml_class = UMLClass(name, attrs, methods)
        self.active_model.add_class(uml_class)
        
        self.gv_name.clear()
        self.gv_attrs.clear()
        self.gv_methods.clear()
        self.refresh_gv_list()

    def delete_gv_class(self):
        """Delete a class in Graphviz mode"""
        current_item = self.gv_class_list.currentItem()
        if not current_item:
            QMessageBox.warning(self, "Error", "Please select a class to delete")
            return
        
        name = current_item.text()
        self.active_model.remove_class(name)
        self.gv_name.clear()
        self.gv_attrs.clear()
        self.gv_methods.clear()
        self.refresh_gv_list()

    def load_gv_class_details(self, item):
        """Load class details for editing"""
        name = item.text()
        if name in self.active_model.classes:
            uml_class = self.active_model.classes[name]
            self.gv_name.setText(name)
            self.gv_attrs.setPlainText('\n'.join(uml_class.attributes))
            self.gv_methods.setPlainText('\n'.join(uml_class.methods))

    def add_gv_relationship(self):
        """Add a relationship between classes"""
        src = self.rel_src.currentText()
        dst = self.rel_dst.currentText()
        rel_type = self.rel_type.currentText()
        
        if not src or not dst:
            QMessageBox.warning(self, "Error", "Please select source and destination classes")
            return
        
        if src == dst:
            QMessageBox.warning(self, "Error", "Cannot create relationship to same class")
            return
        
        try:
            self.active_model.add_relation(Relation(src, dst, rel_type))
            QMessageBox.information(self, "Success", f"Relationship added: {src} → {dst}")
        except ValueError as e:
            QMessageBox.warning(self, "Error", str(e))

    def render_graphviz(self):
        """Render the UML diagram using Graphviz"""
        if not self.active_model.classes:
            QMessageBox.information(self, "Info", "No classes to render")
            return
        
        try:
            # Get active editor
            active_gv_image = self.gv_image1 if self.active_editor == 1 else self.gv_image2
            
            dot = self.active_model.to_dot()
            png_data = dot.pipe(format="png")
            
            image = QImage.fromData(png_data, "PNG")
            pixmap = QPixmap.fromImage(image)
            
            scaled_pixmap = pixmap.scaled(
                active_gv_image.size(),
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation
            )
            
            active_gv_image.setPixmap(scaled_pixmap)
            
        except Exception as e:
            QMessageBox.critical(
                self, "Render Error",
                f"Failed to render diagram:\n{str(e)}\n\n"
                "Make sure Graphviz is installed and 'dot' is in your PATH."
            )

    def refresh_gv_list(self):
        """Refresh Graphviz class list and combo boxes"""
        self.gv_class_list.clear()
        for name in sorted(self.active_model.classes.keys()):
            self.gv_class_list.addItem(name)
        
        self.rel_src.clear()
        self.rel_dst.clear()
        for name in sorted(self.active_model.classes.keys()):
            self.rel_src.addItem(name)
            self.rel_dst.addItem(name)
    
    def export_diagram(self):
        """Export the current diagram as PNG"""
        if not self.active_model.classes:
            QMessageBox.information(self, "Info", "No classes to export")
            return
        
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Export Diagram",
            "uml_diagram.png",
            "PNG Image (*.png);;All Files (*)"
        )
        
        if not file_path:
            return
        
        try:
            dot = self.active_model.to_dot()
            png_data = dot.pipe(format="png")
            
            with open(file_path, 'wb') as f:
                f.write(png_data)
            
            QMessageBox.information(
                self, "Success",
                f"Diagram exported successfully to:\n{file_path}"
            )
        except Exception as e:
            QMessageBox.critical(
                self, "Export Error",
                f"Failed to export diagram:\n{str(e)}"
            )        


# ========== MAIN ==========

def main():
    """Application entry point"""
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    
    window = UMLEditorWindow()
    window.show()
    
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()