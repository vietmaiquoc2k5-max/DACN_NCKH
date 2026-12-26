"""FIREWATCH – INTELLIGENT MONITORING STATION (V2).

Hệ thống Giám sát, Phát hiện & Cảnh báo Cháy/Khói Thời Gian Thực bằng Computer Vision.
Thiết kế theo chuẩn Industrial Command Center (Dark Professional Graphite/Slate):
- Mặc định khởi động thủ công. Chỉ các nguồn thật được bật và liệt kê trong FIREWATCH_START_CAMERAS
  mới tự kết nối khi tạo trạm. Tải lại trình duyệt không thay đổi các luồng đang chạy.
- Khi nhấn [ ■ DỪNG GIÁM SÁT ], hệ thống dừng toàn bộ inference, giải phóng VideoCapture/RTSP và đưa về STOPPED.
- Khi thay đổi số lượng/danh sách camera lúc đang chạy, hệ thống thông báo có thay đổi cấu hình và cung cấp nút
  [ ✓ ÁP DỤNG CẤU HÌNH MỚI ] để chỉ bật/tắt những camera thay đổi mà không reset camera đang chạy.
- Mọi HTML đều đi qua `render_html()` và `esc()` để tuyệt đối không bao giờ xảy ra lỗi hiển thị HTML thô.
"""
import base64
import html
import os
import random
import re
import secrets
import sqlite3
import sys
import time
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
from urllib.parse import quote_plus, urlsplit
from zoneinfo import ZoneInfo

import cv2
import numpy as np
import pandas as pd
import requests
import streamlit as st

PROJECT_ROOT = Path(os.path.abspath(__file__)).parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import (
    SOURCE_TYPES,
    get_available_model_choices,
    get_available_random_test_videos,
    get_available_test_videos,
    mask_rtsp_credentials,
    normalize_droidcam_source,
)
from src.camera_manager import (
    FAST_PREVIEW_SOURCES, FOCUSED_PREVIEW_FPS, MultiCameraManager,
    active_preview_ids, focused_camera_id,
)
from src.ui_state import zone_status
from src.evacuation import EXIT_GUIDE, EMERGENCY, TRAPPED, alert_mode, validate_plan, detection_text, route_text
from src.incident_monitor import group_events
from src.web_access import Accounts, PAGES, ROLES, local_peer
from src.station_admin import admin_panel, exports, login
from src.operations import expired_clips, inspect_station, resources, retention_days, startup_cameras
from src.ui_state import (
    PREVIEW_LAYOUTS,
    camera_lifecycle_info,
    event_ai_confirmation_label as _ai_confirmation_label,
    event_operator_handling_label as _operator_handling_label,
    format_display_timestamp,
    normalize_preview_layout_count,
    visible_preview_ids,
    preview_send_fps,
)

from src.video_upload import persist_test_video_upload as _persist_test_video_upload
from src.camera_devices import discover_devices, resolve_device

SOURCE_TYPE_LABELS = {
    "VIDEO_TEST": "Video kiểm thử",
    "WEBCAM": "Webcam máy tính · nhập chỉ số thủ công",
    "DROIDCAM": "DroidCam qua Wi-Fi",
    "IP_CAMERA": "Camera RTSP",
    "UNASSIGNED": "Chưa gán nguồn",
}

