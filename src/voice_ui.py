"""FireWatch overview extension. All device commands reauthorize at the service."""
from datetime import datetime, timedelta
import sqlite3

import streamlit as st

from .config import VoiceSettings
from .multi_floor_incident import REAL, DEMO, UNKNOWN
from .voice_policy import NAMES, two_level_message


def _clock(value):
    return datetime.fromtimestamp(value).strftime("%H:%M:%S") if value else "—"


def _run(voice, session, action, **args):
    try:
        result = voice.control(session, action, **args)
        if result in ("DUPLICATE", "COOLDOWN", "QUEUE_FULL"):
            st.warning("Chưa xếp lịch phát · " + result)
        else:
            st.toast("Điều phối · " + result)
    except (ValueError, PermissionError, RuntimeError) as exc:
        st.error(str(exc))
    except (OSError, sqlite3.Error):
        st.error("Lỗi tệp âm thanh hoặc SQLite. Kiểm tra lịch sử và thiết bị.")


@st.fragment(run_every=2)
def _live(manager):
    voice = manager.voice
    snap = voice.snapshot().select(REAL)
    state = voice.status()
    floors = sorted(({c.floor for c in snap.cameras} | set(snap.confirmed)) - {UNKNOWN},
                    key=lambda f: (len(f), f))
    for mode, title in ((REAL, "Nguồn vận hành"), (DEMO, "Video")):
        view = snap.select(mode)
        if view.ids:
            names = list(view.confirmed) + ([UNKNOWN] if view.unlocated else [])
            st.error(f"{title} · {len(view.ids)} hồ sơ đang mở · " + " · ".join(names))
    columns = st.columns(4)
    for i, (label, value) in enumerate((
        ("Tầng đã gán", len(floors)), ("Camera kết nối", f"{sum(c.connected for c in snap.cameras)}/{len(snap.cameras)}"),
        ("Tầng có cảnh báo AI", len(snap.confirmed)), ("Hồ sơ mở", len(snap.ids)),
        ("Tầng nghi vấn", len(snap.suspected)), ("Thiếu tín hiệu", len(snap.unknown)),
        ("Loa mặc định", state["health"]), ("Chờ phát", len(state["queue"])))):
        columns[i % 4].metric(label, value)
    st.caption("Camera trực tiếp · Thiếu tín hiệu tính cả tầng mất một phần camera. "
               "Giám sát không xác nhận an toàn. Loa chỉ phát tại máy trạm.")
    st.subheader("Trạng thái từng tầng")
    for floor in floors + ([UNKNOWN] if snap.unlocated or any(c.floor == UNKNOWN for c in snap.cameras) else []):
        cams = [c for c in snap.cameras if c.floor == floor]
        cases = [c for c in snap.cases if c.floor == floor]
        online = sum(c.connected for c in cams)
        if cases:
            label = "🔴 Cảnh báo AI"
        elif any(c.state == "SUSPECTED" for c in cams):
            label = "🟠 Nghi vấn"
        elif not cams or any(c.state != "MONITORING" for c in cams):
            label = "⚪ Chưa xác định"
        else:
            label = "🔵 Đang giám sát"
        with st.expander(f"{floor} · {label} · {online}/{len(cams)} kết nối · "
                         f"{len(cams)-online} ngoại tuyến · {len(cases)} hồ sơ", expanded=bool(cases)):
            for case in cases:
                st.text(f"#{case.id} · {case.mode} · {case.camera} · {case.area} · {case.state} · {case.confirmed_at}")
            for c in cams:
                st.text(f"{c.id} · {c.area} · {c.source} · {c.state} · {c.ai} · {_clock(c.updated)}")
    st.subheader("Điều phối âm thanh")
    st.text(f"{state['device']} · {state['status']} · {state['mode']} {state['kind']} · {state['elapsed']} s"
            f"   |   WAV ngoại tuyến · {state['assets']}")
    if state["playing"]:
        st.text(state["playing"])
    if state["error"] or state["database"]:
        st.error("Lỗi gần nhất · " + state["error"] + " " + state["database"])
    with st.expander("Xem hàng đợi"):
        if not state["queue"]:
            st.caption("Chưa có thông báo chờ.")
        for priority, mode, content in state["queue"]:
            st.text(f"P{priority} · {mode} · {content}")


