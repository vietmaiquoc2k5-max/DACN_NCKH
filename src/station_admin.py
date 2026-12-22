"""Web controls for station administrators and report readers."""
from datetime import datetime
import hashlib
import os
from pathlib import Path
import sqlite3
from zipfile import BadZipFile

import pandas as pd
import streamlit as st

from src.web_access import ROLES
from src.station_backup import snapshot
from src.incident_reports import excel_report, pdf_report


def login(accounts, local):
    token = st.session_state.get("_fw_auth")
    role = accounts.role(token, local)
    if role:
        return role
    if token:
        st.session_state.clear()
    _, area, _ = st.columns([1, 2, 1])
    with area:
        st.header("FireWatch · Đăng nhập")
        if not accounts.users():
            st.warning("Vui lòng tạo quản trị viên đầu tiên trên máy chạy FireWatch.")
            st.stop()
        with st.form("fw_login", clear_on_submit=True):
            user = st.text_input("Tên đăng nhập", key="login_user")
            password = st.text_input("Mật khẩu", type="password", key="login_password", max_chars=256)
            submitted = st.form_submit_button("Đăng nhập", type="primary", use_container_width=True)
        if submitted:
            token = accounts.login(user, password)
            if token:
                st.session_state.clear()
                st.session_state["_fw_auth"] = token
                st.rerun()
            st.error("Đăng nhập không thành công. Sau 5 lần sai, hãy chờ 60 giây.")
    st.stop()


def admin_panel(manager, accounts, local):
    session = st.session_state.get("_fw_auth")
    if accounts.role(session, local) != "admin":
        st.stop()
    users = {name: (role, enabled) for name, role, enabled in accounts.users()}
    actor = session[0] if session else "local"
    section = st.radio("Quản trị", ["Tài khoản", "Sao lưu", "Nhật ký"], horizontal=True, key="admin_section")
    if section == "Tài khoản":
        if not users:
            st.warning("Đang dùng quyền quản trị cục bộ. Tạo quản trị viên đầu tiên để bật đăng nhập cho mọi phiên web.")
        else:
            st.dataframe(pd.DataFrame([{"Tài khoản": name, "Vai trò": ROLES.get(role, "Chờ phân quyền"),
                                        "Trạng thái": "Đang bật" if enabled and role in ROLES else "Đã khóa"}
                                       for name, (role, enabled) in users.items()]),
                         hide_index=True, use_container_width=True)
        selected = st.selectbox("Thao tác", ["Tạo tài khoản"] + list(users), key="admin_account")
        editing = selected in users
        previous, enabled = users.get(selected, ("manager" if users else "admin", True))
        if previous not in ROLES:
            st.warning("Vai trò cũ đã ngừng sử dụng. Chọn quyền mới và bật đăng nhập để kích hoạt lại tài khoản.")
            previous, enabled = "manager", False
        roles = list(ROLES) if users else ["admin"]
        with st.form(f"user_form_{selected}", clear_on_submit=True):
            name = selected if editing else st.text_input("Tên đăng nhập", key="create_username")
            role = st.selectbox("Vai trò", roles, index=roles.index(previous), format_func=ROLES.get)
            active = st.checkbox("Cho phép đăng nhập", value=bool(enabled), disabled=not users)
            password = st.text_input("Mật khẩu mới", type="password", max_chars=256,
                                     help="Tối thiểu 12 ký tự. Khi sửa, để trống nếu muốn giữ mật khẩu.",
                                     key="account_password")
            confirm = st.text_input("Nhập lại mật khẩu", type="password", max_chars=256, key="account_confirm")
            save = st.form_submit_button("Lưu tài khoản", type="primary")
        if save:
            try:
                if confirm != password:
                    raise ValueError("Hai mật khẩu chưa khớp.")
                accounts.save(session, local, name, password, role, active, editing=editing)
            except (ValueError, PermissionError) as error:
                st.error(str(error))
            else:
                st.rerun()
        st.caption("Quản lý được xem camera, xử lý sự cố, tắt còi và xuất báo cáo. Admin có thêm quyền điều khiển camera, cấu hình, quản trị tài khoản và sao lưu.")
    elif section == "Sao lưu":
        folder = Path(os.getenv("FIREWATCH_BACKUP_DIR") or Path(manager.event_db.db_path).parent / "backups")
        st.subheader("Bản sao trên máy chủ")
        st.caption(f"Thư mục lưu · {folder.resolve()}")
        st.info("ZIP chứa dữ liệu SQLite, bao gồm tài khoản và cấu hình, không được mã hóa. Hãy giới hạn quyền đọc thư mục sao lưu.")
        evidence = st.checkbox("Kèm ảnh và video của các sự cố", value=True)
        if st.button("Tạo bản sao lưu", type="primary", key="station_backup"):
            try:
                with st.spinner("Đang sao lưu và kiểm tra dữ liệu…"):
                    path, info = snapshot(manager.event_db.db_path, manager.alert_manager.alerts_dir, folder, evidence)
                    accounts.audit(actor, "Sao lưu", path.name)
                st.success(f"{path.name} · {info['events']} bản ghi · {info['files']} tệp minh chứng")
                if info["missing"]:
                    st.warning(f"Thiếu {len(info['missing'])} tệp. Xem manifest.json trong ZIP.")
            except (OSError, sqlite3.Error, ValueError, BadZipFile) as error:
                st.error(f"Không hoàn tất sao lưu ({type(error).__name__}). Kiểm tra dung lượng và quyền truy cập.")
        for path in sorted(folder.glob("FireWatch_*.zip"), reverse=True)[:10]:
            st.write(f"{path.name} · {path.stat().st_size / 1048576:.1f} MB")
        st.caption("Khôi phục vào thư mục mới bằng công cụ tools/restore_firewatch.py.")
    else:
        st.caption("100 thao tác gần nhất trên web. Thời gian theo UTC.")
        st.dataframe(pd.DataFrame(accounts.history(), columns=["Thời gian", "Người dùng", "Thao tác", "Đối tượng"]),
                     hide_index=True, use_container_width=True)


