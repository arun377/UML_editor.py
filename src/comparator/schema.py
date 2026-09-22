from enum import Enum


class StructuralComparisonType(Enum):
    EditDistance = "EditDistance"
    NodeEdgeAttribute = "NodeEdgeAttribute"
    GatewayPatternSimilarity = "GatewayPatternSimilarity"
    CommonSubprocessFlows = "CommonSubprocessFlows"
    


class BehaviourComparisionType(Enum):
    pass


class ComparatorType(Enum):
    STRUCTURAL = "STRUCTURAL"
    BEHAVIOURAL = "BEHAVIOURAL"
    CONFORMANCE = "CONFORMANCE"
    UNKNOWN = STRUCTURAL