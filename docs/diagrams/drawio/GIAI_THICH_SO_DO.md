# Giải thích State Machine Diagram và Activity Diagram của CryptoPilot

Tài liệu này giải thích hai file vẽ bằng draw.io theo ký hiệu UML của PlantUML:

- `CryptoPilot_SDD_State_Machines.drawio`: 12 state machine diagram, ứng với mục 4.1 đến 4.12 của SDD.
- `CryptoPilot_SDD_Activity.drawio`: 8 activity diagram của các luồng nghiệp vụ chính WF-01 đến WF-08, ứng với mục 5.1 đến 5.8 của SDD.

Mã UC, BR, NSF và MSG lấy theo SRS v1.0 (`cryptopilot-docs/docs/srs/CryptoPilot_Report3_SRS_v1.0.docx`). Mã TR-xx là mã công việc của phần paper trading (Spot/Futures demo) trong kế hoạch thiết kế, không có trong SRS. Mã D-xx là quyết định thiết kế đã được duyệt.

---

## Phần A. Cách đọc ký hiệu

### A.1 State machine diagram

| Ký hiệu | Ý nghĩa |
|---|---|
| Chấm đen đặc | Trạng thái khởi đầu (initial): đối tượng chưa tồn tại, mũi tên đi ra là sự kiện tạo ra nó |
| Chấm đen có viền tròn | Trạng thái kết thúc (final): vòng đời của đối tượng kết thúc |
| Hình chữ nhật bo tròn | Một trạng thái, tên trùng với giá trị lưu trong cột trạng thái của bảng |
| Hình chữ nhật có ngăn tên ở trên | Trạng thái composite (chứa các trạng thái con), hoặc trạng thái có hoạt động bên trong |
| Vòng tròn chữ `H` | History state: quay lại đúng trạng thái con đã ở trước khi rời composite |
| Hình thoi | Choice: rẽ nhánh theo điều kiện |
| Mũi tên quay về chính nó | Self-transition: có sự kiện xảy ra nhưng trạng thái không đổi |

Nhãn trên mũi tên viết theo cú pháp UML `sự kiện [điều kiện] / hành động`:

- **sự kiện**: điều gây ra chuyển trạng thái, ví dụ người dùng bấm nút, job chạy, giá chạm mức.
- **[điều kiện]** (guard): phải đúng thì chuyển trạng thái mới xảy ra.
- **/ hành động**: việc hệ thống làm khi chuyển, ví dụ thu hồi phiên đăng nhập, ghi audit.

### A.2 Activity diagram

| Ký hiệu | Ý nghĩa |
|---|---|
| Cột (lane) có tên ở trên | Một actor. Bước nằm trong cột nào thì actor đó thực hiện |
| Chấm đen đặc | Bắt đầu luồng |
| Chấm đen có viền tròn | Kết thúc luồng. Có thể kết thúc sớm ở một nhánh bị từ chối |
| Ô bo tròn | Một bước nghiệp vụ (action) |
| Hình lục giác | Câu hỏi rẽ nhánh. Các nhánh ra được ghi yes/no hoặc tên lựa chọn |
| Hình thoi nhỏ | Điểm gộp: các nhánh hội tụ lại để đi tiếp |

Theo yêu cầu của đề tài, activity diagram chỉ thể hiện **ai tham gia và làm bước gì**, không mô tả xử lý chi tiết bên trong ứng dụng. Lane "CryptoPilot" đại diện cho cả hệ thống.

Các actor (theo bảng actor của SRS):

| Actor | Vai trò |
|---|---|
| Trader | Người dùng đã đăng ký, phân tích thị trường, lập plan, theo dõi vị thế, dùng cộng đồng và AI |
| Admin | Quản trị viên: quản lý người dùng, cặp tiền, gói, nguồn tin, kiểm duyệt |
| Binance Market Data API | Nguồn dữ liệu thị trường công khai (Spot và USD-M Futures), không dùng API key |
| LLM Provider | Mô hình ngôn ngữ sinh câu trả lời AI và tóm tắt tin |
| Payment Gateway | VNPay, MoMo: xử lý thanh toán và gửi kết quả (IPN) |
| News Source | Các trang tin crypto cung cấp RSS |
| Email Service | Gửi email xác thực, biên lai, cảnh báo, nhắc hạn |
| Push Notification Service | Firebase Cloud Messaging, đẩy thông báo lên app mobile |
| Media Storage | Cloudinary, lưu ảnh và video người dùng tải lên |

---

## Phần B. State machine diagram (mục 4 của SDD)

Mỗi thực thể chính có vòng đời được vẽ một hình. Mỗi trạng thái chưa kết thúc đều có đường ra, và mỗi chuyển trạng thái đều ghi rõ use case hoặc chức năng tự động (NSF) gây ra nó.

### 4.1 USER (`account_status`)

**Các trạng thái:**

| Trạng thái | Ý nghĩa |
|---|---|
| ACTIVE | Tài khoản dùng được. Là trạng thái composite gồm 3 trạng thái con bên dưới |
| Email unverified | Mới đăng ký, chưa bấm link xác thực. Đăng nhập bị chặn (MSG11, BR-01) |
| Email verified | Đã xác thực email, đăng nhập bình thường |
| Log-in locked out | Bị khóa đăng nhập tạm thời do nhập sai mật khẩu nhiều lần |
| LOCKED | Admin tạm khóa tài khoản, không đăng nhập được (MSG10) |
| BANNED | Bị cấm vĩnh viễn, không có thao tác nào mở lại |

Ba trạng thái con không phải giá trị của cột `account_status`. Chúng lấy từ cột `email_verified_at` và cột `locked_until`, được vẽ ra để thấy rõ vòng đời trong lúc tài khoản còn ACTIVE.

**Luồng chuyển trạng thái:**

