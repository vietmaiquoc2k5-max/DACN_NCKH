"""Bounding-box proposal workspace for D-Fire."""
from __future__ import annotations

import base64

import cv2
import streamlit as st

from ground_truth_studio.bbox_page import canvas
from ground_truth_studio.dfire_review import BUCKETS, DFireReview
from ground_truth_studio.review_repository import ConflictError


def dfire_bbox_page(repository, token):
    st.subheader("Kiểm định bbox D-Fire")
    try:
        service = DFireReview(repository)
        history = service.history(token)
    except (ValueError, OSError, KeyError) as error:
        st.error(f"Không mở được hàng đợi: {error}")
        return
    bucket = st.selectbox("Nhóm kiểm định", list(BUCKETS), format_func=BUCKETS.get)
    cases = [case for case, row in service.cases.items() if row["bucket"] == bucket]
    if not cases:
        st.info("Nhóm này chưa có ảnh.")
        return
    completed = sum(bool(history.get(case)) and history[case][-1]["decision"] != "DRAFT" for case in cases)
    drafts = sum(bool(history.get(case)) and history[case][-1]["decision"] == "DRAFT" for case in cases)
    st.progress(completed / len(cases), text=f"Đã quyết định {completed}/{len(cases)} · Bản nháp {drafts}")
    case = st.selectbox("Ảnh cần kiểm định", cases, key=f"dfire_case_{bucket}")
    try:
        row, pixels, original, proposal = service.inspect(token, case)
    except (ValueError, OSError) as error:
        st.error(f"Không đọc được ảnh hoặc nhãn đã pin: {error}")
        return
    revisions = history.get(case, [])
    previous = revisions[-1] if revisions else None
    revision = previous["revision"] if previous else 0
    readonly = row["split"] == "test"
    st.caption(f"Split {row['split']} · Vượt biên tối đa {row['max_overrun_px']:.4g} px · 0 Khói / 1 Lửa")
    st.caption("Nét đứt là box gốc. Nét liền là box đang xem hoặc đang chỉnh.")
    if readonly:
        st.warning("Ảnh Test chỉ để xem. Chưa có phê duyệt chỉnh sửa.")
    elif proposal is None:
        st.info("Ảnh này không có đề xuất làm tròn. Chọn box và vẽ lại khi cần.")
    _, encoded = cv2.imencode(".png", pixels)
    # Revision in the component identity discards the previous editor value after a save.
    identity = f"{case}:{revision}"
    initial = previous["boxes"] if previous else (proposal if proposal is not None else original)
    value = canvas(image="data:image/png;base64," + base64.b64encode(encoded).decode(),
                   identity=identity, boxes=initial, original=original, readonly=readonly,
                   remediation=True, key="dfire_canvas_" + identity, default=None)
    current = value["boxes"] if isinstance(value, dict) and value.get("identity") == identity else initial
    st.caption(f"Số box đang xem: {len(current)}")
    if not readonly:
        with st.form("dfire_decision_" + identity):
            note = st.text_area("Ghi chú kiểm định", value=previous["note"] if previous else "", max_chars=1000)
            attested = st.checkbox("Tôi đã kiểm tra ảnh và các box")
            actions = st.columns(4)
            selected = [decision for column, decision, label in zip(
                actions, ("DRAFT", "CONFIRM", "REJECT", "UNCERTAIN"),
                ("Lưu nháp", "Xác nhận", "Từ chối", "Chưa chắc chắn"),
            ) if column.form_submit_button(label)]
        if selected:
            try:
                service.save(token, case, revision, selected[0], current, note, attested)
            except (PermissionError, ConflictError, ValueError, OSError) as error:
                st.error(str(error))
            else:
                st.rerun()
    with st.expander("Lịch sử kiểm định của tài khoản"):
        if revisions:
            st.dataframe([{k: r[k] for k in ("revision", "decision", "created_at", "note")} for r in reversed(revisions)])
        else:
            st.caption("Chưa có lịch sử.")
