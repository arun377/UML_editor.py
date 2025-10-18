#!/usr/bin/env python3
"""
Simple UML editor using PyQt5 and graphviz.

Features:
- Add/edit/delete UML classes (name, attributes, methods)
- Add/delete relations between classes (association, inheritance)
- Render diagram using graphviz and display as PNG in the UI

Limitations:
- Basic layout and features for quick prototyping
- For large diagrams performance might need improvements (incremental rendering, caching, etc.)
"""

import sys
import tempfile
from dataclasses import dataclass, field
from typing import List, Dict, Tuple
from PyQt5.QtWidgets import (
    QApplication, QWidget, QListWidget, QPushButton, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QTextEdit, QFormLayout, QMessageBox, QComboBox, QSplitter
)
from PyQt5.QtGui import QPixmap, QImage
from PyQt5.QtCore import Qt
import graphviz

@dataclass
class UMLClass:
    name: str
    attributes: List[str] = field(default_factory=list)
    methods: List[str] = field(default_factory=list)

@dataclass
class Relation:
    src: str
    dst: str
    rel_type: str  # 'association' or 'inheritance' (renders different arrows)
    label: str = ""

class UMLModel:
    def __init__(self):
        self.classes: Dict[str, UMLClass] = {}
        self.relations: List[Relation] = []

    def add_class(self, uml: UMLClass):
        if uml.name in self.classes:
            raise ValueError("Class with that name already exists")
        self.classes[uml.name] = uml

    def remove_class(self, name: str):
        if name in self.classes:
            del self.classes[name]
            # remove relations that refer to this class
            self.relations = [r for r in self.relations if r.src != name and r.dst != name]

    def rename_class(self, old: str, new: str):
        if old not in self.classes:
            raise KeyError(old)
        if new in self.classes:
            raise ValueError("Target name already exists")
        uml = self.classes.pop(old)
        uml.name = new
        self.classes[new] = uml
        for r in self.relations:
            if r.src == old: r.src = new
            if r.dst == old: r.dst = new

    def add_relation(self, r: Relation):
        if r.src not in self.classes or r.dst not in self.classes:
            raise KeyError("Both classes must exist")
        self.relations.append(r)

    def to_dot(self) -> graphviz.Digraph:
        dot = graphviz.Digraph(format='png')
        dot.attr('graph', rankdir='LR')  # left-to-right layout
        dot.attr('node', shape='plaintext')  # we'll use HTML-like labels

        # Create nodes with table-like labels
        for name, c in self.classes.items():
            label_lines = []
            # create an HTML like table
            attr_html = "<br/>".join([escape_html(a) for a in c.attributes]) if c.attributes else ""
            methods_html = "<br/>".join([escape_html(m) for m in c.methods]) if c.methods else ""
            cell = f"""<
<table BORDER="0" CELLBORDER="1" CELLSPACING="0">
  <tr><td bgcolor="lightgray"><b>{escape_html(c.name)}</b></td></tr>
  <tr><td align="left" balign="left" cellpadding="4">{attr_html}</td></tr>
  <tr><td align="left" balign="left" cellpadding="4">{methods_html}</td></tr>
</table>
>"""
            dot.node(name, label=cell)

        # Relations
        for r in self.relations:
            if r.rel_type == 'inheritance':
                dot.edge(r.src, r.dst, arrowhead='onormal', arrowsize='1', label=r.label)
            else:  # association
                dot.edge(r.src, r.dst, arrowhead='vee', style='solid', label=r.label)
        return dot

def escape_html(text: str) -> str:
    # minimal escaping for HTML-like labels
    return (text.replace("&", "&")
                .replace("<", "<")
                .replace(">", ">")
                .replace("\n", "<br/>"))