# ==============================================================================
# 1. CẤU HÌNH TRANG STREAMLIT
# ==============================================================================
st.set_page_config(
    page_title="FIREWATCH – INTELLIGENT MONITORING STATION",
    page_icon="🔥",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ==============================================================================
# 2. HÀM CHUẨN HÓA HTML AN TOÀN (CHỐNG LỖI HIỂN THỊ HTML THÔ 100%)
# ==============================================================================
def esc(value: Any) -> str:
    """Escape mọi dữ liệu văn bản động trước khi đưa vào HTML template."""
    return html.escape(str(value if value is not None else ""), quote=True)


def render_html(raw_html: str) -> None:
    """Loại bỏ khoảng trắng đầu dòng và dòng trống để CommonMark không biến thẻ HTML thành code-block."""
    cleaned = "\n".join(line.strip() for line in raw_html.splitlines() if line.strip())
    st.markdown(cleaned, unsafe_allow_html=True)


def _save_test_video_upload_to_path(upload_key: str, path_key: str) -> None:
    """Save a validated video without connecting or replacing a camera source."""
    check_access("admin")
    uploaded_file = st.session_state.get(upload_key)
    if uploaded_file is None:
        return

    error_key = f"{path_key}__upload_error"
    try:
        st.session_state[path_key] = _persist_test_video_upload(
            uploaded_file,
            project_root=PROJECT_ROOT,
        )
        st.session_state.pop(error_key, None)
    except (ValueError, OSError) as exc:
        st.session_state[error_key] = str(exc)


# ==============================================================================
# 3. KHỞI TẠO SINGLETON CAMERA MANAGER & CƠ CHẾ MANUAL START (STOPPED MẶC ĐỊNH)
# ==============================================================================
def force_stop_audio_alarm() -> None:
    """Ngắt cưỡng bức mọi luồng âm thanh còi báo động (cả pygame.mixer và winsound)."""
    try:
        import pygame

        if pygame and pygame.mixer and pygame.mixer.get_init():
            pygame.mixer.music.stop()
            try:
                pygame.mixer.music.unload()
            except Exception:
                pass
    except Exception:
        pass
    try:
        if sys.platform == "win32":
            import winsound

            winsound.PlaySound(None, winsound.SND_PURGE)
    except Exception:
        pass


@st.cache_resource
def get_firewatch_station() -> MultiCameraManager:
    """Khởi tạo bộ điều phối trung tâm (Shared YOLO Detector + SQLite EventDatabase).
    Mặc định dừng. Cho phép cấu hình danh sách nguồn thật tự kết nối tại thời điểm tạo trạm.
    """
    db_path = os.getenv("FIREWATCH_DB_PATH", "alerts.db")
    model_path = os.getenv("FIREWATCH_MODEL_PATH", "best.pt")
    mgr = MultiCameraManager(db_path=db_path, model_path=model_path, auto_assign_videos=False)
    if any(worker.running for worker in mgr.workers.values()):
        mgr.stop_monitoring()
    mgr.web_accounts = Accounts(db_path)
    import atexit

    atexit.register(mgr.close)
    mgr._fw_version = "3.0"
    mgr._fw_api_instance_id = secrets.token_urlsafe(32)
    try:
        from src.dashboard_api import dashboard_endpoint
        from src.week7_api import app as _api_app, start_embedded_api

        thread = getattr(_api_app.state, "embedded_thread", None)
        active = _api_app.state.embedded_server if thread and thread.is_alive() else None
        host, port, mgr._fw_api_url = dashboard_endpoint(active)
        start_embedded_api(mgr, host=host, port=port)
        if port != 8000:
            mgr.add_log(f"FireWatch API port {port}")
        mgr._fw_api_thread = _api_app.state.embedded_thread
        mgr._fw_api_ready = True
    except Exception as exc:
        mgr._fw_api_ready = False
        if isinstance(exc, OSError):
            mgr._fw_api_error = "Không mở được cổng API. Kiểm tra FIREWATCH_API_PORT và các phiên đang chạy."
        elif isinstance(exc, ValueError):
            mgr._fw_api_error = "Kiểm tra FIREWATCH_API_PORT trong .env (1–65535)."
        else:
            mgr._fw_api_error = f"API chưa khởi động ({type(exc).__name__}). Chạy lại cai_dat_moi_truong.bat."
        mgr.add_log(mgr._fw_api_error)
    from src.station_resume import resume_telegram
    resume_telegram(mgr.telegram_alerts)
    selected = startup_cameras(mgr)
    if selected:
        mgr.start_monitoring(selected)
    return mgr


@st.cache_resource(ttl=1.0, max_entries=8, show_spinner=False)
def get_cached_event_summary(
    _manager: MultiCameraManager, db_path: str
) -> Dict[str, Any]:
    """Reuse the recent event summary across quick Streamlit reruns."""
    return _manager.event_db.get_summary_statistics()


@st.cache_data(ttl=0.9, max_entries=8, show_spinner=False)
def _overview_snapshot(_db, db_path):
    return _db.overview_snapshot()


def _telegram_api_request(path: str, payload: Optional[Dict[str, Any]] = None,
                          method: str = "POST") -> Dict[str, Any]:
    """Call the local authenticated management API with a fixed timeout."""
    api_token = os.getenv("FIREWATCH_API_TOKEN", "")
    if not api_token:
        raise RuntimeError("FIREWATCH_API_TOKEN is not configured for dashboard administration")
    station = get_firewatch_station()
    if not station._fw_api_ready or not station._fw_api_thread.is_alive():
        raise RuntimeError("API quản trị chưa sẵn sàng.")
    base = station._fw_api_url
    timeout = 10
    if path in ("/api/telegram/connect", "/api/telegram/test"):
        # Telegram verifies bot identity before sending the test message.
        timeout = 2 * station.telegram_alerts.timeout + 5
    response = requests.request(method.upper(), base + path, json=payload or {},
                                headers={"Authorization": f"Bearer {api_token}",
                                         "X-FireWatch-Instance-ID": station._fw_api_instance_id},
                                timeout=timeout)
    if not response.ok:
        detail = response.json().get("detail", {}) if response.headers.get("content-type", "").startswith("application/json") else {}
        if isinstance(detail, dict):
            raise RuntimeError(f"{detail.get('code', 'API_ERROR')}: {detail.get('message', response.reason)}")
        raise RuntimeError(f"API_ERROR: {response.reason}")
    return response.json()


def _telegram_check_and_enable() -> Dict[str, Any]:
    """Test the configured service credentials, then enable event delivery."""
    test_result = _telegram_api_request("/api/telegram/test")
    enable_result = _telegram_api_request("/api/telegram/enable")
    return {"test": test_result, "enable": enable_result}


def _telegram_summary(manager: MultiCameraManager) -> Dict[str, Any]:
    dispatcher = manager.telegram_alerts
    try:
        with dispatcher._connect() as conn:
            pending, failed, last_ack = conn.execute("""SELECT
                SUM(CASE WHEN status IN ('QUEUED','SENDING','RETRY_PENDING') THEN 1 ELSE 0 END),
                SUM(CASE WHEN status IN ('FAILED','AMBIGUOUS') THEN 1 ELSE 0 END),
                MAX(telegram_acknowledged_at)
                FROM alert_deliveries WHERE channel='telegram'""").fetchone()
            test = conn.execute(
                "SELECT status,acknowledged_at,used_service_credentials,error_category "
                "FROM telegram_test_deliveries ORDER BY test_id DESC LIMIT 1"
            ).fetchone()
    except Exception as exc:
        return {
            "state": "BACKEND UNAVAILABLE", "pending": 0, "failed": 0,
            "diagnostic": f"Không đọc được dữ liệu Telegram ({type(exc).__name__}). Kiểm tra FIREWATCH_DB_PATH và quyền truy cập SQLite.",
            "last_ack": None, "configured": False, "missing": [],
            "api_ready": False, "service_credentials_tested": False,
            "worker_running": False, "last_test": None,
        }
    missing = []
    if not dispatcher.token:
        missing.append("TELEGRAM_BOT_TOKEN")
    if not dispatcher.chat_id:
        missing.append("TELEGRAM_CHAT_ID")
    configured = not missing
    api_thread = getattr(manager, "_fw_api_thread", None)
    api_ready = bool(getattr(manager, "_fw_api_ready", True) and
                     (api_thread is None or api_thread.is_alive()))
    worker_running = bool(dispatcher.thread and dispatcher.thread.is_alive())
    if not api_ready:
        state = "BACKEND UNAVAILABLE"
    elif missing:
        state = "NOT CONFIGURED"
    elif not dispatcher.enabled:
        state = "DISABLED"
    elif dispatcher.enabled and not dispatcher.service_credentials_tested:
        state = "WAITING TEST"
    elif dispatcher.enabled and not worker_running:
        state = "ERROR"
    else:
        state = "ENABLED"
    return {"state": state, "pending": int(pending or 0), "failed": int(failed or 0),
            "diagnostic": None if api_ready else getattr(manager, "_fw_api_error", "API đã dừng. Khởi động lại FireWatch."),
            "last_ack": last_ack, "configured": configured, "missing": missing,
            "api_ready": api_ready, "service_credentials_tested": bool(dispatcher.service_credentials_tested),
            "worker_running": worker_running, "last_test": test}


TELEGRAM_STATE_LABELS_VI = {
    "NOT CONFIGURED": "CHƯA CẤU HÌNH",
    "DISABLED": "ĐANG TẮT",
    "ERROR": "CÓ LỖI",
    "READY": "SẴN SÀNG",
    "DEGRADED": "CHƯA KIỂM TRA",
    "ENABLED": "ĐANG BẬT",
    "BACKEND UNAVAILABLE": "API KHÔNG KẾT NỐI",
    "WAITING TEST": "CHỜ KIỂM TRA",
}
TELEGRAM_DELIVERY_LABELS_VI = {
    "QUEUED": "Đang chờ", "SENDING": "Đang gửi", "RETRY_PENDING": "Chờ gửi lại",
    "DELIVERED": "Đã gửi", "FAILED": "Thất bại", "AMBIGUOUS": "Chưa rõ kết quả",
}


def _telegram_delivery_label_vi(value: Any) -> str:
    """Translate a delivery state while preserving its technical error code."""
    text = str(value or "")
    for status, label in TELEGRAM_DELIVERY_LABELS_VI.items():
        if text == status:
            return label
        if text.startswith(status + " ") or text.startswith(status + " ("):
            return f"{label}{text[len(status):]}"
    return text


cam_system = get_firewatch_station()

# Tự động nâng cấp Singleton nếu Streamlit Server đang giữ instance cũ trong bộ nhớ cache
if (getattr(cam_system, "_fw_version", None) != "3.0"
        or not hasattr(cam_system, "assign_test_video_to_camera") or not hasattr(cam_system, "two_level")):
    try:
        cam_system.alert_manager.mute_alarm = True
        cam_system.alert_manager.alarm_playing = False
        cam_system.alert_manager.stop_alarm()
    except Exception:
        pass
    force_stop_audio_alarm()
    try:
        cam_system.close()
    except Exception:
        pass
    st.cache_resource.clear()
    import importlib
    import alert_manager as _am_mod
    import src.config as _cfg_mod
    import src.database as _db_mod
    import src.camera_manager as _cm_mod

    importlib.reload(_am_mod)
    importlib.reload(_cfg_mod)
    importlib.reload(_db_mod)
    importlib.reload(_cm_mod)
    MultiCameraManager = _cm_mod.MultiCameraManager
    cam_system = get_firewatch_station()
    cam_system._fw_version = "3.0"

accounts = cam_system.web_accounts
local_session = local_peer(st.get_option("server.address"))
web_role = login(accounts, local_session)
web_token = st.session_state.get("_fw_auth")
actor = web_token[0] if web_token else "local"
is_admin = web_role == "admin"


def check_access(*roles):
    if accounts.role(st.session_state.get("_fw_auth"), local_session) != web_role:
        st.session_state.clear()
        st.rerun()
    if roles and web_role not in roles:
        st.error("Tài khoản không có quyền thực hiện thao tác này.")
        st.stop()


# A browser session must not change shared worker state at page startup. The
# manager is shared by Streamlit sessions and the embedded FastAPI service.
default_ids = list(getattr(cam_system, "default_camera_ids", ["CAM-01", "CAM-02", "CAM-03", "CAM-04"]))
if "fw_initialized" not in st.session_state:
    st.session_state.fw_initialized = True

# Đảm bảo mọi khóa session_state luôn tồn tại kể cả khi hot-reload trên tab trình duyệt cũ
st.session_state.setdefault("is_monitoring", False)
st.session_state.setdefault("monitoring_started_ts", 0.0)
st.session_state.setdefault("nav_page", "Tổng quan")
st.session_state.setdefault("cam_count_preset", len(default_ids) if len(default_ids) in (1, 2, 4, 6, 9) else 4)
st.session_state.setdefault("selected_cams", list(default_ids))
st.session_state.setdefault("pending_cams", list(default_ids))
st.session_state.setdefault("preview_layout_count", 4)
st.session_state["preview_layout_count"] = normalize_preview_layout_count(
    st.session_state.get("preview_layout_count")
)
st.session_state.setdefault("preview_cams", list(default_ids[:9]))
st.session_state.setdefault("edit_camera_id", None)
st.session_state.setdefault("view_mode", "Lưới")
st.session_state.setdefault("focus_cam_id", default_ids[0] if default_ids else "CAM-01")
st.session_state.setdefault("inspect_cam_id", None)
st.session_state.setdefault("modal_event_id", None)
st.session_state.setdefault("alert_tab", "Chờ xử lý")
st.session_state.setdefault("alert_page", 1)
st.session_state.setdefault("perf_preset", getattr(cam_system, "performance_preset", "Balanced"))
st.session_state.setdefault("hero_ack_state", None)
st.session_state.setdefault("last_unack_top_id", None)
_legacy_nav = {
    "Trung tâm cảnh báo": "Cảnh báo & lịch sử",
    "Lịch sử sự kiện": "Cảnh báo & lịch sử",
    "Quản lý camera và ROI": "Quản lý camera",
    "Cấu hình hệ thống": "Cài đặt hệ thống",
    "Web Push": "Cài đặt hệ thống",
    "Telegram": "Kết nối Telegram",
}
st.session_state.nav_page = _legacy_nav.get(st.session_state.nav_page, st.session_state.nav_page)
if st.session_state.pop("_sync_camera_selector", False):
    st.session_state["ms_camera_selection_box"] = list(st.session_state.selected_cams)


def silence_one(incident_id):
    check_access("admin", "manager")
    if cam_system.alert_manager.silence_incident(incident_id):
        accounts.audit(actor, "Tắt còi", incident_id)
        st.toast("Đã tắt còi của sự cố này. Trạng thái xử lý được giữ nguyên.")
    st.rerun()


def render_incident_actions(event, prefix, note=""):
    if event.get("is_demo"):
        return
    event_id = event["id"]
    incident = event.get("incident_id") or event_id
    if cam_system.two_level.store.get(incident):
        st.caption("Xử lý hồ sơ hai cấp tại bảng cảnh báo đầu trang.")
        return
    status = event.get("status")
    sounding = incident in cam_system.alert_manager.active_sirens()
    if event.get("received_at"):
        st.caption(f"Tiếp nhận · {event.get('received_by') or 'Trực ban'} · "
                   f"{format_display_timestamp(event['received_at'])}")
    if status not in ("UNREAD", "RECEIVED") and not sounding:
        return
    action = None
    if status == "UNREAD" and st.button("Đã tiếp nhận", key=f"{prefix}_receive_{event_id}",
                                        type="primary", use_container_width=True,
                                        help="Dừng chuyển tiếp, giữ nguyên còi và tiếp tục xử lý."):
        action = ("RECEIVED", "Đã tiếp nhận")
    if st.button("Tắt còi", key=f"{prefix}_silence_{event_id}", disabled=not sounding,
                 use_container_width=True, help="Chỉ tắt âm thanh của hồ sơ này."):
        silence_one(incident)
    if status in ("UNREAD", "RECEIVED"):
        if st.button("Xác nhận cháy", key=f"{prefix}_ack_{event_id}", use_container_width=True,
                     help="Ghi nhận cháy thật. Còi vẫn phát cho đến khi được tắt riêng."):
            action = ("ACKNOWLEDGED", "Xác nhận cháy")
        if st.button("Báo giả", key=f"{prefix}_dismiss_{event_id}", use_container_width=True,
                     help="Đóng hồ sơ báo giả và tắt còi của hồ sơ này."):
            action = ("DISMISSED", "Báo giả")
    if action:
        check_access("admin", "manager")
        state, title = action
        if not cam_system.alert_manager.update_alert_action(
                event_id, action_taken=title, operator_note=note, status=state, actor=actor, keep_audio=True):
            st.warning("Trạng thái đã thay đổi hoặc không thể ghi dữ liệu. Hãy mở lại hồ sơ.")
            return
        accounts.audit(actor, title, incident)
        get_cached_event_summary.clear()
        _overview_snapshot.clear()
        if prefix == "dlg" and state != "RECEIVED":
            st.session_state.modal_event_id = None
        st.toast(f"{title} · Hồ sơ #{incident}")
        st.rerun()


# ==============================================================================
# 4. HỆ THỐNG CSS INDUSTRIAL COMMAND CENTER (DARK PROFESSIONAL)
# ==============================================================================
render_html(
    """
<style>
    :root {
        --bg-charcoal: #0B0E14;
        --bg-graphite: #11151E;
        --bg-slate: #171C28;
        --bg-slate-2: #1E2534;
        --border-subtle: #262F40;
        --text-primary: #F8FAFC;
        --text-secondary: #CBD5E1;
        --text-muted: #94A3B8;
        --color-fire: #EF4444;
        --color-suspect: #F97316;
        --color-warning: #EAB308;
        --color-safe: #10B981;
        --color-stopped: #64748B;
    }

    .stApp {
        background-color: var(--bg-charcoal) !important;
        color: var(--text-primary) !important;
        font-family: "Inter", "Segoe UI", Roboto, sans-serif;
        font-size: 16px;
        line-height: 1.5;
    }

    header[data-testid="stHeader"] {
        background: transparent !important;
    }
    .block-container {
        padding-top: 4rem !important;
        padding-bottom: 1.5rem !important;
        padding-left: 1.25rem !important;
        padding-right: 1.25rem !important;
        max-width: 100% !important;
    }

    /* Sidebar thu gọn, không có khoảng trống thừa */
    section[data-testid="stSidebar"] {
        background-color: var(--bg-graphite) !important;
        border-right: 1px solid var(--border-subtle) !important;
        width: 236px !important;
        min-width: 236px !important;
    }
    section[data-testid="stSidebar"] > div:first-child {
        padding-top: 0.6rem !important;
        padding-left: 0.8rem !important;
        padding-right: 0.8rem !important;
    }

    /* Header Bar */
    .fw-header-bar {
        background: linear-gradient(90deg, #11151E 0%, #161C28 100%);
        border: 1px solid var(--border-subtle);
        border-radius: 7px;
        padding: 12px 18px;
        margin-bottom: 14px;
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        align-items: center;
        gap: 12px;
    }
    .fw-header-status {
        display: flex;
        align-items: center;
        gap: 12px;
    }
    .fw-status-led {
        width: 13px;
        height: 13px;
        border-radius: 50%;
        display: inline-block;
        box-shadow: 0 0 10px currentColor;
        flex-shrink: 0;
    }
    .fw-kpi-strip {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 10px;
    }
    .fw-kpi-box {
        background-color: var(--bg-slate);
        border: 1px solid var(--border-subtle);
        border-radius: 6px;
        padding: 8px 14px;
        display: flex;
        align-items: center;
        gap: 9px;
    }
    .fw-kpi-box.kpi-alert {
        border-color: rgba(239, 68, 68, 0.55);
        background-color: rgba(239, 68, 68, 0.10);
    }
    .fw-kpi-num {
        font-family: "JetBrains Mono", "Consolas", monospace;
        font-size: 17px;
        font-weight: 800;
        color: var(--text-primary);
        line-height: 1.15;
    }
    .fw-kpi-sub {
        font-size: 13px;
        color: var(--text-secondary);
        line-height: 1.15;
    }

    /* Hệ thống nút bấm chuẩn Firewatch Industrial Orange & Dark Slate */
    div.stButton > button[kind="primary"] {
        background: linear-gradient(180deg, #F97316 0%, #EA580C 100%) !important;
        border: 1px solid #FB923C !important;
        color: #FFFFFF !important;
        font-weight: 800 !important;
        border-radius: 6px !important;
        box-shadow: 0 2px 8px rgba(249, 115, 22, 0.30) !important;
        padding: 0.45rem 0.8rem !important;
        min-height: 42px !important;
        font-size: 15px !important;
    }
    div.stButton > button[kind="primary"]:hover {
        background: linear-gradient(180deg, #FB923C 0%, #F97316 100%) !important;
        border-color: #FDBA74 !important;
    }
    div.stButton > button[kind="secondary"] {
        background-color: #181F2E !important;
        border: 1px solid #2A3449 !important;
        color: #CBD5E1 !important;
        font-weight: 600 !important;
        border-radius: 6px !important;
        padding: 0.45rem 0.8rem !important;
        min-height: 42px !important;
        font-size: 15px !important;
    }
    div.stButton > button[kind="secondary"]:hover {
        border-color: #F97316 !important;
        color: #FFFFFF !important;
        background-color: #1F293D !important;
    }

    /* Sidebar Navigation chuẩn ảnh mẫu (ẩn chấm tròn radio, highlight cam) */
    section[data-testid="stSidebar"] div[role="radiogroup"] {
        gap: 4px !important;
    }
    /* Base Web (1.50) and React Aria (1.67) wrap the radio indicator differently. */
    section[data-testid="stSidebar"] div[role="radiogroup"] label > div:first-child,
    section[data-testid="stSidebar"] label[data-testid="stRadioOption"] > span + div > div:first-child {
        display: none !important;
    }
    section[data-testid="stSidebar"] div[role="radiogroup"] label {
        background: transparent !important;
        border-left: 3px solid transparent !important;
        border-radius: 6px !important;
        padding: 8px 12px !important;
        margin: 0 !important;
        width: 100% !important;
        transition: all 0.15s ease !important;
    }
    section[data-testid="stSidebar"] div[role="radiogroup"] label:hover {
        background: rgba(255, 255, 255, 0.04) !important;
    }
    section[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) {
        background: linear-gradient(90deg, rgba(234, 88, 12, 0.72) 0%, rgba(234, 88, 12, 0.08) 100%) !important;
        border-left: 3px solid #F97316 !important;
    }
    section[data-testid="stSidebar"] div[role="radiogroup"] label p {
        font-size: 13.5px !important;
        font-weight: 600 !important;
        color: #CBD5E1 !important;
    }
    section[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) p {
        color: #FFFFFF !important;
        font-weight: 800 !important;
    }

    /* Khung Camera chuẩn ảnh thiết kế FIREWATCH V2 */
    .fw-cam-frame {
        background-color: #121722;
        border: 1px solid #2A3448;
        border-radius: 8px;
        overflow: hidden;
        margin-bottom: 6px;
        box-shadow: 0 4px 14px rgba(0, 0, 0, 0.35);
    }
    .fw-cam-frame.state-fire {
        border: 2px solid var(--color-fire);
        box-shadow: 0 0 16px rgba(239, 68, 68, 0.32);
    }
    .fw-cam-frame.state-suspect {
        border: 1.5px solid var(--color-suspect);
    }
    .fw-cam-frame.state-running {
        border: 1px solid rgba(16, 185, 129, 0.50);
    }
    .fw-cam-frame.state-stopped {
        border: 1px solid #2A3448;
    }
    .fw-cam-frame.state-error {
        border: 1.5px solid var(--color-warning);
    }

    .fw-cam-top {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 10px 14px;
        background: linear-gradient(90deg, #101520 0%, #151C2A 100%);
        border-bottom: 1px solid #232C3E;
        font-size: 15px;
        font-weight: 700;
    }
    .fw-cam-label {
        display: flex;
        align-items: center;
        gap: 7px;
        color: #F8FAFC;
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
    }
    .fw-cam-icon-badge {
        background: linear-gradient(135deg, #0EA5E9 0%, #2563EB 100%);
        color: #FFFFFF;
        width: 20px;
        height: 16px;
        border-radius: 4px;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        font-size: 10px;
        flex-shrink: 0;
    }

    /* Nhãn trạng thái kết nối */
    .fw-pill {
        display: inline-flex;
        align-items: center;
        gap: 5px;
        padding: 4px 11px;
        border-radius: 12px;
        font-size: 12.5px;
        font-weight: 700;
        white-space: nowrap;
    }
    .fw-pill-stopped {
        background: rgba(16, 185, 129, 0.14);
        color: #A7F3D0;
        border: 1px solid rgba(16, 185, 129, 0.35);
    }
    .fw-pill-connecting {
        background: rgba(234, 179, 8, 0.16);
        color: #FACC15;
        border: 1px solid rgba(234, 179, 8, 0.40);
    }
    .fw-pill-running {
        background: rgba(16, 185, 129, 0.18);
        color: #34D399;
        border: 1px solid rgba(16, 185, 129, 0.45);
    }
    .fw-pill-fire {
        background: rgba(239, 68, 68, 0.25);
        color: #FCA5A5;
        border: 1px solid rgba(239, 68, 68, 0.65);
    }
    .fw-pill-suspect {
        background: rgba(249, 115, 22, 0.22);
        color: #FDBA74;
        border: 1px solid rgba(249, 115, 22, 0.55);
    }
    .fw-pill-error {
        background: rgba(239, 68, 68, 0.16);
        color: #F87171;
        border: 1px solid rgba(239, 68, 68, 0.40);
    }

    /* Video trực tiếp giữ chuẩn tỷ lệ 16:9 */
    .fw-cam-video-box {
        width: 100%;
        background-color: #07090E;
        position: relative;
    }
    .fw-cam-video-el {
        width: 100%;
        aspect-ratio: 16 / 9;
        max-height: 280px;
        object-fit: cover;
        display: block;
    }

    /* Màn hình chờ kết nối thủ công (STOPPED) chuẩn ảnh thiết kế FIREWATCH V2 */
    .fw-cam-standby-screen {
        width: 100%;
        aspect-ratio: 16 / 9;
        max-height: 280px;
        background: radial-gradient(circle at 50% 38%, #222B3D 0%, #131824 72%, #0E121B 100%);
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        text-align: center;
        padding: 14px;
        position: relative;
        overflow: hidden;
    }
    .fw-standby-title {
        font-size: 16px;
        font-weight: 700;
        color: #E2E8F0;
        margin-top: 6px;
        z-index: 2;
    }
    .fw-standby-sub {
        font-size: 14px;
        color: #94A3B8;
        margin-top: 2px;
        z-index: 2;
    }
    /* 4 góc ngắm camera (Corner Brackets) */
    .fw-corner-tl, .fw-corner-tr, .fw-corner-bl, .fw-corner-br {
        position: absolute;
        width: 10px;
        height: 10px;
        border-color: rgba(148, 163, 184, 0.35);
        border-style: solid;
        pointer-events: none;
        z-index: 3;
    }
    .fw-corner-tl { top: 8px; left: 8px; border-width: 1.5px 0 0 1.5px; }
    .fw-corner-tr { top: 8px; right: 8px; border-width: 1.5px 1.5px 0 0; }
    .fw-corner-bl { bottom: 8px; left: 8px; border-width: 0 0 1.5px 1.5px; }
    .fw-corner-br { bottom: 8px; right: 8px; border-width: 0 1.5px 1.5px 0; }

    /* Màn hình lỗi kết nối nhỏ gọn */
    .fw-cam-error-screen {
        background: linear-gradient(180deg, #1A161F 0%, #11141C 100%);
        padding: 14px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 12px;
        border-bottom: 1px solid var(--border-subtle);
    }

    .fw-cam-bottom {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 5px 12px;
        background-color: var(--bg-slate);
        font-size: 12px;
        color: var(--text-secondary);
    }

    /* Panel Cảnh Báo Khẩn Cấp bên phải */
    .fw-alert-hero {
        background: linear-gradient(180deg, rgba(153, 27, 27, 0.35) 0%, #141923 100%);
        border: 1.5px solid var(--color-fire);
        border-radius: 7px;
        padding: 10px 12px;
        margin-bottom: 8px;
    }
    .fw-alert-hero.suspect {
        background: linear-gradient(180deg, rgba(154, 52, 18, 0.32) 0%, #141923 100%);
        border-color: var(--color-suspect);
    }
    .fw-alert-hero-top {
        display: flex;
        justify-content: space-between;
        align-items: center;
        font-size: 13.5px;
        font-weight: 800;
        color: #FCA5A5;
        padding-bottom: 6px;
        margin-bottom: 8px;
        border-bottom: 1px solid rgba(239, 68, 68, 0.28);
    }
    .fw-alert-img-wrap {
        width: 100%;
        background-color: #07090E;
        border: 1px solid var(--border-subtle);
        border-radius: 5px;
        overflow: hidden;
        position: relative;
        text-align: center;
        margin-bottom: 8px;
    }
    .fw-alert-img {
        width: 100%;
        height: 155px;
        object-fit: contain;
        display: block;
        margin: 0 auto;
    }
    .fw-alert-badge-overlay {
        position: absolute;
        top: 8px;
        right: 8px;
        background: rgba(239, 68, 68, 0.92);
        color: #FFFFFF;
        font-size: 11px;
        font-weight: 800;
        padding: 2px 9px;
        border-radius: 4px;
    }
    .fw-recent-row {
        background-color: var(--bg-slate);
        border: 1px solid var(--border-subtle);
        border-radius: 6px;
        padding: 7px 10px;
        margin-bottom: 6px;
        display: grid;
        grid-template-columns: 82px 1fr;
        gap: 10px;
        align-items: center;
    }
    .fw-recent-img {
        width: 82px;
        height: 54px;
        object-fit: contain;
        background-color: #07090E;
        border: 1px solid var(--border-subtle);
        border-radius: 4px;
        display: block;
    }

    /* Khu vực thống kê & lịch sử phía dưới */
    .fw-panel-card {
        background-color: var(--bg-graphite);
        border: 1px solid var(--border-subtle);
        border-radius: 7px;
        padding: 10px 14px;
        height: 100%;
    }
    .fw-panel-title {
        font-size: 15px;
        font-weight: 800;
        text-transform: uppercase;
        letter-spacing: 0.6px;
        color: var(--text-primary);
        border-bottom: 1px solid var(--border-subtle);
        padding-bottom: 6px;
        margin-bottom: 10px;
        display: flex;
        justify-content: space-between;
        align-items: center;
    }
    .fw-sidebar-card {
        background-color: var(--bg-slate);
        border: 1px solid var(--border-subtle);
        border-radius: 6px;
        padding: 8px 10px;
        margin-bottom: 8px;
    }
    .fw-header-status > div > div:last-child {
        font-size: 13px !important;
        line-height: 1.4 !important;
    }
    .fw-panel-card [style*="font-size:10.5px"] {
        font-size: 12.5px !important;
    }
    .fw-alert-hero [style*="font-size:12.5px"] {
        font-size: 14px !important;
    }
    .stApp [data-testid="stCaptionContainer"] p {
        color: #CBD5E1 !important;
        font-size: 13px !important;
        line-height: 1.5 !important;
    }
    .stApp label p {
        font-size: 15px !important;
    }
    .stApp [data-testid="stDataFrame"] {
        font-size: 14px !important;
    }

    /* FireWatch dark monitoring system */
    :root {
        --bg-charcoal: #0B1220;
        --bg-graphite: #111C2E;
        --bg-slate: #18263B;
        --bg-slate-2: #1D2D44;
        --border-subtle: #293B53;
        --text-primary: #F1F5F9;
        --text-secondary: #CBD5E1;
        --text-muted: #94A3B8;
        --color-fire: #F43F5E;
        --color-suspect: #F59E0B;
        --color-warning: #F59E0B;
        --color-safe: #22C55E;
        --color-action: #38BDF8;
    }
    .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
        background: var(--bg-charcoal) !important;
        color: var(--text-primary) !important;
        color-scheme: dark;
    }
    header[data-testid="stHeader"] { background: var(--bg-charcoal) !important; }
    .block-container { padding: 4rem 1.1rem 1.25rem !important; max-width: 100% !important; }
    section[data-testid="stSidebar"] {
        background: var(--bg-graphite) !important;
        border-right: 1px solid var(--border-subtle) !important;
    }
    section[data-testid="stSidebar"] > div:first-child { background: var(--bg-graphite) !important; }
    section[data-testid="stSidebar"] div[role="radiogroup"] { gap: 4px !important; }
    section[data-testid="stSidebar"] div[role="radiogroup"] label {
        background: transparent !important;
        border: 1px solid transparent !important;
        border-radius: 8px !important;
        padding: 8px 10px !important;
    }
    section[data-testid="stSidebar"] div[role="radiogroup"] label:hover { background: #18263B !important; }
    section[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) {
        background: #1D3149 !important;
        border-color: #2B4966 !important;
    }
    section[data-testid="stSidebar"] div[role="radiogroup"] label p { color: #CBD5E1 !important; }
    section[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) p {
        color: #F1F5F9 !important;
        font-weight: 750 !important;
    }
    .fw-header-bar {
        background: #111C2E !important;
        border: 1px solid #293B53 !important;
        border-radius: 10px !important;
        padding: 10px 14px !important;
        box-shadow: none !important;
    }
    .fw-header-status {
        background: #18263B !important;
        border-color: #293B53 !important;
        border-radius: 8px !important;
    }
    .fw-header-status > div > div:first-child { color: #F1F5F9 !important; }
    .fw-header-status > div > div:last-child { color: #94A3B8 !important; }
    .fw-kpi-strip { gap: 8px !important; }
    .fw-kpi-box, .fw-sidebar-card, .fw-panel-card, .fw-recent-row {
        background: #18263B !important;
        border: 1px solid #293B53 !important;
        border-radius: 9px !important;
        box-shadow: none !important;
        color: #F1F5F9 !important;
    }
    .fw-kpi-box.kpi-alert { background: #2B1724 !important; border-color: #9F304A !important; }
    .fw-sidebar-summary { padding: 12px !important; margin-top: 18px; }
    .fw-sidebar-summary-title { color: #94A3B8; font-size: 12px; font-weight: 700; margin-bottom: 8px; }
    .fw-sidebar-state { color: #F1F5F9; display: flex; align-items: center; gap: 8px; font-size: 13px; font-weight: 700; }
    .fw-sidebar-state span { width: 9px; height: 9px; border-radius: 50%; display: inline-block; }
    .fw-sidebar-meta { color: #94A3B8; font-size: 12px; margin-top: 7px; }
    .fw-kpi-box { padding: 7px 11px !important; }
    .fw-kpi-num { color: #F1F5F9; }
    .fw-kpi-sub, .fw-panel-card small { color: #94A3B8 !important; }
    .fw-panel-title { color: #F1F5F9 !important; border-color: #293B53 !important; }
    .fw-cam-frame {
        background: #111C2E !important;
        border: 1px solid #293B53 !important;
        border-radius: 10px !important;
        box-shadow: none !important;
    }
    .fw-cam-frame.state-running { border-color: #315A56 !important; }
    .fw-cam-frame.state-stopped { border-color: #39465A !important; }
    .fw-cam-frame.state-connecting { border-color: #8A6A25 !important; }
    .fw-cam-frame.state-fire, .fw-cam-frame.state-error { border: 1.5px solid #B9434E !important; box-shadow: none !important; }
    .fw-cam-frame.state-suspect { border: 1px solid #A66B1C !important; }
    .fw-cam-top { background: #111C2E !important; border-color: #293B53 !important; }
    .fw-cam-label { color: #F1F5F9 !important; }
    .fw-cam-icon-badge {
        background: #1D3149 !important;
        border: 1px solid #31516F !important;
        color: #7DD3FC !important;
    }
    .fw-cam-bottom { background: #111C2E !important; color: #CBD5E1 !important; }
    .fw-cam-video-box, .fw-alert-img-wrap, .fw-recent-img { background: #070D18 !important; }
    .fw-cam-video-el { max-height: 232px !important; }
    .fw-cam-standby-screen {
        background: #111C2E !important;
        color: #94A3B8 !important;
    }
    .fw-standby-title { color: #CBD5E1 !important; }
    .fw-standby-sub { color: #94A3B8 !important; }
    .fw-corner-tl, .fw-corner-tr, .fw-corner-bl, .fw-corner-br { border-color: #41536B !important; }
    .fw-pill-running {
        background: #12352F !important; color: #86EFAC !important; border-color: #24634E !important;
    }
    .fw-pill-stopped { background:#263244 !important; color:#CBD5E1 !important; border-color:#46556B !important; }
    .fw-pill-connecting {
        background: #3A2C13 !important; color: #FCD34D !important; border-color: #73551B !important;
    }
    .fw-pill-fire, .fw-pill-error {
        background: #451D2A !important; color: #FDA4AF !important; border-color: #9F304A !important;
    }
    .fw-pill-suspect {
        background: #3A2A15 !important; color: #FCD34D !important; border-color: #79561D !important;
    }
    .fw-alert-hero {
        background: #18263B !important;
        border: 1px solid #293B53 !important;
        border-radius: 10px !important;
        box-shadow: none !important;
    }
    .fw-alert-hero.critical { background: #211A2B !important; border-color: #F43F5E !important; }
    .fw-alert-hero.suspect { background: #211F1A !important; border-color: #A66B1C !important; }
    .fw-alert-hero.critical .fw-alert-hero-top { color: #FDA4AF !important; }
    .fw-alert-hero.suspect .fw-alert-hero-top { color: #FCD34D !important; border-bottom-color: #79561D !important; }
    .fw-alert-hero div[style*="color:#F1F5F9"],
    .fw-alert-hero div[style*="color:#FFFFFF"] { color: #F1F5F9 !important; }
    .fw-alert-hero div[style*="color:#CBD5E1"],
    .fw-alert-hero span[style*="color:#FECACA"] { color: #CBD5E1 !important; }
    .fw-recent-row { background: #111C2E !important; }
    .fw-panel-card div[style*="background:#161C28"] {
        background: #111C2E !important;
        border-color: #293B53 !important;
    }
    div.stButton > button[kind="primary"] {
        background: #38BDF8 !important;
        border: 1px solid #38BDF8 !important;
        color: #071522 !important;
        border-radius: 8px !important;
        box-shadow: none !important;
        font-weight: 750 !important;
    }
    div.stButton > button[kind="primary"]:hover {
        background: #7DD3FC !important; border-color: #7DD3FC !important; color: #071522 !important;
    }
    div.stButton > button[kind="secondary"] {
        background: #1D2D44 !important;
        border: 1px solid #3A4E68 !important;
        color: #E2E8F0 !important;
        border-radius: 8px !important;
    }
    div.stButton > button[kind="secondary"]:hover {
        background: #273B55 !important; border-color: #56708D !important; color: #FFFFFF !important;
    }
    .stApp [data-testid="stCaptionContainer"] p { color: #94A3B8 !important; font-size: 13px !important; }
    .stApp [data-testid="stExpander"] {
        background: #111C2E !important; border: 1px solid #293B53 !important; border-radius: 9px !important;
    }
    .stApp [data-testid="stExpander"] summary { color: #E2E8F0 !important; }
    .stApp [data-baseweb="select"] > div,
    .stApp [data-baseweb="input"] > div,
    .stApp textarea {
        background: #111C2E !important; border-color: #3A4E68 !important; color: #F1F5F9 !important;
    }
    .stApp [data-testid="stDataFrame"], .stApp [data-testid="stTable"] {
        background: #111C2E !important; color: #F1F5F9 !important;
    }
    .stApp hr { border-color: #293B53 !important; }
    @media (max-width: 900px) {
        .block-container { padding: 4rem 0.6rem 0.6rem !important; }
        .fw-header-bar { gap: 8px !important; }
        .fw-kpi-strip { width: 100%; }
        .fw-kpi-box { flex: 1 1 130px; }
        .fw-cam-video-el { max-height: 240px !important; }
        [data-testid="stHorizontalBlock"] { flex-wrap: wrap !important; }
        [data-testid="stHorizontalBlock"] > [data-testid="column"] {
            min-width: min(100%, 340px) !important;
            flex: 1 1 100% !important;
        }
    }
    :root {
        --bg-charcoal: #0B1120;
        --bg-graphite: #0F172A;
        --bg-slate: #131E2F;
        --border-subtle: #253449;
        --text-primary: #F1F5F9;
        --text-secondary: #CBD5E1;
        --text-muted: #94A3B8;
        --color-fire: #EF4444;
        --color-suspect: #F59E0B;
        --color-safe: #22C55E;
    }
    .stApp { background:#0B1120 !important; font-family:"Segoe UI", Arial, sans-serif; }
    .block-container { padding-top:4.25rem !important; padding-bottom:.75rem !important; }
    section[data-testid="stSidebar"] { background:#0F172A !important; border-right:1px solid #253449 !important; }
    .fw3-sidebar-status {
        position:static; box-sizing:border-box; width:100%; margin:4px 0 12px;
    }
    section[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) {
        background:#102D43 !important; border-left:3px solid #38BDF8 !important;
    }
    section[data-testid="stSidebar"] div[role="radiogroup"] label p { color:#CBD5E1 !important; }
    section[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) p { color:#F1F5F9 !important; }
    div.stButton > button[kind="primary"] {
        background:#087C59 !important; border:1px solid #22C55E !important; box-shadow:none !important;
    }
    div.stButton > button[kind="primary"]:hover { background:#079669 !important; }
    div.stButton > button[kind="secondary"] { background:#131E2F !important; border-color:#34445A !important; }
    div.stButton > button[kind="secondary"]:hover { border-color:#38BDF8 !important; background:#17283D !important; }
    .fw3-page-header { display:flex; justify-content:space-between; align-items:center; gap:16px; padding:2px 2px 12px; }
    .fw3-page-title { color:#F1F5F9; font-size:25px; font-weight:750; line-height:1.15; }
    .fw3-page-subtitle { color:#94A3B8; font-size:13px; margin-top:5px; }
    .fw3-state { display:inline-flex; align-items:center; gap:8px; color:#CBD5E1; font-size:13px; }
    .fw3-dot { width:9px; height:9px; border-radius:50%; display:inline-block; flex:none; }
    .fw3-stat-card { min-height:76px; background:#131E2F; border:1px solid #253449; border-radius:10px; padding:10px 13px; }
    .fw3-stat-label { color:#94A3B8; font-size:12px; font-weight:650; }
    .fw3-stat-value { color:#F1F5F9; font-size:22px; font-weight:750; margin-top:4px; line-height:1.1; }
    .fw3-stat-note { color:#94A3B8; font-size:11px; margin-top:3px; }
    .fw3-section-title { color:#F1F5F9; font-size:17px; font-weight:700; margin:0 0 7px; }
    .fw3-panel { background:#0F1A2B; border:1px solid #253449; border-radius:11px; padding:14px; }
    .fw3-empty { background:#131E2F; border:1px dashed #34445A; border-radius:10px; padding:24px 16px; color:#CBD5E1; text-align:center; }
    .fw3-alert-row { display:flex; gap:12px; align-items:flex-start; padding:10px; border:1px solid #253449; border-radius:8px; background:#131E2F; margin:7px 0; }
    .fw3-alert-thumb { width:112px; height:84px; object-fit:cover; border-radius:6px; background:#0B1120; flex:none; }
    .fw3-alert-title { color:#F1F5F9; font-size:14px; font-weight:700; }
    .fw3-alert-meta { color:#AAB8C9; font-size:12px; margin-top:4px; line-height:1.4; }
    .fw3-toolbar { display:flex; align-items:center; gap:8px; color:#CBD5E1; font-size:12px; }
    .fw3-source { color:#94A3B8; font-size:11px; }
    .stTabs [data-baseweb="tab-list"] { gap:8px; border-bottom:1px solid #253449; }
    .stTabs [data-baseweb="tab"] { color:#94A3B8; padding:9px 13px; }
    .stTabs [aria-selected="true"] { color:#38BDF8 !important; border-bottom-color:#38BDF8 !important; }
    [data-testid="stMultiSelect"] [data-baseweb="tag"] {
        background:#314155 !important; color:#E2E8F0 !important; border:1px solid #52647B !important;
    }
    [data-testid="stMultiSelect"] [data-baseweb="tag"] span,
    [data-testid="stMultiSelect"] [data-baseweb="tag"] svg { color:#E2E8F0 !important; fill:#E2E8F0 !important; }
    [data-testid="stSegmentedControl"] button[aria-pressed="true"],
    [data-testid="stSegmentedControl"] [aria-pressed="true"] {
        background:#314155 !important; color:#F1F5F9 !important; border-color:#62748B !important;
    }
    button[data-testid="stBaseButton-segmented_controlActive"] {
        background:#314155 !important; color:#F1F5F9 !important; border-color:#62748B !important;
    }
    button[data-testid="stBaseButton-segmented_control"] {
        background:#182638 !important; color:#CBD5E1 !important; border-color:#3A4D64 !important;
    }
    [data-testid="stSegmentedControl"] button { color:#CBD5E1 !important; }
    .fw-cam-top { padding:7px 10px !important; font-size:13px !important; }
    .fw-cam-status-group { display:flex; align-items:center; justify-content:flex-end; flex-wrap:wrap; gap:5px; }
    .fw-status-dot { width:7px; height:7px; border-radius:50%; display:inline-block; flex:none; }
    .fw-status-dot-running { background:#22C55E; }
    .fw-status-dot-connecting { background:#F59E0B; }
    .fw-status-dot-error { background:#EF4444; }
    .fw-status-dot-stopped { background:#94A3B8; }
    .fw-empty-camera-icon { width:23px; height:16px; border:2px solid #718096; border-radius:4px; position:relative; margin-bottom:7px; }
    .fw-empty-camera-icon::after { content:""; position:absolute; right:-7px; top:3px; width:5px; height:7px; border:2px solid #718096; border-left:0; border-radius:0 3px 3px 0; }
    .fw-source-badge { display:inline-flex; align-items:center; background:#26384C; border:1px solid #405873; color:#CBD5E1; border-radius:10px; padding:2px 7px; font-size:10px; font-weight:700; }
    @media (max-height:920px) and (min-width:901px) {
        .fw3-stat-card { min-height:64px; padding:7px 10px; }
        .fw3-stat-value { margin-top:2px; }
        .fw3-page-header { padding-bottom:7px; }
        .fw-cam-top { padding:5px 8px !important; }
        .fw-cam-standby-screen, .fw-cam-video-el { max-height:190px !important; }
    }
    @media (max-height:820px) and (min-width:901px) {
        .fw-cam-standby-screen, .fw-cam-video-el {
            height:118px !important; max-height:118px !important; aspect-ratio:auto !important;
        }
    }
    @media (max-width:900px) {
        .block-container { padding:4rem .65rem .7rem !important; }
        .fw3-page-header { align-items:flex-start; flex-direction:column; padding-bottom:12px; }
        .fw3-page-title { font-size:22px; }
        .fw3-stat-card { min-height:70px; padding:9px 10px; }
        .fw3-stat-value { font-size:20px; }
    }
</style>
"""
)

# V4 shared design system. Keep all six operational pages on the same palette,
# spacing, type scale, and control treatment while leaving Streamlit widgets
# responsible for their real interactions.
render_html(
    """
<style>
    :root {
        --fw-bg: #0B1120;
        --fw-sidebar: #0F172A;
        --fw-surface: #131E2F;
        --fw-surface-raised: #172438;
        --fw-border: #263449;
        --fw-primary: #38BDF8;
        --fw-text: #F1F5F9;
        --fw-secondary: #94A3B8;
        --fw-success: #22C55E;
        --fw-warning: #F59E0B;
        --fw-danger: #EF4444;
        --fw-radius: 10px;
    }
    html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
        background: var(--fw-bg) !important;
        color: var(--fw-text) !important;
        color-scheme: dark;
        font-family: "Segoe UI", "Noto Sans", Arial, sans-serif !important;
        font-size: 15px;
    }
    .block-container {
        max-width: 100% !important;
        padding: 2.2rem 1.5rem 1.5rem !important;
    }
    header[data-testid="stHeader"] { background: var(--fw-bg) !important; }
    section[data-testid="stSidebar"] {
        background: var(--fw-sidebar) !important;
        border-right: 1px solid var(--fw-border) !important;
        width: 228px !important;
        min-width: 228px !important;
    }
    section[data-testid="stSidebar"] > div:first-child {
        padding: 4px 12px 12px !important;
    }
    section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {
        padding: 0 4px 12px !important;
    }
    section[data-testid="stSidebar"] div[role="radiogroup"] label {
        border-radius: 8px !important;
        min-height: 40px;
        padding: 5px 10px !important;
        margin: 1px 0 !important;
        border-left: 3px solid transparent !important;
    }
    section[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) {
        background: #102D43 !important;
        border-left-color: var(--fw-primary) !important;
    }
    section[data-testid="stSidebar"] div[role="radiogroup"] label p,
    section[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) p {
        color: var(--fw-text) !important;
        font-size: 14px !important;
    }
    .fw3-page-header {
        display: flex; justify-content: space-between; align-items: center;
        gap: 16px; padding: 3px 2px 14px; margin-bottom: 2px;
        border-bottom: 1px solid rgba(38,52,73,.72);
    }
    .fw3-page-title { color:var(--fw-text); font-size:27px; font-weight:750; line-height:1.2; }
    .fw3-page-subtitle { color:var(--fw-secondary); font-size:14px; margin-top:5px; }
    .fw3-state { display:inline-flex; align-items:center; gap:8px; color:#CBD5E1; font-size:14px; }
    .fw3-dot { width:9px; height:9px; border-radius:50%; display:inline-block; flex:none; }
    .fw3-stat-card {
        min-height:92px; background:var(--fw-surface); border:1px solid var(--fw-border);
        border-radius:var(--fw-radius); padding:14px 16px;
    }
    .fw3-stat-label { color:var(--fw-secondary); font-size:13px; font-weight:600; }
    .fw3-stat-value { color:var(--fw-text); font-size:27px; font-weight:750; margin-top:6px; line-height:1.12; }
    .fw3-stat-note { color:var(--fw-secondary); font-size:12px; margin-top:5px; line-height:1.35; }
    .stApp [data-testid="stMetric"] {
        background:var(--fw-surface); border:1px solid var(--fw-border);
        border-radius:var(--fw-radius); padding:12px 14px;
    }
    .stApp [data-testid="stMetricLabel"] { color:var(--fw-secondary) !important; font-size:13px !important; }
    .stApp [data-testid="stMetricValue"] { color:var(--fw-text) !important; font-size:24px !important; }
    .fw3-section-title { color:var(--fw-text); font-size:18px; font-weight:700; margin:0 0 10px; }
    .fw3-panel, .fw-panel-card {
        background:var(--fw-surface); border:1px solid var(--fw-border);
        border-radius:var(--fw-radius); padding:16px;
    }
    .fw-panel-title {
        color:var(--fw-text); font-size:16px; font-weight:700; letter-spacing:0;
        text-transform:none; border-bottom:1px solid var(--fw-border); padding-bottom:10px;
        margin-bottom:12px;
    }
    .fw3-empty { background:var(--fw-surface); border:1px dashed #40516A; border-radius:var(--fw-radius); padding:24px 16px; color:#CBD5E1; text-align:center; }
    .fw3-alert-title { color:var(--fw-text); font-size:15px; font-weight:700; }
    .fw3-alert-meta { color:#AAB8C9; font-size:13px; margin-top:4px; line-height:1.4; }
    .fw3-source { color:var(--fw-secondary); font-size:12px; }
    .fw3-alert-thumb { width:100%; max-width:156px; height:98px; object-fit:cover; border-radius:7px; background:#0B1120; border:1px solid var(--fw-border); }
    [data-testid="stVerticalBlockBorderWrapper"] {
        border-color:var(--fw-border) !important;
        border-radius:var(--fw-radius) !important;
        background:rgba(19,30,47,.72) !important;
    }
    .stApp [data-testid="stCaptionContainer"] p { color:var(--fw-secondary) !important; font-size:13px !important; line-height:1.45; }
    .stApp label p, .stApp label { color:#CBD5E1 !important; font-size:14px !important; }
    .stApp [data-baseweb="select"] > div,
    .stApp [data-baseweb="input"] > div,
    .stApp textarea,
    .stApp [data-testid="stDateInput"] input {
        background:#101B2B !important; border-color:#34445A !important; color:var(--fw-text) !important;
        border-radius:8px !important;
    }
    .stApp [data-testid="stSidebar"] .stLinkButton a,
    .stApp div.stButton > button,
    .stApp [data-testid="stFormSubmitButton"] button,
    .stApp [data-testid="stDownloadButton"] button {
        min-height:38px; border-radius:8px !important; font-weight:650 !important;
        border-color:#34445A !important; background:#172438 !important; color:var(--fw-text) !important;
        box-shadow:none !important;
    }
    .stApp [data-testid="stSidebar"] .stLinkButton a:hover,
    .stApp div.stButton > button:hover,
    .stApp [data-testid="stFormSubmitButton"] button:hover,
    .stApp [data-testid="stDownloadButton"] button:hover {
        border-color:var(--fw-primary) !important; background:#1B3045 !important;
    }
    .stApp div.stButton > button[kind="primary"],
    .stApp [data-testid="stFormSubmitButton"] button[kind="primary"] {
        background:var(--fw-primary) !important; color:#071522 !important;
        border-color:var(--fw-primary) !important;
    }
    .stApp div.stButton > button[kind="primary"]:hover,
    .stApp [data-testid="stFormSubmitButton"] button[kind="primary"]:hover {
        background:#7DD3FC !important; border-color:#7DD3FC !important;
    }
    .stApp div[role="radiogroup"][aria-orientation="horizontal"] {
        display:flex; width:max-content; max-width:100%; gap:4px; padding:4px;
        border:1px solid var(--fw-border); border-radius:9px; background:#101B2B;
    }
    .stApp div[role="radiogroup"][aria-orientation="horizontal"] > label {
        margin:0 !important; padding:6px 12px !important; border-radius:6px !important;
        background:transparent; color:var(--fw-secondary) !important;
    }
    .stApp div[role="radiogroup"][aria-orientation="horizontal"] > label:has(input:checked) {
        background:#16324A !important; color:var(--fw-text) !important;
    }
    .stApp [data-testid="stSegmentedControl"] button[aria-pressed="true"],
    .stApp button[data-testid="stBaseButton-segmented_controlActive"] {
        background:#16324A !important; color:var(--fw-text) !important; border-color:#31516B !important;
    }
    .stApp button[data-testid="stBaseButton-segmented_control"] {
        background:#101B2B !important; color:#CBD5E1 !important; border-color:var(--fw-border) !important;
    }
    .stApp [data-testid="stExpander"] { background:var(--fw-surface) !important; border:1px solid var(--fw-border) !important; border-radius:var(--fw-radius) !important; }
    .stApp [data-testid="stExpander"] summary { color:var(--fw-text) !important; }
    .stApp [data-testid="stDataFrame"], .stApp [data-testid="stTable"] { border:1px solid var(--fw-border); border-radius:8px; overflow:hidden; }
    .stApp hr { border-color:var(--fw-border) !important; }
    .fw-overview-table { width:100%; border-collapse:collapse; font-size:14px; }
    .fw-overview-table th { color:var(--fw-secondary); font-size:12px; font-weight:650; text-align:left; padding:9px 10px; border-bottom:1px solid var(--fw-border); white-space:nowrap; }
    .fw-overview-table td { color:#D7E0EA; padding:10px; border-bottom:1px solid rgba(38,52,73,.78); vertical-align:middle; }
    .fw-overview-table tr:last-child td { border-bottom:0; }
    .fw-camera-name { color:var(--fw-text); font-weight:650; white-space:nowrap; }
    .fw-table-muted { color:var(--fw-secondary); font-size:12px; }
    .fw-pill { display:inline-flex; align-items:center; gap:6px; border-radius:999px; padding:4px 9px; font-size:12px; font-weight:650; white-space:nowrap; }
    .fw-pill-running { background:rgba(34,197,94,.14); color:#86EFAC; }
    .fw-pill-connecting { background:rgba(245,158,11,.14); color:#FCD34D; }
    .fw-pill-error { background:rgba(239,68,68,.14); color:#FCA5A5; }
    .fw-pill-stopped { background:rgba(148,163,184,.13); color:#CBD5E1; }
    .fw-settings-section-header { background:var(--fw-surface); border:1px solid var(--fw-border); border-radius:var(--fw-radius); padding:14px 16px; margin:6px 0 14px; }
    .fw-settings-section-header strong { display:block; color:var(--fw-text); font-size:17px; }
    .fw-settings-section-header span { display:block; color:var(--fw-secondary); font-size:13px; margin-top:4px; }
    .fw-management-row { margin:5px 0 !important; }
    .fw-telegram-state { border:1px solid var(--fw-border); background:#101B2B; padding:12px 14px; border-radius:9px; }
    .fw-cam-standby-screen, .fw-cam-video-el { aspect-ratio:16/9 !important; height:auto !important; max-height:none !important; object-fit:contain !important; }
    .fw-cam-card { border-color:var(--fw-border) !important; border-radius:9px !important; }
    @media (max-height:820px) and (min-width:901px) {
        .block-container { padding-top:1.6rem !important; }
        .fw3-stat-card { min-height:78px; padding:10px 13px; }
        .fw-cam-standby-screen, .fw-cam-video-el { height:auto !important; max-height:none !important; aspect-ratio:16/9 !important; }
    }
    @media (max-width:900px) {
        .block-container { padding:1.4rem .75rem 1rem !important; }
        .fw3-page-header { align-items:flex-start; flex-direction:column; padding-bottom:12px; }
        .fw3-page-title { font-size:23px; }
        section[data-testid="stSidebar"] { width:min(228px,85vw) !important; min-width:0 !important; }
        .fw3-stat-card { min-height:76px; padding:10px 11px; }
        .fw3-stat-value { font-size:22px; }
    }
    [data-testid="stAppDeployButton"], .stDeployButton { display:none !important; }
    .fw-stats {
        display:grid; grid-template-columns:repeat(4,minmax(0,1fr));
        gap:12px; margin:12px 0 14px;
    }
    .fw-stats .fw3-stat-card {
        padding:13px 16px; border-top:2px solid var(--accent);
        display:flex; flex-direction:column; overflow-wrap:anywhere;
    }
    .fw-stats .fw3-stat-label { color:#D1DBE9; font-size:14px; }
    .fw-stats .fw3-stat-value { color:var(--accent); margin:5px 0; }
    .fw-stats .fw3-stat-note { color:#ACBDD2; margin-top:auto; font-size:13px; }
    .fw-notice {
        margin-top:10px; padding:12px 16px; border:1px solid;
        border-radius:9px; color:#FECDD3; background:#491724; font-size:17px;
    }
    .fw-notice.suspect { background:#392910; color:#FDE68A; }
    .fw-exit {background:#0c2929;border:1px solid #26766d;border-radius:12px;padding:15px 18px;color:#e5f8f4;font-size:15px;line-height:1.55;margin:8px 0}
    .fw-exit strong {display:block;color:#7cf0cc;font-size:17px;margin-bottom:6px}
    .fw-exit.drill {background:#22203c;border-color:#7464bd}
    .fw-exit.drill strong {color:#d4c6ff}
    .fw-exit div+div {margin-top:6px}
    .fw-event {
        display:grid; grid-template-columns:42% minmax(0,1fr); align-items:center;
        gap:12px; margin-bottom:10px; overflow-wrap:anywhere;
    }
    .fw-evidence {
        background:#070E1A; aspect-ratio:1.5; border-radius:8px; overflow:hidden;
        display:grid; place-items:center; color:#BAC9DD; font-size:13px;
    }
    .fw-evidence img { width:100%; height:100%; object-fit:contain; min-height:0; }
    .fw-event .fw3-alert-meta { color:#C1CFE0; }
    .fw-table-scroll { overflow-x:auto; container-type:inline-size; }
    .fw-overview-table tbody tr:hover { background:#16263B; }
    .fw-floor {display:grid;grid-template-columns:minmax(76px,18%) minmax(0,1fr);gap:10px;padding:10px 0;border-top:1px solid var(--fw-border)}
    .fw-floor:first-child {border:0;padding-top:0}
    .fw-floor aside {display:flex;flex-direction:column;justify-content:center;gap:4px;padding-left:10px;border-left:2px solid #365574;color:#bae6fd;font-size:14px;overflow-wrap:anywhere}
    .fw-floor small {font-size:11px;color:#a7bad1;font-weight:500}
    .fw-rooms {display:grid;grid-template-columns:repeat(auto-fit,minmax(min(150px,100%),1fr));gap:7px}
    .fw-room {--signal:#9bafc5;border:1px solid #314156;border-radius:10px;padding:10px 12px;background:#152235;overflow-wrap:anywhere}
    .fw-room.live {--signal:#5ee0b5}
    .fw-room.danger {--signal:#ff9b98;background:#411e2d;border-color:#ee606b}
    .fw-room.suspect {--signal:#ffcf70;background:#362b1e;border-color:#b98529}
    .fw-room.fault {--signal:#fdba93;border-style:dashed}
    .fw-room b {display:block;font-size:14px;color:#f1f5f9;margin:4px 0}
    .fw-room em {font-size:10px;font-style:normal;color:#ddd6fe;background:#403961;border-radius:4px;padding:2px 5px;margin-left:5px}
    .fw-room span {font-size:12px;color:var(--signal);font-weight:600}
    .fw-room span:before {content:"";display:inline-block;width:7px;height:7px;border-radius:50%;background:currentColor;margin-right:6px}
    @media(max-width:540px){.fw-floor {grid-template-columns:1fr}.fw-floor aside{flex-direction:row;justify-content:start;align-items:center;gap:10px}}
    .st-key-overview_actions .fw-hint { color:#B4C3D6; font-size:13px; line-height:1.4; }
    .st-key-overview_actions button:disabled { opacity:.56; }
    .st-key-overview_panels { margin-top:16px; }
    @media (max-width:1100px) {
        .fw-stats { grid-template-columns:repeat(2,minmax(0,1fr)); gap:9px; }
        .fw-stats .fw3-stat-card { padding:10px; }
        .fw-stats .fw3-stat-value { font-size:21px; }
    }
    @media (max-width:1000px) {
        .fw3-page-header { gap:6px; }
        .fw3-page-header > div:last-child { text-align:left !important; }
        .fw3-page-header .fw3-page-subtitle { font-size:13px; }
        .st-key-overview_panels [data-testid="stHorizontalBlock"] {
            flex-direction:column-reverse; gap:18px;
        }
        .st-key-overview_panels [data-testid="stColumn"] { width:100% !important; flex:auto !important; }
    }
    @media (max-width:1000px) {
        .fw-stats .fw3-stat-label, .fw-stats .fw3-stat-note { font-size:12px; }
        .fw-stats .fw3-stat-value { font-size:19px; }
        .st-key-overview_actions [data-testid="stHorizontalBlock"] {
            display:grid; grid-template-columns:1fr 1fr; gap:8px;
        }
        .st-key-overview_actions [data-testid="stColumn"] { width:100% !important; min-width:0 !important; }
        .st-key-overview_actions [data-testid="stColumn"]:has(.fw-hint) { display:none; }
        .st-key-overview_actions [data-testid="stColumn"]:last-child { grid-column:1/-1; }
        .st-key-overview_actions button p { font-size:13px !important; }
        .fw-event { gap:9px; }
    }
    @container (max-width:540px) {
        .fw-overview-table thead { position:absolute; clip-path:inset(100%); }
        .fw-overview-table, .fw-overview-table tbody { display:block; }
        .fw-overview-table tr {
            display:grid; grid-template-columns:minmax(0,1fr) auto;
            padding:10px 0; border-bottom:1px solid var(--fw-border);
        }
        .fw-overview-table tr:last-child { border-bottom:0; }
        .fw-overview-table tbody tr td {
            border:0; padding:3px; font-size:13px; overflow-wrap:anywhere;
        }
        .fw-overview-table td:nth-child(4) { grid-column:2; grid-row:1; text-align:right; }
        .fw-overview-table td:nth-child(2) { grid-column:1/-1; color:#ACBDD2; }
        .fw-overview-table td:last-child { text-align:right; }
        .fw-overview-table td:last-child::before { content:"Telegram · "; color:#ACBDD2; }
    }
</style>
"""
)


# ==============================================================================
# 5. HÀM TIỆN ÍCH CHUYỂN ĐỔI TRẠNG THÁI (STATE MACHINE) & DỮ LIỆU
# ==============================================================================
def get_camera_lifecycle_info(snap: Dict[str, Any], is_monitoring: bool) -> Tuple[str, str, str]:
    """Ánh xạ trạng thái camera theo State Machine V2:
    - STOPPED: Đang chờ kết nối
    - CONNECTING: Đang kết nối
    - RUNNING: Đang hoạt động
    - RECONNECTING: Đang thử kết nối lại
    - ERROR: Kết nối thất bại
    - PAUSED: Đang tạm dừng
    Trả về: (Mã state_machine, Nhãn Tiếng Việt, CSS class của pill).
    """
    return camera_lifecycle_info(snap, is_monitoring)


def translate_detection_label(label: str) -> str:
    """Dịch nhãn phát hiện sang Tiếng Việt."""
    u = str(label or "").upper()
    if u == "FIRE":
        return "Cháy"
    if u == "SMOKE":
        return "Khói"
    return "Bình thường"


def classify_event_category(ev: Dict[str, Any]) -> Tuple[str, str, str]:
    """Phân loại sự kiện cảnh báo theo 5 nhóm của Phần 5:
    - Cảnh báo cháy
    - Cảnh báo khói
    - Cảnh báo nghi ngờ
    - Cảnh báo đã xác nhận
    - Cảnh báo đã bỏ qua
    Trả về: (Nhãn loại phát hiện, Nhãn trạng thái xử lý, Mã màu).
    """
    lbl = str(ev.get("label") or "").upper()
    lvl = str(ev.get("alert_level") or "").upper()
    stt = str(ev.get("status", "NEW")).upper()
    act = str(ev.get("action_taken", "")).lower()

    if lvl == "SUSPECT":
        det_type = f"Cảnh báo nghi ngờ ({translate_detection_label(lbl)})"
        color = "#F59E0B"
    elif "SMOKE" in lbl:
        det_type = "Cảnh báo khói"
        color = "#F59E0B"
    elif "FIRE" in lbl or "LỬA" in lbl:
        det_type = "Cảnh báo cháy"
        color = "#F43F5E"
    else:
        det_type = "Sự kiện chưa phân loại"
        color = "#94A3B8"

    if stt == "ACKNOWLEDGED":
        if "bỏ qua" in act or "giả" in act:
            proc_state = "Đã bỏ qua"
        else:
            proc_state = "Đã xác nhận"
    elif stt == "RECEIVED":
        proc_state = "Đã tiếp nhận"
    elif stt == "DISMISSED":
        proc_state = "Đã bỏ qua"
    else:
        proc_state = "Chờ xử lý"

    return det_type, proc_state, color


def load_image_b64(img_path: str, *, thumbnail=False) -> Optional[str]:
    """Đọc ảnh bằng chứng một lần cho mỗi phiên bản file."""
    if not img_path:
        return None
    try:
        resolved_path = os.path.abspath(img_path)
        stat = os.stat(resolved_path)
        return _load_cached_image_b64(
            resolved_path, int(stat.st_mtime_ns), int(stat.st_size), thumbnail
        )
    except Exception:
        return None


@st.cache_resource(ttl=3600, max_entries=64, show_spinner=False)
def _load_cached_image_b64(
    img_path: str, modified_ns: int, file_size: int, thumbnail: bool = False
) -> Optional[str]:
    """Cache immutable event snapshots so live panel refreshes avoid disk I/O."""
    try:
        with open(img_path, "rb") as image_file:
            data = image_file.read()
        if thumbnail and len(data) > 24000:
            image = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_REDUCED_COLOR_2)
            if image is None:
                return None
            height, width = image.shape[:2]
            if width > 320:
                image = cv2.resize(image, (320, max(1, round(320 * height / width))), interpolation=cv2.INTER_AREA)
            ok, data = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, 78])
            if not ok:
                return None
        return base64.b64encode(data).decode("ascii")
    except (OSError, cv2.error):
        return None


