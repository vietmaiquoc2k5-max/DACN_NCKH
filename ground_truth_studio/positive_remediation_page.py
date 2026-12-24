"""Role-specific Studio pages for positive event remediation."""
import json
import os
import sqlite3

import streamlit as st
from streamlit.logger import get_logger

from ground_truth_studio.official_event_workflow import OfficialEventWorkflow
from ground_truth_studio.positive_remediation import REVIEW_ROLES, REVIEWED, SUBMITTED, TASKS, PositiveRemediation
from src.scientific_gate_scope import pinned_json
from src.trust_verifier import canonical_json_bytes

REMEDIATION_PAGE = "Điều phối chỉnh lý dương tính"
SUPPLEMENT_PAGE = "Bổ sung review được giao"
READ_ERRORS = (OSError, ValueError, PermissionError, KeyError, TypeError)
LOGGER = get_logger(__name__)
OBSERVATIONS = {"UNRESOLVED": "Chưa đủ bằng chứng", "FIRE": "FIRE", "SMOKE": "SMOKE"}


def _coordination(service, token, official=None):
    event_id = st.selectbox("Sự kiện cần xử lý", tuple(TASKS))
    try:
        details = service.inspect(token, event_id)
    except READ_ERRORS as exc:
        st.error(f"Chưa đối chiếu được hồ sơ: {exc}")
        return
    left, right = st.columns(2)
    for column, slot in zip((left, right), sorted(REVIEW_ROLES)):
        info = details["reviewers"][slot]
        column.subheader("Reviewer A" if slot == "annotator_01" else "Reviewer B")
        column.caption(info.get("actor") or "Chưa có reviewer")
        column.json(info)
    if not details["distinct_people_registered"]:
        st.warning("Chưa đối chiếu được ba danh tính khai báo khác nhau.")
    st.caption("Marker và tài khoản xác minh provenance kỹ thuật. Cần xác nhận độc lập thực tế riêng.")
    if details["assigned_slot"]:
        actor = details["reviewers"][details["assigned_slot"]].get("actor")
        st.write(f"Nhiệm vụ bổ sung có thể giao cho {actor or details['assigned_slot']}.")
    else:
        st.info("Hai bản SMOKE hiện hành được giữ nguyên. Tiếp tục theo quy trình ký khi scope đủ điều kiện.")
    if details["amendment"]:
        with st.expander(f"Yêu cầu #{details['amendment']['request_id']} · Hai bản khóa đã đối chiếu"):
            st.json(details["amendment"])
    if details["workflow_records"]:
        with st.expander("Lịch sử giao nhiệm vụ và bổ sung"):
            st.json(details["workflow_records"])
    finished = {row["task_id"] for row in details["workflow_records"] if row["action"] == REVIEWED}
    pending = [row["task_id"] for row in details["workflow_records"]
               if row["action"] == SUBMITTED and row["task_id"] not in finished]
    if pending:
        with st.form(f"positive_evidence_review_{event_id}", enter_to_submit=False):
            selected = st.selectbox("Bổ sung chờ xử lý", pending)
            disposition = st.radio("Xử lý bổ sung", ["Giữ làm chứng cứ", "Cần thêm bằng chứng"])
            review_ref = st.text_input("Tham chiếu quyết định xử lý")
            review = st.form_submit_button("Ghi xử lý bổ sung")
        if review:
            try:
                code = "RETAIN_REFERENCE" if disposition == "Giữ làm chứng cứ" else "NEEDS_MORE_EVIDENCE"
                service.review_supplement(token, selected, code, review_ref)
            except READ_ERRORS as exc:
                st.error(str(exc))
            else:
                st.rerun()
    actions = []
    if details["assigned_slot"]:
        actions.append("Giao bổ sung riêng")
    if details["amendment"]:
        actions.append("Giữ FIRE lịch sử làm chứng cứ")
    if actions:
        with st.form(f"positive_remediation_{event_id}", enter_to_submit=False):
            action = st.selectbox("Thao tác tiếp theo", actions)
            evidence_ref = st.text_input("Tham chiếu quyết định hoặc bằng chứng")
            apply = st.form_submit_button("Ghi vào nhật ký chỉnh lý")
        if apply:
            try:
                if action == "Giao bổ sung riêng":
                    service.assign(token, event_id, evidence_ref)
                else:
                    service.retain_pos08_reference(token, evidence_ref)
            except READ_ERRORS as exc:
                st.error(str(exc))
            else:
                st.rerun()
    st.warning("Bản bổ sung và chứng cứ lịch sử chờ thẩm định. Scientific Gate vẫn dùng quy trình chính thức.")
    if official and event_id in official.authority["event_adjudicators"]:
        _official_adjudication(official, token, event_id, details["workflow_records"])
    with st.expander("Đối chiếu receipt độc lập bên ngoài"):
        config = {name: os.environ.get("GT_REMEDIATION_" + name.upper()) for name in
                  ("root_path", "root_sha256", "scope_path", "scope_sha256")}
        missing = [f"GT_REMEDIATION_{name.upper()}" for name, value in config.items()
                   if not value or not value.strip()]
        st.caption("Mục này đối chiếu receipt reviewer với scientific scope Validation V1 do Owner ký. "
                   "Event policy V2 cấu hình quyền phân xử theo sự kiện.")
        if missing:
            st.warning("Quản trị viên cần cấu hình: " + ", ".join(missing))
            return
        external = st.file_uploader("Receipt JSON đã ký", type=["json"], key=f"positive_external_{event_id}")
        if external is not None and st.button("Xác minh chữ ký và provenance"):
            try:
                receipt = _read_receipt(external, "Receipt reviewer")
                result = service.verify_external(token, event_id, receipt, config)
            except READ_ERRORS as exc:
                st.error(f"Không chấp nhận receipt: {exc}")
            else:
                st.info("Chữ ký và provenance khớp. Quyết định công nhận độc lập chờ đúng thẩm quyền.")
                st.json(result)


