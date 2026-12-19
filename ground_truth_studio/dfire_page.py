"""Bounding-box proposal workspace for D-Fire."""
from __future__ import annotations

import base64
import hashlib
import os
import sqlite3

import cv2
import streamlit as st

from ground_truth_studio.bbox_page import canvas
from ground_truth_studio.dfire_gallery import STATE_LABELS, describe_changes, geometry_ok, review_gallery
from ground_truth_studio.dfire_geometry import GEOMETRY, mark_outside_edges
from ground_truth_studio.dfire_review import (
    BLOCKED, BUCKETS, CONFLICT, QUEUE_STATUSES, ROUNDING, TECHNICAL, VISUAL,
    DFireReview, pending_queue_csv, review_queue, rounding_queue,
)
from ground_truth_studio.dfire_rounding import bbox_statistics, serialize_review_boxes
from ground_truth_studio.review_repository import ConflictError


FAST = "FAST"
FAST_MODE_KEY = "dfire_fast_mode"
FAST_DETAIL = "Một ảnh"
FAST_GALLERY = "Thư viện ảnh"
FAST_CASE_KEY = f"dfire_case_{ROUNDING}_ROUNDING_FAST"
ROUNDING_VIEWS = {
    TECHNICAL: "Đề xuất kỹ thuật chờ xác nhận",
    VISUAL: "Cần kiểm định trực quan",
    CONFLICT: "Xung đột với bản nháp",
    "CONFIRM": "Đã xác nhận",
    "REJECT": "Đã từ chối",
    "UNCERTAIN": "Chưa chắc chắn",
    BLOCKED: "Đang bị chặn",
    FAST: "Kiểm định nhanh",
}


def _discard_batch_preview():
    st.session_state.pop("dfire_batch_preview", None)


def _select_batch(cases):
    st.session_state["dfire_batch_cases"] = cases
    _discard_batch_preview()


def _open_fast_detail(case):
    st.session_state[FAST_MODE_KEY] = FAST_DETAIL
    st.session_state[FAST_CASE_KEY] = case
    st.session_state.pop("dfire_manual_after", None)


def _show_bbox_statistics(source, current, pixels):
    st.caption("Mã lớp YOLO: 0 = Khói; 1 = Lửa.")
    height, width = pixels.shape[:2]
    for label, stats in (("Nhãn gốc", source), ("BBox đang xem", bbox_statistics(current, width, height))):
        st.caption(
            f"{label} · {stats['smoke']} Khói, {stats['fire']} Lửa, tổng {stats['total']} bbox"
            f" · {stats['violations']} vi phạm hình học · Vượt biên tối đa {stats['max_overrun_px']:.4g} px"
        )


def _visual_filter(cases, rows, history):
    labels = {
        "ALL": "Tất cả",
        "DRAFT_OK": "Bản nháp hợp lệ về hình học",
        "PENDING": "Ảnh chưa có bản nháp",
        "NEEDS_EDIT": "Bản nháp cần chỉnh bbox",
    }
    groups = {key: [] for key in labels if key != "ALL"}
    for case in cases:
        if rows[case]["state"] == "PENDING":
            groups["PENDING"].append(case)
            continue
        try:
            serialize_review_boxes(history[case][-1]["boxes"])
        except ValueError:
            groups["NEEDS_EDIT"].append(case)
        else:
            groups["DRAFT_OK"].append(case)
    labels.update({key: f"{text} ({len(groups[key])})" for key, text in labels.items() if key in groups})
    selected = st.selectbox("Lọc theo tình trạng bản nháp", list(labels), format_func=labels.get,
                            key="dfire_visual_filter", bind="query-params")
    return cases if selected == "ALL" else groups[selected]