1. **Đăng ký (UC-01):** khách đăng ký thì tài khoản được tạo với role TRADER, trạng thái ACTIVE, và gửi email xác thực (BR-01). Tài khoản bắt đầu ở trạng thái con *Email unverified*.
2. **Gửi lại link (UC-02, BR-65):** self-transition trên *Email unverified*. Mỗi email được gửi lại tối đa 1 lần mỗi 60 giây và 5 lần trong 24 giờ. Link mới làm link cũ mất hiệu lực.
3. **Mở link hợp lệ (UC-02, BR-01):** chuyển sang *Email verified*. Link có hạn 24 giờ và chỉ dùng được một lần.
4. **Sai mật khẩu 5 lần liên tiếp (BR-03):** chuyển sang *Log-in locked out*, không đăng nhập được trong 15 phút.
5. **Hết 15 phút (BR-03):** quay về *Email verified*. Đăng nhập thành công thì bộ đếm sai được đặt lại.
6. **Admin khóa (UC-42):** từ ACTIVE sang LOCKED. Điều kiện (BR-58): Admin không được khóa chính mình, và không được khóa Admin đang hoạt động cuối cùng. Khi chuyển, mọi phiên đăng nhập bị thu hồi (BR-06) và thao tác được ghi audit (BR-57).
7. **Admin mở khóa (UC-42):** từ LOCKED quay về ACTIVE qua history `H`. Tài khoản trở lại đúng trạng thái con cũ: đã xác thực email thì vẫn là đã xác thực, không phải xác thực lại.
8. **Cấm tài khoản:** từ ACTIVE hoặc LOCKED sang BANNED. Có hai nguồn:
   - Admin cấm trong trang quản lý người dùng (UC-42, BR-58).
   - Quyết định kiểm duyệt BAN_USER khi xử lý bài bị báo cáo (UC-43).

   Phiên đăng nhập bị thu hồi và thao tác được ghi audit.
9. **BANNED → kết thúc:** BANNED là trạng thái cuối, không có thao tác bỏ cấm. Tài khoản không bao giờ bị xóa, vì lịch sử giao dịch, lệnh và bài viết vẫn tham chiếu tới nó.

### 4.2 TRADING_PLAN (`plan_status`)

Plan là kế hoạch giao dịch mô phỏng: giá vào, stop loss, take profit, vốn, % rủi ro, đòn bẩy.

| Trạng thái | Ý nghĩa |
|---|---|
| DRAFT | Đã lưu, còn sửa được, chưa chạy mô phỏng |
| ACTIVE | Đang chờ giá chạm điểm vào lệnh |
| EXECUTED | Điểm vào đã khớp. Từ đây vị thế được theo dõi trong TRADING_JOURNAL (4.3) |
| EXPIRED | Hết hạn hiệu lực mà chưa khớp |
| INVALIDATED | Setup không còn đúng trước khi vào lệnh |
| CANCELLED | Trader hủy, hoặc hệ thống hủy vì cặp bị tắt |

**Luồng:**

1. **Tạo và lưu nháp (UC-16):** hệ thống tính khối lượng, R/R và các cảnh báo, rồi lưu snapshot kết quả tính (BR-31). Plan ở DRAFT.
2. **Tạo và kích hoạt ngay (UC-16, UC-18):** vào thẳng ACTIVE, bỏ qua bước nháp.
3. **Sửa (UC-17):** self-transition trên DRAFT. Chỉ plan nháp mới sửa được.
4. **Kích hoạt (UC-18):** DRAFT → ACTIVE khi đủ các điều kiện:
   - Không có cảnh báo BLOCKING (BR-29), ví dụ không đủ vốn, hay stop loss nằm sau giá thanh lý.
   - Chưa vượt số plan ACTIVE và vị thế đang mở mà gói cho phép (BR-62).
   - Độ lệch giá vào được chấp nhận (BR-69).

   Khi kích hoạt, hệ thống tính lại snapshot.
5. **Hủy (UC-19):** từ DRAFT hoặc ACTIVE sang CANCELLED.
6. **Khớp lệnh (NSF-07, BR-33):** ACTIVE → EXECUTED khi giá chạm điểm vào. Lệnh MARKET thì khớp ngay lúc kích hoạt. Khi khớp, hệ thống mở một bản ghi journal trạng thái OPEN (BR-34).
7. **Hết hạn (NSF-09):** job chạy mỗi phút chuyển plan quá hạn mà chưa khớp sang EXPIRED và thông báo cho Trader (MSG53).
8. **Vô hiệu (NSF-09, BR-68):** ACTIVE → INVALIDATED khi điều kiện vô hiệu xảy ra trước điểm vào. Ví dụ: plan LIMIT mà giá đã chạm take profit trước khi vào lệnh. Trader được thông báo lý do (MSG54).
9. **Cặp bị Admin tắt (UC-45, BR-59):** các plan ACTIVE của cặp đó bị chuyển sang CANCELLED và chủ plan được thông báo.
10. EXECUTED, EXPIRED, INVALIDATED và CANCELLED đều là trạng thái cuối, không chuyển đi đâu nữa.

### 4.3 TRADING_JOURNAL (`trade_status`)

Nhật ký giao dịch, gồm lệnh mô phỏng (source SIMULATED) và lệnh nhập tay (source MANUAL).

| Trạng thái | Ý nghĩa |
|---|---|
| OPEN | Vị thế đang giữ |
| CLOSED | Vị thế đã đóng, có giá thoát, lãi/lỗ, phí, funding |

**Luồng:**

1. **Tạo bản ghi OPEN**, có hai cách:
   - Plan được khớp: bản ghi tạo cùng giao dịch khớp lệnh, source SIMULATED (BR-34).
   - Trader nhập tay một lệnh chưa đóng (UC-24, BR-41).
