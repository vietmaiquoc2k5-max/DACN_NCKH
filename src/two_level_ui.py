"""Dashboard projection. Only the station clock decides expiry."""
import math
from pathlib import Path
import sqlite3

import streamlit as st

from .ui_state import format_display_timestamp


def configure(service, session):
    with st.expander("Tùy chọn nâng cao · Web Push và vận hành đã duyệt"):
        st.caption("Mặc định trạm phát loa và gửi ảnh Telegram khi kênh được bật. "
                   "Chỉ cần biên bản khi bật thêm chế độ vận hành có Web Push.")
        evidence = st.file_uploader("Biên bản nghiệm thu lưu tại trạm · tối đa 8 MB", type=["pdf", "json", "txt"])
        approved = st.checkbox("Tôi đã kiểm tra biên bản, duyệt âm thanh và cho phép tự động trên camera trực tiếp")
        try:
            if st.button("Bật thêm Web Push", disabled=not (approved and evidence)):
                service.configure(session, "LIVE", evidence.getvalue())
                st.rerun()
            if service.mode != "ALERT" and st.button("Dùng loa và Telegram mặc định"):
                service.configure(session, "ALERT")
                st.rerun()
        except (PermissionError, ValueError, OSError, sqlite3.Error) as exc:
            st.error(str(exc))


def current_case(manager, row):
    if row["state"] == "PENDING":
        return True
    worker = manager.workers.get(row["camera_name"])
    return bool(worker and worker.running and row["created"] >= manager.start_time
                and (worker.config.source_type == "VIDEO_TEST") == bool(row["is_demo"]))


def case_title(row):
    prefix = "[DIỄN TẬP] " if row["is_demo"] else ""
    stamp = format_display_timestamp(row["event_confirmed_at"] or row["timestamp"])
    return f"{prefix}#{row['id']} · {row['camera_name']} · {row['detection_floor'] or 'Chưa xác định tầng'} · {stamp}"


