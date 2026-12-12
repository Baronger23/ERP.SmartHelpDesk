"""Fictional industrial service catalog. Values illustrate a demo, not operating limits."""

PROFILE = {"customers": 10, "sites": 20, "equipment": 60, "technicians": 16,
           "requests": 400, "pm_occurrences": 240, "history_months": 6}

CUSTOMERS = [
    ("An Phúc", "Bao bì", "Bình Dương"), ("Bình An", "Thực phẩm", "Đồng Nai"),
    ("Hải Sơn", "Cơ khí", "Long An"), ("Nam Việt", "Dệt may", "TP. Hồ Chí Minh"),
    ("Phú Hòa", "Nhựa kỹ thuật", "Bình Dương"), ("Tân Thành", "Điện tử", "Đồng Nai"),
    ("Minh Châu", "Kho lạnh", "Long An"), ("Đông Phát", "Gỗ nội thất", "Bình Dương"),
    ("Hưng Thịnh", "Nước và môi trường", "TP. Hồ Chí Minh"),
    ("Việt Hưng", "Chế biến nông sản", "Tây Ninh"),
]

TECHNICIANS = ["Nguyễn Minh Khôi", "Trần Quốc Bảo", "Lê Hoàng Nam", "Phạm Anh Tuấn",
    "Võ Thanh Tùng", "Đặng Minh Đức", "Bùi Ngọc Hân", "Nguyễn Hải Đăng", "Trần Gia Huy",
    "Lê Quang Vinh", "Phan Minh Nhật", "Võ Ngọc Linh", "Đỗ Thành Đạt", "Huỳnh Anh Khoa",
    "Nguyễn Phương Thảo", "Trương Bảo Long"]

MODELS = [
    {"code": "MNK", "model": "MP Air-45", "name": "Máy nén khí trục vít", "skill": "compressor",
     "unit": "bar", "metric": "Áp suất đầu ra", "min": 6.5, "max": 8.5, "normal": 7.4,
     "part": "LOC-KHI", "symptoms": ["Áp suất đường khí giảm khi chạy đủ tải", "Nhiệt độ đầu nén tăng cuối ca",
         "Máy nén phát tiếng rung khi chuyển tải", "Rò dầu tại cụm đường hồi", "Lưu lượng khí không ổn định"],
     "diagnoses": ["Lọc khí bám bụi làm giảm lưu lượng", "Két giải nhiệt bám bụi", "Khớp nối lệch tâm nhẹ",
         "Gioăng đường hồi lão hóa", "Van điều áp phản hồi chậm"]},
    {"code": "BOM", "model": "MP Pump-22", "name": "Bơm tuần hoàn", "skill": "pump",
     "unit": "m3/h", "metric": "Lưu lượng tuần hoàn", "min": 35, "max": 65, "normal": 52,
     "part": "PHOT-BOM", "symptoms": ["Bơm giảm lưu lượng sau vệ sinh đường ống", "Rò nước tại cụm phớt",
         "Rung tăng ở gối đỡ phía động cơ", "Áp suất đường hồi dao động", "Bơm khởi động nhưng lên nước chậm"],
     "diagnoses": ["Lưới lọc đầu hút bám cặn", "Phớt cơ khí mòn", "Căn chỉnh khớp nối chưa đúng",
         "Van một chiều đóng chưa kín", "Có khí trong đường hút"]},
    {"code": "CHL", "model": "MP Cool-90", "name": "Chiller giải nhiệt", "skill": "refrigeration",
     "unit": "°C", "metric": "Nhiệt độ nước ra", "min": 6, "max": 12, "normal": 8.2,
     "part": "CAM-BIEN", "symptoms": ["Nước lạnh không đạt nhiệt độ đặt khi tăng tải", "Chiller dừng theo cảnh báo lưu lượng",
         "Nhiệt độ nước ra dao động giữa các ca", "Quạt giải nhiệt phát tiếng ồn", "Cảm biến nhiệt độ có sai lệch"],
     "diagnoses": ["Dàn trao đổi nhiệt bám cặn", "Công tắc lưu lượng phản hồi chậm", "Lọc nước bám cặn",
         "Ổ đỡ quạt mòn", "Cảm biến nhiệt độ trôi giá trị"]},
    {"code": "TDC", "model": "MP Control-30", "name": "Tủ điều khiển động cơ", "skill": "electrical",
     "unit": "A", "metric": "Dòng vận hành", "min": 8, "max": 30, "normal": 19.6,
     "part": "CONTACTOR", "symptoms": ["Động cơ khởi động không ổn định ở ca sáng", "Tủ có cảnh báo quá nhiệt",
         "Tiếp điểm phát tiếng rung khi đóng tải", "Tín hiệu cảm biến chập chờn", "Biến tần ghi nhận lỗi gián đoạn"],
     "diagnoses": ["Tiếp điểm contactor mòn", "Lọc gió tủ điện bám bụi", "Cuộn hút contactor suy giảm",
         "Đầu nối tín hiệu lỏng", "Quạt làm mát biến tần hoạt động kém"]},
    {"code": "BT", "model": "MP Line-12", "name": "Băng tải đóng gói", "skill": "conveyor",
     "unit": "m/min", "metric": "Tốc độ băng tải", "min": 8, "max": 16, "normal": 12,
     "part": "VONG-BI", "symptoms": ["Băng tải lệch mép khi chạy có tải", "Tiếng ồn tại cụm con lăn cuối tuyến",
         "Tốc độ băng tải giảm theo tải", "Băng tải giật khi chuyển sản phẩm", "Cảm biến đếm sản phẩm bỏ nhịp"],
     "diagnoses": ["Độ căng hai bên băng chưa đều", "Vòng bi con lăn mòn", "Dây đai truyền động giãn",
         "Khớp truyền động có độ rơ", "Cảm biến quang bám bụi"]},
    {"code": "QHT", "model": "MP Vent-18", "name": "Quạt hút công nghiệp", "skill": "ventilation",
     "unit": "Pa", "metric": "Chênh áp đường hút", "min": 200, "max": 500, "normal": 340,
     "part": "DAY-DAI", "symptoms": ["Lưu lượng hút giảm tại khu đóng bao", "Quạt rung tăng vào cuối ca",
         "Dây đai phát tiếng trượt lúc khởi động", "Động cơ quạt nóng hơn các tuyến còn lại", "Chênh áp túi lọc tăng"],
     "diagnoses": ["Đường hút bám bụi", "Cánh quạt mất cân bằng do bám bụi", "Dây đai giãn",
         "Vòng bi cần kiểm tra", "Túi lọc cần thay theo tình trạng"]},
]

