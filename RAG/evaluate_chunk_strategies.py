"""Compare offline RAG chunking strategies against a source-labeled evaluation set."""

from __future__ import annotations

import argparse
import re
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

from rag_demo import Chunk, Document, answer_question, chunk_documents, load_documents


ROOT = Path(__file__).resolve().parent
DEFAULT_FILE = ROOT / "spec.md"

EVAL_SET = [
    (
        "What is the maximum allowed end-to-end ingestion latency for prod_dw.gold_fin_rev_ledger during peak settlement windows?",
        "STTM-FIN-104",
    ),
    (
        "How many hours does a GDPR Right-to-Be-Forgotten erasure request have to move from ERASURE_REQUESTED to CRYPTO_SHREDDED?",
        "STTM-CRM-218",
    ),
    (
        "How often are mTLS 1.3 X.509 SVID certificates rotated by HashiCorp Vault, and what is their maximum TTL?",
        "DRD-SEC-209",
    ),
    (
        "What is the maximum data freshness lag and PagerDuty escalation SLA for a TIER_0 Gold table?",
        "DRD-INF-401",
    ),
    (
        "Why did the team reject Apache Flink on Amazon EKS in favor of Databricks Structured Streaming for revenue attribution?",
        "ADR-FIN-019",
    ),
]

STRATEGIES = (
    ("Small Chunks + Overlap", 200, 40),
    ("Large Chunks + No Overlap", 800, 0),
)

Q5_CONTEXT_FACTS = (
    ("Flink latency advantage", ("sub-second latency",)),
    ("Flink expertise gap", ("dedicated Flink operational expertise",)),
    (
        "Dual-format governance and Unity Catalog RLS",
        ("Iceberg", "Delta tables", "fragmented governance", "row-level security"),
    ),
    (
        "Selected Databricks architecture",
        ("Databricks Structured Streaming", "RocksDB", "Delta MERGE"),
    ),
)


@dataclass(frozen=True)
class QueryResult:
    expected_doc: str
    expected_doc_rank: int | None
    expected_doc_cited: bool
    retrieved_tokens: int
    answer: str
    q5_fact_coverage: tuple[tuple[str, bool], ...] = ()


@dataclass(frozen=True)
class StrategyResult:
    name: str
    chunk_size: int
    overlap: int
    chunks: list[Chunk]
    query_results: list[QueryResult]
    indexed_tokens: int
    source_tokens: int
    average_chunk_tokens: float
    maximum_chunk_tokens: int
    average_retrieved_tokens: float
    maximum_retrieved_tokens: int
    title_header_coverage: int
    title_header_total: int
    metadata_coverage: int
    metadata_total: int
    mid_sentence_boundaries: int
    total_boundaries: int


def _whitespace_token_count(text: str) -> int:
    return len(text.split())


