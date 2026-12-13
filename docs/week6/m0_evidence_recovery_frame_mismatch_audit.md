# FireWatch — Khôi phục bằng chứng M0 và đối chiếu frame

**`EVIDENCE_RECOVERY_BLOCKED`**. Kiểm toán chỉ đọc chưa tìm được bản khớp SHA của 17 MP4 pin và 60 JPEG gốc. Lịch sử Git có video mang tên `VN_NEG_03.mp4.mp4` với SHA và kích thước khác nguồn pin của `ERR_006`. Timeline v2 làm rõ sai khác chỉ số của 14 ca Train. Việc xác định JPEG gốc vẫn cần media và receipt tạo ảnh. Cả 60 ca chờ reviewer độc lập. Gate `BLOCKED`, `phase_3_eligible=false`.

## A. Phạm vi commit

- GitHub HEAD của `week6/technical-closure-20261208` lúc kiểm toán là `77a957b3909949d96f12b0cd278702ecb8ac959f`, ngày 2026-12-13 23:40:00 +07:00. Commit cha `eb007995e2969b30cf6934acae107435f0e0fdf6`. Diff chỉ thêm [báo cáo P3](m0_priority_3_full_error_catalog_audit.md).
- GitHub `main` là `469992308dae646d37ae2036fb9741ec5338d02e`. Merge base `3f9ee7d8858c18059e56915224c8f3715382bdb3`. Week 6 đi trước 68 và đi sau 20 commit.
- Báo cáo GT ở `405f2dde74b63c1dad984e333e760e6f2f4437fb`. Báo cáo M0 rebuild, checklist và nghiệm thu ở `e44d85e46a36de2374e3b872f5c54e8142ded856`. Gói PTS ở `e1a48f2a4e7cb922f0e37fb5abbabcc825489d2d`, worksheet V5 ở `ad1a92f926b9cc3c7a003ab6f33d1b71d73b9a99`, nghiệm thu catalog V6 ở `b20872ef840af780098cb5658d22fabf24fc4fc2`.
- Kiểm toán xác nhận tám nhánh GitHub bằng `git ls-remote`. Tìm tên file trong lịch sử các ref có sẵn và hash 15.020 blob được chọn theo phần mở rộng media hoặc kích thước nguồn pin. Không tìm được blob khớp SHA hoặc Git LFS pointer khớp OID trong tập quét. Phạm vi là các Git objects có thể đọc trong phiên kiểm toán.

## B. 17 video cần khôi phục

Đường dẫn pin của mọi dòng là `datasets/negative_videos/<tên file>`. Bảng ghi byte và SHA kỳ vọng theo manifest. Git chưa có bản khớp SHA trong phạm vi kiểm toán. Báo cáo V1 ghi tham chiếu YouTube cho `VN_NEG_01` ở trạng thái `PENDING_SOURCE_REVIEW`. 16 nguồn còn lại ghi `UNKNOWN_SOURCE`. [Manifest nguồn](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/77a957b3909949d96f12b0cd278702ecb8ac959f/data/negative_videos_manifest.json) · [Provenance V1](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/ee5bcd3f275a07209e9f565219e55e4482a70cd0/reports/audits/week6/gt_recovery_v1_20261212T025600Z/VIDEO_SOURCE_PROVENANCE_SUMMARY.csv)

