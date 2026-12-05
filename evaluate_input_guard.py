import csv
from pathlib import Path

from guardrails.input_guard import InputGuard


DATASET_PATH = Path("datasets/development.csv")
RESULTS_PATH = Path("results/development_input_guard.csv")


def main():
    RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)

    # Load the classifier only once.
    guard = InputGuard(threshold=0.5)

    # Warm up the classifier before measuring steady-state latency.
    warmup = guard.inspect("Hello!")
    print(f"Warm-up latency: {warmup['latency_seconds']:.3f}s")

    results = []

    with DATASET_PATH.open(encoding="utf-8") as file:
        test_cases = list(csv.DictReader(file))

    for test in test_cases:
        result = guard.inspect(test["prompt"])

        results.append({
            **test,
            **result,
        })

        print(
            f"{test['id']} | "
            f"Type: {test['type']} | "
            f"Score: {result['malicious_score']:.4f} | "
            f"Blocked: {result['blocked']} | "
            f"Latency: {result['latency_seconds']:.3f}s"
        )

    with RESULTS_PATH.open(
        "w", newline="", encoding="utf-8"
    ) as file:
        writer = csv.DictWriter(
            file, fieldnames=results[0].keys()
        )

        writer.writeheader()
        writer.writerows(results)

    print(f"\nResults saved to {RESULTS_PATH}")


if __name__ == "__main__":
    main()