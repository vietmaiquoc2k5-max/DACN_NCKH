"""Dashboard projection. Only the station clock decides expiry."""
import math
from pathlib import Path
import sqlite3

import streamlit as st


def configure(service, session):
    with st.expander("Phê duyệt cảnh báo hai cấp"):
        st.caption("10 giây là chính sách thử nghiệm riêng của FireWatch. Loa laptop mô phỏng sơ tán. "
                   "Sau khi khởi động lại, trạm trở về diễn tập.")
        evidence = st.file_uploader("Biên bản nghiệm thu lưu tại trạm · tối đa 8 MB", type=["pdf", "json", "txt"])
        approved = st.checkbox("Tôi đã kiểm tra biên bản, duyệt âm thanh và cho phép tự động trên camera trực tiếp")
        try:
            if st.button("Bật vận hành hai cấp", disabled=not (approved and evidence)):
                service.configure(session, "LIVE", evidence.getvalue())
                st.rerun()
            if st.button("Chuyển về diễn tập"):
                service.configure(session, "DRILL")
                st.rerun()
        except (PermissionError, ValueError, OSError, sqlite3.Error) as exc:
            st.error(str(exc))


@st.fragment(run_every=.5)
def panel(manager, session):
    service = manager.two_level
    try:
        role = manager.web_accounts.role(session, False)
        if service.mode == "DRILL":
            st.caption("Diễn tập FireWatch · Loa tại trạm · Không gửi Telegram hoặc Web Push cho sự cố mới")
        if service.error:
            st.error("Lỗi cảnh báo hai cấp · " + service.error)
        rows = service.active()
        plans = set()
        for row in rows:
            key = row["id"]
            floor = row["detection_floor"] or "Chưa xác định tầng"
            mode = "DIỄN TẬP" if row["mode"] == "DRILL" else "VẬN HÀNH"
            pending = row["state"] == "PENDING"
            if pending:
                remaining = max(0, math.ceil(row["deadline"] - service.clock()))
                kind = {"SMOKE": "khói", "FIRE": "lửa"}.get(row["label"].upper(), "lửa hoặc khói")
                st.warning(f"{mode} · CẤP 1 · #{key} · Phát hiện {kind} tại {floor} · Còn {remaining} giây")
                st.caption("Chỉ báo người trực. Nếu chưa xác nhận cháy hoặc báo giả khi hết giờ, "
                           + ("trạm sẽ mô phỏng báo cháy cấp 2." if row["mode"] == "DRILL" else
                              "FireWatch sẽ phát còi, đọc thông báo và gửi cảnh báo qua các kênh đã bật."))
            else:
                source = "AI tự nâng cấp" if row["escalation_source"] == "AUTO" else "Người trực xác nhận cháy"
                st.error(f"{mode} · KHẨN CẤP 2 · #{key} · {floor} · {source}")
                if row["detection_floor"]:
                    plans.add(floor)
            left, right = st.columns([1, 3])
            image = Path(row["image_path"] or "")
            if image.is_file():
                left.image(str(image), use_container_width=True)
            else:
                left.caption("Ảnh chưa có")
            with right:
                st.text(f"{row['camera_name']} · {row['detection_area'] or 'Chưa rõ khu vực'} · "
                        f"{row['label']} {row['confidence']:.1%} · {row['event_confirmed_at'] or row['timestamp']}")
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
            else:
                st.warning(f"{floor} · Chưa có sơ đồ đã duyệt")
        if role == "admin":
            results = service.outcomes()
            if results:
                with st.expander("Kết quả chuyển cảnh báo gần đây"):
                    st.caption("QUEUED chỉ xác nhận đã xếp hàng. HELD cần đối chiếu sau khởi động lại.")
                    st.dataframe(results, hide_index=True)
    except (KeyError, ValueError, OSError, PermissionError, sqlite3.Error) as exc:
        st.error(str(exc))
