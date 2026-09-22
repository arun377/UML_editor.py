from typing import Any
import json

from .schema import ComparatorType, StructuralComparisonType
from .base import BaseComparator, ComparatorResult
from .algos import (
    EditDistanceComparision,
    NodeEdgeAttributeComparision,
    CommonSubProcessFlows,
)
from .llm_commentary_generator import CommentaryGenerator, CommentaryConfig
from src.utils.plot_structural_comparisions import (
    plot_ed_comparison,
    plot_node_edge_attribute_matching_comparison,
    plot_common_subprocess_flows
)
from dotenv import load_dotenv
import os

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
print("checking" * 80)
print(api_key)


class StructuralComparator(BaseComparator):
    def __init__(
        self,
        process_list: list[dict[str, Any]],
        structural_comparision_type: StructuralComparisonType,
        show_plot: bool = False,
        enable_llm_commentary: bool = True,
        similarity_threshold: float = 0.7,  # NEW: Adjustable similarity threshold
        dissimilarity_threshold: float = 0.5,  # NEW: Adjustable dissimilarity threshold
    ):
        """
        Structurally Comparator Base Class

        Supported Comparision Type:
            - Edit Distance Comparision
            - Node Edge Attribute Comparision
            - Common Subprocess Flows
            
        Args:
            process_list: List of process dictionaries to compare
            structural_comparision_type: Type of structural comparison
            show_plot: Whether to display plots
            enable_llm_commentary: Whether to generate LLM commentary
            similarity_threshold: Minimum score for entity matching (default: 0.7)
            dissimilarity_threshold: Maximum score for dissimilarity detection (default: 0.5)
        """
        super().__init__(process_list, comparator_type=ComparatorType.STRUCTURAL)
        self.process_a = process_list[0]
        self.process_b = process_list[1]
        
        # Extract process IDs
        self.process_a_id = self.process_a.get("process_id", "process_a")
        self.process_b_id = self.process_b.get("process_id", "process_b")
        
        self.structural_comparision_type = structural_comparision_type
        self.show_plot = show_plot
        self.enable_llm_commentary = enable_llm_commentary
        
        # NEW: Store thresholds
        self.similarity_threshold = similarity_threshold
        self.dissimilarity_threshold = dissimilarity_threshold
        
        # Initialize LLM commentary generator if enabled
        self.commentary_generator = None
        if self.enable_llm_commentary:
            # Merge default config with user overrides
            default_config = {
                "api_key": api_key,
                "model_name": "gemini-2.5-flash",
            }
            
            config = CommentaryConfig(**default_config)
            self.commentary_generator = CommentaryGenerator(config)

    def compare(self):
        comparison_result: Any = {}
        match self.structural_comparision_type:
            case StructuralComparisonType.NodeEdgeAttribute:
                node_edge_attribute_comparision = NodeEdgeAttributeComparision(
                    self.process_a,
                    self.process_b,
                    process_a_id=self.process_a_id,
                    process_b_id=self.process_b_id,
                    similarity_threshold=self.similarity_threshold,  # NEW: Pass threshold
                    dissimilarity_threshold=self.dissimilarity_threshold,  # NEW: Pass threshold
                )
                comparison_result = node_edge_attribute_comparision.compare()
                entity_sim = comparison_result.get("entity_similarity", 0)
                flow_sim = comparison_result.get("flow_similarity", 0)
                overall_similarity = round((entity_sim + flow_sim) / 2, 4)
                comparison_result["overall_similarity"] = overall_similarity
                
                if self.enable_llm_commentary and self.commentary_generator:
                    print("\n" + "=" * 80)
                    print("Generating LLM explanations for entity matches...")
                    print("=" * 80)
                    comparison_result = self.commentary_generator.generate_node_edge_commentary(
                        self.process_a,
                        self.process_b,
                        comparison_result,
                        parallel=True
                    )
                    print("✓ Explanations generated successfully")
                
                if self.show_plot:
                    plot_node_edge_attribute_matching_comparison(
                        self.process_a,
                        self.process_b,
                        comparison_result["entity_mapping"],
                    )
                    
            case StructuralComparisonType.EditDistance:
                edit_distance = EditDistanceComparision(self.process_a, self.process_b)
                comparison_result = edit_distance.compare()
                if self.show_plot:
                    plot_ed_comparison()

            case StructuralComparisonType.CommonSubprocessFlows:
                common_flows = CommonSubProcessFlows(
                    self.process_a,
                    self.process_b,
                    process_a_id=self.process_a_id,
                    process_b_id=self.process_b_id,
                )
                subgraphs = common_flows.find_common_subprocess_flows()
                
                if self.enable_llm_commentary and self.commentary_generator:
                    print("\n" + "=" * 80)
                    print("Generating LLM explanations for common subprocess flows...")
                    print("=" * 80)
                    comparison_result = self.commentary_generator.generate_csp_commentary(
                        self.process_a,
                        self.process_b,
                        subgraphs,
                        parallel=True
                    )
                    print("✓ Explanations generated successfully")
                else:
                    comparison_result = subgraphs

                if self.show_plot:
                    plot_common_subprocess_flows(
                        comparison_result,
                        self.process_a,
                        self.process_b
                    )

        print("=" * 80)
        print(f"Comparison Type: {self.structural_comparision_type}")
        print("=" * 80)
        print(json.dumps(comparison_result, indent=2, ensure_ascii=False))
        print("=" * 80)

        return ComparatorResult(output=comparison_result)
    
    def compare_as_json(self) -> str:
        result = self.compare()
        return json.dumps(result.output, indent=2, ensure_ascii=False)