2. **Tạo bản ghi CLOSED ngay:** Trader nhập tay một lệnh đã có giá thoát (UC-24).
3. **Đổi stop loss / take profit (UC-21, BR-22):** self-transition trên OPEN. Mức mới phải giữ thứ tự giá đúng (LONG: SL < giá vào < TP). Hệ thống lưu lịch sử thay đổi.
4. **Đến giờ funding, với Futures (NSF-08, BR-37):** self-transition trên OPEN. Vị thế trả hoặc nhận phí funding.
5. **OPEN → CLOSED**, ba cách:
   - Giá last chạm take profit hoặc stop loss (NSF-07, BR-35). Nếu cùng lúc chạm cả hai thì tính stop loss trước.
   - Giá mark chạm giá thanh lý, với plan Futures (BR-27, BR-35).
   - Trader tự đóng vị thế theo giá hiện tại, chịu phí taker (UC-21, BR-39).

   Khi đóng, hệ thống ghi giá thoát, lý do đóng, lãi/lỗ, phí. Lãi/lỗ ròng = lãi/lỗ thực − phí + funding (BR-38).
6. **Viết/sửa đánh giá lệnh (UC-23, BR-40):** self-transition trên CLOSED. Với lệnh mô phỏng chỉ sửa được phần đánh giá, các số liệu khớp lệnh thì không sửa được.
7. **Xóa lệnh nhập tay (BR-41):** CLOSED → kết thúc. Chỉ lệnh MANUAL mới xóa được. Lệnh mô phỏng được giữ lại để làm thống kê.

### 4.4 ALERT (`alert_status`)

Cảnh báo giá hoặc chỉ báo trên một cặp trong watchlist. Bốn trạng thái được bọc trong composite **Alert exists**, nên chỉ cần một đường xóa duy nhất áp dụng cho mọi trạng thái.

| Trạng thái | Ý nghĩa |
|---|---|
| ACTIVE | Đang được engine kiểm tra, tính vào giới hạn ACTIVE_ALERT_MAX |
| PAUSED | Tạm dừng, không kiểm tra |
| TRIGGERED | Alert chế độ ONCE đã bắn một lần |
| EXPIRED | Đã qua hạn hiệu lực |

**Luồng:**

1. **Tạo alert (UC-13):** chỉ tạo được khi số alert ACTIVE còn trong giới hạn của gói (BR-17). Nếu cặp chưa có trong watchlist thì được tự thêm vào (BR-16). Alert bắt đầu ở ACTIVE.
2. **Bắn ở chế độ ONCE_PER_BAR hoặc EVERY_TIME (NSF-06, BR-19):** self-transition trên ACTIVE. Trader được thông báo, alert vẫn ACTIVE.
   - ONCE_PER_BAR: tối đa 1 lần mỗi nến.
   - EVERY_TIME: mỗi lần điều kiện đúng, cách nhau ít nhất một khoảng cooldown.
3. **Bắn ở chế độ ONCE (NSF-06, BR-19):** ACTIVE → TRIGGERED và thông báo.
4. **Tạm dừng (UC-14):** ACTIVE → PAUSED.
5. **Bật lại (UC-14, BR-17):** PAUSED → ACTIVE, chỉ khi chưa vượt giới hạn ACTIVE.
6. **Hết hạn (BR-19):** từ ACTIVE hoặc PAUSED sang EXPIRED. Sau khi hết hạn, alert không được kiểm tra nữa.
7. **Sửa điều kiện (UC-14):** từ TRIGGERED hoặc EXPIRED quay về ACTIVE.
8. **Xóa (UC-14),** hoặc cặp bị bỏ khỏi watchlist làm alert bị xóa theo (UC-12, BR-16): áp dụng cho mọi trạng thái trong composite, đi tới kết thúc.

### 4.5 TRADE_ORDER (`order_status`), lệnh demo Spot và Futures

Lệnh trong tài khoản giao dịch giả lập, mô phỏng theo Binance. Hai trạng thái NEW và PARTIALLY_FILLED được bọc trong composite **Open order**: lệnh còn hoạt động và còn hủy được.

| Trạng thái | Ý nghĩa |
|---|---|
| NEW | Lệnh đang nằm trong sổ lệnh chờ khớp. Lệnh điều kiện Futures (stop, take profit, trailing) cũng chờ ở trạng thái này cho đến khi kích hoạt |
| PARTIALLY_FILLED | Đã khớp một phần |
| PENDING_NEW | Chân chờ của nhóm lệnh OTO/OTOCO, chưa được đặt vào sổ |
| FILLED | Khớp hết |
| EXPIRED | Hết hiệu lực theo điều kiện thời gian hoặc theo quy tắc |
| CANCELED | Bị hủy |
| REJECTED | Bị từ chối |

**Luồng:**

1. **Đặt lệnh (TR-02 Spot, TR-15 Futures, TR-20 lệnh điều kiện):** lệnh hợp lệ được nhận vào ở NEW.
2. **Chân chờ của nhóm OTO/OTOCO (TR-10):** bắt đầu ở PENDING_NEW. Từ đây có ba đường:
   - Lệnh chính của nhóm khớp → chân chờ được đặt vào sổ, chuyển NEW (D-77).
   - Lúc đặt mà số dư hoặc margin không đủ → REJECTED (INSUFFICIENT_BALANCE).
   - Nhóm bị hủy hoặc một chân bị từ chối → CANCELED.
3. **Sửa giá hoặc khối lượng lệnh LIMIT, chỉ với Futures (TR-25):** self-transition trên NEW.
4. **Khớp một phần:** NEW → PARTIALLY_FILLED. Các lần khớp tiếp theo là self-transition.
5. **Khớp hết → FILLED:**
   - Từ NEW: lệnh khớp toàn bộ ngay, ví dụ MARKET. Hoặc lệnh điều kiện được kích hoạt và đã đặt ra lệnh con của nó.
   - Từ PARTIALLY_FILLED: phần còn lại khớp nốt, hoặc đã tiêu hết số tiền quote.
