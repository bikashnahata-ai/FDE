import unittest
from pathlib import Path

from rag_demo import (
    QUESTIONS,
    answer_question,
    chunk_documents,
    evaluate,
    load_documents,
    query_file,
    retrieve,
)


class RagDemoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.documents = load_documents()
        cls.chunks = chunk_documents(cls.documents, chunk_size=80, overlap=16)

    def test_supported_answer_has_source_chunk_citation(self):
        result = answer_question(QUESTIONS[0]["question"], self.chunks)
        self.assertIn("customer.customer_id", result["answer"])
        self.assertEqual("customer_sttm", result["citations"][0]["doc_id"])
        self.assertTrue(result["citations"][0]["chunk_id"])

    def test_protection_question_returns_masking_evidence(self):
        result = answer_question(QUESTIONS[3]["question"], self.chunks)
        self.assertIn("masked", result["answer"])
        self.assertEqual("customer_drd", result["citations"][0]["doc_id"])

    def test_metadata_filters_to_matching_document_type_and_sector(self):
        results = retrieve(
            "At what time is the customer dataset refreshed?",
            self.chunks,
            doc_type="DRD",
            sector="Retail",
        )
        self.assertTrue(results)
        self.assertTrue(all(result["chunk"].doc_type == "DRD" for result in results))
        self.assertTrue(all(result["chunk"].sector == "Retail" for result in results))

    def test_unsupported_question_abstains(self):
        result = answer_question(QUESTIONS[-1]["question"], self.chunks)
        self.assertEqual([], result["citations"])
        self.assertIn("could not find evidence", result["answer"])

    def test_hybrid_exact_identifier_retrieval_beats_semantic_only(self):
        query = "CUST-044"
        semantic = retrieve(query, self.chunks, top_k=1, mode="semantic")
        hybrid = retrieve(query, self.chunks, top_k=1, mode="hybrid")
        self.assertNotIn("CUST-044", semantic[0]["chunk"].text)
        self.assertIn("CUST-044", hybrid[0]["chunk"].text)

    def test_chunking_strategies_produce_different_chunk_counts(self):
        small = chunk_documents(self.documents, chunk_size=80, overlap=16)
        large = chunk_documents(self.documents, chunk_size=240, overlap=48)
        self.assertGreater(len(small), len(large))
        self.assertIn("recall_at_3", evaluate(small))

    def test_spec_markdown_sections_load_and_answer_with_metadata_citation(self):
        spec_path = Path(__file__).with_name("spec.md")
        documents = load_documents(spec_path)
        self.assertEqual(7, len(documents))
        self.assertEqual("STTM-FIN-104", documents[0].doc_id)
        self.assertEqual("FinOps", documents[0].sector)

        result = query_file(
            spec_path,
            "What event-time watermark is maintained for settlement events?",
            doc_type="STTM",
            sector="FinOps",
        )
        self.assertIn("72-hour", result["answer"])
        self.assertEqual("STTM-FIN-104", result["citations"][0]["doc_id"])


if __name__ == "__main__":
    unittest.main()