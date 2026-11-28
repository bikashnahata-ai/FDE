"""Offline RAG assignment demo using TF-IDF vectors and keyword retrieval."""

from __future__ import annotations

import argparse
import json
import math
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent
DEFAULT_DOCUMENTS = ROOT / "documents.json"
TOKEN_PATTERN = re.compile(r"[a-z0-9]+(?:[._-][a-z0-9]+)*", re.IGNORECASE)
CODE_PATTERN = re.compile(r"^(?:[a-z]+-\d+|[a-z]+_\d+)$", re.IGNORECASE)
STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from",
    "how", "i", "in", "is", "it", "of", "on", "or", "the", "to",
    "was", "what", "when", "where", "which", "who", "with", "s",
}
QUERY_SYNONYMS = {
    "protect": {"masked", "confidential"},
    "protected": {"masked", "confidential"},
    "protection": {"masked", "confidential"},
    "maintained": {"maintains"},
    "settlement": {"settlement_timestamp"},
}
DOC_START_PATTERN = re.compile(
    r"^# DOC_START \| doc_id: ([^|]+) \| doc_type: ([^|]+) \| sector: ([^\r\n]+)\s*$",
    re.MULTILINE,
)


@dataclass(frozen=True)
class Document:
    doc_id: str
    title: str
    doc_type: str
    sector: str
    content: str


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    doc_id: str
    title: str
    doc_type: str
    sector: str
    text: str


def tokenize(text: str) -> list[str]:
    return [match.lower() for match in TOKEN_PATTERN.findall(text)]


def load_documents(path: Path = DEFAULT_DOCUMENTS) -> list[Document]:
    if path.suffix.lower() == ".json":
        rows = json.loads(path.read_text(encoding="utf-8"))
        return [Document(**row) for row in rows]

    text = path.read_text(encoding="utf-8")
    markers = list(DOC_START_PATTERN.finditer(text))
    if not markers:
        title_match = re.search(r"(?m)^#\s+(.+)$", text)
        return [
            Document(
                doc_id=path.stem,
                title=title_match.group(1).strip() if title_match else path.stem,
                doc_type="Markdown",
                sector="General",
                content=text,
            )
        ]

    documents: list[Document] = []
    for index, marker in enumerate(markers):
        end = markers[index + 1].start() if index + 1 < len(markers) else len(text)
        section = text[marker.end() : end].strip()
        title_match = re.search(r"(?m)^##\s+(.+)$", section)
        documents.append(
            Document(
                doc_id=marker.group(1).strip(),
                title=title_match.group(1).strip() if title_match else marker.group(1).strip(),
                doc_type=marker.group(2).strip(),
                sector=marker.group(3).strip(),
                content=section,
            )
        )
    return documents


def chunk_documents(
    documents: list[Document], chunk_size: int = 200, overlap: int = 40
) -> list[Chunk]:
    if chunk_size < 1 or overlap < 0 or overlap >= chunk_size:
        raise ValueError("Require chunk_size > overlap >= 0")

    chunks: list[Chunk] = []
    step = chunk_size - overlap
    for document in documents:
        words = document.content.split()
        for start in range(0, len(words), step):
            section = words[start : start + chunk_size]
            if not section:
                break
            chunks.append(
                Chunk(
                    chunk_id=f"{document.doc_id}-chunk-{len(chunks_for_doc := [c for c in chunks if c.doc_id == document.doc_id]) + 1:02d}",
                    doc_id=document.doc_id,
                    title=document.title,
                    doc_type=document.doc_type,
                    sector=document.sector,
                    text=" ".join(section),
                )
            )
            if start + chunk_size >= len(words):
                break
    return chunks


def semantic_terms(text: str) -> list[str]:
    return [
        token
        for token in tokenize(text)
        if token not in STOP_WORDS and not CODE_PATTERN.fullmatch(token)
    ]