def _get_event_location_snapshot(event_id: int) -> Optional[Dict[str, Any]]:
    """Return only the persisted event location, without falling back to current camera GPS."""
    try:
        return cam_system.notification_manager.queue.get_event_location(int(event_id))
    except Exception:
        return None


def select_camera_count(count_n: int) -> None:
    """Update the visible camera selection without changing camera workers."""
    all_ids = [cfg.cam_id for cfg in cam_system.camera_configs]
    chosen = all_ids[: min(count_n, len(all_ids))]
    st.session_state.cam_count_preset = count_n
    st.session_state.pending_cams = list(chosen)
    st.session_state.selected_cams = list(chosen)
    st.session_state["_sync_camera_selector"] = True
    if chosen and st.session_state.focus_cam_id not in chosen:
        st.session_state.focus_cam_id = chosen[0]


def on_manual_camera_selection_change() -> None:
    """Treat an explicit multiselect change as the new camera layout."""
    chosen = list(st.session_state.get("ms_camera_selection_box", []))
    if not chosen:
        return
    st.session_state.selected_cams = chosen
    st.session_state.pending_cams = list(chosen)
    st.session_state.cam_count_preset = len(chosen) if len(chosen) in (1, 4, 9) else 0


# ==============================================================================
# 6. HỘP THOẠI MODAL XEM ẢNH BẰNG CHỨNG LỚN (@st.dialog)
# ==============================================================================
def _close_event():
    st.session_state.modal_event_id = None


@st.dialog("🚨 CHI TIẾT SỰ KIỆN CẢNH BÁO & ẢNH BẰNG CHỨNG", width="large", on_dismiss=_close_event)
def open_alert_modal(event_id: int) -> None:
    """Hiển thị Modal ảnh bằng chứng lớn (giữ nguyên tỷ lệ, hiển thị bounding box đã vẽ sẵn trên snapshot)."""
    check_access("admin", "manager")
    all_evs = cam_system.alert_manager.get_all_alerts(event_id=event_id, limit=1, include_demo=True)
    ev = next((e for e in all_evs if e["id"] == event_id), None)
    if not ev:
        st.warning(f"Không tìm thấy sự kiện #{event_id}.")
        if st.button("Đóng", use_container_width=True):
            st.session_state.modal_event_id = None
            st.rerun()
        return

    det_type, proc_state, accent_col = classify_event_category(ev)
    conf_pct = round(float(ev.get("confidence", 0.0)) * 100, 1)
    event_location = _get_event_location_snapshot(event_id)
    event_location_text = _event_location_text(event_location)
    event_maps_url = (event_location or {}).get("maps_url")
    if not event_maps_url and event_location and event_location.get("address"):
        event_maps_url = "https://www.google.com/maps/search/?api=1&query=" + quote_plus(str(event_location["address"]))
    incident_id = ev.get("incident_id") or event_id
    delivery_key = incident_id
    telegram_detail = _telegram_delivery_details([delivery_key]).get(delivery_key)
    decision = cam_system.two_level.store.get(incident_id)
    if ev.get("is_demo"):
        st.warning("[DIỄN TẬP] · Video kiểm thử")
    elif decision:
        if decision["state"] == "PENDING":
            st.warning("Chờ người trực kiểm tra · Đã tiếp nhận không dừng đếm ngược 10 giây.")
        elif decision["state"] == "FALSE_ALARM":
            st.caption("Báo giả · Đã hủy nâng cấp.")
        else:
            st.caption("Cấp 2 · " + ("AI tự nâng cấp" if decision["escalation_source"] == "AUTO"
                                    else "Người trực xác nhận cháy"))
    else:
        st.caption(f"Hồ sơ #{incident_id}")

    render_detection_locations([ev], bool(ev.get("is_demo")), historical=True)
    if not ev.get("is_demo"):
        with st.expander("Hướng dẫn thoát nạn và sơ đồ tầng"):
            render_exit_guide()
            render_plan_picker("detail")
    c_img, c_meta = st.columns([1.85, 1.15])
    with c_img:
        img_b64 = load_image_b64(ev.get("image_path", ""))
        if img_b64:
            render_html(
                f"""
                <div style="background:#07090E; border:1px solid #262F40; border-radius:6px; padding:8px; text-align:center;">
                    <img src="data:image/jpeg;base64,{img_b64}" style="width:100%; max-height:490px; object-fit:contain;" alt="Sự kiện #{event_id}" />
                </div>
                """
            )
        else:
            st.info("Sự kiện này không có ảnh chụp lưu trữ.")
        detail = cam_system.incidents.detail(incident_id)
        if detail:
            state, due, forwarded = detail
            clip = cam_system.incidents.folder / f"{incident_id}.webm"
            if state == "ready" and clip.is_file():
                st.video(str(clip), format="video/webm")
                st.caption("Video lấy mẫu 4 khung hình/giây. Có thể thiếu đoạn đầu hoặc cuối nếu gián đoạn hình ảnh.")
            elif state == "expired":
                st.caption("Video đã hết hạn lưu. Ảnh và thông tin sự cố vẫn được giữ lại.")
            elif state == "pending" and cam_system.incidents.is_recording(incident_id):
                st.caption("Đang thu video. Mở lại sau khoảng 20 giây để xem.")
            else:
                st.warning("Không có video khả dụng cho sự cố này.")
            if forwarded:
                st.caption(f"Chuyển tiếp Telegram · {forwarded}")
            elif due and ev["status"] == "UNREAD":
                st.caption("Chờ chuyển tiếp nếu chưa có người xử lý.")

    with c_meta:
        render_html(
            f"""
            <div style="background:#11151E; border:1px solid #262F40; border-radius:6px; padding:12px;">
                <div style="font-size:15px; font-weight:800; color:{accent_col}; margin-bottom:8px;">
                    SỰ KIỆN #{event_id} — {esc(det_type.upper())}
                </div>
                <div style="font-size:13.5px; line-height:1.75; color:#E2E8F0;">
                    <div>• <b>Mã sự kiện:</b> <code>#{event_id}</code></div>
                    <div>• <b>Camera nguồn:</b> <b>{esc(ev.get('camera_name'))}</b></div>
                    <div>• <b>Khu vực khi phát hiện:</b> {esc(ev.get("zone_name") or "Chưa ghi nhận")}</div>
                    <div>• <b>Thời gian:</b> <code>{esc(format_display_timestamp(ev.get('timestamp')))}</code></div>
                    <div>• <b>Phân loại:</b> <b>{esc(det_type)}</b></div>
                    <div>• <b>Độ tin cậy:</b> <b>{conf_pct:.1f}%</b></div>
                    <div>• <b>Trạng thái AI:</b> {esc(_ai_confirmation_label(ev))}</div>
                    <div>• <b>Trạng thái người xử lý:</b> {esc(_operator_handling_label(ev))}</div>
                    <div>• <b>Trạng thái Telegram API:</b> {esc(_telegram_api_ack_label(telegram_detail))}</div>
                    <div>• <b>Vị trí:</b> {esc(event_location_text)}</div>
                    <div class="fw3-alert-meta">GPS là vị trí camera đã cấu hình; với VIDEO_TEST, đây không phải vị trí thực tế của vụ cháy trong video.</div>
                    {f'<div><a href="{esc(event_maps_url)}" target="_blank" rel="noopener">Mở vị trí camera trên Google Maps</a></div>' if event_maps_url else ''}
                    <div>• <b>Chi tiết xử lý:</b> {esc(ev.get('action_taken') or 'Chưa xử lý')}</div>
                </div>
            </div>
            """
        )
        if ev.get("is_demo"):
            if st.button("Đóng cửa sổ", key=f"dlg_readonly_{event_id}", use_container_width=True):
                st.session_state.modal_event_id = None
                st.rerun()
            return
        note_val = st.text_input(
            "Ghi chú xử lý của cán bộ trực ban:",
            value=ev.get("operator_note") or "",
            key=f"dlg_note_{event_id}",
        )
        render_incident_actions(ev, "dlg", note_val)

        if st.button("Đóng cửa sổ", key=f"dlg_close_{event_id}", use_container_width=True):
            st.session_state.modal_event_id = None
            st.rerun()


# ==============================================================================
# 7. COMPONENT HIỂN THỊ KHUNG CAMERA & ẢNH MẪU MẶC ĐỊNH CHUẨN V2
# ==============================================================================
def clean_camera_display_name(cam_id: str, raw_name: str) -> str:
    """Làm sạch tên hiển thị của camera để khớp định dạng 'CAM-01 – Khu Vực Sảnh Chính'."""
    default_titles = {
        "CAM-01": "Khu Vực Sảnh Chính",
        "CAM-02": "Xưởng Sản Xuất",
        "CAM-03": "Kho Vật Liệu",
        "CAM-04": "Hành Lang Tầng 2",
        "CAM-05": "Trạm Biến Áp",
        "CAM-06": "Khu Vực Nhà Xe",
        "CAM-07": "Cổng Chính",
        "CAM-08": "Sân Thượng",
        "CAM-09": "Hành Lang Kỹ Thuật",
    }
    s = str(raw_name or "").strip()
    if "(" in s:
        s = s.split("(")[0].strip()
    if " - " in s and s.upper().startswith("CAM"):
        s = s.split(" - ", 1)[1].strip()
    if not s or s.upper() == cam_id.upper() or s in ("Kho Hàng A", "Khu Vực Bãi Xe"):
        return default_titles.get(cam_id, s or cam_id)
    return s



def format_camera_metric(value, fmt: str = ".1f") -> str:
    """Format a measured camera value or its unavailable state."""
    return format(value, fmt) if value is not None else "N/A"


def render_camera_frame(
    snap: Dict[str, Any],
    key_prefix: str = "grid",
    compact: bool = False,
    show_controls: bool = True,
) -> None:
    """Render one preview with connection state kept separate from AI alerts."""
    cid = snap["cam_id"]
    cname = clean_camera_display_name(cid, snap["name"])
    level = str(snap.get("alert_level") or "SAFE").upper()
    primary_label = snap.get("primary_label") or ""
    confidence = round(float(snap.get("max_confidence") or 0.0) * 100, 1)
    lifecycle, lifecycle_label, pill_class = get_camera_lifecycle_info(
        snap, st.session_state.is_monitoring
    )
    last_inference_age = snap.get("last_successful_inference_age_seconds")
    ai_health = snap.get("ai_health")
    ai_health_text = {
        "AI_HEALTHY": "AI hoạt động",
        "AI_DEGRADED": "AI suy giảm",
        "AI_STALLED": "AI ngừng cập nhật",
        "MODEL_UNAVAILABLE": "Mô hình không khả dụng",
    }.get(ai_health, "AI đang chờ")
    capture_healthy = snap.get("capture_healthy") is True
    inference_stale = lifecycle == "RUNNING" and (ai_health != "AI_HEALTHY" or not capture_healthy)
    if inference_stale:
        level = "UNKNOWN"
        primary_label = ""
        confidence = 0.0
    if not capture_healthy and lifecycle == "RUNNING":
        ai_health_text = f"Mất khung hình · {ai_health_text}"
    corners_html = (
        '<div class="fw-corner-tl"></div>'
        '<div class="fw-corner-tr"></div>'
        '<div class="fw-corner-bl"></div>'
        '<div class="fw-corner-br"></div>'
    )

    frame_class = {
        "RUNNING": "state-running",
        "CONNECTING": "state-connecting",
        "RECONNECTING": "state-connecting",
        "ERROR": "state-error",
        "PAUSED": "state-stopped",
        "STOPPED": "state-stopped",
    }.get(lifecycle, "state-stopped")
    if lifecycle == "RUNNING" and level == "FIRE" and str(primary_label).upper() == "FIRE":
        frame_class = "state-fire"
    elif lifecycle == "RUNNING" and level == "SUSPECT":
        frame_class = "state-suspect"

    if lifecycle == "RUNNING":
        connection_badge = (
            '<span class="fw-pill fw-pill-running">'
            '<span class="fw-status-dot fw-status-dot-running"></span> Đang giám sát</span>'
        )
    else:
        dot_state = (
            "error" if lifecycle == "ERROR"
            else "connecting" if lifecycle in ("CONNECTING", "RECONNECTING")
            else "stopped"
        )
        connection_badge = (
            f'<span class="fw-pill {pill_class}">'
            f'<span class="fw-status-dot fw-status-dot-{dot_state}"></span> {esc(lifecycle_label)}</span>'
        )

    alert_badge = ""
    if lifecycle == "RUNNING" and level in ("FIRE", "SUSPECT"):
        detection_label = translate_detection_label(primary_label)
        if level == "FIRE" and str(primary_label).upper() == "FIRE":
            alert_badge = (
                f'<span class="fw-pill fw-pill-fire">AI xác nhận: {esc(detection_label)} '
                f'({confidence:.0f}%)</span>'
            )
        else:
            alert_badge = (
                f'<span class="fw-pill fw-pill-suspect">AI nghi ngờ: {esc(detection_label)} '
                f'({confidence:.0f}%)</span>'
            )
    if inference_stale:
        alert_badge += f'<span class="fw-pill fw-pill-suspect">{esc(ai_health_text)}</span>'
    status_group_html = (
        f'<div class="fw-cam-status-group">{connection_badge}{alert_badge}</div>'
    )
    source_badge_html = (
        '<span class="fw-source-badge">Video kiểm thử</span>'
        if str(snap.get("source_type") or "").upper() == "VIDEO_TEST"
        else ""
    )

    if lifecycle == "RUNNING":
        detection_label = translate_detection_label(primary_label)
        if level == "FIRE" and str(primary_label).upper() == "FIRE":
            overlay_color, overlay_background = "#FECACA", "rgba(127,29,29,0.90)"
            overlay_text = f"AI xác nhận · {detection_label} ({confidence:.0f}%)"
        elif level == "SUSPECT":
            overlay_color, overlay_background = "#FDE68A", "rgba(120,77,12,0.92)"
            overlay_text = f"AI nghi ngờ · {detection_label} ({confidence:.0f}%)"
        elif snap.get("box_count", 0) > 0:
            overlay_color, overlay_background = "#BAE6FD", "rgba(12,74,110,0.90)"
            overlay_text = f"AI nhận diện · {detection_label} ({confidence:.0f}%)"
        elif inference_stale:
            overlay_color, overlay_background = "#FDE68A", "rgba(120,77,12,0.92)"
            overlay_text = ai_health_text
        else:
            overlay_color, overlay_background = "#BBF7D0", "rgba(6,95,70,0.84)"
            overlay_text = "Đang giám sát · Chưa phát hiện"
        body_html = f"""
            <div class="fw-cam-video-box" title="Trạng thái camera và kết quả AI được hiển thị riêng.">
                {corners_html}
                <img class="fw-cam-video-el" src="data:image/jpeg;base64,{snap.get('jpeg_b64') or ''}" alt="{esc(cid)}" />
                <div style="position:absolute; bottom:8px; left:10px; background:{overlay_background}; color:{overlay_color}; padding:3px 9px; border-radius:10px; font-size:11px; font-weight:700; z-index:4;">
                    {esc(overlay_text)}
                </div>
            </div>
        """
    elif lifecycle in ("CONNECTING", "RECONNECTING"):
        body_html = f"""
            <div class="fw-cam-standby-screen">
                {corners_html}
                <div style="font-size:0; color:#FACC15;"></div>
                <div class="fw-standby-title" style="color:#FACC15;">{esc(lifecycle_label)}</div>
                <div class="fw-standby-sub">Đang chờ kết quả kết nối camera.</div>
            </div>
        """
    elif lifecycle == "ERROR":
        body_html = f"""
            <div class="fw-cam-standby-screen" style="background:#211820;">
                {corners_html}
                <div style="font-size:0; color:#EF4444;"></div>
                <div class="fw-standby-title" style="color:#FCA5A5;">Lỗi kết nối · {esc(cid)}</div>
                <div class="fw-standby-sub">Kiểm tra nguồn camera trong mục Quản lý camera.</div>
            </div>
        """
    else:
        standby_title = "Đã tạm dừng" if lifecycle == "PAUSED" else "Chưa kết nối"
        if str(snap.get("source_type") or "").upper() == "UNASSIGNED":
            standby_subtitle = "Gán nguồn camera trong mục Quản lý camera."
        else:
            standby_subtitle = "Nhấn Kết nối tại trang Giám sát camera để bắt đầu."
        body_html = f"""
            <div class="fw-cam-standby-screen">
                {corners_html}
                <div class="fw-empty-camera-icon" aria-hidden="true"></div>
                <div class="fw-standby-title">{esc(standby_title)}</div>
                <div class="fw-standby-sub">{esc(standby_subtitle)}</div>
            </div>
        """

    render_html(
        f"""
        <div class="fw-cam-frame {frame_class}">
            <div class="fw-cam-top">
                <div class="fw-cam-label">
                    <span class="fw-cam-icon-badge">C</span>
                    <span>{esc(cid)} · {esc(cname)}</span>
                    {source_badge_html}
                </div>
                {status_group_html}
            </div>
            {body_html}
        </div>
        """
    )

    if lifecycle == "RUNNING":
        rates = st.session_state.setdefault("_preview_rates", {})
        preview_send_fps(rates, snap, time.monotonic())
    if compact or not show_controls:
        return

    render_camera_controls(snap, key_prefix)


def render_camera_controls(snap, key_prefix):
    cid = snap["cam_id"]
    lifecycle, lifecycle_label, _ = get_camera_lifecycle_info(snap, st.session_state.is_monitoring)
    last_inference_age = snap.get("last_successful_inference_age_seconds")
    status_line = lifecycle_label
    if lifecycle == "RUNNING":
        capture_fps = format_camera_metric(snap.get("actual_capture_fps"))
        inference_fps = format_camera_metric(snap.get("actual_inference_fps"))
        rates = st.session_state.setdefault("_preview_rates", {})
        display_fps = format_camera_metric(preview_send_fps(rates, snap, time.monotonic(), record=False))
        scheduler = snap.get("gpu_scheduler") or {}
        batch = format_camera_metric(snap.get("batch_size"), ".0f")
        coverage = format_camera_metric(snap.get("frame_coverage"), ".1%")
        target_inf_fps = int(snap.get("inference_target_fps") or 0)
        has_measurements = last_inference_age is not None
        infer_ms, p50_ms, p95_ms = (
            format_camera_metric(snap.get(name) if has_measurements else None)
            for name in ("infer_ms", "latency_p50_ms", "latency_p95_ms")
        )
        q_depth = int(snap.get("queue_depth") or 0)
        dropped = int(snap.get("dropped_frames") or 0)
        imgsz_val = int(snap.get("inference_imgsz") or 0)
        max_gap = format_camera_metric(snap.get("measured_max_inference_gap_seconds"))
        busy_ratio = float(snap.get("inference_busy_ratio") or 0.0)
        inference_age_text = (
            f"{last_inference_age:.1f}s trước" if last_inference_age is not None else "chưa có lượt chạy AI"
        )
        status_line += (
            f" · Đọc {capture_fps} FPS · AI {inference_fps}/{target_inf_fps} FPS · Gửi ảnh {display_fps} FPS"
            f" · {infer_ms} ms (p50 {p50_ms}/p95 {p95_ms} ms)"
            f" · imgsz {imgsz_val} · queue {q_depth} · Khung chưa qua AI {dropped}"
            f" · AI lần cuối {inference_age_text}"
            f" · Gap tối đa {max_gap} s · Tranh chấp {busy_ratio:.0%} · Coverage {coverage}"
            f" · GPU queue {format_camera_metric(scheduler.get('queue_depth'), '.0f')} · Batch {batch}"
            f" · Timeout {snap.get('inference_timeout_count', 0)} · Lỗi {snap.get('inference_failure_count', 0)}"
        )
    stat_col, action_col = st.columns([1.0, 1.1])
    with stat_col:
        st.caption(status_line)
    with action_col:
        if st.button("Toàn màn hình", key=f"{key_prefix}_fullscreen_{cid}", use_container_width=True):
            st.session_state.inspect_cam_id = cid
            st.rerun()
        camera_action = None
        if lifecycle == "RUNNING":
            camera_action, action_label = "disconnect", "Ngắt kết nối"
        elif lifecycle in ("ERROR", "RECONNECTING"):
            camera_action, action_label = "reconnect", "Kết nối lại"
        elif lifecycle in ("STOPPED", "PAUSED") and snap.get("source_type") != "UNASSIGNED":
            camera_action, action_label = "connect", "Kết nối"
        if camera_action and st.button(
            action_label, key=f"{key_prefix}_camera_action_{cid}", use_container_width=True
        ):
            try:
                if camera_action == "disconnect":
                    cam_system.stop_camera(cid)
                    st.toast(
                        f"Đã ngắt {cid}. Cảnh báo được ghi nhận trước lúc ngắt vẫn có thể được gửi."
                    )
                elif camera_action == "reconnect":
                    cam_system.reconnect_camera(cid)
                else:
                    cam_system.start_camera(cid)
            except RuntimeError as exc:
                st.error(f"{cid} chưa ngắt hoàn toàn: {exc}")
            else:
                # Recompute run_every after the worker lifecycle transition.
                st.rerun()

