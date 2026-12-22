"""Finite vocabulary. No commands, user text or network resources in the audio path."""
from dataclasses import dataclass
from .multi_floor_incident import DEMO, POLICY

WORDS = {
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
    "ground": "tầng trệt", "basement": "tầng hầm", "and": "và",
}
NAMES = {"tầng 1": "floor_01", "tầng 2": "floor_02", "tầng 3": "floor_03",
         "tầng trệt": "ground", "tầng hầm": "basement"}


@dataclass(frozen=True)
class Message:
    kind: str
    parts: tuple
    version: str = POLICY

    @property
    def text(self):
        return " ".join(WORDS[key] for key in self.parts).replace(" Đề nghị", ". Đề nghị").replace("..", ".")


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
