"""Run: python -m streamlit run ground_truth_studio/app.py (loopback only)."""
from __future__ import annotations

import atexit
import copy
import json
import logging
import math
import sqlite3
import subprocess
import sys
import uuid
from concurrent.futures import TimeoutError as FutureTimeout
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st
import streamlit.components.v1 as components

from ground_truth_studio.adjudication_service import AdjudicationService
from ground_truth_studio.annotation_service import AnnotationService
from ground_truth_studio.config import Settings
from ground_truth_studio.export_service import ExportService, summary
from ground_truth_studio.models import Annotation, validate_events
from ground_truth_studio.negative_exposure import LIGHTING, SCENES, candidate_queue, own_seconds, snapshot_progress
from ground_truth_studio.positive_remediation_page import REMEDIATION_PAGE, SUPPLEMENT_PAGE
from ground_truth_studio.review_repository import ReviewRepository
from ground_truth_studio.single_reviewer import export_single_reviewer
from ground_truth_studio.video_service import MediaServer, VideoService
from ground_truth_studio.background_jobs import BackgroundJobs

LOGGER = logging.getLogger(__name__)
player = components.declare_component("gt_source_player", path=str(Path(__file__).parent / "player"))


@st.cache_resource
def preparation_jobs() -> BackgroundJobs:
    return BackgroundJobs()


def prepared(key: tuple[Any, ...], operation: Callable[[], Any]) -> Any:
    """Render preparation progress while bounded workers inspect/transcode sources."""
    future = preparation_jobs().request(key, operation)
    try:
        return future.result(timeout=.1)
    except FutureTimeout:
        @st.fragment(run_every=1)
        def progress():
            if future.done():
                st.rerun()
            st.info("PREPARING_SOURCE · Đang chuẩn bị video ở background; ngài có thể chuyển trang.")
        progress()
        return None
    except (OSError, ValueError, subprocess.TimeoutExpired):
        st.warning("Không chuẩn bị được nguồn hoặc đã quá thời gian. Phiên và nội dung đang chỉnh sửa vẫn được giữ.")
        if st.button("Thử chuẩn bị lại", key="retry_" + str(key)):
            preparation_jobs().forget(key, future)
            st.rerun()
        return None


@st.cache_resource
def resources(repo: str, private: str):
    repository = ReviewRepository(Settings(Path(repo), Path(private)))
    videos = VideoService(repository.settings)
    atexit.register(videos.close)
    return repository, videos


@st.cache_resource
def media_server(repo: str, private: str):
    repository, _ = resources(repo, private)
    server = MediaServer(repository)
    atexit.register(server.close)
    return server


def overview(repository: ReviewRepository) -> None:
    metrics = summary(repository)
    st.subheader("Hồ sơ độc lập, bằng chứng có nguồn")
    st.caption("Nguồn gốc → Human review → Candidate PROVISIONAL; single-reviewer không phải kiểm định chéo")
    columns = st.columns(4)
    for column, (label, value) in zip(columns, [("Positive historical", metrics["positive_videos"]), ("VN_POS candidates", metrics["positive_candidate_videos"]),
                                               ("Negative candidates có nguồn", metrics["negative_candidates_available"]),
                                               ("Missing historical references", metrics["missing_historical_references"])]):
        column.metric(label, value)
    st.write({"Technical verified (audit hiện tại)": metrics["technical_verified_available"],
              "Human reviewed / submitted": metrics["submitted_reviews"],
              "Scientific eligible negative hours": metrics["eligible_negative_exposure_hours"]})
    left, right = st.columns([1.5, 1])
    with left, st.container(border=True):
        st.markdown("**Tiến độ thực tế trong Studio**")
        st.write({"Nguồn có trên đĩa": metrics["available_sources"], "Video chưa review trong Studio": metrics["videos_without_studio_review"],
                  "Review đã submit": metrics["submitted_reviews"], "Video có bất đồng": metrics["disputed_videos"],
                  "Video đã phân xử": metrics["adjudicated_videos"], "Candidate event được human adjudication": metrics["human_adjudicated_candidate_events"]})
    with right, st.container(border=True):
        st.markdown("**Trạng thái khoa học**")
        st.write(metrics["scientific_status"])
        st.caption(f"{metrics['historical_cross_verified_claims']} claim cross_verified lịch sử chưa được Studio xác thực lại. Candidate không thay thế Ground Truth frozen.")
        st.caption("Tài khoản được cấp theo người thật và vai trò. Người quản lý chịu trách nhiệm xác nhận danh tính độc lập.")


def editor_dirty() -> bool:
    review_id = st.session_state.get("editing_review")
    return bool(review_id and (
        st.session_state.get("editing_payload") != st.session_state.get("saved_editor_payload")
        or any(st.session_state.get(review_id + mark) is not None for mark in ("mark_start", "mark_end"))
    ))


def activate_review(review_id: str) -> None:
    if review_id != st.session_state.get("active_review") and editor_dirty():
        st.warning("Phiên hiện tại có thay đổi chưa lưu. Hãy lưu bản nháp hoặc bỏ thay đổi trước khi chuyển.")
        return
    st.session_state["active_review"] = review_id


