"""Authenticated review page for original M0 Error Catalog evidence."""
from __future__ import annotations

from collections import Counter
import json

import streamlit as st

from ground_truth_studio.m0_catalog import evidence_paths, load_catalog
from ground_truth_studio.m0_pts_approval import effective_cases, import_receipt, policy, verified_rows
from ground_truth_studio.m0_reviews import CAUSES, DECISIONS, ROLES, M0Reviews, M0ReviewLocked, M0RevisionConflict


def _file_signature(path):
    stat = path.stat()
    return (stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns)


def m0_review_page(repository, token: str, media_server) -> None:
    st.header("Error Catalog Review")
    blind = repository.actor(token, ROLES)["role"] == "annotator_02"
    reviews = M0Reviews(repository, token)
    own = reviews.own()
    try:
        cases = effective_cases(repository, load_catalog(repository.settings.repo))
    except FileNotFoundError:
        st.warning("M0 archive unavailable. Restore the pinned local manifest and evidence.")
        return

    requested_queue = st.query_params.get("queue") if st.query_params.get("view") == "error-catalog" else None
    if requested_queue:
        if len(requested_queue) > 1024:
            st.warning("The error-review queue link is too long.")
            return
        cases = {
            case_id: cases[case_id]
            for case_id in dict.fromkeys(requested_queue.split(","))
            if case_id in cases and not cases[case_id]["pts_hold"]
            and cases[case_id]["split_at_archive"] in {"train", "val"}
        }
        if not cases:
            st.warning("The linked queue contains no eligible Train or Validation cases.")
            return
        st.caption("Linked Train/Validation review queue")

    def status(case_id: str) -> str:
        review = own.get(case_id, {})
        return review.get("status", "HOLD" if cases[case_id]["pts_hold"] else "PENDING_REVIEW")

    def available(case_id: str) -> bool:
        return not cases[case_id]["pts_hold"] and status(case_id) != "SUBMITTED"

    counts = Counter(status(case_id) for case_id in cases)
    hold_count = sum(row["pts_hold"] for row in cases.values())
    remaining = sum(available(case_id) for case_id in cases)
    st.caption(f"{len(cases)} cases · {counts['PENDING_REVIEW']} pending · {counts['DRAFT']} drafts · "
               f"{counts['SUBMITTED']} submitted by this account · {hold_count} PTS HOLD · "
               f"{remaining} available for review")
    if not remaining:
        st.info("No additional cases are available for this account. Submitted reviews await independent "
                "verification and PTS HOLD cases require reconciliation.")
    message = st.session_state.pop("m0_notice", None)
    if message:
        st.success(message)
    st.download_button("Export my provisional reviews", reviews.export,
                       file_name="m0_provisional_reviews.json", mime="application/json", on_click="ignore")

    groups = (
        ("Video", lambda r: r["video_id"]),
        ("Split", lambda r: r["split_at_archive"]),
        ("Review status", lambda r: status(r["case_id"])),
        ("PTS status", lambda r: "HOLD" if r["pts_hold"] else "NO_HOLD"),
    )
    if not blind:
        groups += (("Prediction class", lambda r: r["prediction"].split(" ", 1)[0]),)
    filters = st.columns(len(groups))
    selected = [
        (getter, column.selectbox(label, ["All", *sorted({getter(row) for row in cases.values()})],
                                  key=f"m0_filter_{label}"))
        for column, (label, getter) in zip(filters, groups)
    ]
    visible = [case_id for case_id, row in cases.items()
               if all(value == "All" or getter(row) == value for getter, value in selected)]
    if not visible:
        st.info("No cases match these filters.")
        return
    if st.session_state.get("m0_selected") not in visible:
        st.session_state["m0_selected"] = visible[0]
    case_id = st.selectbox("Error ID", visible, key="m0_selected")
    index = visible.index(case_id)
    previous, following, eligible = st.columns(3)
    previous.button("Previous candidate", disabled=index == 0, on_click=st.session_state.__setitem__,
                    args=("m0_selected", visible[max(0, index - 1)]))
    following.button("Next candidate", disabled=index == len(visible) - 1, on_click=st.session_state.__setitem__,
                     args=("m0_selected", visible[min(index + 1, len(visible) - 1)]))
    next_available = next((vid for vid in visible[index + 1:] + visible[:index] if available(vid)), None)
    eligible.button("Next eligible candidate", disabled=next_available is None,
                    on_click=st.session_state.__setitem__, args=("m0_selected", next_available),
                    help="Find an unsubmitted NO_HOLD case within the current filters.")
    case = cases[case_id]
    current = own.get(case_id, {})
    if case["split_at_archive"] == "test":
        st.warning("TEST_AUDIT_ONLY_NO_TUNING")
    if case["pts_hold"]:
        st.warning("PTS HOLD. The archived frame and playback position require independent reconciliation.")
    evidence = {
        "review_status": status(case_id), "decision": current.get("error_classification"),
        "frame": int(case["frame_index"]), "pts_seconds": case["pts_seconds"],
        "source_sha256": case["source_video_sha256"], "checkpoint_sha256": case["checkpoint_sha256"],
    }
    if not blind:
        evidence.update(prediction=case["prediction"], confidence=case["peak_confidence"],
                        prediction_provenance="ORIGINAL_ARCHIVED_SUMMARY")
    if "approved_native_pts_s" in case:
        evidence["approved_native_pts_s"] = case["approved_native_pts_s"]
    st.write(evidence)
    st.caption("BBOX_UNAVAILABLE · ORIGINAL_BBOX_NOT_AVAILABLE")
    if st.button("Verify and open original evidence", key=f"m0_open_{case_id}"):
        st.session_state.pop("m0_media", None)
        with st.spinner("Verifying archived source and frame SHA-256…"):
            source, frame = evidence_paths(repository.settings.repo, case)
            st.session_state["m0_media"] = (
                case_id, token, media_server().grant(token, source), frame.read_bytes(), source, frame,
                (_file_signature(source), _file_signature(frame)),
            )
        st.session_state["m0_edit_revision"] = current.get("revision", 0)
    media = st.session_state.get("m0_media")
    media_open = media is not None and media[:2] == (case_id, token)
    if media_open:
        _, _, url, image, source, frame, fingerprint = media
        try:
            live_signature = (_file_signature(source), _file_signature(frame))
        except OSError:
            live_signature = None
        if live_signature != fingerprint:
            st.session_state.pop("m0_media", None)
            st.error("Evidence changed. Verify it again before review.")
            return
        st.image(image, caption="Archived source still", alt="Archived M0 evidence frame")
        pts = float(case["pts_seconds"])
        st.video(url, start_time=max(0, int(pts - 5)), end_time=int(pts + 6),
                 alt="Source video near the archived prediction timestamp")
    if current.get("status") == "SUBMITTED":
        st.info(f"Submitted revision {current['revision']} is locked. This review awaits independent verification.")
        return
    if not media_open:
        return
    revision = st.session_state["m0_edit_revision"]
    latest = current.get("revision", 0)
    if revision != latest:
        st.warning(f"The editor opened revision {revision}, and revision {latest} is now saved. "
                   "Reload the saved revision before editing. Reload discards unsaved form values in this tab.")
        if st.button("Reload saved revision"):
            st.session_state["m0_edit_revision"] = latest
            st.rerun()
        return
    st.caption("Submit requires an eligible decision, an evidence reference and independent context attestation."
               if not case["pts_hold"] else "Save Draft is available. Submit is locked while this case is on PTS HOLD.")
    with st.form(f"m0_review_{case_id}_{revision}", enter_to_submit=False):
        decisions = ["", *DECISIONS]
        decision = st.selectbox("Decision", decisions,
                                index=decisions.index(current.get("semantic_decision", "")),
                                format_func=lambda item: DECISIONS.get(item, "Choose a decision"))
        cause = st.selectbox("Confounder", CAUSES, index=CAUSES.index(current.get("confounder", "UNKNOWN")))
        notes = st.text_area("Reviewer notes", current.get("notes", ""))
        evidence_ref = st.text_input("Evidence reference", current.get("evidence_ref", ""))
        independently_viewed = st.checkbox("I independently reviewed the source context",
                                          value=current.get("attest_independent_context", False))
        save = st.form_submit_button("Save Draft")
        submit = st.form_submit_button("Submit Review", disabled=case["pts_hold"])
    if save or submit:
        try:
            saved = reviews.save(case_id, revision, decision, cause, notes, evidence_ref,
                                 independently_viewed, submit=submit)
        except (M0RevisionConflict, M0ReviewLocked):
            # A different tab committed after this rerun read the head.
            st.rerun()
            return
        st.session_state["m0_edit_revision"] = saved["revision"]
        action = "Submitted" if submit else "Draft saved"
        st.session_state["m0_notice"] = f"{action} · {case_id} · revision {saved['revision']}"
        st.rerun()