def _rounding_workspace(service, token, history):
    pins = tuple((case, row["raw_sha256"], row["annotation_sha256"]) for case, row in service.cases.items()
                 if row["bucket"] == ROUNDING)
    cache_key = (token, "V9.2.3", pins)
    snapshot = st.session_state.get("dfire_rounding_scan")
    if st.button("Phân tích lại nguồn") or not snapshot or snapshot[0] != cache_key:
        with st.spinner("Đối chiếu SHA-256 và phân tích tọa độ nguồn…"):
            snapshot = (cache_key, service.rounding_evidence(token))
        st.session_state["dfire_rounding_scan"] = snapshot
        _discard_batch_preview()
    rows = rounding_queue(snapshot[1], history)
    groups = {key: [] for key in ROUNDING_VIEWS}
    for case, row in rows.items():
        group = row["classification"]
        if group != BLOCKED and row["state"] in ("CONFIRM", "REJECT", "UNCERTAIN"):
            group = row["state"]
        groups[group].append(case)
    groups[FAST] = sorted(groups[VISUAL] + groups[CONFLICT] + groups["UNCERTAIN"])
    st.caption(f"Tổng {len(rows)} ảnh · {sum(row['classification'] == TECHNICAL for row in snapshot[1].values())} "
               "đề xuất kỹ thuật theo nguồn")
    st.dataframe([{"Trạng thái": label, "Số ảnh": len(groups[key])}
                  for key, label in ROUNDING_VIEWS.items() if key != FAST], hide_index=True)
    st.caption(f"Theo revision hiện tại · Bản nháp {sum(row['state'] == 'DRAFT' for row in rows.values())} "
               f"· Chưa có revision {sum(row['state'] == 'PENDING' for row in rows.values())}")
    if not any(groups[k] for k in (TECHNICAL, VISUAL, CONFLICT, BLOCKED, "UNCERTAIN")):
        st.success("Đã hoàn tất nhóm đề xuất làm tròn.")
    if saved := st.session_state.pop("dfire_batch_saved", None):
        st.success(f"Đã lưu {saved[0]} quyết định kỹ thuật. Mã lô {saved[1]}.")
    view = st.radio("Kết quả phân tích", list(ROUNDING_VIEWS), format_func=ROUNDING_VIEWS.get,
                    horizontal=True, key="dfire_rounding_view", bind="query-params")
    cases = groups[view]
    if not cases:
        st.info("Nhóm này không còn ảnh.")
        return None
    if view == FAST:
        mode = st.radio("Bố cục kiểm định nhanh", [FAST_DETAIL, FAST_GALLERY], horizontal=True,
                        key=FAST_MODE_KEY, bind="query-params")
        if mode == FAST_GALLERY:
            review_gallery(service, token, cases, rows, history, _open_fast_detail)
            return None
        st.caption(f"Còn {len(cases)} ảnh cần quyết định nội dung.")
        return cases
    if view in (VISUAL, CONFLICT, "UNCERTAIN"):
        if view == VISUAL:
            cases = _visual_filter(cases, rows, history)
            if not cases:
                st.info("Bộ lọc này không còn ảnh.")
                return None
        if view == "UNCERTAIN":
            st.info("Mở lại revision Chưa chắc chắn để đối chiếu nội dung. Khi lưu, Studio thêm revision mới.")
        st.dataframe([{"Ảnh": case, "Lý do kỹ thuật": rows[case]["reason"],
                       "Bản nháp": rows[case]["equivalence"],
                       "Quyết định": rows[case]["state"]} for case in cases], hide_index=True)
        return cases
    if view in ("CONFIRM", "REJECT", BLOCKED):
        st.dataframe([{"Ảnh": case, "Lý do kỹ thuật": rows[case]["reason"],
                       "Quyết định": rows[case]["state"]} for case in cases], hide_index=True)
        return None

    st.button("Chọn tất cả ảnh đủ điều kiện", on_click=_select_batch, args=(cases,))
    if "dfire_batch_cases" in st.session_state:
        valid = [case for case in st.session_state["dfire_batch_cases"] if case in cases]
        if valid != st.session_state["dfire_batch_cases"]:
            _select_batch(valid)
    selected = st.multiselect("Chọn ảnh để duyệt tọa độ", cases, key="dfire_batch_cases",
                              on_change=_discard_batch_preview)
    st.caption(f"Đã chọn {len(selected)} ảnh.")
    if not selected:
        return None
    case = st.selectbox("Xem trước ảnh đã chọn", selected)
    row = rows[case]
    drafts = history.get(case, ())
    draft = drafts[-1]["boxes"] if row["state"] == "DRAFT" else None
    if draft is not None:
        st.caption(f"Revision {row['revision']} · {row['equivalence']}")
    try:
        source_row, pixels, original, _ = service.inspect(token, case, include_statistics=True)
    except (ValueError, OSError) as error:
        st.error(f"Không mở được nguồn đã pin. Hãy phân tích lại. {error}")
        return None
    _, encoded = cv2.imencode(".png", pixels)
    shown = row["boxes"]
    if draft is not None and st.radio("Lớp phủ", ("Đề xuất kỹ thuật", "Bản nháp"), horizontal=True) == "Bản nháp":
        shown = draft
    identity = f"rounding:{case}:{row['proposal_sha256']}:{row['revision']}:{shown is draft}"
    canvas(image="data:image/png;base64," + base64.b64encode(encoded).decode(),
           identity=identity, boxes=shown, original=original, readonly=True,
           remediation=True, key="dfire_rounding_" + identity, default=None)
    st.caption("Nét đứt là box gốc. Nét liền là đề xuất nằm trong giới hạn độ chính xác của nhãn và nửa pixel.")
    _show_bbox_statistics(source_row["source_statistics"], shown, pixels)
    st.dataframe([
        {"Lớp": "Khói" if new["class_id"] == 0 else "Lửa",
         "Gốc (x, y, w, h)": str(tuple(old[k] for k in ("x", "y", "w", "h"))),
         "Đề xuất (x, y, w, h)": str(tuple(new[k] for k in ("x", "y", "w", "h"))),
         "Dịch biên X (px)": shift[0], "Dịch biên Y (px)": shift[1]}
        for old, new, shift in zip(original, row["boxes"], row["edge_shifts_px"])
    ], hide_index=True)
    current_scope = {name: (rows[name]["revision"], rows[name]["proposal_sha256"]) for name in sorted(selected)}
    if st.button("Kiểm tra phạm vi lô"):
        st.session_state["dfire_batch_preview"] = (token, current_scope)
    if st.session_state.get("dfire_batch_preview") != (token, current_scope):
        _discard_batch_preview()
        return None
    requests = current_scope
    count = len(requests)
    st.caption(f"Lô sẽ lưu quyết định tọa độ cho {count} ảnh đã chọn.")
    st.code("\n".join(requests), language=None)
    fingerprint = hashlib.sha256(repr(requests).encode()).hexdigest()
    with st.form("dfire_batch_" + fingerprint, clear_on_submit=True):
        attested = st.checkbox(f"Tôi xác nhận sửa tọa độ kỹ thuật cho đúng {count} ảnh trong danh sách này.")
        confirmed = st.form_submit_button("Lưu quyết định cho cả lô")
    if confirmed:
        try:
            batch_id = service.approve_rounding_batch(token, requests, count, attested)
        except (PermissionError, ConflictError, ValueError, OSError, sqlite3.Error) as error:
            st.error(f"Không lưu lô. {error}")
        else:
            st.session_state.pop("dfire_batch_preview", None)
            st.session_state["dfire_batch_saved"] = (count, batch_id)
            st.rerun()
    return None