class TfidfIndex:
    """Small transparent sparse-vector index; not a neural embedding model."""

    def __init__(self, chunks: list[Chunk]):
        self.chunks = chunks
        self.idf: dict[str, float] = {}
        self.vectors: list[dict[str, float]] = []
        document_terms = [set(semantic_terms(chunk.text)) for chunk in chunks]
        for terms in document_terms:
            for term in terms:
                self.idf[term] = self.idf.get(term, 0.0) + 1.0
        count = len(chunks)
        self.idf = {
            term: math.log((count + 1) / (frequency + 1)) + 1.0
            for term, frequency in self.idf.items()
        }
        for chunk in chunks:
            frequencies: dict[str, int] = {}
            for term in semantic_terms(chunk.text):
                frequencies[term] = frequencies.get(term, 0) + 1
            vector = {
                term: (1.0 + math.log(frequency)) * self.idf[term]
                for term, frequency in frequencies.items()
            }
            self.vectors.append(self._normalize(vector))

    @staticmethod
    def _normalize(vector: dict[str, float]) -> dict[str, float]:
        norm = math.sqrt(sum(value * value for value in vector.values()))
        return {term: value / norm for term, value in vector.items()} if norm else {}

    def semantic_scores(self, query: str) -> list[float]:
        terms = semantic_terms(query)
        counts: dict[str, int] = {}
        for term in terms:
            counts[term] = counts.get(term, 0) + 1
        query_vector = self._normalize(
            {
                term: (1.0 + math.log(frequency)) * self.idf.get(term, 0.0)
                for term, frequency in counts.items()
                if self.idf.get(term, 0.0)
            }
        )
        return [
            sum(value * vector.get(term, 0.0) for term, value in query_vector.items())
            for vector in self.vectors
        ]


def _keyword_scores(query: str, chunks: list[Chunk]) -> list[float]:
    query_tokens = tokenize(query)
    query_terms = {token for token in query_tokens if token not in STOP_WORDS}
    code_terms = {token for token in query_terms if CODE_PATTERN.fullmatch(token)}
    scores: list[float] = []
    for chunk in chunks:
        chunk_terms = set(tokenize(chunk.text))
        matched = query_terms & chunk_terms
        score = len(matched) / max(len(query_terms), 1)
        if code_terms & chunk_terms:
            score += 4.0
        scores.append(score)
    return scores


def retrieve(
    query: str,
    chunks: list[Chunk],
    top_k: int = 3,
    *,
    mode: str = "hybrid",
    doc_type: str | None = None,
    sector: str | None = None,
) -> list[dict[str, Any]]:
    filtered = [
        (index, chunk)
        for index, chunk in enumerate(chunks)
        if (doc_type is None or chunk.doc_type == doc_type)
        and (sector is None or chunk.sector == sector)
    ]
    if not filtered:
        return []

    selected_chunks = [chunk for _, chunk in filtered]
    semantic = TfidfIndex(selected_chunks).semantic_scores(query)
    keyword = _keyword_scores(query, selected_chunks)
    if mode not in {"semantic", "hybrid"}:
        raise ValueError("mode must be 'semantic' or 'hybrid'")

    scored: list[dict[str, Any]] = []
    for chunk, semantic_score, keyword_score in zip(selected_chunks, semantic, keyword):
        score = semantic_score if mode == "semantic" else semantic_score + keyword_score
        scored.append(
            {
                "chunk": chunk,
                "score": score,
                "semantic_score": semantic_score,
                "keyword_score": keyword_score,
            }
        )
    scored.sort(key=lambda result: result["score"], reverse=True)
    return scored[:top_k]


def _best_evidence_sentence(query: str, chunks: list[dict[str, Any]]) -> str | None:
    query_terms = set(semantic_terms(query)) | {
        token for token in tokenize(query) if CODE_PATTERN.fullmatch(token)
    }
    expanded_terms = query_terms | set().union(
        *(QUERY_SYNONYMS.get(term, set()) for term in query_terms)
    )
    candidates: list[tuple[int, int, str]] = []
    for result in chunks:
        for sentence in re.split(r"(?<=[.!?])\s+", result["chunk"].text):
            sentence_terms = set(tokenize(sentence))
            overlap = len(expanded_terms & sentence_terms)
            weighted_overlap = len(query_terms & sentence_terms) + 2 * len(
                (expanded_terms - query_terms) & sentence_terms
            )
            if overlap:
                candidates.append((weighted_overlap, overlap, sentence.strip()))
    _, best_overlap, best_sentence = max(
        candidates, default=(0, 0, ""), key=lambda item: item[0]
    )
    if best_overlap < 2 or best_overlap / max(len(query_terms), 1) < 0.3:
        return None
    return best_sentence or None