def _evaluate_strategy(
    documents: list[Document],
    *,
    name: str,
    chunk_size: int,
    overlap: int,
    top_k: int,
) -> StrategyResult:
    chunks = chunk_documents(documents, chunk_size=chunk_size, overlap=overlap)
    query_results: list[QueryResult] = []
    retrieved_token_counts: list[int] = []

    for query_index, (question, expected_doc) in enumerate(EVAL_SET):
        result = answer_question(question, chunks, top_k=top_k)
        retrieved = result["results"]
        ranked_doc_ids = [item["chunk"].doc_id for item in retrieved]
        expected_doc_rank = next(
            (
                rank
                for rank, doc_id in enumerate(ranked_doc_ids, start=1)
                if doc_id == expected_doc
            ),
            None,
        )
        retrieved_tokens = sum(
            _whitespace_token_count(item["chunk"].text) for item in retrieved
        )
        retrieved_token_counts.append(retrieved_tokens)
        q5_fact_coverage: tuple[tuple[str, bool], ...] = ()

        if query_index == 4:
            retrieved_context = "\n".join(item["chunk"].text for item in retrieved).casefold()
            q5_fact_coverage = tuple(
                (fact_name, all(term.casefold() in retrieved_context for term in terms))
                for fact_name, terms in Q5_CONTEXT_FACTS
            )

        query_results.append(
            QueryResult(
                expected_doc=expected_doc,
                expected_doc_rank=expected_doc_rank,
                expected_doc_cited=any(
                    citation["doc_id"] == expected_doc
                    for citation in result["citations"]
                ),
                retrieved_tokens=retrieved_tokens,
                answer=result["answer"],
                q5_fact_coverage=q5_fact_coverage,
            )
        )

    source_tokens = sum(_whitespace_token_count(document.content) for document in documents)
    indexed_tokens = sum(_whitespace_token_count(chunk.text) for chunk in chunks)
    chunk_sizes = [_whitespace_token_count(chunk.text) for chunk in chunks]

    chunks_by_doc: dict[str, list[Chunk]] = defaultdict(list)
    for chunk in chunks:
        chunks_by_doc[chunk.doc_id].append(chunk)

    title_header_total = len(chunks_by_doc)
    title_header_coverage = sum(
        " ".join(document.title.split()).casefold()
        in " ".join(chunks_by_doc[document.doc_id][0].text.split()).casefold()
        for document in documents
        if document.doc_id in chunks_by_doc
    )
    metadata_total = len(chunks)
    metadata_coverage = sum(
        bool(chunk.doc_id and chunk.title and chunk.doc_type and chunk.sector)
        for chunk in chunks
    )

    chunk_boundaries = [
        chunk
        for doc_chunks in chunks_by_doc.values()
        for chunk in doc_chunks[:-1]
    ]
    mid_sentence_boundaries = sum(
        re.search(r"[.!?][`*_)]*$", chunk.text.rstrip()) is None
        for chunk in chunk_boundaries
    )

    return StrategyResult(
        name=name,
        chunk_size=chunk_size,
        overlap=overlap,
        chunks=chunks,
        query_results=query_results,
        indexed_tokens=indexed_tokens,
        source_tokens=source_tokens,
        average_chunk_tokens=sum(chunk_sizes) / len(chunk_sizes) if chunk_sizes else 0.0,
        maximum_chunk_tokens=max(chunk_sizes, default=0),
        average_retrieved_tokens=(
            sum(retrieved_token_counts) / len(retrieved_token_counts)
            if retrieved_token_counts
            else 0.0
        ),
        maximum_retrieved_tokens=max(retrieved_token_counts, default=0),
        title_header_coverage=title_header_coverage,
        title_header_total=title_header_total,
        metadata_coverage=metadata_coverage,
        metadata_total=metadata_total,
        mid_sentence_boundaries=mid_sentence_boundaries,
        total_boundaries=len(chunk_boundaries),
    )


def _mrr(results: list[QueryResult]) -> float:
    reciprocal_ranks = [
        1 / result.expected_doc_rank if result.expected_doc_rank is not None else 0.0
        for result in results[:4]
    ]
    return sum(reciprocal_ranks) / len(reciprocal_ranks) if reciprocal_ranks else 0.0