def dfire_bbox_page(repository, token):
    st.subheader("Kiểm định bbox D-Fire")
    if feedback := st.session_state.pop("dfire_save_feedback", None):
        st.success(feedback)
    try:
        service = DFireReview(repository)
        history = service.history(token, include_rounding_mismatches=True)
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

    def resume_draft(case):
        st.session_state["dfire_rounding_workspace"] = False
        navigate(service.cases[case]["bucket"], "DRAFT", case)

    if request := st.session_state.pop("dfire_navigation", None):
        bucket, status, case, after = request
        eligible = queue[bucket][status]
        if after is not None:
            case = next((path for path in eligible if path > after), eligible[0] if eligible else None)
        st.session_state["dfire_bucket"] = bucket
        st.session_state["dfire_filter"] = status
        st.session_state[f"dfire_case_{bucket}_{status}"] = case if case in eligible else (eligible[0] if eligible else None)

    with st.expander("Bản nháp của tôi"):
        drafts = [case for group in queue.values() for case in group["DRAFT"] if history[case][-1]["source_matches"]]
        if drafts:
            draft = st.selectbox("Chọn bản nháp", drafts, key="dfire_own_draft")
            st.button("Tiếp tục bản nháp", on_click=resume_draft, args=(draft,))
        else:
            st.caption("Tài khoản này chưa có bản nháp.")

    geometry_enabled = os.environ.get("GT_DFIRE_GEOMETRY_ASSIST") == "1"
    bucket = st.selectbox("Nhóm kiểm định", list(BUCKETS), format_func=BUCKETS.get, key="dfire_bucket",
                          bind="query-params" if geometry_enabled else None)
    geometry_workspace = geometry_enabled and bucket == GEOMETRY
    manual_workspace = bucket == ROUNDING and st.toggle("Phân tích làm tròn và duyệt theo lô",
                                                       key="dfire_rounding_workspace", bind="query-params")
    if manual_workspace:
        cases = _rounding_workspace(service, token, history)
        if cases is None:
            return
        status = "ROUNDING_FAST" if st.session_state.get("dfire_rounding_view") == FAST else "ROUNDING_MANUAL"
    else:
        status = st.selectbox("Trạng thái ảnh", list(QUEUE_STATUSES), format_func=QUEUE_STATUSES.get,
                              key="dfire_filter", bind="query-params" if geometry_enabled else None)
        cases = queue[bucket][status]
    group = queue[bucket]
    total = len(group["ALL"])
    if total:
        complete = len(group["DECIDED"])
        st.progress(complete / total, text=f"Đã quyết định {complete}/{total} · Bản nháp {len(group['DRAFT'])}")
        if geometry_workspace:
            st.caption(f"Còn {total - complete} ảnh chưa có quyết định.")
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
    if manual_workspace and (after := st.session_state.pop("dfire_manual_after", None)):
        st.session_state[case_key] = next((name for name in cases if name > after), cases[0])
    if case_key in st.session_state and st.session_state[case_key] not in cases:
        st.session_state[case_key] = cases[0]
    case = st.selectbox("Ảnh cần kiểm định", cases, key=case_key,
                        bind="query-params" if manual_workspace or geometry_workspace else None)
    if manual_workspace:
        st.button("Ảnh tiếp theo", on_click=st.session_state.__setitem__, args=("dfire_manual_after", case))
    try:
        kwargs = {"include_clipping": True} if geometry_workspace else {}
        row, pixels, original, proposal = service.inspect(token, case, include_statistics=True, **kwargs)
    except (ValueError, OSError, ArithmeticError) as error:
        st.error(f"Không đọc được ảnh hoặc nhãn đã pin: {error}")
        return
    revisions = history.get(case, [])
    previous = revisions[-1] if revisions else None
    if previous and not previous["source_matches"]:
        st.error("Revision hiện tại thuộc nguồn khác. Cần đối chiếu provenance trước khi lưu.")
        return
    revision = previous["revision"] if previous else 0
    readonly = row["split"] == "test"
    fast_detail = status == "ROUNDING_FAST"
    st.caption(f"Ảnh đang kiểm định: {case}")
    if fast_detail:
        state = previous["decision"] if previous else "PENDING"
        st.caption(f"{STATE_LABELS[state]} · Revision {revision}")
    if "source_statistics" in row:
        st.caption(f"Split {row['split']}")
    else:
        st.caption(f"Split {row['split']} · Vượt biên tối đa {row['max_overrun_px']:.4g} px · 0 Khói / 1 Lửa")
    st.caption("Nét đứt là box gốc. Nét liền là box đang xem hoặc đang chỉnh.")
    if readonly:
        st.warning("Ảnh Test chỉ để xem. Chưa có phê duyệt chỉnh sửa.")
    elif proposal is None and not geometry_workspace:
        st.info("Ảnh này không có đề xuất làm tròn. Chọn box và vẽ lại khi cần.")
    # Revision in the component identity discards the previous editor value after a save.
    identity = f"{case}:{revision}" + (":fast" if fast_detail else "")
    initial = previous["boxes"] if previous else (proposal if proposal is not None else original)
    editing = True
    using_clipping = False
    if geometry_workspace:
        measurements = row["clipping_measurements"]
        edges = {"left": "trái", "top": "trên", "right": "phải", "bottom": "dưới"}
        st.caption("Viền đỏ đánh dấu cạnh vượt biên. Hãy kiểm tra nội dung trước khi lưu quyết định.")
        st.dataframe([{"BBox": item["bbox_index"], "Cạnh": ", ".join(edges[s] for s in item["outside_edges"]),
                       "Vượt tối đa (px)": max(item["overrun_px"]), "IoU với box gốc": item["intersection_iou"]}
                      for item in measurements if item["outside_edges"]], hide_index=True)
        clipping = row["clipping_boxes"]
        if clipping is not None:
            keep = "Giữ tọa độ bản nháp" if previous else "Giữ tọa độ gốc"
            choice = st.radio("Tọa độ để chỉnh sửa", [keep, "Dùng đề xuất clipping"],
                              key="dfire_clipping_" + identity)
            if choice == "Dùng đề xuất clipping":
                initial = clipping
                using_clipping = True
                identity += ":clip"
        else:
            st.warning("Không có phương án clipping giữ được mọi bbox. Kiểm tra và chỉnh sửa thủ công.")
        pixels = mark_outside_edges(pixels, measurements)
    if manual_workspace and previous:
        evidence = st.session_state["dfire_rounding_scan"][1][case]
        choices = ["Tiếp tục chỉnh sửa bản nháp", "Giữ bản nháp"]
        if evidence.get("boxes") is not None:
            choices.append("Dùng đề xuất kỹ thuật")
        choice = st.radio("Tọa độ để kiểm định", choices, index=1 if fast_detail else 0,
                          key="dfire_resolution_" + identity)
        if choice == "Dùng đề xuất kỹ thuật":
            initial = evidence["boxes"]
        editing = choice == "Tiếp tục chỉnh sửa bản nháp"
        identity += ":" + str(choices.index(choice))
    _, encoded = cv2.imencode(".png", pixels)
    value = canvas(image="data:image/png;base64," + base64.b64encode(encoded).decode(),
                   identity=identity, boxes=initial, original=original, readonly=readonly or not editing,
                   remediation=True, native_resolution=fast_detail, key="dfire_canvas_" + identity, default=None)
    current = value["boxes"] if isinstance(value, dict) and value.get("identity") == identity else initial
    if "source_statistics" in row:
        _show_bbox_statistics(row["source_statistics"], current, pixels)
    else:
        st.caption(f"Số box đang xem: {len(current)}")
    if fast_detail:
        st.caption(describe_changes(original, current))
        st.caption("Hình học hợp lệ" if geometry_ok(current) else "Cần xem lại hình học trước khi xác nhận")
    if not readonly:
        with st.form("dfire_decision_" + identity):
            if using_clipping:
                st.caption("Đang chỉnh sửa từ đề xuất clipping")
            note = st.text_area("Ghi chú kiểm định", value=previous["note"] if previous else "", max_chars=1000)
            attested = st.checkbox("Tôi đã kiểm tra ảnh và các box")
            actions = [("DRAFT", "Lưu nháp"), ("DRAFT_NEXT", "Lưu nháp và chuyển ảnh tiếp theo"),
                       ("CONFIRM", "Xác nhận"), ("REJECT", "Từ chối"), ("UNCERTAIN", "Chưa chắc chắn")]
            if manual_workspace or geometry_workspace:
                actions.append(("CONFIRM_NEXT", "Xác nhận và chuyển ảnh tiếp theo"))
            if fast_detail:
                actions = [("DRAFT_NEXT", "Lưu nháp và chuyển ảnh tiếp theo"),
                           ("CONFIRM_NEXT", "Xác nhận và chuyển ảnh tiếp theo"),
                           ("REJECT_NEXT", "Từ chối và chuyển ảnh tiếp theo"),
                           ("UNCERTAIN_NEXT", "Chưa chắc chắn và chuyển ảnh tiếp theo")]
            selected = [decision for column, (decision, label) in zip(st.columns(len(actions)), actions)
                        if column.form_submit_button(label)]
        if selected:
            action = selected[0]
            try:
                service.save(token, case, revision, action.removesuffix("_NEXT"),
                             current, note, attested)
            except (PermissionError, ConflictError, ValueError, OSError) as error:
                st.error(str(error))
            else:
                st.session_state["dfire_save_feedback"] = f"Đã lưu revision {revision + 1} cho {case}."
                if manual_workspace and action.endswith("_NEXT"):
                    st.session_state["dfire_manual_after"] = case
                elif action == "DRAFT_NEXT" or (geometry_workspace and action == "CONFIRM_NEXT"):
                    navigate(bucket, "PENDING", after=case)
                elif action == "DRAFT" and not manual_workspace and status not in ("DRAFT", "ALL"):
                    navigate(bucket, "DRAFT", case)
                elif action != "DRAFT" and status == "DRAFT":
                    navigate(bucket, "DECIDED", case)
                st.rerun()
    with st.expander("Lịch sử kiểm định của tài khoản"):
        if revisions:
            st.dataframe([{**{k: r[k] for k in ("revision", "decision", "created_at", "note")},
                           "Mã lô": r.get("rounding_batch", {}).get("id"),
                           "SHA-256 đề xuất": r.get("rounding_batch", {}).get("proposal_sha256")}
                          for r in reversed(revisions)])
        else:
            st.caption("Chưa có lịch sử.")