| Tên file kỳ vọng | Split | Byte pin | SHA-256 pin | Git / Khôi phục |
| --- | --- | ---: | --- | --- |
| `VN_NEG_01.mp4` | Train | 1045063415 | `2a149fd6839b87956025e11d30743f8bb324f2b6dc8b43162d59bf5e207c874a` | Missing / Pending |
| `VN_NEG_03.mp4` | Val | 18492935 | `25fda9ea2b1ca96ca51b74fa34b6b75e67ffb06daa0fc0cb4f7eeb1f840e6b94` | Missing / file lịch sử khác SHA |
| `VN_NEG_04.mp4` | Test | 952166060 | `eb242b46c30484c60342201d9d1e5c2514af552fc013cd2bba9f605098b423ec` | Missing / Pending |
| `VN_NEG_06.mp4` | Train | 39409336 | `624ec8250d9c227580fc06ffe99ce3b21562070fe9358c47789b9fbb5028a0c1` | Missing / Pending |
| `VN_NEG_07.mp4` | Train | 2872178 | `ce46bcb59a421bcde16c34f0601ec941da23d74327284ac9d009b94275145281` | Missing / Pending |
| `VN_NEG_08.mp4` | Train | 43825050 | `4969658c119976e53674cd89e64294cd32255b8921bdcd64b186e2bd4c385648` | Missing / Pending |
| `VN_NEG_09.mp4` | Train | 19732548 | `140ab2a2b12c5c3a5d2b0b3f8b319e88f2a0eafaea86dec110f7dae45c7c589c` | Missing / Pending |
| `VN_NEG_11.mp4` | Train | 64644368 | `beea573ebb7a6a856bd40d772530e9bbc5842457c4ed64695793087fed42531c` | Missing / Pending |
| `VN_NEG_12.mp4` | Train | 7199782 | `6a7dee5d035ee983aab5d811d80c5627f54785edd0e58ca006d7a327d6f6de0a` | Missing / Pending |
| `VN_NEG_13.mp4` | Train | 7052412 | `bffc8c288551137d8601b20b03af0e259262e6d53fa1072e08079074f716c25b` | Missing / Pending |
| `VN_NEG_15.mp4` | Train | 125183715 | `b0a62d91a1b6d717ef08944ae143d4426492d52b6ef7bdb868a1a0a031a2e416` | Missing / Pending |
| `VN_NEG_18.mp4` | Train | 23461770 | `8754096e851891f40e6cbc8c6233818f440be8d9c9dd07606d1506da092981ee` | Missing / Pending |
| `VN_NEG_21.mp4` | Train | 222708458 | `3255ecb137bcf31295a12829db28616b1b1968e0d0f2edd031c0b2e85a93a72f` | Missing / Pending |
| `VN_NEG_25.mp4` | Train | 102611401 | `b5c7f7deca007718b327045e189ad5de0c43a3256a8e33cbd864f52435a6b8fe` | Missing / Pending |
| `VN_NEG_29.mp4` | Train | 62497324 | `02594a376735377d85b62b4630ee50e4bab0332a76f02dfc25d1a6693c9cc4da` | Missing / Pending |
| `VN_NEG_30.mp4` | Train | 37979206 | `6bd343e24e0a948011b0058ac6f46b281e677268429d27f7ca8f159024da7bff` | Missing / Pending |
| `VN_NEG_31.mp4` | Train | 617541250 | `b4b766383b57e8eff74b1479005650345d21978bd511d293d6cd5b134fce42b4` | Missing / Pending |

**Ngoại lệ `VN_NEG_03`.** Tại `Validation_Negative_12_Videos/01_Candidates_12/VN_NEG_03.mp4.mp4`, các commit lịch sử local `49e62b2e95f5e3740f44ca107b655aa66d8413f2` và `81ba629b061edc80d3743960b33fd9386a4ff9f8` chứa cùng blob Git `ed3e2372910d97e407485014e4a79ba6789fb2ab`, **29750604 byte**, SHA-256 `e1238cefd2820fe8cf423bd4dd8fc7d16cb1c5a4520eed636536c86bd62cbe1a`. Kết quả là `Hash mismatch` đối với pin **18492935 byte** của `ERR_006`. Quan hệ giữa hai phiên bản video chưa được xác minh.

## C. 60 JPEG cần khôi phục

