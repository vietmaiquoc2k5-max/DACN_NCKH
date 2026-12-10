# Kiểm tra split D-Fire thực tế

Dùng SHA-256 cho exact duplicate. Sàng lọc chẩn đoán near duplicate dùng dHash grayscale 64 bit và Hamming ≤3. Mỗi dòng đếm số file ở vế phải có ít nhất một ảnh ở vế trái với dHash gần và SHA khác. Các ứng viên chưa được xác nhận là cùng cảnh.

| Cặp split | Số SHA trùng | Số file vế phải có ứng viên ảnh gần |
| --- | ---: | ---: |
| train / val | 2547 | 1851 |
| train / test | 0 | 978 |
| val / test | 0 | 750 |

File kiểm tra theo split: `{'train': 17221, 'val': 4700, 'test': 2153}`. Decode lỗi: `{'train': 0, 'val': 0, 'test': 0}`. Digest ràng buộc tên và SHA vật lý của mỗi split: `{'train': '598ad2c893465ad1c2cfd7c196d50b54c7a488ae4b92ef0c8eafa62a19888f87', 'val': '2e256398886ecabbe3a528b4c33d32b6136b891e1e86897be0d0ca39487380e3', 'test': '8eda4be9617040659d0610a4c003bc60edadfdb7e5551ef79659a668c4fc64e8'}`. Còn thiếu scene/source mapping đã phê duyệt và liên kết split-to-training-run. Membership hiện tại được đọc theo thư mục vật lý, chưa đủ để chấp nhận độc lập khoa học.
