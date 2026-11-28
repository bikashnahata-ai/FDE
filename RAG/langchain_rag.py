"""LangChain RAG CLI for Markdown/JSON documents using Databricks endpoints."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
from typing import Sequence

from langchain.retrievers import EnsembleRetriever
from langchain_community.vectorstores import Chroma
from langchain_community.retrievers import BM25Retriever
from langchain_core.documents import Document as LCDocument
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import Runnable, RunnableLambda, RunnablePassthrough
from langchain_databricks import DatabricksEmbeddings
from langchain_openai import ChatOpenAI
from langchain_text_splitters import RecursiveCharacterTextSplitter

from rag_demo import load_documents


ROOT = Path(__file__).resolve().parent
DEFAULT_FILE = ROOT / "spec.md"
DEFAULT_EMBEDDING_ENDPOINT = "databricks-bge-large-en"
DEFAULT_CHAT_MODEL = "workspace.default.meta_llama_70b"
DEFAULT_CHUNK_SIZE = 600
DEFAULT_CHUNK_OVERLAP = 100
UNITY_GATEWAY_API_PATH = "/ai-gateway/mlflow/v1"

PROMPT = PromptTemplate.from_template(
    """You are a technical assistant. Answer using only facts supported by the context.
If the context does not contain enough information, say: "I could not find that in the provided documents."
Do not use outside knowledge. Cite every factual answer using the exact source ID(s),
for example [STTM-FIN-104]. Do not invent source IDs.

Context:
{context}

Question: {question}

Answer with citations:"""
)


def load_langchain_documents(
    path: Path,
    *,
    doc_type: str | None = None,
    sector: str | None = None,
) -> list[LCDocument]:
    source_documents = load_documents(path)
    return [
        LCDocument(
            page_content=document.content,
            metadata={
                "source": document.doc_id,
                "title": document.title,
                "doc_type": document.doc_type,
                "sector": document.sector,
            },
        )
        for document in source_documents
        if (doc_type is None or document.doc_type.casefold() == doc_type.casefold())
        and (sector is None or document.sector.casefold() == sector.casefold())
    ]


def format_docs(documents: Sequence[LCDocument]) -> str:
    return "\n\n".join(
        "Source: {source}\nTitle: {title}\nContent:\n{content}".format(
            source=document.metadata.get("source", "unknown"),
            title=document.metadata.get("title", "Untitled"),
            content=document.page_content,
        )
        for document in documents
    )


def build_retriever(
    vector_retriever: Runnable[str, list[LCDocument]],
    documents: Sequence[LCDocument],
    *,
    top_k: int,
    hybrid: bool,
) -> Runnable[str, list[LCDocument]]:
    if not hybrid:
        return vector_retriever

    bm25_retriever = BM25Retriever.from_documents(list(documents), k=top_k)
    ensemble_retriever = EnsembleRetriever(
        retrievers=[vector_retriever, bm25_retriever],
        weights=[0.5, 0.5],
    )
    return ensemble_retriever | RunnableLambda(lambda results: results[:top_k])


def build_rag_chain(
    documents: Sequence[LCDocument],
    *,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
    top_k: int = 2,
    embedding_endpoint: str = DEFAULT_EMBEDDING_ENDPOINT,
    chat_model: str = DEFAULT_CHAT_MODEL,
    hybrid: bool = False,
):
    if not documents:
        raise ValueError("No source documents match the selected file and metadata filters.")
    if chunk_size < 1 or chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError("Require chunk_size > chunk_overlap >= 0")
    if top_k < 1:
        raise ValueError("top_k must be at least 1")

    embeddings = DatabricksEmbeddings(endpoint=embedding_endpoint)
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        add_start_index=True,
    )
    chunks = splitter.split_documents(list(documents))
    vectorstore = Chroma.from_documents(documents=chunks, embedding=embeddings)
    vector_retriever = vectorstore.as_retriever(search_kwargs={"k": top_k})
    retriever = build_retriever(
        vector_retriever,
        chunks,
        top_k=top_k,
        hybrid=hybrid,
    )
    llm = ChatOpenAI(
        model=chat_model,
        base_url=f"{os.environ['DATABRICKS_HOST'].rstrip('/')}{UNITY_GATEWAY_API_PATH}",
        api_key=os.environ["DATABRICKS_TOKEN"],
    )

    rag_chain = (
        {"context": retriever | format_docs, "question": RunnablePassthrough()}
        | PROMPT
        | llm
        | StrOutputParser()
    )
    return rag_chain, retriever, vectorstore, chunks


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Ask grounded questions over a local document using LangChain and Databricks."
    )
    parser.add_argument("--file", type=Path, default=DEFAULT_FILE, help="Markdown or JSON file (default: spec.md)")
    parser.add_argument("--question", help="Ask one question, then exit")
    parser.add_argument("--doc-type", help="Filter source documents by doc_type metadata")
    parser.add_argument("--sector", help="Filter source documents by sector metadata")
    parser.add_argument("--chunk-size", type=int, default=DEFAULT_CHUNK_SIZE)
    parser.add_argument("--overlap", type=int, default=DEFAULT_CHUNK_OVERLAP)
    parser.add_argument("--top-k", type=int, default=2)
    parser.add_argument(
        "--hybrid",
        action="store_true",
        help="Combine BM25 keyword search with vector search using equal-weight rank fusion",
    )
    parser.add_argument("--embedding-endpoint", default=DEFAULT_EMBEDDING_ENDPOINT)
    parser.add_argument(
        "--chat-model",
        default=DEFAULT_CHAT_MODEL,
        help="Unity Gateway model service ID (default: workspace.default.meta_llama_70b)",
    )
    args = parser.parse_args()

    if not args.file.is_file():
        parser.error(f"file not found: {args.file}")
    if not os.getenv("DATABRICKS_HOST"):
        parser.error("Set DATABRICKS_HOST to your Databricks workspace URL before running.")
    if not os.getenv("DATABRICKS_TOKEN"):
        parser.error("Set DATABRICKS_TOKEN to a valid Databricks personal access token before running.")

    documents = load_langchain_documents(
        args.file,
        doc_type=args.doc_type,
        sector=args.sector,
    )
    if not documents:
        parser.error("No document sections matched the requested metadata filters.")

    chain, retriever, vectorstore, chunks = build_rag_chain(
        documents,
        chunk_size=args.chunk_size,
        chunk_overlap=args.overlap,
        top_k=args.top_k,
        embedding_endpoint=args.embedding_endpoint,
        chat_model=args.chat_model,
        hybrid=args.hybrid,
    )
    print(f"Loaded {len(documents)} source section(s), split into {len(chunks)} chunks.")
    print(f"Embedding endpoint: {args.embedding_endpoint} | Unity Gateway chat model: {args.chat_model}")
    print(f"Retrieval mode: {'BM25 + vector hybrid' if args.hybrid else 'vector only'}")

    def ask(question: str) -> None:
        answer = chain.invoke(question)
        sources = retriever.invoke(question)
        print(f"\n{answer}")
        citations = list(dict.fromkeys(str(doc.metadata.get("source", "unknown")) for doc in sources))
        if citations:
            print("Retrieved source sections: " + ", ".join(citations))

    try:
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
            if question.casefold() in {"quit", "exit"}:
                break
            if question:
                ask(question)
    finally:
        vectorstore.delete_collection()


if __name__ == "__main__":
    main()