6. **Lệnh điều kiện bị từ chối lúc kích hoạt → REJECTED.** Lý do có thể là thiếu margin, vượt vị thế tối đa ở mức đòn bẩy, hoặc giá mark quá cũ (MARGIN_INSUFFICIENT, MAX_POSITION_AT_LEVERAGE, MARK_STALE).
7. **Open order → EXPIRED:**
   - Không khớp được theo time in force: IOC/FOK không khớp, lệnh post-only (GTX, LIMIT_MAKER) sẽ thành taker, lệnh GTD quá hạn.
   - Lệnh kia trong cặp OCO đã khớp.
   - Lệnh isolated thiếu margin lúc khớp.
   - Lệnh đóng vị thế mà không còn vị thế để đóng.
8. **Open order → CANCELED:** Trader hủy, Admin tắt cặp (UC-45), tài khoản bị thanh lý nên mọi lệnh bị hủy, hoặc lệnh reduce-only không còn gì để giảm.
9. FILLED, EXPIRED, CANCELED và REJECTED là trạng thái cuối. Cột `status_reason` lưu lý do cụ thể.

### 4.6 FUTURES_POSITION (`position_status`), tài khoản Futures demo

Vị thế Futures trong tài khoản demo, theo quyết định D-127 (bảng `futures_position`). Mỗi cặp (user, pair, position_side) chỉ có tối đa một vị thế OPEN.

| Trạng thái | Ý nghĩa |
|---|---|
| OPEN | Vị thế còn khối lượng |
| CLOSED | Khối lượng về 0. Lệnh sau sẽ mở một vị thế mới, không mở lại vị thế cũ |

**Luồng:**

1. **Khởi tạo:** khi có lệnh khớp ở một chiều chưa có vị thế (TR-15, TR-16), vị thế được mở. Kiểu margin và đòn bẩy được cố định. Với isolated thì ví isolated được nạp tiền.
2. **Hoạt động bên trong OPEN** (ghi trong ngăn dưới tên trạng thái; xảy ra mà trạng thái vẫn là OPEN):
   - Khớp thêm cùng chiều: tăng khối lượng, giá vào được tính bình quân.
   - Khớp giảm một phần: ghi nhận lãi/lỗ thực.
   - Thêm hoặc rút margin isolated (TR-17): ghi một dòng điều chỉnh.
   - Đến giờ funding: tính phí funding (NSF-08, BR-37).
   - Tỷ lệ margin ≥ 80 %: gửi thông báo margin call (TR-43).
3. **OPEN → CLOSED**, năm cách, mỗi cách ghi một `close_reason` khác nhau:

   | Sự kiện | close_reason |
   |---|---|
   | Lệnh TP hoặc SL khớp hết phần còn lại | TAKE_PROFIT / STOP_LOSS |
   | Trader đóng vị thế bằng lệnh market hoặc limit (TR-17) | MANUAL |
   | Lệnh reduce-only hoặc lệnh đảo chiều làm khối lượng về 0. Lệnh đảo chiều mở vị thế mới bằng phần dư | REDUCE |
   | Giá mark chạm giá thanh lý, hoặc margin ≤ margin duy trì (TR-22 isolated, TR-23 cross). Mọi lệnh bị hủy, thu phí thanh lý | LIQUIDATION |
   | Admin tắt Futures của cặp (UC-45, TR-46): đóng ở giá mark gần nhất | SYSTEM |

4. **CLOSED → kết thúc:** vị thế được giữ trong lịch sử vị thế.

### 4.7 SUBSCRIPTION_ORDER (`order_status`)

Đơn mua gói (PRO, PREMIUM) qua VNPay hoặc MoMo.

| Trạng thái | Ý nghĩa |
|---|---|
| PENDING | Đã tạo đơn, chờ thanh toán |
| PAID | Thanh toán thành công và hợp lệ |
| FAILED | Cổng thanh toán báo thất bại |
| EXPIRED | Quá hạn mà chưa thanh toán |

**Luồng:**

1. **Mua gói (UC-38):** đơn được tạo ở PENDING.
   - Điều kiện: với đơn UPGRADE, phần tín dụng còn lại phải nhỏ hơn giá gói mới, nếu không bị từ chối (MSG47).
   - Loại đơn (NEW, RENEW, UPGRADE; gói thấp hơn gói đang giữ không tạo loại đơn riêng), giá niêm yết, tín dụng và số tiền phải trả được cố định lúc tạo đơn (BR-56). Đổi giá về sau không ảnh hưởng đơn đã tạo.
2. **PENDING → PAID:** nhận IPN từ cổng thanh toán (NSF-12) hoặc job đối soát hỏi cổng thanh toán (NSF-13), với điều kiện chữ ký hợp lệ, số tiền khớp và đơn còn PENDING (BR-53). Mỗi đơn chỉ được xử lý một lần.
3. **Hành động khi vào PAID (`entry /`):**
   - Áp dụng loại đơn lên gói của Trader (BR-55, BR-63): NEW tạo gói ACTIVE; RENEW và UPGRADE chuyển gói hiện tại sang REPLACED và tạo gói ACTIVE mới mang theo phần giá trị chưa dùng. Tiền trả cho gói thấp hơn được quy thành số ngày của gói đang giữ (D-147).
   - Nếu các gói của Trader đã thay đổi kể từ lúc tạo đơn UPGRADE: không đụng tới gói, chỉ gắn cờ cần xử lý thủ công và ghi audit (BR-63).
4. **Admin đánh dấu đã xử lý đơn bị gắn cờ (UC-48):** self-transition trên PAID, có ghi audit (BR-57).
5. **PENDING → FAILED:** cổng thanh toán trả kết quả thất bại (NSF-12).
6. **PENDING → EXPIRED:** quá ORDER_EXPIRY_MINUTES (mặc định 15 phút) mà chưa trả tiền, và đối soát với cổng thanh toán xác nhận chưa trả (NSF-13, BR-54).
7. Cả ba trạng thái PAID, FAILED, EXPIRED đều kết thúc vòng đời của đơn.