def _read_receipt(upload, label):
    if upload.size > 512 * 1024:
        raise ValueError(f"{label} vượt quá 512 KiB.")
    try:
        value = json.loads(upload.getvalue())
    except (json.JSONDecodeError, UnicodeError) as exc:
        raise ValueError(f"{label}: hãy tải tệp JSON hợp lệ có nội dung.") from exc
    if not isinstance(value, dict) or not value:
        raise ValueError(f"{label}: hãy tải tệp chứa đối tượng JSON của receipt đã ký.")
    return value


def _official_downloads(official, token):
    for event in official.available_exports(token):
        st.download_button(f"Tải hồ sơ đã phân xử · {event}",
                           canonical_json_bytes(official.export_event(token, event)),
                           file_name=f"{event}_official_evidence.json", mime="application/json",
                           on_click="ignore")


def _official_adjudication(official, token, event_id, records):
    if event_id in official.available_exports(token):
        _official_downloads(official, token)
        return
    submitted = [row["task_id"] for row in records if row["action"] == SUBMITTED]
    with st.form(f"official_event_{event_id}", enter_to_submit=False):
        task_id = st.selectbox("Bổ sung dùng để phân xử", [None, *submitted],
                               format_func=lambda value: value or "Dùng hai bản khóa")
        historical = (st.checkbox("Dùng bản FIRE lịch sử đã ghim") if event_id == "VAL_POS_08_FIRE" else False)
        intervals = st.text_input("Khoảng native PTS (JSON)", placeholder="[[start_pts, end_pts]]",
                                  help="Nhập các cặp số nguyên native PTS từ phần cả hai reviewer đã quan sát.")
        reference = st.text_input("Tham chiếu phân xử chính thức")
        external = st.file_uploader("Receipt nguồn ngoài theo slot (JSON)", type=["json"])
        approve = st.form_submit_button("Ghi phân xử bằng chứng theo sự kiện")
    if approve:
        try:
            if not intervals.strip():
                raise ValueError("Hãy nhập Khoảng native PTS (JSON) theo dạng [[start_pts, end_pts]].")
            try:
                parsed = json.loads(intervals)
            except json.JSONDecodeError as exc:
                raise ValueError("Khoảng native PTS phải là JSON hợp lệ, theo dạng [[start_pts, end_pts]].") from exc
            if not isinstance(parsed, list) or not parsed:
                raise ValueError("Hãy nhập ít nhất một khoảng native PTS theo dạng [[start_pts, end_pts]].")
            receipts = _read_receipt(external, "Receipt nguồn ngoài") if external is not None else None
            official.approve_event(token, event_id, parsed, reference, task_id=task_id,
                                   historical_fire=historical, external=receipts)
        except READ_ERRORS as exc:
            st.error(str(exc))
        else:
            st.rerun()