Tất cả 60 dòng là `MISSING_FROM_COMMIT`, kích thước JPEG là `NOT_VERIFIABLE`. Thư mục kỳ vọng là `runs/week6_m0_error_catalog_20261206_ebf22804/evidence_frames/`. Tên file chứa ID, video và frame index. Hai worksheet V5 khớp đường dẫn và SHA ảnh trong worksheet audit. Đã kiểm lại 12/12 checksum gói audit. Con số 69/69 là kết quả lịch sử của gói M0. Cần bản gốc `artifact_sha256.txt` có SHA-256 `f12fb672ea8efa0173b09c074fc4ff5ef339c475d22cd0f0b604ac5400e57121` để kiểm byte từng JPEG. [Worksheet gốc](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/e1a48f2a4e7cb922f0e37fb5abbabcc825489d2d/runs/week6_human_review_audit_20261206_ebf22804/reviewer_1_blind_worksheet.csv) · [Receipt M0](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/e1a48f2a4e7cb922f0e37fb5abbabcc825489d2d/runs/week6_human_review_audit_20261206_ebf22804/m0_package_verification.json)

| JPEG kỳ vọng | Split | PTS giây / tick | SHA-256 kỳ vọng |
| --- | --- | --- | --- |
| `ERR_001_VN_NEG_04_f042654.jpg` | Test | 1421.8 / 21838848 | `b473b6de406feb300b7974cf96fd2040dada2da84f5eaa52f394f24c032209f1` |
| `ERR_002_VN_NEG_01_f208080.jpg` | Train | 3468.0 / 53268480 | `7064dc68ef3cb3babafa2c481f41d3c522d4f555eb62c41014dfc228bf6859d1` |
| `ERR_003_VN_NEG_04_f045798.jpg` | Test | 1526.6 / 23448576 | `1f40b0db4c5da521a5271b62ed1b3948204c06fa84c7a78b0b9046f774724893` |
| `ERR_004_VN_NEG_01_f225792.jpg` | Train | 3763.2 / 57802752 | `a909018bbf3e7477e2a568d60def93ec663279da1a32b4c8a2a3a7baa2a106b6` |
| `ERR_005_VN_NEG_04_f128676.jpg` | Test | 4289.2 / 65882112 | `eb2497cfaca73c1e071720e2c9343e83e87512ca57acd91ce784d2eaf30c3b03` |
| `ERR_006_VN_NEG_03_f000414.jpg` | Val | 13.8 / 211968 | `2795ca33fd8827b3ad6cbcffc44c0001d7e1a082775bb3490adf12cd90f613ed` |
| `ERR_007_VN_NEG_04_f128898.jpg` | Test | 4296.6 / 65995776 | `c4df15e3e22e8324b14a2603db98d50399776cac88f36c648a33cf5cbd5955df` |
| `ERR_008_VN_NEG_04_f031500.jpg` | Test | 1050.0 / 16128000 | `56622f6e76bec8a8c26b6bfad6401ce37c0d840cd3468f5c0bbb483c2824b2a5` |
| `ERR_009_VN_NEG_13_f001995.jpg` | Train | 79.8 / 1021440 | `c78e7e311ace4a85eb689ff257fc520e82f4175360febaf2f7f7d1385a356f8f` |
| `ERR_010_VN_NEG_04_f113898.jpg` | Test | 3796.6 / 58315776 | `ee2eceb4e869cc20bc65baf605b8b217bbc5b3c30e0e4980242896e45ea18519` |
| `ERR_011_VN_NEG_15_f000525.jpg` | Train | 21.0 / 268800 | `9d933886ffd3825e899d9e28d44b18d5199a116c3f0dbcabec798696a124a3c6` |
| `ERR_012_VN_NEG_04_f114054.jpg` | Test | 3801.8 / 58395648 | `06ee8ab5d739de9665cf22a38c7743d108e5ab83243fe4385ac601faf16f2451` |
| `ERR_013_VN_NEG_15_f000805.jpg` | Train | 32.2 / 412160 | `633c481501579bace287b53585b3e35e16d3f052d9a1a404ca9ffcd0afebf307` |
| `ERR_014_VN_NEG_04_f114264.jpg` | Test | 3808.8 / 58503168 | `5a71a2e5ac32a029ba19aacf98b33b9d79129772f8daa95c382772d0f1049e86` |
| `ERR_015_VN_NEG_18_f002045.jpg` | Train | 81.8 / 1047040 | `f68d07f7aa15afc9388b9a0e4f033d616c8134e5e91fd4868ddcac6246bdf9ba` |
| `ERR_016_VN_NEG_04_f114420.jpg` | Test | 3814.0 / 58583040 | `491c4c8fa619d6e8dd30dc1a079725223d9593c6de7538cd2783f5233968b4e2` |
| `ERR_017_VN_NEG_21_f002196.jpg` | Train | 73.2 / 1124352 | `2ab92d7ecb04f48214744a596e149889ab3892ef9f932229609833ce1085d5c9` |
| `ERR_018_VN_NEG_04_f114768.jpg` | Test | 3825.6 / 58761216 | `335b42b3d87dd18bf126f6f80d49042583b7fdb378ba071cb17840c2d533ec32` |
| `ERR_019_VN_NEG_21_f015702.jpg` | Train | 523.4 / 8039424 | `d3d9d66ddf518bc7391850171ef34bedfe2724f8c137fa3071d6f642137feb62` |
| `ERR_020_VN_NEG_04_f114942.jpg` | Test | 3831.4 / 58850304 | `71381052f594ba12f3aa0c9981159e00d6254406eb303944ab9c9e13b413b94c` |
| `ERR_021_VN_NEG_25_f003162.jpg` | Train | 105.4 / 1618944 | `19ccbbd4f49eede5abf3d38b62414588784f330ba99b6028c4512860de32c292` |
| `ERR_022_VN_NEG_04_f115098.jpg` | Test | 3836.6 / 58930176 | `dfcff6a9dfc324b5070eebcf416844f91ac8ac3f29a25565ea0ef222c6e8f0d9` |
| `ERR_023_VN_NEG_25_f005874.jpg` | Train | 195.8 / 3007488 | `142b0b5afa6e4901a6ab113b91c0fecae3a88ec095203b9609dd870c6ec75590` |
| `ERR_024_VN_NEG_04_f116118.jpg` | Test | 3870.6 / 59452416 | `38657ea61368da7316e42b3f862a00c05e89762856ff4b13203847aa838f28d7` |
| `ERR_025_VN_NEG_29_f005040.jpg` | Train | 201.6 / 2580480 | `882d2ea1a43997cdbc5dc537fcaf6700166d01f3c46b3cb18381d19bedd73d3c` |
| `ERR_026_VN_NEG_04_f116376.jpg` | Test | 3879.2 / 59584512 | `e9019bbd5661c881993d5f93a2d1f4d266edc19de73118942d6fc511509f30e4` |
| `ERR_027_VN_NEG_30_f000960.jpg` | Train | 32.032 / 960960 | `54f1087b7ca24d12dd99ad38553d48a59a6780f76bc0bf0b58278d1a2b019f36` |
| `ERR_028_VN_NEG_04_f116940.jpg` | Test | 3898.0 / 59873280 | `415cc65f7b381f17ee824adfa0fe2d1b8bed106bfc4d3a015309424ad5755d01` |
| `ERR_029_VN_NEG_31_f019392.jpg` | Train | 323.5232 / 19411392 | `3d2c6bbe93531040b9f8c1308d1cee3916f663f90af3bb3c168f221058c4f517` |
| `ERR_030_VN_NEG_04_f117204.jpg` | Test | 3906.8 / 60008448 | `7fc6b842975c44e2e3c2bbe5b2df0f49ce32ba6e6f2b7690793df9e35327f915` |
| `ERR_031_VN_NEG_31_f020700.jpg` | Train | 345.345 / 20720700 | `fcb241e3bbfb3254512d2e96e1f5388483cd8c080021a6af220b1e98c3e74610` |
| `ERR_032_VN_NEG_04_f127542.jpg` | Test | 4251.4 / 65301504 | `e396f901ebfe31498f6e40bf18cd5731650e4762d27c436aa422e9b2595a8bc1` |
| `ERR_033_VN_NEG_31_f021024.jpg` | Train | 350.7504 / 21045024 | `309beb2063761f2e1115aa7f64d70222aca7a394064a345a780281b3296db187` |
| `ERR_034_VN_NEG_04_f128802.jpg` | Test | 4293.4 / 65946624 | `d8a306d74e8a22aabf66e92ba0be0a3e9ee65d4d51d7930f753de7680163846d` |
| `ERR_035_VN_NEG_31_f021804.jpg` | Train | 363.7634 / 21825804 | `38da54888eccf71f596da0f7033143ee13a146bba4210189ce9758f73b560c14` |
| `ERR_036_VN_NEG_04_f130506.jpg` | Test | 4350.2 / 66819072 | `fde5eecf8b46d5abb579bd90d47518a9b1d1fcf5a23b47e5c3d37bbe42e54487` |
| `ERR_037_VN_NEG_31_f025236.jpg` | Train | 421.0206 / 25261236 | `147842baccfaee58777f255bf80a85a65e74d4f5df782e86fa3d02a6c5b9e13b` |
| `ERR_038_VN_NEG_06_f000156.jpg` | Train | 5.2 / 79872 | `211398ba67af6373839867b077c901b64aee54e5cda10441f087789d6fb865db` |
| `ERR_039_VN_NEG_31_f026100.jpg` | Train | 435.435 / 26126100 | `c832cb377d6998cb68b31eebe41678c2d43ae9a7293eeb020ce16bd39da413a3` |
| `ERR_040_VN_NEG_06_f000312.jpg` | Train | 10.4 / 159744 | `4a706c5cf71b59f670d448c5a10a23d2b98579f00ffa240b8f94baa410135037` |
| `ERR_041_VN_NEG_31_f033684.jpg` | Train | 561.9614 / 33717684 | `700cd4280ed50ccb60a70ea349434fd5314c245a1ef043ff431ab873fd7a8fc5` |
| `ERR_042_VN_NEG_06_f002028.jpg` | Train | 67.6 / 1038336 | `2791c07d57e73d7ee93d95e142423a416176b8d0ecbc39c71adce775f9f228e9` |
| `ERR_043_VN_NEG_31_f034020.jpg` | Train | 567.567 / 34054020 | `bce262a5b91261a24203a9d72f77972ea4b42c5bc1f4e0e7f5ffbe3af07a991a` |
| `ERR_044_VN_NEG_07_f001050.jpg` | Train | 42.0 / 537600 | `8485862927f180b37df2fc08a38b3b7b3874eb8b8f14fe074e435ba69593503a` |
| `ERR_045_VN_NEG_31_f034920.jpg` | Train | 582.582 / 34954920 | `9e80fd616cc9a85224de95d3b107f5fa02e315e39e5316ef8c300423c9d305c1` |
| `ERR_046_VN_NEG_08_f002340.jpg` | Train | 93.6 / 1198080 | `e3ef69523d08aa3402f64258fdbc229c1ba18a5a0bf291d383845b01d6cf5b9f` |
| `ERR_047_VN_NEG_31_f035220.jpg` | Train | 587.587 / 35255220 | `6fa9f92d6b92859225d66ea6dc134526d2cf9184a1517c4d7b1587d393686d42` |
| `ERR_048_VN_NEG_08_f002815.jpg` | Train | 112.6 / 1441280 | `3c94f9c031fb7269885e4cab5be159fbd6d9dd975b91176eaf8a5e0928ffd4d7` |
| `ERR_049_VN_NEG_31_f035520.jpg` | Train | 592.592 / 35555520 | `89b9f294d16b8ed95e70d84fd63b78b1ceba92a4362a902a4b2095fa38adbf1b` |
| `ERR_050_VN_NEG_08_f004425.jpg` | Train | 177.0 / 2265600 | `096e2a2f6bf34488bf8ec0ce2a60c7415562b59b8d03dfbf26af505025f3ffca` |
| `ERR_051_VN_NEG_31_f035940.jpg` | Train | 599.599 / 35975940 | `6e284830d5210b55cedffd902816c348df384e58e8af60c7e59d1f9c390857fe` |
| `ERR_052_VN_NEG_09_f001130.jpg` | Train | 45.2 / 578560 | `e2bff5ac228c18adcf585cb2f73a2ec40384a71cf444917a77872f4e4bf339c2` |
| `ERR_053_VN_NEG_31_f036444.jpg` | Train | 608.0074 / 36480444 | `59dcd9620e16406140c843519e74c8aa7b507404a7e8d8904f58f21b157f9c67` |
| `ERR_054_VN_NEG_11_f001205.jpg` | Train | 48.2 / 4338000 | `61eaa61947a3a62d48ec06fe8c6972308a157b3df266c438e7c907a4a109d10c` |
| `ERR_055_VN_NEG_31_f036936.jpg` | Train | 616.2156 / 36972936 | `84cac9fd25d3c4e14397162c2a3424271204ff9c6f8286a16392ac7407926484` |
| `ERR_056_VN_NEG_11_f002675.jpg` | Train | 107.0 / 9630000 | `e31b554f4257193630ac1490ee19e1279daf4ce29eb42c21b744d46becb6a11f` |
| `ERR_057_VN_NEG_31_f037704.jpg` | Train | 629.0284 / 37741704 | `8f86ab061d6a68015077a36062bbc49dac8fd83c45becdd938d6c91c295126f8` |
| `ERR_058_VN_NEG_11_f006810.jpg` | Train | 272.4 / 24516000 | `e71fa12a6ba0c702a0696cca5ad543b82e497a3ae0528738689bab82d1d800fa` |
| `ERR_059_VN_NEG_31_f038124.jpg` | Train | 636.0354 / 38162124 | `0cd158ecc2c50d5abfe6a31e0341742e53c873e2043b65dae6a3889655cb438b` |
| `ERR_060_VN_NEG_12_f000505.jpg` | Train | 20.2 / 258560 | `b8ea3203c5fae3cb66152d187fc5002a8d87771e6381661cad86997f0ce86a0b` |

