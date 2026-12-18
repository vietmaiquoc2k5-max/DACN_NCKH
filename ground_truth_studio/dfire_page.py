"""Bounding-box proposal workspace for D-Fire."""
from __future__ import annotations

import base64

import cv2
import streamlit as st

from ground_truth_studio.bbox_page import canvas
from ground_truth_studio.dfire_review import BUCKETS, QUEUE_STATUSES, DFireReview, pending_queue_csv, review_queue
from ground_truth_studio.review_repository import ConflictError


def dfire_bbox_page(repository, token):
    st.subheader("Kiểm định bbox D-Fire")
    try:
        service = DFireReview(repository)
        history = service.history(token)
    except (ValueError, OSError, KeyError) as error:
        st.error(f"Không mở được hàng đợi: {error}")
        return
    queue = review_queue(service.cases, history)
    st.dataframe([
        {"Nhóm": BUCKETS[bucket], **{label: len(group[status]) for status, label in QUEUE_STATUSES.items()}}
        for bucket, group in queue.items()
    ], hide_index=True)
    st.download_button("Tải danh sách ảnh chưa kiểm định", pending_queue_csv(queue),
                       "dfire_anh_chua_kiem_dinh.csv", "text/csv", on_click="ignore")

    def navigate(bucket, status, case=None, after=None):
        st.session_state["dfire_navigation"] = (bucket, status, case, after)

    if request := st.session_state.pop("dfire_navigation", None):
        bucket, status, case, after = request
        eligible = queue[bucket][status]
        if after is not None:
            case = next((path for path in eligible if path > after), eligible[0] if eligible else None)
        st.session_state["dfire_bucket"] = bucket
        st.session_state["dfire_filter"] = status
        st.session_state[f"dfire_case_{bucket}_{status}"] = case if case in eligible else (eligible[0] if eligible else None)

    with st.expander("Bản nháp của tôi"):
        drafts = [case for group in queue.values() for case in group["DRAFT"]]
        if drafts:
            draft = st.selectbox("Chọn bản nháp", drafts, key="dfire_own_draft")
            st.button("Tiếp tục bản nháp", on_click=navigate,
                      args=(service.cases[draft]["bucket"], "DRAFT", draft))
        else:
            st.caption("Tài khoản này chưa có bản nháp.")

    bucket = st.selectbox("Nhóm kiểm định", list(BUCKETS), format_func=BUCKETS.get, key="dfire_bucket")
    status = st.selectbox("Trạng thái ảnh", list(QUEUE_STATUSES), format_func=QUEUE_STATUSES.get, key="dfire_filter")
    cases = queue[bucket][status]
    group = queue[bucket]
    total = len(group["ALL"])
    if total:
        complete = len(group["DECIDED"])
        st.progress(complete / total, text=f"Đã quyết định {complete}/{total} · Bản nháp {len(group['DRAFT'])}")
    if not cases:
        st.info(f"Không còn ảnh ở trạng thái «{QUEUE_STATUSES[status]}» trong nhóm này.")
        buckets = list(BUCKETS)
        index = buckets.index(bucket)
        if index + 1 < len(buckets):
            st.button("Chuyển sang nhóm tiếp theo", on_click=navigate, args=(buckets[index + 1], status))
        else:
            st.button("Về nhóm đầu tiên", on_click=navigate, args=(buckets[0], status))
        return
    case_key = f"dfire_case_{bucket}_{status}"
    if st.session_state.get(case_key) not in cases:
        st.session_state[case_key] = cases[0]
    case = st.selectbox("Ảnh cần kiểm định", cases, key=case_key)
    try:
        row, pixels, original, proposal = service.inspect(token, case)
    except (ValueError, OSError) as error:
        st.error(f"Không đọc được ảnh hoặc nhãn đã pin: {error}")
        return
    revisions = history.get(case, [])
    previous = revisions[-1] if revisions else None
    revision = previous["revision"] if previous else 0
    readonly = row["split"] == "test"
    st.caption(f"Ảnh đang kiểm định: {case}")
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
            actions = st.columns(5)
            selected = [decision for column, decision, label in zip(
                actions, ("DRAFT", "DRAFT_NEXT", "CONFIRM", "REJECT", "UNCERTAIN"),
                ("Lưu nháp", "Lưu nháp và chuyển ảnh tiếp theo", "Xác nhận", "Từ chối", "Chưa chắc chắn"),
            ) if column.form_submit_button(label)]
        if selected:
            action = selected[0]
            try:
                service.save(token, case, revision, "DRAFT" if action == "DRAFT_NEXT" else action,
                             current, note, attested)
            except (PermissionError, ConflictError, ValueError, OSError) as error:
                st.error(str(error))
            else:
                if action == "DRAFT_NEXT":
                    navigate(bucket, "PENDING", after=case)
                elif action == "DRAFT" and status not in ("DRAFT", "ALL"):
                    navigate(bucket, "DRAFT", case)
                elif action != "DRAFT" and status == "DRAFT":
                    navigate(bucket, "DECIDED", case)
                st.rerun()
    with st.expander("Lịch sử kiểm định của tài khoản"):
        if revisions:
            st.dataframe([{k: r[k] for k in ("revision", "decision", "created_at", "note")} for r in reversed(revisions)])
        else:
            st.caption("Chưa có lịch sử.")
