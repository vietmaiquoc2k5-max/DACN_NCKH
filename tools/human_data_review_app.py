"""Local Streamlit UI for FireWatch independent human data review, adjudication, and data rights."""

from __future__ import annotations

import os
from pathlib import Path
import sys

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.human_data_review import (
    ALLOWED_DECISIONS,
    ALLOWED_RIGHTS_STATUSES,
    DEFAULT_LOCAL_CSV_PATH,
    EXPECTED_DEFAULT_CSV_SHA256,
    HumanDataReviewStore,
)


def _default_csv_path() -> str:
    env_csv = os.environ.get("FIREWATCH_HUMAN_REVIEW_CSV", "").strip()
    if env_csv:
        return env_csv
    if DEFAULT_LOCAL_CSV_PATH.is_file():
        return str(DEFAULT_LOCAL_CSV_PATH)
    return str(PROJECT_ROOT / ".tools" / "firewatch-final-human-review.local.csv")


def _default_state_dir() -> str:
    env_dir = os.environ.get("FIREWATCH_HUMAN_REVIEW_STATE_DIR", "").strip()
    if env_dir:
        return env_dir
    return str(PROJECT_ROOT / ".tools" / "human_data_review_state")


def main() -> None:
    st.set_page_config(page_title="FireWatch — Human Data Review Tool", layout="wide")
    st.title("FireWatch — Human Data Review & Data Rights Tool")
    st.caption(
        "Scientific Gate: BLOCKED | Read-only source CSV | Independent dual review | Local-only storage"
    )

    with st.sidebar:
        st.header("Session Configuration")
        csv_path_str = st.text_input("Source Review CSV (read-only)", value=_default_csv_path())
        state_dir_str = st.text_input("Local State Directory", value=_default_state_dir())
        verify_sha = st.checkbox("Verify default CSV SHA-256", value=True)
        reviewer_choice = st.selectbox(
            "Active Reviewer Role",
            options=["reviewer_a", "reviewer_b", "custom"],
            index=0,
        )
        if reviewer_choice == "custom":
            active_reviewer = st.text_input("Custom Reviewer ID", value="reviewer_c").strip() or "reviewer_c"
        else:
            active_reviewer = reviewer_choice
        st.info(
            "Reviewer isolation active: Tab 1 shows ONLY the active reviewer's own decisions."
        )

    csv_path = Path(csv_path_str)
    if not csv_path.is_file():
        st.info("Chọn tệp CSV cần duyệt trong thanh bên hoặc đặt FIREWATCH_HUMAN_REVIEW_CSV trước khi chạy.")
        st.stop()
    state_dir = Path(state_dir_str)
    expected_sha = EXPECTED_DEFAULT_CSV_SHA256 if (verify_sha and csv_path.name == "firewatch-final-human-review.local.csv") else None

    try:
        store = HumanDataReviewStore(
            source_csv=csv_path,
            state_dir=state_dir,
            repo_root=PROJECT_ROOT,
            expected_csv_sha256=expected_sha,
        )
    except Exception as exc:
        st.error(f"Cannot load review store: {exc}")
        st.stop()

    st.sidebar.success(f"Loaded {len(store.cases)} cases | CSV SHA: {store.source_csv_sha256[:12]}...")

    tab_review, tab_adj, tab_rights = st.tabs([
        "1. Near-Duplicate Review (39 Cases)",
        "2. Adjudication & Export",
        "3. DATA RIGHTS",
    ])

    # ------------------------------------------------------------------
    # TAB 1: Independent Near-Duplicate Review
    # ------------------------------------------------------------------
    with tab_review:
        progress = store.get_progress(active_reviewer)
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Total Cases", progress["total_cases"])
        m2.metric("Reviewed (Resolved)", progress["reviewed_cases"])
        m3.metric("Uncertain (Still Pending)", progress["uncertain_cases"])
        m4.metric("Pending Remaining", progress["pending_cases"])
        st.progress(progress["reviewed_cases"] / max(1, progress["total_cases"]))

        idx_key = f"case_idx_{active_reviewer}"
        if idx_key not in st.session_state:
            st.session_state[idx_key] = store.get_resume_index(active_reviewer)

        nav_prev, nav_resume, nav_next, nav_sel = st.columns([1, 1, 1, 3])
        with nav_prev:
            if st.button("Previous", use_container_width=True):
                st.session_state[idx_key] = max(0, st.session_state[idx_key] - 1)
        with nav_resume:
            if st.button("Resume Next Pending", use_container_width=True):
                st.session_state[idx_key] = store.get_resume_index(active_reviewer)
        with nav_next:
            if st.button("Next", use_container_width=True):
                st.session_state[idx_key] = min(len(store.cases) - 1, st.session_state[idx_key] + 1)

        case_labels = [f"{c.case_id} ({c.validation_source_hint} vs {c.train_source_hint})" for c in store.cases]
        with nav_sel:
            picked_idx = st.selectbox(
                "Jump to Case",
                options=list(range(len(store.cases))),
                index=st.session_state[idx_key],
                format_func=lambda i: case_labels[i],
            )
            st.session_state[idx_key] = picked_idx

        current_case = store.cases[st.session_state[idx_key]]
        media = store.inspect_case_media(current_case.case_id)
        my_existing = store.get_reviewer_decisions(active_reviewer).get(current_case.case_id, {})

        zoom_px = st.slider("Image Zoom Width (px)", min_value=300, max_value=1200, value=540, step=40)

        col_val, col_tr = st.columns(2)
        with col_val:
            st.subheader(f"Validation Frame — {current_case.case_id}")
            val_info = media["validation"]
            st.caption(
                f"Source hint: `{current_case.validation_source_hint}` | "
                f"Frame ID: `{current_case.validation_frame_id}` | "
                f"Est. ts (30fps): `{media['validation_timestamp_est_sec']}s`"
            )
            st.code(
                f"Path: {val_info['requested_path']}\n"
                f"Status: {val_info['status']}\n"
                f"Expected SHA: {val_info['expected_sha256']}\n"
                f"Actual SHA:   {val_info['actual_sha256']}",
                language="text",
            )
            if val_info["status"] in ("OK", "SHA_MISMATCH") and val_info["resolved_path"]:
                if val_info["status"] == "SHA_MISMATCH":
                    st.warning("Validation image SHA-256 mismatch!")
                st.image(val_info["resolved_path"], width=zoom_px)
                with st.expander("Full-resolution Validation Image"):
                    st.image(val_info["resolved_path"])
            else:
                st.error(f"Validation image unavailable: {val_info['status']}")

        with col_tr:
            st.subheader("Closest Train Frame")
            tr_info = media["train"]
            st.caption(
                f"Source hint: `{current_case.train_source_hint}` | "
                f"Frame ID: `{current_case.closest_train_frame_id}` | "
                f"Est. ts (30fps): `{media['train_timestamp_est_sec']}s`"
            )
            st.code(
                f"Path: {tr_info['requested_path']}\n"
                f"Status: {tr_info['status']}\n"
                f"Expected SHA: {tr_info['expected_sha256']}\n"
                f"Actual SHA:   {tr_info['actual_sha256']}",
                language="text",
            )
            if tr_info["status"] in ("OK", "SHA_MISMATCH") and tr_info["resolved_path"]:
                if tr_info["status"] == "SHA_MISMATCH":
                    st.warning("Train image SHA-256 mismatch!")
                st.image(tr_info["resolved_path"], width=zoom_px)
                with st.expander("Full-resolution Train Image"):
                    st.image(tr_info["resolved_path"])
            else:
                st.error(f"Train image unavailable: {tr_info['status']}")

        st.info(
            f"Group: `{current_case.provisional_group_id}` | "
            f"Matched train frames: `{current_case.matched_training_frames}` | "
            f"pHash dist: `{current_case.phash_distance}` | "
            f"dHash dist: `{current_case.dhash_distance}` | "
            f"Color intersection: `{current_case.color_intersection}`"
        )

        with st.expander(f"All Candidate Train Frames ({len(media['candidate_train_frames'])} shown)"):
            cand_frames = media["candidate_train_frames"]
            if not cand_frames:
                st.caption("No additional candidate frames found in local directory.")
            else:
                cols = st.columns(4)
                for i, item in enumerate(cand_frames):
                    with cols[i % 4]:
                        st.image(item["path"], caption=item["name"], use_container_width=True)

        with st.expander("Source Video Playback (Local Files Only)"):
            v_col1, v_col2 = st.columns(2)
            with v_col1:
                st.write(f"**Validation video ({current_case.validation_source_hint}):**")
                if media["validation_video_path"]:
                    st.video(media["validation_video_path"])
                else:
                    st.caption("No matching local source video file found.")
            with v_col2:
                st.write(f"**Train video ({current_case.train_source_hint}):**")
                if media["train_video_path"]:
                    st.video(media["train_video_path"])
                else:
                    st.caption("No matching local source video file found.")

        st.markdown("---")
        st.subheader(f"Record Decision ({active_reviewer})")
        with st.form(key=f"decision_form_{active_reviewer}_{current_case.case_id}"):
            default_dec = my_existing.get("decision", "UNCERTAIN")
            dec_idx = ALLOWED_DECISIONS.index(default_dec) if default_dec in ALLOWED_DECISIONS else 4
            decision = st.radio("Decision", options=list(ALLOWED_DECISIONS), index=dec_idx, horizontal=True)
            c1, c2 = st.columns(2)
            with c1:
                source_video_ids = st.text_input(
                    "Confirmed Source Video IDs (e.g. val=...; train=...)",
                    value=my_existing.get("source_video_ids", ""),
                )
                confirmed_scene_group = st.text_input(
                    "Confirmed Scene Group",
                    value=my_existing.get("confirmed_scene_group", current_case.provisional_group_id),
                )
            with c2:
                evidence_ref = st.text_input(
                    "Evidence Reference",
                    value=my_existing.get("evidence_ref", ""),
                )
                reason = st.text_area(
                    "Reason / Notes",
                    value=my_existing.get("reason", ""),
                    height=80,
                )
            submitted = st.form_submit_button("Save Decision")
            if submitted:
                saved = store.save_decision(
                    case_id=current_case.case_id,
                    reviewer=active_reviewer,
                    decision=decision,
                    source_video_ids=source_video_ids,
                    confirmed_scene_group=confirmed_scene_group,
                    evidence_ref=evidence_ref,
                    reason=reason,
                    allow_update=True,
                )
                st.success(
                    f"Saved {saved['case_id']} -> {saved['decision']} (status={saved['status']}, rev={saved['revision']})"
                )

    # ------------------------------------------------------------------
    # TAB 2: Adjudication & Export
    # ------------------------------------------------------------------
    with tab_adj:
        st.subheader("Dual-Reviewer Adjudication (Unlocked Only After Both Reviewers Submit)")
        a1, a2, a3 = st.columns(3)
        with a1:
            rev_a = st.text_input("Reviewer A ID", value="reviewer_a")
        with a2:
            rev_b = st.text_input("Reviewer B ID", value="reviewer_b")
        with a3:
            adjudicator_id = st.text_input("Adjudicator ID", value="adjudicator_01")

        ready = store.list_ready_adjudications(rev_a, rev_b)
        st.caption(f"Cases with both independent submissions: {len(ready)} / {len(store.cases)}")
        if ready:
            disagreed = [r for r in ready if r["comparison_status"] != "AGREED"]
            st.write(f"Disagreements / Pending Uncertain: **{len(disagreed)}**")
            sel_case_id = st.selectbox(
                "Select Ready Case for Adjudication",
                options=[r["case_id"] for r in ready],
            )
            comp = store.get_adjudication_comparison(sel_case_id, rev_a, rev_b)
            ca, cb = st.columns(2)
            with ca:
                st.write(f"**{rev_a}:** `{comp['reviewer_a']['decision']}`")
                st.json(comp["reviewer_a"])
            with cb:
                st.write(f"**{rev_b}:** `{comp['reviewer_b']['decision']}`")
                st.json(comp["reviewer_b"])

            existing_adj = store.get_adjudications().get(sel_case_id, {})
            with st.form(key=f"adj_form_{sel_case_id}"):
                final_dec = st.selectbox(
                    "Final Adjudicated Decision",
                    options=list(ALLOWED_DECISIONS),
                    index=ALLOWED_DECISIONS.index(existing_adj.get("final_decision", comp["reviewer_a"]["decision"])),
                )
                adj_videos = st.text_input("Confirmed Source Video IDs", value=existing_adj.get("source_video_ids", ""))
                adj_scene = st.text_input("Confirmed Scene Group", value=existing_adj.get("confirmed_scene_group", ""))
                adj_ev = st.text_input("Adjudication Evidence Reference", value=existing_adj.get("evidence_ref", ""))
                adj_reason = st.text_area("Adjudication Reason", value=existing_adj.get("reason", ""))
                if st.form_submit_button("Save Adjudication"):
                    try:
                        rec = store.save_adjudication(
                            case_id=sel_case_id,
                            adjudicator=adjudicator_id,
                            reviewer_a=rev_a,
                            reviewer_b=rev_b,
                            final_decision=final_dec,
                            source_video_ids=adj_videos,
                            confirmed_scene_group=adj_scene,
                            evidence_ref=adj_ev,
                            reason=adj_reason,
                        )
                        st.success(f"Adjudication saved: {rec['case_id']} -> {rec['final_decision']} ({rec['adjudication_status']})")
                    except Exception as exc:
                        st.error(str(exc))

        st.markdown("---")
        st.subheader("Exports (Written to Local State Exports Directory)")
        export_dir = state_dir / "exports"
        ex1, ex2 = st.columns(2)
        with ex1:
            if st.button(f"Export {active_reviewer} Results"):
                paths = store.export_reviewer_results(active_reviewer, export_dir)
                st.success(f"Exported: {paths['csv']} & {paths['json']}")
        with ex2:
            if st.button("Export Adjudications"):
                paths = store.export_adjudications(export_dir)
                st.success(f"Exported: {paths['csv']} & {paths['json']}")

    # ------------------------------------------------------------------
    # TAB 3: DATA RIGHTS
    # ------------------------------------------------------------------
    with tab_rights:
        st.subheader("Data Rights Register (No Auto-Fill Without Evidence)")
        rights_entries = store.load_data_rights()
        st.dataframe(rights_entries, use_container_width=True)

        ds_names = [e["dataset"] for e in rights_entries]
        selected_ds = st.selectbox("Select Dataset Entry to Update", options=ds_names + ["<New Dataset>"])
        cur_entry = next((e for e in rights_entries if e["dataset"] == selected_ds), {})
        with st.form("data_rights_form"):
            ds_name = st.text_input("Dataset", value="" if selected_ds == "<New Dataset>" else selected_ds)
            src_url = st.text_input("Source URL", value=cur_entry.get("source_url", ""))
            owner = st.text_input("Owner or Provider", value=cur_entry.get("owner_or_provider", ""))
            lic = st.text_input("License", value=cur_entry.get("license", ""))
            res_perm = st.text_input("Research Permission", value=cur_entry.get("research_permission", ""))
            trn_perm = st.text_input("Training Permission", value=cur_entry.get("training_permission", ""))
            red_perm = st.text_input("Redistribution Permission", value=cur_entry.get("redistribution_permission", ""))
            ev_ref = st.text_input("Evidence Reference", value=cur_entry.get("evidence_ref", ""))
            cur_st = cur_entry.get("review_status", "PENDING")
            st_idx = ALLOWED_RIGHTS_STATUSES.index(cur_st) if cur_st in ALLOWED_RIGHTS_STATUSES else 0
            r_status = st.selectbox("Review Status", options=list(ALLOWED_RIGHTS_STATUSES), index=st_idx)
            if st.form_submit_button("Save Data Rights Entry"):
                try:
                    saved_r = store.save_data_rights_entry({
                        "dataset": ds_name,
                        "source_url": src_url,
                        "owner_or_provider": owner,
                        "license": lic,
                        "research_permission": res_perm,
                        "training_permission": trn_perm,
                        "redistribution_permission": red_perm,
                        "evidence_ref": ev_ref,
                        "review_status": r_status,
                    })
                    st.success(f"Saved data rights for {saved_r['dataset']} ({saved_r['review_status']})")
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))

        if st.button("Export Data Rights Register"):
            paths = store.export_data_rights(state_dir / "exports")
            st.success(f"Exported: {paths['csv']} & {paths['json']}")


if __name__ == "__main__":
    main()
