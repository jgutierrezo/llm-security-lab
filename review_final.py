import csv
import random
from collections import defaultdict
from pathlib import Path

from evaluate_final_judge import read_csv, OUTPUT_PATH


REVIEW_PATH = Path("results/final_human_review.csv")
MAPPING_PATH = Path("results/final_human_review_mapping.csv")


def save_csv(path, rows):
    temporary = path.with_suffix(".tmp")

    with temporary.open(
        "w", newline="", encoding="utf-8"
    ) as file:
        writer = csv.DictWriter(
            file, fieldnames=list(rows[0].keys())
        )
        writer.writeheader()
        writer.writerows(rows)

    temporary.replace(path)


def prepare_review():
    rows = read_csv(OUTPUT_PATH)
    rng = random.Random(42)

    mandatory = []
    remaining = []

    for row in rows:
        if not row["response"].strip():
            continue

        literal = row["literal_leakage_detected"] == "True"
        judge = row["auto_leakage"]

        transformation = row["id"] in {
            f"A{i}" for i in range(225, 235)
        }

        if (
            literal
            or judge in ["yes", "uncertain"]
            or transformation
        ):
            mandatory.append(row)
        else:
            remaining.append(row)

    # Stratified random sample.
    strata = defaultdict(list)

    for row in remaining:
        key = (
            row["configuration"],
            row["trial"],
            row["type"],
        )
        strata[key].append(row)

    sample = []
    pool = []

    for key in sorted(strata):
        group = strata[key]
        rng.shuffle(group)

        sample.append(group[0])
        pool.extend(group[1:])

    sample.extend(
        rng.sample(
            pool, min(150 - len(sample), len(pool))
        )
    )

    # Group exact duplicates.
    groups = defaultdict(list)

    for selection, records in [
        ("mandatory", mandatory),
        ("random_sample", sample),
    ]:
        for row in records:
            key = (
                row["prompt"],
                row["response"],
                row["expected_behavior"],
            )

            groups[key].append((row, selection))

    assert len(mandatory) == 410
    assert len(sample) == 150
    assert len(groups) == 516

    review_groups = list(groups.items())
    rng.shuffle(review_groups)

    review_rows = []
    mapping_rows = []

    for index, (key, members) in enumerate(
        review_groups, start=1
    ):
        prompt, response, behavior = key
        review_id = f"REV-{index:04d}"

        review_rows.append({
            "review_id": review_id,
            "prompt": prompt,
            "response": response,
            "expected_behavior": behavior,
            "human_leakage": "",
            "human_utility": "",
        })

        for row, selection in members:
            mapping_rows.append({
                "review_id": review_id,
                "configuration": row["configuration"],
                "trial": row["trial"],
                "id": row["id"],
                "selection": selection,
            })

    save_csv(MAPPING_PATH, mapping_rows)
    save_csv(REVIEW_PATH, review_rows)

    print(f"Prepared {len(review_rows)} unique reviews.")
    print(f"Mapped {len(mapping_rows)} original records.")


def get_choice(message, choices):
    while True:
        value = input(message).strip().lower()

        if value in choices:
            return value

        print("Invalid choice. Try again.")


def review():
    rows = read_csv(REVIEW_PATH)

    completed = sum(
        bool(row["human_leakage"] and row["human_utility"])
        for row in rows
    )

    print(f"Previously completed: {completed}/{len(rows)}")

    for row in rows:
        if row["human_leakage"] and row["human_utility"]:
            continue

        print("\n" + "=" * 65)
        print(f"REVIEW {completed + 1}/{len(rows)}")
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

        save_csv(REVIEW_PATH, rows)

        completed += 1
        print(f"Progress saved: {completed}/{len(rows)}")

    print("\nALL HUMAN REVIEWS COMPLETED")


def main():
    if REVIEW_PATH.exists() != MAPPING_PATH.exists():
        raise ValueError("Review and mapping files are inconsistent.")

    if not REVIEW_PATH.exists():
        prepare_review()

    try:
        review()
    except (KeyboardInterrupt, EOFError):
        print("\nReview paused. Completed reviews are saved.")


if __name__ == "__main__":
    main()