class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("UML Editor - PyQt + Graphviz")
        self.resize(1100, 700)
        self.model = UMLModel()
        self._build_ui()

    def _build_ui(self):
        main_layout = QHBoxLayout(self)

        # Left panel: class & relation editors
        left = QVBoxLayout()
        # Classes list
        self.class_list = QListWidget()
        self.class_list.currentTextChanged.connect(self.on_select_class)
        left.addWidget(QLabel("Classes"))
        left.addWidget(self.class_list)

        # Class editor form
        form = QFormLayout()
        self.name_edit = QLineEdit()
        self.attr_edit = QTextEdit()
        self.attr_edit.setFixedHeight(80)
        self.methods_edit = QTextEdit()
        self.methods_edit.setFixedHeight(80)
        form.addRow("Name:", self.name_edit)
        form.addRow("Attributes (one per line):", self.attr_edit)
        form.addRow("Methods (one per line):", self.methods_edit)
        left.addLayout(form)

        # Buttons for class operations
        btn_row = QHBoxLayout()
        self.add_class_btn = QPushButton("Add/Update Class")
        self.add_class_btn.clicked.connect(self.on_add_update_class)
        self.delete_class_btn = QPushButton("Delete Class")
        self.delete_class_btn.clicked.connect(self.on_delete_class)
        btn_row.addWidget(self.add_class_btn)
        btn_row.addWidget(self.delete_class_btn)
        left.addLayout(btn_row)

        # Relations area
        left.addWidget(QLabel("Relations"))
        rel_row = QFormLayout()
        self.src_combo = QComboBox()
        self.dst_combo = QComboBox()
        self.rel_type_combo = QComboBox()
        self.rel_type_combo.addItems(["association", "inheritance"])
        self.rel_label_edit = QLineEdit()
        rel_row.addRow("Source:", self.src_combo)
        rel_row.addRow("Target:", self.dst_combo)
        rel_row.addRow("Type:", self.rel_type_combo)
        rel_row.addRow("Label:", self.rel_label_edit)
        left.addLayout(rel_row)

        rel_btn_row = QHBoxLayout()
        self.add_rel_btn = QPushButton("Add Relation")
        self.add_rel_btn.clicked.connect(self.on_add_relation)
        self.del_rel_btn = QPushButton("Delete Relation")
        self.del_rel_btn.clicked.connect(self.on_delete_relation)
        rel_btn_row.addWidget(self.add_rel_btn)
        rel_btn_row.addWidget(self.del_rel_btn)
        left.addLayout(rel_btn_row)

        # Relations list to delete/select
        self.relation_list = QListWidget()
        left.addWidget(self.relation_list)

        # Render / Export buttons
        render_row = QHBoxLayout()
        self.render_btn = QPushButton("Render")
        self.render_btn.clicked.connect(self.on_render)
        self.export_btn = QPushButton("Export PNG")
        self.export_btn.clicked.connect(self.on_export_png)
        render_row.addWidget(self.render_btn)
        render_row.addWidget(self.export_btn)
        left.addLayout(render_row)

        # Put left side into a widget to use with splitter
        left_widget = QWidget()
        left_widget.setLayout(left)

        # Right panel: image display
        right = QVBoxLayout()
        self.image_label = QLabel("Rendered diagram will appear here")
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setMinimumWidth(600)
        right.addWidget(self.image_label)
        right_widget = QWidget()
        right_widget.setLayout(right)

        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(left_widget)
        splitter.addWidget(right_widget)
        splitter.setStretchFactor(1, 1)

        main_layout.addWidget(splitter)

    def refresh_class_list(self):
        self.class_list.clear()
        for name in sorted(self.model.classes.keys()):
            self.class_list.addItem(name)
        self._refresh_combo_boxes()

    def _refresh_combo_boxes(self):
        names = sorted(self.model.classes.keys())
        self.src_combo.clear()
        self.dst_combo.clear()
        self.src_combo.addItems(names)
        self.dst_combo.addItems(names)
        self.relation_list.clear()
        for r in self.model.relations:
            self.relation_list.addItem(f"{r.src} -> {r.dst} [{r.rel_type}] {(':'+r.label) if r.label else ''}")

    def on_select_class(self, name: str):
        if not name:
            self.name_edit.clear()
            self.attr_edit.clear()
            self.methods_edit.clear()
            return
        c = self.model.classes.get(name)
        if not c:
            return
        self.name_edit.setText(c.name)
        self.attr_edit.setText("\n".join(c.attributes))
        self.methods_edit.setText("\n".join(c.methods))

    def on_add_update_class(self):
        name = self.name_edit.text().strip()
        if not name:
            QMessageBox.warning(self, "Input error", "Class name cannot be empty")
            return
        attrs = [s.strip() for s in self.attr_edit.toPlainText().splitlines() if s.strip()]
        methods = [s.strip() for s in self.methods_edit.toPlainText().splitlines() if s.strip()]

        if name in self.model.classes:
            # update
            c = self.model.classes[name]
            c.attributes = attrs
            c.methods = methods
        else:
            try:
                self.model.add_class(UMLClass(name=name, attributes=attrs, methods=methods))
            except ValueError as e:
                QMessageBox.warning(self, "Error", str(e))
        self.refresh_class_list()

    def on_delete_class(self):
        name = self.class_list.currentItem().text() if self.class_list.currentItem() else None
        if not name:
            QMessageBox.information(self, "Select", "Select a class to delete")
            return
        confirm = QMessageBox.question(self, "Confirm", f"Delete class '{name}' and its relations?")
        if confirm != QMessageBox.Yes:
            return
        self.model.remove_class(name)
        self.refresh_class_list()
        self.image_label.clear()
        self.image_label.setText("Rendered diagram will appear here")

    def on_add_relation(self):
        src = self.src_combo.currentText().strip()
        dst = self.dst_combo.currentText().strip()
        rel_type = self.rel_type_combo.currentText()
        label = self.rel_label_edit.text().strip()

        if not src or not dst:
            QMessageBox.warning(self, "Missing", "Choose both source and target classes")
            return
        try:
            self.model.add_relation(Relation(src=src, dst=dst, rel_type=rel_type, label=label))
        except KeyError as e:
            QMessageBox.warning(self, "Error", str(e))
        self._refresh_combo_boxes()

    def on_delete_relation(self):
        idx = self.relation_list.currentRow()
        if idx < 0:
            QMessageBox.information(self, "Select", "Select a relation to delete")
            return
        del self.model.relations[idx]
        self._refresh_combo_boxes()

    def on_render(self):
        if not self.model.classes:
            QMessageBox.information(self, "Empty", "Add at least one class to render")
            return
        dot = self.model.to_dot()
        try:
            png_bytes = dot.pipe(format='png')
        except graphviz.backend.ExecutableNotFound:
            QMessageBox.critical(self, "Graphviz not found", "Graphviz 'dot' executable not found. Make sure Graphviz is installed and on PATH.")
            return
        if not png_bytes:
            QMessageBox.critical(self, "Render failed", "No output from graphviz")
            return
        img = QImage.fromData(png_bytes, "PNG")
        if img.isNull():
            QMessageBox.critical(self, "Image error", "Could not create image from graphviz output")
            return
        pix = QPixmap.fromImage(img)
        self.image_label.setPixmap(pix.scaled(self.image_label.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def on_export_png(self):
        # Render and save to a temporary path then ask user where to save
        if not self.model.classes:
            QMessageBox.information(self, "Empty", "Add classes then render")
            return
        dot = self.model.to_dot()
        try:
            png_bytes = dot.pipe(format='png')
        except graphviz.backend.ExecutableNotFound:
            QMessageBox.critical(self, "Graphviz not found", "Graphviz 'dot' executable not found.")
            return
        # Save to a file selected by user
        from PyQt5.QtWidgets import QFileDialog
        fn, _ = QFileDialog.getSaveFileName(self, "Save diagram as PNG", "diagram.png", "PNG Files (*.png)")
        if fn:
            try:
                with open(fn, "wb") as f:
                    f.write(png_bytes)
                QMessageBox.information(self, "Saved", f"Saved diagram to {fn}")
            except Exception as e:
                QMessageBox.critical(self, "Save error", str(e))

def main():
    app = QApplication(sys.argv)
    w = MainWindow()
    w.show()
    # Add sample data to demonstrate
    w.model.add_class(UMLClass(name="Person", attributes=["+name: str", "+age: int"], methods=["+greet()"]))
    w.model.add_class(UMLClass(name="Student", attributes=["+student_id: int"], methods=["+study()"]))
    w.model.add_relation(Relation(src="Student", dst="Person", rel_type="inheritance", label="extends"))
    w.refresh_class_list()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()