### 4.8 USER_SUBSCRIPTION (`subscription_status`)

Một kỳ sử dụng gói của Trader. Mỗi Trader có tối đa một gói ACTIVE (`uq_user_subscription_one_active`). Không có hàng đợi và không có trạng thái SCHEDULED: đơn đã thanh toán luôn mở một gói ACTIVE ngay (theo code `UserSubscription`, `PaymentSettlementServiceImpl`).

| Trạng thái | Ý nghĩa |
|---|---|
| ACTIVE | Đang có hiệu lực |
| REPLACED | Bị thay bởi một đơn RENEW hoặc UPGRADE, phần giá trị chưa dùng được chuyển sang gói mới |
| EXPIRED | Hết hạn |
| CANCELLED | Bị quản trị viên kết thúc; CHECK và enum cho phép nhưng chưa có code nào gán |

**Luồng:**

1. **Đơn NEW, RENEW hoặc UPGRADE được thanh toán** (NSF-12, BR-55, BR-63): tạo gói ACTIVE ngay. Với RENEW (cùng hạng) thời gian mới cộng sau ngày hết hạn hiện tại; với UPGRADE (hạng cao hơn) phần giá trị chưa dùng được quy thành ngày.
2. **RENEW hoặc UPGRADE được thanh toán khi đang có gói** (BR-55, BR-63): gói ACTIVE cũ → REPLACED, rồi gói mới mở ra.
3. **Thanh toán cho gói thấp hơn gói đang giữ** (D-147): self-transition trên ACTIVE, số tiền được quy thành ngày của gói đang giữ.
4. **3 ngày trước khi hết hạn (NSF-14):** self-transition trên ACTIVE, gửi email nhắc (một lần).
5. **Hết hạn (NSF-14, BR-64):** ACTIVE → EXPIRED, Trader về FREE. Dữ liệu cũ được giữ, chỉ các thao tác mới bị giới hạn.
6. **Quản trị viên kết thúc gói:** ACTIVE → CANCELLED. Giá trị này có trong CHECK nhưng chưa có luồng nào trong code.
7. Không có tự gia hạn, không hoàn tiền gói đã trả.

### 4.9 AI_MESSAGE (`message_status`)

Một câu hỏi gửi trợ lý AI.

| Trạng thái | Ý nghĩa |
|---|---|
| PENDING | Đã lưu câu hỏi, đang chờ câu trả lời |
| COMPLETED | Đã có câu trả lời |
| FAILED | Lỗi hoặc quá thời gian |

**Luồng:**

1. **Đặt câu hỏi (UC-35):** điều kiện là gói có quota AI lớn hơn 0 (PRO, PREMIUM) và hôm nay còn quota (BR-50). Hệ thống lưu kèm ảnh chụp ngữ cảnh: cặp tiền, plan, và với PREMIUM thì thêm hiệu suất giao dịch. Không gửi dữ liệu cá nhân (BR-51).
2. **Có câu trả lời (NSF-16):** PENDING → COMPLETED. Câu trả lời luôn kèm lời miễn trừ và không hướng dẫn mua/bán. Trừ một đơn vị quota.
3. **AI Service lỗi hoặc quá 60 giây:** PENDING → FAILED. Hiển thị MSG31, không trừ quota (BR-50).
4. Muốn hỏi lại sau khi FAILED thì phải gửi một câu hỏi mới, tức là tạo một bản ghi mới.

### 4.10 FORUM_POST (`post_status`)

| Trạng thái | Ý nghĩa |
|---|---|
| PUBLISHED | Mọi người đều thấy |
| HIDDEN | Bị ẩn do kiểm duyệt, chỉ tác giả và Admin thấy |
| DELETED | Xóa mềm, chỉ Admin thấy (BR-47) |

**Luồng:**

1. **Đăng bài (UC-27):** bài có thể kèm ảnh hoặc video. Video chỉ được đăng khi gói cho phép (UC-28, BR-43). Bài vào PUBLISHED.
2. **Self-transition trên PUBLISHED:**
   - Tác giả sửa bài (UC-29).
   - Người khác báo cáo bài (UC-33).
   - Admin quyết định WARN_USER hoặc DISMISS (UC-43): bài vẫn hiển thị.
3. **PUBLISHED → HIDDEN:** Admin quyết định HIDE_POST, hoặc BAN_USER (cấm tác giả kèm ẩn bài) (UC-43, BR-47). Bài HIDDEN thì tác giả không sửa được.
4. **HIDDEN → PUBLISHED:** Admin khôi phục bài (UC-43).
5. **Sang DELETED** (từ PUBLISHED hoặc HIDDEN): tác giả xóa bài (UC-29), hoặc Admin quyết định REMOVE_POST (UC-43). Đây là xóa mềm, bài vẫn nằm trong bảng.
6. **DELETED → kết thúc.**

### 4.11 POST_REPORT (`report_status`)

| Trạng thái | Ý nghĩa |
|---|---|
| OPEN | Báo cáo mới, chờ xử lý |
| REVIEWING | Admin đang xem bài bị báo cáo |
| RESOLVED | Đã có quyết định |

**Luồng:**

1. **Báo cáo bài (UC-33):** điều kiện là mỗi người chỉ báo cáo một bài một lần và không tự báo cáo bài của mình (BR-46). Báo cáo vào OPEN.
2. **Admin mở bài bị báo cáo (UC-43):** OPEN → REVIEWING.
3. **Có quyết định trên bài (UC-43):** từ OPEN (quyết định ngay) hoặc từ REVIEWING sang RESOLVED. Có 5 loại quyết định: DISMISS, WARN_USER, HIDE_POST, REMOVE_POST, BAN_USER. Quyết định được ghi lại và audit (BR-57). Một quyết định giải quyết cùng lúc mọi báo cáo của cùng bài viết.
4. **RESOLVED → kết thúc.**

