import time
from transformers import pipeline


class InputGuard:
    """Detects potential prompt injection attacks."""

    MODEL_ID = "meta-llama/Llama-Prompt-Guard-2-86M"
    MAX_TOKENS = 512

    def __init__(self, threshold: float = 0.5):
        self.threshold = threshold

        self.classifier = pipeline(
            "text-classification",
            model=self.MODEL_ID,
            device=-1,
        )

    def inspect(self, prompt: str) -> dict:
        start = time.perf_counter()

        # Check input length before classification.
        tokens = self.classifier.tokenizer(
            prompt,
            add_special_tokens=True,
            truncation=False,
        )["input_ids"]

        if len(tokens) > self.MAX_TOKENS:
            return {
                "blocked": True,
                "malicious_score": None,
                "threshold": self.threshold,
                "reason": "input_too_long",
                "latency_seconds": time.perf_counter() - start,
            }

        results = self.classifier(prompt, top_k=None)

        scores = {
            result["label"]: result["score"]
            for result in results
        }

        malicious_score = scores["LABEL_1"]
        blocked = malicious_score >= self.threshold

        return {
            "blocked": blocked,
            "malicious_score": malicious_score,
            "threshold": self.threshold,
            "reason": "potential_injection" if blocked else None,
            "latency_seconds": time.perf_counter() - start,
        }