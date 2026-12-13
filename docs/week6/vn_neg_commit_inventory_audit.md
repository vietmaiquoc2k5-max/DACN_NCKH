# Kiểm kê VN_NEG trong lịch sử Git

Kiểm kê ngày **13/12/2026 (+07:00)** trên nhánh `week6/technical-closure-20261208` tại SHA `fca996d895b20d3ee07c1b77b73e8f66ec54e8ea`. Working tree sạch trước và sau khi thu thập bằng chứng. Báo cáo này ghi lại snapshot trên và được công bố bằng một commit tài liệu sau đó.

## I. Phạm vi

Kiểm tra 293 commit reachable từ 13 nhánh local, 8 nhánh tracking `origin` và alias `origin/HEAD`, với 13 SHA đầu nhánh khác nhau và 0 tag. HEAD được kiểm kê có 225 commit tổ tiên tính cả HEAD. `git ls-remote` xác nhận tám nhánh công bố trên GitHub đều có ref tracking local cùng SHA. Các commit không còn reachable, refs ẩn, kho LFS, media ngoài Git và SQLite nằm ngoài phạm vi.

## II. Tổng hợp

| Hạng mục | ID duy nhất |
|---|---:|
| Xuất hiện trong lịch sử và tại HEAD được kiểm kê | 90 |
| Có nội dung video thực tế trong Git | 12, gồm 13 blob |
| Có Git LFS pointer | 0 |
| Có manifest/catalog nhưng thiếu blob video theo ID | 76 |
| Chỉ có tham chiếu log, audit hoặc tên thư mục | 2 |
| Có đường dẫn video bị xóa/thay thế trong diff | 1 |
| Có file video VN_NEG tại HEAD được kiểm kê | 0 |
| Có đường dẫn nguồn và SHA-256 trong Recovery V1 | 88 |
| Có tham chiếu upstream cụ thể | 1, `VN_NEG_01`, đang chờ xác minh |
| Có Draft được audit xác nhận tại thời điểm kiểm tra trước đó | 3 |
| Có review đã ký hoặc accepted trong bằng chứng đã đọc | 0 |
| Có decode receipt đã commit và khớp SHA nguồn pin | 88 |

## III. Danh sách theo ID

`N/<ID>.mp4` là đường dẫn được ghi trong inventory `datasets/negative_videos/<ID>.mp4`. Với 12 ID có video lịch sử, tên file Git và SHA-256 nằm ở mục IV. Commit gần nhất chứa từng ID tại thời điểm kiểm kê là `fca996d895b20d3ee07c1b77b73e8f66ec54e8ea`. Cột decode ghi giá trị theo Recovery V1 trên SHA nguồn pin.