def answer_question(
    query: str,
    chunks: list[Chunk],
    *,
    mode: str = "hybrid",
    doc_type: str | None = None,
    sector: str | None = None,
    top_k: int = 3,
) -> dict[str, Any]:
    results = retrieve(
        query, chunks, top_k=top_k, mode=mode, doc_type=doc_type, sector=sector
    )
    evidence = _best_evidence_sentence(query, results)
    if evidence is None:
        return {"answer": "I could not find evidence for that in the source documents.", "citations": [], "results": results}

    citation_chunks = [
        result["chunk"]
        for result in results
        if evidence in result["chunk"].text
    ]
    citations = [
        {
            "doc_id": chunk.doc_id,
            "title": chunk.title,
            "chunk_id": chunk.chunk_id,
        }
        for chunk in citation_chunks[:1]
    ]
    return {"answer": evidence, "citations": citations, "results": results}


QUESTIONS = [
    {
        "question": "What target field does mapping CUST-017 populate?",
        "expected_doc": "customer_sttm",
    },
    {
        "question": "At what time is the customer dataset refreshed?",
        "expected_doc": "customer_drd",
    },
    {
        "question": "Which values are allowed for customer account status?",
        "expected_doc": "customer_sttm",
    },
    {
        "question": "How is the customer email field protected?",
        "expected_doc": "customer_drd",
    },
    {
        "question": "What was the company's 2024 global revenue?",
        "expected_doc": None,
    },
]


def evaluate(chunks: list[Chunk], questions: list[dict[str, Any]] = QUESTIONS) -> dict[str, float]:
    reciprocal_ranks: list[float] = []
    hits = 0
    answerable = 0
    abstentions = 0
    for item in questions:
        expected = item["expected_doc"]
        results = retrieve(item["question"], chunks, top_k=3)
        ranked_docs = [result["chunk"].doc_id for result in results]
        if expected is None:
            abstentions += not bool(_best_evidence_sentence(item["question"], results))
            continue
        answerable += 1
        hits += expected in ranked_docs
        rank = next((index + 1 for index, doc_id in enumerate(ranked_docs) if doc_id == expected), None)
        reciprocal_ranks.append(1.0 / rank if rank else 0.0)
    return {
        "recall_at_3": hits / answerable if answerable else 0.0,
        "mrr": sum(reciprocal_ranks) / len(reciprocal_ranks) if reciprocal_ranks else 0.0,
        "unsupported_abstained": float(abstentions),
    }


def run_demo() -> str:
    documents = load_documents()
    small_chunks = chunk_documents(documents, chunk_size=80, overlap=16)
    large_chunks = chunk_documents(documents, chunk_size=240, overlap=48)
    small_metrics = evaluate(small_chunks)
    large_metrics = evaluate(large_chunks)

    lines = [
        "# RAG Assignment Results",
        "",
        "Dataset: synthetic customer STTM/DRD reference documents.",
        "Vector representation: local TF-IDF sparse vectors (offline proxy, not neural embeddings).",
        "",
        "## Chunking comparison",
        "",
        "| Strategy | Chunk size / overlap (whitespace tokens) | Chunks | Recall@3 | MRR | Unsupported abstained |",
        "|---|---:|---:|---:|---:|---:|",
        f"| Small | 80 / 16 | {len(small_chunks)} | {small_metrics['recall_at_3']:.2f} | {small_metrics['mrr']:.2f} | {int(small_metrics['unsupported_abstained'])}/1 |",
        f"| Large | 240 / 48 | {len(large_chunks)} | {large_metrics['recall_at_3']:.2f} | {large_metrics['mrr']:.2f} | {int(large_metrics['unsupported_abstained'])}/1 |",
        "",
        "## Five test questions",
        "",
    ]
    for item in QUESTIONS:
        result = answer_question(item["question"], small_chunks)
        if item["expected_doc"] is None:
            lines.extend([f"**Q:** {item['question']}", f"**A:** {result['answer']}", "**Citation:** none", ""])
        else:
            citation = result["citations"][0] if result["citations"] else None
            citation_text = (
                f"`{citation['doc_id']}`, `{citation['chunk_id']}`"
                if citation
                else "none"
            )
            lines.extend(
                [
                    f"**Q:** {item['question']}",
                    f"**A:** {result['answer']}",
                    f"**Citation:** {citation_text}",
                    "",
                ]
            )

    filtered = answer_question(
        "At what time is the customer dataset refreshed?",
        small_chunks,
        doc_type="DRD",
        sector="Retail",
    )
    lines.extend(
        [
            "## Metadata-filtered retrieval",
            "",
            f"Filter: `doc_type=DRD`, `sector=Retail`. Answer: {filtered['answer']}",
            f"Citation: `{filtered['citations'][0]['doc_id']}` / `{filtered['citations'][0]['chunk_id']}`" if filtered["citations"] else "Citation: none",
            "",
        ]
    )

    exact_query = "CUST-044"
    semantic_result = retrieve(exact_query, small_chunks, top_k=1, mode="semantic")
    hybrid_result = retrieve(exact_query, small_chunks, top_k=1, mode="hybrid")
    lines.extend(
        [
            "## Hybrid retrieval: exact identifier",
            "",
            f"Query: `{exact_query}`",
            f"Semantic top-1: `{semantic_result[0]['chunk'].doc_id}` / `{semantic_result[0]['chunk'].chunk_id}`",
            f"Hybrid top-1: `{hybrid_result[0]['chunk'].doc_id}` / `{hybrid_result[0]['chunk'].chunk_id}`",
            "",
            "The vector representation intentionally omits code-shaped IDs; keyword matching preserves exact identifier lookup.",
            "",
            "## Chunking note",
            "",
            "Both strategies tie on Recall@3 and MRR for this five-question sample, so the measurements do not establish a winner. The smaller strategy is a reasonable fit for precise field-level lookups because it keeps mapping rows more isolated; the larger strategy carries more surrounding context and uses fewer chunks. Use a larger, chunk-level labeled evaluation set before choosing for production.",
            "",
        ]
    )
    return "\n".join(lines)


