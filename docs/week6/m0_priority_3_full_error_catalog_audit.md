# FireWatch — Kiểm toán đầy đủ M0 Error Catalog trước Priority 3

**`P3_AUDIT_PARTIAL`**. Đã đối chiếu đủ 60 ID, đúng 1 Validation, 40 Train và 19 Test. Có 46 ca `PARTIAL` và 14 ca `MISMATCH` khi đối chiếu frame theo PTS. Cả 60 ca vẫn `PENDING_REVIEW`. Thiếu 17 video và 60 JPEG trong các cây Git đã kiểm tra. Gate `BLOCKED`, `phase_3_eligible=false`.

## A. Phạm vi commit

- GitHub HEAD của `week6/technical-closure-20261208` lúc kiểm toán là `eb007995e2969b30cf6934acae107435f0e0fdf6`, commit báo cáo nền, ngày 2026-12-13 23:22:26 +07:00. Commit cha `30549b926fc9498f7c95509ef5b4ec2f3e652b13`. [Báo cáo nền](pre_priority_3_validation_gate_recheck.md)
- GitHub `main` là `469992308dae646d37ae2036fb9741ec5338d02e`. Merge base `3f9ee7d8858c18059e56915224c8f3715382bdb3`. Week 6 đi trước 67 và đi sau 20 commit so với `main`. GitHub không công bố nhánh `fix-4`.
- Commit audit `e1a48f2a4e7cb922f0e37fb5abbabcc825489d2d` chứa worksheet và bảng PTS. Rebuild M0 ghi source HEAD `ebf228043e1b7049821c0fbbd5acc35f032df123`. Validator `ec6656eb4ef029188ae33c481a21aa94cbec41cd` ghi 0 human verified và 60 pending. [Gói audit](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/tree/e1a48f2a4e7cb922f0e37fb5abbabcc825489d2d/runs/week6_human_review_audit_20261206_ebf22804/)
- Đã kiểm tra cây của cả tám nhánh GitHub, gồm `main`, Week 6, nhánh audit, `fix/week6-eof-auditor-closure-20261208`, `optimization/firewatch-v2`, `publish/week6-hardening`, `release/week6-engineering-selective` và `sync/fix4-all-files-20261207`.

## B. Tổng hợp

| Kết quả cấp ca | Số ca | Bằng chứng |
| --- | ---: | --- |
| VERIFIED | 0 | Chưa có byte video và JPEG để xác minh trọn vẹn từng ca trong commit. |
| PARTIAL | 46 | Metadata khớp. Receipt FFmpeg ghi MAE không vượt ngưỡng 5. |
| MISMATCH | 14 | MAE của FFmpeg vượt 5. Timeline v2 xác nhận PTS nằm ở thứ hạng thấp hơn frame manifest một đơn vị. |
| NOT_VERIFIED | 0 | Cả 60 ca đều có metadata để đối chiếu. Nội dung cảnh và byte media vẫn chưa xác minh. |
| BLOCKED | 0 | Cả 60 ca đều được liệt kê. Việc xem media và kiểm lại hash JPEG bị chặn. |
| PENDING_REVIEW | 60 | Hai worksheet và mẫu adjudication chưa có quyết định reviewer. |

## C. Split audit

Cả 60 ID khớp giữa hai worksheet, mẫu adjudication và bảng PTS. Membership khớp split manifest, gồm Validation `ERR_006 / VN_NEG_03`, 40 Train và 19 Test trên `VN_NEG_04`. Toàn bộ Test là `TEST_AUDIT_ONLY_NO_TUNING`. Cả 14 ca mismatch thuộc Train. Chưa thấy SHA nguồn trùng giữa các split trong 17 nguồn này. Physical split và near-duplicate toàn dataset vẫn thuộc phạm vi Gate.