@st.fragment(run_every=1.0)
def render_preview_controls_fragment(cid, key_prefix):
    check_access("admin")
    render_camera_controls(cam_system.workers[cid].get_snapshot(), key_prefix)


@st.fragment(run_every=1.0 / FOCUSED_PREVIEW_FPS)
def render_focused_image(cid):
    check_access("admin", "manager")
    render_camera_frame(cam_system.workers[cid].get_snapshot(), compact=True)


@st.fragment(run_every=1.0)
def refresh_preview_subscription():
    check_access("admin", "manager")
    cam_system.set_displayed_cameras(_visible_preview_ids, client_id=_display_client_id)
    if (active_preview_ids(cam_system.workers, _visible_preview_ids) != _active_preview_ids
            or focused_camera_id(cam_system.workers, _visible_preview_ids) != _focused_id):
        st.rerun()


all_cam_ids = [c.cam_id for c in cam_system.camera_configs]
total_configured_cams = len(all_cam_ids)

st.session_state.preview_cams = [
    cid for cid in st.session_state.preview_cams if cid in all_cam_ids
] or list(default_ids[:4]) or list(all_cam_ids[:4])
if st.session_state.edit_camera_id not in all_cam_ids:
    st.session_state.edit_camera_id = None
st.session_state.is_monitoring = any(
    worker.running for worker in cam_system.workers.values()
)

# Đảm bảo danh sách camera đang chọn luôn hợp lệ
st.session_state.selected_cams = [c for c in st.session_state.selected_cams if c in all_cam_ids] or [all_cam_ids[0]]
st.session_state.pending_cams = [c for c in st.session_state.pending_cams if c in all_cam_ids] or list(st.session_state.selected_cams)


# ==============================================================================
# 9. KHU VỰC A: SIDEBAR (6 MỤC ĐIỀU HƯỚNG + 3 KHỐI THÔNG TIN CUỐI SIDEBAR CHUẨN V2)
# ==============================================================================
def _navigate(page=None):
    page = page or st.session_state.fw_navigation_v3
    if page not in PAGES[web_role]:
        return
    if st.session_state.get("fw_navigation_v3") != page:
        st.session_state.fw_navigation_v3 = page
    st.session_state.nav_page = page
    st.session_state.inspect_cam_id = None
    st.session_state.modal_event_id = None


with st.sidebar:
    render_html(
        """
        <div class="fw-sidebar-brand" style="display:flex; align-items:center; gap:10px; padding-bottom:12px; border-bottom:1px solid #293B53; margin-bottom:10px;">
            <div style="width:38px; height:40px; border-radius:9px; background:#18263B; border:1px solid #293B53; display:flex; align-items:center; justify-content:center; font-size:21px;">
                <span style="color:#38BDF8; font-size:15px; font-weight:800;">FW</span>
            </div>
            <div>
                <div style="font-size:18px; font-weight:800; letter-spacing:0.3px; color:#38BDF8; line-height:1.1;">
                    FIREWATCH
                </div>
                <div style="font-size:11px; color:#94A3B8; margin-top:3px;">
                    Giám sát an toàn
                </div>
            </div>
        </div>
        """
    )

    nav_pages = list(PAGES[web_role])
    if st.session_state.nav_page not in nav_pages:
        st.session_state.nav_page = nav_pages[0]
        st.session_state.inspect_cam_id = None
        st.session_state.modal_event_id = None
    nav_labels = {
        "Tổng quan": ":material/dashboard: Tổng quan",
        "Giám sát camera": ":material/videocam: Giám sát camera",
        "Cảnh báo & lịch sử": ":material/notifications: Cảnh báo & lịch sử",
        "Quản lý camera": ":material/tune: Quản lý camera",
        "Kết nối Telegram": ":material/send: Kết nối Telegram",
        "Cài đặt hệ thống": ":material/settings: Cài đặt hệ thống",
        "Quản trị trạm": ":material/admin_panel_settings: Quản trị trạm",
    }

    if st.session_state.get("fw_navigation_v3") not in nav_pages:
        st.session_state.fw_navigation_v3 = st.session_state.nav_page
    st.radio(
        "Điều hướng hệ thống:",
        options=nav_pages,
        on_change=_navigate,
        format_func=lambda x: nav_labels.get(x, x),
        key="fw_navigation_v3",
        label_visibility="collapsed",
    )
    if web_token:
        st.caption(f"{actor} · {ROLES[web_role]}")
        if st.button("Đăng xuất", key="logout_web", use_container_width=True):
            accounts.logout(web_token)
            st.session_state.clear()
            st.rerun()
    else:
        st.caption("Admin cục bộ · Chưa bật đăng nhập")
    if is_admin and os.getenv("FIREWATCH_SUITE") == "1":
        st.link_button("Gán nhãn video · Ground Truth Studio", "http://127.0.0.1:8514")
        st.link_button("Duyệt dữ liệu D-Fire", "http://127.0.0.1:8515")

page_subtitles = {
    "Quản trị trạm": "Tài khoản, sao lưu dữ liệu và nhật ký thao tác",
    "Tổng quan": "Trung tâm giám sát cháy thông minh",
    "Giám sát camera": "Theo dõi các luồng camera đang được kích hoạt",
    "Cảnh báo & lịch sử": "Sự kiện cần xử lý và lịch sử đã ghi nhận",
    "Quản lý camera": "Nguồn tín hiệu, vị trí và cài đặt từng camera",
    "Kết nối Telegram": "Kênh gửi cảnh báo chính và trạng thái giao nhận",
    "Cài đặt hệ thống": "Cấu hình vận hành và chẩn đoán nâng cao",
}
current_page_title = st.session_state.nav_page
page_updated_at = datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).strftime("%H:%M:%S · %d/%m/%Y")


def station_status(metrics):
    from src.two_level_ui import current_case
    try:
        cases = [row for row in cam_system.two_level.active() if current_case(cam_system, row)]
    except sqlite3.Error:
        return "#EF4444", "Không đọc được trạng thái cảnh báo"
    emergencies = [r for r in cases if r["state"] == "ESCALATED"]
    if emergencies:
        prefix = "[DIỄN TẬP] · " if all(r["is_demo"] for r in emergencies) else ""
        color, state = "#EF4444", prefix + "Cảnh báo cháy cấp 2"
    elif cases:
        color, state = "#F59E0B", "Cấp 1 · Chờ người trực kiểm tra"
    elif metrics["error_count"]:
        color, state = "#EF4444", "Lỗi kết nối camera"
    elif metrics["reconnecting_count"]:
        color, state = "#F59E0B", "Đang kết nối lại"
    elif metrics["overall_level"] == "UNKNOWN":
        color, state = "#F59E0B", "Giám sát chưa đầy đủ"
    elif metrics["connected_count"]:
        color, state = "#22C55E", "Đang giám sát"
    else:
        color, state = "#FBBF24", "Chưa giám sát"

    return color, state


@st.fragment(run_every=3.0)
def render_sidebar_status():
    check_access()
    metrics = cam_system.get_system_metrics()
    color, state = station_status(metrics)
    st.markdown(
        f'<div class="fw3-panel fw3-sidebar-status" style="padding:11px 12px;">'
        f'<div class="fw3-state"><span class="fw3-dot" style="background:{color};"></span><b>{state}</b></div>'
        f'<div class="fw3-alert-meta" style="margin-top:6px;">{metrics["connected_count"]} / '
        f'{metrics["total_cameras"]} camera đang chạy</div></div>', unsafe_allow_html=True)


with st.sidebar:
    render_sidebar_status()


def render_station_status(metrics):
    color, state = station_status(metrics)
    st.markdown(
        f'<div class="fw3-page-header"><div><div class="fw3-page-title">{esc(current_page_title)}</div>'
        f'<div class="fw3-page-subtitle">{esc(page_subtitles.get(current_page_title, ""))}</div></div>'
        f'<div style="text-align:right;"><div class="fw3-state">'
        f'<span class="fw3-dot" style="background:{color};"></span>{state}</div>'
        f'<div class="fw3-page-subtitle">Tải trang lúc {esc(page_updated_at)}</div></div></div>',
        unsafe_allow_html=True)



# ==============================================================================
# 11. CHẾ ĐỘ PHÓNG TO TOÀN MÀN HÌNH 1 CAMERA & CẤU HÌNH ROI
# ==============================================================================
if is_admin and st.session_state.inspect_cam_id:
    render_station_status(cam_system.get_system_metrics())
    insp_id = st.session_state.inspect_cam_id
    if insp_id in cam_system.workers:
        insp_snap = cam_system.workers[insp_id].get_snapshot()
        cfg_obj = cam_system.workers[insp_id].config

        z_c1, z_c2 = st.columns([1.2, 4.8])
        with z_c1:
            if st.button("⬅ Quay lại màn hình chính", type="primary", use_container_width=True):
                st.session_state.inspect_cam_id = None
                st.session_state["pop_zoom_sel"] = "-- Chọn camera để phóng to --"
                st.rerun()
        with z_c2:
            st.markdown(f"#### ⛶ CHẾ ĐỘ PHÓNG TO CAMERA & CẤU HÌNH ROI: {insp_id} – {insp_snap['name']}")

        z_vid, z_info = st.columns([2.35, 1.25])
        with z_vid:
            zoom_interval = (1.0 / FOCUSED_PREVIEW_FPS if cfg_obj.source_type in FAST_PREVIEW_SOURCES
                             else max(0.1, float(cam_system.settings.ui_refresh_sec)))

            @st.fragment(run_every=zoom_interval if cam_system.workers[insp_id].running else None)
            def render_zoom_preview():
                check_access("admin")
                client_id = st.session_state.setdefault(
                    "display_client_id", __import__("uuid").uuid4().hex[:12]
                )
                cam_system.set_displayed_cameras([insp_id], client_id=client_id)
                render_camera_frame(cam_system.workers[insp_id].get_snapshot(),
                                    key_prefix="zoom_view", compact=True)

            render_zoom_preview()
            render_preview_controls_fragment(insp_id, "zoom_view")

        @st.fragment(run_every=1.0)
        def render_zoom_metrics():
            check_access("admin")
            insp_snap = cam_system.workers[insp_id].get_snapshot()
            _, lc_vn, _ = get_camera_lifecycle_info(insp_snap, st.session_state.is_monitoring)
            render_html(
                f"""
                <div class="fw-panel-card">
                    <div class="fw-panel-title"><span>Thông tin Camera & Nhận diện</span></div>
                    <div style="font-size:13.5px; line-height:1.75; color:#E2E8F0;">
                        <div>• <b>Mã & Tên camera:</b> <code>{esc(insp_snap['cam_id'])}</code> – <b>{esc(insp_snap['name'])}</b></div>
                        <div>• <b>Trạng thái kết nối:</b> <b>{esc(lc_vn)}</b></div>
                        <div>• <b>Nguồn cấu hình:</b> <code>{esc(insp_snap['masked_source'])}</code> ({esc(insp_snap['resolution'])})</div>
                        <div>• <b>Kích thước ảnh suy luận AI:</b> <b>{insp_snap.get('inference_imgsz', 0)} px</b></div>
                        <div>• <b>FPS riêng:</b> Đọc <b>{format_camera_metric(insp_snap.get('actual_capture_fps'))} FPS</b> • AI <b>{format_camera_metric(insp_snap.get('actual_inference_fps'))} / {insp_snap.get('inference_target_fps', 0)} FPS</b> ({insp_snap['infer_ms']:.1f} ms)</div>
                        <div>• <b>Độ trễ E2E (p50 / p95):</b> <b>{insp_snap.get('latency_p50_ms', 0.0):.1f} / {insp_snap.get('latency_p95_ms', 0.0):.1f} ms</b> (chờ lock: {insp_snap.get('lock_wait_ms', 0.0):.1f} ms)</div>
                        <div>• <b>Hàng đợi / Bỏ khung:</b> queue=<b>{insp_snap.get('queue_depth', 0)}</b> • drop=<b>{insp_snap.get('dropped_frames', 0)}</b></div>
                        <div>• <b>Xác minh chuỗi thời gian (K/N):</b> <b>{insp_snap['active_hits']} / {insp_snap['window_size']}</b> khung (K={insp_snap['confirm_k']})</div>
                        <div>• <b>Điểm biến động hình học:</b> <code>{insp_snap.get('temporal_score', 0.0)}</code></div>
                        <div>• <b>Thời gian cập nhật:</b> <code>{esc(insp_snap['last_update_str'])}</code></div>
                    </div>
                </div>
                """
            )
            st.markdown("**Danh sách đối tượng đang theo dõi (ByteTrack):**")
            boxes = insp_snap.get("boxes", [])
            if not boxes:
                st.caption("Không có đối tượng Lửa / Khói trong khung hình hiện tại.")
            else:
                st.dataframe(
                    pd.DataFrame(
                        [
                            {
                                "Track ID": f"#{b['track_id']}",
                                "Loại": translate_detection_label(b["label"]),
                                "Độ tin cậy": f"{round(b['confidence']*100, 1)}%",
                                "Tọa độ": str(b["xyxy"]),
                            }
                            for b in boxes
                        ]
                    ),
                    use_container_width=True,
                    hide_index=True,
                )

        with z_info:
            render_zoom_metrics()
            st.markdown("**Cấu hình vùng loại trừ cảnh báo (ROI chuẩn hóa 0..1):**")
            roi_init = "\n".join(
                [f"{z[0]:.2f}, {z[1]:.2f}, {z[2]:.2f}, {z[3]:.2f}" for z in cfg_obj.exclusion_zones]
            )
            roi_txt = st.text_area(
                "Mỗi dòng 1 vùng (x1, y1, x2, y2):",
                value=roi_init,
                height=80,
                key=f"zoom_roi_txt_{insp_id}",
            )
            if st.button("💾 Lưu vùng loại trừ ROI", key=f"zoom_roi_save_{insp_id}", use_container_width=True):
                parsed: List[Tuple[float, float, float, float]] = []
                for ln in roi_txt.strip().splitlines():
                    pts = [p.strip() for p in ln.split(",") if p.strip()]
                    if len(pts) == 4:
                        try:
                            parsed.append((float(pts[0]), float(pts[1]), float(pts[2]), float(pts[3])))
                        except ValueError:
                            pass
                cam_system.update_camera_roi(insp_id, parsed)
                st.success(f"Đã cập nhật {len(parsed)} vùng loại trừ ROI cho {insp_id}.")
                st.rerun()

        st.stop()


# ==============================================================================
# 12. THANH LỌC BÊN TRÁI & CỤM NÚT BẮT ĐẦU / DỪNG BÊN PHẢI (CHUẨN ẢNH MẪU V2)
# ==============================================================================
def webcam_index_input(key: str, value: int = 0) -> int:
    """Show the configured index without opening a capture."""
    return int(st.number_input(
        "Chỉ số webcam", min_value=0, value=value, step=1, key=key,
        help="Webcam mặc định thường là 0. Thiết bị chỉ được mở khi kết nối.",
    ))


def render_left_filter_bar() -> None:
    """Hiển thị 4 nhóm điều khiển phía trên lưới camera: Số lượng | Chế độ xem | Chọn camera hoạt động | Test Cam bằng File."""
    fb1, fb2, fb3, fb4 = st.columns([1.15, 1.15, 1.0, 0.95])

    with fb1:
        render_html('<div style="font-size:14px; color:#CBD5E1; font-weight:700; margin-bottom:6px;">Số camera:</div>')
        c_cols = st.columns(3)
        for i, cnt in enumerate([1, 4, 9]):
            with c_cols[i]:
                is_sel = (st.session_state.cam_count_preset == cnt)
                if st.button(
                    str(cnt),
                    key=f"cnt_btn_{cnt}",
                    type="primary" if is_sel else "secondary",
                    use_container_width=True,
                ):
                    select_camera_count(cnt)
                    st.rerun()

    with fb2:
        render_html('<div style="font-size:14px; color:#CBD5E1; font-weight:700; margin-bottom:6px;">Bố cục:</div>')
        v_modes = [("Lưới", "⊞ Lưới"), ("Ưu tiên 1 cam", "Ưu tiên 1 cam"), ("Danh sách", "Danh sách")]
        v_cols = st.columns(3)
        for i, (vm_key, vm_lbl) in enumerate(v_modes):
            with v_cols[i]:
                is_v = (st.session_state.view_mode == vm_key)
                if st.button(
                    vm_lbl,
                    key=f"vm_sel_{i}",
                    type="primary" if is_v else "secondary",
                    use_container_width=True,
                ):
                    st.session_state.view_mode = vm_key
                    st.rerun()

    assigned_cam_ids = [
        cfg.cam_id
        for cfg in cam_system.camera_configs
        if cfg.source_type != "UNASSIGNED" and (cfg.source_type == "WEBCAM" or bool(str(cfg.source).strip()))
    ]
    cam_label_map = {}
    for cfg in cam_system.camera_configs:
        c_title = clean_camera_display_name(cfg.cam_id, cfg.zone_name)
        if cfg.cam_id in assigned_cam_ids:
            cam_label_map[cfg.cam_id] = f"🟢 {cfg.cam_id} – {c_title} [{cfg.masked_source}]"
        else:
            cam_label_map[cfg.cam_id] = f"⚪ {cfg.cam_id} – {c_title} [Chưa gán nguồn]"

    with fb3:
        render_html('<div style="font-size:14px; color:#CBD5E1; font-weight:700; margin-bottom:6px;">Nguồn camera:</div>')
        pop_title = (
            f"Đã gán nguồn ({len(assigned_cam_ids)})"
            if assigned_cam_ids else f"Tất cả camera ({len(st.session_state.selected_cams)})"
        )
        with st.popover(pop_title, use_container_width=True):
            st.caption("Gán chỉ số webcam trong mục Quản lý camera.")
            st.markdown("**Chọn các ô camera hiển thị:**")
            b_all1, b_all2 = st.columns(2)
            with b_all1:
                if st.button(
                    f"🟢 Chỉ chọn ô đã có nguồn ({len(assigned_cam_ids)})",
                    key="pop_only_assigned",
                    disabled=(len(assigned_cam_ids) == 0),
                    type="primary" if assigned_cam_ids else "secondary",
                    use_container_width=True,
                ):
                    st.session_state.selected_cams = list(assigned_cam_ids)
                    st.session_state.pending_cams = list(assigned_cam_ids)
                    st.session_state["_sync_camera_selector"] = True
                    st.session_state.cam_count_preset = len(assigned_cam_ids) if len(assigned_cam_ids) in (1, 2, 4, 6, 9) else 0
                    st.rerun()
            with b_all2:
                if st.button("☑ Chọn tất cả 9 ô", key="pop_all_cams", use_container_width=True):
                    select_camera_count(len(all_cam_ids))
                    st.rerun()

            manual_list = st.multiselect(
                "Tích chọn các ô camera hiển thị:",
                options=all_cam_ids,
                default=[c for c in st.session_state.selected_cams if c in all_cam_ids],
                format_func=lambda cid: cam_label_map.get(cid, cid),
                key="ms_camera_selection_box",
                on_change=on_manual_camera_selection_change,
            )

            st.markdown("---")
            zoom_pick = st.selectbox(
                "⛶ Phóng to & cấu hình ROI cho camera:",
                options=["-- Chọn camera để phóng to --"] + all_cam_ids,
                format_func=lambda x: cam_label_map.get(x, x),
                key="pop_zoom_sel",
            )
            if zoom_pick in all_cam_ids:
                st.session_state.inspect_cam_id = zoom_pick
                st.rerun()

    with fb4:
        render_html('<div style="font-size:14px; color:#CBD5E1; font-weight:700; margin-bottom:6px;">Video thử:</div>')
        with st.popover("🎬 Test Cam File", use_container_width=True):
            st.markdown("**🎬 Gắn File Video để Test Camera (Không tự động tìm kết nối)**")
            target_test_cam = st.selectbox(
                "Chọn ô Camera muốn test:",
                options=all_cam_ids,
                format_func=lambda cid: cam_label_map.get(cid, cid),
                key="test_file_target_cam",
            )

            src_mode = st.radio(
                "Cách chọn file video:",
                ["📂 Chọn file có sẵn trên máy", "📤 Tải file mới lên (.mp4, .avi, .mov)"],
                horizontal=True,
                key="test_file_input_mode",
            )

            resolved_test_path = ""
            if src_mode == "📂 Chọn file có sẵn trên máy":
                avail_vids = get_available_test_videos()
                vid_choice_labels = ["-- Chọn một file video --"] + list(avail_vids.keys())
                picked_repo_vid = st.selectbox(
                    "Danh sách video kiểm thử:",
                    options=vid_choice_labels,
                    index=0,
                    key="test_file_repo_select",
                )
                if picked_repo_vid in avail_vids:
                    resolved_test_path = avail_vids[picked_repo_vid]
            else:
                uploaded_vid = st.file_uploader(
                    "Tải tệp video từ máy:",
                    type=["mp4", "avi", "mov", "mkv"],
                    key="test_file_uploader",
                    help="Ch\u1ec9 nh\u1eadn MP4, AVI, MOV ho\u1eb7c MKV; t\u1ed1i \u0111a 200 MiB. T\u1ec7p \u0111\u01b0\u1ee3c l\u01b0u trong uploads/.",
                )
                if uploaded_vid is not None:
                    try:
                        resolved_test_path = _persist_test_video_upload(
                            uploaded_vid,
                            project_root=PROJECT_ROOT,
                        )
                    except (ValueError, OSError) as exc:
                        st.error(str(exc))

            if st.session_state.is_monitoring:
                tb1, tb2 = st.columns(2)
                with tb1:
                    if st.button("▶ Cập nhật & Chạy test ngay", key="btn_test_file_run_now", type="primary", use_container_width=True):
                        if not resolved_test_path:
                            st.error("Vui lòng chọn hoặc tải lên một file video trước!")
                        else:
                            ok, msg = cam_system.assign_test_video_to_camera(
                                cam_id=target_test_cam,
                                video_path=resolved_test_path,
                                auto_start=True,
                            )
                            if ok:
                                if target_test_cam not in st.session_state.selected_cams:
                                    st.session_state.selected_cams.append(target_test_cam)
                                    st.session_state.pending_cams = list(st.session_state.selected_cams)
                                    st.session_state["_sync_camera_selector"] = True
                                st.toast(f"🎬 {msg} — Đang chạy kiểm thử!")
                                st.rerun()
                            else:
                                st.error(msg)
                with tb2:
                    if st.button("📌 Chỉ gán vào Cam", key="btn_test_file_assign_only", use_container_width=True):
                        if not resolved_test_path:
                            st.error("Vui lòng chọn hoặc tải lên một file video trước!")
                        else:
                            ok, msg = cam_system.assign_test_video_to_camera(
                                cam_id=target_test_cam,
                                video_path=resolved_test_path,
                                auto_start=False,
                            )
                            if ok:
                                st.toast(f"📌 {msg} (Camera ở trạng thái STOPPED).")
                                st.rerun()
                            else:
                                st.error(msg)
            else:
                if st.button("📌 Gán File vào Camera (Sẵn sàng)", key="btn_test_file_assign_only", type="primary", use_container_width=True):
                    if not resolved_test_path:
                        st.error("Vui lòng chọn hoặc tải lên một file video trước!")
                    else:
                        ok, msg = cam_system.assign_test_video_to_camera(
                            cam_id=target_test_cam,
                            video_path=resolved_test_path,
                            auto_start=False,
                        )
                        if ok:
                            if target_test_cam not in st.session_state.selected_cams:
                                st.session_state.selected_cams.append(target_test_cam)
                                st.session_state.pending_cams = list(st.session_state.selected_cams)
                                st.session_state["_sync_camera_selector"] = True
                            st.toast(f"📌 {msg}. Camera ở trạng thái Sẵn sàng (Nhấn Bắt đầu giám sát để chạy).")
                            st.rerun()
                        else:
                            st.error(msg)

            st.markdown("---")
            d1, d2 = st.columns(2)
            with d1:
                if st.button(f"🔌 Gỡ nguồn khỏi {target_test_cam}", key="btn_detach_single_cam", use_container_width=True):
                    cam_system.detach_camera_source(target_test_cam)
                    st.toast(f"Đã gỡ nguồn khỏi {target_test_cam}.")
                    st.rerun()
            with d2:
                if st.button("🗑️ Gỡ nguồn tất cả Cam", key="btn_detach_all_cams", use_container_width=True):
                    st.session_state.is_monitoring = False
                    st.session_state.monitoring_started_ts = 0.0
                    cam_system.clear_all_video_sources()
                    st.toast("Đã gỡ toàn bộ nguồn khỏi tất cả camera.")
                    st.rerun()

    # Thanh thông báo khi đổi lựa chọn camera lúc đang giám sát (Phần 3.E)
    if st.session_state.is_monitoring and st.session_state.pending_cams != st.session_state.selected_cams:
        p_col1, p_col2, p_col3 = st.columns([2.6, 1.15, 0.85])
        with p_col1:
            st.warning(
                f"⚠️ **Thay đổi cấu hình camera:** Đang chạy `{', '.join(st.session_state.selected_cams)}` "
                f"→ Mới `{', '.join(st.session_state.pending_cams)}`."
            )
        with p_col2:
            if st.button("✓ ÁP DỤNG CẤU HÌNH MỚI", key="btn_apply_pending", type="primary", use_container_width=True):
                st.session_state.selected_cams = list(st.session_state.pending_cams)
                st.session_state["_sync_camera_selector"] = True
                if st.session_state.focus_cam_id not in st.session_state.selected_cams:
                    st.session_state.focus_cam_id = st.session_state.selected_cams[0]
                st.toast(f"Đã áp dụng cấu hình mới ({len(st.session_state.selected_cams)} camera).")
                st.rerun()
        with p_col3:
            if st.button("✕ Hủy", key="btn_cancel_pending", use_container_width=True):
                st.session_state.pending_cams = list(st.session_state.selected_cams)
                st.session_state.cam_count_preset = (
                    len(st.session_state.selected_cams)
                    if len(st.session_state.selected_cams) in (1, 2, 4, 6, 9)
                    else 0
                )
                st.rerun()


def render_right_start_stop_bar() -> None:
    """Hiển thị 2 nút [ ▶ BẮT ĐẦU GIÁM SÁT ] và [ ■ DỪNG ] nằm góc trên bên phải đúng chuẩn ảnh mẫu V2."""
    render_html('<div style="height:6px;"></div>')
    act1, act2 = st.columns([1.48, 0.92])
    with act1:
        if st.button(
            "▶ Bắt đầu giám sát",
            key="btn_manual_start",
            type="primary",
            use_container_width=True,
        ):
            st.session_state.selected_cams = list(st.session_state.pending_cams)
            st.session_state["_sync_camera_selector"] = True
            res = cam_system.start_monitoring(st.session_state.selected_cams)
            if not res.get("assigned"):
                st.session_state.is_monitoring = False
                st.session_state.monitoring_started_ts = 0.0
                st.toast(
                    "⚠️ Chưa có camera nào được gán nguồn! Hãy chọn Camera đang hoạt động hoặc bấm [🎬 Test Cam File] để gắn video kiểm thử."
                )
            else:
                st.session_state.is_monitoring = True
                st.session_state.monitoring_started_ts = time.time()
                st.toast(
                    f"Đã khởi động giám sát: {len(res['connected'])}/{len(res['assigned'])} camera có nguồn đã kết nối."
                )
            st.rerun()
    with act2:
        if st.button(
            "■ Dừng giám sát",
            key="btn_manual_stop",
            type="secondary",
            use_container_width=True,
        ):
            st.session_state.is_monitoring = False
            st.session_state.monitoring_started_ts = 0.0
            st.session_state.pending_cams = list(st.session_state.selected_cams)
            cam_system.stop_monitoring()
            st.toast("Đã dừng giám sát. Tất cả camera trở về trạng thái STOPPED.")
            st.rerun()


# ==============================================================================
# 13. KHU VỰC C: CAMERA WORKSPACE (1, 2, 4, 6, 9 CAMERA | LƯỚI / FOCUS / LIST)
# ==============================================================================
def render_camera_workspace_grid(
    snaps: List[Dict[str, Any]],
    show_controls: bool = False,
    focused_id=None,
) -> None:
    """Render only the camera previews selected for this view."""
    if not snaps:
        st.info("Chưa có camera nào trong danh sách chọn.")
        return

    count = min(len(snaps), normalize_preview_layout_count(st.session_state.get("preview_layout_count")))
    visible_snaps = snaps[:count]
    columns_count = 1 if count <= 1 else (2 if count <= 4 else 3)
    image_slots = {}
    for row_start in range(0, count, columns_count):
        columns = st.columns(columns_count, gap="small")
        for column, snap in zip(columns, visible_snaps[row_start:row_start + columns_count]):
            with column:
                if _fast_grid:
                    cid = snap["cam_id"]
                    image_slots[cid] = st.empty()
                    if show_controls:
                        render_preview_controls_fragment(cid, "monitor")
                    continue
                if snap["cam_id"] == focused_id:
                    render_focused_image(focused_id)
                    if show_controls:
                        render_preview_controls_fragment(focused_id, "monitor")
                    continue
                render_camera_frame(
                    snap,
                    key_prefix="monitor" if show_controls else "preview",
                    compact=not show_controls,
                    show_controls=show_controls,
                )
    if image_slots:
        render_grid_images(image_slots)


