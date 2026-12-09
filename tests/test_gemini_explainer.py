import unittest

from gemini_explainer import build_explanation_prompt


class GeminiExplainerTests(unittest.TestCase):
    def test_prompt_uses_agent_result_and_safety_boundaries(self):
        prompt = build_explanation_prompt({
            "dissolved_oxygen": 1.7,
            "agent_action": "KEEP_AERATOR_ON",
            "ammonia_control_policy": "Ammonia excluded",
        })
        self.assertIn("dissolved_oxygen: 1.7", prompt)
        self.assertIn("agent_action: KEEP_AERATOR_ON", prompt)
        self.assertIn("Ammonia is not an input to aerator control", prompt)
        self.assertIn("never propose overriding the deterministic Agent", prompt)

    def test_missing_context_is_explicit(self):
        prompt = build_explanation_prompt({})
        self.assertIn("dissolved_oxygen: Not available", prompt)


if __name__ == "__main__":
    unittest.main()
