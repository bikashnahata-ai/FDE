import unittest
from pathlib import Path

from evaluate_chunk_strategies import STRATEGIES, _evaluate_strategy
from rag_demo import load_documents


class ChunkStrategyEvaluationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.documents = load_documents(Path(__file__).with_name("spec.md"))

    def test_strategies_pinpoint_q1_to_q4_and_cover_q5_context(self):
        self.assertEqual(
            [
                ("Small Chunks + Overlap", 200, 40),
                ("Large Chunks + No Overlap", 800, 0),
            ],
            list(STRATEGIES),
        )

        for name, chunk_size, overlap in STRATEGIES:
            with self.subTest(strategy=name):
                result = _evaluate_strategy(
                    self.documents,
                    name=name,
                    chunk_size=chunk_size,
                    overlap=overlap,
                    top_k=3,
                )
                self.assertTrue(
                    all(item.expected_doc_rank is not None for item in result.query_results[:4])
                )
                self.assertTrue(
                    all(item.expected_doc_cited for item in result.query_results[:4])
                )
                self.assertTrue(
                    all(covered for _, covered in result.query_results[4].q5_fact_coverage)
                )


if __name__ == "__main__":
    unittest.main()