# ==============================================================================
# 14. CỘT BÊN PHẢI: CẢNH BÁO KHẨN CẤP + SỰ KIỆN GẦN ĐÂY + BIỂU ĐỒ THEO GIỜ
# ==============================================================================
def render_alert_center_right() -> None:
    """Hiển thị cột phải chuẩn ảnh mẫu FIREWATCH V2:
    1. Thẻ CẢNH BÁO KHẨN CẤP (#ID, ảnh 16:9, badge CHÁY, thông tin camera/thời gian/độ tin cậy, nút Xác nhận & Bỏ qua).
    2. Danh sách Sự kiện gần đây (3 hàng tinh gọn).
    3. Biểu đồ sự kiện theo giờ (SVG đường cong phát sáng Cháy vs Khói).
    """
    db_summary = get_cached_event_summary(cam_system, cam_system.event_db.db_path)
    real_evs = list(db_summary["real_records"])
    unack_evs = [e for e in real_evs if e.get("status") in ("UNREAD", "RECEIVED")]

    if not real_evs:
        render_html(
            '<div class="fw-panel-card" style="padding:22px 16px; text-align:center;">'
            '<div style="font-size:16px; font-weight:700; color:#F1F5F9;">Chưa có cảnh báo</div>'
            '<div style="font-size:13px; color:#94A3B8; margin-top:5px;">'
            'Sự kiện mới sẽ xuất hiện tại đây khi camera phát hiện khói hoặc lửa.</div></div>'
        )
        return

    if unack_evs:
        hero = unack_evs[0]
        if st.session_state.get("last_unack_top_id") != hero["id"]:
            st.session_state.last_unack_top_id = hero["id"]
            st.session_state.hero_ack_state = None
    elif real_evs:
        hero = real_evs[0]
    h_id = int(hero["id"])
    h_cam_id = str(hero.get("camera_name") or "Chưa rõ camera").split()[0]
    h_cam_title = clean_camera_display_name(h_cam_id, h_cam_id)
    h_lbl_raw = str(hero.get("label") or "").upper()
    h_is_smoke = "SMOKE" in h_lbl_raw
    h_is_fire = "FIRE" in h_lbl_raw or "LỬA" in h_lbl_raw
    h_is_suspect = str(hero.get("alert_level", "")).upper() == "SUSPECT"
    h_icon = "💨" if h_is_smoke else ("🔥" if h_is_fire else "•")
    h_badge_txt = "💨 KHÓI" if h_is_smoke else ("🔥 CHÁY" if h_is_fire else "SỰ KIỆN")
    h_badge_col = "#F59E0B" if h_is_smoke or h_is_suspect else ("#F43F5E" if h_is_fire else "#64748B")
    h_badge_bg = f"{h_badge_col}33"
    h_conf = round(float(hero.get("confidence") or 0.0) * 100, 1)
    h_ts = format_display_timestamp(hero.get("event_confirmed_at") or hero.get("timestamp"))
    h_ai_status = _ai_confirmation_label(hero)
    h_operator_status = _operator_handling_label(hero)
    h_telegram_status = _telegram_api_ack_label(
        _telegram_delivery_details([h_id]).get(h_id)
    )
    h_location = _event_location(h_id)
    h_location_text = _event_location_text(h_location)
    h_maps_url = (h_location or {}).get("maps_url")
    h_severity_class = "suspect" if h_is_smoke or h_is_suspect else ("critical" if h_is_fire else "")
    h_heading = (
        "CẢNH BÁO NGHI NGỜ" if h_is_suspect else
        ("CẢNH BÁO KHÓI" if h_is_smoke else ("CẢNH BÁO CHÁY" if h_is_fire else "SỰ KIỆN CẦN XEM"))
    )
    h_b64 = load_image_b64(hero.get("image_path", ""))
    h_img_html = (
        f"""
        <div class="fw-alert-img-wrap" style="border-radius:6px; margin-bottom:8px;">
            <img class="fw-alert-img" style="height:190px; object-fit:cover;" src="data:image/jpeg;base64,{h_b64}" alt="Sự kiện #{h_id}" />
            <span class="fw-alert-badge-overlay" style="background:{h_badge_col}; border-radius:12px; padding:3px 10px;">{h_badge_txt}</span>
        </div>
        """
        if h_b64
        else '<div class="fw-alert-img-wrap" style="padding:36px 0; color:#94A3B8;">Không có ảnh bằng chứng</div>'
    )

    is_ack_already = (not unack_evs) and (st.session_state.get("hero_ack_state") is not None)
    ack_banner_html = ""
    if is_ack_already:
        ack_txt = (
            "✕ ĐÃ BỎ QUA — ĐÃ TẮT ÂM BÁO CÒI HÚ"
            if st.session_state.get("hero_ack_state") == "DISMISSED"
            else "✓ ĐÃ XÁC NHẬN — ĐÃ TẮT ÂM BÁO CÒI HÚ"
        )
        ack_banner_html = (
            f'<div style="margin-top:6px; background:rgba(16,185,129,0.18); border:1px solid rgba(16,185,129,0.50); '
            f'color:#34D399; border-radius:6px; padding:5px 10px; font-size:12px; font-weight:800; text-align:center;">'
            f'🔕 {ack_txt}</div>'
        )

    render_html(
        f"""
        <div class="fw-alert-hero {h_severity_class}" style="border-radius:10px; padding:12px 13px; margin-top:4px;">
            <div class="fw-alert-hero-top" style="color:#FFFFFF; font-size:16px; border-bottom:1px solid {h_badge_bg};">
                <span style="display:flex; align-items:center; gap:6px;">{h_heading}</span>
                <span style="background:{h_badge_bg}; border:1px solid {h_badge_col}; color:#F1F5F9; padding:1px 9px; border-radius:10px; font-family:monospace; font-size:12px;">#{int(h_id):03d}</span>
            </div>
            {h_img_html}
            <div style="font-size:14.5px; line-height:1.75; color:#F1F5F9; padding:0 2px;">
                <div style="font-weight:800; font-size:16px; color:#FFFFFF;">
                    {h_icon} {esc(h_cam_id)} – {esc(h_cam_title)}
                </div>
                <div style="color:#CBD5E1; font-size:12.5px;">
                    🕒 {esc(h_ts)}
                </div>
                <div style="color:#CBD5E1; font-size:12.5px;">{esc(h_ai_status)} · Tin cậy <b>{h_conf:.1f}%</b></div>
                <div style="color:#CBD5E1; font-size:12.5px;">{esc(h_operator_status)}</div>
                <div style="color:#CBD5E1; font-size:12px;">{esc(h_telegram_status)}</div>
                <div style="color:#CBD5E1; font-size:12px;">{esc(h_location_text)}</div>
                <div style="color:#94A3B8; font-size:11px;">GPS là vị trí camera đã cấu hình; với VIDEO_TEST, không phải vị trí thực tế của vụ cháy trong video.</div>
                {f'<div><a href="{esc(h_maps_url)}" target="_blank" rel="noopener">Mở vị trí camera trên Google Maps</a></div>' if h_maps_url else ''}
            </div>
            {ack_banner_html}
        </div>
        """
    )

    render_incident_actions(hero, "hero")

    # 2. Khối Sự kiện gần đây (3 dòng chuẩn ảnh mẫu V2)
    recent_items: List[Dict[str, Any]] = []
    for ev in real_evs[:3]:
        lbl_u = str(ev.get("label") or "").upper()
        ts_only = format_display_timestamp(ev.get("event_confirmed_at") or ev.get("timestamp"))
        c_id = str(ev.get("camera_name") or "Không rõ camera").split()[0]
        b64_t = load_image_b64(ev.get("image_path", ""))
        if "SMOKE" in lbl_u:
            recent_items.append({"b64": b64_t, "icon": "💨", "col": "#F59E0B", "txt": f"Khói | {c_id}", "time": ts_only})
        elif "FIRE" in lbl_u:
            recent_items.append({"b64": b64_t, "icon": "🔥", "col": "#EF4444", "txt": f"Cháy | {c_id}", "time": ts_only})
        else:
            recent_items.append({"b64": b64_t, "icon": "•", "col": "#94A3B8", "txt": f"Sự kiện | {c_id}", "time": ts_only})

    rows_html_list: List[str] = []
    for item in recent_items[:3]:
        img_tag = (
            f'<img src="data:image/jpeg;base64,{item["b64"]}" style="width:58px; height:36px; object-fit:cover; border-radius:4px; border:1px solid #2A3448; display:block;" />'
            if item["b64"]
            else '<div style="width:58px; height:36px; background:#0E131D; border-radius:4px;"></div>'
        )
        rows_html_list.append(
            f"""
            <div style="display:flex; align-items:center; justify-content:space-between; padding:6px 8px; background:#161C28; border:1px solid #232C3D; border-radius:6px; margin-bottom:5px;">
                <div style="display:flex; align-items:center; gap:10px;">
                    {img_tag}
                    <span style="font-size:12.5px; font-weight:700; color:#F8FAFC;">
                        <span style="color:{item['col']};">{item['icon']}</span> {esc(item['txt'])}
                    </span>
                </div>
                <span style="font-family:monospace; font-size:12px; color:#94A3B8;">{esc(item['time'])}</span>
            </div>
            """
        )

    render_html(
        f"""
        <div class="fw-panel-card" style="margin-top:8px; padding:9px 12px;">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:7px;">
                <span style="font-size:13px; font-weight:800; color:#F8FAFC; border-left:3px solid #EF4444; padding-left:7px;">Sự kiện gần đây</span>
                <span style="font-size:11.5px; color:#CBD5E1;">Xem tất cả →</span>
            </div>
            {''.join(rows_html_list)}
        </div>
        """
    )



# ==============================================================================
# 15. PHẦN 6: KHU VỰC THỐNG KÊ TỔNG QUAN & LỊCH SỬ SỰ KIỆN NẰM DƯỚI LƯỚI CAMERA
# ==============================================================================
def render_bottom_statistics_and_history() -> None:
    """Hiển thị 2 khối nằm ngay dưới lưới camera bên trái chuẩn ảnh thiết kế FIREWATCH V2:
    1. Thống kê tổng quan (5 thẻ dọc: Tổng camera, Đang hoạt động, Mất kết nối, Cảnh báo cháy, Cảnh báo khói).
    2. Lịch sử sự kiện (gần đây) (Bảng 5 cột).
    """
    db_summary = get_cached_event_summary(cam_system, cam_system.event_db.db_path)
    sys_metrics = cam_system.get_system_metrics()
    running_cams_count = sys_metrics["connected_count"]
    stopped_cams_count = max(0, total_configured_cams - running_cams_count)
    b1, b2 = st.columns([1.06, 1.34])

    with b1:
        render_html(
            f"""
            <div class="fw-panel-card" style="padding:10px 12px;">
                <div class="fw-panel-title" style="margin-bottom:8px;">
                    <span style="display:flex; align-items:center; gap:6px;"><span style="color:#F97316;">🔥</span> Thống kê tổng quan</span>
                    <span style="color:#64748B; font-size:11px;">✕</span>
                </div>
                <div style="display:grid; grid-template-columns:repeat(5, 1fr); gap:7px; text-align:center;">
                    <div style="background:linear-gradient(180deg, rgba(37,99,235,0.16) 0%, #141924 100%); border:1px solid rgba(59,130,246,0.45); border-radius:8px; padding:10px 4px;">
                        <div style="width:32px; height:28px; margin:0 auto 6px auto; border-radius:6px; background:rgba(59,130,246,0.22); display:flex; align-items:center; justify-content:center; font-size:15px;">📹</div>
                        <div style="font-size:20px; font-weight:900; color:#FFFFFF; line-height:1.1;">{total_configured_cams}</div>
                        <div style="font-size:10.5px; color:#CBD5E1; margin-top:4px;">Tổng camera</div>
                    </div>
                    <div style="background:linear-gradient(180deg, rgba(16,185,129,0.16) 0%, #141924 100%); border:1px solid rgba(16,185,129,0.45); border-radius:8px; padding:10px 4px;">
                        <div style="width:32px; height:28px; margin:0 auto 6px auto; border-radius:6px; background:rgba(16,185,129,0.22); display:flex; align-items:center; justify-content:center; font-size:15px;">🟢</div>
                        <div style="font-size:20px; font-weight:900; color:#10B981; line-height:1.1;">{running_cams_count}</div>
                        <div style="font-size:10.5px; color:#CBD5E1; margin-top:4px;">Đang hoạt động</div>
                    </div>
                    <div style="background:linear-gradient(180deg, rgba(239,68,68,0.16) 0%, #141924 100%); border:1px solid rgba(239,68,68,0.45); border-radius:8px; padding:10px 4px;">
                        <div style="width:32px; height:28px; margin:0 auto 6px auto; border-radius:6px; background:rgba(239,68,68,0.22); display:flex; align-items:center; justify-content:center; font-size:15px;">🚫</div>
                        <div style="font-size:20px; font-weight:900; color:#FFFFFF; line-height:1.1;">{stopped_cams_count}</div>
                        <div style="font-size:10.5px; color:#CBD5E1; margin-top:4px;">Mất kết nối</div>
                    </div>
                    <div style="background:linear-gradient(180deg, rgba(249,115,22,0.16) 0%, #141924 100%); border:1px solid rgba(249,115,22,0.45); border-radius:8px; padding:10px 4px;">
                        <div style="width:32px; height:28px; margin:0 auto 6px auto; border-radius:6px; background:rgba(249,115,22,0.22); display:flex; align-items:center; justify-content:center; font-size:15px;">🔥</div>
                        <div style="font-size:20px; font-weight:900; color:#FFFFFF; line-height:1.1;">{sys_metrics['fire_cam_count']}</div>
                        <div style="font-size:10.5px; color:#CBD5E1; margin-top:4px;">Cảnh báo cháy</div>
                    </div>
                    <div style="background:linear-gradient(180deg, rgba(234,179,8,0.16) 0%, #141924 100%); border:1px solid rgba(234,179,8,0.45); border-radius:8px; padding:10px 4px;">
                        <div style="width:32px; height:28px; margin:0 auto 6px auto; border-radius:6px; background:rgba(234,179,8,0.22); display:flex; align-items:center; justify-content:center; font-size:15px;">💨</div>
                        <div style="font-size:20px; font-weight:900; color:#FFFFFF; line-height:1.1;">{sys_metrics['suspect_cam_count']}</div>
                        <div style="font-size:10.5px; color:#CBD5E1; margin-top:4px;">Cảnh báo khói</div>
                    </div>
                </div>
            </div>
            """
        )

    with b2:
        recent_rows: List[str] = []
        for r in db_summary["real_records"][:2]:
            ts_short = format_display_timestamp(r.get("event_confirmed_at") or r.get("timestamp"))
            c_id = str(r.get("camera_name") or "Không rõ camera").split()[0]
            confidence = r.get("confidence")
            conf_label = f"{round(float(confidence) * 100, 1):.1f}%" if confidence is not None else "—"
            type_label, proc_label, proc_color = classify_event_category(r)
            type_html = f'<span style="color:{proc_color}; font-weight:700;">{esc(type_label)}</span>'
            stt_badge = f'<span style="color:{proc_color}; font-weight:700;">{esc(proc_label)}</span>'
            recent_rows.append(
                f"""
                <tr style="border-bottom:1px solid #1E2534;">
                    <td style="padding:7px 6px; font-family:monospace; color:#CBD5E1;">{esc(ts_short)}</td>
                    <td style="padding:7px 6px; font-weight:700; color:#F8FAFC;">{esc(c_id)}</td>
                    <td style="padding:7px 6px;">{type_html}</td>
                    <td style="padding:7px 6px;">{stt_badge}</td>
                    <td style="padding:7px 6px; font-family:monospace; text-align:right; color:#F1F5F9; font-weight:700;">{conf_label}</td>
                </tr>
                """
            )

        if not recent_rows:
            render_html(
                '<div class="fw-panel-card" style="padding:22px 16px; text-align:center;">'
                '<div style="font-weight:700; color:#F1F5F9;">Chưa có sự kiện</div>'
                '<div style="font-size:13px; color:#94A3B8; margin-top:4px;">'
                'Lịch sử sẽ xuất hiện tại đây sau khi hệ thống ghi nhận sự kiện.</div></div>'
            )
            return

        render_html(
            f"""
            <div class="fw-panel-card" style="padding:10px 14px;">
                <div class="fw-panel-title" style="margin-bottom:8px;">
                    <span style="border-left:3px solid #E2E8F0; padding-left:7px;">Lịch sử sự kiện (gần đây)</span>
                    <span style="color:#64748B; font-size:11px;">✕</span>
                </div>
                <table style="width:100%; border-collapse:collapse; font-size:12.5px;">
                    <thead>
                        <tr style="border-bottom:1px solid #262F40; color:#94A3B8; text-align:left;">
                            <th style="padding:4px 6px;">Thời gian</th>
                            <th style="padding:4px 6px;">Camera</th>
                            <th style="padding:4px 6px;">Loại</th>
                            <th style="padding:4px 6px;">Trạng thái</th>
                            <th style="padding:4px 6px; text-align:right;">Độ tin cậy</th>
                        </tr>
                    </thead>
                    <tbody>
                        {''.join(recent_rows[:3])}
                    </tbody>
                </table>
            </div>
            """
        )


# ==============================================================================
# 16. THÀNH PHẦN GIAO DIỆN V3
# ==============================================================================
def _camera_has_source(config: Any) -> bool:
    return config.source_type != "UNASSIGNED" and (
        config.source_type == "WEBCAM" or bool(str(config.source).strip())
    )


def _running_camera_ids() -> List[str]:
    return [cid for cid, worker in cam_system.workers.items() if worker.running]


def _telegram_delivery_states(event_ids: List[int]) -> Dict[int, str]:
    details = _telegram_delivery_details(event_ids)
    return {
        event_id: _telegram_delivery_label_vi(
            item["status"] if not item.get("error_category")
            else f"{item['status']} ({item['error_category']})"
        )
        for event_id, item in details.items()
    }


def _telegram_delivery_details(event_ids: List[int]) -> Dict[int, Dict[str, Any]]:
    if not event_ids:
        return {}
    placeholders = ",".join("?" for _ in event_ids)
    try:
        with cam_system.telegram_alerts._connection() as conn:
            rows = conn.execute(
                "SELECT event_id,status,error_category,telegram_acknowledged_at FROM alert_deliveries "
                f"WHERE channel='telegram' AND event_id IN ({placeholders})",
                tuple(event_ids),
            ).fetchall()
            rows += conn.execute(
                "SELECT incident,status,'',NULL FROM fw_outbox WHERE channel='telegram' "
                f"AND incident IN ({placeholders}) AND NOT EXISTS (SELECT 1 FROM alert_deliveries d "
                "WHERE d.event_id=fw_outbox.incident AND d.channel='telegram')",
                tuple(event_ids),
            ).fetchall()
        return {
            int(event_id): {
                "status": str(status or ""),
                "error_category": str(category or ""),
                "telegram_acknowledged_at": acknowledged_at,
            }
            for event_id, status, category, acknowledged_at in rows
        }
    except Exception:
        return {}


def _event_location(event_id: int) -> Optional[Dict[str, Any]]:
    """Read the immutable location captured for this event; never substitute live GPS."""
    try:
        return cam_system.notification_manager.queue.get_event_location(int(event_id))
    except Exception:
        return None


def _event_location_text(location: Optional[Dict[str, Any]]) -> str:
    if not location:
        return "Vị trí camera chưa được lưu tại thời điểm sự kiện"
    parts = [str(location.get("location_name") or "").strip(), str(location.get("address") or "").strip()]
    if location.get("latitude") is not None and location.get("longitude") is not None:
        parts.append(f"{float(location['latitude']):.6f}, {float(location['longitude']):.6f}")
    details = " · ".join(part for part in parts if part)
    if not details:
        return "Vị trí camera chưa được lưu tại thời điểm sự kiện"
    return f"Vị trí camera đã cấu hình: {details}"


def _telegram_api_ack_label(detail: Optional[Dict[str, Any]]) -> str:
    if not detail:
        return "Telegram API: Chưa có bản ghi giao nhận"
    status = str(detail.get("status") or "")
    reasons = {
        "SIMULATED": "Chế độ tại trạm khi phát hiện, không gửi tin thật",
        "HELD": "Tạm giữ vì chưa có phê duyệt vận hành",
        "DISABLED": "Camera chưa bật gửi Telegram",
        "UNAVAILABLE": "Kênh chưa sẵn sàng, kiểm tra kết nối Telegram",
        "EXPIRED": "Đã hết hạn gửi",
    }
    if status in reasons:
        return "Telegram · " + reasons[status]
    category = str(detail.get("error_category") or "")
    delivery = _telegram_delivery_label_vi(
        status if not category else f"{status} ({category})"
    )
    acknowledged_at = detail.get("telegram_acknowledged_at")
    if acknowledged_at:
        return f"Telegram API: Đã xác nhận · {format_display_timestamp(acknowledged_at)}"
    return f"Telegram API: Chưa xác nhận · {delivery or 'Chưa rõ trạng thái'}"


def render_recent_alerts(limit: int = 3) -> None:
    """Compact overview list using only stored event and location snapshots."""
    try:
        _, cards = _overview_snapshot(cam_system.event_db, cam_system.event_db.db_path)
    except sqlite3.Error:
        st.warning("Chưa đọc được cảnh báo gần đây. Đang thử lại.")
        return
    limit = min(max(int(limit), 0), 3)
    events = cards[:limit]
    render_html('<div class="fw3-section-title">Cảnh báo gần đây</div>')
    if not events:
        render_html(
            '<div class="fw3-empty"><b>Chưa có sự kiện</b><br>'
            '<span class="fw3-alert-meta">Sự kiện thực tế mới sẽ xuất hiện tại đây khi được ghi nhận.</span></div>'
        )
        return

    for event in events:
        event_id = int(event["id"])
        label = str(event.get("label") or "").upper()
        is_smoke = "SMOKE" in label or "KHÓI" in label
        event_type = "KHÓI (SMOKE)" if is_smoke else "CHÁY (FIRE)"
        accent = "#F59E0B" if is_smoke else "#EF4444"
        camera_id = str(event.get("camera_name") or "Chưa rõ camera").split()[0]
        worker = cam_system.workers.get(camera_id)
        camera_name = clean_camera_display_name(camera_id, event.get("zone_name") or (worker.config.name if worker else camera_id))
        image_b64 = load_image_b64(event.get("image_path", ""), thumbnail=True)
        with st.container(border=True):
            thumb = (
                f'<img src="data:image/jpeg;base64,{image_b64}" alt="Ảnh sự kiện #{event_id}" />'
                if image_b64 else '<span>Không có ảnh</span>'
            )
            render_html(
                f"""
                <div class="fw-event">
                  <div class="fw-evidence">{thumb}</div>
                  <div>
                    <div class="fw3-alert-title" style="color:{accent};">{event_type} · #{event["incident_id"]}</div>
                    <div class="fw3-alert-meta">{esc(camera_id)} · {esc(camera_name)}</div>
                    <div class="fw3-alert-meta">{esc(format_display_timestamp(event.get('event_confirmed_at') or event.get('timestamp')))}</div>
                    <div class="fw3-alert-meta">{event["sightings"]} lần · {esc(_operator_handling_label(event))}</div>
                  </div>
                </div>
                """
            )
            if st.button("Xem chi tiết", key=f"fw3_recent_detail_{event_id}", use_container_width=True):
                st.session_state.modal_event_id = event_id
                st.rerun()


@st.fragment(run_every=2.0)
def render_summary_cards() -> None:
    check_access("admin", "manager")
    live_metrics = cam_system.get_system_metrics()
    try:
        pending, _ = _overview_snapshot(cam_system.event_db, cam_system.event_db.db_path)
        pending_label = f"{pending:,}".replace(",", ".")
    except sqlite3.Error:
        pending, pending_label = None, "Đang thử lại"
    live_running_count = live_metrics["connected_count"]
    telegram = _telegram_summary(cam_system)
    tg_state = str(telegram.get("state") or "NOT CONFIGURED")
    tg_labels = {
        "ENABLED": ("Đang bật", "#22C55E"),
        "ERROR": ("Có lỗi", "#EF4444"),
        "BACKEND UNAVAILABLE": ("Mất kết nối", "#EF4444"),
        "DISABLED": ("Đang tắt", "#F59E0B"),
        "WAITING TEST": ("Chờ kiểm tra", "#F59E0B"),
        "NOT CONFIGURED": ("Chưa cấu hình", "#94A3B8"),
    }
    tg_text, tg_color = tg_labels.get(
        tg_state, (TELEGRAM_STATE_LABELS_VI.get(tg_state, tg_state), "#94A3B8")
    )
    telegram_note = f"{telegram.get('pending') or 0} chờ gửi · {telegram.get('failed') or 0} lỗi gửi"
    error_count = int(live_metrics.get("error_count") or 0)
    cards = [
        ("Camera kết nối", f"{live_running_count} / {live_metrics['total_cameras']}", "Đã kết nối / tổng số", "#38BDF8"),
        ("Sự cố chờ xử lý", pending_label, "Trong lịch sử gần đây", "#FBBF24" if pending else "#CBD5E1"),
        ("Camera lỗi kết nối", str(error_count), f"{live_metrics['reconnecting_count']} đang kết nối lại", "#FB7185" if error_count else "#CBD5E1"),
        ("Thông báo Telegram", tg_text, telegram_note, tg_color),
    ]
    tiles = "".join(
        f'<div class="fw3-stat-card" style="--accent:{color}">'
        f'<div class="fw3-stat-label">{esc(label)}</div>'
        f'<div class="fw3-stat-value">{esc(value)}</div>'
        f'<div class="fw3-stat-note">{esc(note)}</div></div>'
        for label, value, note, color in cards
    )
    render_html(f'<div class="fw-stats">{tiles}</div>')


def _queue_preview_camera_selection(camera_ids: List[str]) -> None:
    """Apply selection changes on the next run, before the keyed multiselect exists."""
    st.session_state["_pending_preview_cams"] = list(dict.fromkeys(camera_ids))


def render_preview_controls() -> None:
    pending_preview_cams = st.session_state.pop("_pending_preview_cams", None)
    if pending_preview_cams is not None:
        st.session_state["preview_cams"] = [
            camera_id for camera_id in pending_preview_cams if camera_id in all_cam_ids
        ]
    c_layout, c_cameras = st.columns([0.75, 2.25])
    with c_layout:
        layout_count = normalize_preview_layout_count(st.session_state.get("preview_layout_count"))
        if st.session_state.get("preview_layout_count") != layout_count:
            st.session_state.preview_layout_count = layout_count
        segmented_control = getattr(st, "segmented_control", None)
        if segmented_control is not None:
            segmented_control(
                "Bố cục xem",
                options=list(PREVIEW_LAYOUTS),
                key="preview_layout_count",
                format_func=lambda count: str(count),
                label_visibility="visible",
                width="stretch",
            )
        else:
            st.radio(
                "Bố cục xem",
                options=list(PREVIEW_LAYOUTS),
                horizontal=True,
                key="preview_layout_count",
                format_func=lambda count: str(count),
            )
    with c_cameras:
        selected = st.multiselect(
            "Camera hiển thị",
            options=all_cam_ids,
            format_func=lambda cid: cid,
            key="preview_cams",
            placeholder="Chọn các camera cần xem",
        )
        if not selected:
            st.caption("Chưa chọn camera để hiển thị. Camera đang chạy vẫn tiếp tục giám sát nền.")


def render_operational_controls(prefix: str, show_monitor_link: bool = False) -> None:
    if not is_admin:
        return
    enabled_configured = [
        cfg.cam_id for cfg in cam_system.camera_configs
        if cfg.enabled and _camera_has_source(cfg) and not cam_system.workers[cfg.cam_id].running
    ]
    running_ids = _running_camera_ids()
    if show_monitor_link:
        left, right, info, monitor_link = st.columns([1.05, 0.9, 1.55, 0.9])
    else:
        left, right, info = st.columns([1.05, 1.0, 2.0])
    with left:
        if st.button(
            "▶  Bắt đầu giám sát",
            key=f"{prefix}_start_all",
            type="primary",
            use_container_width=True,
            disabled=not enabled_configured,
        ):
            result = cam_system.start_monitoring(enabled_configured)
            if result.get("assigned"):
                st.session_state.is_monitoring = True
                st.session_state.monitoring_started_ts = time.time()
                st.toast(f"Đã gửi yêu cầu kết nối {len(result['assigned'])} camera.")
            else:
                st.warning("Chưa có camera bật với nguồn hợp lệ.")
            st.rerun()
    with right:
        if st.button(
            "■  Dừng giám sát",
            key=f"{prefix}_stop_all",
            use_container_width=True,
            disabled=not running_ids,
        ):
            cam_system.stop_monitoring()
            st.session_state.is_monitoring = False
            st.session_state.monitoring_started_ts = 0.0
            st.toast("Đã dừng các camera đang chạy.")
            st.rerun()
    with info:
        if show_monitor_link:
            hint = (f"{len(running_ids)} camera đang chạy. Ẩn camera vẫn duy trì giám sát."
                    if running_ids else "Chọn Bắt đầu để kết nối các camera đã bật và có nguồn.")
            render_html(f'<div class="fw-hint">{hint}</div>')
        elif running_ids:
            st.caption(f"Đang chạy {len(running_ids)} camera · Ẩn khỏi lưới không làm dừng giám sát.")
        else:
            st.caption("Camera chỉ kết nối sau khi bạn chọn Bắt đầu hoặc Kết nối riêng.")
    if show_monitor_link:
        with monitor_link:
            st.button("Mở camera", key=f"{prefix}_open_monitor", use_container_width=True,
                      on_click=_navigate, args=("Giám sát camera",))


