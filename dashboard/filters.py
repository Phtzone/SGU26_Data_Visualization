from dataclasses import dataclass


@dataclass(frozen=True)
class DashboardFilters:
    country: str
    year: int
    period: tuple[int, int]
    top_n: int
    vision: str


PAGES = ["Tổng quan toàn cầu", "Việt Nam và ASEAN", "Động lực phát thải",
         "Thống kê và dự báo", "EDA và chất lượng dữ liệu"]
