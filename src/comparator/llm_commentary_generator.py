"""
Optimized commentary generator - 1 LLM call with full context for overall summary
"""

from typing import Any
import json
import re
import google.generativeai as genai
from dataclasses import dataclass
import os
from dotenv import load_dotenv
from langsmith import traceable

load_dotenv()

os.environ["LANGCHAIN_API_KEY"]=os.getenv("LANGCHAIN_API_KEY")

os.environ["LANGCHAIN_TRACING_V2"]= "true"
os.environ["LANGCHAIN_ENDPOINT"]= "https://api.smith.langchain.com"

os.environ["LANGCHAIN_PROJECT"]="uml_editor_ak_version"



@dataclass
class CommentaryConfig:
    api_key: str
    model_name: str = "gemini-2.5-flash"
    max_retries: int = 3

class CommentaryGenerator:
    def __init__(self, config: CommentaryConfig):
        self.config = config
        genai.configure(api_key=config.api_key)
        self.model = genai.GenerativeModel(
            model_name=config.model_name,
            generation_config={
                "temperature": 0.2,
                "max_output_tokens": 8192  # Increased for comprehensive output
            }
        )
        
    
    
    @traceable(name="gemini_generate_commentary", run_type="llm")
    def _call_gemini(self, prompt: str) -> str:
        """Traced wrapper for Gemini API calls"""
        from langsmith import traceable
        from langsmith.run_helpers import get_current_run_tree
        
        print(f" Making traced Gemini call...")
        response = self.model.generate_content(prompt)
        
        # Extract token usage from Gemini response
        try:
            usage_metadata = response.usage_metadata
            prompt_tokens = getattr(usage_metadata, 'prompt_token_count', 0)
            completion_tokens = getattr(usage_metadata, 'candidates_token_count', 0)
            total_tokens = getattr(usage_metadata, 'total_token_count', 0)
            
            # Log to current trace
            run_tree = get_current_run_tree()
            if run_tree:
                run_tree.extra = run_tree.extra or {}
                run_tree.extra["usage"] = {
                    "prompt_tokens": prompt_tokens,
                    "completion_tokens": completion_tokens,
                    "total_tokens": total_tokens
                }
                run_tree.outputs = {"response": response.text[:500]}  # First 500 chars
            
            print(f"   Tokens: {total_tokens} (prompt: {prompt_tokens}, completion: {completion_tokens})")
        except Exception as e:
            print(f"   Could not log token usage: {e}")
        
        return response.text or ""

    def _get_entity_details(self, entity_id: str, process: dict[str, Any]) -> dict[str, Any]:
        for entity in process.get("entities", []):
            if entity["id"] == entity_id:
                return entity
        return {}

    def _extract_full_entity_info(self, entity: dict[str, Any]) -> dict[str, Any]:
        """Extract ALL available information from an entity for LLM context"""
        return {
            "id": entity.get("id", ""),
            "type": entity.get("type", "unknown"),
            "name": entity.get("name", "")[:150],
            "original_text": entity.get("original_text", "")[:300],
            "lane": entity.get("lane", ""),
            "description": entity.get("description", "")[:200],
            "requires_compliance_log": entity.get("requires_compliance_log", False),
            "attributes": entity.get("attributes", {}),
        }

    def _get_process_statistics(self, process: dict[str, Any]) -> dict[str, Any]:
        """Extract comprehensive process-level statistics"""
        entities = process.get("entities", [])
        flows = process.get("flows", [])
        
        type_counts = {}
        for entity in entities:
            etype = entity.get("type", "unknown")
            type_counts[etype] = type_counts.get(etype, 0) + 1
        
        lane_counts = {}
        for entity in entities:
            lane = entity.get("lane", "unassigned")
            lane_counts[lane] = lane_counts.get(lane, 0) + 1
        
        compliance_count = sum(1 for e in entities if e.get("requires_compliance_log", False))
        
        flow_type_counts = {}
        for flow in flows:
            ftype = flow.get("flow_type", "sequence")
            flow_type_counts[ftype] = flow_type_counts.get(ftype, 0) + 1
        
        return {
            "total_entities": len(entities),
            "total_flows": len(flows),
            "entity_type_distribution": type_counts,
            "lane_distribution": lane_counts,
            "compliance_entities": compliance_count,
            "flow_type_distribution": flow_type_counts,
            "process_name": process.get("process_name", "Unnamed Process"),
            "process_description": process.get("description", "")[:200]
        }

    def _create_fallback_explanation(self, match: dict[str, Any]) -> dict[str, Any]:
        """Generate rule-based explanation as fallback"""
        score = match["score"]
        if score > 0.9:
            confidence = "high"
            reason = "Strong semantic match"
        elif score > 0.7:
            confidence = "medium"
            reason = "Moderate semantic match"
        else:
            confidence = "low"
            reason = "Weak semantic match"

        return {
            "match_id": match.get("match_id"),
            "reason": reason,
            "key_similarities": ["Similar element types"],
            "confidence": confidence,
            "generated_by": "fallback"
        }

    def _create_fallback_outlier_analysis(
        self, 
        p1_odd: list[dict], 
        p2_odd: list[dict],
        process_a: dict[str, Any],
        process_b: dict[str, Any]
    ) -> dict[str, Any]:
        """Generate detailed fallback outlier analysis"""
        
        def analyze_outlier(entity_data: dict, process: dict) -> dict:
            entity_id = entity_data.get("entity_id", "")
            entity_details = self._get_entity_details(entity_id, process)
            entity_type = entity_details.get("type", "unknown")
            entity_name = entity_details.get("name", "Unnamed")[:50]
            
            impact_map = {
                "task": "medium",
                "gateway": "high",
                "event": "low",
                "subprocess": "high"
            }
            
            return {
                "entity_id": entity_id,
                "uniqueness_reason": f"Unique {entity_type}: {entity_name}",
                "potential_impact": impact_map.get(entity_type, "medium")
            }
        
        p1_outliers = [analyze_outlier(e, process_a) for e in p1_odd[:5]]
        p2_outliers = [analyze_outlier(e, process_b) for e in p2_odd[:5]]
        
        summary = (
            f"Process A contains {len(p1_odd)} unique entities not found in Process B, "
            f"while Process B has {len(p2_odd)} unique entities. "
            f"These differences may represent process-specific variations or extensions."
        )
        
        return {
            "p1_outliers": p1_outliers,
            "p2_outliers": p2_outliers,
            "outlier_summary": summary
        }

    def generate_node_edge_commentary(
        self,
        process_a: dict[str, Any],
        process_b: dict[str, Any],
        comparison_result: dict[str, Any],
        parallel: bool = False
    ) -> dict[str, Any]:
        """
        Generate ALL commentary in SINGLE LLM call.
        Uses minimal info for match explanations, FULL context for overall summary.
        """
        
        entity_mapping = comparison_result.get("entity_mapping", [])
        odd_entities = comparison_result.get("odd_entities", {})
        
        if not entity_mapping:
            return comparison_result

        print(f" Generating complete commentary in SINGLE LLM call...")

        # Get comprehensive process statistics (for overall summary)
        process_a_stats = self._get_process_statistics(process_a)
        process_b_stats = self._get_process_statistics(process_b)

        # Build MINIMAL match data (just for match explanations)
        matches_minimal = []
        for match in entity_mapping:
            entity_a = self._get_entity_details(match["p1_step_id"], process_a)
            entity_b = self._get_entity_details(match["p2_step_id"], process_b)

            matches_minimal.append({
                "match_id": match.get("match_id"),
                "score": match["score"],
                "step_a": {
                    "type": entity_a.get("type", "task"),
                    "name": entity_a.get("name", "")[:100]
                },
                "step_b": {
                    "type": entity_b.get("type", "task"),
                    "name": entity_b.get("name", "")[:100]
                }
            })

        # Build FULL entity info (for overall summary context)
        all_entities_a_full = [
            self._extract_full_entity_info(e) 
            for e in process_a.get("entities", [])
        ][:10]  # Limit to avoid token overflow
        
        all_entities_b_full = [
            self._extract_full_entity_info(e) 
            for e in process_b.get("entities", [])
        ][:10]

        # Get metrics
        entity_sim = comparison_result.get("entity_similarity", 0)
        flow_sim = comparison_result.get("flow_similarity", 0)
        overall_sim = comparison_result.get("overall_similarity", 0)
        odd_summary = odd_entities.get("summary", {})
        p1_odd = odd_entities.get("p1_odd_entities", [])
        p2_odd = odd_entities.get("p2_odd_entities", [])

        # Prepare minimal outlier details (for outlier analysis)
        p1_outlier_details = []
        for outlier in p1_odd[:5]:
            entity = self._get_entity_details(outlier.get("entity_id", ""), process_a)
            p1_outlier_details.append({
                "entity_id": outlier.get("entity_id"),
                "type": entity.get("type", "unknown"),
                "name": entity.get("name", "")[:100]
            })
        
        p2_outlier_details = []
        for outlier in p2_odd[:5]:
            entity = self._get_entity_details(outlier.get("entity_id", ""), process_b)
            p2_outlier_details.append({
                "entity_id": outlier.get("entity_id"),
                "type": entity.get("type", "unknown"),
                "name": entity.get("name", "")[:100]
            })

        # OPTIMIZED SINGLE PROMPT - sections for different purposes
        prompt = f"""
You are analyzing comprehensive workflow comparison between two business processes.

═══════════════════════════════════════════════════════════════════════════════
SECTION 1: MATCH EXPLANATIONS (use minimal info below)
═══════════════════════════════════════════════════════════════════════════════

MATCHED ENTITIES (type + name only):
{json.dumps(matches_minimal, indent=2)}

For match_explanations: Generate brief explanations based on type and name similarity.

═══════════════════════════════════════════════════════════════════════════════
SECTION 2: OUTLIER ANALYSIS (use minimal info below)
═══════════════════════════════════════════════════════════════════════════════

Process A Outliers: {json.dumps(p1_outlier_details, indent=2) if p1_outlier_details else "[]"}
Process B Outliers: {json.dumps(p2_outlier_details, indent=2) if p2_outlier_details else "[]"}

For outlier_analysis: Explain why each outlier is unique based on type and name.

═══════════════════════════════════════════════════════════════════════════════
SECTION 3: OVERALL SUMMARY (use FULL CONTEXT below)
═══════════════════════════════════════════════════════════════════════════════

 PROCESS A COMPREHENSIVE CONTEXT:
Name: {process_a_stats['process_name']}
Description: {process_a_stats.get('process_description', 'N/A')}
Total Entities: {process_a_stats['total_entities']} | Total Flows: {process_a_stats['total_flows']}
Entity Types: {json.dumps(process_a_stats['entity_type_distribution'])}
Lane Distribution: {json.dumps(process_a_stats['lane_distribution'])}
Compliance Entities: {process_a_stats['compliance_entities']}
Flow Types: {json.dumps(process_a_stats['flow_type_distribution'])}

Sample Entities (with full details):
{json.dumps(all_entities_a_full, indent=2, ensure_ascii=False)}

 PROCESS B COMPREHENSIVE CONTEXT:
Name: {process_b_stats['process_name']}
Description: {process_b_stats.get('process_description', 'N/A')}
Total Entities: {process_b_stats['total_entities']} | Total Flows: {process_b_stats['total_flows']}
Entity Types: {json.dumps(process_b_stats['entity_type_distribution'])}
Lane Distribution: {json.dumps(process_b_stats['lane_distribution'])}
Compliance Entities: {process_b_stats['compliance_entities']}
Flow Types: {json.dumps(process_b_stats['flow_type_distribution'])}

Sample Entities (with full details):
{json.dumps(all_entities_b_full, indent=2, ensure_ascii=False)}

 COMPARISON METRICS:
- Entity Similarity: {entity_sim} | Flow Similarity: {flow_sim} | Overall: {overall_sim}
- Matched: {len(matches_minimal)} | P1 Outliers: {odd_summary.get('p1_odd_count', 0)} | P2 Outliers: {odd_summary.get('p2_odd_count', 0)}

For overall_summary: Use ALL the context above (lanes, compliance, original_text, attributes, 
flow patterns, organizational structure) to generate a comprehensive process comparison summary in MARKDOWN format.

Analyze both processes comprehensively and compare them across multiple dimensions:
- Process Purpose: What business problems do these processes solve?
- Scope & Boundaries: What operational activities are covered? What triggers/completes them?
- Core Flow: The actual end-to-end sequence of activities for each process
- Commonality: What patterns, lanes, compliance checks, and workflows are shared?
- Distinct Characteristics: What makes each process unique (compliance, lanes, business rules, complexity)?
- Key Sub-Processes: Logical groupings of activities for each process

═══════════════════════════════════════════════════════════════════════════════

CRITICAL FORMATTING RULES:
1. Return VALID JSON only - no markdown code blocks, no backticks
2. For multi-line strings (like overall_summary), use \\n for newlines
3. Properly escape all special characters: \\n for newlines, \\t for tabs, \\" for quotes
4. No trailing commas in arrays or objects
5. All string values must be properly quoted and escaped

Example of proper multi-line string formatting:
"overall_summary": "# Title\\n\\n## Section 1\\n[Content here]\\n\\n## Section 2\\n[More content]"


{{
  "match_explanations": [
    {{
      "match_id": 1,
      "reason": "Brief explanation using type+name",
      "key_similarities": ["sim1", "sim2"],
      "confidence": "high|medium|low"
    }}
  ],
  "outlier_analysis": {{
    "p1_outliers": [
      {{
        "entity_id": "id",
        "uniqueness_reason": "Why unique based on type+name",
        "potential_impact": "high|medium|low"
      }}
    ],
    "p2_outliers": [
      {{
        "entity_id": "id",
        "uniqueness_reason": "Why unique based on type+name",
        "potential_impact": "high|medium|low"
      }}
    ],
    "outlier_summary": "2-3 sentence summary"
  }},
  "overall_summary": "# ProcessIQ - Comparison Report

## Process Overview

### Process A: {process_a_stats['process_name']}
[2-3 sentences describing the core business purpose of Process A. Reference SPECIFIC entity types, lanes, and compliance requirements from the full context data provided above.]

### Process B: {process_b_stats['process_name']}
[2-3 sentences describing the core business purpose of Process B. Reference SPECIFIC entity types, lanes, and compliance requirements from the full context data provided above.]

## Process Scope & Boundaries

### Process A 
[3-4 sentences defining: (1) What operational activities Process A covers, (2) What triggers it (mention specific starting entity types from the data), (3) What completes it (mention specific ending entities), (4) What it does NOT cover. Use actual lane names and entity counts from the statistics.]

### Process B 
[3-4 sentences defining: (1) What operational activities Process B covers, (2) What triggers it, (3) What completes it, (4) What it does NOT cover. Use actual lane names and entity counts from the statistics.]

## Commonality Across Processes

[5-6 sentences describing shared patterns across both processes. Reference:
- Common entity types from both entity_type_distribution statistics
- Shared lanes from both lane_distribution statistics
- Similar compliance requirements (note: Process A has {process_a_stats['compliance_entities']} compliance entities, Process B has {process_b_stats['compliance_entities']})
- Matching flow patterns from flow_type_distribution
- Organizational similarities
- Shared approval/verification patterns
Use concrete examples from the sample entities and statistics provided. IMPORTANT: When mentioning step numbers, ALWAYS include the step name as well (e.g., 'Step 3: Review Application' not just 'Step 3').]

## Distinct Characteristics

### Process A Distinct Characteristics
[3-4 sentences highlighting what makes Process A distinct:
- Distinct lanes from lane_distribution
- Specific compliance requirements
- Distinct entity types
- Process complexity indicators
- Special business rules or workflows
Reference specific data from the full context.]

### Process B Distinct Characteristics
[3-4 sentences highlighting what makes Process B distinct:
- Distinct lanes from lane_distribution
- Specific compliance requirements
- Distinct entity types
- Process complexity indicators
- Special business rules or workflows
Reference specific data from the full context.]



## Common Sub-Processes

CRITICAL: Only include sub-processes that represent CONTINUOUS/CONSECUTIVE sequences of matched entities from BOTH processes without any breaks. A common sub-process is a sequence where matched entities flow together continuously - if there's a break or unmatched entity in between, it's NOT a common sub-process. Base this strictly on the matched entities data and their sequential flow order.

- **[Common Sub-Process 1 Name]**: [1-2 sentences describing this continuous sequence of matched entities that flows consecutively in BOTH processes. Mention the specific matched entity names in sequence.]
- **[Common Sub-Process 2 Name]**: [1-2 sentences describing another continuous sequence of matched entities. Mention the specific matched entity names in sequence.]

Note: Only list common sub-processes where matched entities appear consecutively without breaks. If there are no such continuous sequences, state "No continuous common sub-processes identified based on matched entity sequences."
}}

REMEMBER: Use \\n for line breaks in the JSON string, NOT actual newlines!
"""

        try:
            response_text = self._call_gemini(prompt)
            
            # Clean response
            text = re.sub(r'```[a-z]*\n?', '', response_text).replace("```", "").strip()
            match_obj = re.search(r'\{.*\}', text, re.DOTALL)
            
            if match_obj:
                try:
                    full_commentary = json.loads(match_obj.group(0))
                    
                    print(f"   LLM returned keys: {list(full_commentary.keys())}")
                    
                    # Validate structure
                    outlier_analysis = full_commentary.get("outlier_analysis", {})
                    overall_summary = full_commentary.get("overall_summary", {})
                    
                    if not outlier_analysis or not overall_summary:
                        print(f"   Missing key sections, using fallback")
                        raise ValueError("Incomplete response")
                    
                    # Map explanations to matches
                    exp_map = {exp["match_id"]: exp for exp in full_commentary.get("match_explanations", [])}
                    for match in entity_mapping:
                        mid = match.get("match_id")
                        if mid in exp_map:
                            match["explanation"] = exp_map[mid]
                        else:
                            match["explanation"] = self._create_fallback_explanation(
                                next((m for m in matches_minimal if m["match_id"] == mid), match)
                            )
                    
                    print(f"   Generated complete commentary in 1 LLM call")
                    print(f"   Overall summary uses: lanes, compliance, original_text, and full entity context")
                    
                    result = comparison_result.copy()
                    result["entity_mapping"] = entity_mapping
                    result["outlier_commentary"] = full_commentary.get("outlier_analysis", {})
                    result["overall_summary"] = full_commentary.get("overall_summary", {})
                    result["process_statistics"] = {
                        "process_a": process_a_stats,
                        "process_b": process_b_stats
                    }
                    
                    return result
                    
                except json.JSONDecodeError as e:
                    print(f"   JSON parsing failed: {str(e)}")
                    print(f"  Raw text preview: {text[:300]}...")
            else:
                print(f"   No JSON object found in response")
                
        except Exception as e:
            print(f"   LLM call failed: {str(e)}")

        # Fallback
        print(f"  → Using rule-based fallback")
        for i, match in enumerate(entity_mapping):
            if i < len(matches_minimal):
                match["explanation"] = self._create_fallback_explanation(matches_minimal[i])

        outlier_commentary = self._create_fallback_outlier_analysis(p1_odd, p2_odd, process_a, process_b)

        result = comparison_result.copy()
        result["entity_mapping"] = entity_mapping
        result["outlier_commentary"] = outlier_commentary
        result["overall_summary"] = {
            "executive_summary": f"Processes show {overall_sim} similarity. Process A has {process_a_stats['total_entities']} entities across {len(process_a_stats['lane_distribution'])} lanes, while Process B has {process_b_stats['total_entities']} entities across {len(process_b_stats['lane_distribution'])} lanes.",
            "alignment_level": "high" if overall_sim > 0.8 else "medium" if overall_sim > 0.6 else "low",
            "structural_differences": [f"Entity count: {process_a_stats['total_entities']} vs {process_b_stats['total_entities']}"],
            "organizational_differences": [f"Lane distribution varies: {list(process_a_stats['lane_distribution'].keys())} vs {list(process_b_stats['lane_distribution'].keys())}"],
            "key_findings": [f"Found {len(matches_minimal)} matching entities"],
            "recommendations": ["Review process statistics", "Analyze lane distributions"]
        }
        result["process_statistics"] = {
            "process_a": process_a_stats,
            "process_b": process_b_stats
        }

        return result

    def generate_csp_commentary(
        self,
        process_a: dict[str, Any],
        process_b: dict[str, Any],
        subgraphs: list[dict[str, Any]],
        parallel: bool = False
    ) -> dict[str, Any]:
        """
        Generate commentary for Common SubProcess flows.
        Analyzes SPECIFIC matched entities and their flows in common subgraphs.
        """

        print(f" Generating CSP commentary ({len(subgraphs)} subgraphs)...")
        
        # Process each subgraph with minimal calls
        enhanced_subgraphs = []
        for i, subgraph in enumerate(subgraphs):
            mapping = subgraph.get("mapping_subset", [])
            if mapping:
                temp = {
                    "entity_mapping": mapping,
                    "entity_similarity": subgraph.get("score", 0),
                    "flow_similarity": 0,
                    "overall_similarity": subgraph.get("score", 0),
                    "odd_entities": {"summary": {}, "p1_odd_entities": [], "p2_odd_entities": []}
                }
                enhanced = self.generate_node_edge_commentary(process_a, process_b, temp)
                subgraph["mapping_subset"] = enhanced["entity_mapping"]
                print(f"   Processed subgraph {i+1}/{len(subgraphs)}")
            enhanced_subgraphs.append(subgraph)

        # Extract DETAILED information about ACTUAL common flows
        total_subgraphs = len(enhanced_subgraphs)
        avg_similarity = round(sum(sg.get("score", 0) for sg in enhanced_subgraphs) / total_subgraphs, 4) if total_subgraphs else 0

        process_a_stats = self._get_process_statistics(process_a)
        process_b_stats = self._get_process_statistics(process_b)

        # Build detailed view of what's actually in the common subgraphs
        common_flow_details = []
        for i, subgraph in enumerate(enhanced_subgraphs[:5]):  # Top 5 for token limit
            flow_info = {
                "subgraph_id": i + 1,
                "score": subgraph.get("score", 0),
                "size": subgraph.get("size", {}),
                "entities": []
            }
            
            # Get full details of matched entities in this subgraph
            for match in subgraph.get("mapping_subset", []):
                entity_a = self._get_entity_details(match["p1_step_id"], process_a)
                entity_b = self._get_entity_details(match["p2_step_id"], process_b)
                
                flow_info["entities"].append({
                    "match_score": match.get("score", 0),
                    "process_a": {
                        "id": match["p1_step_id"],
                        "type": entity_a.get("type", "unknown"),
                        "name": entity_a.get("name", "")[:100],
                        "lane": entity_a.get("lane", ""),
                        "original_text": entity_a.get("original_text", "")[:150],
                        "compliance": entity_a.get("requires_compliance_log", False)
                    },
                    "process_b": {
                        "id": match["p2_step_id"],
                        "type": entity_b.get("type", "unknown"),
                        "name": entity_b.get("name", "")[:100],
                        "lane": entity_b.get("lane", ""),
                        "original_text": entity_b.get("original_text", "")[:150],
                        "compliance": entity_b.get("requires_compliance_log", False)
                    }
                })
            
            # Get edges/flows in this subgraph
            flow_info["flows_a"] = subgraph.get("a_edges", [])
            flow_info["flows_b"] = subgraph.get("b_edges", [])
            
            common_flow_details.append(flow_info)

        prompt = f"""
Analyze SPECIFIC common subprocess flows found between two business processes.

═══════════════════════════════════════════════════════════════════════════════
PROCESS CONTEXT
═══════════════════════════════════════════════════════════════════════════════
PROCESS A: {process_a_stats['process_name']}
- Total: {process_a_stats['total_entities']} entities, {process_a_stats['total_flows']} flows
- Lanes: {list(process_a_stats['lane_distribution'].keys())}
- Compliance: {process_a_stats['compliance_entities']} entities

PROCESS B: {process_b_stats['process_name']}
- Total: {process_b_stats['total_entities']} entities, {process_b_stats['total_flows']} flows
- Lanes: {list(process_b_stats['lane_distribution'].keys())}
- Compliance: {process_b_stats['compliance_entities']} entities

═══════════════════════════════════════════════════════════════════════════════
COMMON SUBPROCESS FLOWS FOUND (with full entity details)
═══════════════════════════════════════════════════════════════════════════════
Total Subgraphs: {total_subgraphs}
Average Similarity: {avg_similarity}

DETAILED FLOW INFORMATION:
{json.dumps(common_flow_details, indent=2, ensure_ascii=False)}

═══════════════════════════════════════════════════════════════════════════════
ANALYSIS INSTRUCTIONS
═══════════════════════════════════════════════════════════════════════════════

Analyze the SPECIFIC entities and flows shown above. Focus on:

1. **What exact business functions are shared?** 
   - Look at entity names, types, and original_text to identify the actual business steps
   - Example: "Checker Approval → Transfer Closed" represents a verification-to-completion flow

2. **Which organizational roles are involved?**
   - Analyze the 'lane' field to see which departments/roles execute these common flows
   - Are the same lanes used in both processes, or different lanes doing similar work?

3. **Compliance implications**
   - Check 'compliance' field - are these compliance-heavy flows?
   - What regulatory/audit functions are common?

4. **Flow patterns**
   - Look at flows_a and flows_b - what sequence patterns are shared?
   - Are these sequential tasks, approval chains, or parallel operations?

5. **Business significance**
   - Based on the ACTUAL entities found, what does this tell us about process standardization?
   - Can these common flows be leveraged for optimization?

DO NOT make generic statements. Reference SPECIFIC entities, lanes, and flows from the data above.

Return ONLY JSON:
{{
  "overall_summary": "4-5 sentence summary analyzing the SPECIFIC common flows found. Mention actual entity names/types (e.g., 'Checker Approval', 'Transfer Closed'), which lanes are involved, and what business functions they represent. Be concrete and specific.",
  "dominant_patterns": [
    "Pattern 1: Describe using actual entity names and flow sequences from the data",
    "Pattern 2: Reference specific lanes and entity types found"
  ],
  "lane_patterns": [
    "Specific lanes found in common flows (e.g., 'Operations executes Checker Approval in both')"
  ],
  "compliance_patterns": "Analyze the actual compliance entities found. Which specific compliance steps are shared? What does this mean?",
  "shared_business_functions": [
    "Function 1: Based on actual entities (e.g., 'Final approval and transfer closure')",
    "Function 2: Another concrete business function"
  ],
  "overall_confidence": "high|medium|low",
  }}
"""
        try:
            response_text = self._call_gemini(prompt)
            text = re.sub(r'```[a-z]*', '', response_text).replace("```", "").strip()
            match_obj = re.search(r'\{.*\}', text, re.DOTALL)
            if match_obj:
                overall_commentary = json.loads(match_obj.group(0))
                print(f"   Generated flow-specific CSP summary")
            else:
                # Fallback with actual data
                entity_names = []
                for flow in common_flow_details[:3]:
                    for entity in flow.get("entities", [])[:2]:
                        entity_names.append(entity["process_a"]["name"])
                
                overall_commentary = {
                    "overall_summary": f"Found {total_subgraphs} common subgraphs (avg similarity: {avg_similarity}) including entities like: {', '.join(entity_names[:3])}.",
                    "dominant_patterns": ["Approval and closure flows", "Verification sequences"],
                    "overall_confidence": "medium",
                    "shared_business_functions": [f"Entities include: {', '.join(entity_names[:5])}"]
                }
        except Exception as e:
            print(f"   CSP summary generation failed: {str(e)}")
            overall_commentary = {
                "overall_summary": f"Found {total_subgraphs} common subgraphs with {avg_similarity} average similarity.",
                "dominant_patterns": ["Common workflow patterns detected"],
                "overall_confidence": "medium"
            }

        return {
            "subgraphs": enhanced_subgraphs,
            "overall_commentary": overall_commentary,
            "common_flow_details": common_flow_details,  # Include for reference
            "process_statistics": {
                "process_a": process_a_stats,
                "process_b": process_b_stats
            }
        }