def accept_player_mark(action: Any, bridge: str, seek_nonce: int, previous: tuple[float, int]) -> bool:
    """Reject abandoned iframe bindings, old seek commands and repeated or reordered marks."""
    return bool(isinstance(action, dict) and action.get("bridge") == bridge
                and action.get("seek_nonce") == seek_nonce and type(action.get("sequence")) is int
                and type(action.get("instance")) in (int, float) and math.isfinite(action["instance"])
                and (action["instance"], action["sequence"]) > previous
                and action.get("action") in ("mark_start", "mark_end")
                and type(action.get("timestamp")) in (int, float) and math.isfinite(action["timestamp"]))


POS08_AMENDMENT_PAGE = "Đề nghị chỉnh lý POS_08"
CANONICAL_SOURCE_PAGE = "Phê duyệt nguồn canonical"


def pos08_amendment_form(repository: ReviewRepository, token: str) -> None:
    from ground_truth_studio.remediation_workflows import request_pos08_amendment

    st.caption("Ghi yêu cầu xem xét hai bản đã khóa. Việc gửi yêu cầu không tạo nhãn hoặc bản Submit mới.")
    with st.form("pos08_amendment"):
        reason = st.text_area("Lý do đề nghị", max_chars=1000)
        if st.form_submit_button("Gửi yêu cầu"):
            try:
                request_pos08_amendment(repository, token, reason)
            except (PermissionError, ValueError) as error:
                st.error(str(error))
            else:
                st.success("Đã lưu yêu cầu. Chờ phê duyệt nguồn và người có thẩm quyền xác nhận.")