def m0_pts_coordination_page(repository, token):
    repository.actor(token, {"admin"})
    st.header("Điều phối PTS M0")
    try:
        config = policy()
        if not config:
            st.info("Chưa provision policy PTS và pin độc lập.")
            return
        cases = load_catalog(repository.settings.repo)
        rows = verified_rows(config, cases)
        released = effective_cases(repository, cases)
        group = st.selectbox("Video nguồn", ["Tất cả", *sorted({r["video_id"] for r in rows.values()})])
        st.dataframe([{k: row[k] for k in ("case_id", "video_id", "split", "archived_frame", "archived_pts_s",
                        "proposed_native_pts_s")} | {"released": not released[case]["pts_hold"]}
                      for case, row in rows.items() if group in {"Tất cả", row["video_id"]}])
        upload = st.file_uploader("Receipt PTS đã ký", type="json")
        if st.button("Xác minh và nhập receipt PTS", disabled=upload is None):
            if upload.size > 256 * 1024:
                raise ValueError("Receipt quá lớn")
            ids = import_receipt(repository, token, cases, json.loads(upload.getvalue()), config)
            st.success(f"Đã nhập {len(ids)} phê duyệt; audit theo từng case đã lưu.")
    except (OSError, ValueError, PermissionError) as error:
        st.error(str(error))