def exports(events, filters, accounts, actor, folder="alerts"):
    signature = hashlib.sha256(repr((events, filters)).encode()).hexdigest()
    st.caption(f"Xuất {len(events)} bản ghi phù hợp trong tối đa 500 bản ghi gần nhất theo bộ lọc trước khi lọc Telegram. Trang hiển thị tối đa 100 bản ghi.")
    csv_col, excel_col, pdf_col = st.columns(3)
    frame = pd.DataFrame(events)
    for col in frame.select_dtypes(include="object"):
        frame[col] = frame[col].map(lambda v: "'" + v if isinstance(v, str) and v.lstrip().startswith(("=", "+", "-", "@")) else v)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    csv_col.download_button("Xuất CSV", data=frame.to_csv(index=False).encode("utf-8-sig"),
                            file_name=f"FireWatch_{stamp}.csv", mime="text/csv", key="history_export_csv")
    for area, label, ext, mime, create in (
        (excel_col, "Excel", "xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", excel_report),
        (pdf_col, "PDF", "pdf", "application/pdf", pdf_report),
    ):
        key = "_report_" + ext
        if area.button(f"Tạo {label}", key="generate_" + ext):
            try:
                data = create(events, filters, folder) if ext == "pdf" else create(events, filters)
                accounts.audit(actor, f"Tạo {label}", f"{len(events)} bản ghi")
                st.session_state[key] = signature, data, stamp
            except (ValueError, OSError) as error:
                area.error(str(error))
        result = st.session_state.get(key)
        if result and result[0] == signature:
            area.download_button(f"Tải {label}", data=result[1], file_name=f"FireWatch_{result[2]}.{ext}",
                                 mime=mime, key="download_" + ext)