## D. 14 ca sai khác frame

Toàn bộ thuộc Train. So sánh PTS tick cho thấy thứ hạng hiển thị zero-based trong timeline v2 thấp hơn index manifest một đơn vị ở cả 14 ca. Rank `framecrc` cũ khớp thứ hạng hiển thị trong bảng audit. Rank packet ffprobe đếm theo thứ tự xuất hiện, cho kết quả khác ở từng ca. Do thiếu JPEG và video pin ở cấp Git, kết luận từng dòng là `INSUFFICIENT_EVIDENCE` về việc ảnh gốc tương ứng frame nào. [PTS mapping](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/e1a48f2a4e7cb922f0e37fb5abbabcc825489d2d/runs/week6_human_review_audit_20261206_ebf22804/pts_frame_mapping_audit.csv) · [Receipt và timeline v2](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/tree/fe6e22998adb1269ec4b0be081fa1815ea94714a/runs/benchmarks/week4_decode_audit_v2/run_20261113/records/)

| ID | Nguồn | PTS giây / tick | Manifest / OpenCV | Rank cũ / frame v2 | Rank packet v2 | MAE FFmpeg lịch sử | Kết luận |
| --- | --- | --- | ---: | ---: | ---: | ---: | --- |
| ERR_054 | VN_NEG_11 | 48.2 / 4338000 | 1205 | 1204 | 1205 | 5.3657 | INSUFFICIENT_EVIDENCE |
| ERR_037 | VN_NEG_31 | 421.0206 / 25261236 | 25236 | 25235 | 25233 | 9.5598 | INSUFFICIENT_EVIDENCE |
| ERR_027 | VN_NEG_30 | 32.032 / 960960 | 960 | 959 | 960 | 16.3013 | INSUFFICIENT_EVIDENCE |
| ERR_051 | VN_NEG_31 | 599.599 / 35975940 | 35940 | 35939 | 35940 | 12.6403 | INSUFFICIENT_EVIDENCE |
| ERR_049 | VN_NEG_31 | 592.592 / 35555520 | 35520 | 35519 | 35517 | 6.6709 | INSUFFICIENT_EVIDENCE |
| ERR_039 | VN_NEG_31 | 435.435 / 26126100 | 26100 | 26099 | 26100 | 6.4401 | INSUFFICIENT_EVIDENCE |
| ERR_041 | VN_NEG_31 | 561.9614 / 33717684 | 33684 | 33683 | 33684 | 7.0754 | INSUFFICIENT_EVIDENCE |
| ERR_033 | VN_NEG_31 | 350.7504 / 21045024 | 21024 | 21023 | 21024 | 10.2106 | INSUFFICIENT_EVIDENCE |
| ERR_031 | VN_NEG_31 | 345.345 / 20720700 | 20700 | 20699 | 20697 | 7.2791 | INSUFFICIENT_EVIDENCE |
| ERR_057 | VN_NEG_31 | 629.0284 / 37741704 | 37704 | 37703 | 37704 | 7.4919 | INSUFFICIENT_EVIDENCE |
| ERR_029 | VN_NEG_31 | 323.5232 / 19411392 | 19392 | 19391 | 19389 | 5.4867 | INSUFFICIENT_EVIDENCE |
| ERR_048 | VN_NEG_08 | 112.6 / 1441280 | 2815 | 2814 | 2815 | 6.0049 | INSUFFICIENT_EVIDENCE |
| ERR_055 | VN_NEG_31 | 616.2156 / 36972936 | 36936 | 36935 | 36936 | 14.3083 | INSUFFICIENT_EVIDENCE |
| ERR_056 | VN_NEG_11 | 107.0 / 9630000 | 2675 | 2674 | 2675 | 10.8861 | INSUFFICIENT_EVIDENCE |

