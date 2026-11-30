# Trạng thái sự cố MediaMTX — V5

| Trục | Trạng thái | Cơ sở |
|---|---|---|
| Phơi nhiễm | KEY_EXPOSURE_CONFIRMED | Tái sử dụng biên nhận V4 đã che: auto.key ở cfb69aac, đã xóa khỏi cây từ 2354f627. V5 chỉ đọc tên path và chứng thư công khai. |
| Thay khóa | ROTATION_PENDING | Chưa có biên nhận thay khóa/cert của quản trị viên. |
| Ngừng dùng khóa cũ | NOT_VERIFIED | Chưa có inventory môi trường thực hoặc bằng chứng client trust đã gỡ. |
| Lịch sử | HISTORY_REMEDIATION_PENDING | Commit cũ còn reachable từ lịch sử. Chưa có quyết định xử lý lịch sử. |
| Phát hành | RELEASE_SECURITY_BLOCKED | Chưa đủ bằng chứng đóng các mục trên. |

Tại cfb69aac có cả auto.key và auto.crt. Kiểm chữ ký chứng thư công khai xác nhận **tự ký**, SAN **0**, hiệu lực UTC từ 2026-11-13 16:38:33+00:00 đến 2036-11-10 16:38:33+00:00. Fingerprint SHA-256 của cert: `49033b7da0365d4c726520f1895a2b76cacb451e579f027f52395ed0cf97cad6`. Sự đồng xuất hiện trong commit xác định cert cần điều tra. Chưa đối chiếu cặp khóa và chứng thư, triển khai thực, CA hiện dùng hoặc client còn pin. Không đọc giá trị khóa riêng.

Cấu hình compose tracked dùng MediaMTX tag `:1`, map loopback 8554 (RTSP) và 8888 (HLS), chưa thấy mount hoặc trường trỏ auto.key/auto.crt trong cấu hình tracked hiện tại. Harness Week 7 đợi `.tools/mediamtx/mediamtx.local-benchmark.yml` và chạy RTSP loopback. Các lượt dò worktree/checkout gốc không tìm thấy cấu hình đó hoặc tiến trình MediaMTX tại thời điểm kiểm. Điều này không chứng minh khóa chưa từng triển khai. Đầu mối cần hỏi: người giữ host/container MediaMTX và proxy, người quản lý CA, người cấu hình publisher, camera, dashboard, trình duyệt và RTSP clients.

## Runbook cho quản trị viên

1. Kiểm kê deploy thực theo host/container, phiên bản MediaMTX, file cấu hình hiệu dụng, overrides MTX, secret mounts, listener RTSP/RTSPS, HLS/HTTPS, WebRTC/HTTPS, API và reverse proxy. Chỉ xuất tên trường, loại TLS, fingerprint cert, nơi lưu receipt và tên người xác nhận. Kiểm kê cert/CA/pin phía client, kể cả FFmpeg, trình duyệt và các relay. Đánh dấu từng dịch vụ là từng dùng, không dùng có bằng chứng hoặc chưa xác minh.
2. Duyệt lịch đổi và nhóm trên staging. Dùng secret manager hoặc thư mục service riêng ngoài mọi checkout, đặt ACL chỉ đọc cho tài khoản dịch vụ và quyền quản lý cho admin. Trên Linux dùng thư mục 0700/tệp khóa 0600 hoặc ACL tương đương. Windows xác minh ACL cho service account được chỉ định và admins, bỏ quyền đọc thừa, hạn chế backup/export key.
3. Tạo **khóa mới** theo chính sách PKI đã duyệt. Với CA, tạo CSR chứa SAN DNS/IP chính xác của endpoint thực, xin cert serverAuth và chain, lưu khóa tại nơi tạo. Nếu self-signed cho staging, cấp cert mới có SAN, hạn dùng ngắn theo policy và phân phối trust/fingerprint qua kênh xác thực. Không ghép lại cert hiện có với khóa bị lộ. Không tắt hostname/chain verification.
4. So public-key fingerprints của cert và khóa mới trong môi trường bảo mật. Áp cấu hình theo phiên bản đang chạy: RTSP TLS dùng `rtspServerKey` và `rtspServerCert`, kiểm riêng các cặp HLS/WebRTC/API hoặc TLS ở reverse proxy. Cập nhật client trust theo rollout. Chỉ reload/restart sau duyệt. Nếu thất bại, cô lập listener hoặc dùng cấu hình đã duyệt có khóa mới. Không rollback về khóa lộ.
5. Từ client staging được phép, kiểm handshake bằng CA/pin dự kiến. Với DNS, quản trị viên có thể dùng `openssl s_client -connect <HOST>:<TLS_PORT> -servername <EXPECTED_DNS> -CAfile <APPROVED_CA_CHAIN> -verify_hostname <EXPECTED_DNS> -verify_return_error`; với địa chỉ IP dùng kiểm SAN IP tương ứng. Đối chiếu fingerprint SHA-256, chain, notBefore/notAfter, SAN và phiên TLS. Sau đó thử publish/read hợp lệ. Lưu receipt UTC cho từng điểm cuối và từng loại client, che URI.
6. CA cấp thì yêu cầu revocation và kiểm CRL/OCSP theo chính sách. Self-signed thì gỡ trust/pin cũ khỏi toàn bộ client và xác nhận dịch vụ, secret mount, proxy và failover đều không còn tham chiếu. Lưu ma trận endpoint mới/cũ, fingerprint mới, kết quả client, bằng chứng thu hồi/gỡ trust và người duyệt. Chỉ chuyển ROTATION_VERIFIED/OLD_KEY_USAGE_DISABLED khi bằng chứng đủ.

