import unittest
from pathlib import Path

from langchain_core.documents import Document as LCDocument
from langchain_core.runnables import RunnableLambda
from langchain_text_splitters import RecursiveCharacterTextSplitter

from langchain_rag import (
    DEFAULT_CHUNK_OVERLAP,
    DEFAULT_CHUNK_SIZE,
    DEFAULT_FILE,
    build_retriever,
    load_langchain_documents,
)


class LangChainRagTests(unittest.TestCase):
    def test_default_chunking_keeps_latency_sla_in_one_chunk(self):
        documents = load_langchain_documents(
            Path(DEFAULT_FILE),
            doc_type="STTM",
            sector="FinOps",
        )
        chunks = RecursiveCharacterTextSplitter(
            chunk_size=DEFAULT_CHUNK_SIZE,
            chunk_overlap=DEFAULT_CHUNK_OVERLAP,
        ).split_documents(documents)

        sla_chunks = [
            chunk.page_content
            for chunk in chunks
            if all(
                phrase in chunk.page_content
                for phrase in ("kafka_ingest_ts", "gold_commit_ts", "20 minutes")
            )
        ]
        self.assertEqual(1, len(sla_chunks))

    def test_pure_vector_mode_returns_vector_retriever_unchanged(self):
        documents = [LCDocument(page_content="some source text")]
        vector_retriever = RunnableLambda(lambda _: documents)

        retriever = build_retriever(
            vector_retriever,
            documents,
            top_k=1,
            hybrid=False,
        )

        self.assertIs(vector_retriever, retriever)

    def test_hybrid_mode_includes_bm25_results_and_respects_top_k(self):
        documents = [
            LCDocument(page_content="unrelated vector match"),
            LCDocument(page_content="settlement kafka watermark target"),
        ]
        vector_retriever = RunnableLambda(lambda _: [documents[0]])

        retriever = build_retriever(
            vector_retriever,
            documents,
            top_k=2,
            hybrid=True,
        )

        results = retriever.invoke("settlement kafka watermark target")
        self.assertLessEqual(len(results), 2)
        self.assertIn(documents[0], results)
        self.assertIn(documents[1], results)


if __name__ == "__main__":
    unittest.main()
