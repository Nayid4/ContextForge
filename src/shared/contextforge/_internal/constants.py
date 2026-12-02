"""Named domain and algorithmic constants eliminating magic numbers across ContextForge."""

from __future__ import annotations

# Validation & budget boundaries
MIN_BUNDLE_TOKENS: int = 50
DEFAULT_BUNDLE_MAX_TOKENS: int = 4000
MIN_DOCUMENT_MAX_CHARS: int = 100
DEFAULT_MAX_DOCUMENT_CHARS: int = 250_000

# Chunking parameters
DEFAULT_MAX_CHUNK_CHARS: int = 800
DEFAULT_CHUNK_OVERLAP_CHARS: int = 120
MIN_HEADING_CHUNK_CHARS: int = 120
MIN_SLIDING_WINDOW_CHARS: int = 100
DEFAULT_SLIDING_WINDOW_CHARS: int = 600
DEFAULT_SLIDING_OVERLAP_CHARS: int = 100

# Retrieval & ranking parameters
COLLECTION_OVERSAMPLE_FACTOR: int = 2
HYBRID_CANDIDATE_FACTOR: int = 2
MIN_HYBRID_CANDIDATES: int = 10
DEFAULT_RRF_K: int = 60
DEFAULT_LEXICAL_WEIGHT: float = 0.55
DEFAULT_VECTOR_WEIGHT: float = 0.45
MIN_WEIGHT_SUM: float = 1e-9

# Lexical BM25 & Vector n-gram parameters
DEFAULT_BM25_K1: float = 1.5
DEFAULT_BM25_B: float = 0.75
DEFAULT_VECTOR_DIMS: int = 128
VECTOR_NGRAM_SIZE: int = 3
WORDS_TO_TOKENS_RATIO: float = 1.3

# Pipeline formatting & telemetry
DEFAULT_EXCERPT_CHARS: int = 220
MIN_BUNDLE_QUERY_HITS: int = 5
DEFAULT_EXTRACTIVE_MAX_LINES: int = 6
BUNDLE_ID_HEX_LENGTH: int = 10
SCORE_PRECISION: int = 6
LATENCY_PRECISION: int = 2

# Lifecycle event names
EVENT_INGESTED: str = "knowledge.ingested"
EVENT_SEARCHED: str = "knowledge.searched"
EVENT_RAG_ANSWERED: str = "knowledge.rag_answered"
EVENT_BUNDLE_COMPILED: str = "knowledge.bundle_compiled"