def _controls(manager, session, admin):
    voice = manager.voice
    opts = voice.settings
    st.caption("Bật tự động chỉ áp dụng cho sự cố vận hành mới. Cấu hình hết hiệu lực khi trạm khởi động lại.")
    if admin:
        from .two_level_ui import configure
        configure(manager.two_level, session)
        with st.expander("Cấu hình loa và duyệt mẫu tiếng Việt"):
            st.caption("Mỹ Duyên · Nữ miền Nam · WAV vi-1 · Loa mặc định · Lưu lại sẽ dừng giọng nói hiện tại.")
            floor = st.selectbox("Nghe theo tầng", ["Tầng 2"] + [
                name.capitalize() for name in NAMES if name != "tầng 2"] + ["Chưa xác định"])
            extra = st.multiselect("Thêm tầng để nghe mẫu nhiều tầng",
                                   [n.capitalize() for n in NAMES if n != floor.casefold()])
            sample = (() if floor == "Chưa xác định" else (floor,)) + tuple(extra)
            st.text(two_level_message(sample).text)
            st.caption("Cấp 2 phát còi trước khi đọc trên loa tại trạm.")
            if st.button("Nghe trước thông báo", help="Mở đầu bằng câu kiểm tra thiết bị. Không gửi Telegram."):
                _run(voice, session, "preview", floors=sample)
            if st.button("Dừng nghe trước"):
                _run(voice, session, "stop")
            with st.form("voice_options"):
                enabled = st.checkbox("Bật loa FireWatch", opts.enabled)
                approved = st.checkbox("Tôi đã nghe và duyệt nội dung thông báo thoát nạn", opts.approved)
                auto = st.checkbox("Cho phép tự phát cảnh báo vận hành tại trạm này", opts.auto_operational_playback)
                grant = st.checkbox("Cho phép Quản lý phát mẫu đã duyệt", opts.allow_manager)
                debounce = st.number_input("Chờ gộp thông báo (ms)", 0, 500, opts.debounce_ms)
                cooldown = st.number_input("Giãn cập nhật (giây)", 1, 30, opts.cooldown_seconds)
                repeat = st.number_input("Chặn lặp (giây)", 10, 300, opts.repeat_interval_seconds)
                capacity = st.number_input("Sức chứa hàng đợi", 1, 64, opts.queue_capacity)
                timeout = st.number_input("Giới hạn phát (giây)", 20, 90, opts.playback_timeout_seconds)
                if st.form_submit_button("Lưu cấu hình loa"):
                    try:
                        settings = VoiceSettings(enabled, approved, auto, grant, capacity, timeout,
                                                 debounce, cooldown, repeat)
                        _run(voice, session, "configure", settings=settings)
                    except ValueError as exc:
                        st.error(str(exc))
        if st.button("Kiểm tra loa", disabled=not voice.settings.enabled):
            _run(voice, session, "test")
    if admin or (session and opts.allow_manager):
        if st.button("Phát thông báo thủ công đã duyệt", disabled=not voice.settings.enabled):
            _run(voice, session, "manual")
    if admin:
        with st.expander("Thao tác Admin"):
            if st.checkbox("Ưu tiên phát ngay cảnh báo cho các hồ sơ vận hành đang mở"):
                if st.button("Ngắt thông báo và phát cảnh báo ưu tiên"):
                    _run(voice, session, "override")
            key = st.number_input("Mã hồ sơ đã xác nhận cần kết thúc", min_value=1)
            st.caption("Chỉ cập nhật danh sách điều phối. Không phát thông báo hết nguy hiểm.")
            if st.button("Kết thúc hồ sơ điều phối"):
                _run(voice, session, "finish", case=key)
    st.info(("Loa bật" if voice.settings.enabled else "Loa tắt") +
            (" · Tự phát vận hành bật" if voice.settings.auto_operational_playback else " · Tự phát vận hành tắt"))


def _history(voice):
    st.caption("COMPLETED là kết quả backend. Chưa xác minh người nghe hoặc điện thoại nhận tin.")
    with st.form("voice_history"):
        a, b, c = st.columns(3)
        start = a.date_input("Từ ngày", value=None)
        end = b.date_input("Đến ngày", value=None)
        floor = c.text_input("Tên tầng lịch sử")
        actor = a.text_input("Người thực hiện")
        case = b.text_input("Incident ID")
        mode = c.selectbox("Nguồn", ["", REAL, DEMO])
        status = a.selectbox("Kết quả", ["", "QUEUED", "PLAYING", "FAILED", "COMPLETED",
                                         "CANCELLED", "PREEMPTED", "EXPIRED", "UNKNOWN"])
        kind = b.selectbox("Loại mẫu", ["", "A", "B", "C", "D", "E", "F", "G", "GENERAL", "PREVIEW"])
        page = c.number_input("Trang", 1, 1000000)
        st.form_submit_button("Xem lịch sử")
    if case and (not case.isdecimal() or len(case) > 18):
        st.warning("Nhập mã hồ sơ bằng số.")
        return
    try:
        rows = voice.store.history(page-1, floors=floor, actor=actor, incident_ids=int(case) if case else None,
                                   mode=mode, status=status, kind=kind,
                                   since=datetime.combine(start, datetime.min.time()).timestamp() if start else None,
                                   until=datetime.combine(end + timedelta(days=1), datetime.min.time()).timestamp()
                                   if end else None)
        if rows:
            st.dataframe(rows, hide_index=True, use_container_width=True)
        else:
            st.caption("Không có bản ghi trong trang này.")
    except sqlite3.Error:
        st.error("Không đọc được lịch sử SQLite.")


def render_voice(manager, session, admin):
    st.subheader("Điều phối thoát nạn")
    st.button("Làm mới trạng thái", key="voice_refresh")
    _live(manager)
    if not session:
        st.warning("Đăng nhập để điều khiển âm thanh và xem lịch sử.")
    else:
        _controls(manager, session, admin)
        _history(manager.voice)
    st.subheader("Sơ đồ đã duyệt theo tầng")
    st.caption("Tự chọn tầng cần xem. FireWatch không xác định vị trí của bạn hoặc đánh giá lối đi.")
    try:
        available = manager.floor_plans.floors()
        if not available:
            st.caption("Chưa có sơ đồ được duyệt.")
        for floor in st.multiselect("Xem đồng thời nhiều tầng", available):
            with st.expander(f"Sơ đồ · {floor}", expanded=True):
                plan = manager.floor_plans.read(floor)
                if plan:
                    st.image(plan[0], caption=f"{floor} · {plan[1]} UTC", use_container_width=True)
                else:
                    st.caption("Chưa có sơ đồ.")
    except (sqlite3.Error, OSError, ValueError):
        st.warning("Không tải được sơ đồ.")