def _supplement(service, token, videos, server_factory, official=None):
    if official:
        _official_downloads(official, token)
    try:
        tasks = service.own_tasks(token)
    except sqlite3.Error:
        LOGGER.exception("Cannot load positive supplement assignments")
        st.error("Chưa đọc được nhiệm vụ từ SQLite. Hãy thử lại sau.")
        return
    active = {row["task_id"]: row["video_id"] for row in tasks if not row["submitted"]}
    closed = [row["video_id"] for row in tasks if row["submitted"]]
    if closed:
        st.success("Đã gửi bằng chứng bổ sung: " + ", ".join(closed))
    if not active:
        if not closed:
            st.info("Chưa có nhiệm vụ bổ sung được giao.")
        return
    task_id = st.selectbox("Video được giao", tuple(active), format_func=active.get)
    try:
        video_id, source, ticks = service.task_source(token, task_id)
    except READ_ERRORS as exc:
        st.error(str(exc))
        return
    except sqlite3.Error:
        LOGGER.exception("Cannot load positive supplement source for task %s", task_id)
        st.error("Chưa đọc được nhiệm vụ từ SQLite. Hãy thử lại sau.")
        return
    st.caption("Chỉ ghi những gì ngài trực tiếp quan sát. Bản bổ sung được lưu riêng với bản khóa.")
    player_key = f"positive_supplement_player_{task_id}"
    video = service.repo.video(video_id)
    if st.button("Mở nguồn để kiểm định", key=f"play_{task_id}"):
        try:
            meta = videos.inspect(video)
            if meta["source_sha256"] != source:
                raise ValueError("Nguồn trình phát không khớp nhiệm vụ.")
            path = videos.playback_path(video, meta)
            if official:
                official.begin_blind_task(token, task_id)
            st.session_state[player_key] = server_factory().grant(token, path)
        except READ_ERRORS as exc:
            st.error(str(exc))
    if player_key in st.session_state:
        st.video(st.session_state[player_key])
    try:
        playback_required = bool(official and official.playback_required(token, task_id))
    except READ_ERRORS + (sqlite3.Error,) as exc:
        LOGGER.warning("Cannot check playback requirement for task %s (%s)", task_id, type(exc).__name__)
        st.error("Chưa kiểm tra được yêu cầu mở nguồn. Hãy tải lại nhiệm vụ.")
        return
    if playback_required:
        st.caption("Mở nguồn để ghi nhận thời điểm bắt đầu lượt kiểm định độc lập.")
    key = f"positive_supplement_{task_id}"
    fields = tuple(f"{key}_{name}" for name in ("label", "first", "last", "ref"))
    viewed_key, independent_key, feedback_key = f"{key}_viewed", f"{key}_independent", f"{key}_feedback"
    if fields[0] not in st.session_state:
        try:
            draft = service.load_draft(token, task_id)
        except READ_ERRORS as exc:
            st.error(str(exc))
            return
        except sqlite3.Error:
            LOGGER.exception("Cannot load positive supplement draft for task %s", task_id)
            st.error("Chưa đọc được bản nháp từ SQLite. Hãy thử lại sau.")
            return
        for field, value in zip(fields, draft or ("UNRESOLVED", 0, 0, "")):
            st.session_state[field] = value

    def save(send):
        values = tuple(st.session_state[field] for field in fields)
        LOGGER.info("Positive supplement %s received for task %s", "submit" if send else "draft", task_id)
        saved = False
        try:
            service.save_draft(token, task_id, *values)
            saved = True
            if send:
                if official and official.playback_required(token, task_id):
                    raise ValueError("Hãy mở nguồn trước khi gửi bằng chứng.")
                service.submit(token, task_id, *values, full_view=st.session_state[viewed_key],
                               independent=st.session_state[independent_key])
        except READ_ERRORS as exc:
            LOGGER.warning("Positive supplement rejected for task %s (%s)", task_id, type(exc).__name__)
            message = str(exc)
        except sqlite3.Error:
            LOGGER.exception("Positive supplement database failure for task %s", task_id)
            message = "SQLite chưa ghi được dữ liệu. Hãy kiểm tra trạng thái nhiệm vụ rồi thử lại."
        else:
            st.session_state[feedback_key] = None if send else ("success", "Đã lưu bản nháp.")
            if send:
                LOGGER.info("Positive supplement committed for task %s", task_id)
            return
        status = "Đã lưu bản nháp." if saved else "Dữ liệu nhập còn trong phiên này."
        st.session_state[feedback_key] = ("error", f"{'Chưa gửi được' if send else 'Chưa lưu được bản nháp'}. {message} {status}")

    with st.form(key, enter_to_submit=False):
        st.radio("Quan sát của ngài", tuple(OBSERVATIONS), format_func=OBSERVATIONS.get, key=fields[0])
        a, b = st.columns(2)
        a.number_input("Frame nguồn bắt đầu (từ 0)", min_value=0, max_value=len(ticks)-1, step=1, key=fields[1])
        b.number_input("Frame nguồn kết thúc", min_value=0, max_value=len(ticks)-1, step=1, key=fields[2])
        st.text_input("Tham chiếu bằng chứng của riêng ngài", max_chars=1000, key=fields[3])
        st.checkbox("Tôi đã xem đầy đủ nguồn", key=viewed_key)
        st.checkbox("Tôi tự kiểm định và không xem nhãn của reviewer còn lại", key=independent_key)
        st.caption("Lưu bản nháp trước khi rời trang. Sau khi đăng nhập lại, hãy tự xác nhận lại hai ô nếu đúng.")
        st.form_submit_button("Gửi bằng chứng bổ sung", disabled=playback_required, on_click=save, args=(True,))
        st.form_submit_button("Lưu bản nháp", on_click=save, args=(False,))
    feedback = st.session_state.get(feedback_key)
    if feedback:
        level, message = feedback
        if level == "error":
            st.error(message)
        else:
            st.success(message)