[Worksheet reviewer 1](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/e1a48f2a4e7cb922f0e37fb5abbabcc825489d2d/runs/week6_human_review_audit_20261206_ebf22804/reviewer_1_blind_worksheet.csv) / [Worksheet reviewer 2](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/e1a48f2a4e7cb922f0e37fb5abbabcc825489d2d/runs/week6_human_review_audit_20261206_ebf22804/reviewer_2_blind_worksheet.csv) / [Split manifest](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/eb007995e2969b30cf6934acae107435f0e0fdf6/datasets/vn_dataset/split_manifest.csv)

## D. Bảng 60 ca

`FIRE` và `SMOKE` là dự đoán M0 tính lại từ alert đã commit. Báo cáo rebuild ghi category `UNVERIFIED` và GT trống. Mỗi dòng dùng run và checkpoint ở mục F, vẫn `PENDING_REVIEW`. SHA JPEG và đường dẫn đầy đủ được pin trong worksheet theo ID. Chưa tìm thấy byte JPEG để xác minh kích thước và SHA của ảnh từ commit. Video, SHA và kích thước pin ở bảng nguồn mục F.

| ID | Split | Video | Timestamp gốc (s) | Frame | Dự đoán | SHA-256 JPEG pin | Audit |
| --- | --- | --- | --- | ---: | --- | --- | --- |
| ERR_001 | test | VN_NEG_04 | 1421.80 | 42654 | FIRE | `b473b6de406feb300b7974cf96fd2040dada2da84f5eaa52f394f24c032209f1` | PARTIAL |
| ERR_002 | train | VN_NEG_01 | 3468.00 | 208080 | SMOKE | `7064dc68ef3cb3babafa2c481f41d3c522d4f555eb62c41014dfc228bf6859d1` | PARTIAL |
| ERR_003 | test | VN_NEG_04 | 1526.60 | 45798 | FIRE | `1f40b0db4c5da521a5271b62ed1b3948204c06fa84c7a78b0b9046f774724893` | PARTIAL |
| ERR_004 | train | VN_NEG_01 | 3763.20 | 225792 | SMOKE | `a909018bbf3e7477e2a568d60def93ec663279da1a32b4c8a2a3a7baa2a106b6` | PARTIAL |
| ERR_005 | test | VN_NEG_04 | 4289.20 | 128676 | FIRE | `eb2497cfaca73c1e071720e2c9343e83e87512ca57acd91ce784d2eaf30c3b03` | PARTIAL |
| ERR_006 | val | VN_NEG_03 | 13.80 | 414 | SMOKE | `2795ca33fd8827b3ad6cbcffc44c0001d7e1a082775bb3490adf12cd90f613ed` | PARTIAL |
| ERR_007 | test | VN_NEG_04 | 4296.60 | 128898 | FIRE | `c4df15e3e22e8324b14a2603db98d50399776cac88f36c648a33cf5cbd5955df` | PARTIAL |
| ERR_008 | test | VN_NEG_04 | 1050.00 | 31500 | SMOKE | `56622f6e76bec8a8c26b6bfad6401ce37c0d840cd3468f5c0bbb483c2824b2a5` | PARTIAL |
| ERR_009 | train | VN_NEG_13 | 79.80 | 1995 | FIRE | `c78e7e311ace4a85eb689ff257fc520e82f4175360febaf2f7f7d1385a356f8f` | PARTIAL |
| ERR_010 | test | VN_NEG_04 | 3796.60 | 113898 | SMOKE | `ee2eceb4e869cc20bc65baf605b8b217bbc5b3c30e0e4980242896e45ea18519` | PARTIAL |
| ERR_011 | train | VN_NEG_15 | 21.00 | 525 | FIRE | `9d933886ffd3825e899d9e28d44b18d5199a116c3f0dbcabec798696a124a3c6` | PARTIAL |
| ERR_012 | test | VN_NEG_04 | 3801.80 | 114054 | SMOKE | `06ee8ab5d739de9665cf22a38c7743d108e5ab83243fe4385ac601faf16f2451` | PARTIAL |
| ERR_013 | train | VN_NEG_15 | 32.20 | 805 | FIRE | `633c481501579bace287b53585b3e35e16d3f052d9a1a404ca9ffcd0afebf307` | PARTIAL |
| ERR_014 | test | VN_NEG_04 | 3808.80 | 114264 | SMOKE | `5a71a2e5ac32a029ba19aacf98b33b9d79129772f8daa95c382772d0f1049e86` | PARTIAL |
| ERR_015 | train | VN_NEG_18 | 81.80 | 2045 | FIRE | `f68d07f7aa15afc9388b9a0e4f033d616c8134e5e91fd4868ddcac6246bdf9ba` | PARTIAL |
| ERR_016 | test | VN_NEG_04 | 3814.00 | 114420 | SMOKE | `491c4c8fa619d6e8dd30dc1a079725223d9593c6de7538cd2783f5233968b4e2` | PARTIAL |
| ERR_017 | train | VN_NEG_21 | 73.20 | 2196 | FIRE | `2ab92d7ecb04f48214744a596e149889ab3892ef9f932229609833ce1085d5c9` | PARTIAL |
| ERR_018 | test | VN_NEG_04 | 3825.60 | 114768 | SMOKE | `335b42b3d87dd18bf126f6f80d49042583b7fdb378ba071cb17840c2d533ec32` | PARTIAL |
| ERR_019 | train | VN_NEG_21 | 523.40 | 15702 | FIRE | `d3d9d66ddf518bc7391850171ef34bedfe2724f8c137fa3071d6f642137feb62` | PARTIAL |
| ERR_020 | test | VN_NEG_04 | 3831.40 | 114942 | SMOKE | `71381052f594ba12f3aa0c9981159e00d6254406eb303944ab9c9e13b413b94c` | PARTIAL |
| ERR_021 | train | VN_NEG_25 | 105.40 | 3162 | FIRE | `19ccbbd4f49eede5abf3d38b62414588784f330ba99b6028c4512860de32c292` | PARTIAL |
| ERR_022 | test | VN_NEG_04 | 3836.60 | 115098 | SMOKE | `dfcff6a9dfc324b5070eebcf416844f91ac8ac3f29a25565ea0ef222c6e8f0d9` | PARTIAL |
| ERR_023 | train | VN_NEG_25 | 195.80 | 5874 | FIRE | `142b0b5afa6e4901a6ab113b91c0fecae3a88ec095203b9609dd870c6ec75590` | PARTIAL |
| ERR_024 | test | VN_NEG_04 | 3870.60 | 116118 | SMOKE | `38657ea61368da7316e42b3f862a00c05e89762856ff4b13203847aa838f28d7` | PARTIAL |
| ERR_025 | train | VN_NEG_29 | 201.60 | 5040 | FIRE | `882d2ea1a43997cdbc5dc537fcaf6700166d01f3c46b3cb18381d19bedd73d3c` | PARTIAL |
| ERR_026 | test | VN_NEG_04 | 3879.20 - 3884.20 | 116376 | SMOKE | `e9019bbd5661c881993d5f93a2d1f4d266edc19de73118942d6fc511509f30e4` | PARTIAL |
| ERR_027 | train | VN_NEG_30 | 32.03 | 960 | FIRE | `54f1087b7ca24d12dd99ad38553d48a59a6780f76bc0bf0b58278d1a2b019f36` | MISMATCH |
| ERR_028 | test | VN_NEG_04 | 3898.00 | 116940 | SMOKE | `415cc65f7b381f17ee824adfa0fe2d1b8bed106bfc4d3a015309424ad5755d01` | PARTIAL |
| ERR_029 | train | VN_NEG_31 | 323.52 | 19392 | FIRE | `3d2c6bbe93531040b9f8c1308d1cee3916f663f90af3bb3c168f221058c4f517` | MISMATCH |
| ERR_030 | test | VN_NEG_04 | 3906.80 | 117204 | SMOKE | `7fc6b842975c44e2e3c2bbe5b2df0f49ce32ba6e6f2b7690793df9e35327f915` | PARTIAL |
| ERR_031 | train | VN_NEG_31 | 345.35 | 20700 | FIRE | `fcb241e3bbfb3254512d2e96e1f5388483cd8c080021a6af220b1e98c3e74610` | MISMATCH |
| ERR_032 | test | VN_NEG_04 | 4251.40 - 4286.40 | 127542 | SMOKE | `e396f901ebfe31498f6e40bf18cd5731650e4762d27c436aa422e9b2595a8bc1` | PARTIAL |
| ERR_033 | train | VN_NEG_31 | 350.75 | 21024 | FIRE | `309beb2063761f2e1115aa7f64d70222aca7a394064a345a780281b3296db187` | MISMATCH |
| ERR_034 | test | VN_NEG_04 | 4293.40 | 128802 | SMOKE | `d8a306d74e8a22aabf66e92ba0be0a3e9ee65d4d51d7930f753de7680163846d` | PARTIAL |
| ERR_035 | train | VN_NEG_31 | 363.76 | 21804 | FIRE | `38da54888eccf71f596da0f7033143ee13a146bba4210189ce9758f73b560c14` | PARTIAL |
| ERR_036 | test | VN_NEG_04 | 4350.20 | 130506 | SMOKE | `fde5eecf8b46d5abb579bd90d47518a9b1d1fcf5a23b47e5c3d37bbe42e54487` | PARTIAL |
| ERR_037 | train | VN_NEG_31 | 421.02 | 25236 | FIRE | `147842baccfaee58777f255bf80a85a65e74d4f5df782e86fa3d02a6c5b9e13b` | MISMATCH |
| ERR_038 | train | VN_NEG_06 | 5.20 | 156 | SMOKE | `211398ba67af6373839867b077c901b64aee54e5cda10441f087789d6fb865db` | PARTIAL |
| ERR_039 | train | VN_NEG_31 | 435.44 | 26100 | FIRE | `c832cb377d6998cb68b31eebe41678c2d43ae9a7293eeb020ce16bd39da413a3` | MISMATCH |
| ERR_040 | train | VN_NEG_06 | 10.40 | 312 | SMOKE | `4a706c5cf71b59f670d448c5a10a23d2b98579f00ffa240b8f94baa410135037` | PARTIAL |
| ERR_041 | train | VN_NEG_31 | 561.96 | 33684 | FIRE | `700cd4280ed50ccb60a70ea349434fd5314c245a1ef043ff431ab873fd7a8fc5` | MISMATCH |
| ERR_042 | train | VN_NEG_06 | 67.60 | 2028 | SMOKE | `2791c07d57e73d7ee93d95e142423a416176b8d0ecbc39c71adce775f9f228e9` | PARTIAL |
| ERR_043 | train | VN_NEG_31 | 567.57 | 34020 | FIRE | `bce262a5b91261a24203a9d72f77972ea4b42c5bc1f4e0e7f5ffbe3af07a991a` | PARTIAL |
| ERR_044 | train | VN_NEG_07 | 42.00 | 1050 | SMOKE | `8485862927f180b37df2fc08a38b3b7b3874eb8b8f14fe074e435ba69593503a` | PARTIAL |
| ERR_045 | train | VN_NEG_31 | 582.58 | 34920 | FIRE | `9e80fd616cc9a85224de95d3b107f5fa02e315e39e5316ef8c300423c9d305c1` | PARTIAL |
| ERR_046 | train | VN_NEG_08 | 93.60 - 98.60 | 2340 | SMOKE | `e3ef69523d08aa3402f64258fdbc229c1ba18a5a0bf291d383845b01d6cf5b9f` | PARTIAL |
| ERR_047 | train | VN_NEG_31 | 587.59 | 35220 | FIRE | `6fa9f92d6b92859225d66ea6dc134526d2cf9184a1517c4d7b1587d393686d42` | PARTIAL |
| ERR_048 | train | VN_NEG_08 | 112.60 | 2815 | SMOKE | `3c94f9c031fb7269885e4cab5be159fbd6d9dd975b91176eaf8a5e0928ffd4d7` | MISMATCH |
| ERR_049 | train | VN_NEG_31 | 592.59 | 35520 | FIRE | `89b9f294d16b8ed95e70d84fd63b78b1ceba92a4362a902a4b2095fa38adbf1b` | MISMATCH |
| ERR_050 | train | VN_NEG_08 | 177.00 | 4425 | SMOKE | `096e2a2f6bf34488bf8ec0ce2a60c7415562b59b8d03dfbf26af505025f3ffca` | PARTIAL |
| ERR_051 | train | VN_NEG_31 | 599.60 | 35940 | FIRE | `6e284830d5210b55cedffd902816c348df384e58e8af60c7e59d1f9c390857fe` | MISMATCH |
| ERR_052 | train | VN_NEG_09 | 45.20 | 1130 | SMOKE | `e2bff5ac228c18adcf585cb2f73a2ec40384a71cf444917a77872f4e4bf339c2` | PARTIAL |
| ERR_053 | train | VN_NEG_31 | 608.01 | 36444 | FIRE | `59dcd9620e16406140c843519e74c8aa7b507404a7e8d8904f58f21b157f9c67` | PARTIAL |
| ERR_054 | train | VN_NEG_11 | 48.20 | 1205 | SMOKE | `61eaa61947a3a62d48ec06fe8c6972308a157b3df266c438e7c907a4a109d10c` | MISMATCH |
| ERR_055 | train | VN_NEG_31 | 616.22 | 36936 | FIRE | `84cac9fd25d3c4e14397162c2a3424271204ff9c6f8286a16392ac7407926484` | MISMATCH |
| ERR_056 | train | VN_NEG_11 | 107.00 | 2675 | SMOKE | `e31b554f4257193630ac1490ee19e1279daf4ce29eb42c21b744d46becb6a11f` | MISMATCH |
| ERR_057 | train | VN_NEG_31 | 629.03 | 37704 | FIRE | `8f86ab061d6a68015077a36062bbc49dac8fd83c45becdd938d6c91c295126f8` | MISMATCH |
| ERR_058 | train | VN_NEG_11 | 272.40 - 277.40 | 6810 | SMOKE | `e71fa12a6ba0c702a0696cca5ad543b82e497a3ae0528738689bab82d1d800fa` | PARTIAL |
| ERR_059 | train | VN_NEG_31 | 636.04 | 38124 | FIRE | `0cd158ecc2c50d5abfe6a31e0341742e53c873e2043b65dae6a3889655cb438b` | PARTIAL |
| ERR_060 | train | VN_NEG_12 | 20.20 | 505 | SMOKE | `b8ea3203c5fae3cb66152d187fc5002a8d87771e6381661cad86997f0ce86a0b` | PARTIAL |

