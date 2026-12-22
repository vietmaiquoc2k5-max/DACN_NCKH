"""Finite vocabulary. No commands, user text or network resources in the audio path."""
from dataclasses import dataclass
from .multi_floor_incident import DEMO, POLICY

WORDS = {
    "v11_single": ("Đề nghị mọi người tuân theo biển chỉ dẫn thoát nạn và hướng dẫn của lực lượng "
                   "phòng cháy chữa cháy. Không sử dụng thang máy thông thường để thoát nạn."),
    "v11_multi": ("Đề nghị mọi người thực hiện phương án thoát nạn của tòa nhà. "
                  "Không đi vào khu vực có khói hoặc lửa."),
    "v11_intro": "Chú ý. Hệ thống ghi nhận cảnh báo cháy tại các",
    "v11_unknown": "Có thêm cảnh báo chưa xác định được tầng.",
    "test_audio": "Đây là thông báo kiểm tra âm thanh của hệ thống FireWatch, không phải cảnh báo cháy.",
    "demo_intro": "Đây là tình huống diễn tập của hệ thống FireWatch.",
    "demo_prefix": "Hệ thống mô phỏng cảnh báo cháy tại",
    "demo_single": "Đề nghị thực hiện phương án thoát nạn đã được hướng dẫn.",
    "demo_multi": "Đề nghị thực hiện phương án thoát nạn của tòa nhà.",
    "warning_intro": "Chú ý. Hệ thống ghi nhận cảnh báo cháy tại",
    "evacuation_guidance": ("Đề nghị tránh khu vực có khói hoặc lửa, tuân theo biển chỉ dẫn thoát nạn "
                            "và hướng dẫn của lực lượng phòng cháy chữa cháy. "
                            "Không sử dụng thang máy thông thường để thoát nạn."),
    "multi_floor": ("Chú ý. Hệ thống ghi nhận cảnh báo cháy tại nhiều tầng của tòa nhà. "
                    "Đề nghị thực hiện phương án thoát nạn đã được phê duyệt và tuân theo hướng dẫn "
                    "của lực lượng phòng cháy chữa cháy."),
    "unknown_floor": ("Chú ý. Hệ thống ghi nhận cảnh báo cháy nhưng chưa xác định đầy đủ vị trí. "
                      "Đề nghị tuân theo biển chỉ dẫn và hướng dẫn của người có trách nhiệm."),
    "general": ("Chú ý. Hệ thống ghi nhận cảnh báo cháy. "
                "Đề nghị tuân theo biển chỉ dẫn và hướng dẫn của người có trách nhiệm."),
    "incident_update": ("Cập nhật cảnh báo. Hệ thống ghi nhận thêm cảnh báo tại khu vực khác của tòa nhà. "
                        "Đề nghị tiếp tục tuân theo phương án thoát nạn."),
    "floor_01": "tầng một", "floor_02": "tầng hai", "floor_03": "tầng ba",
    "floor_04": "tầng bốn", "floor_05": "tầng năm", "floor_06": "tầng sáu",
    "floor_07": "tầng bảy", "floor_08": "tầng tám", "floor_09": "tầng chín",
    "floor_10": "tầng mười", "parking": "nhà xe",
    "exit_stairs": ("Bình tĩnh sơ tán theo biển chỉ dẫn lối thoát hiểm. "
                    "Dùng cầu thang bộ thoát hiểm. Không sử dụng thang máy. "
                    "Nếu có khói hoặc lửa chắn đường, hãy tìm lối thoát khác."),
    "no_floor": "Hệ thống ghi nhận cảnh báo cháy. Chưa xác định được tầng.",
    "additional": "Có thêm cảnh báo ở vị trí chưa xác định rõ.",
    "ground": "tầng trệt", "basement": "tầng hầm", "and": "và",
}
NAMES = {f"tầng {n}": f"floor_{n:02d}" for n in range(1, 11)}
NAMES.update({"tầng trệt": "ground", "tầng hầm": "basement", "nhà xe": "parking"})


@dataclass(frozen=True)
class Message:
    kind: str
    parts: tuple
    version: str = POLICY

    @property
    def text(self):
        text = " ".join(WORDS[key] for key in self.parts)
        for start in ("Đề nghị", "Bình tĩnh", "Có thêm"):
            text = text.replace(" " + start, ". " + start)
        return text.replace("..", ".")


def two_level_message(floors, drill=False):
    names = [NAMES.get((f or "").strip().casefold()) for f in floors]
    known = list(dict.fromkeys(n for n in names if n))
    parts = ["demo_intro"] if drill else []
    if known:
        parts.append("v11_intro" if len(known) > 1 else "warning_intro")
        for i, name in enumerate(known):
            if i and i == len(known)-1:
                parts.append("and")
            parts.append(name)
        if None in names:
            parts.append("v11_unknown")
    else:
        parts.append("no_floor")
    parts.append("v11_multi" if len(known) > 1 else "v11_single")
    return Message("TWO_LEVEL", tuple(parts))


def live_message(floors, unknown=False, update=False):
    """Only speak floor names from the pinned local vocabulary."""
    names = [NAMES.get(f.casefold()) for f in floors]
    known = list(dict.fromkeys(n for n in names if n))
    if not known:
        return Message("E", ("no_floor", "exit_stairs"))
    parts = ["warning_intro"]
    for i, name in enumerate(known):
        if i and i == len(known) - 1:
            parts.append("and")
        parts.append(name)
    if unknown or None in names:
        parts.append("additional")
    parts.append("exit_stairs")
    return Message("F" if update else "D" if len(known) > 1 else "C", tuple(parts))


def announcement(mode, floors=(), unknown=False, action="auto"):
    if action == "test":
        return Message("G", ("test_audio",))
    if action == "preview":
        sample = floors[0] if floors else "C"
        templates = {
            "A": ("demo_prefix", "floor_02", "demo_single"),
            "B": ("demo_prefix", "floor_01", "and", "floor_03", "demo_multi"),
            "C": ("warning_intro", "floor_02", "evacuation_guidance"),
            "D": ("multi_floor",), "E": ("unknown_floor",), "F": ("incident_update",),
            "G": ("test_audio",), "Khác": ("general",),
        }
        if sample not in templates:
            raise ValueError("Mẫu không hợp lệ.")
        return Message("PREVIEW", ("demo_intro", *templates[sample]))
    demo = mode == DEMO
    prefix = ("demo_intro",) if demo else ()
    names = [NAMES.get(f.casefold()) for f in floors]
    if unknown or not names:
        return Message("E", prefix + ("unknown_floor",))
    if len(names) > 1:
        if demo and all(names) and len(names) <= 3:
            parts = ("demo_intro", "demo_prefix", *names[:-1], "and", names[-1], "demo_multi")
            return Message("B", parts)
        return Message("D", prefix + ("multi_floor",))
    if not names[0]:
        return Message("GENERAL", prefix + ("general",))
    if demo:
        return Message("A", ("demo_intro", "demo_prefix", names[0], "demo_single"))
    return Message("C", ("warning_intro", names[0], "evacuation_guidance"))
