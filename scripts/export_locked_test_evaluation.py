"""Retired legacy Test evaluation entry point."""


def run_evaluation() -> None:
    raise PermissionError("LOCKED_OP_RECEIPT_REQUIRED: Historical defaults cannot authorize a Test run.")


if __name__ == "__main__":
    run_evaluation()