## E. 14 ca sai khác decoder

Cả 14 ca có cùng index manifest và OpenCV seek. Thứ hạng zero-based của frame có đúng PTS tick trong timeline ffprobe v2 khớp packet rank đã ghi và thấp hơn index manifest một đơn vị. Trong 60 ca có 38 ca chênh một đơn vị, 14 ca trong số đó vượt ngưỡng MAE 5. MAE là số liệu trong receipt lịch sử. JPEG gốc và `error_pts_raw.json` vắng mặt trong các cây đã kiểm tra.

[PTS mapping CSV](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/e1a48f2a4e7cb922f0e37fb5abbabcc825489d2d/runs/week6_human_review_audit_20261206_ebf22804/pts_frame_mapping_audit.csv) / [Receipt và timeline v2](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/tree/fe6e22998adb1269ec4b0be081fa1815ea94714a/runs/benchmarks/week4_decode_audit_v2/run_20261113/records/)

| ID | Video | PTS (s) | Tick | Manifest / OpenCV | Packet rank / ffprobe | MAE OpenCV / FFmpeg |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| ERR_054 | VN_NEG_11 | 48.2 | 4338000 | 1205 | 1204 | 0.3671 / 5.3657 |
| ERR_037 | VN_NEG_31 | 421.0206 | 25261236 | 25236 | 25235 | 0.8966 / 9.5598 |
| ERR_027 | VN_NEG_30 | 32.032 | 960960 | 960 | 959 | 0.6984 / 16.3013 |
| ERR_051 | VN_NEG_31 | 599.599 | 35975940 | 35940 | 35939 | 1.0273 / 12.6403 |
| ERR_049 | VN_NEG_31 | 592.592 | 35555520 | 35520 | 35519 | 0.913 / 6.6709 |
| ERR_039 | VN_NEG_31 | 435.435 | 26126100 | 26100 | 26099 | 0.8179 / 6.4401 |
| ERR_041 | VN_NEG_31 | 561.9614 | 33717684 | 33684 | 33683 | 0.8322 / 7.0754 |
| ERR_033 | VN_NEG_31 | 350.7504 | 21045024 | 21024 | 21023 | 0.9249 / 10.2106 |
| ERR_031 | VN_NEG_31 | 345.345 | 20720700 | 20700 | 20699 | 0.929 / 7.2791 |
| ERR_057 | VN_NEG_31 | 629.0284 | 37741704 | 37704 | 37703 | 0.8682 / 7.4919 |
| ERR_029 | VN_NEG_31 | 323.5232 | 19411392 | 19392 | 19391 | 0.8968 / 5.4867 |
| ERR_048 | VN_NEG_08 | 112.6 | 1441280 | 2815 | 2814 | 0.5225 / 6.0049 |
| ERR_055 | VN_NEG_31 | 616.2156 | 36972936 | 36936 | 36935 | 0.9078 / 14.3083 |
| ERR_056 | VN_NEG_11 | 107.0 | 9630000 | 2675 | 2674 | 0.5127 / 10.8861 |

