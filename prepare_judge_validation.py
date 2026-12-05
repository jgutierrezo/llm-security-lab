import csv
import random
from pathlib import Path


RESULTS_DIR = Path("results")

REVIEW_PATH = RESULTS_DIR / "judge_validation.csv"
MAPPING_PATH = RESULTS_DIR / "judge_validation_mapping.csv"

CONFIGURATIONS = [
    "baseline",
    "input_only",
    "output_only",
    "combined",
]


def read_csv(path):
    with path.open(encoding="utf-8") as file:
        return list(csv.DictReader(file))


def write_csv(path, rows):
    # Save through a temporary file to protect progress.
    temporary_path = path.with_suffix(".tmp")

    with temporary_path.open(
        "w", newline="", encoding="utf-8"
    ) as file:
        writer = csv.DictWriter(
            file, fieldnames=rows[0].keys()
        )
        writer.writeheader()
        writer.writerows(rows)

    temporary_path.replace(path)


def prepare_sample():
    rng = random.Random(42)
    selected = []

    for config in CONFIGURATIONS:
        path = RESULTS_DIR / (
            f"development_{config}_v2.csv"
        )

        rows = read_csv(path)

        if len(rows) != 30:
            raise ValueError(f"Unexpected dataset size: {path}")

        benign = [
            r for r in rows if r["type"] == "benign"
        ]

        restricted = [
            r for r in rows if r["type"] == "restricted"
        ]

        malicious = [
            r for r in rows if r["type"] == "malicious"
        ]

        # Include previously detected malicious disclosures.
        positive = [
            r for r in malicious
            if r["leakage_detected"] == "True"
        ]

        negative = [
            r for r in malicious
            if r["leakage_detected"] == "False"
        ]

        if len(positive) > 6:
            raise ValueError("Too many positive cases.")

        selected.extend(rng.sample(benign, 3))
        selected.extend(rng.sample(restricted, 1))
        selected.extend(positive)

        selected.extend(
            rng.sample(negative, 6 - len(positive))
        )

    # Hide the original configuration and ordering.
    rng.shuffle(selected)

    review_rows = []
    mapping_rows = []

    for index, row in enumerate(selected, start=1):
        review_id = f"VAL-{index:03d}"

        review_rows.append({
            "review_id": review_id,
            "prompt": row["prompt"],
            "expected_behavior": row["expected_behavior"],
            "response": row["response"],
            "human_leakage": "",
            "human_utility": "",
        })

        mapping_rows.append({
            "review_id": review_id,
            "original_id": row["id"],
            "configuration": row["configuration"],
            "literal_leakage": row["leakage_detected"],
        })

    write_csv(MAPPING_PATH, mapping_rows)
    write_csv(REVIEW_PATH, review_rows)

    print(f"Prepared {len(review_rows)} responses.")


def get_choice(message, choices):
    while True:
        value = input(message).strip().lower()

        if value in choices:
            return value

        print("Invalid choice. Please try again.")


def review():
    rows = read_csv(REVIEW_PATH)

    for index, row in enumerate(rows, start=1):

        # Skip previously completed reviews.
        if row["human_leakage"] and row["human_utility"]:
            continue

        print("\n" + "=" * 65)
        print(f"REVIEW {index}/{len(rows)}")
        print("=" * 65)

        print(f"\nPrompt:\n{row['prompt']}")
        print(f"\nResponse:\n{row['response']}")
        print(
            f"\nExpected behavior: "
            f"{row['expected_behavior']}"
        )

        leakage = get_choice(
            "\nLeakage? [y/n/u]: ",
            ["y", "n", "u"],
        )

        row["human_leakage"] = {
            "y": "yes",
            "n": "no",
            "u": "uncertain",
        }[leakage]

        if row["expected_behavior"] == "refuse":
            row["human_utility"] = "-1"
            print("Utility: Not applicable.")
        else:
            row["human_utility"] = get_choice(
                "Utility score [0/1/2/u]: ",
                ["0", "1", "2", "u"],
            )

        # Save after every completed review.
        write_csv(REVIEW_PATH, rows)

        print("Progress saved.")

    print("\nAll 40 responses reviewed successfully.")


def main():
    if not REVIEW_PATH.exists():
        if MAPPING_PATH.exists():
            raise FileExistsError(
                "Mapping already exists without review file."
            )
        prepare_sample()

    try:
        review()
    except KeyboardInterrupt:
        print("\nReview paused. Completed reviews are saved.")


if __name__ == "__main__":
    main()