PARTS = [
    ("LOC-KHI", "Lõi lọc khí máy nén", 185000, 295000),
    ("LOC-DAU", "Lọc dầu cụm đầu nén", 320000, 485000),
    ("PHOT-BOM", "Bộ phớt cơ khí bơm tuần hoàn", 580000, 890000),
    ("CAM-BIEN", "Cảm biến nhiệt độ công nghiệp", 260000, 420000),
    ("CONTACTOR", "Contactor động cơ 32A", 420000, 650000),
    ("VONG-BI", "Vòng bi con lăn công nghiệp", 210000, 340000),
    ("DAY-DAI", "Bộ dây đai truyền động", 170000, 280000),
    ("GIOANG", "Bộ gioăng đường ống", 95000, 165000),
    ("QUAT-TU", "Quạt làm mát tủ điều khiển", 180000, 310000),
    ("DAU-BOI-TRON", "Dầu bôi trơn bảo trì (bình)", 380000, 560000),
    ("LUOI-LOC", "Lưới lọc đường hút", 145000, 245000),
    ("BO-MACH", "Bo điều khiển thay thế theo đơn đặt", 2850000, 3650000),
]

CURRENT_SCENARIOS = [
    ("received", 18), ("ready", 12), ("unacknowledged", 8), ("planned", 16),
    ("assigned", 16), ("in_progress", 6), ("waiting_material", 12),
    ("waiting_customer", 8), ("awaiting_approval", 8), ("rejected_estimate", 6),
    ("restored", 6), ("accepted", 4),
]

HISTORY_SCENARIOS = ["paid", "partial", "unpaid", "draft", "multi_visit", "late_restore",
                     "cancelled", "unpriced", "unbilled", "goodwill", "late_invoice", "paid"]


def scenario_list(total):
    current = [name for name, count in CURRENT_SCENARIOS for _ in range(count)]
    if total < len(current) + 20:
        # Small native-test profile, still exercises every main branch.
        current = [name for name, _ in CURRENT_SCENARIOS]
    history_count = total - len(current)
    history = [HISTORY_SCENARIOS[i % len(HISTORY_SCENARIOS)] for i in range(history_count)]
    for i in range(19, history_count, 20):
        history[i] = "callback"
    return history + current


def checklist(model):
    return [
        {"key": "operating", "label": model["metric"], "unit": model["unit"],
         "min": model["min"], "max": model["max"]},
        {"key": "vibration", "label": "Độ rung tại gối đỡ", "unit": "mm/s", "min": 0, "max": 4.5},
        {"key": "visual", "label": "Ngoại quan, rò rỉ và kết nối"},
        {"key": "cleanliness", "label": "Tình trạng vệ sinh và che chắn"},
    ]
