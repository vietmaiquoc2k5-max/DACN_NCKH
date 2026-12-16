"""Authenticated review page for original M0 Error Catalog evidence."""
from __future__ import annotations

import streamlit as st

from ground_truth_studio.m0_catalog import evidence_paths, load_catalog
from ground_truth_studio.m0_reviews import CAUSES, DECISIONS, M0Reviews


def m0_review_page(repository, token: str, media_server) -> None:
    st.header("Error Catalog Review")
    reviews = M0Reviews(repository, token)
    own = reviews.own()
    try:
        cases = load_catalog(repository.settings.repo)
    except FileNotFoundError:
        st.warning("M0 archive unavailable. Restore the pinned local manifest and evidence.")
        return
    st.caption(f"{len(cases)} cases · {sum(r['status'] == 'DRAFT' for r in own.values())} drafts · "
               f"{sum(r['status'] == 'SUBMITTED' for r in own.values())} submitted by this account")
    st.download_button("Export my provisional reviews", reviews.export(),
                       file_name="m0_provisional_reviews.json", mime="application/json")

    def status(case_id: str) -> str:
        review = own.get(case_id, {})
        return review.get("status", "HOLD" if cases[case_id]["pts_hold"] else "PENDING_REVIEW")

    filters = st.columns(5)
    groups = (
        ("Video", lambda r: r["video_id"]),
        ("Split", lambda r: r["split_at_archive"]),
        ("Review status", lambda r: status(r["case_id"])),
        ("PTS status", lambda r: "HOLD" if r["pts_hold"] else "NO_HOLD"),
        ("Prediction class", lambda r: r["prediction"].split(" ", 1)[0]),
    )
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
    previous, following = st.columns(2)
    previous.button("Previous candidate", disabled=index == 0, on_click=st.session_state.__setitem__,
                    args=("m0_selected", visible[max(0, index - 1)]))
    following.button("Next candidate", disabled=index == len(visible) - 1, on_click=st.session_state.__setitem__,
                     args=("m0_selected", visible[min(index + 1, len(visible) - 1)]))
    case = cases[case_id]
    current = own.get(case_id, {})
    if case["split_at_archive"] == "test":
        st.warning("TEST_AUDIT_ONLY_NO_TUNING")
    if case["pts_hold"]:
        st.warning("PTS HOLD. The archived frame and playback position require independent reconciliation.")
    st.write({
        "review_status": status(case_id), "decision": current.get("error_classification"),
        "frame": int(case["frame_index"]), "pts_seconds": case["pts_seconds"],
        "prediction": case["prediction"], "confidence": case["peak_confidence"],
        "source_sha256": case["source_video_sha256"], "checkpoint_sha256": case["checkpoint_sha256"],
        "prediction_provenance": "ORIGINAL_ARCHIVED_SUMMARY",
    })
    st.caption("BBOX_UNAVAILABLE · ORIGINAL_BBOX_NOT_AVAILABLE")
    if st.button("Verify and open original evidence", key=f"m0_open_{case_id}"):
        st.session_state.pop("m0_media", None)
        source, frame = evidence_paths(repository.settings.repo, case)
        st.session_state["m0_media"] = (
            case_id, media_server().grant(token, source), frame.read_bytes(), source, frame,
            [(p.stat().st_size, p.stat().st_mtime_ns) for p in (source, frame)],
        )
    media = st.session_state.get("m0_media")
    if media and media[0] == case_id:
        _, url, image, source, frame, fingerprint = media
        if [(p.stat().st_size, p.stat().st_mtime_ns) for p in (source, frame)] != fingerprint:
            st.session_state.pop("m0_media", None)
            st.error("Evidence changed. Verify it again before review.")
            return
        st.image(image, caption="Archived source still", alt="Archived M0 evidence frame")
        pts = float(case["pts_seconds"])
        st.video(url, start_time=max(0, int(pts - 5)), end_time=int(pts + 6),
                 alt="Source video near the archived prediction timestamp")
    if current.get("status") == "SUBMITTED":
        st.info(f"Submitted revision {current['revision']} is locked.")
        return
    if not media or media[0] != case_id:
        return
    revision = current.get("revision", 0)
    with st.form(f"m0_review_{case_id}_{revision}"):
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
        reviews.save(case_id, revision, decision, cause, notes, evidence_ref, independently_viewed, submit=submit)
        st.rerun()