def query_file(
    path: Path,
    question: str,
    *,
    chunk_size: int = 200,
    overlap: int = 40,
    top_k: int = 3,
    doc_type: str | None = None,
    sector: str | None = None,
) -> dict[str, Any]:
    documents = load_documents(path)
    chunks = chunk_documents(documents, chunk_size=chunk_size, overlap=overlap)
    return answer_question(
        question,
        chunks,
        doc_type=doc_type,
        sector=sector,
        top_k=top_k,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Ask questions over local RAG documents.")
    parser.add_argument("--file", type=Path, help="JSON or Markdown source document")
    parser.add_argument("--question", help="Ask one question, then exit")
    parser.add_argument("--chunk-size", type=int, default=200, help="Whitespace tokens per chunk")
    parser.add_argument("--overlap", type=int, default=40, help="Overlapping tokens between chunks")
    parser.add_argument("--top-k", type=int, default=3, help="Number of retrieved chunks")
    parser.add_argument("--doc-type", help="Filter by document type metadata")
    parser.add_argument("--sector", help="Filter by sector metadata")
    args = parser.parse_args()

    if args.file is None:
        report = run_demo()
        output = ROOT / "results.md"
        output.write_text(report, encoding="utf-8")
        print(report)
        print(f"\nWrote {output.name}")
        return

    if not args.file.is_file():
        parser.error(f"file not found: {args.file}")
    if args.top_k < 1:
        parser.error("--top-k must be at least 1")

    documents = load_documents(args.file)
    chunks = chunk_documents(documents, chunk_size=args.chunk_size, overlap=args.overlap)
    print(f"Loaded {len(documents)} document section(s), indexed as {len(chunks)} chunks from {args.file.name}.")

    def ask(question: str) -> None:
        result = answer_question(
            question,
            chunks,
            doc_type=args.doc_type,
            sector=args.sector,
            top_k=args.top_k,
        )
        print(f"\nAnswer: {result['answer']}")
        if result["citations"]:
            for citation in result["citations"]:
                print(
                    f"Source: {citation['doc_id']} | {citation['title']} | "
                    f"{citation['chunk_id']}"
                )
        else:
            print("Source: none")
        if result["results"]:
            print("Retrieved evidence:")
            for item in result["results"]:
                chunk = item["chunk"]
                preview = re.sub(r"\s+", " ", chunk.text)
                if len(preview) > 280:
                    preview = f"{preview[:277]}..."
                print(
                    f"- [{chunk.doc_id} / {chunk.chunk_id}] "
                    f"score={item['score']:.3f}: {preview}"
                )

    if args.question:
        ask(args.question)
        return

    print("Ask a question. Enter 'quit' to exit.")
    while True:
        try:
            question = input("\nQuestion> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if question.lower() in {"quit", "exit"}:
            break
        if question:
            ask(question)


if __name__ == "__main__":
    main()