def review_page(repository: ReviewRepository, videos: VideoService, token: str, kind: str) -> None:
    if not callable(getattr(repository, "own_saved_drafts", None)):
        LOGGER.warning("Studio review page blocked: loaded ReviewRepository lacks own_saved_drafts")
        st.error("Giao diện và backend Ground Truth Studio đang lệch phiên bản. "
                 "Tại terminal đang chạy Studio, nhấn Ctrl+C rồi khởi động lại từ D:\\DACN_NCKH "
                 "bằng Python trong .venv. Các bản nháp đã lưu vẫn nằm trong cơ sở dữ liệu.")
        st.code(r".\.venv\Scripts\python.exe -B -m streamlit run ground_truth_studio/app.py --server.address 127.0.0.1",
                language="powershell")
        return
    own = {row["video_id"]: row for row in repository.own_reviews(token)}
    if kind == "negative":
        drafts = repository.own_saved_drafts(token, kind)
        st.subheader("BẢN NHÁP CỦA TÔI — MY SAVED DRAFTS", anchor="ban-nhap-cua-toi")
        with st.container(border=True):
            st.caption(f"{len(drafts)} phiên DRAFT hiện tại · {sum(row['saved_at'] is not None for row in drafts)} đã Save Draft.")
            search = st.text_input("Tìm bản nháp theo video ID").strip().casefold()
            st.caption("Danh sách này độc lập với bộ lọc hàng đợi. Phiên đã Submit rời danh sách bản nháp.")
            for row in drafts:
                if search not in row["video_id"].casefold():
                    continue
                detail, resume = st.columns([4, 1])
                duration = f"{row['duration']:.2f}s" if isinstance(row["duration"], (int, float)) else "—"
                detail.write(f"**{row['video_id']}** · {duration} · Revision {row['revision']} · "
                             f"{row['intervals']} interval · {row['saved_at'] or 'Chưa Save Draft ở revision này'}")
                if resume.button(f"Tiếp tục {row['video_id']}", key="resume_" + row["id"]):
                    activate_review(row["id"])
    candidates = {}
    with st.sidebar:
        status = st.selectbox("Lọc trạng thái của tôi", ["ALL", "PENDING", "REVIEWED", "DISPUTED", "VERIFIED"])
        available = repository.working_videos(kind)
        if kind == "negative":
            scope = st.radio("Hàng đợi âm tính", ["Ứng viên kỹ thuật", "Draft âm tính của tôi",
                                                 "Chưa có quyết định của tôi", "Toàn bộ video"],
                             key="negative_review_scope")
            try:
                candidates = candidate_queue(repository.settings.repo, available)
                if candidates:
                    reviewed, submitted = own_seconds(candidates, repository.own_review_history(token))
                    admitted, target = snapshot_progress(repository.settings.repo)
                    st.caption(f"Đã xem và lưu của tôi {reviewed / 3600:.2f} giờ · Đã Submit âm tính {submitted / 3600:.2f} giờ")
                    st.caption(f"Gate theo receipt Recovery V1: hợp lệ {admitted / 3600:.2f} giờ · còn thiếu {max(0, target - admitted) / 3600:.2f} giờ")
                    st.caption(f"{len(candidates)} ứng viên · {sum(row['seconds'] for row in candidates.values()) / 3600:.2f} giờ kỹ thuật")
                    if scope not in ("Toàn bộ video", "Draft âm tính của tôi"):
                        available = [row for row in available if row["video_id"] in candidates]
                    if scope == "Chưa có quyết định của tôi":
                        available = [
                            row for row in available
                            if not own.get(row["video_id"], {}).get("payload", {}).get("decision")
                        ]
                    available.sort(key=lambda row: (-candidates.get(row["video_id"], {}).get("seconds", 0),
                                                    row["video_id"]))
            except (OSError, ValueError, KeyError) as error:
                st.warning(f"Không đọc được hàng đợi exposure: {error}")
            if scope == "Draft âm tính của tôi":
                available = [row for row in available if own.get(row["video_id"], {}).get("status") == "DRAFT"]
        split_hints = {}
        if kind == "positive_candidate":
            from ground_truth_studio.preannotation import split_metadata
            try:
                split_hints = split_metadata(repository.settings)
                available.sort(key=lambda row: (split_hints.get(row['video_id'], {}).get('annotation_priority', 4), row['video_id']))
            except (ValueError, OSError, KeyError) as error:
                st.warning(f"Manifest chia tập cần kiểm tra: {error}")
            st.caption("Chia tập trước gán nhãn là provisional. Ứng viên test chưa được xác minh độc lập; không chạy detector để chọn nhãn/ngưỡng.")
        st.caption(f"{len(available)} nguồn hiện có; references thiếu được giữ trong catalog, không đưa vào dropdown.")
        def label(row):
            review = own.get(row["video_id"])
            if review and review.get("adjudication_status") in {"DISPUTED", "ACCEPT"}:
                return "DISPUTED" if review["adjudication_status"] == "DISPUTED" else "VERIFIED"
            return "REVIEWED" if review and review["status"] == "SUBMITTED" else "PENDING"
        filtered = [row for row in available if status == "ALL" or label(row) == status]
        if not filtered:
            st.info("Chưa có bản ghi thuộc trạng thái này. VERIFIED trong Studio chỉ là human adjudicated candidate, chưa phải GT OFFICIAL.")
        by_id = {row["video_id"]: row for row in filtered}

        def option_label(vid):
            text = f"{vid} · {label(by_id[vid])}"
            if vid in split_hints:
                text += f" · {split_hints[vid]['proposed_split']}"
            if vid in candidates:
                text += f" · {candidates[vid]['seconds'] / 60:.1f} phút"
                draft = own.get(vid)
                if draft and draft["status"] == "DRAFT":
                    if (draft["source"] or {}).get("source_sha256") == candidates[vid]["source_sha256"]:
                        text += f" · Draft {draft['payload'].get('decision') or 'chưa quyết định'}"
                    elif draft["source"]:
                        text += " · Draft khác SHA"
            return text

        selected = st.selectbox("Video nguồn", list(by_id), format_func=option_label)
        if selected in split_hints:
            hint = split_hints[selected]
            if hint['source_sha256'] != repository.video(selected).get('expected_sha256'):
                st.error("Source pin khác manifest chia tập; cần đối soát trước review.")
                return
            st.caption(f"Nhóm cảnh: {hint['scene_group_id']} · {hint['candidate_readiness']} · {hint['independence_status']}")
            if hint.get('decode_status') != 'NORMAL_EOF':
                st.warning("Nguồn chưa đạt audit giải mã đầy đủ; không dùng để nghiệm thu test độc lập. Giữ nguyên video gốc.")
        if st.button("Mở / tiếp tục phiên review", type="primary", disabled=selected is None):
            current = own.get(selected)
            if editor_dirty() and (not current or current["id"] != st.session_state.get("active_review")):
                st.warning("Hãy lưu bản nháp hoặc bỏ thay đổi trước khi mở video khác.")
            else:
                review = current if current and current["status"] == "DRAFT" else repository.start_review(token, selected)
                activate_review(review["id"])
    if "active_review" not in st.session_state:
        st.info("Chọn video và mở phiên review. Nhãn, mốc thời gian của người khác và kết quả AI được ẩn.")
        return
    try:
        review = repository.review(token, st.session_state["active_review"])
    except PermissionError as error:
        st.session_state.pop("active_review", None)
        st.session_state.pop("editing_review", None)
        st.session_state.pop("editing_payload", None)
        st.session_state.pop("editing_revision", None)
        st.error(str(error))
        return
    video = repository.video(review["video_id"])
    if video["kind"] != kind:
        st.info("Chọn video và mở phiên review cho trang này.")
        return
    selected = review["video_id"]
    from ground_truth_studio.independent_review import IndependentReview
    with st.expander("Đánh giá độc lập A/B — giữ nguyên nhãn chung cũ"):
        prior_joint = st.checkbox("Bản trước là JOINT_CONSENSUS_PRIOR", key="joint_" + review["id"])
        if st.button("Mở lượt độc lập trắng A/B", disabled=editor_dirty()):
            fresh = IndependentReview(repository).start(token, selected, joint_prior=prior_joint)
            st.session_state["active_review"] = fresh["id"]
            st.session_state.pop("editing_review", None)
            st.rerun()
        st.caption("Chỉ thực hiện sau khi hai người đã có tài khoản/person_id riêng; không xem nhãn cũ, nhãn người kia hoặc detector trong lượt mới.")
        if st.button("Xuất hai lượt độc lập đã Submit"):
            try:
                st.success(str(IndependentReview(repository).export(token, selected)))
            except (PermissionError, ValueError) as error:
                st.error(str(error))
    st.subheader(f"{selected} · Review độc lập")
    st.caption(f"Nguồn catalog: {video['relative_path']} · Trạng thái: {review['status']} · Revision {review['revision']}")
    if review["status"] == "SUBMITTED":
        if st.button("Bắt đầu blind re-review của chính tôi"):
            fresh = repository.start_blind_rereview(token, selected)
            st.session_state["active_review"] = fresh["id"]
            st.session_state.pop("editing_review", None)
            st.rerun()
        st.success("Review đã khóa. Chỉ bản ghi của ngài được hiển thị ở đây; chờ phân xử hoặc yêu cầu review lại.")
        if kind == "positive" and selected == "POS_08" and repository.actor(token)["role"] == "annotator_02":
            with st.expander(POS08_AMENDMENT_PAGE, expanded=True):
                pos08_amendment_form(repository, token)
        from ground_truth_studio.v6_review_staging import canonical_bytes, submitted_statement
        st.download_button(
            "Tải bản review để ký độc lập",
            lambda: canonical_bytes(submitted_statement(repository, token, review["id"])),
            file_name=f"{selected}_review_statement.json", mime="application/json", on_click="ignore",
        )
        st.json(review["payload"])
        return
    try:
        from ground_truth_studio.config import confined
        source_path = confined(repository.settings.repo, video["relative_path"])
        stat = source_path.stat()
        # Stat is a cache invalidation hint only; SHA verification remains in VideoService/submission.
        metadata = prepared(("inspect", str(repository.settings.private), selected, video.get("expected_sha256"), stat.st_size, stat.st_mtime_ns), lambda: videos.inspect(video))
        if metadata is None:
            return
    except (ValueError, OSError) as error:
        st.error(str(error))
        return
    key = "frame_" + review["id"]
    st.session_state.setdefault(key, 0)
    if st.session_state.get("editing_review") != review["id"] or "editing_payload" not in st.session_state:
        initial = copy.deepcopy(review["payload"])
        initial.setdefault("attest_independent", False)
        st.session_state["editing_payload"] = initial
        st.session_state["saved_editor_payload"] = copy.deepcopy(initial)
        st.session_state["editing_review"] = review["id"]
        st.session_state["editing_revision"] = review["revision"]
    payload = st.session_state["editing_payload"]
    editing_revision = st.session_state.get("editing_revision")
    stale_draft = editing_revision != review["revision"]
    if receipt := st.session_state.get("save_receipt"):
        if receipt["session_id"] == review["id"] and receipt["revision"] == review["revision"]:
            st.success("Đã lưu bền vững bản nháp")
            st.write(receipt)
            if kind == "negative":
                st.markdown("[Về BẢN NHÁP CỦA TÔI](#ban-nhap-cua-toi)")
    if stale_draft:
        st.warning("Phiên khác đã lưu draft mới. Hãy sao lưu nội dung đang chỉnh sửa trước khi nạp lại draft đã lưu.")
        if st.button("Nạp lại draft đã lưu"):
            for prefix in ("evidence_", "notes_", "attest_", "independent_", "decision_", "lighting_label_", "scene_context_"):
                st.session_state.pop(prefix + review["id"], None)
            for suffix in ("mark_start", "mark_end"):
                st.session_state.pop(review["id"] + suffix, None)
            st.session_state.pop("edit_event", None)
            st.session_state.pop("editing_payload", None)
            st.rerun()
    elif editor_dirty() and st.button("Bỏ thay đổi chưa lưu trong phiên này"):
        for prefix in ("evidence_", "notes_", "attest_", "independent_", "decision_", "lighting_label_", "scene_context_"):
            st.session_state.pop(prefix + review["id"], None)
        for suffix in ("mark_start", "mark_end"):
            st.session_state.pop(review["id"] + suffix, None)
        st.session_state.pop("edit_event", None)
        st.session_state.pop("editing_payload", None)
        st.rerun()
    left, right = st.columns([1.8, 1])
    with left:
        accepted_mark = None
        clock_key = "media_" + review["id"]
        media = st.session_state.get(clock_key)
        if media and media["source_sha256"] != metadata["source_sha256"]:
            st.session_state.pop(clock_key)
            media = None
        if st.button("Bật trình phát video", disabled=bool(media), help="AVI được tạo proxy MP4 riêng; video gốc không đổi."):
            st.session_state["play_requested_" + review["id"]] = True
        if st.session_state.get("play_requested_" + review["id"]):
            path = prepared(("playback", str(repository.settings.private), metadata["source_sha256"]), lambda: videos.playback_path(video, metadata))
            if path is not None:
                server = media_server(str(repository.settings.repo), str(repository.settings.private))
                media = {"url": server.grant(token, path), "bridge": uuid.uuid4().hex,
                         "source_sha256": metadata["source_sha256"], "seek_nonce": 0,
                         "seek_index": st.session_state[key], "last": (0, 0)}
                st.session_state[clock_key] = media
                st.session_state.pop("play_requested_" + review["id"], None)
        if media:
            pts = metadata["source_pts"]
            index = media["seek_index"]
            seek_time = pts[index] - pts[0] if pts else index / metadata["fps"]
            seek_time = videos.playback_time_from_source(metadata, seek_time)
            action = player(url=media["url"], bridge=media["bridge"], seek_nonce=media["seek_nonce"],
                            seek_time=seek_time, key="player_" + review["id"], default=None)
            if accept_player_mark(action, media["bridge"], media["seek_nonce"], media["last"]):
                media["last"] = (action["instance"], action["sequence"])
                try:
                    st.session_state[key] = videos.presented_index(metadata, action["timestamp"])
                except ValueError as error:
                    st.warning(str(error))
                else:
                    accepted_mark = action["action"]

        def sync_player():
            if media:
                media["seek_index"] = st.session_state[key]
                media["seek_nonce"] += 1

        st.number_input("Frame index thực tế (từ 0)", min_value=0, max_value=metadata["frame_count"] - 1,
                        step=1, key=key, on_change=sync_player)
        navigation = st.columns(3)
        def move(delta):
            st.session_state[key] = min(max(st.session_state[key] + delta, 0), metadata["frame_count"] - 1)
            sync_player()
        navigation[0].button("← Previous Frame", on_click=move, args=(-1,))
        navigation[1].button("Next Frame →", on_click=move, args=(1,))
        seek = navigation[2].number_input("Tua đến giây", min_value=0.0, max_value=float(metadata["duration"]), value=0.0, step=.1)
        if st.button("Định vị timestamp"):
            index = videos.index_at_time(metadata, seek)
            st.session_state["seek_pending"] = (key, index)
            if media:
                media["seek_index"] = index
                media["seek_nonce"] += 1
            st.rerun()
        frame_key = (review["id"], metadata["source_sha256"], int(st.session_state[key]))
        frame = st.session_state.get("displayed_source_frame")
        if frame is None or frame[0] != frame_key:
            image, point = videos.frame(video, frame_key[2])
            st.session_state["displayed_source_frame"] = (frame_key, image, point)
        else:
            _, image, point = frame
        if accepted_mark:
            st.session_state[review["id"] + accepted_mark] = point
        st.image(image, channels="BGR", width="stretch")
        st.caption(f"Frame {point['frame_index']} / {metadata['frame_count']-1} · {point['timestamp_sec']:.6f}s · FPS metadata {metadata['fps']:.4f} · Duration {metadata['duration']:.4f}s")
        if metadata["timestamp_provenance"] != "SOURCE_PTS":
            st.warning("Timestamp chỉ được ước lượng từ frame index/FPS; chưa có source PTS. Không dùng làm chứng minh VFR timing hay FAR eligibility.")
        else:
            st.caption("Timestamp: SOURCE_PTS · Frame được decode theo ordinal nguồn, không seek bằng FPS giả định.")
    with right, st.container(border=True):
        st.markdown("**Gán interval của ngài**")
        choice = st.selectbox("Nhãn", ["FIRE", "SMOKE", "UNCERTAIN"])
        start_key, end_key = review["id"] + "mark_start", review["id"] + "mark_end"
        marks = st.columns(2)
        if marks[0].button("Mark Start"):
            st.session_state[start_key] = point
        if marks[1].button("Mark End"):
            st.session_state[end_key] = point
        start = st.session_state.get(start_key)
        end = st.session_state.get(end_key)
        pending_marks = start is not None or end is not None
        st.caption(f"Onset: {start['timestamp_sec'] if start else '—'} · Offset: {end['timestamp_sec'] if end else '—'}")
        if pending_marks:
            st.warning("Các mốc chưa vào danh sách interval. Hãy thêm hoặc cập nhật interval, hoặc bỏ các mốc trước khi lưu.")
            if st.button("Bỏ mốc chưa thêm"):
                st.session_state.pop(start_key, None)
                st.session_state.pop(end_key, None)
                st.rerun()
        if st.button("Add Event"):
            if not start or not end:
                raise ValueError("Đánh dấu đủ hai frame onset/offset trước")
            field = "uncertain_intervals" if choice == "UNCERTAIN" else "events"
            try:
                event = Annotation.create(choice, start, end).to_dict()
                validate_events([*payload[field], event], metadata["duration"], uncertain=choice == "UNCERTAIN")
                if event["source_sha256"] != metadata["source_sha256"]:
                    raise ValueError("Nguồn của mốc đã thay đổi.")
            except ValueError as error:
                st.error(f"Không thêm interval. Kiểm tra onset < offset, thời lượng nguồn và interval trùng. {error}")
                return
            payload[field].append(event)
            st.session_state.pop(start_key, None)
            st.session_state.pop(end_key, None)
            st.rerun()
        all_events = payload["events"] + payload["uncertain_intervals"]
        for event in all_events:
            st.write(f"{event['label']} · {event['start_sec']:.4f} → {event['end_sec']:.4f}s")
            edit, delete = st.columns(2)
            if edit.button("Edit", key="edit_" + event["event_id"]):
                st.session_state["edit_event"] = event["event_id"]
                st.info("Đánh dấu lại Start/End rồi nhấn Cập nhật interval.")
            if delete.button("Delete", key="delete_" + event["event_id"]):
                payload["events"] = [item for item in payload["events"] if item["event_id"] != event["event_id"]]
                payload["uncertain_intervals"] = [item for item in payload["uncertain_intervals"] if item["event_id"] != event["event_id"]]
                if st.session_state.get("edit_event") == event["event_id"]:
                    st.session_state.pop("edit_event", None)
        if st.session_state.get("edit_event") and st.button("Cập nhật interval"):
            if not start or not end:
                raise ValueError("Đánh dấu đủ hai frame trước")
            target = st.session_state["edit_event"]
            updated = {field: [item for item in payload[field] if item["event_id"] != target]
                       for field in ("events", "uncertain_intervals")}
            field = "uncertain_intervals" if choice == "UNCERTAIN" else "events"
            try:
                changed = Annotation.create(choice, start, end).to_dict()
                changed["event_id"] = target
                validate_events([*updated[field], changed], metadata["duration"], uncertain=choice == "UNCERTAIN")
                if changed["source_sha256"] != metadata["source_sha256"]:
                    raise ValueError("Nguồn của mốc đã thay đổi.")
            except ValueError as error:
                st.error(f"Không cập nhật interval. Kiểm tra onset < offset, thời lượng nguồn và interval trùng. {error}")
                return
            updated[field].append(changed)
            payload.update(updated)
            st.session_state.pop("edit_event", None)
            st.session_state.pop(start_key, None)
            st.session_state.pop(end_key, None)
            st.rerun()
        decisions = ["", "VERIFIED_NEGATIVE", "CONTAINS_FIRE", "CONTAINS_SMOKE", "UNCERTAIN"]
        if kind == "negative":
            payload["decision"] = st.selectbox("Quyết định semantic", decisions, index=decisions.index(payload.get("decision", "")),
                                               key="decision_" + review["id"])
            for field, title, choices in (
                ("lighting_label", "Ánh sáng trong video", LIGHTING),
                ("scene_context", "Tình huống gây nhiễu chính", SCENES),
            ):
                previous = payload.get(field, "")
                value = st.selectbox(
                    title, choices, index=choices.index(previous) if previous in choices else 0,
                    format_func=lambda value: value or "Chưa ghi nhận", key=f"{field}_{review['id']}",
                )
                if value:
                    payload[field] = value
                else:
                    payload.pop(field, None)
        payload["evidence_ref"] = st.text_input("Evidence reference", value=payload.get("evidence_ref", ""), key="evidence_" + review["id"])
        payload["notes"] = st.text_area("Ghi chú của ngài", value=payload.get("notes", ""), key="notes_" + review["id"])
        payload["attest_full_view"] = st.checkbox("Tôi đã xem toàn bộ nguồn gốc và chịu trách nhiệm cho review này", value=payload.get("attest_full_view", False), key="attest_" + review["id"])
        payload["attest_independent"] = st.checkbox("Tôi đánh giá lượt này độc lập, không xem nhãn chung/nhãn người kia/detector", value=payload.get("attest_independent", False), key="independent_" + review["id"])
        if stale_draft:
            return
        service = AnnotationService(repository, videos)
        save, submit = st.columns(2)
        save_draft = save.button("Save Draft", type="primary", disabled=pending_marks)
        submit_review = submit.button("Submit Review", disabled=pending_marks)
        if pending_marks:
            return
        if save_draft:
            try:
                service.save(token, review["id"], editing_revision, payload)
                receipt = next((row for row in repository.own_saved_drafts(token, kind)
                                if row["id"] == review["id"] and row["revision"] == editing_revision + 1
                                and row["saved_at"]), None)
            except (sqlite3.Error, OSError, ValueError) as error:
                st.error(f"Không xác nhận được lần lưu. Nội dung trên màn hình được giữ. {error}")
                return
            # The repository read-back can already see a subsequent writer.
            st.session_state["editing_revision"] = editing_revision + 1
            st.session_state["saved_editor_payload"] = copy.deepcopy(payload)
            st.session_state["save_receipt"] = {
                "video_id": selected, "session_id": review["id"], "revision": receipt["revision"],
                "saved_intervals": receipt["intervals"], "saved_at_utc": receipt["saved_at"],
            } if receipt else None
            st.rerun()
        if submit_review:
            service.save(token, review["id"], editing_revision, payload, submit=True)
            st.session_state["saved_editor_payload"] = copy.deepcopy(payload)
            st.rerun()
        if st.button("Nạp bản CSV của chính tài khoản này thành draft", disabled=editor_dirty()):
            service.import_own_csv_draft(token, review["id"], editing_revision)
            st.session_state.pop("editing_review", None)
            st.rerun()