def render_report(
    documents: list[Document],
    results: list[StrategyResult],
    *,
    top_k: int,
    source_path: Path,
) -> str:
    lines = [
        "# Chunk Strategy Evaluation",
        "",
        f"- Source: `{source_path.name}` ({len(documents)} document sections)",
        f"- Retrieval: offline hybrid TF-IDF, top-k = {top_k}",
        "- Chunk sizes and token budgets use whitespace-separated words, matching `rag_demo.py`; these are not model-tokenizer counts.",
        "- This evaluates retrieval and source evidence, not Databricks embeddings or generated LLM answer quality.",
        "",
        "## Chunk count and token budget",
        "",
        "| Strategy | Size / overlap | Chunks | Source tokens | Indexed tokens | Overlap overhead | Avg / max chunk tokens | Avg / max retrieved tokens per question |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for result in results:
        overhead = (
            100 * (result.indexed_tokens - result.source_tokens) / result.source_tokens
            if result.source_tokens
            else 0.0
        )
        lines.append(
            f"| {result.name} | {result.chunk_size} / {result.overlap} "
            f"| {len(result.chunks)} | {result.source_tokens} | {result.indexed_tokens} "
            f"| {overhead:.1f}% | {result.average_chunk_tokens:.1f} / {result.maximum_chunk_tokens} "
            f"| {result.average_retrieved_tokens:.1f} / {result.maximum_retrieved_tokens} |"
        )

    lines.extend(
        [
            "",
            f"## Fact pinpointing (Q1-Q4, expected source in top-{top_k})",
            "",
            "| Question | Expected document | " + " | ".join(result.name for result in results) + " |",
            "|---|---|" + "---:|" * len(results),
        ]
    )
    for question_index, (question, expected_doc) in enumerate(EVAL_SET[:4]):
        cells = []
        for result in results:
            query_result = result.query_results[question_index]
            rank = (
                str(query_result.expected_doc_rank)
                if query_result.expected_doc_rank is not None
                else "miss"
            )
            citation = "correct citation" if query_result.expected_doc_cited else "no/wrong citation"
            cells.append(f"{rank} ({citation})")
        lines.append(
            f"| Q{question_index + 1}: {question} | `{expected_doc}` | "
            + " | ".join(cells)
            + " |"
        )

    lines.extend(
        [
            "",
            "| Strategy | Q1-Q4 source hit@k | Q1-Q4 MRR | Correct source citations |",
            "|---|---:|---:|---:|",
        ]
    )
    for result in results:
        q1_q4 = result.query_results[:4]
        hits = sum(item.expected_doc_rank is not None for item in q1_q4)
        correct_citations = sum(item.expected_doc_cited for item in q1_q4)
        lines.append(
            f"| {result.name} | {hits}/4 | {_mrr(result.query_results):.3f} "
            f"| {correct_citations}/4 |"
        )

    lines.extend(
        [
            "",
            "### Extracted evidence for Q1-Q4",
            "",
            "| Question | Strategy | Source rank | Evidence excerpt |",
            "|---|---|---:|---|",
        ]
    )
    for question_index in range(4):
        for result in results:
            query_result = result.query_results[question_index]
            rank = (
                str(query_result.expected_doc_rank)
                if query_result.expected_doc_rank is not None
                else "miss"
            )
            excerpt = " ".join(query_result.answer.split()).replace("|", "\\|")
            if len(excerpt) > 220:
                excerpt = excerpt[:217] + "..."
            lines.append(
                f"| Q{question_index + 1} | {result.name} | {rank} | {excerpt} |"
            )

    lines.extend(
        [
            "",
            "## Multi-part architectural context (Q5)",
            "",
            "| Strategy | Expected source rank | Context facts retrieved |",
            "|---|---:|---:|",
        ]
    )
    for result in results:
        q5 = result.query_results[4]
        rank = str(q5.expected_doc_rank) if q5.expected_doc_rank is not None else "miss"
        found = sum(covered for _, covered in q5.q5_fact_coverage)
        lines.append(f"| {result.name} | {rank} | {found}/4 |")
        for fact_name, covered in q5.q5_fact_coverage:
            lines.append(
                f"| - {fact_name} |  | {'present' if covered else 'missing'} |"
            )

    lines.extend(
        [
            "",
            "Required Q5 context facts: Flink's sub-second latency; lack of Flink operational expertise; dual Iceberg/Delta formats fragmenting governance and Unity Catalog row-level security; and the selected Databricks Structured Streaming/RocksDB/Delta MERGE approach.",
            "",
            "## Header and boundary risk",
            "",
            "| Strategy | Titles in first chunks | Chunks with source metadata | Non-sentence-ending internal boundaries |",
            "|---|---:|---:|---:|",
        ]
    )
    for result in results:
        boundary_rate = (
            100 * result.mid_sentence_boundaries / result.total_boundaries
            if result.total_boundaries
            else 0.0
        )
        lines.append(
            f"| {result.name} | {result.title_header_coverage}/{result.title_header_total} "
            f"| {result.metadata_coverage}/{result.metadata_total} "
            f"| {result.mid_sentence_boundaries}/{result.total_boundaries} ({boundary_rate:.1f}%) |"
        )

    lines.extend(
        [
            "",
            "Boundary metric counts non-final chunks whose text does not end in sentence punctuation. It is a structural warning signal, not a semantic boundary-quality score. Titles are checked in each document's first chunk; source metadata is checked on every chunk.",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Evaluate small-overlap and large-no-overlap RAG chunk strategies."
    )
    parser.add_argument("--file", type=Path, default=DEFAULT_FILE, help="Markdown or JSON source file")
    parser.add_argument("--top-k", type=int, default=3, help="Retrieved chunks per evaluation question")
    parser.add_argument("--output", type=Path, help="Optional path to save the Markdown report")
    args = parser.parse_args()

    if not args.file.is_file():
        parser.error(f"file not found: {args.file}")
    if args.top_k < 1:
        parser.error("--top-k must be at least 1")

    documents = load_documents(args.file)
    results = [
        _evaluate_strategy(
            documents,
            name=name,
            chunk_size=chunk_size,
            overlap=overlap,
            top_k=args.top_k,
        )
        for name, chunk_size, overlap in STRATEGIES
    ]
    report = render_report(documents, results, top_k=args.top_k, source_path=args.file)
    print(report)
    if args.output:
        args.output.write_text(report, encoding="utf-8")
        print(f"\nWrote {args.output}")


if __name__ == "__main__":
    main()
