"""How often does the model choose the right issue type?

Run it with:  docker compose exec api python -m evals.score_agent
"""

import csv
from pathlib import Path

from services import llm

ITEMS_IN_ORDER = ["Cow Milk 1L", "Brown Bread", "Paneer 200g"]


def main():
    with open(Path(__file__).parent / "complaints.csv", encoding="utf-8") as file:
        complaints = list(csv.DictReader(file))

    right = 0
    for complaint in complaints:
        answer = llm.read_complaint(complaint["message"], ITEMS_IN_ORDER)["issue_type"]
        expected = complaint["expected_issue_type"]

        if answer == expected:
            right += 1
            print("RIGHT ", complaint["message"])
        else:
            print("WRONG ", complaint["message"])
            print(f"        expected {expected}, but got {answer}")

    print(f"\n{right} of {len(complaints)} are right")

    # TODO class 5: add your own complaints to complaints.csv until there are 30,
    #   and read the file with pandas to see which issue type goes wrong most often.


if __name__ == "__main__":
    main()