@st.fragment(run_every=.5)
def panel(manager, session, history=False):
    service = manager.two_level
    try:
        role = manager.web_accounts.role(session, False)
        if service.mode == "DRILL":
            st.caption("Camera trực tiếp · Chỉ báo tại trạm khi chưa duyệt vận hành. Video kiểm thử có thể gửi Telegram ở cấp 2.")
        if service.error:
            st.error("Lỗi cảnh báo hai cấp · " + service.error)
        rows = service.active()
        pending_rows = [r for r in rows if r["state"] == "PENDING"]
        emergencies = [r for r in reversed(rows) if r["state"] == "ESCALATED"]
        current = [r for r in emergencies if current_case(manager, r)]
        current_ids = {r["id"] for r in current}
        earlier = [r for r in emergencies if r["id"] not in current_ids]
        open_real = sum(not r["is_demo"] for r in earlier)
        if open_real and not history:
            st.caption(f"{open_real} hồ sơ camera chưa kết thúc · Xem trong Cảnh báo & lịch sử")
        if (current or service.playing) and role in ("admin", "manager"):
            if st.button("Dừng còi và giọng nói", key="fw_stop_current_audio",
                         help="Dừng âm thanh các hồ sơ hiện tại. Sự cố mới vẫn được báo."):
                service.stop_audio(session)
                st.toast("Đã dừng âm thanh hiện tại.")
        current.sort(key=lambda r: bool(r["is_demo"]))
        selected = current[:1]
        if len(current) > 1:
            for demo in (False, True):
                group = [r for r in current if bool(r["is_demo"]) == demo]
                if group:
                    floors = dict.fromkeys(r["detection_floor"] or "Chưa xác định tầng" for r in group)
                    prefix = "[DIỄN TẬP] " if demo else ""
                    st.caption(f"{prefix}{len(group)} hồ sơ cấp 2 · " + ", ".join(floors))
            by_id = {r["id"]: r for r in current}
            choice = st.selectbox("Cảnh báo đang theo dõi", list(by_id),
                                  format_func=lambda key: case_title(by_id[key]), key="fw_current_case")
            selected = [by_id[choice]]
        if history and earlier:
            previous = {r["id"]: r for r in earlier}
            choice = st.selectbox(f"Hồ sơ chưa kết thúc từ các phiên trước ({len(earlier)})",
                                  list(previous), index=None, placeholder="Chọn hồ sơ để xem và xử lý",
                                  format_func=lambda key: case_title(previous[key]), key="fw_previous_case")
            if choice is not None:
                selected.append(previous[choice])
        plans = {r["detection_floor"] for r in selected if r["detection_floor"]}
        for row in pending_rows + selected:
            key = row["id"]
            floor = row["detection_floor"] or "Chưa xác định tầng"
            mode = "[DIỄN TẬP] · " if row["is_demo"] else ""
            pending = row["state"] == "PENDING"
            if pending:
                remaining = max(0, math.ceil(row["deadline"] - service.clock()))
                kind = {"SMOKE": "khói", "FIRE": "lửa"}.get(row["label"].upper(), "lửa hoặc khói")
                st.warning(f"{mode}CẤP 1 · #{key} · Nghi có {kind} tại {floor} · Còn {remaining} giây")
                st.caption("Chỉ báo người trực. Nếu chưa xác nhận cháy hoặc báo giả khi hết giờ, "
                           + ("trạm sẽ mô phỏng báo cháy cấp 2." if row["mode"] == "DRILL" else
                              "FireWatch sẽ phát còi, đọc thông báo và gửi cảnh báo qua các kênh đã bật."))
            else:
                source = "AI tự nâng cấp" if row["escalation_source"] == "AUTO" else "Người trực xác nhận cháy"
                st.error(f"{mode}KHẨN CẤP 2 · #{key} · {floor} · {source}")
            left, right = st.columns([1, 3])
            image = Path(row["image_path"] or "")
            if image.is_file():
                left.image(str(image), width=180)
            else:
                left.caption("Ảnh chưa có")
            with right:
                kind = {"SMOKE": "Khói", "FIRE": "Lửa"}.get(row["label"], row["label"])
                stamp = format_display_timestamp(row["event_confirmed_at"] or row["timestamp"])
                st.text(f"{row['camera_name']} · {row['detection_area'] or 'Chưa rõ khu vực'} · "
                        f"{kind} {row['confidence']:.1%} · {stamp}")
                if pending and row["received_by"]:
                    st.caption("Đã tiếp nhận · " + row["received_by"] + " · Đồng hồ vẫn chạy")
                if pending and role in ("manager", "admin"):
                    a, b, c = st.columns(3)
                    action = None
                    if a.button("Xác nhận cháy", key=f"fire_{key}", type="primary"):
                        action = "CONFIRM"
                    if b.button("Đã tiếp nhận", key=f"seen_{key}", disabled=bool(row["received_by"])):
                        action = "RECEIVED"
                    with c.form(f"false_{key}"):
                        reason = st.text_input("Lý do báo giả", max_chars=500, key=f"why_{key}")
                        if st.form_submit_button("Báo giả"):
                            action = "FALSE_ALARM"
                    if action:
                        state = service.decide(session, key, action, reason)
                        st.toast(f"#{key} · {state}")
                        st.rerun()
                elif not pending and role == "admin":
                    if st.button(f"Kết thúc hồ sơ #{key}", key=f"finish_{key}"):
                        service.finish(session, key)
                        st.rerun()
        for floor in sorted(plans):
            plan = manager.floor_plans.read(floor)
            if plan:
                st.image(plan[0], caption=f"Sơ đồ đã duyệt · {floor} · {plan[1]} UTC")
            elif history:
                st.caption(f"{floor} · Chưa có sơ đồ đã duyệt")
        if history and role == "admin":
            results = service.outcomes()
            if results:
                with st.expander("Kết quả chuyển cảnh báo gần đây"):
                    st.caption("QUEUED chỉ xác nhận đã xếp hàng. HELD cần đối chiếu sau khởi động lại.")
                    st.dataframe(results, hide_index=True)
    except (KeyError, ValueError, OSError, PermissionError, sqlite3.Error) as exc:
        st.error(str(exc))