def render_camera_location_editor(camera_id: str) -> None:
    """Per-camera GPS editor using explicit verification and immutable event snapshots."""
    from src.notifications import CameraLocation

    queue = cam_system.notification_manager.queue
    existing = next((loc for loc in queue.locations() if loc["camera_id"] == camera_id), {})
    drafts = st.session_state.setdefault("camera_location_drafts", {})
    draft = drafts.setdefault(camera_id, dict(existing))
    widget_defaults = {
        "name": draft.get("location_name", ""),
        "address": draft.get("address", ""),
        "latitude": "" if draft.get("latitude") is None else str(draft.get("latitude")),
        "longitude": "" if draft.get("longitude") is None else str(draft.get("longitude")),
        "accuracy": draft.get("accuracy_meters"),
    }
    widget_keys = {
        name: f"camera_location_{name}_{camera_id}" for name in widget_defaults
    }
    if st.session_state.pop(f"camera_location_reset_confirmation_{camera_id}", False):
        st.session_state[f"camera_location_verify_{camera_id}"] = False
        st.session_state[f"camera_location_zero_zero_{camera_id}"] = False
    for name, key in widget_keys.items():
        if key not in st.session_state:
            st.session_state[key] = widget_defaults[name]

    def parse_coordinate(value: Any) -> Optional[float]:
        if value is None or not str(value).strip():
            return None
        return float(value)

    try:
        map_lat = parse_coordinate(st.session_state[widget_keys["latitude"]])
        map_lon = parse_coordinate(st.session_state[widget_keys["longitude"]])
    except (TypeError, ValueError):
        map_lat, map_lon = None, None
    try:
        from src.camera_location_component import render_camera_location_map

        component_value = render_camera_location_map(
            map_lat,
            map_lon,
            st.session_state[widget_keys["name"]],
            key=f"camera_location_map_{camera_id}",
        )
    except Exception as exc:
        component_value = None
        st.warning(f"Không tải được bản đồ tương tác ({type(exc).__name__}). Có thể nhập tọa độ thủ công.")

    if isinstance(component_value, dict) and component_value.get("action") == "location_changed":
        new_lat = component_value.get("latitude")
        new_lon = component_value.get("longitude")
        new_source = component_value.get("location_source")
        if (new_lat, new_lon, new_source) != (
            draft.get("latitude"), draft.get("longitude"), draft.get("location_source")
        ):
            draft.update({
                "latitude": new_lat,
                "longitude": new_lon,
                "accuracy_meters": component_value.get("accuracy_meters"),
                "location_source": new_source,
                "location_verified": False,
            })
            st.session_state[widget_keys["latitude"]] = str(new_lat)
            st.session_state[widget_keys["longitude"]] = str(new_lon)
            st.session_state[widget_keys["accuracy"]] = component_value.get("accuracy_meters")
            drafts[camera_id] = draft
            st.rerun()

    cfg = cam_system.workers[camera_id].config
    if cfg.source_type == "VIDEO_TEST":
        st.info("Vị trí này mô tả camera đã cấu hình; không khẳng định vị trí xảy ra sự kiện trong video thử nghiệm.")
    st.caption("Vị trí trình duyệt là vị trí thiết bị đang mở Dashboard, không tự động là vị trí camera RTSP.")
    if draft != existing and any(k in draft for k in ("latitude", "longitude", "address")):
        st.warning("Bản nháp chưa được lưu. Thay đổi tọa độ sẽ bỏ trạng thái xác minh cho tới khi bạn xác nhận lại.")
    elif existing and existing.get("location_verified"):
        st.success(f"Vị trí đã xác minh · {existing.get('verified_at') or 'đã lưu'}")
    elif existing and (existing.get("latitude") is not None or existing.get("address")):
        st.warning("Vị trí đã lưu nhưng chưa được xác minh.")
    else:
        st.info("Chưa cấu hình vị trí cho camera này.")

    with st.form(f"camera_location_form_{camera_id}"):
        left, right = st.columns(2)
        with left:
            loc_name = st.text_input("Tên khu vực", key=widget_keys["name"])
            address = st.text_input("Địa chỉ", key=widget_keys["address"])
            lat_text = st.text_input("Vĩ độ", key=widget_keys["latitude"], placeholder="Chưa nhập")
        with right:
            lon_text = st.text_input("Kinh độ", key=widget_keys["longitude"], placeholder="Chưa nhập")
            accuracy = st.session_state[widget_keys["accuracy"]]
            st.text_input(
                "Sai số định vị",
                value=f"{float(accuracy):.1f} m" if accuracy is not None else "Chưa có",
                disabled=True,
            )
            source = str(draft.get("location_source") or "MANUAL_COORDINATES").upper()
            source_labels = {
                "BROWSER_GEOLOCATION": "Vị trí trình duyệt",
                "MAP_SELECTION": "Chọn trên bản đồ",
                "MANUAL_COORDINATES": "Tọa độ nhập thủ công",
                "MANUAL_ADDRESS": "Địa chỉ nhập thủ công",
            }
            st.text_input("Nguồn vị trí", value=source_labels.get(source, source), disabled=True)
        confirm_verified = st.checkbox(
            "Tôi đã đối chiếu và xác nhận vị trí này đúng với camera",
            key=f"camera_location_verify_{camera_id}",
        )
        zero_zero = st.checkbox(
            "Xác nhận tọa độ 0, 0 là vị trí có chủ đích",
            key=f"camera_location_zero_zero_{camera_id}",
        )
        submitted = st.form_submit_button("Lưu vị trí camera", type="primary")

    if submitted:
        try:
            lat, lon = parse_coordinate(lat_text), parse_coordinate(lon_text)
            geographic_changed = (address.strip(), lat, lon) != (
                existing.get("address", ""), existing.get("latitude"), existing.get("longitude")
            )
            verified = bool(confirm_verified or (existing.get("location_verified") and not geographic_changed))
            if lat is None and lon is None and address.strip():
                source = "MANUAL_ADDRESS"
            elif lat is not None and lon is not None and (
                lat != draft.get("latitude") or lon != draft.get("longitude")
            ):
                source = "MANUAL_COORDINATES"
            item = CameraLocation(
                camera_id,
                loc_name,
                address,
                lat,
                lon,
                verified,
                accuracy if source == "BROWSER_GEOLOCATION" else None,
                source,
                zero_zero_confirmed=zero_zero,
            )
            payload = {
                "location_name": item.location_name,
                "address": item.address,
                "latitude": item.latitude,
                "longitude": item.longitude,
                "accuracy_meters": item.accuracy_meters,
                "location_source": item.location_source,
                "location_verified": item.location_verified,
                "zero_zero_confirmed": zero_zero,
            }
            try:
                _telegram_api_request(f"/api/cameras/{camera_id}/location", payload, method="PUT")
            except Exception:
                queue.set_location(item)
            drafts.pop(camera_id, None)
            st.session_state[f"camera_location_reset_confirmation_{camera_id}"] = True
            st.success("Đã lưu vị trí camera.")
            st.rerun()
        except (TypeError, ValueError) as exc:
            st.error(f"Không lưu được vị trí: {exc}")

    saved = next((loc for loc in queue.locations() if loc["camera_id"] == camera_id), {})
    maps_url = saved.get("maps_url")
    if not maps_url and saved.get("latitude") is not None and saved.get("longitude") is not None:
        maps_url = (
            "https://www.google.com/maps/search/?api=1&query="
            f"{float(saved['latitude']):.6f},{float(saved['longitude']):.6f}"
        )
    if not maps_url and saved.get("address"):
        maps_url = "https://www.google.com/maps/search/?api=1&query=" + quote_plus(str(saved["address"]))
    if maps_url:
        st.link_button("Mở vị trí camera trên Google Maps", maps_url)


def render_webpush_settings() -> None:
    manager = cam_system.notification_manager
    with manager.queue.connect() as conn:
        subscriptions = int(conn.execute(
            "SELECT COUNT(*) FROM push_subscriptions WHERE active=1"
        ).fetchone()[0])
    status_cols = st.columns(3)
    status_cols[0].metric("Web Push", "Đang bật" if manager.enabled else "Đang tắt")
    status_cols[1].metric("VAPID", "Đã cấu hình" if manager.webpush.configured else "Chưa cấu hình")
    status_cols[2].metric("Thiết bị đăng ký", subscriptions)
    st.caption("Web Push là kênh tùy chọn, hoạt động độc lập với Telegram.")
    if manager.webpush.configured:
        public_origin = os.getenv("FIREWATCH_PUSH_PUBLIC_ORIGIN", "").rstrip("/")
        if public_origin:
            st.link_button("Đăng ký thiết bị này", public_origin + "/notifications/subscribe")
        else:
            st.info("Cần FIREWATCH_PUSH_PUBLIC_ORIGIN dùng HTTPS chung với API để đăng ký thiết bị.")
        enabled = st.checkbox(
            "Bật thông báo sự kiện qua Web Push",
            value=manager.enabled,
            key="webpush_enabled_toggle_v3",
        )
        if enabled != manager.enabled:
            try:
                manager.set_enabled(enabled)
                st.success("Đã cập nhật cài đặt Web Push.")
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))
        if st.button("Gửi thông báo kiểm tra", disabled=subscriptions == 0, key="webpush_test_v3"):
            try:
                result = _telegram_api_request("/api/notifications/test")
                st.info(
                    "Push service đã nhận yêu cầu cho {} thiết bị; việc này chưa xác nhận "
                    "thông báo đã hiển thị trên thiết bị.".format(result.get("accepted_subscriptions", 0))
                )
            except Exception as exc:
                st.error("Không gửi được thông báo kiểm tra: " + str(exc))
    with st.expander("Biến môi trường Web Push", expanded=False):
        st.code(
            "WEB_PUSH_ENABLED=false\nFIREWATCH_VAPID_PUBLIC_KEY=<public key>\n"
            "FIREWATCH_VAPID_PRIVATE_KEY=<private key>\n"
            "FIREWATCH_VAPID_SUBJECT=mailto:admin@example.com\n"
            "FIREWATCH_PUSH_PUBLIC_ORIGIN=https://firewatch.example.com",
            language="text",
        )
    with st.expander("Lịch sử giao Web Push", expanded=False):
        jobs = manager.queue.history(100)
        if jobs:
            st.dataframe(pd.DataFrame(jobs), use_container_width=True, hide_index=True)
            st.caption("Push service nhận yêu cầu không đồng nghĩa thiết bị đã hiển thị thông báo.")
        else:
            st.info("Chưa có thông báo Web Push.")


@st.fragment(run_every=2.0)
def render_overview_camera_table() -> None:
    """Show current backend camera state without embedding or starting video feeds."""
    check_access("admin", "manager")
    try:
        location_by_camera = {
            item["camera_id"]: item for item in cam_system.notification_manager.queue.locations()
        }
    except Exception:
        location_by_camera = {}

    rows = []
    for config in cam_system.camera_configs:
        worker = cam_system.workers.get(config.cam_id)
        if worker is None:
            continue
        snapshot = worker.get_snapshot()
        _, status_label, status_class = get_camera_lifecycle_info(
            snapshot, bool(worker.running)
        )
        if config.source_type == "UNASSIGNED":
            status_label, status_class = "Chưa gán nguồn", "fw-pill-stopped"
        elif not config.enabled:
            status_label, status_class = "Đã tắt", "fw-pill-stopped"

        location = location_by_camera.get(config.cam_id, {})
        area = str(location.get("location_name") or location.get("address") or "Chưa cấu hình")
        if config.source_type == "VIDEO_TEST":
            source_label = "Video kiểm thử"
        elif config.source_type == "WEBCAM":
            source_label = f"Webcam {config.webcam_index}"
        elif config.source_type == "IP_CAMERA":
            source_label = "RTSP"
        elif config.source_type == "DROIDCAM":
            source_label = "DroidCam Wi-Fi"
        else:
            source_label = "Chưa gán"
        rows.append(
            "<tr>"
            f'<td><span class="fw-camera-name">{esc(config.cam_id)} · {esc(config.zone_name)}</span></td>'
            f'<td>{esc(area)}</td>'
            f'<td><span class="fw-table-muted">{esc(source_label)}</span></td>'
            f'<td><span class="fw-pill {esc(status_class)}">{esc(status_label)}</span></td>'
            f'<td><span class="fw-table-muted">{"Bật" if config.telegram_enabled else "Tắt"}</span></td>'
            "</tr>"
        )

    if not rows:
        render_html('<div class="fw3-empty">Chưa có camera được cấu hình.</div>')
        return

    render_html(
        '<div class="fw-table-scroll" tabindex="0" aria-label="Trạng thái camera"><table class="fw-overview-table"><thead><tr>'
        '<th>Camera</th><th>Khu vực</th><th>Nguồn</th><th>Kết nối</th><th>Telegram</th>'
        '</tr></thead><tbody>' + "".join(rows) + '</tbody></table></div>'
    )


