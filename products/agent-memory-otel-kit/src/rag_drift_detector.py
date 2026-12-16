"""
RAG Retrieval Drift & Duplicate Loop Detector.
Prevents agents from running 14x redundant RAG searches in a single session.
Zero external dependencies.
"""

import re
from typing import Dict, List, Set, Tuple

STOP_WORDS = {
    "the", "a", "an", "is", "are", "was", "were", "in", "on", "at", "to", "for",
    "of", "and", "or", "how", "what", "why", "with", "from", "by", "this", "that",
}


class RagDriftDetector:
    def __init__(
        self,
        similarity_threshold: float = 0.72,
        max_similar_queries: int = 2,
        max_doc_overlap_ratio: float = 0.80,
    ):
        self.similarity_threshold = similarity_threshold
        self.max_similar_queries = max_similar_queries
        self.max_doc_overlap_ratio = max_doc_overlap_ratio
        self.query_history: List[Tuple[str, Set[str]]] = []
        self.doc_id_history: List[Set[str]] = []

    def _tokenize(self, text: str) -> Set[str]:
        tokens = set(re.findall(r"[a-z0-9_]+", text.lower()))
        return {t for t in tokens if len(t) > 1 and t not in STOP_WORDS}

    def _jaccard(self, a: Set[str], b: Set[str]) -> float:
        if not a or not b:
            return 0.0
        return len(a & b) / len(a | b)

    def check_query(self, query: str) -> Dict:
        tokens = self._tokenize(query)
        similar_count = 0
        max_sim = 0.0

        for _, prev_tokens in self.query_history:
            sim = self._jaccard(tokens, prev_tokens)
            max_sim = max(max_sim, sim)
            if sim >= self.similarity_threshold:
                similar_count += 1

        self.query_history.append((query, tokens))
        if similar_count >= self.max_similar_queries:
            return {
                "allow": False,
                "reason": "DUPLICATE_RAG_QUERY_LOOP",
                "similarity": round(max_sim, 2),
                "hint": "Stop re-querying the same topic. Synthesize from already-retrieved chunks or ask the user for clarification.",
            }
        return {"allow": True, "similarity": round(max_sim, 2)}

    def record_retrieved_docs(self, doc_ids: List[str]) -> Dict:
        current = set(doc_ids)
        overlap_ratio = 0.0
        if self.doc_id_history:
            prev = self.doc_id_history[-1]
            if current and prev:
                overlap_ratio = len(current & prev) / max(len(current), 1)
        self.doc_id_history.append(current)

        if len(self.doc_id_history) >= 3 and overlap_ratio >= self.max_doc_overlap_ratio:
            return {
                "drift_warning": True,
                "overlap_ratio": round(overlap_ratio, 2),
                "message": "Consecutive RAG calls are returning nearly identical chunks. Trigger retrieval circuit breaker.",
            }
        return {"drift_warning": False, "overlap_ratio": round(overlap_ratio, 2)}
