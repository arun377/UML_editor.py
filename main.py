import json
from pathlib import Path
from src.comparator import StructuralComparator
from src.comparator.schema import StructuralComparisonType
from src.utils.plot_structural_comparisions import plot_node_edge_attribute_matching_comparison
from src.utils.process import load_process

process_a = Path(r"data/CorporateLoan_Reniwal.json")
process_b = Path(r"data\AssetTransfer-WealthManagement.json")
process_c = Path(r"data/CorporateLoan_Approval.json")
process_d = Path(r"data\RetailBanking-AccountOpening-Escalation.json")
process_e = Path(r"data\RetailBanking-AccountOpening-Standard.json")
process_f = Path(r"data\process_diagram_uml_json.uml.json")
process_g = Path(r"data/fill.json")
process_h = Path(r"data/process_diagram_uml_json_plus.json")
process_i = Path(r"data/AssetTransfer-WealthManagement_Large.json")
process_j = Path(r"data/Retail_Banking_Asset_Transfer_process_Large.json")
# TODO  fix process prior to comparision, 
# cause LLM is not generating certain keys, which we depend on (even if they are None)

sc = StructuralComparator(
    process_list=[
        load_process(process_f),
        load_process(process_f),
    ],
    structural_comparision_type=StructuralComparisonType.NodeEdgeAttribute,
    show_plot=True
)

comparision_report = sc.compare()

try: 
    print(json.dumps(comparision_report.output, indent=2))
except:
    print(comparision_report.output)