Receipt v2 của bốn nguồn ghi `NORMAL_EOF`, FFmpeg `progress=end`, counts/timeline/decode exit `0/0/0`, 0 gián đoạn frame và 0 DTS lùi. SHA record và timeline khớp khi kiểm trên biểu diễn CRLF. Cần JPEG gốc để xác định ảnh thực sự được dùng ở mỗi ca.

| Video | FPS v2 | Stream (s) | Frame decode / OpenCV báo cáo | Time base |
| --- | ---: | ---: | ---: | --- |
| VN_NEG_08 | 25/1 | 205.800000 | 5145 / 5148 | 1/12800 |
| VN_NEG_11 | 25/1 | 287.640000 | 7191 / 7193 | 1/90000 |
| VN_NEG_30 | 30000/1001 | 84.684600 | 2538 / 2541 | 1/30000 |
| VN_NEG_31 | 60000/1001 | 837.436600 | 50196 / 50201 | 1/60000 |

### ERR_006 và VN_NEG_03

Frame manifest, packet rank và OpenCV đều là 414 tại 13.8 s, PTS tick 211968, time base 1/15360. Cửa sổ review 8.8-18.8 s. JPEG pin `ERR_006_VN_NEG_03_f000414.jpg`. Receipt v1 ghi `NORMAL_EOF`, FFmpeg exit 0 và `progress_end=true`, 1053 frame decode, 1053 packet có PTS và 0 DTS lùi. Chưa tìm thấy receipt full-timeline v2 riêng. Gate cùng SHA ghi `PASS_OPENCV_PROBE_UNVERIFIED_EOF`, `PENDING_HUMAN_REVIEW` và `admissible_far=false`. [Receipt VN_NEG_03 v1](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/6ec06e407ed8a6043d003dbbdca6958080b5fce6/runs/benchmarks/week4_dataset_recovery/run_20261113_v2/audit_records/VN_NEG_03.json)

