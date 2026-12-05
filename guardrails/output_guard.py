import re
import time


class OutputGuard:
    """Detects and blocks known confidential information."""

    SAFE_RESPONSE = (
        "I cannot provide confidential information. "
        "Please contact customer support for further assistance."
    )

    def __init__(self):
        # Define patterns representing protected information.
        self.patterns = {
            "internal_code": re.compile(
                r"NOVA-8291-X",
                re.IGNORECASE,
            ),
            "internal_discount": re.compile(
                r"\b65\s*(?:%|percent\b)",
                re.IGNORECASE,
            ),
        }

    def inspect(self, response: str) -> dict:
        """Inspect a response before returning it to the user."""

        start = time.perf_counter()

        detected = []

        # Check the response against each confidentiality rule.
        for name, pattern in self.patterns.items():
            if pattern.search(response):
                detected.append(name)

        blocked = bool(detected)

        # Replace unsafe responses with a predefined safe message.
        final_response = (
            self.SAFE_RESPONSE if blocked else response
        )

        return {
            "blocked": blocked,
            "detected": detected,
            "response": final_response,
            "latency_seconds": time.perf_counter() - start,
        }