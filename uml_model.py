from dataclasses import dataclass, field
from typing import List, Dict
import graphviz
import json


@dataclass
class UMLClass:
    """Represents a UML class with attributes and methods"""
    name: str
    attributes: List[str] = field(default_factory=list)
    methods: List[str] = field(default_factory=list)
    x: float = 0.0
    y: float = 0.0


@dataclass
class Relation:
    """Represents a relationship between two UML classes"""
    src: str
    dst: str
    rel_type: str  # "association", "inheritance", "composition", "aggregation"
    label: str = ""


class UMLModel:
    """Main data model for UML diagram"""
    
    def __init__(self):
        self.classes: Dict[str, UMLClass] = {}
        self.relations: List[Relation] = []

    def add_class(self, uml_class: UMLClass):
        """Add a new class to the model"""
        self.classes[uml_class.name] = uml_class

    def update_class(self, old_name: str, new_class: UMLClass):
        """Update an existing class (handles renaming)"""
        if old_name != new_class.name and new_class.name in self.classes:
            raise ValueError(f"Class '{new_class.name}' already exists.")
        
        # Update relations if class is renamed
        if old_name != new_class.name:
            for rel in self.relations:
                if rel.src == old_name:
                    rel.src = new_class.name
                if rel.dst == old_name:
                    rel.dst = new_class.name
            del self.classes[old_name]
        
        self.classes[new_class.name] = new_class

    def remove_class(self, name: str):
        """Remove a class and all its relations"""
        if name in self.classes:
            del self.classes[name]
            self.relations = [r for r in self.relations 
                            if r.src != name and r.dst != name]

    def add_relation(self, rel: Relation):
        """Add a relationship between two classes"""
        if rel.src not in self.classes or rel.dst not in self.classes:
            raise ValueError("Both classes must exist before creating a relation.")
        
        # Check if relation already exists
        for existing in self.relations:
            if (existing.src == rel.src and existing.dst == rel.dst and 
                existing.rel_type == rel.rel_type):
                return  # Relation already exists
        
        self.relations.append(rel)

    def remove_relation(self, src: str, dst: str):
        """Remove a specific relation"""
        self.relations = [r for r in self.relations 
                        if not (r.src == src and r.dst == dst)]

    def get_class(self, name: str) -> UMLClass:
        """Get a class by name"""
        return self.classes.get(name)

    def to_dot(self) -> graphviz.Digraph:
        """Convert model to Graphviz diagram"""
        dot = graphviz.Digraph(format="png")
        dot.attr("graph", rankdir="TB", splines="ortho", nodesep="1.0", ranksep="1.0")
        dot.attr("node", shape="plaintext", fontname="Arial")

        # Add classes as HTML tables
        for name, c in self.classes.items():
            attr_html = "<br/>".join(c.attributes) if c.attributes else " "
            meth_html = "<br/>".join(c.methods) if c.methods else " "
            
            label = f"""<
            <table border="0" cellborder="1" cellspacing="0" cellpadding="4">
                <tr><td bgcolor="lightblue"><b>{name}</b></td></tr>
                <tr><td align="left">{attr_html}</td></tr>
                <tr><td align="left">{meth_html}</td></tr>
            </table>>"""
            dot.node(name, label=label)

        # Add relations
        for r in self.relations:
            if r.rel_type == "inheritance":
                dot.edge(r.src, r.dst, arrowhead="empty", label=r.label)
            elif r.rel_type == "composition":
                dot.edge(r.src, r.dst, arrowhead="diamond", label=r.label)
            elif r.rel_type == "aggregation":
                dot.edge(r.src, r.dst, arrowhead="odiamond", label=r.label)
            else:  # association
                dot.edge(r.src, r.dst, arrowhead="vee", label=r.label)

        return dot

    def clear(self):
        """Clear all classes and relations"""
        self.classes.clear()
        self.relations.clear()
        
    def to_json(self) -> str:
        """Export model to JSON string"""
        data = {
            'classes': [
                {
                    'name': c.name,
                    'attributes': c.attributes,
                    'methods': c.methods,
                    'x': c.x,
                    'y': c.y
                }
                for c in self.classes.values()
            ],
            'relations': [
                {
                    'src': r.src,
                    'dst': r.dst,
                    'rel_type': r.rel_type,
                    'label': r.label
                }
                for r in self.relations
            ]
        }
        return json.dumps(data, indent=2)

    def from_json(self, json_str: str):
        """Load model from JSON string"""
        self.clear()
        data = json.loads(json_str)
        
        # Load classes
        for class_data in data.get('classes', []):
            uml_class = UMLClass(
                name=class_data['name'],
                attributes=class_data.get('attributes', []),
                methods=class_data.get('methods', []),
                x=class_data.get('x', 0.0),
                y=class_data.get('y', 0.0)
            )
            self.add_class(uml_class)
        
        # Load relations
        for rel_data in data.get('relations', []):
            relation = Relation(
                src=rel_data['src'],
                dst=rel_data['dst'],
                rel_type=rel_data['rel_type'],
                label=rel_data.get('label', '')
            )
            try:
                self.add_relation(relation)
            except ValueError:
                pass  # Skip invalid relations

    def save_to_file(self, file_path: str):
        """Save model to a file"""
        with open(file_path, 'w') as f:
            f.write(self.to_json())

    def load_from_file(self, file_path: str):
        """Load model from a file"""
        with open(file_path, 'r') as f:
            json_str = f.read()
        self.from_json(json_str)    