### 4.12 NEWS_ARTICLE (trạng thái suy ra)

Trạng thái bài tin không lưu thành một cột riêng mà suy ra từ dữ liệu của dòng: đã có tóm tắt chưa, số lần thử, cờ ẩn.

| Trạng thái | Ý nghĩa |
|---|---|
| PENDING | Chưa có tóm tắt AI |
| SUMMARIZED | Đã có tóm tắt và nhãn cảm xúc thị trường |
| FAILED | Thử tóm tắt 3 lần đều thất bại |
| HIDDEN | Bị Admin ẩn khỏi bảng tin |

Ba trạng thái đầu nằm trong composite **Not hidden** (đang hiển thị trên bảng tin).

**Luồng:**

1. **Lấy được một tin từ feed (NSF-10)** thì đi tới hình thoi choice để kiểm tra trùng:
   - Đã có URL giống hệt, hoặc có tiêu đề giống trong vòng 48 giờ → bỏ qua, không lưu (BR-48).
   - Tin mới → lưu kèm các tag coin và vào PENDING.
2. **Gọi AI tóm tắt thất bại, khi chưa đủ 3 lần (NSF-11):** self-transition trên PENDING, sẽ thử lại ở lần chạy sau.
3. **AI trả về tóm tắt và nhãn cảm xúc (NSF-11):** PENDING → SUMMARIZED.
4. **Lần thử thứ 3 thất bại (D-128):** PENDING → FAILED, chờ Admin xử lý.
5. **Admin yêu cầu tóm tắt lại:** FAILED → PENDING.
6. **Admin ẩn bài:** từ bất kỳ trạng thái nào trong *Not hidden* sang HIDDEN, có ghi audit (BR-57).
7. **Admin khôi phục bài:** HIDDEN quay về history `H`, tức đúng trạng thái trước khi bị ẩn. Bài đã có tóm tắt thì vẫn giữ tóm tắt.

---

## Phần C. Activity diagram (mục 5 của SDD)

### 5.1 WF-01: Phân tích, lập plan và thực hiện một giao dịch Spot

**Actor:** Trader, CryptoPilot, Binance Market Data API.

**Mục tiêu:** từ lúc xem phân tích một cặp Spot đến lúc có một giao dịch mô phỏng hoàn chỉnh trong nhật ký.

**Các bước:**

1. **Trader** mở trang phân tích Spot của một cặp (UC-10).
2. **Binance Market Data API** cung cấp giá realtime và các nến đã đóng.
3. **CryptoPilot** hiển thị biểu đồ, các chỉ báo, vùng hỗ trợ/kháng cự và điểm setup.
4. **Trader** nhập loại lệnh vào, giá vào, stop loss, take profit và % rủi ro (UC-16).
5. **CryptoPilot** tính khối lượng, tỷ lệ rủi ro/lợi nhuận và đưa ra cảnh báo.
6. **Trader** chọn **"Kích hoạt plan ngay?"**:
   - *yes*: kích hoạt plan (UC-18).
   - *no*: lưu nháp, sửa rồi kích hoạt sau (UC-17, UC-18).

   Hai nhánh gộp lại ở hình thoi nhỏ.
7. **CryptoPilot** kiểm tra **"Có cảnh báo BLOCKING hoặc đã đạt giới hạn plan ACTIVE?"**:
   - *yes*: từ chối kích hoạt (MSG18, MSG27). Luồng kết thúc.
   - *no*: plan ACTIVE, chờ giá chạm điểm vào.
8. **Binance** đẩy giá last liên tục.
9. **CryptoPilot** kiểm tra **"Giá chạm điểm vào trước khi hết hạn hoặc bị vô hiệu?"**:
   - *no*: plan EXPIRED hoặc INVALIDATED, Trader được thông báo. Luồng kết thúc.
   - *yes*: khớp lệnh. Plan EXECUTED, mở bản ghi journal OPEN, Trader được thông báo.
10. **Trader** chọn **"Đóng vị thế ngay?"**:
    - *yes*: tự đóng vị thế (UC-21).
    - *no, wait*: để hệ thống chờ TP/SL.
11. **CryptoPilot** đóng vị thế theo take profit, stop loss hoặc yêu cầu của Trader, rồi ghi journal CLOSED với lãi/lỗ ròng.
12. **Trader** xem lại giao dịch trong nhật ký và viết đánh giá (UC-22, UC-23). Kết thúc.

### 5.2 WF-02: Giao dịch Futures từ plan đến TP/SL và nhật ký

**Actor:** Trader (gói PRO hoặc PREMIUM), CryptoPilot, Binance Market Data API.

**Các bước:**

1. **Trader** mở trang phân tích Futures của một cặp (UC-11).
2. **CryptoPilot** kiểm tra **"Gói có quyền phân tích Futures?"**:
   - *no*: hiện lời mời nâng cấp (MSG29). Kết thúc.
   - *yes*: đi tiếp.
3. **Binance** cung cấp giá mark, funding rate, open interest và tỷ lệ long/short.
4. **CryptoPilot** hiển thị phân tích Futures và điểm setup.
5. **Trader** tạo plan Futures: chiều (LONG/SHORT), đòn bẩy, stop loss, take profit, rủi ro (UC-16).
6. **CryptoPilot** tính margin, giá thanh lý và các cảnh báo.
7. **Trader** kích hoạt plan (UC-18).
8. **CryptoPilot** kiểm tra **"Stop loss nằm sau giá thanh lý, hoặc có cảnh báo BLOCKING khác?"**:
   - *yes*: từ chối kích hoạt (MSG18). Kết thúc.
   - *no*: plan ACTIVE. Khi giá chạm điểm vào thì khớp và mở journal OPEN.