def adjudication_page(repository: ReviewRepository, videos: VideoService, token: str) -> None:
    st.subheader("Phân xử có bằng chứng")
    video_id = st.selectbox("Video cần phân xử", [row["video_id"] for row in repository.videos()])
    service = AdjudicationService(repository)
    context = service.comparison(token, video_id)
    first, second = st.columns(2)
    first.json(context["reviews"][0])
    second.json(context["reviews"][1])
    st.json(context["comparison"])
    with st.expander("Ground Truth lịch sử — claim chưa được tự xác thực", expanded=False):
        st.json(context["historical"])
    video = repository.video(video_id)
    metadata = videos.inspect(video)
    frame_index = st.number_input("Frame nguồn để đối soát", min_value=0, max_value=metadata["frame_count"] - 1, value=0)
    image, point = videos.frame(video, frame_index)
    st.image(image, channels="BGR", width="stretch")
    st.caption(f"{point['timestamp_sec']:.6f}s · {point['timestamp_provenance']}")
    decision = st.selectbox("Quyết định cuối", ["DISPUTED", "REQUIRE_REVIEW", "REJECT", "ACCEPT"])
    selected = st.radio("Nguồn interval cuối (không lấy trung bình)", ["Annotator 01", "Annotator 02", "Danh sách tự phân xử"])
    final = context["reviews"][0 if selected == "Annotator 01" else 1]["payload"]["events"]
    if selected == "Danh sách tự phân xử":
        final = json.loads(st.text_area("Final event JSON (giữ frame/source provenance)", value="[]"))
    reason = st.text_area("Lý do phân xử")
    evidence = st.text_input("Bằng chứng phân xử")
    omissions = json.loads(st.text_area("Explicit disagreement cho event lịch sử bị thiếu: JSON {GT11-id: lý do}", value="{}"))
    if st.button("Ghi quyết định phân xử", type="primary"):
        service.decide(token, video_id, decision, reason, evidence, final, omissions)
        st.success("Đã lưu quyết định và provenance; không thay snapshot frozen")


