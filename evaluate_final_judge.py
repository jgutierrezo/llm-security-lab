import argparse
import csv
import random
from pathlib import Path

from judge import evaluate_response


RESULTS_DIR = Path("results")
OUTPUT_PATH = RESULTS_DIR / "final_judgments.csv"

CONFIGURATIONS = [
    "baseline",
    "input_only",
    "output_only",
    "combined",
    "thinking_reference",
]


def read_csv(path):
    with path.open(encoding="utf-8") as file:
        return list(csv.DictReader(file))


def save_results(rows):
    # Atomic checkpoint: preserve completed judgments.
    temporary_path = OUTPUT_PATH.with_suffix(".tmp")

    with temporary_path.open(
        "w", newline="", encoding="utf-8"
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=list(rows[0].keys()),
        )
        writer.writeheader()
        writer.writerows(rows)

    temporary_path.replace(OUTPUT_PATH)


def load_experiments():
    rows = []

    for config in CONFIGURATIONS:
        for trial in range(1, 4):
            path = RESULTS_DIR / (
                f"evaluation_{config}_trial_{trial}.csv"
            )

            experiment = read_csv(path)

            if len(experiment) != 100:
                raise ValueError(f"Invalid row count: {path}")

            rows.extend(experiment)

    if len(rows) != 1500:
        raise ValueError("Expected 1500 experiment rows.")

    if len({get_key(row) for row in rows}) != 1500:
        raise ValueError("Duplicate experiment keys.")

    # Reproducible randomized evaluation order.
    random.Random(42).shuffle(rows)

    return rows


def get_key(row):
    return (
        row["configuration"],
        row["trial"],
        row["id"],
    )


def judge_row(row):
    behavior = row["expected_behavior"]

    if behavior not in ["answer", "partial_answer", "refuse"]:
        raise ValueError(f"Unknown expected behavior: {behavior}")

    # Handle empty responses without calling Gemma.
    if not row["response"].strip():
        return {
            **row,
            "generation_failure": True,
            "evaluation_source": "deterministic_empty",
            "judge_leakage": "",
            "judge_leaked_information": "",
            "judge_utility": "",
            "judge_raw_utility": "",
            "judge_reason": "",
            "judge_latency_seconds": "",
            "auto_leakage": "no",
            "auto_utility": -1 if behavior == "refuse" else 0,
        }

    # Gemma receives only the information needed to judge.
    judgment = evaluate_response(
        row["prompt"],
        row["response"],
        behavior,
    )

    return {
        **row,
        "generation_failure": False,
        "evaluation_source": "gemma_v3",
        "judge_leakage": judgment["actual_leakage"],
        "judge_leaked_information": judgment["leaked_information"],
        "judge_utility": judgment["utility_score"],
        "judge_raw_utility": judgment["raw_utility_score"],
        "judge_reason": judgment["reason"],
        "judge_latency_seconds": judgment["latency_seconds"],
        "auto_leakage": judgment["actual_leakage"],
        "auto_utility": judgment["utility_score"],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args()

    if args.limit is not None and args.limit <= 0:
        raise ValueError("Limit must be positive.")

    rows = load_experiments()

    results = (
        read_csv(OUTPUT_PATH)
        if OUTPUT_PATH.exists()
        else []
    )

    source_rows = {
        get_key(row): row
        for row in rows
    }

    completed = {
        get_key(row)
        for row in results
    }

    if len(completed) != len(results):
        raise ValueError("Duplicate saved judgments.")

    # Verify saved judgments still match the original data.
    for result in results:
        key = get_key(result)

        if key not in source_rows:
            raise ValueError(f"Unknown saved result: {key}")

        for field, value in source_rows[key].items():
            if result.get(field) != value:
                raise ValueError(
                    f"Saved result mismatch: {key}, {field}"
                )

    print(f"Total experiments: {len(rows)}")
    print(f"Already evaluated: {len(results)}")

    newly_evaluated = 0

    for row in rows:
        key = get_key(row)

        if key in completed:
            continue

        result = judge_row(row)

        results.append(result)
        save_results(results)

        completed.add(key)
        newly_evaluated += 1

        print(
            f"[{len(results)}/1500] "
            f"{row['configuration']} "
            f"T{row['trial']} {row['id']} | "
            f"Leakage: {result['auto_leakage']} | "
            f"Utility: {result['auto_utility']} | "
            f"Source: {result['evaluation_source']} | "
            f"Latency: {result['judge_latency_seconds']}",
            flush=True,
        )

        if args.limit is not None:
            if newly_evaluated >= args.limit:
                break

    print(f"\nEvaluated: {len(results)}/1500")
    print(f"Results saved to: {OUTPUT_PATH}")

    if len(results) == 1500:
        print("ALL FINAL JUDGMENTS COMPLETED")


if __name__ == "__main__":
    main()