Tra cứu [tham chiếu cấu hình MediaMTX](https://mediamtx.org/docs/references/configuration-file), rồi đối chiếu đúng phiên bản triển khai.

## Xử lý lịch sử — quyết định riêng

Ưu tiên thay/thu hồi và kiểm trust. Chủ repo quyết định có cần làm sạch lịch sử theo rủi ro còn lại hay không. Nếu duyệt, lập inventory các branch, tag, PR ref, release/artifact/cache và các fork/clone, khóa ghi trong cửa sổ bảo trì, giữ backup hạn chế và lập bảng đối chiếu SHA cũ/mới cho bằng chứng khoa học. Dùng clone quản trị riêng và quy trình GitHub để lọc path đã duyệt, kiểm lại refs và tránh tái đưa lịch sử cũ. Phối hợp chủ fork, yêu cầu cộng tác viên đồng bộ từ lịch sử sạch và liên hệ GitHub Support khi PR/cache còn lưu tham chiếu thuộc phạm vi hỗ trợ. Kiểm lại từ clone mới, ghi những phần không kiểm soát được. Không thể bảo đảm xóa bản sao của bên thứ ba. [Quy trình GitHub](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository)

V5 chỉ chuẩn bị quy trình và thu bằng chứng chỉ đọc. Không tạo khóa mới, thay cấu hình dịch vụ, truy cập endpoint ngoài hoặc rewrite lịch sử.

## V6 • Staging local đã xác minh

MediaMTX v1.21.4, FFmpeg/FFprobe 9.0.2. TLS 1.3 trên loopback qua SAN 127.0.0.1; hostname sai bị từ chối. Public fingerprint SHA-256: b50de70411263c73ddbc8e25d0a51859781fcaeb3ee1d2b989479d819885cc21. Cặp khóa/chứng thư mới tương thích; fingerprint khác cert lịch sử; Windows ACL chỉ user chạy hiện tại và SYSTEM. Tệp key nằm trong temp_pytest ignored, check-ignore exit 0, không tracked. Handshake kiểm TLS riêng, các luồng đo dùng RTSP TCP plaintext trên loopback. Tiến trình preflight đã dừng. Không đọc khóa cũ, không đổi trust production.

Staging đã được cấp khóa mới. ROTATION_PENDING và OLD_KEY_USAGE NOT_VERIFIED vẫn áp dụng ngoài staging. HISTORY_REMEDIATION_PENDING và RELEASE_SECURITY_BLOCKED giữ nguyên. [Receipt V6](V6_STAGING_EXECUTION_RECEIPT.json).