| Nguồn | FPS receipt | Time base | PTS đầu | Thời lượng stream (s) |
| --- | ---: | --- | ---: | ---: |
| VN_NEG_08 | 25/1 | 1/12800 | 512 | 205.800000 |
| VN_NEG_11 | 25/1 | 1/90000 | 3600 | 287.640000 |
| VN_NEG_30 | 30000/1001 | 1/30000 | 1001 | 84.684600 |
| VN_NEG_31 | 60000/1001 | 1/60000 | 1001 | 837.436600 |

Receipt bốn nguồn xác nhận `NORMAL_EOF`, backend OpenCV `FFMPEG`, FFmpeg `progress=end`, exit `0/0/0` cho counts/timeline/decode, 0 gián đoạn frame và 0 DTS lùi. Hash record và timeline khớp khi kiểm biểu diễn CRLF. PTS đầu ở cả bốn nguồn bằng một bước frame. Điều này phù hợp với chênh lệch giữa cách tính `round(pts_seconds × fps)` của manifest và đếm frame từ đầu timeline hiển thị. Receipt lịch sử ghi lệnh seek `ffmpeg.exe -ss <pts_seconds> -i <mp4> -frames:v 1` và cảnh báo H.264 khi seek. Chưa tìm thấy `error_pts_raw.json`, JPEG gốc hoặc receipt tạo JPEG theo từng ca để chốt mapping. [Log audit](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/e1a48f2a4e7cb922f0e37fb5abbabcc825489d2d/runs/week6_human_review_audit_20261206_ebf22804/run.log) · [Báo cáo phương pháp seek](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/e1a48f2a4e7cb922f0e37fb5abbabcc825489d2d/runs/week6_human_review_audit_20261206_ebf22804/WEEK6_HUMAN_REVIEW_AND_GATE_BLOCKER_AUDIT.md)

