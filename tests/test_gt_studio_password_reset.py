"""Validate the local password reset CLI against synthetic SQLite fixtures only."""

import warnings
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from unittest.mock import patch

from gt_studio_fixtures import StudioCase
from ground_truth_studio import admin, review_repository
from ground_truth_studio.config import Settings


class TestPasswordReset(StudioCase):
    old_password = "synthetic-password-123"
    new_password = "different-fixture-passphrase-456"

    def run_reset(self, reviewer_id, inputs, *, settings=None):
        output, errors = StringIO(), StringIO()
        with (
            patch.object(admin.Settings, "load", return_value=settings or self.settings),
            patch.object(admin.getpass, "getpass", side_effect=inputs),
            patch("sys.argv", ["studio-admin", "reset-password", "--reviewer-id", reviewer_id]),
            redirect_stdout(output),
            redirect_stderr(errors),
        ):
            try:
                admin.main()
                exit_code = 0
            except SystemExit as error:
                exit_code = error.code
        return exit_code, output.getvalue() + errors.getvalue()

    def rows(self, query):
        with self.repository.connection() as db:
            return [tuple(row) for row in db.execute(query)]

    def test_reset_preserves_identity_and_review_history_and_revokes_only_target_sessions(self):
        draft = self.repository.start_review(self.tokens["first"], "NEG_01")
        self.repository.save(self.tokens["first"], draft["id"], 0, draft["payload"], None, submit=True)
        with self.repository.connection() as db:
            db.execute("INSERT INTO adjudications VALUES(?,?,?,?,?,?)",
                       ("fixture-decision", "NEG_01", "judge", "DISPUTED", "{}", "2026-01-01"))
        history_queries = (
            "SELECT * FROM review_sessions ORDER BY id",
            "SELECT * FROM review_heads ORDER BY video_id,slot",
            "SELECT * FROM adjudications ORDER BY id",
            "SELECT * FROM videos ORDER BY id",
            "SELECT * FROM csv_snapshots ORDER BY id",
            "SELECT * FROM audit_log WHERE action<>'RESET_PASSWORD' ORDER BY id",
        )
        active_admin = self.repository.login("owner", self.old_password)
        before = [self.rows(query) for query in history_queries]
        identity_query = "SELECT id,person_id,role,identity_ref FROM users ORDER BY id"
        identities = self.rows(identity_query)

        code, output = self.run_reset("owner", [self.new_password, self.new_password])

        self.assertEqual(code, 0, output)
        self.assertNotIn(self.new_password, output)
        self.assertEqual(self.rows(identity_query), identities)
        self.assertEqual([self.rows(query) for query in history_queries], before)
        self.assertEqual(self.rows("SELECT actor,ref,data FROM audit_log WHERE action='RESET_PASSWORD'"),
                         [("operator", "owner", '{"revoked_sessions": 2}')])
        for token in (self.tokens["owner"], active_admin):
            with self.assertRaises(PermissionError):
                self.repository.actor(token)
        self.assertEqual(self.repository.actor(self.tokens["first"])["role"], "annotator_01")
        with self.assertRaises(PermissionError):
            self.repository.login("owner", self.old_password)
        fresh = self.repository.login("owner", self.new_password)
        self.assertEqual(self.repository.actor(fresh, {"admin"})["id"], "owner")

    def test_invalid_reset_requests_preserve_credentials_sessions_and_audit(self):
        queries = (
            "SELECT * FROM users ORDER BY id",
            "SELECT * FROM auth_sessions ORDER BY token_hash",
            "SELECT * FROM audit_log ORDER BY id",
        )
        before = [self.rows(query) for query in queries]
        cases = (
            ("owner", [self.new_password, "different confirmation"], "Passwords differ"),
            ("missing", [self.new_password] * 2, "Account does not exist"),
            ("owner", ["short"] * 2, "at least 12 characters"),
            ("owner", [" " * 14] * 2, "not blank"),
            ("owner", [self.old_password] * 2, "must differ from the current password"),
        )
        for reviewer_id, inputs, message in cases:
            with self.subTest(message=message):
                code, output = self.run_reset(reviewer_id, inputs)
                self.assertEqual(code, 2, output)
                self.assertIn(message, output)
                self.assertEqual([self.rows(query) for query in queries], before)

    def test_cli_refuses_getpass_when_hidden_input_is_unavailable(self):
        def fallback(prompt):
            warnings.warn("prompt unavailable", admin.getpass.GetPassWarning)
            self.fail("The fallback must stop before it reads from stdin")

        code, output = self.run_reset("owner", fallback)

        self.assertEqual(code, 2, output)
        self.assertIn("hidden input", output)
        self.assertEqual(self.rows("SELECT id FROM audit_log WHERE action='RESET_PASSWORD'"), [])
        self.assertEqual(self.repository.actor(self.tokens["owner"])["role"], "admin")

    def test_audit_failure_rolls_back_password_change_and_session_revocation(self):
        with self.repository.connection() as db:
            db.execute("""
                CREATE TRIGGER fail_reset_audit BEFORE INSERT ON audit_log
                WHEN NEW.action='RESET_PASSWORD' BEGIN SELECT RAISE(ABORT,'synthetic audit failure'); END
            """)
        code, output = self.run_reset("owner", [self.new_password] * 2)
        self.assertEqual(code, 1, output)
        self.assertNotIn("synthetic audit failure", output)
        self.assertEqual(self.rows("SELECT id FROM audit_log WHERE action='RESET_PASSWORD'"), [])
        self.assertEqual(self.repository.actor(self.tokens["owner"])["role"], "admin")
        with self.assertRaises(PermissionError):
            self.repository.login("owner", self.new_password)
        self.repository.login("owner", self.old_password)

    def test_cli_does_not_initialize_a_missing_database(self):
        empty = self.private / "incorrect-store"
        empty.mkdir()
        code, output = self.run_reset("owner", [self.new_password] * 2, settings=Settings(self.root, empty))
        self.assertEqual(code, 1, output)
        self.assertEqual(list(empty.iterdir()), [])

    def test_login_cannot_issue_old_session_if_reset_finishes_during_password_check(self):
        digest = review_repository._password_digest

        def finish_reset_then_hash(password, salt):
            with patch.object(review_repository, "_password_digest", digest):
                self.repository.reset_password(self.settings, "owner", self.new_password)
            return digest(password, salt)

        with patch.object(review_repository, "_password_digest", side_effect=finish_reset_then_hash):
            with self.assertRaises(PermissionError):
                self.repository.login("owner", self.old_password)

        self.assertEqual(self.rows("SELECT user_id FROM auth_sessions WHERE user_id='owner'"), [])
        self.repository.login("owner", self.new_password)
