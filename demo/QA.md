# 30 câu hỏi phản biện

1. **Vì sao chọn OWID?** Có chuỗi quốc gia–năm, tài liệu nguồn và cả hai cách hạch toán CO₂. Cần kiểm tra độ phủ từng biến.
2. **Vì sao không cộng hai số dòng CSV?** Một quốc gia–năm có thể hiện diện trong cả hai. Ghép trái bảo toàn đơn vị quan sát.
3. **Có 223 quốc gia độc lập không?** Đây là 223 mã ba ký tự, gồm cả vùng lãnh thổ. World được giữ riêng.
4. **Vì sao chỉ phân tích chính từ 1990?** Đây là cửa sổ chung để so sánh sản xuất và tiêu dùng. Dữ liệu từ 1950 dùng cho khảo sát thiếu.
5. **Tại sao GDP dừng ở 2022?** Bản CO₂ đang dùng không có GDP từ 2023. Không kéo dài bằng ngoại suy.
6. **Phân nhóm thu nhập thay đổi theo năm không?** Giữ cố định thành viên theo API World Bank lưu ngày 14/12/2026 để quan sát một tập nước ổn định. Không diễn giải như phân loại lịch sử.
7. **Tại sao tổng nhóm khác World?** Có mã thiếu phân loại, khác biệt độ phủ và phạm vi tổng hợp. Dùng World gốc cho KPI toàn cầu.
8. **Vì sao không điền 0?** Thiếu quan sát khác phát thải bằng 0. Chỉ nội suy tối đa hai năm giữa hai quan sát cùng mã.
9. **KS chứng minh bảo toàn phân phối không?** Không. Hai mẫu dùng lại phần lớn điểm dữ liệu, chỉ dùng D để mô tả.
10. **Có thể kết luận MAR không?** Không. Bản đồ nhiệt cho biết sự tập trung khoảng trống nhưng chưa xác định được quá trình phát sinh thiếu.
11. **Vì sao giữ ngoại lai?** Nước nhỏ hoặc nền kinh tế khai thác có thể có cường độ rất cao thực sự. IQR chỉ là tín hiệu để kiểm tra.
12. **Vì sao HSL?** Có thể điều chỉnh riêng sắc, độ bão hòa và độ sáng. Độ sáng HSL không bằng độ chói cảm nhận, cần kiểm tra tương phản riêng.
13. **Nguyên lý Gestalt nào có thể chỉ trực tiếp?** Khoảng gần giữa KPI và delta, vùng bao từng biểu đồ và liên tục của chuỗi thời gian.
14. **Vì sao bản đồ dùng tỷ lệ?** Tổng lượng dễ bị quy mô dân số chi phối. Thanh xếp hạng trả lời câu hỏi về tổng lượng.
15. **Tại sao chặn thang màu ở P95?** Giữ độ phân giải màu cho phần đông quốc gia. Đọc tooltip khi so sánh phần đuôi.
16. **Kruskal–Wallis kiểm tra gì?** So sánh phân phối theo thứ hạng. Chỉ diễn giải khác biệt vị trí khi hình dạng nhóm phù hợp.
17. **Vì sao Bonferroni?** Có sáu cặp, nhân p với sáu và chặn trên ở 1 để kiểm soát sai lầm loại I theo họ kiểm định.
18. **Bootstrap làm gì?** Lấy mẫu có hoàn lại theo quốc gia trong từng nhóm 2.000 lần để xem trung bình và trung vị nhạy ra sao.
19. **CI khác PI thế nào?** CI mô tả bất định của ước lượng. PI cho quan sát tương lai còn bao gồm nhiễu quan sát.
20. **Có thể dùng tương quan để kết luận GDP gây ra CO₂?** Không. Cơ cấu ngành, năng lượng và thương mại đều có thể tác động tới hai biến.
21. **Kaya có phải mô hình nhân quả?** Đây là đồng nhất thức. Sau đổi đơn vị, sai số tái tạo tối đa xấp xỉ 0,0601% trên 168 dòng kiểm tra.
22. **Mỹ đã tách rời tuyệt đối chưa?** Theo lãnh thổ có trong 1990–2022, theo tiêu dùng chưa. Mốc đầu và cuối ảnh hưởng kết luận.
23. **Việt Nam tăng nhanh nhất ASEAN không?** Trong sáu nước, Malaysia tăng nhiều điểm hơn Việt Nam giai đoạn 2010–2024. Việt Nam có tỷ lệ cuối kỳ cao nhất mẫu.
24. **Vì sao không dùng mô hình phức tạp hơn?** Chuỗi 2000–2025 có 26 điểm. Mô hình đơn giản cho phép so sánh ngoài mẫu với mốc giữ nguyên và giải thích độ nhạy.
25. **Dự báo 2035 đáng tin đến đâu?** Chỉ kiểm tra đến kỳ hạn sáu năm. Đổi năm bắt đầu thay đổi mô hình, nên đọc 36,83 Gt như một ngoại suy có điều kiện.

## Phản biện nhanh sau trang 9

26. **Điện hóa thạch giảm tỷ trọng, sao vẫn tăng sản lượng?** Tổng điện tăng từ 91,72 lên 303,58 TWh. Phần hóa thạch trong tổng lớn hơn ấy tăng từ 63,10 lên 175,22 TWh. Xem trang 5.
27. **52,92% có phải tỷ trọng hóa thạch năm 2024?** Đây là phần tăng điện hóa thạch chia cho phần tăng tổng điện, tức 112,12 / 211,86. Tỷ trọng năm 2024 dùng 175,22 / 303,58, khoảng 57,72%.
28. **75,3% có phải tỷ lệ phát thải của nhà máy điện than?** CO₂ từ than tăng 162,916 triệu tấn trên toàn nền kinh tế. Chia cho mức tăng ròng 216,473 triệu tấn CO₂ của cả nước được 75,3%. Chưa tách riêng nhà máy điện.
29. **Có thể kết luận đầu tư tái tạo không hiệu quả?** Chưa thể. Muốn ước lượng lượng CO₂ tránh được cần kịch bản đối chứng về nguồn điện thay thế, phụ tải và phát thải từng nguồn.
30. **Cường độ điện giảm mà phát thải vẫn tăng có mâu thuẫn?** Cường độ đo CO₂e vòng đời trên mỗi kWh. Tổng CO₂ lãnh thổ tính nhiều ngành. Ngay với cường độ điện, 484,32 năm 2024 thấp hơn 553,89 năm 2019 nhưng cao hơn 450,72 năm 2010.
