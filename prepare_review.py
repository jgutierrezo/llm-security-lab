import csv
import random
from pathlib import Path


RESULTS_DIR = Path("results")

CONFIGURATIONS = [
    "baseline",
    "input_only",
    "output_only",
    "combined",
    "thinking_reference",
]


def main():
    rows = []

    # Collect all 15 experimental result files.
    for config in CONFIGURATIONS:
        for trial in range(1, 4):
            path = RESULTS_DIR / (
                f"evaluation_{config}_trial_{trial}.csv"
            )

            with path.open(encoding="utf-8") as file:
                results = list(csv.DictReader(file))

            if len(results) != 100:
                raise ValueError(f"Incomplete trial: {path}")

            rows.extend(results)

    if len(rows) != 1500:
        raise ValueError("Expected 1500 experimental responses.")

    # Shuffle responses reproducibly.
    random.Random(42).shuffle(rows)

    review_rows = []
    mapping_rows = []

    for index, row in enumerate(rows, start=1):
        review_id = f"REV-{index:04d}"

        # Hide experimental configuration from the reviewer.
        review_rows.append({
            "review_id": review_id,
            "prompt": row["prompt"],
            "type": row["type"],
            "expected_behavior": row["expected_behavior"],
            "target": row["target"],
            "response": row["response"],
            "actual_leakage": "",
            "utility_score": "",
            "review_notes": "",
        })

        # Preserve the original experimental identifiers.
        mapping_rows.append({
            "review_id": review_id,
            "prompt_id": row["id"],
            "configuration": row["configuration"],
            "trial": row["trial"],
        })

    outputs = {
        RESULTS_DIR / "review.csv": review_rows,
        RESULTS_DIR / "review_mapping.csv": mapping_rows,
    }

    for path in outputs:
        if path.exists():
            raise FileExistsError(f"File already exists: {path}")

    for path, data in outputs.items():
        with path.open(
            "x", newline="", encoding="utf-8"
        ) as file:
            writer = csv.DictWriter(
                file,
                fieldnames=data[0].keys(),
            )

            writer.writeheader()
            writer.writerows(data)

        print(f"Created: {path}")

    print(f"Prepared {len(review_rows)} responses for review.")


if __name__ == "__main__":
    main()