def render_overview_event_timeline() -> None:
    """Plot actual FIRE/SMOKE events recorded in SQLite during the previous 24 hours."""
    end = int(time.time() // 3600) + 1
    try:
        totals = cam_system.event_db.hourly_events(end - 24, end)
    except sqlite3.Error:
        st.warning("Chưa tải được thống kê 24 giờ. Vui lòng thử lại.")
        return
    if not any(map(sum, totals.values())):
        st.info("Không có sự kiện FIRE/SMOKE trong 24 giờ gần nhất.")
        return

    import plotly.graph_objects as go
    hours = pd.to_datetime(range(end - 24, end), unit="h", utc=True).tz_convert("Asia/Ho_Chi_Minh")
    counts = pd.DataFrame(totals, index=hours)
    figure = go.Figure()
    figure.add_bar(name="FIRE", x=counts.index, y=counts["FIRE"], marker_color="#EF4444")
    figure.add_bar(name="SMOKE", x=counts.index, y=counts["SMOKE"], marker_color="#38BDF8")
    figure.update_layout(
        barmode="stack", height=248, margin=dict(l=8, r=8, t=8, b=8),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#CBD5E1", size=12),
        legend=dict(orientation="h", y=1.12, x=0, bgcolor="rgba(0,0,0,0)"),
        xaxis=dict(title=None, showgrid=False, tickformat="%H:%M", nticks=8, color="#94A3B8"),
        # One SVG label per event can freeze the browser during a large spike.
        yaxis=dict(title=None, rangemode="tozero", gridcolor="#263449", color="#94A3B8",
                   dtick=1 if counts.sum(axis=1).max() <= 5 else None, nticks=6),
    )
    st.plotly_chart(figure, use_container_width=True, config={"displayModeBar": False})


def render_overview_telegram_status() -> None:
    summary = _telegram_summary(cam_system)
    state = str(summary.get("state") or "UNKNOWN")
    labels = {
        "ENABLED": ("Đang bật", "#22C55E"),
        "DISABLED": ("Đang tắt", "#F59E0B"),
        "NOT CONFIGURED": ("Chưa cấu hình", "#94A3B8"),
        "WAITING TEST": ("Chờ kiểm tra", "#F59E0B"),
        "ERROR": ("Có lỗi", "#EF4444"),
        "BACKEND UNAVAILABLE": ("API không kết nối", "#EF4444"),
    }
    state_label, state_color = labels.get(state, (TELEGRAM_STATE_LABELS_VI.get(state, "Không xác định"), "#94A3B8"))
    last_ack = (
        format_display_timestamp(summary["last_ack"])
        if summary.get("last_ack") else "Chưa có xác nhận"
    )
    render_html(
        '<div class="fw3-panel">'
        '<div class="fw3-section-title">Telegram</div>'
        f'<div class="fw3-state"><span class="fw3-dot" style="background:{state_color};"></span>'
        f'<b>{esc(state_label)}</b></div>'
        f'<div class="fw3-alert-meta">Đang chờ: {int(summary.get("pending") or 0)} · '
        f'Lỗi: {int(summary.get("failed") or 0)}</div>'
        f'<div class="fw3-alert-meta">Telegram xác nhận gần nhất: {esc(last_ack)}</div>'
        f'<div class="fw3-alert-meta">{esc(summary.get("diagnostic") or "")}</div>'
        '</div>'
    )
    monitor = cam_system.incidents
    if monitor.delay and cam_system.telegram_alerts.escalation_chat:
        st.caption(f"Chuyển tiếp sau {monitor.delay} giây nếu chưa xử lý. Cần bật Telegram và kiểm tra kết nối thành công.")
    else:
        st.caption("Chuyển tiếp đang tắt. Chưa đặt thời gian chờ hoặc người nhận dự phòng.")
    if is_admin:
        st.button("Mở quản lý Telegram", key="overview_open_telegram",
                  on_click=_navigate, args=("Kết nối Telegram",))


def _floor_groups():
    groups = defaultdict(list)
    for cfg in cam_system.camera_configs:
        groups[cfg.floor].append(cfg)
    def order(name):
        number = re.search(r"\d+", name)
        value = int(number.group()) if number else 1
        if "hầm" in name.casefold():
            value = -value
        if "thượng" in name.casefold():
            value = float("inf")
        return (not name, -value, name.casefold())
    return {name: groups[name] for name in sorted(groups, key=order)}


@st.fragment(run_every=2.0)
def render_floor_board():
    check_access("admin", "manager")
    sections = []
    for floor, configs in _floor_groups().items():
        rooms = []
        for cfg in configs:
            worker = cam_system.workers.get(cfg.cam_id)
            if worker is None:
                continue
            tone, status = zone_status(cfg, worker.get_snapshot(), worker.running)
            tag = "<em>Video</em>" if cfg.source_type == "VIDEO_TEST" else ""
            rooms.append(
                f'<div class="fw-room {tone}"><small>{esc(cfg.cam_id)}</small>{tag}'
                f'<b>{esc(cfg.name)}</b><span>{esc(status)}</span></div>'
            )
        sections.append(
            f'<div class="fw-floor"><aside><strong>{esc(floor or "Chưa gán tầng")}</strong>'
            f'<small>{len(rooms)} camera</small></aside><div class="fw-rooms">{"".join(rooms)}</div></div>'
        )
    render_html('<div class="fw-building">' + "".join(sections) + '</div>')


def _open_floor(camera_ids):
    check_access("admin", "manager")
    _queue_preview_camera_selection(camera_ids)
    st.session_state.preview_layout_count = next(size for size in PREVIEW_LAYOUTS if size >= len(camera_ids))
    _navigate("Giám sát camera")


def render_floor_controls():
    groups = _floor_groups()
    if not groups:
        return
    if not any(groups):
        st.caption("Chưa chia tầng. Admin có thể gán camera trong Quản lý camera → Phân tầng tòa nhà.")
    pages = {}
    for floor, cameras in groups.items():
        for start in range(0, len(cameras), 9):
            page = cameras[start:start+9]
            pages[(floor, start)] = [cfg.cam_id for cfg in page]
    left, right = st.columns([1.35, 1])
    with left:
        choice = st.selectbox("Xem camera theo tầng", list(pages), key="floor_preview",
                              format_func=lambda p: (p[0] or "Chưa gán tầng") +
                              (f" · Nhóm {p[1]//9+1}" if len(groups[p[0]]) > 9 else ""),
                              label_visibility="collapsed")
    with right:
        st.button("Mở camera tầng này", key="open_floor", use_container_width=True,
                  on_click=_open_floor, args=(pages[choice],))


def render_exit_guide(demo=False):
    title = "DIỄN TẬP · Hướng dẫn thoát nạn" if demo else "Hướng dẫn thoát nạn khi có cháy"
    first = "Tình huống mô phỏng. Không gọi 114 để kiểm thử." if demo else EMERGENCY
    render_html(
        f'<section class="fw-exit {"drill" if demo else ""}"><strong>{title}</strong>'
        f'<div>{first}</div><div>{EXIT_GUIDE}</div><div>{TRAPPED}</div></section>'
    )


def render_detection_locations(events, demo, historical=False):
    by_floor = defaultdict(list)
    for event in events:
        floor = event.get("detection_floor") or ""
        area = event.get("detection_area") or event.get("zone_name") or "Chưa rõ khu vực"
        by_floor[floor].append(
            f'<div><b>{esc(detection_text(event.get("label")))}</b> · {esc(area)} · '
            f'{esc(event.get("camera_name"))}</div>'
        )
    title = "MÔ PHỎNG · " if demo else ""
    for floor, lines in by_floor.items():
        render_html(
            f'<div class="fw-notice {"suspect" if demo else "fire"}">'
            f'<strong>{title}Vị trí phát hiện · {esc(floor or "Chưa gán tầng")}</strong>'
            f'{"".join(lines)}</div>'
        )
        if not floor:
            st.caption("Chưa xác định được tầng. Đối chiếu biển chỉ dẫn tại chỗ.")
            continue
        try:
            route = cam_system.floor_plans.route(floor)
        except sqlite3.Error:
            st.warning("Chưa tải được phương án. Hãy theo biển EXIT tại chỗ.")
            continue
        if route:
            if historical:
                st.caption("Phương án hiện hành của tầng ghi trong hồ sơ.")
            render_html(f'<div class="fw-exit {"drill" if demo else ""}">'
                        f'<strong>{title}Hướng thoát theo phương án</strong>'
                        f'{esc(route_text(floor, route)).replace(chr(10), "<br>")}</div>')
        else:
            st.caption(route_text(floor, None))


def render_plan_picker(prefix):
    try:
        floors = cam_system.floor_plans.floors()
        if not floors:
            st.caption("Chưa có sơ đồ thoát nạn trên hệ thống. Xem biển EXIT và sơ đồ niêm yết tại chỗ.")
            return
        floor = st.selectbox("Bạn đang ở tầng nào?", floors, index=None,
                             placeholder="Chọn tầng bạn đang đứng", key=f"exit_floor_{prefix}")
        if floor:
            route = cam_system.floor_plans.route(floor)
            if route:
                st.text(route_text(floor, route))
            plan = cam_system.floor_plans.read(floor)
            if plan:
                st.warning("Sơ đồ tĩnh. Camera không xác định được lối nào còn đi được. "
                           "Đối chiếu vị trí của bạn với biển chỉ dẫn tại chỗ.")
                st.image(plan[0], caption=f"Sơ đồ thoát nạn · {floor} · Cập nhật {plan[1]} UTC",
                         use_container_width=True)
            elif not route:
                st.warning("Sơ đồ đã được gỡ. Xem chỉ dẫn tại chỗ.")
    except sqlite3.Error:
        st.warning("Không tải được sơ đồ. Hãy theo biển chỉ dẫn tại chỗ.")


def render_overview_page() -> None:
    view = st.radio("Trạng thái camera", ["Sơ đồ tầng", "Danh sách camera", "Điều phối thoát nạn"],
                    key="overview_view", horizontal=True, label_visibility="collapsed")
    if view == "Điều phối thoát nạn":
        from src.voice_ui import render_voice
        render_voice(cam_system, web_token, is_admin)
        return
    render_summary_cards()
    with st.container(key="overview_actions"):
        render_operational_controls("overview", show_monitor_link=True)
    with st.container(key="overview_panels"):
        left, right = st.columns([1.65, 1.0], gap="medium")
    with left:
        with st.container(border=True):
            if view == "Sơ đồ tầng":
                render_floor_board()
                render_floor_controls()
            else:
                render_overview_camera_table()
        with st.expander("Hướng dẫn thoát nạn và sơ đồ tầng"):
            render_exit_guide()
            render_plan_picker("overview")
        render_html('<div class="fw3-section-title" style="margin-top:18px;">Cháy và khói trong 24 giờ qua</div>')
        with st.container(border=True):
            render_overview_event_timeline()
    with right:
        render_live_alert_panel_fragment()
        render_overview_telegram_status()


def render_test_video_tools() -> None:
    with st.expander("Nguồn video kiểm thử", expanded=False):
        target = st.selectbox(
            "Camera đích",
            options=all_cam_ids,
            format_func=lambda cid: f"{cid} · {cam_system.workers[cid].config.name}",
            key="v3_test_video_target",
        )
        source_mode = st.radio(
            "Nguồn video thử",
            options=["Video có sẵn", "Tải tệp lên"],
            horizontal=True,
            key="v3_test_video_mode",
        )
        video_path = ""
        uploaded = None
        if source_mode == "Video c\xf3 s\u1eb5n":
            available = get_available_test_videos()
            labels = ["Ch\u1ecdn video"] + list(available.keys())
            picked = st.selectbox("Video", labels, key="v3_repo_test_video")
            if picked in available:
                video_path = available[picked]
        else:
            uploaded = st.file_uploader(
                "Video t\u1eeb m\xe1y t\xEDnh",
                type=["mp4", "avi", "mov", "mkv"],
                key="v3_test_video_upload",
                help="Ch\u1ec9 nh\u1eadn MP4, AVI, MOV ho\u1eb7c MKV; t\u1ed1i \u0111a 200 MiB. T\u1ec7p \u0111\u01b0\u1ee3c l\u01b0u trong uploads/.",
            )
        if video_path or uploaded is not None:
            st.caption("Ch\u1ec9 g\xe1n ngu\u1ed3n v\xe0o c\u1ea5u h\xECnh camera; vi\u1ec7c n\xe0y kh\xF4ng t\u1ef1 m\u1edf stream.")
        assign_col, connect_col = st.columns(2)

        def resolve_video_path() -> str:
            if video_path:
                return video_path
            if uploaded is None:
                return ""
            try:
                return _persist_test_video_upload(
                    uploaded,
                    project_root=PROJECT_ROOT,
                )
            except (ValueError, OSError) as exc:
                st.error(str(exc))
                return ""

        with assign_col:
            if st.button("Gán video, giữ trạng thái chờ", key="v3_test_assign", disabled=not (video_path or uploaded is not None)):
                resolved_path = resolve_video_path()
                if resolved_path:
                    ok, message = cam_system.assign_test_video_to_camera(target, resolved_path, auto_start=False)
                    (st.success if ok else st.error)(message)
                    if ok:
                        st.rerun()
        with connect_col:
            can_test = bool((video_path or uploaded is not None) and cam_system.workers[target].config.enabled)
            if st.button("Gán và kết nối camera này", key="v3_test_connect", disabled=not can_test):
                resolved_path = resolve_video_path()
                if resolved_path:
                    ok, message = cam_system.assign_test_video_to_camera(target, resolved_path, auto_start=True)
                    (st.success if ok else st.error)(message)
                    if ok:
                        st.session_state.is_monitoring = True
                        _queue_preview_camera_selection(st.session_state.preview_cams + [target])
                        st.rerun()


def render_monitoring_page() -> None:
    render_operational_controls("monitor")
    render_preview_controls()
    st.caption("Bố cục và lựa chọn này chỉ thay đổi phần hiển thị. Camera bị ẩn vẫn tiếp tục suy luận nếu đang chạy.")
    if _focused_id is not None or _fast_grid:
        refresh_preview_subscription()
        render_camera_workspace_grid(cam_system.get_selected_snapshots(_visible_preview_ids),
                                     show_controls=is_admin, focused_id=_focused_id)
    else:
        render_live_camera_feed_fragment()
    if is_admin:
        render_test_video_tools()


def render_event_rows(events: List[Dict[str, Any]], prefix: str, allow_actions: bool) -> None:
    if not events:
        render_html(
            '<div class="fw3-empty"><b>Không có sự kiện phù hợp</b><br>'
            '<span class="fw3-alert-meta">Thay đổi bộ lọc hoặc chờ cảnh báo mới.</span></div>'
        )
        return

    # Limit widget creation, location lookups and image payloads to the visible page.
    page_size = 12
    count = len(events)
    if count > page_size:
        pages = (count + page_size - 1) // page_size
        key = f"{prefix}_page_number"
        filters = tuple(sorted((k, str(v)) for k, v in st.session_state.items()
                               if k.startswith(f"{prefix}_filter_")))
        if st.session_state.get(f"_{prefix}_filters") != filters:
            st.session_state[f"_{prefix}_filters"] = filters
            st.session_state[key] = 1
        if st.session_state.get(key, 1) > pages:
            st.session_state[key] = pages
        page = st.selectbox("Trang kết quả", range(1, pages + 1), key=key,
                            format_func=lambda n: f"Trang {n}/{pages} · {(n-1)*page_size+1}–{min(n*page_size, count)} / {count}")
        events = events[(page-1)*page_size:page*page_size]
    def delivery_id(event):
        return event.get("incident_id") or event["id"]

    delivery_details = _telegram_delivery_details([delivery_id(event) for event in events])
    try:
        locations = cam_system.notification_manager.queue.get_event_locations([int(e["id"]) for e in events])
    except sqlite3.Error:
        locations = {}
        st.warning("Không tải được vị trí đã lưu của các sự kiện.")
    for event in events:
        event_id = int(event["id"])
        raw_label = str(event.get("label") or "").upper()
        is_smoke = "SMOKE" in raw_label or "KHÓI" in raw_label
        label = "KHÓI (SMOKE)" if is_smoke else "CHÁY (FIRE)"
        if event.get("is_demo"):
            label = "[DIỄN TẬP] · " + label
        color = "#F59E0B" if is_smoke else "#EF4444"
        camera_id = str(event.get("camera_name") or "Chưa rõ camera").split()[0]
        worker = cam_system.workers.get(camera_id)
        camera_name = event.get("zone_name") or (worker.config.name if worker else camera_id)
        location = locations.get(event_id)
        maps_url = (location or {}).get("maps_url")
        if not maps_url and location and location.get("latitude") is not None and location.get("longitude") is not None:
            maps_url = (
                "https://www.google.com/maps/search/?api=1&query="
                f"{float(location['latitude']):.6f},{float(location['longitude']):.6f}"
            )
        if not maps_url and location and location.get("address"):
            maps_url = "https://www.google.com/maps/search/?api=1&query=" + quote_plus(str(location["address"]))
        image_b64 = load_image_b64(event.get("image_path", ""), thumbnail=True)
        with st.container(border=True):
            image_col, detail_col, action_col = st.columns([0.9, 2.5, 1.0], gap="small")
            with image_col:
                if image_b64:
                    render_html(
                        f'<img class="fw3-alert-thumb" src="data:image/jpeg;base64,{image_b64}" '
                        f'alt="Sự kiện #{event_id}" />'
                    )
                else:
                    st.caption("Không có ảnh")
            with detail_col:
                map_link = (
                    f'<a href="{esc(maps_url)}" target="_blank" rel="noopener">Mở vị trí camera trên Google Maps</a>'
                    if maps_url else ""
                )
                render_html(
                    f"""
                    <div class="fw3-alert-title" style="color:{color};">Hồ sơ #{event.get("incident_id") or event_id} · {label}</div>
                    <div class="fw3-alert-meta">{event.get("sightings", 1)} lần trong danh sách · Bản ghi #{event_id}</div>
                    <div class="fw3-alert-meta">{esc(camera_id)} · {esc(camera_name)} · {esc(format_display_timestamp(event.get('event_confirmed_at') or event.get('timestamp')))}</div>
                    <div class="fw3-alert-meta">{esc(_ai_confirmation_label(event))} · Độ tin cậy {float(event.get('confidence') or 0.0):.1%}</div>
                    <div class="fw3-alert-meta">{esc(_operator_handling_label(event))} · {esc(event.get('action_taken') or 'Chưa có ghi chú xử lý')}</div>
                    <div class="fw3-alert-meta">{esc(_telegram_api_ack_label(delivery_details.get(delivery_id(event))))}</div>
                    <div class="fw3-alert-meta">{esc(_event_location_text(location))} {('· ' + map_link) if map_link else ''}</div>
                    <div class="fw3-alert-meta">GPS là vị trí camera đã cấu hình; với VIDEO_TEST, GPS không phải vị trí thực tế của vụ cháy trong video.</div>
                    <div class="fw3-alert-meta">Ghi chú: {esc(event.get('operator_note') or 'Chưa có')}</div>
                    """
                )
            with action_col:
                if st.button("Xem chi tiết", key=f"{prefix}_detail_{event_id}", use_container_width=True):
                    st.session_state.modal_event_id = event_id
                    st.rerun()
                if allow_actions:
                    render_incident_actions(event, prefix)


def _show_test_history():
    st.session_state.v3_event_view = "Video kiểm thử"


@st.fragment(run_every=3.0)
def _watch_history(test_view, displayed):
    check_access()
    latest = cam_system.event_db.latest_by_source()
    if latest != displayed:
        if st.session_state.modal_event_id is None:
            st.rerun()
        st.caption("Danh sách đã thay đổi. Đóng chi tiết để cập nhật.")

    for demo in (False, True):
        if demo not in latest:
            continue
        eid, camera, label, stamp = latest[demo]
        kind = {"SMOKE": "Khói", "FIRE": "Lửa"}.get(label, label)
        detail = f"#{eid} · {camera} · {kind} · {format_display_timestamp(stamp)}"
        if not demo:
            st.caption(f"Camera thật gần nhất · {detail} (trước khi lọc)")
        elif not test_view and eid > latest.get(False, (0,))[0]:
            st.info(f"[DIỄN TẬP] Phát hiện mới nhất từ video kiểm thử · {detail}. "
                    "Xem trong Lịch sử sự kiện hoặc Video kiểm thử.")
            st.button("Xem video kiểm thử", key="history_show_demo", on_click=_show_test_history)


def render_alert_history_page() -> None:
    active_view = st.radio(
        "Khu vực sự kiện",
        ["Cảnh báo cần xử lý", "Lịch sử sự kiện", "Video kiểm thử"],
        horizontal=True,
        label_visibility="collapsed",
        key="v3_event_view",
    )
    test_view = active_view == "Video kiểm thử"
    _watch_history(test_view, cam_system.event_db.latest_by_source())
    if test_view:
        samples = cam_system.event_db.query_events(limit=50, demo_only=True)
        st.caption("Video có nhãn [DIỄN TẬP]. Lửa hoặc khói đã xác nhận báo ngay. Chỉ nghi ngờ mới chờ tối đa 10 giây.")
        render_event_rows(samples, "test_video", False)
        return
    if active_view == "Cảnh báo cần xử lý":
        filters = st.columns(5)
        with filters[0]:
            cam_filter = st.selectbox("Camera", ["Tất cả"] + all_cam_ids, key="pending_filter_cam")
        with filters[1]:
            label_filter = st.selectbox("Loại", ["Tất cả", "FIRE", "SMOKE"], key="pending_filter_label")
        with filters[2]:
            start_date = st.date_input(
                "Từ ngày", value=None, format="DD/MM/YYYY", key="pending_filter_start_date"
            )
        with filters[3]:
            end_date = st.date_input(
                "Đến ngày", value=None, format="DD/MM/YYYY", key="pending_filter_end_date"
            )
        with filters[4]:
            delivery_filter = st.selectbox(
                "Telegram",
                ["Tất cả", "Đã gửi", "Đang chờ", "Thất bại", "Chưa có bản ghi giao nhận"],
                key="pending_filter_delivery",
            )
        st.caption("Lửa hoặc khói đã xác nhận báo ngay. Chỉ nghi ngờ mới chờ tối đa 10 giây. Đã tiếp nhận không dừng đồng hồ.")
        events = cam_system.event_db.query_events(
            limit=200,
            camera_filter=cam_filter,
            label_filter=label_filter,
            status_filter="OPEN",
            start_date=start_date.isoformat() if start_date else "",
            end_date=end_date.isoformat() if end_date else "",
            include_demo=False,
        )
        events = _filter_events_by_telegram(events, delivery_filter)
        _render_events_with_delivery_filter(group_events(events), "pending", allow_actions=True)

    else:
        filters = st.columns(5)
        with filters[0]:
            cam_filter = st.selectbox("Camera", ["Tất cả"] + all_cam_ids, key="history_filter_cam")
        with filters[1]:
            label_filter = st.selectbox("Loại", ["Tất cả", "FIRE", "SMOKE"], key="history_filter_label")
        with filters[2]:
            status_filter = st.selectbox(
                "Trạng thái", ["Tất cả", "UNREAD", "RECEIVED", "ACKNOWLEDGED", "DISMISSED"],
                format_func=lambda s: {"UNREAD": "Chưa tiếp nhận", "RECEIVED": "Đã tiếp nhận",
                                       "ACKNOWLEDGED": "Đã xác nhận", "DISMISSED": "Báo giả"}.get(s, s),
                key="history_filter_status"
            )
        with filters[3]:
            start_date = st.date_input(
                "Từ ngày", value=None, format="DD/MM/YYYY", key="history_filter_start_date"
            )
        with filters[4]:
            end_date = st.date_input(
                "Đến ngày", value=None, format="DD/MM/YYYY", key="history_filter_end_date"
            )
        delivery_filter = st.selectbox(
            "Telegram",
            ["Tất cả", "Đã gửi", "Đang chờ", "Thất bại", "Chưa có bản ghi giao nhận"],
            key="history_filter_delivery",
        )
        events = cam_system.event_db.query_events(
            limit=500,
            camera_filter=cam_filter,
            label_filter=label_filter,
            status_filter=status_filter,
            start_date=start_date.isoformat() if start_date else "",
            end_date=end_date.isoformat() if end_date else "",
            include_demo=True,
        )
        events = _filter_events_by_telegram(events, delivery_filter)
        if events:
            filters_text = (f"Camera {cam_filter} · {label_filter} · {status_filter} · Telegram {delivery_filter} · "
                            f"{start_date or 'Đầu kỳ'} đến {end_date or 'hiện tại'}")
            from src.incident_reports import incident_counts, with_handlers
            with st.expander("Thống kê cháy, khói và báo giả"):
                period = st.radio("Gộp theo", ["Ngày", "Tháng"], horizontal=True)
                counts = incident_counts(events, monthly=period == "Tháng")
                st.caption("Mỗi hồ sơ tính một lần theo giờ Việt Nam. Loại video kiểm thử. Áp dụng bộ lọc và giới hạn 500 bản ghi.")
                if counts:
                    st.bar_chart(pd.DataFrame.from_dict(counts, orient="index"),
                                 color=["#EF4444", "#94A3B8", "#EAB308"])
                else:
                    st.info("Chưa có sự cố camera thực trong bộ lọc.")
            exports(with_handlers(events, cam_system.event_db.db_path), filters_text, accounts, actor,
                    cam_system.alert_manager.alerts_dir)
        _render_events_with_delivery_filter(events[:100], "history", allow_actions=True)


def _filter_events_by_telegram(events: List[Dict[str, Any]], delivery_filter: str) -> List[Dict[str, Any]]:
    if delivery_filter == "Tất cả":
        return events
    states = _telegram_delivery_states([int(event.get("incident_id") or event["id"]) for event in events])
    if delivery_filter == "Chưa có bản ghi giao nhận":
        return [event for event in events if int(event.get("incident_id") or event["id"]) not in states]
    if delivery_filter == "Đã gửi":
        return [event for event in events if states.get(int(event.get("incident_id") or event["id"]), "").startswith("Đã gửi")]
    if delivery_filter == "Đang chờ":
        return [event for event in events if states.get(int(event.get("incident_id") or event["id"]), "").startswith(("Đang chờ", "Chờ gửi lại"))]
    return [event for event in events if states.get(int(event.get("incident_id") or event["id"]), "").startswith(("Thất bại", "Chưa rõ kết quả"))]


def _render_events_with_delivery_filter(events: List[Dict[str, Any]], prefix: str, allow_actions: bool) -> None:
    _render_events_with_location_and_delivery(events, prefix, allow_actions)


def _render_events_with_location_and_delivery(events: List[Dict[str, Any]], prefix: str, allow_actions: bool) -> None:
    render_event_rows(events, prefix, allow_actions)


def render_plan_admin():
    check_access("admin")
    plans = cam_system.floor_plans
    floors = list(dict.fromkeys([f for f in _floor_groups() if f] + plans.floors()))
    st.caption("Gán tầng cho camera trước, sau đó chọn đúng tên tầng tại đây. "
               "Hướng dẫn bằng chữ và ảnh sơ đồ được lưu riêng.")
    floor = st.selectbox("Tầng của sơ đồ", floors, index=None, accept_new_options=True,
                         placeholder="Chọn hoặc nhập tên tầng", key="plan_target")
    if not floor or not floor.strip():
        return
    floor = " ".join(floor.split())
    route = plans.route(floor)
    draft = plans.route(floor, for_review=True)
    if draft and not route:
        st.warning("Bản cũ chưa được duyệt lại. Hãy sửa nội dung và xác nhận phương án trước khi sử dụng.")
    st.markdown("#### Hướng thoát theo phương án đã duyệt")
    st.caption("Nội dung sẽ hiển thị trên web và gửi đến nhóm Telegram khi phát hiện tại tầng này. "
               "Ghi rõ khu vực xuất phát, lối ra và lối thay thế nếu bị chặn. Camera không xác minh đường đi.")
    with st.form(f"route_form_{floor}", clear_on_submit=False):
        directions = st.text_area("Hướng thoát và lối thay thế", max_chars=240,
                                  value=draft["directions"] if draft else "", key=f"directions_{floor}")
        assembly = st.text_input("Điểm tập kết", max_chars=70, value=draft["assembly"] if draft else "",
                                 key=f"assembly_{floor}")
        checked = st.checkbox("Tôi đã đối chiếu nội dung với phương án được duyệt của tầng này.",
                              key=f"route_checked_{floor}")
        save_route = st.form_submit_button("Lưu hướng thoát", type="primary")
    if save_route:
        check_access("admin")
        try:
            if not checked:
                raise ValueError("Hãy đối chiếu phương án và đánh dấu xác nhận trước khi lưu.")
            plans.set_route(floor, directions, assembly)
            accounts.audit(actor, "Lưu hướng thoát", floor)
            route = plans.route(floor)
            st.success("Đã lưu hướng thoát và điểm tập kết.")
        except ValueError as exc:
            st.error(str(exc))
    if route:
        st.caption(f"Đang áp dụng · {floor} · Cập nhật {route['updated_at']} UTC")
        st.text(route_text(floor, route))
        if st.checkbox("Tôi muốn gỡ hướng thoát bằng chữ", key=f"remove_route_{floor}"):
            if st.button("Gỡ hướng thoát", key=f"remove_route_button_{floor}"):
                check_access("admin")
                plans.remove_route(floor)
                accounts.audit(actor, "Gỡ hướng thoát", floor)
                st.rerun()
    st.markdown("#### Ảnh sơ đồ")
    current = plans.read(floor)
    if current:
        st.image(current[0], caption=f"Đang hiển thị · {floor} · {current[1]} UTC", width=360)
        if st.checkbox("Tôi muốn gỡ sơ đồ đang hiển thị", key=f"withdraw_{floor}"):
            if st.button("Gỡ sơ đồ", key="withdraw_plan"):
                check_access("admin")
                plans.withdraw(floor)
                accounts.audit(actor, "Gỡ sơ đồ thoát nạn", floor)
                st.rerun()
    file = st.file_uploader("Sơ đồ thoát nạn · tối đa 8 MB", type=["png", "jpg", "jpeg"],
                            key=f"plan_upload_{floor}")
    if file:
        raw = file.getvalue()
        try:
            validate_plan(raw)
            st.image(raw, caption=f"Xem trước · {floor}", width=420)
            approved = st.checkbox("Tôi đã đối chiếu đúng tầng và phương án thoát nạn đã duyệt.",
                                   key=f"approve_plan_{floor}_{file.file_id}")
            if st.button("Thay sơ đồ" if current else "Đăng sơ đồ", disabled=not approved) and approved:
                check_access("admin")
                plans.publish(floor, raw)
                accounts.audit(actor, "Đăng sơ đồ thoát nạn", floor)
                st.toast("Đã lưu sơ đồ thoát nạn.")
                st.rerun()
        except ValueError as exc:
            st.error(str(exc))


@st.fragment(run_every=2.0)
def watch_camera_devices(baseline, started):
    # On a full page render the caller has already refreshed the list.
    if time.monotonic() - started < 1.0:
        return
    check_access("admin")
    devices = discover_devices()
    if baseline != devices:
        previous = {d.key for d in baseline or ()}
        added = [d.name for d in devices or () if d.key not in previous]
        if added:
            st.toast("Đã nhận camera · " + ", ".join(added))
        st.rerun()


def camera_source_picker(key, types, default, devices):
    labels = dict(SOURCE_TYPE_LABELS)
    options = list(types)
    for device in devices or ():
        options.append(device.key)
        labels[device.key] = f"{device.name} · Webcam #{device.index}"
    selected = st.session_state.get(key, default)
    if selected.startswith("device:") and selected not in options:
        options.append(selected)
        labels[selected] = "Camera đã rút · chọn lại thiết bị"
    # Changing the option list resets selectboxes on older Streamlit versions.
    # Preserve the selection by device identity, not the old numeric position.
    choice = st.selectbox("Loại nguồn", options, index=options.index(selected),
                          format_func=labels.get, key=key)
    if choice.startswith("device:"):
        if not any(d.key == choice for d in devices or ()):
            st.warning("Thiết bị đã ngắt kết nối. Cắm lại hoặc chọn camera khác trước khi lưu.")
        return "WEBCAM", choice
    return choice, None


def render_camera_management_page() -> None:
    check_access("admin")
    devices = discover_devices()
    watch_camera_devices(devices, time.monotonic())
    if devices is None:
        st.caption("Không đọc được danh sách camera. Bạn vẫn có thể nhập chỉ số webcam thủ công.")
    elif devices:
        st.caption("Camera trên máy · " + " · ".join(d.name for d in devices)
                   + ". Chọn thiết bị trong mục Loại nguồn.")
    else:
        st.caption("Chưa tìm thấy webcam. Danh sách tự cập nhật sau mỗi 2 giây.")
    missing = [cfg.cam_id for cfg in cam_system.camera_configs if not cfg.floor]
    if missing:
        st.warning("Camera chưa gán tầng · " + ", ".join(missing))
    with st.expander("Sơ đồ thoát nạn theo tầng"):
        try:
            render_plan_admin()
        except sqlite3.Error:
            st.error("Không thể truy cập kho sơ đồ thoát nạn.")
    with st.expander("Phân tầng tòa nhà"):
        st.caption("Đặt tên camera theo phòng hoặc khu vực trong Chỉnh sửa → Tên camera. "
                   "Nếu có nhiều tòa, nhập cả tên tòa và tầng. Gán tầng không khởi động lại camera.")
        with st.form("floor_editor"):
            selected = st.multiselect("Camera cần gán tầng", all_cam_ids, key="floor_cameras",
                                      format_func=lambda cid: f"{cid} · {cam_system.workers[cid].config.zone_name}")
            floor = st.text_input("Tên tầng", max_chars=40, placeholder="Ví dụ: Tầng 2, Hầm 1, Sân thượng",
                                  key="floor_name")
            save, clear = st.columns(2)
            apply_floor = save.form_submit_button("Lưu tầng", type="primary")
            clear_floor = clear.form_submit_button("Bỏ gán tầng")
        if apply_floor or clear_floor:
            check_access("admin")
            try:
                if apply_floor and not floor.strip():
                    raise ValueError("Vui lòng nhập tên tầng.")
                target = "" if clear_floor else floor.strip()
                cam_system.set_camera_floors(selected, target)
                accounts.audit(actor, "Phân tầng camera", f"{', '.join(selected)} · {target or 'Bỏ gán'}")
                st.toast(f"Đã cập nhật {len(selected)} camera.")
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))
            except sqlite3.Error:
                st.error("Không thể lưu phân tầng. Kiểm tra cơ sở dữ liệu của trạm.")
    location_by_camera = {
        location["camera_id"]: location
        for location in cam_system.notification_manager.queue.locations()
    }
    search_col, source_col, count_col = st.columns([1.5, 1.0, 0.8])
    with search_col:
        search_text = st.text_input(
            "Tìm camera", placeholder="Mã camera, tầng hoặc khu vực", key="v4_camera_search"
        ).strip().casefold()
    with source_col:
        source_filter = st.selectbox(
            "Loại nguồn", ["Tất cả", "IP_CAMERA", "DROIDCAM", "WEBCAM", "VIDEO_TEST", "UNASSIGNED"],
            key="v4_camera_source_filter",
        )
    with count_col:
        st.metric("Tổng camera", len(cam_system.camera_configs))

    filtered_configs = [
        config for config in cam_system.camera_configs
        if (source_filter == "Tất cả" or config.source_type == source_filter)
        and (not search_text or search_text in f"{config.cam_id} {config.zone_name}".casefold())
    ]
    random_test_videos = get_available_random_test_videos()
    row_widths = [1.25, 1.05, 0.9, 0.9, 0.75, 0.65, 0.95, 1.05]
    header_cells = st.columns(row_widths, gap="small")
    for column, label in zip(
        header_cells,
        ["Camera", "Tên khu vực", "Nguồn", "Kết nối", "GPS", "Telegram", "", ""],
    ):
        with column:
            st.caption(label)

    for config in filtered_configs:
        snapshot = cam_system.workers[config.cam_id].get_snapshot()
        _, lifecycle, lifecycle_class = get_camera_lifecycle_info(snapshot, st.session_state.is_monitoring)
        location = location_by_camera.get(config.cam_id, {})
        has_location = bool(
            location.get("address") or location.get("latitude") is not None
        )
        location_state = "Đã xác minh" if location.get("location_verified") else (
            "Đã cấu hình" if has_location else "Chưa cấu hình"
        )
        source_labels = {
            "IP_CAMERA": "RTSP", "WEBCAM": f"Webcam {config.webcam_index}",
            "DROIDCAM": "DroidCam Wi-Fi",
            "VIDEO_TEST": "Video thử nghiệm", "UNASSIGNED": "Chưa gán",
        }
        with st.container(border=True):
            columns = st.columns(row_widths, gap="small")
            with columns[0]:
                render_html(
                    f'<div class="fw3-alert-title">{esc(config.cam_id)}</div>'
                    f'<div class="fw3-source">{esc(config.zone_name)}</div>'
                )
            with columns[1]:
                st.caption(str(location.get("location_name") or location.get("address") or "Chưa cấu hình"))
            with columns[2]:
                st.caption(source_labels.get(config.source_type, config.source_type))
                if config.source_type == "VIDEO_TEST" and config.source:
                    st.caption(Path(config.source).name)
            with columns[3]:
                render_html(f'<span class="fw-pill {esc(lifecycle_class)}">{esc(lifecycle)}</span>')
            with columns[4]:
                st.caption(location_state)
            with columns[5]:
                st.caption("Bật" if config.telegram_enabled else "Tắt")
            with columns[6]:
                if st.button(
                    "🎲 Video random",
                    key=f"v3_random_test_video_{config.cam_id}",
                    help=(
                        "Chọn video ngẫu nhiên trong thư mục random/; camera đang chạy sẽ tiếp tục chạy bằng video mới, "
                        "camera đang dừng sẽ chờ lệnh bắt đầu giám sát."
                    ),
                    disabled=not random_test_videos,
                    use_container_width=True,
                ):
                    candidates = [
                        video_path
                        for video_path in random_test_videos
                        if video_path != config.source
                    ] or random_test_videos
                    selected_video = random.choice(candidates)
                    was_running = cam_system.workers[config.cam_id].running
                    ok, message = cam_system.assign_test_video_to_camera(
                        cam_id=config.cam_id,
                        video_path=selected_video,
                        auto_start=was_running,
                    )
                    if ok:
                        st.session_state.preview_cams = list(
                            dict.fromkeys(st.session_state.preview_cams + [config.cam_id])
                        )
                        if not was_running:
                            if st.session_state.is_monitoring:
                                st.session_state.pending_cams = list(
                                    dict.fromkeys(st.session_state.pending_cams + [config.cam_id])
                                )
                            else:
                                st.session_state.selected_cams = list(
                                    dict.fromkeys(st.session_state.selected_cams + [config.cam_id])
                                )
                                st.session_state.pending_cams = list(st.session_state.selected_cams)
                                st.session_state["_sync_camera_selector"] = True
                        if was_running:
                            state_note = "Camera tiếp tục chạy với video mới."
                        elif st.session_state.is_monitoring:
                            state_note = "Áp dụng cấu hình mới để chạy camera này."
                        else:
                            state_note = "Camera đang chờ lệnh bắt đầu giám sát."
                        st.toast(f"🎲 {message}. {state_note}")
                        st.rerun()
                    else:
                        st.error(message)
            with columns[7]:
                if st.button("Chỉnh sửa", key=f"v3_edit_camera_{config.cam_id}"):
                    st.session_state.edit_camera_id = config.cam_id
                    st.rerun()

    if not filtered_configs:
        st.info("Không tìm thấy camera theo bộ lọc hiện tại.")
    if not random_test_videos:
        st.caption("Thư mục random/ chưa có video để gán ngẫu nhiên.")

    with st.expander("＋ Thêm camera", expanded=False):
        new_name = st.text_input("Tên camera", value="Khu vực mới", key="v3_new_camera_name")
        new_type, new_device = camera_source_picker(
            "v3_new_camera_type", SOURCE_TYPES, SOURCE_TYPES[0], devices)
        droidcam_port = 4747
        if new_type == "IP_CAMERA":
            new_source = st.text_input(
                "Tham chiếu biến môi trường RTSP",
                value="env:CAMERA_RTSP_CAM01",
                key="v3_new_camera_source_rtsp",
                help="Không nhập mật khẩu trực tiếp; khai báo URL trong service environment.",
            )
        elif new_type == "DROIDCAM":
            droidcam_col, port_col = st.columns([2, 1])
            with droidcam_col:
                new_source = st.text_input(
                    "IP Wi-Fi trên điện thoại DroidCam",
                    placeholder="192.168.1.50",
                    key="v3_new_droidcam_host",
                    help="Điện thoại và máy tính cần cùng mạng; mở DroidCam trên điện thoại trước khi kết nối.",
                )
            with port_col:
                droidcam_port = int(st.number_input(
                    "Cổng DroidCam", min_value=1024, max_value=65535, value=4747,
                    key="v3_new_droidcam_port",
                ))
            st.caption("Ứng dụng sẽ nhận luồng trực tiếp tại http://IP:port/video (mặc định cổng 4747).")
        elif new_type == "WEBCAM":
            new_source = "" if new_device else str(webcam_index_input("v3_new_camera_webcam_index"))
        elif new_type == "VIDEO_TEST":
            video_path_key = "v3_new_camera_source_video"
            video_upload_key = "v3_new_camera_video_upload"
            new_source = st.text_input(
                "Đường dẫn video",
                placeholder="videovietnam/video.mp4",
                key=video_path_key,
            )
            st.file_uploader(
                "Chọn video test từ thư mục trên máy:",
                type=["mp4", "avi", "mov", "mkv"],
                key=video_upload_key,
                help="Ch\u1ec9 nh\u1eadn MP4, AVI, MOV ho\u1eb7c MKV; t\u1ed1i \u0111a 200 MiB. T\u1ec7p \u0111\u01b0\u1ee3c l\u01b0u trong uploads/.",
                on_change=_save_test_video_upload_to_path,
                args=(video_upload_key, video_path_key),
            )
            upload_error = st.session_state.get(f"{video_path_key}__upload_error")
            if upload_error:
                st.error(upload_error)
            new_source = str(st.session_state.get(video_path_key, new_source) or "")
        else:
            new_source = ""
        new_fps = st.number_input(
            "FPS suy luận mục tiêu", min_value=1, max_value=60, value=8, key="v3_new_camera_fps"
        )
        create = st.button("Thêm camera ở trạng thái chờ", type="primary", key="v3_create_camera")
        if create:
            try:
                if new_device:
                    new_source = resolve_device(new_device)
                if new_type == "DROIDCAM":
                    new_source = normalize_droidcam_source(new_source, droidcam_port)
                camera_id = cam_system.add_camera(
                    name=new_name,
                    source=new_source,
                    source_type=new_type,
                    webcam_index=int(new_source) if new_source.isdigit() else 0,
                    enabled=True,
                    auto_start=False,
                    inference_fps=int(new_fps),
                )
                st.session_state.preview_cams = list(dict.fromkeys(st.session_state.preview_cams + [camera_id]))
                st.success(f"Đã thêm {camera_id}; camera chưa được kết nối.")
                st.rerun()
            except (ValueError, OSError) as exc:
                st.error(str(exc))

    with st.expander("Camera mặc định", expanded=False):
        defaults = st.multiselect(
            "Danh sách camera mặc định",
            options=all_cam_ids,
            default=[cid for cid in cam_system.default_camera_ids if cid in all_cam_ids],
            key="v3_default_cameras",
        )
        if st.button("Lưu danh sách mặc định", key="v3_save_defaults"):
            cam_system.set_default_cameras(defaults)
            st.success("Đã lưu danh sách mặc định.")

        if is_admin:
            from src.operations import save_startup
            live_ids = [cid for cid, w in cam_system.workers.items()
                        if w.config.enabled and w.config.source_type in ("IP_CAMERA", "WEBCAM", "DROIDCAM")]
            fixed = {cid.strip() for cid in os.getenv("FIREWATCH_START_CAMERAS", "").split(",")}
            choices = [cid for cid in live_ids if cid not in fixed]
            if fixed.intersection(live_ids):
                st.caption("Tự bật theo cấu hình trạm · " + ", ".join(sorted(fixed.intersection(live_ids))))
            selected = st.multiselect("Tự kết nối khi mở trạm", choices,
                                      default=[cid for cid in startup_cameras(cam_system) if cid in choices])
            if st.button("Lưu chế độ tự kết nối"):
                check_access("admin")
                save_startup(cam_system, selected)
                accounts.audit(actor, "Camera tự kết nối", ", ".join(selected))
                st.success("Đã lưu. Áp dụng từ lần mở trạm tiếp theo.")

    edit_id = st.session_state.edit_camera_id
    if edit_id not in cam_system.workers:
        return
    worker = cam_system.workers[edit_id]
    config = worker.config
    render_html(f'<div class="fw3-section-title">Cấu hình {esc(edit_id)} · {esc(config.name)}</div>')
    active_section = st.radio(
        "Khu vực cấu hình camera",
        ["Thông tin cơ bản", "Vị trí & bản đồ", "Nâng cao"],
        horizontal=True,
        label_visibility="collapsed",
        key=f"v3_camera_section_{edit_id}",
    )
    if active_section == "Thông tin cơ bản":
        name = st.text_input("Tên camera", value=config.name, key=f"v3_name_{edit_id}")
        source_types = ["UNASSIGNED"] + SOURCE_TYPES
        current_type = config.source_type if config.source_type in source_types else "VIDEO_TEST"
        source_type, selected_device = camera_source_picker(
            f"v3_source_type_{edit_id}", source_types, current_type, devices)
        source_reference = getattr(config, "source_reference", "") or config.source
        droidcam_port = 4747
        if source_type == "IP_CAMERA":
            source = st.text_input(
                "Tham chiếu biến môi trường RTSP",
                value=source_reference if source_reference.startswith("env:") else "",
                placeholder="env:CAMERA_RTSP_CAM01",
                key=f"v3_source_{edit_id}",
                help="Không lưu URL chứa thông tin đăng nhập trực tiếp trong giao diện.",
            )
        elif source_type == "DROIDCAM":
            droidcam_host_default = ""
            try:
                droidcam_url = urlsplit(normalize_droidcam_source(source_reference))
                droidcam_host_default = droidcam_url.hostname or ""
                droidcam_port = droidcam_url.port or 4747
            except ValueError:
                pass
            droidcam_col, port_col = st.columns([2, 1])
            with droidcam_col:
                source = st.text_input(
                    "IP Wi-Fi trên điện thoại DroidCam",
                    value=droidcam_host_default,
                    placeholder="192.168.1.50",
                    key=f"v3_droidcam_host_{edit_id}",
                    help="Điện thoại và máy tính cần cùng mạng; mở DroidCam trên điện thoại trước khi kết nối.",
                )
            with port_col:
                droidcam_port = int(st.number_input(
                    "Cổng DroidCam", min_value=1024, max_value=65535,
                    value=droidcam_port, key=f"v3_droidcam_port_{edit_id}",
                ))
            st.caption("Luồng video trực tiếp dùng đường dẫn /video; cổng mặc định là 4747.")
        elif source_type == "WEBCAM":
            default_index = config.webcam_index if config.source_type == "WEBCAM" else 0
            source = "" if selected_device else str(webcam_index_input(f"v3_webcam_index_{edit_id}", default_index))
        elif source_type == "VIDEO_TEST":
            video_path_key = f"v3_video_source_{edit_id}"
            video_upload_key = f"v3_video_upload_{edit_id}"
            source = st.text_input(
                "Đường dẫn video",
                value=config.source if config.source_type == "VIDEO_TEST" else "",
                key=video_path_key,
            )
            st.file_uploader(
                "Chọn video test từ thư mục trên máy:",
                type=["mp4", "avi", "mov", "mkv"],
                key=video_upload_key,
                help="Ch\u1ec9 nh\u1eadn MP4, AVI, MOV ho\u1eb7c MKV; t\u1ed1i \u0111a 200 MiB. T\u1ec7p \u0111\u01b0\u1ee3c l\u01b0u trong uploads/.",
                on_change=_save_test_video_upload_to_path,
                args=(video_upload_key, video_path_key),
            )
            upload_error = st.session_state.get(f"{video_path_key}__upload_error")
            if upload_error:
                st.error(upload_error)
            source = str(st.session_state.get(video_path_key, source) or "")
        else:
            source = ""
            st.caption("Nguồn sẽ được gỡ. Camera không thể kết nối cho tới khi gán một nguồn hợp lệ.")

        enabled = st.checkbox("Cho phép camera được kết nối", value=config.enabled, key=f"v3_enabled_{edit_id}")
        telegram_enabled = st.checkbox(
            "Gửi cảnh báo Telegram cho camera này",
            value=config.telegram_enabled,
            key=f"v3_telegram_enabled_{edit_id}",
        )
        if worker.running:
            st.warning("Lưu nguồn hoặc tên camera sẽ ngắt camera này. Hãy kết nối lại thủ công sau khi lưu.")
        if st.button("Lưu thông tin cơ bản", type="primary", key=f"v3_save_basic_{edit_id}"):
            try:
                if selected_device:
                    source = resolve_device(selected_device)
                if source_type == "DROIDCAM":
                    source = normalize_droidcam_source(source, droidcam_port)
                if source_type == "UNASSIGNED":
                    cam_system.detach_camera_source(edit_id)
                    config.name = name.strip() or edit_id
                    config.enabled = bool(enabled)
                    cam_system._persist_camera_config(config)
                else:
                    cam_system.update_camera_source(
                        cam_id=edit_id,
                        new_name=name,
                        new_source=source,
                        source_type=source_type,
                        webcam_index=int(source) if source.isdigit() else 0,
                        enabled=enabled,
                        auto_reconnect=config.auto_reconnect,
                        auto_restart=False,
                        source_reference=source if source_type in ("IP_CAMERA", "DROIDCAM") else None,
                    )
                cam_system.set_camera_telegram_enabled(edit_id, telegram_enabled)
                st.success("Đã lưu cấu hình. Camera không tự kết nối lại.")
                st.rerun()
            except (ValueError, OSError) as exc:
                st.error(str(exc))

    elif active_section == "Vị trí & bản đồ":
        render_camera_location_editor(edit_id)

    else:
        fps, reconnect = st.columns(2)
        with fps:
            target_fps = st.number_input(
                "FPS suy luận mục tiêu",
                min_value=1,
                max_value=60,
                value=int(config.inference_fps),
                key=f"v3_camera_fps_{edit_id}",
            )
            if st.button("Lưu FPS", key=f"v3_save_fps_{edit_id}"):
                try:
                    cam_system.update_camera_inference_fps(edit_id, int(target_fps))
                    st.success("Đã lưu FPS mục tiêu.")
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))
        with reconnect:
            auto_reconnect = st.checkbox(
                "Tự kết nối lại khi mất tín hiệu",
                value=config.auto_reconnect,
                key=f"v3_auto_reconnect_{edit_id}",
            )
            if st.button("Lưu cài đặt kết nối", key=f"v3_save_reconnect_{edit_id}"):
                config.auto_reconnect = bool(auto_reconnect)
                cam_system._persist_camera_config(config)
                st.success("Đã lưu cài đặt kết nối; worker hiện tại được giữ nguyên.")
                st.rerun()

        zones_text = "\n".join(
            f"{zone[0]:.3f}, {zone[1]:.3f}, {zone[2]:.3f}, {zone[3]:.3f}"
            for zone in config.exclusion_zones
        )
        roi_text = st.text_area(
            "Vùng loại trừ ROI (x1, y1, x2, y2, mỗi dòng một vùng)",
            value=zones_text,
            key=f"v3_roi_{edit_id}",
        )
        if st.button("Lưu vùng ROI", key=f"v3_save_roi_{edit_id}"):
            parsed: List[Tuple[float, float, float, float]] = []
            try:
                for line in roi_text.splitlines():
                    if not line.strip():
                        continue
                    coordinates = tuple(float(value.strip()) for value in line.split(","))
                    if len(coordinates) != 4 or any(value < 0 or value > 1 for value in coordinates):
                        raise ValueError("Mỗi vùng cần bốn tọa độ từ 0 đến 1.")
                    parsed.append(coordinates)
                cam_system.update_camera_roi(edit_id, parsed)
                st.success(f"Đã lưu {len(parsed)} vùng ROI.")
                st.rerun()
            except ValueError as exc:
                st.error(f"ROI không hợp lệ: {exc}")

        if config.source_type == "WEBCAM":
            st.caption("Để kiểm tra webcam, dùng Kết nối tại trang Giám sát camera.")
        elif st.button("Kiểm tra kết nối nguồn", key=f"v3_test_connection_{edit_id}"):
            ok, message, preview = cam_system.test_camera_connection(edit_id)
            if ok:
                st.success(message)
                st.image(preview, use_container_width=True)
            else:
                st.error(message)
        with st.expander("Vùng thao tác nguy hiểm", expanded=False):
            st.warning("Gỡ nguồn hoặc xóa cấu hình không xóa lịch sử sự kiện đã ghi.")
            confirm_detach = st.checkbox("Xác nhận gỡ nguồn tín hiệu", key=f"v3_confirm_detach_{edit_id}")
            if st.button("Gỡ nguồn camera", key=f"v3_detach_{edit_id}", disabled=not confirm_detach):
                cam_system.detach_camera_source(edit_id)
                st.success("Đã gỡ nguồn. Lịch sử sự kiện được giữ nguyên.")
                st.rerun()
            confirm_delete = st.checkbox("Xác nhận xóa cấu hình camera", key=f"v3_confirm_delete_{edit_id}")
            if st.button(
                "Xóa cấu hình camera",
                key=f"v3_delete_{edit_id}",
                disabled=(not confirm_delete or len(cam_system.camera_configs) <= 1),
            ):
                if cam_system.remove_camera(edit_id):
                    st.session_state.preview_cams = [cid for cid in st.session_state.preview_cams if cid != edit_id]
                    st.session_state.selected_cams = [cid for cid in st.session_state.selected_cams if cid != edit_id]
                    st.session_state.pending_cams = [cid for cid in st.session_state.pending_cams if cid != edit_id]
                    st.session_state.edit_camera_id = None
                    st.success("Đã xóa cấu hình camera; lịch sử sự kiện không bị xóa.")
                    st.rerun()