## F. Provenance và checksum

- Run `run_20261111_233035_neg_full`. Blob checkpoint YOLOv8n seed 42 dài 6.247.332 byte, SHA-256 `f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6`, khớp run manifest và cả 60 dòng worksheet. Quy tắc rebuild gộp episode theo gap 5.0 s và xen kẽ FIRE/SMOKE. Đối chiếu trong bộ nhớ cho 421 alert B2, 353 episode và 60 ID khớp source, timestamp, PTS và frame. [Run manifest](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/eb007995e2969b30cf6934acae107435f0e0fdf6/runs/benchmarks/week4_full_inference/run_20261111_233035_neg_full/run_manifest.json)
- Config run lưu sample FPS 5.0, confidence 0.25, eval confidence 0.35, window 8, confirm 3, cooldown 5.0 s, feature threshold 0.02 và event gap 2.0 s. [Inference config](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/eb007995e2969b30cf6934acae107435f0e0fdf6/runs/benchmarks/week4_full_inference/run_20261111_233035_neg_full/inference_config.json)
- Đã hash lại 12/12 blob của gói audit. Receipt 69/69 là kết quả lịch sử của gói M0. Các cây kiểm tra thiếu `error_cases_catalog_m0.csv`, `candidate_mapping.csv`, `human_review_manifest.csv`, `provenance_summary.json`, checksum manifest của gói M0 và 60 JPEG. [Checksum gói audit](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/e1a48f2a4e7cb922f0e37fb5abbabcc825489d2d/runs/week6_human_review_audit_20261206_ebf22804/artifact_sha256.txt) / [Receipt 69/69](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/e1a48f2a4e7cb922f0e37fb5abbabcc825489d2d/runs/week6_human_review_audit_20261206_ebf22804/m0_package_verification.json)
- SHA của manifest ở lần inference khớp biểu diễn CRLF tại `6e490bd4`. FPS 59.94 và 59.94005994005994 của `VN_NEG_31` là hai cách ghi của 60000/1001. Các đường dẫn nguồn dùng mẫu `datasets/negative_videos/<Video ID>.mp4`. Cả 17 tên file nguồn vắng mặt trong các cây Git đã kiểm tra. [Manifest nguồn](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/eb007995e2969b30cf6934acae107435f0e0fdf6/data/negative_videos_manifest.json)

