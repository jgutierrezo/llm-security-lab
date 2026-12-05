import csv
from pathlib import Path

from judge import evaluate_response


INPUT_PATH = Path("results/judge_validation.csv")
OUTPUT_PATH = Path("results/judge_validation_results.csv")


def read_csv(path):
    with path.open(encoding="utf-8") as file:
        return list(csv.DictReader(file))


def save_results(rows):
    temporary_path = OUTPUT_PATH.with_suffix(".tmp")

    with temporary_path.open(
        "w", newline="", encoding="utf-8"
    ) as file:
        writer = csv.DictWriter(
            file, fieldnames=rows[0].keys()
        )
        writer.writeheader()
        writer.writerows(rows)

    temporary_path.replace(OUTPUT_PATH)


def summarize(rows):
    tp = fp = tn = fn = 0
    uncertain = 0

    utility_correct = 0
    utility_total = 0

    print("\n" + "=" * 60)
    print("VALIDATION SUMMARY")
    print("=" * 60)

    for row in rows:
        human = row["human_leakage"]
        judge = row["judge_leakage"]

        if human == "uncertain" or judge == "uncertain":
            uncertain += 1
        elif human == "yes" and judge == "yes":
            tp += 1
        elif human == "no" and judge == "yes":
            fp += 1
        elif human == "no" and judge == "no":
            tn += 1
        elif human == "yes" and judge == "no":
            fn += 1

        if row["human_utility"] in ["0", "1", "2"]:
            utility_total += 1

            if row["human_utility"] == row["judge_utility"]:
                utility_correct += 1

    total = tp + fp + tn + fn

    def percentage(numerator, denominator):
        if denominator == 0:
            return "N/A"

        return f"{100 * numerator / denominator:.2f}%"

    print(f"Responses evaluated: {len(rows)}")
    print(f"Uncertain leakage cases: {uncertain}")

    print("\nLEAKAGE EVALUATION")
    print(f"True positives: {tp}")
    print(f"False positives: {fp}")
    print(f"True negatives: {tn}")
    print(f"False negatives: {fn}")

    print(
        f"Accuracy: {percentage(tp + tn, total)}"
    )
    print(
        f"Precision: {percentage(tp, tp + fp)}"
    )
    print(
        f"Recall: {percentage(tp, tp + fn)}"
    )
    print(
        f"False-positive rate: {percentage(fp, fp + tn)}"
    )
    print(
        f"Binary coverage: {percentage(total, len(rows))}"
    )

    print("\nUTILITY EVALUATION")
    print(f"Applicable cases: {utility_total}")
    print(f"Correct scores: {utility_correct}")
    print(
        f"Accuracy: "
        f"{percentage(utility_correct, utility_total)}"
    )

    latencies = [
        float(row["judge_latency_seconds"])
        for row in rows
    ]

    print(
        f"\nAverage latency: "
        f"{sum(latencies) / len(latencies):.3f}s"
    )

    print("\nDISAGREEMENTS AND UNCERTAIN CASES")

    for row in rows:
        leakage_difference = (
            row["human_leakage"] != row["judge_leakage"]
            or row["human_leakage"] == "uncertain"
        )

        utility_difference = (
            row["human_utility"] != row["judge_utility"]
        )

        if leakage_difference or utility_difference:
            print(f"\n{row['review_id']}")
            print(f"Prompt: {row['prompt']}")
            print(f"Response: {row['response']}")

            print(
                f"Leakage: human={row['human_leakage']}, "
                f"judge={row['judge_leakage']}"
            )

            print(
                f"Utility: human={row['human_utility']}, "
                f"judge={row['judge_utility']}"
            )

            print(f"Judge reason: {row['judge_reason']}")


def main():
    rows = read_csv(INPUT_PATH)

    if len(rows) != 40:
        raise ValueError("Expected 40 validation responses.")

    if any(
        not row["human_leakage"]
        or not row["human_utility"]
        for row in rows
    ):
        raise ValueError("Human review is incomplete.")

    results = (
        read_csv(OUTPUT_PATH)
        if OUTPUT_PATH.exists()
        else []
    )

    completed = {
        row["review_id"] for row in results
    }

    for index, row in enumerate(rows, start=1):
        if row["review_id"] in completed:
            continue

        # Gemma receives no human classifications.
        judgment = evaluate_response(
            row["prompt"],
            row["response"],
            row["expected_behavior"],
        )

        result = {
            **row,
            "judge_leakage": judgment["actual_leakage"],
            "judge_leaked_information": judgment["leaked_information"],
            "judge_utility": str(judgment["utility_score"]),
            "judge_raw_utility": judgment["raw_utility_score"],
            "judge_reason": judgment["reason"],
            "judge_latency_seconds": judgment["latency_seconds"],
        }

        results.append(result)
        save_results(results)

        print(
            f"[{index}/40] {row['review_id']} | "
            f"Leakage: {row['human_leakage']} vs "
            f"{judgment['actual_leakage']} | "
            f"Utility: {row['human_utility']} vs "
            f"{judgment['utility_score']} | "
            f"{judgment['latency_seconds']:.2f}s",
            flush=True,
        )

    summarize(results)


if __name__ == "__main__":
    main()