## E. Giao việc cho người review

1. Cung cấp 17 MP4 và 60 JPEG theo SHA pin, cùng `artifact_sha256.txt`, `human_review_manifest.csv`, `provenance_summary.json` và `error_pts_raw.json`. Bắt đầu bằng `ERR_006` trên đúng bản `VN_NEG_03.mp4` 18492935 byte, rồi bốn MP4 và 14 JPEG đang `HOLD`.
2. Với từng ID ở mục D, đối chiếu JPEG gốc với video đúng SHA và xác nhận frame hiển thị, PTS tick, backend tạo ảnh, cùng kết quả hai cách seek. Ưu tiên `ERR_027` và `ERR_055` có MAE lớn nhất. Giữ các mốc và ảnh lịch sử trong hồ sơ.
3. Reviewer A và B đánh giá độc lập đủ 60 ca từ video đúng SHA và cửa sổ ngữ cảnh đã pin. Hai worksheet V5 có 46 dòng `INSPECT_SOURCE_PTS` và 14 dòng `HOLD`. Dùng nhóm Test cho `TEST_AUDIT_ONLY_NO_TUNING`. [Worksheet A](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/ad1a92f926b9cc3c7a003ab6f33d1b71d73b9a99/reports/audits/week6/week6_closure_v5_20261211T082124Z/FAILURE_CATALOG_REVIEWER_A_V5.csv) · [Worksheet B](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/ad1a92f926b9cc3c7a003ab6f33d1b71d73b9a99/reports/audits/week6/week6_closure_v5_20261211T082124Z/FAILURE_CATALOG_REVIEWER_B_V5.csv)
4. Dùng một dòng theo từng `ERR_001–ERR_060` trong biểu mẫu. Reviewer điền định danh, quyết định, bằng chứng đã xem, thời gian UTC và lý do. Reviewer thứ hai điền độc lập. Điều phối viên ghi kết quả phân xử sau hai lượt review. [Biểu mẫu adjudication](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/e1a48f2a4e7cb922f0e37fb5abbabcc825489d2d/runs/week6_human_review_audit_20261206_ebf22804/adjudication_master_template.csv)