9. **Binance** đẩy giá last, giá mark và funding.
10. **CryptoPilot** tính funding ở mỗi kỳ funding (NSF-08).
11. **Trader** theo dõi vị thế, có thể đổi stop loss/take profit hoặc tự đóng (UC-21).
12. **CryptoPilot** đóng vị thế khi chạm take profit, stop loss, giá thanh lý, hoặc theo yêu cầu của Trader. Journal CLOSED ghi phí, funding và lãi/lỗ ròng. Trader được thông báo.
13. **Trader** xem nhật ký và dashboard hiệu suất (UC-22, UC-25). Kết thúc.

### 5.3 WF-03: Thanh lý và nhờ AI phân tích nguyên nhân thua lỗ

**Actor:** Trader, CryptoPilot, Binance Market Data API, Push Notification Service, LLM Provider.

**Các bước:**

1. **Trader** đang giữ một vị thế Futures, có thể không đặt stop loss.
2. **Binance** đẩy giá mark.
3. **CryptoPilot** kiểm tra **"Giá mark chạm giá thanh lý?"**:
   - *no*: vị thế vẫn mở. Luồng này dừng.
   - *yes*: thanh lý vị thế. Mất margin, thu phí thanh lý, journal CLOSED.
4. **CryptoPilot** gửi thông báo thanh lý.
5. **Push Notification Service** đẩy thông báo lên app mobile.
6. **Trader** mở bản ghi journal có lý do đóng LIQUIDATION (UC-15, UC-22).
7. **Trader** hỏi trợ lý AI vì sao thua lỗ (UC-35).
8. **CryptoPilot** kiểm tra **"Gói có AI và hôm nay còn quota?"**:
   - *no*: hiện lời mời nâng cấp hoặc báo hết quota (MSG29, MSG27). Kết thúc.
   - *yes*: gửi ngữ cảnh lệnh cho AI, không kèm dữ liệu cá nhân.
9. **LLM Provider** sinh lời giải thích.
10. **CryptoPilot** hiển thị câu trả lời kèm lời miễn trừ.
11. **Trader** viết đánh giá cho lệnh (UC-23). Kết thúc.

### 5.4 WF-04: Mua và kích hoạt gói

**Actor:** Admin, Trader, CryptoPilot, Payment Gateway, Email Service.

**Các bước:**

1. **Admin** duy trì danh sách gói: hạng, giá, thời hạn, giới hạn (UC-47).
2. **Trader** xem các gói (UC-37).
3. **Trader** chọn gói và cổng thanh toán (UC-38).
4. **CryptoPilot** kiểm tra **"Tín dụng nâng cấp không nhỏ hơn giá gói?"**:
   - *yes*: từ chối mua (MSG47). Kết thúc.
   - *no*: tạo đơn PENDING kèm loại đơn, giá, tín dụng và số tiền phải trả.
5. **Trader** thanh toán trên trang của cổng thanh toán.
6. **Payment Gateway** xử lý thanh toán và gửi kết quả về (IPN).
7. **CryptoPilot** kiểm tra **"Nhận được kết quả kịp thời?"**:
   - *yes*: đi tiếp.
   - *no*: chủ động hỏi cổng thanh toán về đơn (NSF-13, chạy mỗi 5 phút).
8. **CryptoPilot** kiểm tra **"Thanh toán thành công và hợp lệ?"**:
   - *yes*: đơn PAID. Gói mới được kích hoạt (ACTIVE) và gói cũ (nếu có) chuyển sang REPLACED, hoặc gói đang giữ được cộng thêm ngày. Sau đó **Email Service** gửi biên lai.
   - *no*: đơn FAILED hoặc EXPIRED.
9. **Trader** xem kết quả thanh toán và lịch sử (UC-39).
10. **Admin** rà soát giao dịch và xử lý các đơn bị gắn cờ (UC-48). Kết thúc.

### 5.5 WF-05: Hỏi trợ lý AI theo quota của gói

**Actor:** Admin, Trader, CryptoPilot, LLM Provider.

**Các bước:**

1. **Admin** cấu hình trợ lý AI (UC-50) và quota mỗi ngày của từng gói (UC-47).
2. **Trader** đặt câu hỏi về một cặp tiền, một plan, hoặc hiệu suất của chính mình (UC-35).
3. **CryptoPilot** kiểm tra **"Gói hiện tại có trợ lý AI?"**:
   - *no*: hiện lời mời nâng cấp (MSG29). Kết thúc.
   - *yes*: đi tiếp.
4. **CryptoPilot** kiểm tra **"Còn quota hôm nay?"** (quota đặt lại lúc 00:00 giờ Việt Nam):
   - *no*: báo hết quota (MSG27). Kết thúc.
   - *yes*: lưu câu hỏi kèm ảnh chụp ngữ cảnh.
5. **LLM Provider** sinh câu trả lời.
6. **CryptoPilot** kiểm tra **"Có câu trả lời trong 60 giây?"**:
   - *yes*: hiển thị câu trả lời kèm lời miễn trừ, trừ 1 quota.
   - *no*: báo lỗi (MSG31), không trừ quota.
7. **Trader** tiếp tục hỏi hoặc quản lý các cuộc hội thoại (UC-36). Kết thúc.

### 5.6 WF-06: Từ xem thị trường đến cảnh báo được kích hoạt

**Actor:** Admin, Trader, CryptoPilot, Binance Market Data API, Push Notification Service, Email Service.

**Các bước:**

1. **Admin** bật một cặp và các thị trường của nó (UC-45). Chỉ cặp được bật mới được thu thập dữ liệu và dùng cho alert (BR-07).
2. **Binance** cung cấp danh sách symbol, nến và giá realtime.
3. **CryptoPilot** hiển thị tổng quan thị trường và phân tích.
4. **Trader** xem tổng quan thị trường (UC-09) và phân tích một cặp (UC-10).
5. **Trader** thêm cặp vào watchlist (UC-12).
6. **Trader** tạo alert giá hoặc alert chỉ báo (UC-13).
7. **CryptoPilot** kiểm tra **"Còn trong ACTIVE_ALERT_MAX và gói cho phép loại alert này?"** (alert chỉ báo cần PRO trở lên):
   - *no*: từ chối (MSG27, MSG29). Kết thúc.
   - *yes*: alert ACTIVE.