@st.cache_data(ttl=5, show_spinner=False)
def resource_sample(folder: str):
    return resources(folder)


@st.fragment(run_every=5.0)
def render_station_health():
    check_access("admin")
    monitor = cam_system.incidents
    st.markdown("#### Sức khỏe hệ thống")
    usage = resource_sample(str(monitor.folder))
    cpu, ram, gpu, disk = st.columns(4)
    cpu.metric("CPU", f"{usage['cpu']:.0f}%" if usage["cpu"] is not None else "—")
    ram.metric("RAM", f"{usage['memory']:.0f}%" if usage["memory"] is not None else "—")
    gpu.metric("GPU NVIDIA · đầu tiên", usage["gpu"] or "—")
    disk.metric("Ổ video còn trống", f"{usage['free']:.1f} GB")
    if usage["low"]:
        st.warning("Ổ lưu video sắp hết dung lượng.")
    st.caption("Cập nhật mỗi 5 giây. Dấu gạch ngang cho biết chưa lấy được số liệu.")
    if st.button("Kiểm tra hệ thống", key="station_self_check", type="primary"):
        st.session_state["station_report"] = (datetime.now().strftime("%H:%M:%S"), inspect_station(cam_system))
    if "station_report" in st.session_state:
        stamp, report = st.session_state["station_report"]
        st.caption(f"Kiểm tra lúc {stamp} · Không mở camera, phát âm thanh hoặc gửi tin thử.")
        st.table(pd.DataFrame([{"Hạng mục": name, "Kết quả": "Đạt" if ok else "Cần kiểm tra"}
                               for name, ok in report.items()]).set_index("Hạng mục"))
    active = [s for s in cam_system.get_all_snapshots() if cam_system.workers[s["cam_id"]].running]
    if active:
        st.table(pd.DataFrame([{
            "Camera": s["cam_id"], "Trạng thái": s["status"],
            "FPS hình": format_camera_metric(s.get("actual_capture_fps")),
            "FPS AI": format_camera_metric(s.get("actual_inference_fps")),
            "AI": s["ai_health"],
            "Lệnh còi gần nhất (ms)": cam_system.alert_manager.last_alarm_ms.get(s["cam_id"])
        } for s in active]).set_index("Camera"))
        st.caption("Độ trễ lệnh còi tính từ khung hình đủ điều kiện đến lúc phần mềm yêu cầu phát âm thanh. Chưa đo thời điểm loa thực sự phát.")
    history = cam_system.telegram_alerts.equipment_history()
    if history:
        with st.expander("Thông báo thiết bị qua Telegram · 5 lần gần nhất"):
            for created, message, state in history:
                st.write(f"{format_display_timestamp(created)} · {_telegram_delivery_label_vi(state)}")
                st.caption(message)
    st.markdown("#### Lưu trữ video minh chứng")
    days = retention_days()
    st.caption(f"Tự dọn video đã xử lý sau {days} ngày." if days else "Tự dọn video đang tắt.")
    if monitor.last_cleanup is not None:
        count, size = monitor.last_cleanup
        st.caption(f"Lần dọn gần nhất · {count} video · {size / 1048576:.1f} MB")
    preview_days = st.number_input("Xem thử thời hạn lưu (ngày)", min_value=1, value=days or 30,
                                   key="storage_preview_days")
    if st.button("Ước tính dung lượng có thể dọn", key="storage_preview"):
        count, size = expired_clips(monitor, preview_days)
        st.session_state["storage_estimate"] = (preview_days, count, size)
    if "storage_estimate" in st.session_state:
        age, count, size = st.session_state["storage_estimate"]
        st.info(f"{count} video đã xử lý quá {age} ngày · {size / 1048576:.1f} MB. Chưa xóa tệp nào.")
    st.caption("Đặt FIREWATCH_CLIP_DAYS khi khởi chạy để bật dọn tự động. Video đang chờ xử lý được giữ lại.")
    ids = startup_cameras(cam_system)
    st.caption("Camera tự kết nối khi khởi động trạm · " + (", ".join(ids) if ids else "Đang tắt"))


def render_system_settings_page() -> None:
    active_section = st.radio(
        "Khu vực cài đặt",
        ["Cấu hình chung", "Mô hình AI", "Hiệu năng", "Thông báo", "Chẩn đoán hệ thống"],
        horizontal=True,
        label_visibility="collapsed",
        key="v3_system_settings_section",
    )
    section_descriptions = {
        "Cấu hình chung": "Âm thanh cảnh báo và trạng thái vận hành thực tế của các camera.",
        "Mô hình AI": "Checkpoint đang dùng và các tham số nhận diện do hệ thống hỗ trợ.",
        "Hiệu năng": "Chế độ xử lý và chỉ số lấy từ cấu hình worker hiện tại.",
        "Thông báo": "Chỉ cảnh báo từ video kiểm thử có nhãn [DIỄN TẬP]. Telegram được gửi khi lên cấp 2 nếu đã bật kênh.",
        "Chẩn đoán hệ thống": "Thông tin backend, worker camera và nhật ký đã lọc thông tin nhạy cảm.",
    }
    render_html(
        '<div class="fw-settings-section-header">'
        f'<strong>{esc(active_section)}</strong>'
        f'<span>{esc(section_descriptions[active_section])}</span>'
        '</div>'
    )
    if active_section == "Cấu hình chung":
        st.markdown("#### Âm thanh cảnh báo")
        def apply_station_mute():
            check_access("admin")
            muted = st.session_state.v3_mute_audio
            cam_system.settings.mute_audio = muted
            cam_system.alert_manager.update_config(muted)
            accounts.audit(actor, "station.mute", str(muted))

        st.session_state.v3_mute_audio = cam_system.settings.mute_audio
        st.checkbox(
            "Tắt âm thanh cảnh báo, còi và giọng nói",
            key="v3_mute_audio",
            on_change=apply_station_mute,
        )
        st.markdown("#### Trạng thái vận hành")
        st.caption("Mở trang hoặc chuyển trang không tự kết nối camera.")
        st.write(f"Camera đang chạy: {len(_running_camera_ids())} / {total_configured_cams}")

    elif active_section == "Mô hình AI":
        active_path = (
            getattr(cam_system.detector, "resolved_path", None)
            or getattr(cam_system.detector, "requested_path", None)
            or cam_system.settings.model_path
        )
        model_choices = get_available_model_choices(active_path)
        current_path = str(Path(active_path).resolve()) if active_path else ""
        labels = list(model_choices)
        current_index = next(
            (index for index, label in enumerate(labels)
             if str(Path(model_choices[label]).resolve()) == current_path),
            0,
        )
        picked_label = st.selectbox(
            "Mô hình phát hiện",
            options=labels,
            index=current_index,
            key="v3_model_choice",
        )
        target_path = model_choices[picked_label]
        target_resolved = str(Path(target_path).resolve())
        if target_resolved == current_path:
            st.session_state.pop("_model_switch_requested_path", None)
        elif st.session_state.get("_model_switch_requested_path") != target_resolved:
            st.session_state["_model_switch_requested_path"] = target_resolved
            switch = cam_system.switch_model(target_path)
            if switch.get("busy"):
                st.session_state.pop("_model_switch_requested_path", None)
            if switch.get("state") == "loading":
                st.info("Đang nạp mô hình nền. Camera và lịch sử vẫn khả dụng.")
            elif switch.get("busy"):
                st.warning("Một yêu cầu nạp mô hình khác đang chạy.")
            elif switch.get("state") == "error":
                st.error(f"Không nạp được mô hình: {switch.get('message', 'Không rõ lỗi')}")

        with st.expander("Thông số nâng cao", expanded=False):
            st.caption("Thay đổi ngưỡng không làm thay đổi bộ dữ liệu hay checkpoint nghiên cứu.")
            cam_system.settings.conf_threshold = st.slider(
                "Ngưỡng tin cậy",
                min_value=0.15,
                max_value=0.90,
                value=float(cam_system.settings.conf_threshold),
                step=0.05,
                key="v3_conf_threshold",
            )
            a, b = st.columns(2)
            with a:
                image_sizes = [320, 416, 512, 640]
                cam_system.settings.imgsz = int(st.selectbox(
                    "Kích thước ảnh suy luận",
                    image_sizes,
                    index=image_sizes.index(cam_system.settings.imgsz) if cam_system.settings.imgsz in image_sizes else 1,
                    key="v3_imgsz",
                ))
                cam_system.settings.suspect_frames_k = int(st.number_input(
                    "Số khung để cảnh báo nghi ngờ",
                    min_value=1,
                    max_value=10,
                    value=int(cam_system.settings.suspect_frames_k),
                    key="v3_suspect_k",
                ))
            with b:
                cam_system.settings.frame_skip = int(st.number_input(
                    "Chu kỳ suy luận khung hình",
                    min_value=1,
                    max_value=6,
                    value=int(cam_system.settings.frame_skip),
                    key="v3_frame_skip",
                ))
                cam_system.settings.confirm_frames_k = int(st.number_input(
                    "Số khung để xác nhận",
                    min_value=int(cam_system.settings.suspect_frames_k),
                    max_value=20,
                    value=max(int(cam_system.settings.confirm_frames_k), int(cam_system.settings.suspect_frames_k)),
                    key="v3_confirm_k",
                ))
            cam_system.settings.window_size_n = int(st.number_input(
                "Cửa sổ kiểm chứng",
                min_value=int(cam_system.settings.confirm_frames_k),
                max_value=30,
                value=max(int(cam_system.settings.window_size_n), int(cam_system.settings.confirm_frames_k)),
                key="v3_window_n",
            ))
            cam_system.settings.alert_cooldown_sec = st.slider(
                "Thời gian chống lặp cảnh báo (giây)",
                min_value=2.0,
                max_value=60.0,
                value=float(cam_system.settings.alert_cooldown_sec),
                step=1.0,
                key="v3_alert_cooldown",
            )

    elif active_section == "Hiệu năng":
        perf_map = {
            "CPU_ECO": "CPU Eco (Tiết kiệm CPU, skip=3)",
            "CPU_BALANCED": "CPU Balanced (Cân bằng đa cam)",
            "CPU_MAX_THROUGHPUT": "CPU Max Throughput (Tối đa FPS CPU)",
            "GPU_REALTIME": "GPU Realtime (RTX 3060 / CUDA FP16)",
            "GPU_HIGH_ACCURACY": "GPU High Accuracy (imgsz=640, skip=1)",
        }
        modes = list(perf_map)
        legacy_to_v2 = {
            "Low Resource": "CPU_ECO",
            "Balanced": "CPU_BALANCED",
            "High Performance": "GPU_REALTIME",
        }
        raw_mode = st.session_state.perf_preset
        current_mode = legacy_to_v2.get(raw_mode, raw_mode)
        if current_mode not in modes:
            current_mode = "CPU_BALANCED"
        picked = st.selectbox(
            "Chế độ hiệu năng",
            modes,
            index=modes.index(current_mode),
            format_func=lambda mode: perf_map[mode],
            key="v3_performance_preset",
        )
        if picked != st.session_state.perf_preset:
            cam_system.apply_performance_preset(picked)
            st.session_state.perf_preset = picked
            st.success(
                f"Đã áp dụng {getattr(cam_system, 'requested_profile', picked)} -> "
                f"effective {getattr(cam_system, 'effective_profile', picked)}. Ngưỡng phát hiện vẫn giữ nguyên."
            )
            st.rerun()
        model_info = cam_system.detector.get_model_info()
        eff_details = getattr(cam_system, "effective_profile_details", {}) or {}
        for warn_msg in eff_details.get("warnings", []):
            st.warning(warn_msg)
        perf_a, perf_b, perf_c, perf_d = st.columns(4)
        perf_a.metric("Độ phân giải suy luận", cam_system.settings.imgsz)
        perf_b.metric("Bỏ qua khung", cam_system.settings.frame_skip)
        perf_c.metric("FPS mục tiêu / camera", cam_system.settings.target_fps_per_cam)
        perf_d.metric("Display FPS Cap", getattr(cam_system.settings, "display_fps_cap", 8.0))
        ort_threads = model_info.get("onnx_intra_op_threads")
        ort_note = f" | ORT intra-op threads: {ort_threads}" if model_info.get("backend") == "onnx-cpu" else ""
        st.caption(
            f"Requested: {getattr(cam_system, 'requested_profile', current_mode)} | "
            f"Effective: {getattr(cam_system, 'effective_profile', current_mode)} | "
            f"Backend: {model_info.get('backend', 'pytorch')} | Device: {model_info.get('device', 'cpu')}"
            f"{ort_note}. Số FPS hiển thị là kết quả đo ở worker, không phải cam kết trước."
        )

    elif active_section == "Thông báo":
        render_webpush_settings()

    else:
        render_station_health()
        model_info = cam_system.detector.get_model_info()
        st.caption(f"Thiết bị suy luận · {model_info.get('device', 'Chưa xác định')} · "
                   f"{total_configured_cams} camera được cấu hình.")
        with st.expander("Nhật ký vận hành", expanded=False):
            logs = cam_system.get_recent_logs(limit=50)
            st.text_area("Thông tin đã che thông tin đăng nhập RTSP", value="\n".join(logs), height=220, disabled=True)


def render_telegram_page() -> None:
    telegram = cam_system.telegram_alerts
    if getattr(telegram, "resume_error", ""):
        st.warning(telegram.resume_error)
    summary = _telegram_summary(cam_system)
    if cam_system.two_level.mode == "DRILL":
        st.warning("Đang tạm dừng gửi Telegram từ camera trực tiếp.")
    elif summary["state"] == "ENABLED":
        st.success("Telegram đã kết nối. Camera đã bật Telegram gửi ảnh ngay khi xác nhận lửa hoặc khói. Chỉ nghi ngờ mới chờ tối đa 10 giây.")
    else:
        st.warning("Telegram chưa sẵn sàng. Kiểm tra kết nối và bật cảnh báo.")
    connection_result = st.session_state.pop("v3_telegram_connection_result", None)
    if connection_result is not None:
        st.session_state["v3_telegram_bot_token"] = ""
        st.session_state["v3_telegram_chat_id"] = ""
    label = TELEGRAM_STATE_LABELS_VI.get(summary["state"], summary["state"])
    left, right = st.columns([1.05, 0.95], gap="medium")
    with left:
        with st.container(border=True):
            render_html(
                '<div class="fw3-section-title">Kết nối Telegram</div>'
                '<div class="fw3-alert-meta">Telegram là kênh gửi cảnh báo chính. '
                'Kiểm tra sẽ gửi một tin thử tới Chat ID đã cấu hình.</div>'
            )
            state_color = "#22C55E" if summary["state"] == "ENABLED" else (
                "#EF4444" if summary["state"] in ("ERROR", "BACKEND UNAVAILABLE") else "#F59E0B"
            )
            render_html(
                f'<div class="fw-telegram-state"><span class="fw3-state">'
                f'<span class="fw3-dot" style="background:{state_color};"></span>'
                f'<b>{esc(label)}</b></span></div>'
            )
            if not summary["api_ready"]:
                st.error(summary["diagnostic"])
            if not os.getenv("FIREWATCH_API_TOKEN", ""):
                st.error("Thiếu FIREWATCH_API_TOKEN. Hãy cấu hình service API trước khi quản lý Telegram.")

            with st.form("v3_telegram_connect_form"):
                st.markdown("#### Bot và đích nhận")
                st.caption("Bot token được che và sẽ được xóa khỏi biểu mẫu sau khi kết nối thành công.")
                token = st.text_input("Bot token", type="password", autocomplete="off",
                                      key="v3_telegram_bot_token")
                chat_id = st.text_input(
                    "Chat ID hoặc group ID",
                    help="Group ID âm được hỗ trợ.",
                    key="v3_telegram_chat_id",
                )
                remember_bot = st.checkbox("Tự kết nối lại khi mở trạm · bảo vệ bằng tài khoản Windows",
                                           value=os.name == "nt", disabled=os.name != "nt")
                connect = st.form_submit_button(
                    "Kiểm tra kết nối và bật cảnh báo",
                    type="primary",
                    use_container_width=True,
                )
            if connect:
                payload = {}
                if token.strip():
                    payload["token"] = token.strip()
                if chat_id.strip():
                    payload["chat_id"] = chat_id.strip()
                if not (payload.get("token") or telegram.token):
                    st.error("Nhập Bot token để kiểm tra kết nối Telegram.")
                elif not (payload.get("chat_id") or telegram.chat_id):
                    st.error("Nhập Chat ID hoặc group ID để kiểm tra kết nối Telegram.")
                else:
                    try:
                        result = _telegram_api_request("/api/telegram/connect", payload)
                    except Exception as exc:
                        st.error("Không kết nối được Telegram: " + str(exc))
                    else:
                        from src.station_resume import remember
                        telegram.resume_error = ""
                        try:
                            remember(telegram, remember_bot)
                        except (KeyError, OSError):
                            telegram.resume_error = "Đã bật Telegram nhưng không lưu được cấu hình tự kết nối."
                        st.session_state["v3_telegram_connection_result"] = result
                        st.rerun()

            if connection_result is not None:
                st.success("Telegram đã xác nhận tin kiểm tra và cảnh báo đã được bật.")
                st.caption(
                    f"Tin kiểm tra #{connection_result.get('test_id')} · API xác nhận "
                    f"{format_display_timestamp(connection_result.get('acknowledged_at'))}"
                )

            if telegram.enabled:
                if st.button("Tắt cảnh báo Telegram", key="v3_telegram_disable"):
                    try:
                        _telegram_api_request("/api/telegram/disable")
                        st.success("Đã tắt Telegram.")
                        st.rerun()
                    except Exception as exc:
                        st.error("Không tắt được Telegram: " + str(exc))
            elif not telegram.token or not telegram.chat_id:
                st.info("Chưa cấu hình bot và đích nhận trong service environment hoặc biểu mẫu phía trên.")
            else:
                st.caption("Thông tin đăng nhập đang được giữ trong bộ nhớ backend; giá trị bí mật không được hiển thị lại.")

    with right:
        with st.container(border=True):
            render_html('<div class="fw3-section-title">Tình trạng giao nhận</div>')
            metric_left, metric_right = st.columns(2)
            metric_left.metric("Đang chờ", summary["pending"])
            metric_right.metric("Lỗi / chưa rõ", summary["failed"])
            st.caption(
                "Telegram API acknowledgment gần nhất: "
                + (format_display_timestamp(summary["last_ack"]) if summary["last_ack"] else "Chưa có")
            )
            if summary.get("last_test"):
                test_status, test_ack, used_service, test_error = summary["last_test"]
                st.caption(
                    "Kiểm tra gần nhất: " + str(test_status)
                    + (" · API xác nhận " + format_display_timestamp(test_ack) if test_ack else "")
                    + (" · " + str(test_error) if test_error else "")
                )
            elif summary["state"] == "ENABLED":
                st.caption("Dispatcher đang bật; lịch sử API acknowledgment bên dưới được lưu riêng theo từng cảnh báo.")

        with st.expander("Lịch sử giao nhận và lỗi", expanded=True):
            with telegram._connection() as conn:
                rows = conn.execute(
                    "SELECT d.event_id,e.camera_name,e.label,d.event_confirmed_at,d.queued_at,"
                    "d.attempt_started_at,d.telegram_acknowledged_at,d.status,d.attempt_count,"
                    "d.error_category,d.error_message FROM alert_deliveries d "
                    "JOIN alert_logs e ON e.id=d.event_id WHERE d.channel='telegram' "
                    "ORDER BY d.queued_at DESC LIMIT 100"
                ).fetchall()
                tests = conn.execute(
                    "SELECT requested_at,status,acknowledged_at,error_category "
                    "FROM telegram_test_deliveries ORDER BY test_id DESC LIMIT 10"
                ).fetchall()
            if rows:
                display_rows = []
                for row in rows:
                    item = list(row)
                    for index in (3, 4, 5, 6):
                        item[index] = format_display_timestamp(item[index]) if item[index] else "Chưa có"
                    display_rows.append(item)
                st.dataframe(
                    pd.DataFrame(display_rows, columns=[
                        "ID sự kiện", "Camera", "Loại", "Thời điểm xác nhận", "Xếp hàng",
                        "Bắt đầu gửi", "Telegram xác nhận", "Trạng thái", "Số lần thử", "Mã lỗi", "Chi tiết lỗi",
                    ]),
                    use_container_width=True,
                    hide_index=True,
                )
            else:
                st.info("Chưa có lịch sử giao Telegram.")
            if tests:
                st.markdown("**Tin kiểm tra (không phải sự kiện cháy)**")
                display_tests = [
                    [
                        format_display_timestamp(row[0]) if row[0] else "Chưa có",
                        row[1],
                        format_display_timestamp(row[2]) if row[2] else "Chưa có",
                        row[3],
                    ]
                    for row in tests
                ]
                st.dataframe(
                    pd.DataFrame(display_tests, columns=["Yêu cầu lúc", "Trạng thái", "API xác nhận", "Mã lỗi"]),
                    use_container_width=True,
                    hide_index=True,
                )
_display_client_id = st.session_state.setdefault(
    "display_client_id", __import__("uuid").uuid4().hex[:12]
)
_visible_preview_ids = visible_preview_ids(
    st.session_state.preview_cams,
    normalize_preview_layout_count(st.session_state.get("preview_layout_count")),
) if st.session_state.nav_page == "Giám sát camera" else []
cam_system.set_displayed_cameras(_visible_preview_ids, client_id=_display_client_id)
_selected_camera_count = len(_visible_preview_ids)
_active_preview_ids = active_preview_ids(cam_system.workers, _visible_preview_ids)
_fast_grid = 2 <= len(_active_preview_ids) <= 4 and _selected_camera_count <= 4
_refresh_floor = {1: 0.10, 2: 0.15, 4: 0.30, 6: 0.40, 9: 0.50}.get(
    _selected_camera_count, 0.15
)
_selected_camera_running = bool(_active_preview_ids)
_live_interval = (
    max(_refresh_floor, float(cam_system.settings.ui_refresh_sec))
    if _selected_camera_running else None
)
_focused_id = focused_camera_id(cam_system.workers, _visible_preview_ids)
_live_alert_interval = 1.0


@st.fragment(run_every=1.0 / min(12.0, float(cam_system.settings.display_fps_cap) or 12.0))
def render_grid_images(image_slots):
    """Replace only the images, sharing one access check per grid refresh."""
    check_access("admin", "manager")
    for cid, slot in image_slots.items():
        with slot.container():
            render_camera_frame(cam_system.workers[cid].get_snapshot(), compact=True)


@st.fragment(run_every=_live_interval)
def render_live_camera_feed_fragment() -> None:
    """Refresh visible previews without changing worker selection or lifecycle."""
    check_access("admin", "manager")
    preview_ids = visible_preview_ids(
        st.session_state.preview_cams,
        normalize_preview_layout_count(st.session_state.get("preview_layout_count")),
    )
    client_id = st.session_state.setdefault(
        "display_client_id", __import__("uuid").uuid4().hex[:12]
    )
    cam_system.set_displayed_cameras(preview_ids, client_id=client_id)
    live_snaps = cam_system.get_selected_snapshots(preview_ids)
    render_camera_workspace_grid(
        live_snaps,
        show_controls=(is_admin and st.session_state.nav_page == "Giám sát camera"),
    )


@st.fragment(run_every=_live_alert_interval)
def render_live_alert_panel_fragment() -> None:
    """Refresh only the compact recent alert panel."""
    check_access("admin", "manager")
    render_recent_alerts(limit=4)


@st.fragment(run_every=1.0)
def render_technical_faults():
    check_access()
    metrics = cam_system.get_system_metrics()
    render_station_status(metrics)
    suspects = [cam_system.workers[cid].config for cid in metrics.get("suspect_cameras", [])
                if cid in cam_system.workers and cam_system.workers[cid].config.source_type != "VIDEO_TEST"]
    if suspects:
        zones = [f"{cfg.cam_id} · {cfg.zone_name}" for cfg in suspects]
        render_html(f'<div role="alert" class="fw-notice suspect"><b>Nghi vấn · AI đang xác minh</b> · '
                    f'{esc(" / ".join(zones))}</div>')
    sirens = cam_system.alert_manager.active_sirens()
    # The two-level panel owns escalation. A raw verifier signal is private to the operator.
    mode, affected = alert_mode([], cam_system.workers, sirens)
    if mode == "live":
        events = []
        for cid in affected:
            worker = cam_system.workers.get(cid)
            if worker:
                events.append(dict(camera_name=cid, detection_floor=worker.config.floor,
                                   detection_area=worker.config.name, label=worker.get_snapshot()["primary_label"]))
        # Keep the recorded location visible while the siren remains active after detection ends.
        pending = {key: source.replace("[KIỂM THỬ] ", "", 1) for key, source in sirens.items()
                   if source.startswith("[KIỂM THỬ] ") == (mode == "demo")
                   and source.replace("[KIỂM THỬ] ", "", 1) not in affected}
        try:
            stored = cam_system.event_db.alarm_locations([key for key in pending if key > 0])
        except sqlite3.Error:
            stored = {}
        for key, cid in pending.items():
            events.append(stored.get(key) or dict(camera_name=cid))
        render_detection_locations(events, mode == "demo")
        render_exit_guide(mode == "demo")
        render_plan_picker("active")
    for key, cid in sirens.items():
        text, details, mute = st.columns([3, 1, 1])
        text.error(f"Còi cảnh báo · {cid} · " + (f"Hồ sơ #{key}" if key > 0 else "Chưa có mã hồ sơ"))
        if key > 0 and details.button("Xử lý", key=f"live_detail_{key}", use_container_width=True):
            st.session_state.modal_event_id = key
            st.rerun()
        if mute.button("Tắt còi", key=f"live_mute_{key}", use_container_width=True):
            silence_one(key)
    if cam_system.incidents.alert_error:
        st.error(cam_system.incidents.alert_error)
    if cam_system.incidents.disk_warning:
        st.warning(cam_system.incidents.disk_warning)
    tg = cam_system.telegram_alerts
    if tg.enabled and getattr(tg, "resume_error", "") and not tg.service_credentials_tested:
        st.warning(tg.resume_error)
    for camera, reasons in cam_system.incidents.faults.items():
        critical = any(reason.startswith(("Mất tín hiệu", "AI ")) for reason in reasons)
        show = st.error if critical else st.warning
        show(f"Cảnh báo kỹ thuật · {camera} · " + " · ".join(reasons))


if st.session_state.nav_page not in PAGES[web_role]:
    st.stop()
if st.session_state.modal_event_id is not None:
    open_alert_modal(int(st.session_state.modal_event_id))

from src.two_level_ui import panel
panel(cam_system, web_token, history=st.session_state.nav_page == "Cảnh báo & lịch sử")
render_technical_faults()
if st.session_state.nav_page == "Tổng quan":
    render_overview_page()
elif st.session_state.nav_page == "Giám sát camera":
    render_monitoring_page()
elif st.session_state.nav_page == "Cảnh báo & lịch sử":
    render_alert_history_page()
elif st.session_state.nav_page == "Quản lý camera":
    render_camera_management_page()
elif st.session_state.nav_page == "Kết nối Telegram":
    render_telegram_page()
elif st.session_state.nav_page == "Cài đặt hệ thống":
    render_system_settings_page()
elif st.session_state.nav_page == "Quản trị trạm":
    admin_panel(cam_system, accounts, local_session)