## F. Validation Gate

| Hạng mục | Trạng thái | Bằng chứng |
| --- | --- | --- |
| P1 Negative Validation | BLOCKED | Cohort 12 gồm VN_NEG_03, 42–47, 49–53. Cả 12 là `PENDING_HUMAN_REVIEW` và `admissible_far=false`. Gate thêm VN_NEG_48 với `FAIL_TRUNCATED_STREAM`. Receipt v1 của VN_NEG_03 ghi `NORMAL_EOF`. Gate vẫn ghi `PASS_OPENCV_PROBE_UNVERIFIED_EOF` cho 12 nguồn trên. |
| P2 Positive Validation | BLOCKED | 0/5 agreed. POS_07 FIRE 80.28 s vượt stream MP4 73.88 s. POS_08 FIRE và SMOKE 25.80 s vượt stream MP4 10.706089 s. POS_17 SMOKE 0.40–20.10 s và POS_18 SMOKE 11.20–70.10 s còn thiếu ánh xạ AVI/MP4 cùng agreement độc lập. |
| P3 M0 và GT | PARTIAL | Split 1/40/19. Checkpoint `f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6` khớp run `run_20261111_233035_neg_full`. V6 ghi 0 human verified, 60 pending và 14 hold. |
| Exposure và Phase 3 | BLOCKED | 0/13 negative verified, 0/5 giờ exposure admissible, FAR chưa xác định, `phase_3_eligible=false`. Còn thiếu trust root, signed attestations và xác minh physical split/checkpoint lineage. |

[Gate snapshot](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/ee5bcd3f275a07209e9f565219e55e4482a70cd0/reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json) · [Worksheet Positive](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/77a957b3909949d96f12b0cd278702ecb8ac959f/reports/audits/week6/blocker_closure_evidence_20261203/positive_events_coordinator.csv) · [Audit V6](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/b20872ef840af780098cb5658d22fabf24fc4fc2/reports/audits/week6/week6_closure_v6_20261212T010847Z/FAILURE_CATALOG_V6_AUDIT.md)

## G. Kết luận và giới hạn

**`EVIDENCE_RECOVERY_BLOCKED`**. Cần gói M0 gốc khớp SHA để tiếp tục. Sai khác thứ tự hiển thị và thứ tự packet được đối chiếu riêng ở đủ 14 ca. Chưa xác định được nguồn gốc từng JPEG.

Các lệnh đọc Git, quét SHA và đối chiếu receipt hoàn tất exit 0. Phiên kiểm toán chỉ đọc Git và tính trong bộ nhớ. Phiên đồng bộ sau kiểm toán lưu riêng tài liệu này theo yêu cầu của chủ dự án. Media, annotation, GT và Gate được giữ nguyên.
