"""Per-image visual decisions for the D-Fire rounding queue."""
from pathlib import PurePosixPath
import sqlite3

import cv2
import streamlit as st

from ground_truth_studio.dfire_rounding import bbox_statistics, serialize_review_boxes
from ground_truth_studio.review_repository import ConflictError


PAGE_SIZE = 4
DECISION_LABELS = {"CONFIRM": "Xác nhận", "REJECT": "Từ chối", "UNCERTAIN": "Chưa chắc chắn"}
STATE_LABELS = {"PENDING": "Chưa có bản nháp", "DRAFT": "Bản nháp", **DECISION_LABELS}


def geometry_ok(boxes):
    try:
        serialize_review_boxes(boxes)
    except ValueError:
        return False
    return True


def describe_changes(original, current):
    if original == current:
        return "Tọa độ, lớp và thứ tự khớp nhãn gốc."
    old_classes = [box["class_id"] for box in original]
    new_classes = [box["class_id"] for box in current]
    if len(original) != len(current):
        return f"Số bbox thay đổi từ {len(original)} thành {len(current)}."
    if old_classes != new_classes:
        return "Lớp hoặc thứ tự bbox khác nhãn gốc."
    return "Tọa độ hoặc thứ tự bbox khác nhãn gốc."


def _thumbnail(pixels, boxes):
    height, width = pixels.shape[:2]
    scale = min(1, 720 / max(height, width))
    preview = cv2.resize(pixels, (max(1, round(width * scale)), max(1, round(height * scale))),
                         interpolation=cv2.INTER_AREA) if scale < 1 else pixels.copy()
    h, w = preview.shape[:2]
    for box in boxes:
        x, y, bw, bh = (box[k] for k in ("x", "y", "w", "h"))
        left = round(max(0, min(1, x - bw / 2)) * (w - 1))
        top = round(max(0, min(1, y - bh / 2)) * (h - 1))
        right = round(max(0, min(1, x + bw / 2)) * (w - 1))
        bottom = round(max(0, min(1, y + bh / 2)) * (h - 1))
        color = (255, 210, 0) if box["class_id"] == 0 else (0, 90, 255)
        cv2.rectangle(preview, (left, top), (right, bottom), color, 2)
    return preview


def _case_tile(service, token, case, rows, history, open_detail):
    revision, state = rows[case]["revision"], rows[case]["state"]
    latest = history[case][-1] if revision else None
    st.markdown(f"**{PurePosixPath(case).name}**")
    st.caption(f"{STATE_LABELS[state]} · Revision {revision}")
    try:
        _, pixels, original, proposal = service.inspect(token, case)
    except (ValueError, OSError, ArithmeticError) as error:
        st.error(f"Không đọc được nguồn đã pin. {error}")
        return
    boxes = latest["boxes"] if latest else (proposal if proposal is not None else original)
    height, width = pixels.shape[:2]
    counts = bbox_statistics(boxes, width, height)
    valid = geometry_ok(boxes)
    st.image(_thumbnail(pixels, boxes), channels="BGR", width="stretch",
             caption=f"{counts['smoke']} Khói · {counts['fire']} Lửa · {counts['total']} bbox")
    st.caption(describe_changes(original, boxes))
    st.caption("Hình học hợp lệ" if valid else "Cần xem lại hình học trước khi xác nhận")
    st.button("Mở ảnh đầy đủ", key="dfire_open_full_" + case, on_click=open_detail, args=(case,))
    with st.form(f"dfire_gallery_decision_{case}:{revision}"):
        note = st.text_area("Ghi chú kiểm định", value=latest["note"] if latest else "", max_chars=1000)
        decision = st.radio("Quyết định cho ảnh này", list(DECISION_LABELS), index=None,
                            format_func=DECISION_LABELS.get, horizontal=True)
        attested = st.checkbox("Tôi đã trực tiếp xem và kiểm tra ảnh này")
        submitted = st.form_submit_button("Lưu quyết định ảnh này")
    if not submitted:
        return
    if decision is None or not attested:
        st.error("Chọn quyết định và xác nhận đã kiểm tra riêng ảnh này.")
        return
    try:
        service.save(token, case, revision, decision, boxes, note, attested)
    except (PermissionError, ConflictError, ValueError, OSError, sqlite3.Error) as error:
        st.error(f"Không lưu được quyết định. {error}")
    else:
        st.session_state["dfire_save_feedback"] = f"Đã lưu revision {revision + 1} cho {case}."
        st.rerun()


def review_gallery(service, token, cases, rows, history, open_detail):
    page_key = "dfire_gallery_page"
    pages = (len(cases) + PAGE_SIZE - 1) // PAGE_SIZE
    if st.session_state.get(page_key, 1) > pages:
        st.session_state[page_key] = pages
    previous, label, following = st.columns([1, 2, 1])
    page = label.number_input("Trang thư viện", min_value=1, max_value=pages, step=1, disabled=pages == 1,
                              key=page_key, bind="query-params")
    previous.button("Trang trước", disabled=page == 1, on_click=st.session_state.__setitem__,
                    args=(page_key, page - 1))
    label.caption(f"Trang {page}/{pages} · {len(cases)} ảnh cần quyết định nội dung")
    following.button("Trang sau", disabled=page == pages, on_click=st.session_state.__setitem__,
                     args=(page_key, page + 1))
    st.caption("Nét liền xanh là bbox Khói. Nét liền đỏ là bbox Lửa. Mở ảnh đầy đủ để xem lớp phủ nhãn gốc.")
    start = (page - 1) * PAGE_SIZE
    columns = st.columns(2)
    for i, case in enumerate(cases[start:start + PAGE_SIZE]):
        with columns[i % len(columns)].container(border=True):
            _case_tile(service, token, case, rows, history, open_detail)