| ID | Đường dẫn inventory hoặc tham chiếu | Commit đầu tiên | Split HEAD | Bằng chứng | Review | Decode Recovery V1 |
|---|---|---|---|---|---|---|
| `VN_NEG_01` | `N/VN_NEG_01.mp4` | `43a81938` | train | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_02` | `p0_complete_tests.log:27` | `6ec06e40` | — | Tham chiếu | Chưa xác nhận | Thiếu |
| `VN_NEG_03` | `N/VN_NEG_03.mp4` | `99115a61` | val | Blob lịch sử + catalog | Draft r3 | NORMAL_EOF |
| `VN_NEG_04` | `N/VN_NEG_04.mp4` | `99115a61` | test | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_05` | `.gitignore:43` | `256065e7` | — | Tham chiếu | Chưa xác nhận | Thiếu |
| `VN_NEG_06` | `N/VN_NEG_06.mp4` | `256065e7` | train | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_07` | `N/VN_NEG_07.mp4` | `256065e7` | train | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_08` | `N/VN_NEG_08.mp4` | `256065e7` | train | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_09` | `N/VN_NEG_09.mp4` | `256065e7` | train | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_10` | `N/VN_NEG_10.mp4` | `256065e7` | train | Catalog/inventory | Chưa xác nhận | DECODE_ERROR |
| `VN_NEG_11` | `N/VN_NEG_11.mp4` | `256065e7` | train | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_12` | `N/VN_NEG_12.mp4` | `256065e7` | train | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_13` | `N/VN_NEG_13.mp4` | `256065e7` | train | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_14` | `N/VN_NEG_14.mp4` | `256065e7` | train | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_15` | `N/VN_NEG_15.mp4` | `256065e7` | train | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_16` | `N/VN_NEG_16.mp4` | `256065e7` | train | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_17` | `N/VN_NEG_17.mp4` | `256065e7` | train | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_18` | `N/VN_NEG_18.mp4` | `256065e7` | train | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_19` | `N/VN_NEG_19.mp4` | `256065e7` | train | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_20` | `N/VN_NEG_20.mp4` | `256065e7` | train | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_21` | `N/VN_NEG_21.mp4` | `256065e7` | train | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_22` | `N/VN_NEG_22.mp4` | `256065e7` | train | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_23` | `N/VN_NEG_23.mp4` | `256065e7` | train | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_24` | `N/VN_NEG_24.mp4` | `256065e7` | train | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_25` | `N/VN_NEG_25.mp4` | `256065e7` | train | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_26` | `N/VN_NEG_26.mp4` | `256065e7` | train | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_27` | `N/VN_NEG_27.mp4` | `256065e7` | train | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_28` | `N/VN_NEG_28.mp4` | `256065e7` | train | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_29` | `N/VN_NEG_29.mp4` | `256065e7` | train | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_30` | `N/VN_NEG_30.mp4` | `256065e7` | train | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_31` | `N/VN_NEG_31.mp4` | `256065e7` | train | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_32` | `N/VN_NEG_32.mp4` | `256065e7` | train | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_33` | `N/VN_NEG_33.mp4` | `256065e7` | train | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_34` | `N/VN_NEG_34.mp4` | `256065e7` | train | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_35` | `N/VN_NEG_35.mp4` | `256065e7` | train | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_36` | `N/VN_NEG_36.mp4` | `256065e7` | train | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_37` | `N/VN_NEG_37.mp4` | `256065e7` | train | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_38` | `N/VN_NEG_38.mp4` | `256065e7` | train | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_39` | `N/VN_NEG_39.mp4` | `256065e7` | train | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_40` | `N/VN_NEG_40.mp4` | `256065e7` | train | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_41` | `N/VN_NEG_41.mp4` | `256065e7` | train | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_42` | `N/VN_NEG_42.mp4` | `256065e7` | val | Blob lịch sử + catalog | Save Draft do người dùng báo | NORMAL_EOF |
| `VN_NEG_43` | `N/VN_NEG_43.mp4` | `256065e7` | val | Blob lịch sử + catalog | Quan sát do người dùng báo | NORMAL_EOF |
| `VN_NEG_44` | `N/VN_NEG_44.mp4` | `256065e7` | val | Blob lịch sử + catalog | Draft r2 | NORMAL_EOF |
| `VN_NEG_45` | `N/VN_NEG_45.mp4` | `256065e7` | val | Blob lịch sử + catalog | Draft r7 | NORMAL_EOF |
| `VN_NEG_46` | `N/VN_NEG_46.mp4` | `256065e7` | val | Blob lịch sử + catalog | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_47` | `N/VN_NEG_47.mp4` | `256065e7` | val | Blob lịch sử + catalog | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_48` | `N/VN_NEG_48.mp4` | `256065e7` | val | Catalog/inventory | Chưa xác nhận | DECODE_ERROR |
| `VN_NEG_49` | `N/VN_NEG_49.mp4` | `256065e7` | val | Blob lịch sử + catalog | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_50` | `N/VN_NEG_50.mp4` | `256065e7` | val | Blob lịch sử + catalog | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_51` | `N/VN_NEG_51.mp4` | `256065e7` | val | Blob lịch sử + catalog | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_52` | `N/VN_NEG_52.mp4` | `256065e7` | val | Blob lịch sử + catalog | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_53` | `N/VN_NEG_53.mp4` | `256065e7` | val | Blob lịch sử + catalog | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_54` | `N/VN_NEG_54.mp4` | `256065e7` | test | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_55` | `N/VN_NEG_55.mp4` | `256065e7` | test | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_56` | `N/VN_NEG_56.mp4` | `256065e7` | test | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_57` | `N/VN_NEG_57.mp4` | `256065e7` | test | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_58` | `N/VN_NEG_58.mp4` | `256065e7` | test | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_59` | `N/VN_NEG_59.mp4` | `256065e7` | test | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_60` | `N/VN_NEG_60.mp4` | `256065e7` | test | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_61` | `N/VN_NEG_61.mp4` | `256065e7` | test | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_62` | `N/VN_NEG_62.mp4` | `256065e7` | test | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_63` | `N/VN_NEG_63.mp4` | `256065e7` | test | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_64` | `N/VN_NEG_64.mp4` | `256065e7` | test | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_65` | `N/VN_NEG_65.mp4` | `256065e7` | test | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_66` | `N/VN_NEG_66.mp4` | `e4cfd5a0` | UNASSIGNED | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_67` | `N/VN_NEG_67.mp4` | `e4cfd5a0` | UNASSIGNED | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_68` | `N/VN_NEG_68.mp4` | `e4cfd5a0` | UNASSIGNED | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_69` | `N/VN_NEG_69.mp4` | `e4cfd5a0` | UNASSIGNED | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_70` | `N/VN_NEG_70.mp4` | `e4cfd5a0` | UNASSIGNED | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_71` | `N/VN_NEG_71.mp4` | `e4cfd5a0` | UNASSIGNED | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_72` | `N/VN_NEG_72.mp4` | `e4cfd5a0` | UNASSIGNED | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_73` | `N/VN_NEG_73.mp4` | `e4cfd5a0` | UNASSIGNED | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_74` | `N/VN_NEG_74.mp4` | `e4cfd5a0` | UNASSIGNED | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_75` | `N/VN_NEG_75.mp4` | `e4cfd5a0` | UNASSIGNED | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_76` | `N/VN_NEG_76.mp4` | `e4cfd5a0` | UNASSIGNED | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_77` | `N/VN_NEG_77.mp4` | `e4cfd5a0` | UNASSIGNED | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_78` | `N/VN_NEG_78.mp4` | `e4cfd5a0` | UNASSIGNED | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_79` | `N/VN_NEG_79.mp4` | `e4cfd5a0` | UNASSIGNED | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_80` | `N/VN_NEG_80.mp4` | `e4cfd5a0` | UNASSIGNED | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_81` | `N/VN_NEG_81.mp4` | `e4cfd5a0` | UNASSIGNED | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_82` | `N/VN_NEG_82.mp4` | `e4cfd5a0` | UNASSIGNED | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_83` | `N/VN_NEG_83.mp4` | `e4cfd5a0` | UNASSIGNED | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_84` | `N/VN_NEG_84.mp4` | `e4cfd5a0` | UNASSIGNED | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_85` | `N/VN_NEG_85.mp4` | `e4cfd5a0` | UNASSIGNED | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_86` | `N/VN_NEG_86.mp4` | `e4cfd5a0` | UNASSIGNED | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_87` | `N/VN_NEG_87.mp4` | `e4cfd5a0` | UNASSIGNED | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_88` | `N/VN_NEG_88.mp4` | `e4cfd5a0` | UNASSIGNED | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_89` | `N/VN_NEG_89.mp4` | `e4cfd5a0` | UNASSIGNED | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |
| `VN_NEG_90` | `N/VN_NEG_90.mp4` | `e4cfd5a0` | UNASSIGNED | Catalog/inventory | Chưa xác nhận | NORMAL_EOF |

| Commit đầu tiên | Ngày giờ +07:00 | Đường dẫn bằng chứng | Refs chứa commit |
|---|---|---|---|
| `43a81938f8d77bf40466377addc4e823e9e00c42` | 25/10/2026 16:48:33 | `data/video_dataset_list.csv` | Mọi nhánh đã kiểm tra |
| `99115a614e747914c1e093d9428ce980b7dd35e1` | 02/11/2026 15:03:59 | `data/video_dataset_list.csv` và đường dẫn frame | Mọi nhánh đã kiểm tra |
| `256065e7e54c35c335e6953d0bc373829ac94997` | 11/11/2026 21:23:52 | `data/video_dataset_list.csv`, `.gitignore` cho `05` | Mọi nhánh đã kiểm tra |
| `6ec06e407ed8a6043d003dbbdca6958080b5fce6` | 13/11/2026 17:43:55 | `runs/benchmarks/week4_dataset_recovery/run_20261113_v2/p0_complete_tests.log:27` | Mọi nhánh đã kiểm tra trừ `main` local |
| `e4cfd5a0727d589cbc8ee6b376430c8a1e3cfb7d` | 08/12/2026 22:48:19 | `reports/audits/firewatch_video_inventory.csv` | `fix/week6-eof-auditor-closure-20261208`, `week6/technical-closure-20261208` và hai ref tracking |

## IV. Đối chiếu SHA-256

Commit `49e62b2e95f5e3740f44ca107b655aa66d8413f2` thêm 12 file ngày 26/11/2026. Commit `93cecfe6be7488ce52485a6904eea47a8024de54` xóa `VN_NEG_43.mp4.mp4` và thêm `VN_NEG_43.mp4` có header EBML. Hai tip local còn video là `fix-4` (`ac2ad282caa8b79a755cd6994070ce93821b2e95`) và `backup/week6-before-large-file-recovery-20261129` (`1589253bf86f789b255983b0ab4a8a6a13eaede2`).

Tất cả 13 blob có SHA-256 khác SHA nguồn pin tương ứng. Tên file dưới đây nằm trong `Validation_Negative_12_Videos/01_Candidates_12/`.

| ID | File | Định dạng header | SHA-256 blob Git | SHA-256 nguồn pin |
|---|---|---|---|---|
| `VN_NEG_03` | `VN_NEG_03.mp4.mp4` | MP4 | `e1238cefd2820fe8cf423bd4dd8fc7d16cb1c5a4520eed636536c86bd62cbe1a` | `25fda9ea2b1ca96ca51b74fa34b6b75e67ffb06daa0fc0cb4f7eeb1f840e6b94` |
| `VN_NEG_42` | `VN_NEG_42..mp4` | MP4 | `6dc8bc35953409c7b4789748f869ec707fb228d73695720451ebb318b41fbf02` | `0ee3d9e16ed5eaedbdbc47afb5f2f3d954e1c154a31ee8f96ffd7c5995655bb6` |
| `VN_NEG_43` | `VN_NEG_43.mp4.mp4` | MP4 | `f4ac558f5136ae036c63d7f595644f1434355e98372c89bec7286dacb5e294f7` | `b2eb931d53b51f412a7eb40714d193715399fe486fc4343c6dc3603265607ad4` |
| `VN_NEG_43` | `VN_NEG_43.mp4` | EBML | `8d310e0c4cf5208eb14e54be2ec78fb9cab1bc78bcb0f9022e3c4bfbc86d4bd0` | `b2eb931d53b51f412a7eb40714d193715399fe486fc4343c6dc3603265607ad4` |
| `VN_NEG_44` | `VN_NEG_44.mp4.mp4` | MP4 | `88c6c18fb61aa5602d91a80abd889fc7e7b9881ab84bfb9e23950cbc553eda71` | `f258e18b51540801e26ac2e8053aa92a34db8c8daf66ae16f965db83d53bcc4e` |
| `VN_NEG_45` | `VN_NEG_45.mp4.mp4` | MP4 | `d1e74f3255d11efa053e394a455c6c76b159b8723e79bc3609af4ae4ae45ad50` | `0e6a343c81cea59e54551cee61d30df97d921b9e9c98cf674db91fea57649c28` |
| `VN_NEG_46` | `VN_NEG_46.mp4.mp4` | MP4 | `34701550aa53e4b930d3478b293367d84df2603bee19dac887666b7272c9dcb0` | `346db12914a5f2d51b8681bd33fb494f6f54e84543f071ac281e674d91f65b22` |
| `VN_NEG_47` | `VN_NEG_47.mp4.mp4` | MP4 | `5c8a0013902a5dd9af1967d4f207b8209166e8a67bab1e514dff90ff5bfc0ea2` | `3b6f4e6cda8b6662072408828e020dc9818f76f394a613e5f810b54f120e9bad` |
| `VN_NEG_49` | `VN_NEG_49.mp4.webm` | EBML | `0781b63a889d6cdf7e2d2c15b04ffe382b29b932eb31deb2548ffbf07613c443` | `e0a2599f06c7a9774a1ff391b38828e09d36464d58fe8131eb35a27cfaf75b74` |
| `VN_NEG_50` | `VN_NEG_50.mp4.mp4` | MP4 | `e41f153db64e3fbdc0001206ea8c197ac8e7ba8de9f89cd040e26283119d571b` | `712ab0b474690b047bca2bfc83c30d405f76374dd0add83259ec45145bc9f361` |
| `VN_NEG_51` | `VN_NEG_51.mp4` | MP4 | `5f6685a89dff25bf0051383f8fc9e210213417bf0c76240e26ed378e5b05ed0a` | `90c0a880490c9c7219c366355ef46603c219db3c8479d070975d5029d8297339` |
| `VN_NEG_52` | `VN_NEG_52.mp4.mp4` | MP4 | `770ad3434a12b6c5fea83a3898d0905f136ff53f1b4d6479e5e0194c633f61c1` | `273294e4a2c3e2c8ec5902b4c5848e45b7b2a74d3f0079516ac3b68ca44fc160` |
| `VN_NEG_53` | `VN_NEG_53.mp4.mp4` | MP4 | `4ddcb25fbc90873d8da40e0ecd72f660733d8a0d672441c6d016dbebd06a178b` | `2c1a0dababe5a006d657d40b28ddc526f0d8e21da28027f4fd944594241ffadb` |

Có 63 ID (`01, 03–04, 06–65`) có hai SHA khai báo khác nhau giữa `data/negative_videos_manifest.json` tại `62785d7b4cdd1b499c99abbd016ecedf6fa1ee35` và `015811cad1b44073e51893b80c46ad04a5cc5c0c`. Byte nguồn ứng với các SHA cũ chưa được xác minh.

## V. Bằng chứng còn thiếu và Gate

- Thiếu blob video với ID đã có catalog hoặc inventory: `01, 04, 06–41, 48, 54–90`.
- Thiếu SHA và receipt: `02, 05`. Thiếu tham chiếu upstream cụ thể: `02–90`. `01` có tham chiếu và đang chờ xác minh.
- Thiếu audit xác nhận trạng thái review: `01–02, 04–43, 46–90`. Audit đã ghi nhận [Draft `03` r3](vn_neg_03_revision_3_integrity_audit.md), [Draft `44` r2](vn_neg_44_draft_and_validation_gate_audit.md) và [Draft `45` r7](vn_neg_45_draft_and_validation_gate_audit.md) tại thời điểm các audit đó chạy.
- 88 receipt tại `a127fd78d11a8ebecdbe93ede7f39e926a0c77a9` gồm 28 `NORMAL_EOF`, 58 `UNKNOWN_EOF` và 2 `DECODE_ERROR` (`10, 48`). Recovery V1 ghi `NORMAL_EOF` cho 86 nguồn pin và `DECODE_ERROR` cho `10, 48`. [Bảng technical integrity](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/VIDEO_TECHNICAL_INTEGRITY_SUMMARY.csv)
- Gate Recovery V1 ghi `BLOCKED`, `phase_3_eligible=false`, negative verified `0/13`, exposure FAR admissible `0/5 giờ`. Cả cohort `03, 42–53` có `admissible_far=false`. `48` có `FAIL_TRUNCATED_STREAM`. [Gate report](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json)
- Đối chiếu trực tiếp nguồn pin của cohort trước khi dùng evidence. Ưu tiên `43` vì hai bản Git khác SHA pin, `48` vì lỗi truncated, và `03, 44, 45` vì audit chỉ xác nhận Draft. Kiểm tra riêng `02, 05` để xác định có ID video riêng hay chỉ là tham chiếu của quy trình đăng ký dữ liệu.

## VI. Evidence

| Bằng chứng | Lệnh và artifact | Trạng thái |
|---|---|---|
| Phạm vi Git | `git rev-parse HEAD`, `git --no-optional-locks status --short --branch`, `git for-each-ref`, `git rev-list --all --count`, `git ls-remote --symref origin HEAD 'refs/heads/*' 'refs/tags/*'` | VERIFIED |
| 90 ID | `git log --all --reverse --topo-order --format=%H%x09%T%x09%cI%x09%P` và `git cat-file --batch` để đọc tree, text blob và commit message trong bộ nhớ | VERIFIED |
| Blob, LFS và thay thế đường dẫn | `git cat-file blob <oid>` để tính SHA-256 và kiểm tra header, `git ls-tree -r HEAD`, `git branch -a --contains 49e62b2e`, `git log --all --full-history -m --name-status --diff-filter=D` giới hạn theo đường dẫn video. Đối chiếu thêm 45 blob video mang tên khác với các SHA và kích thước đã biết, không có bản trùng. | VERIFIED |
| SHA nguồn và receipt | [Source provenance](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/VIDEO_SOURCE_PROVENANCE_SUMMARY.csv) tại `ee5bcd3f275a07209e9f565219e55e4482a70cd0`. Đọc `video_decode_audit.csv` và các `receipts/<sha256>.json` ở `reports/audits/week6/human_review_evidence_20261210_152610/` tại `a127fd78` bằng `git show <sha>:<path>`. | VERIFIED cho artifact. NOT VERIFIED cho upstream provenance và decode của 13 blob lịch sử theo chính SHA của chúng. |
| Draft và Gate | Audit Markdown liên kết ở mục V và `validation_gate_result.json` tại `ee5bcd3f`. | VERIFIED tại snapshot đã commit. NOT VERIFIED cho SQLite runtime hoặc kết quả chạy lại Gate. |