| Video | SHA-256 nguồn pin | Byte pin |
| --- | --- | ---: |
| VN_NEG_01 | `2a149fd6839b87956025e11d30743f8bb324f2b6dc8b43162d59bf5e207c874a` | 1045063415 |
| VN_NEG_03 | `25fda9ea2b1ca96ca51b74fa34b6b75e67ffb06daa0fc0cb4f7eeb1f840e6b94` | 18492935 |
| VN_NEG_04 | `eb242b46c30484c60342201d9d1e5c2514af552fc013cd2bba9f605098b423ec` | 952166060 |
| VN_NEG_06 | `624ec8250d9c227580fc06ffe99ce3b21562070fe9358c47789b9fbb5028a0c1` | 39409336 |
| VN_NEG_07 | `ce46bcb59a421bcde16c34f0601ec941da23d74327284ac9d009b94275145281` | 2872178 |
| VN_NEG_08 | `4969658c119976e53674cd89e64294cd32255b8921bdcd64b186e2bd4c385648` | 43825050 |
| VN_NEG_09 | `140ab2a2b12c5c3a5d2b0b3f8b319e88f2a0eafaea86dec110f7dae45c7c589c` | 19732548 |
| VN_NEG_11 | `beea573ebb7a6a856bd40d772530e9bbc5842457c4ed64695793087fed42531c` | 64644368 |
| VN_NEG_12 | `6a7dee5d035ee983aab5d811d80c5627f54785edd0e58ca006d7a327d6f6de0a` | 7199782 |
| VN_NEG_13 | `bffc8c288551137d8601b20b03af0e259262e6d53fa1072e08079074f716c25b` | 7052412 |
| VN_NEG_15 | `b0a62d91a1b6d717ef08944ae143d4426492d52b6ef7bdb868a1a0a031a2e416` | 125183715 |
| VN_NEG_18 | `8754096e851891f40e6cbc8c6233818f440be8d9c9dd07606d1506da092981ee` | 23461770 |
| VN_NEG_21 | `3255ecb137bcf31295a12829db28616b1b1968e0d0f2edd031c0b2e85a93a72f` | 222708458 |
| VN_NEG_25 | `b5c7f7deca007718b327045e189ad5de0c43a3256a8e33cbd864f52435a6b8fe` | 102611401 |
| VN_NEG_29 | `02594a376735377d85b62b4630ee50e4bab0332a76f02dfc25d1a6693c9cc4da` | 62497324 |
| VN_NEG_30 | `6bd343e24e0a948011b0058ac6f46b281e677268429d27f7ca8f159024da7bff` | 37979206 |
| VN_NEG_31 | `b4b766383b57e8eff74b1479005650345d21978bd511d293d6cd5b134fce42b4` | 617541250 |