def positive_remediation_page(repository, token, videos, server_factory):
    actor = repository.actor(token, REVIEW_ROLES | {"adjudicator"})
    st.subheader(REMEDIATION_PAGE if actor["role"] == "adjudicator" else SUPPLEMENT_PAGE)
    path = os.environ.get("GT_CANONICAL_REVIEW_POLICY")
    pin = os.environ.get("GT_CANONICAL_REVIEW_POLICY_SHA256")
    if not path or not pin:
        st.warning("Chưa cấu hình canonical policy đã ghim. Chỉnh lý đang tạm khóa.")
        return
    try:
        policy = pinned_json(path, pin, "CANONICAL_POLICY_PIN_MISMATCH")
    except READ_ERRORS as exc:
        st.error(str(exc))
        return
    service = PositiveRemediation(repository, policy)
    official = None
    settings = {key: os.environ.get("GT_OFFICIAL_EVENT_" + key.upper())
                for key in ("root_path", "root_pin", "policy_path", "policy_pin")}
    if any(settings.values()):
        try:
            if not all(settings.values()):
                raise ValueError("Cần đủ đường dẫn và pin trust root và policy.")
            official = OfficialEventWorkflow(repository, policy, **settings)
        except READ_ERRORS as exc:
            st.warning(f"Luồng bằng chứng theo sự kiện đang khóa: {exc}")
    if actor["role"] == "adjudicator":
        _coordination(service, token, official)
    else:
        _supplement(service, token, videos, server_factory, official)