def main() -> None:
    st.set_page_config(page_title="Ground Truth Review Studio", page_icon="◉", layout="wide", initial_sidebar_state="expanded")
    st.caption("DACN / WEEK 4 / HUMAN ANNOTATION")
    st.title("Ground Truth Review Studio")
    st.caption("Nguồn gốc rõ ràng. Phiên review độc lập. Quyết định thuộc về con người.")
    settings = Settings.load()
    repository, videos = resources(str(settings.repo), str(settings.private))
    if "seek_pending" in st.session_state:
        key, index = st.session_state.pop("seek_pending")
        st.session_state[key] = index
    token = st.session_state.get("auth_token")
    if not token:
        left, right = st.columns([1.5, 1])
        with left:
            overview(repository)
        with right, st.form("login"):
            st.subheader("Đăng nhập reviewer")
            reviewer = st.text_input("Reviewer ID")
            password = st.text_input("Mật khẩu", type="password")
            if st.form_submit_button("Đăng nhập", type="primary"):
                st.session_state["auth_token"] = repository.login(reviewer, password)
                st.rerun()
            st.caption("Tài khoản do người quản lý cấp theo danh tính thực tế. Không có tài khoản mặc định hoặc tự đổi vai trò.")
        return
    actor = repository.actor(token)
    with st.sidebar:
        st.markdown("### REVIEW WORKSPACE")
        st.write(actor["id"])
        st.caption(actor["role"])
        pages = ["Overview"]
        if actor["role"].startswith("annotator_"):
            pages += ["Positive Review", "VN_POS Candidate Review", "Negative Review", "Error Catalog Review", "BBox QA", "Single Reviewer Export", "Review Progress", SUPPLEMENT_PAGE]
        if actor["role"] == "adjudicator":
            pages += ["Adjudication", "BBox QA", REMEDIATION_PAGE]
        if actor["role"].startswith("annotator_") or actor["role"] == "adjudicator":
            pages += ["Kiểm định bbox D-Fire"]
        if actor["role"] == "annotator_02":
            pages += [POS08_AMENDMENT_PAGE]
        if actor["role"] == "admin":
            pages += ["Tiếp nhận video âm tính", "Điều phối PTS M0"]
        if actor["role"] in {"adjudicator", "admin"}:
            pages += ["Export Report", "Theo dõi chỉnh lý POS_08", CANONICAL_SOURCE_PAGE]
        requested_view = st.query_params.get("view")
        requested_page = {"m0-pts": "Điều phối PTS M0", "error-catalog": "Error Catalog Review"}.get(requested_view)
        initial_page = pages.index(requested_page) if requested_page in pages else 0
        if requested_page is not None and requested_page not in pages:
            required_role = "Admin" if requested_view == "m0-pts" else "Reviewer"
            st.info(f"Trang này yêu cầu tài khoản {required_role}.")
        page = st.radio("Điều hướng", pages, index=initial_page)
        if st.button("Đăng xuất", disabled=editor_dirty()):
            repository.logout(token)
            videos.close()
            st.session_state.clear()
            st.rerun()
    last_page = st.session_state.get("active_editor_page")
    if page != last_page and last_page in pages and editor_dirty():
        st.warning("Hãy lưu bản nháp hoặc bỏ thay đổi trong phiên hiện tại trước khi chuyển trang hoặc đăng xuất.")
        page = last_page
    st.session_state["active_editor_page"] = page
    if page == "Overview":
        overview(repository)
    elif page in {REMEDIATION_PAGE, SUPPLEMENT_PAGE}:
        from ground_truth_studio.positive_remediation_page import positive_remediation_page
        positive_remediation_page(repository, token, videos, lambda: media_server(str(settings.repo), str(settings.private)))
    elif page == "BBox QA":
        from ground_truth_studio.bbox_page import bbox_page
        bbox_page(repository, token)
    elif page == "Kiểm định bbox D-Fire":
        from ground_truth_studio.dfire_page import dfire_bbox_page
        dfire_bbox_page(repository, token)
    elif page == "Error Catalog Review":
        from ground_truth_studio.m0_page import m0_review_page
        m0_review_page(repository, token, lambda: media_server(str(settings.repo), str(settings.private)))
    elif page == "Điều phối PTS M0":
        from ground_truth_studio.m0_page import m0_pts_coordination_page
        m0_pts_coordination_page(repository, token)
    elif page.endswith("Review"):
        review_page(repository, videos, token, "positive_candidate" if page.startswith("VN_POS") else "positive" if page.startswith("Positive") else "negative")
    elif page == "Review Progress":
        st.subheader("Tiến độ của ngài — không phải independent cross-verification")
        st.dataframe([{"video_id": row["video_id"], "status": row["status"], "revision": row["revision"], "submitted_at_utc": row["submitted_at"]}
                      for row in repository.own_reviews(token)])
    elif page == "Single Reviewer Export":
        st.subheader("Single-Reviewer Research Mode")
        st.warning("Dữ liệu một người đánh giá: PROVISIONAL. Không phải CROSS_VERIFIED, không phải FAR/Recall/Delay chính thức.")
        own = repository.own_review_history(token)
        submitted = [r for r in own if r["status"] == "SUBMITTED"]
        st.metric("Video đã Submit", len(submitted))
        st.metric("Video còn Draft", len([r for r in own if r["status"] == "DRAFT"]))
        st.caption("Dùng Positive/Negative Review như hiện tại. Save Draft để lưu; Submit để khóa review. Không cần tạo tài khoản giả thứ hai.")
        if st.button("Xuất kết quả một người (PROVISIONAL)", disabled=not submitted, type="primary"):
            destination = export_single_reviewer(repository, token)
            st.success(f"Đã tạo bundle riêng, không sửa CSV hay GT frozen: {destination}")
    elif page == "Adjudication":
        adjudication_page(repository, videos, token)
    elif page == POS08_AMENDMENT_PAGE:
        st.subheader(page)
        pos08_amendment_form(repository, token)
    elif page == "Theo dõi chỉnh lý POS_08":
        from ground_truth_studio.remediation_workflows import pending_pos08_amendments

        st.subheader(page)
        requests = pending_pos08_amendments(repository, token)
        if requests:
            for req in requests:
                st.markdown(f"**Yêu cầu #{req.get('request_id')}** — Trạng thái: `{req.get('status')}`")
                st.write({
                    "Người gửi (Actor)": req.get("actor"),
                    "Thời điểm (UTC)": req.get("created_at"),
                    "Video nguồn": req.get("video_source"),
                    "Source SHA-256": req.get("source_sha256"),
                    "Reference Review ID": req.get("ref"),
                })
                st.info(f"**Lý do chỉnh lý:** {req.get('reason', '')}")
                with st.expander("Chi tiết hai bản khóa (FIRE & SMOKE) và bằng chứng Native PTS", expanded=True):
                    st.json(req.get("locked_revisions_detail", {}), expanded=True)
                with st.expander("Lịch sử Audit liên quan", expanded=False):
                    st.dataframe(req.get("audit_history", []))
            st.caption(f"Mở mục «{CANONICAL_SOURCE_PAGE}» trong Điều hướng để đối chiếu nguồn AVI. Giao diện chỉ hiển thị kiểm toán, không tự sửa nhãn hay duyệt thay người có thẩm quyền.")
        else:
            st.info("Chưa có yêu cầu chỉnh lý.")
    elif page == CANONICAL_SOURCE_PAGE:
        from ground_truth_studio.canonical_page import canonical_source_page

        canonical_source_page(repository, token)
    elif page == "Tiếp nhận video âm tính":
        from ground_truth_studio.remediation_workflows import IntakeDuplicate, intake_candidate, intake_receipts

        st.subheader(page)
        st.caption("Đặt video tại đường dẫn bên dưới. Hồ sơ tiếp nhận chưa tính vào Gate.")
        st.code(str(settings.private / "heldout_validation_incoming"))
        with st.form("negative_intake"):
            filename = st.text_input("Tên tệp video")
            metadata = {"acquisition_reference": st.text_input("Tham chiếu nguồn"),
                        "rights_reference": st.text_input("Tham chiếu quyền sử dụng"),
                        "source_group": st.text_input("Nhóm camera hoặc nguồn"),
                        "acquired_on": st.date_input("Ngày thu thập").isoformat()}
            if st.form_submit_button("Kiểm tra nguồn"):
                st.session_state["negative_intake_job"] = (uuid.uuid4().hex, filename, metadata)
        if job := st.session_state.get("negative_intake_job"):
            key, filename, metadata = job
            def check_intake():
                try:
                    return intake_candidate(repository, token, filename, metadata)
                except IntakeDuplicate as error:
                    return {"duplicate": str(error)}

            result = prepared(("negative_intake", actor["id"], key), check_intake)
            if result and "duplicate" in result:
                st.warning(result["duplicate"] + " Mở receipt đã lưu để đối chiếu.")
            elif result:
                st.write("Hồ sơ chờ duyệt" if result["status"] == "PENDING_SOURCE_APPROVAL" else "Hồ sơ đang cách ly")
                st.write({"Mã nguồn": result["candidate_id"], "Kiểm tra EOF": result["decode_status"],
                          "Điều kiện còn thiếu": result["blockers"]})
        if st.checkbox("Xem receipt đã lưu", key="show_intake_receipts"):
            try:
                receipts = intake_receipts(repository, token)
            except (ValueError, KeyError, OSError) as error:
                st.error(f"Không đọc được receipt: {error}")
            else:
                if receipts:
                    receipt = st.selectbox("Receipt theo SHA-256", receipts, format_func=lambda item: item["source_sha256"])
                    st.json(receipt, expanded=False)
                else:
                    st.info("Chưa có receipt tiếp nhận.")
    else:
        st.subheader("Candidate export & provenance")
        st.write(summary(repository))
        conflicts = repository.snapshot_csv()
        if conflicts:
            st.error("CSV thay đổi bên ngoài, giữ nguyên SQLite và CSV: " + ", ".join(conflicts))
        if st.button("Xuất bundle mới trong private directory", disabled=bool(conflicts), type="primary"):
            destination = ExportService(repository).export(token)
            st.success(str(destination))
            st.caption("Candidate chưa phải Ground Truth OFFICIAL. CSV gốc và snapshot không đổi.")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, PermissionError, OSError) as error:
        LOGGER.info("Studio operation blocked: %s", type(error).__name__)
        st.error(str(error))