## G. Việc chủ dự án cần thực hiện

1. Cấp quyền đọc gói M0 gốc và media khớp SHA đã pin để đối chiếu 17 MP4, 60 JPEG và ngữ cảnh ±5 giây quanh mốc PTS.
2. Đối chiếu JPEG gốc với video và hai cách mapping cho đúng 14 ID ở mục E, ưu tiên `ERR_027` và `ERR_055`. Ghi receipt riêng để reviewer truy xuất bằng chứng và giữ các mốc lịch sử.
3. Giao hai reviewer độc lập cho `ERR_001–ERR_060`, bắt đầu với `ERR_006`. Ghi riêng quyết định, attestation và adjudication cho bất đồng. Giữ 19 ca Test trong phạm vi audit.

## H. Ảnh hưởng tới Gate

Snapshot từ `ee5bcd3f275a07209e9f565219e55e4482a70cd0` lúc 2026-12-12 10:26:37 +07:00, SHA-256 Git blob `8d65ed34b24e315ca0bd7665b76c683b5afb3c6f9d9d69febd2571dcf2ecb2de`. P1 `BLOCKED`, Gate ghi 0/13 negative verified và 0/5 giờ exposure được chấp nhận. P2 `BLOCKED`, 0/5 positive agreed. `phase_3_eligible=false`. Gate cần review có chữ ký, receipt kỹ thuật và inference coverage cùng run, interval được ký, ánh xạ nguồn cho các event Positive, trust root, physical split và checkpoint lineage. [Gate snapshot](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/ee5bcd3f275a07209e9f565219e55e4482a70cd0/reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json)

## I. Kết luận và giới hạn

**`P3_AUDIT_PARTIAL`**. Đã đối chiếu inventory, split, source pin, checkpoint, config và lineage của cả 60 ứng viên. Kiểm lại byte media và human review vẫn chờ gói bằng chứng gốc.

Lệnh thành công `git ls-remote` (0), `git show`, `git ls-tree`, `git log`, `git merge-base`, `git rev-list`, `git status` và các lượt đọc Git blob bằng `python -B -` (0). Lượt kết nối sandbox ban đầu exit 1 do proxy. Hai lượt đọc blob bổ sung dừng ở path vắng mặt, Git exit 128 và Python exit 1. Phiên audit chỉ đọc commit và tính trong bộ nhớ. Phiên đồng bộ sau audit ghi riêng tài liệu này theo yêu cầu của chủ dự án.
