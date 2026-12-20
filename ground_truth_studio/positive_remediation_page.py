"""Role-specific Studio pages for positive event remediation."""
import json
import os

import streamlit as st

from ground_truth_studio.official_event_workflow import OfficialEventWorkflow
from ground_truth_studio.positive_remediation import REVIEW_ROLES, REVIEWED, SUBMITTED, TASKS, PositiveRemediation
from src.scientific_gate_scope import pinned_json
from src.trust_verifier import canonical_json_bytes

REMEDIATION_PAGE = "Điều phối chỉnh lý dương tính"
SUPPLEMENT_PAGE = "Bổ sung review được giao"
READ_ERRORS = (OSError, ValueError, PermissionError, KeyError, TypeError)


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
        if not all(config.values()):
            st.caption("Cần quản trị viên cấu hình root và scope đã ký, cùng các SHA-256 đã ghim.")
            return
        external = st.file_uploader("Receipt JSON đã ký", type=["json"], key=f"positive_external_{event_id}")
        if external is not None and st.button("Xác minh chữ ký và provenance"):
            try:
                if external.size > 512 * 1024:
                    raise ValueError("Receipt vượt quá 512 KiB.")
                result = service.verify_external(token, event_id, json.loads(external.getvalue()), config)
            except READ_ERRORS as exc:
                st.error(f"Không chấp nhận receipt: {exc}")
            else:
                st.info("Chữ ký và provenance khớp. Quyết định công nhận độc lập chờ đúng thẩm quyền.")
                st.json(result)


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
        intervals = st.text_input("Khoảng native PTS (JSON)")
        reference = st.text_input("Tham chiếu phân xử chính thức")
        external = st.file_uploader("Receipt nguồn ngoài theo slot (JSON)", type=["json"])
        approve = st.form_submit_button("Ghi phân xử bằng chứng theo sự kiện")
    if approve:
        try:
            if external is not None and external.size > 512 * 1024:
                raise ValueError("Receipt vượt quá 512 KiB.")
            official.approve_event(token, event_id, json.loads(intervals), reference, task_id=task_id,
                                   historical_fire=historical,
                                   external=json.loads(external.getvalue()) if external is not None else None)
        except READ_ERRORS as exc:
            st.error(str(exc))
        else:
            st.rerun()


def _supplement(service, token, videos, server_factory, official=None):
    if official:
        _official_downloads(official, token)
    tasks = service.own_tasks(token)
    active = {row["task_id"]: row["video_id"] for row in tasks if not row["submitted"]}
    closed = [row["video_id"] for row in tasks if row["submitted"]]
    if closed:
        st.caption("Đã gửi bổ sung: " + ", ".join(closed))
    if not active:
        st.info("Chưa có nhiệm vụ bổ sung được giao.")
        return
    task_id = st.selectbox("Video được giao", tuple(active), format_func=active.get)
    try:
        video_id, source, ticks = service.task_source(token, task_id)
    except READ_ERRORS as exc:
        st.error(str(exc))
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
    playback_required = bool(official and official.playback_required(token, task_id))
    if playback_required:
        st.caption("Mở nguồn để ghi nhận thời điểm bắt đầu lượt kiểm định độc lập.")
    with st.form(f"positive_supplement_{task_id}", enter_to_submit=False):
        label = st.radio("Quan sát của ngài", ["Chưa đủ bằng chứng", "FIRE", "SMOKE"])
        a, b = st.columns(2)
        first = a.number_input("Frame nguồn bắt đầu (từ 0)", min_value=0, max_value=len(ticks)-1, step=1)
        last = b.number_input("Frame nguồn kết thúc", min_value=0, max_value=len(ticks)-1, step=1)
        ref = st.text_input("Tham chiếu bằng chứng của riêng ngài")
        viewed = st.checkbox("Tôi đã xem đầy đủ nguồn")
        independent = st.checkbox("Tôi tự kiểm định và không xem nhãn của reviewer còn lại")
        submit = st.form_submit_button("Gửi bằng chứng bổ sung", disabled=playback_required)
    if submit:
        try:
            service.submit(token, task_id, label if label in {"FIRE", "SMOKE"} else "UNRESOLVED",
                           first, last, ref, full_view=viewed, independent=independent)
        except READ_ERRORS as exc:
            st.error(str(exc))
        else:
            st.rerun()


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