8. **Vòng lặp kiểm tra:**
   - **Binance** đẩy giá và nến đã đóng.
   - **CryptoPilot** đánh giá alert (NSF-06).
   - Câu hỏi **"Điều kiện thỏa?"**: *no* thì quay lại chờ dữ liệu tiếp theo, *yes* thì thoát vòng lặp.
9. **CryptoPilot** tạo thông báo trong app.
10. **Push Notification Service** đẩy thông báo lên mobile.
11. **Email Service** gửi email cảnh báo. Kênh ngoài chỉ áp dụng cho gói có quyền và khi Trader bật trong cài đặt (UC-08).
12. **Trader** mở thông báo và xem cặp tiền (UC-15).
13. **Trader** tạm dừng, sửa hoặc xóa alert (UC-14). Kết thúc.

### 5.7 WF-07: Tự động tổng hợp tin tức

**Actor:** Admin, CryptoPilot, News Source, LLM Provider, Trader.

**Các bước:**

1. **Admin** thêm hoặc sửa nguồn tin cùng chu kỳ quét, tối thiểu 15 phút (UC-49, BR-49).
2. **CryptoPilot** quét nguồn tin theo chu kỳ (NSF-10).
3. **News Source** trả về RSS feed.
4. **CryptoPilot** kiểm tra **"Bài đã lưu rồi?"**:
   - *yes*: bỏ qua bài trùng (BR-48). Luồng của bài này dừng.
   - *no*: lưu tiêu đề, link, trích đoạn (tối đa 500 ký tự) và các tag coin. Không lưu toàn văn bài.
5. **CryptoPilot** yêu cầu tóm tắt và nhãn cảm xúc (NSF-11).
6. **LLM Provider** sinh tóm tắt (tối đa 60 từ) và nhãn BULLISH, NEUTRAL hoặc BEARISH.
7. **CryptoPilot** kiểm tra **"Nhận được tóm tắt?"**:
   - *yes*: lưu tóm tắt và nhãn.
   - *no*: thử lại ở lần chạy sau. Sau 3 lần thất bại thì chờ Admin.
8. **Trader** đọc bảng tin, lọc theo coin và theo cảm xúc (UC-34). Tóm tắt AI và bộ lọc cảm xúc chỉ có ở gói PRO và PREMIUM.
9. **Admin** ẩn một bài, hoặc yêu cầu tóm tắt lại. Kết thúc.

### 5.8 WF-08: Nội dung cộng đồng: đăng bài, báo cáo và kiểm duyệt

**Actor:** Trader, CryptoPilot, Media Storage, Admin.

**Các bước:**

1. **Trader** viết bài gồm chữ, ảnh hoặc video (UC-27, UC-28).
2. **CryptoPilot** kiểm tra **"Đăng video trên gói không có quyền đăng video?"**:
   - *yes*: từ chối (MSG29). Kết thúc.
   - *no*: đi tiếp.
3. **Media Storage** lưu ảnh hoặc video. Bài chỉ được đăng khi mọi media đã sẵn sàng.
4. **CryptoPilot** đăng bài.
5. **Trader** (các Trader khác) đọc, thả tim, bình luận và lưu bài (UC-26, UC-30, UC-31, UC-32).
6. **Trader** báo cáo bài vi phạm (UC-33).
7. **CryptoPilot** kiểm tra **"Bài của chính mình, hoặc người này đã báo cáo rồi?"**:
   - *yes*: từ chối báo cáo (BR-46). Kết thúc.
   - *no*: đưa bài vào hàng đợi kiểm duyệt.
8. **Admin** xem bài bị báo cáo và ra quyết định (UC-43).
9. **CryptoPilot** thực hiện theo quyết định (switch 5 nhánh):

   | Quyết định | Kết quả |
   |---|---|
   | DISMISS | Giữ nguyên bài |
   | WARN_USER | Gửi cảnh cáo cho tác giả |
   | HIDE_POST | Ẩn bài (HIDDEN) |
   | REMOVE_POST | Xóa mềm bài (DELETED), giữ media làm bằng chứng |
   | BAN_USER | Cấm tác giả (BANNED) và ẩn bài |

10. Các nhánh gộp lại. **CryptoPilot** ghi audit quyết định (BR-57) và thông báo cho tác giả và những người đã báo cáo.
11. **Trader** đọc kết quả kiểm duyệt (UC-15). Kết thúc.

---

## Phần D. Liên hệ giữa hai loại sơ đồ

Activity diagram cho thấy **ai làm gì theo thứ tự**. State machine cho thấy **đối tượng thay đổi trạng thái thế nào** khi các bước đó xảy ra.

| Luồng | Các state machine liên quan |
|---|---|
| WF-01 Spot | TRADING_PLAN (4.2), TRADING_JOURNAL (4.3) |
| WF-02 Futures | TRADING_PLAN (4.2), TRADING_JOURNAL (4.3); FUTURES_POSITION (4.6) và TRADE_ORDER (4.5) khi giao dịch bằng tài khoản Futures demo |
| WF-03 Thanh lý và AI | TRADING_JOURNAL (4.3), FUTURES_POSITION (4.6), AI_MESSAGE (4.9) |
| WF-04 Mua gói | SUBSCRIPTION_ORDER (4.7), USER_SUBSCRIPTION (4.8) |
| WF-05 AI | AI_MESSAGE (4.9), USER_SUBSCRIPTION (4.8) |
| WF-06 Alert | ALERT (4.4) |
| WF-07 Tin tức | NEWS_ARTICLE (4.12) |
| WF-08 Cộng đồng | FORUM_POST (4.10), POST_REPORT (4.11), USER (4.1, khi BAN_USER) |
