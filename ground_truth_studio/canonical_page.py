"""Coordinator view for canonical AVI evidence and production receipt verification."""
import json
import os
from pathlib import Path

import streamlit as st

from ground_truth_studio.config import confined
from src.scientific_gate_scope import digest_file, pinned_json, timeline
from src.trust_verifier import TrustVerifier


CANONICAL_PAGE = "Phê duyệt nguồn canonical"
VIDEO_IDS = ("POS_07", "POS_08", "POS_17", "POS_18")
COORDINATORS = {"admin", "adjudicator"}
DOSSIER = "reports/audits/week6/v12_6_final_execution/CANONICAL_AVI_DOSSIER.json"


def verify_canonical_candidate(repo, candidate, receipt, policy):
    """Verify one signed receipt against operator-pinned inputs, without storing it."""
    video_id = candidate["video_id"]
    source_pin = candidate["source_sha256"]
    if video_id not in VIDEO_IDS or digest_file(confined(repo, candidate["path"])) != source_pin:
        raise ValueError("SHA-256 của AVI không khớp hồ sơ.")
    configured = policy["timelines"][video_id]
    timeline_pin = configured["sha256"]
    timeline(Path(configured["path"]), timeline_pin, source_pin)
    root = pinned_json(policy["trust_root_path"], policy["trust_root_sha256"], "CANONICAL_TRUST_ROOT_PIN_MISMATCH")
    result = TrustVerifier(root, production_mode=True).verify_canonical_source_receipt(
        receipt, expected_video_id=video_id, expected_source_sha256=source_pin)
    if not result.valid:
        raise PermissionError(result.code)
    payload = receipt["payload"]
    if (payload.get("timeline_sha256") != timeline_pin or payload.get("split") != "validation"
            or payload.get("privacy_cleared") is not True):
        raise PermissionError("Receipt chưa khớp timeline, split Validation hoặc xác nhận quyền riêng tư.")


def canonical_source_page(repository, token):
    repository.actor(token, COORDINATORS)
    st.subheader(CANONICAL_PAGE)
    st.caption("Đối chiếu AVI và receipt ký bởi chủ dự án hoặc quản trị trust. Giao diện chỉ kiểm tra và tải hồ sơ.")
    try:
        raw = json.loads(confined(repository.settings.repo, DOSSIER).read_text(encoding="utf-8-sig"))
        candidates = {item["video_id"]: item for item in raw}
        if len(raw) != len(VIDEO_IDS) or set(candidates) != set(VIDEO_IDS):
            raise ValueError("Danh sách hồ sơ canonical không khớp bốn video.")
        video_id = st.selectbox("Video cần đối chiếu", VIDEO_IDS, key="canonical_video_id")
        item = candidates[video_id]
        st.write({"Đường dẫn AVI": item["path"], "SHA-256 của hồ sơ": item["source_sha256"]})
        st.caption("Thông số probe trong hồ sơ")
        st.json(item["metadata"])
    except (OSError, ValueError, KeyError, TypeError) as error:
        st.error(f"Không đọc được hồ sơ canonical: {error}")
        return
    st.download_button("Tải hồ sơ nguồn để đối chiếu",
        json.dumps(item, ensure_ascii=False, indent=2), file_name=f"{video_id}_canonical_dossier.json",
        mime="application/json", on_click="ignore")
    path = os.environ.get("GT_CANONICAL_REVIEW_POLICY")
    pin = os.environ.get("GT_CANONICAL_REVIEW_POLICY_SHA256")
    if not path or not pin:
        st.info("Chờ quản trị viên cấu hình pin trust root và timeline trước khi kiểm tra receipt đã ký.")
        return
    upload = st.file_uploader("Receipt canonical đã ký", type=["json"], key=f"canonical_receipt_{video_id}")
    if upload is not None and st.button("Xác minh receipt canonical"):
        try:
            policy = pinned_json(path, pin, "CANONICAL_POLICY_PIN_MISMATCH")
            verify_canonical_candidate(repository.settings.repo, item, json.loads(upload.getvalue()), policy)
        except (OSError, ValueError, PermissionError, KeyError, TypeError, AttributeError) as error:
            st.error(f"Receipt chưa được xác minh: {error}")
        else:
            st.success("Receipt hợp lệ cho AVI và timeline đã ghim. Chuyển receipt vào hồ sơ điều phối Scientific Gate.")
