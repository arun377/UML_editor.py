from enum import Enum


class TextComparisonType(Enum):
    EXACT = "EXACT"                  # Binary exact equality
    FUZZY = "FUZZY"                  # RapidFuzz ratio (normalized)
    LEVENSHTEIN = "LEVENSHTEIN"           # Normalized Levenshtein similarity
    JARO_WINKLER = "JARO_WINKLER"          # Normalized Jaro-Winkler
    JACCARD = "JACCARD"               # Bag-of-words Jaccard similarity
    TFIDF_COSINE = "TFIDF_COSINE"          # TF-IDF vectors cosine similarity
    NGRAM_JACCARD = "NGRAM_JACCARD"         # Character n-gram Jaccard (configurable n)
    SEMANTIC_ST = "SEMANTIC_ST"           # SentenceTransformers cosine similarity