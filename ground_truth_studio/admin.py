"""Explicit local operator provisioning; no default account, signoff or annotation."""
from __future__ import annotations

import argparse
import getpass
import sqlite3
import warnings

from ground_truth_studio.config import Settings
from ground_truth_studio.review_repository import ReviewRepository


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    account = actions.add_parser("create-account")
    account.add_argument("--reviewer-id", required=True)
    account.add_argument("--person-id", required=True, help="Stable ID verified by the human operator; do not create aliases for one person")
    account.add_argument("--role", required=True, choices=["annotator_01", "annotator_02", "adjudicator", "admin"])
    account.add_argument("--identity-evidence", required=True)
    reset = actions.add_parser("reset-password", help="Reset an existing account and revoke its sessions")
    reset.add_argument("--reviewer-id", required=True)
    refresh = actions.add_parser("snapshot-csv")
    refresh.add_argument("--accept-external-changes", action="store_true")
    actions.add_parser("list-accounts", help="List non-sensitive account metadata (never outputs passwords or hashes)")
    actions.add_parser("backup-db", help="Create a coherent SQLite backup before provisioning")
    arguments = parser.parse_args()
    settings = Settings.load()
    if arguments.action == "reset-password":
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("error", getpass.GetPassWarning)
                password = getpass.getpass("Mật khẩu mới (>=12 ký tự): ")
                confirmation = getpass.getpass("Nhập lại mật khẩu mới: ")
        except (getpass.GetPassWarning, EOFError, KeyboardInterrupt):
            parser.error("Password entry requires an interactive terminal with hidden input")
        if password != confirmation:
            parser.error("Passwords differ")
        try:
            ReviewRepository.reset_password(settings, arguments.reviewer_id, password)
        except ValueError as error:
            parser.error(str(error))
        except sqlite3.Error:
            parser.exit(1, "Không đặt lại được mật khẩu. Kiểm tra đường dẫn và trạng thái SQLite.\n")
        print("Đã đặt lại mật khẩu và thu hồi phiên đăng nhập cũ của tài khoản.")
        return
    repository = ReviewRepository(settings)
    if arguments.action == "create-account":
        password = getpass.getpass("Mật khẩu (>=12 ký tự): ")
        if password != getpass.getpass("Nhập lại mật khẩu: "):
            parser.error("Passwords differ")
        repository.provision(arguments.reviewer_id, arguments.person_id, arguments.role, password, arguments.identity_evidence)
        print("Đã tạo tài khoản. Không có human signoff/annotation nào được tạo.")
    elif arguments.action == "list-accounts":
        with repository.connection() as db:
            rows = [dict(r) for r in db.execute("SELECT id, person_id, role, identity_ref FROM users ORDER BY role, id")]
        for r in rows:
            print(f"{r['id']}\trole={r['role']}\tperson_id={r['person_id']}\tidentity_ref={r['identity_ref']}")
    elif arguments.action == "backup-db":
        backup_path = repository.backup()
        print(f"Đã sao lưu an toàn database tại: {backup_path}")
    else:
        conflicts = repository.snapshot_csv(accept_external_changes=arguments.accept_external_changes)
        print("CSV conflicts:", conflicts)


if __name__ == "__main__":
    main()
