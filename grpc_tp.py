"""
gRPC client template — BTL SOA
Server : 36.50.135.242:2240   |   Student: B22DCCN693   |   proto: judge.proto

Chỉ có 2 LOẠI bài:
  (A) STRING-based -> JudgeService.Request/Submit            (data là chuỗi)
  (B) TYPED        -> TypedJudgeService.RequestTyped/SubmitTyped (proto message)

Cách dùng cho mỗi đề:
  1. Đổi QUESTION_ALIAS cho đúng đề bài.
  2. Đặt MODE = "A" (string) hoặc "B" (typed).
  3. Loại A: chọn SOLVER trong {sv_sum, sv_sort, sv_price} hoặc tự viết hàm.
     Loại B: KHÔNG cần chọn gì — client tự nhận diện theo oneof rồi dispatch.
  4. Chạy:  python grpc_tp.py
"""
import grpc, json, math, re

SERVER         = "36.50.135.242:2240"
SV             = "B22DCCN693"
QUESTION_ALIAS = "<alias>"   # <-- đổi theo đề
MODE           = "B"         # "A" = string-based, "B" = typed

pb2, pb2_grpc = grpc.protos_and_services("judge.proto")

# ───────────────────────────── LOẠI A: STRING ─────────────────────────────
def sv_sum(data):    # Q2111: "12,45,88,3" -> tổng các số nguyên
    return str(sum(int(x) for x in data.split(",")))

def sv_sort(data):   # Q2121: "banana,apple" -> sort alphabet, case-insensitive
    return ",".join(sorted(data.split(","), key=str.lower))

def sv_price(data):  # Q2131: JSON {price,taxRate,discount} -> finalPrice
    o = json.loads(data)
    fp = o["price"] * (1 + o["taxRate"] / 100) - o["discount"]
    return f"{fp:.2f}"

SOLVER = sv_sum      # <-- đổi solver theo đề loại A

def run_string():
    stub = pb2_grpc.JudgeServiceStub(grpc.insecure_channel(SERVER))
    r = stub.Request(pb2.JudgeRequest(student_code=SV, question_alias=QUESTION_ALIAS))
    print("request_id:", r.request_id, "| data:", r.data)
    answer = SOLVER(r.data)
    print("answer:", answer)
    res = stub.Submit(pb2.SubmitRequest(
        student_code=SV, question_alias=QUESTION_ALIAS,
        request_id=r.request_id, answer=answer))
    print(res.status, res.message)

# ───────────────────────────── LOẠI B: TYPED ──────────────────────────────
def h_transaction(d):  # Q2112 — đánh giá rủi ro giao dịch
    ids, total = [], 0.0
    for t in d.transactions:           # giữ đúng thứ tự input
        if t.amount >= 5000 or t.chargeback_count >= 2 \
                or (t.new_device and t.country != "VN"):
            ids.append(t.transaction_id)
            total += t.amount
    return pb2.TransactionRiskAnswer(
        high_risk_transaction_ids=ids,
        review_count=len(ids),
        total_high_risk_amount=round(total, 2))

def h_sensor(d):       # Q2113 — cửa sổ telemetry cảm biến
    vals = [x.value for x in d.readings]
    n = len(vals)
    s = sorted(vals)
    return pb2.SensorTelemetryAnswer(
        average=round(sum(vals) / n, 2),
        p95=round(s[math.ceil(n * 0.95) - 1], 2),
        anomaly_count=sum(1 for v in vals if v > d.threshold))

def h_text(d):         # Q2122 + Q2123 — phân nhánh theo d.mode
    entries = list(d.entries)
    if d.mode == "ticket_tags":                       # Q2122
        kws = ["account", "payment", "refund", "shipping"]
        counts = {k: sum(1 for e in entries if k in e.lower()) for k in kws}
        counts = {k: v for k, v in counts.items() if v > 0}  # chỉ keyword xuất hiện
        values = sorted(counts.keys())
    else:                                             # "severity_counts" — Q2123
        counts, first_code = {}, None
        for e in entries:
            toks = e.split()
            if toks and toks[0] in ("INFO", "WARN", "ERROR"):
                counts[toks[0]] = counts.get(toks[0], 0) + 1
            if first_code is None:                    # mã lỗi đầu tiên xuất hiện
                m = re.search(r"code=(\w+)", e)
                if m:
                    first_code = m.group(1)
        values = [first_code] if first_code else []
    return pb2.TextBatchAnswer(values=values, counts=counts)

def h_shipping(d):     # Q2132 — chọn báo giá vận chuyển
    best = None
    for q in d.quotes:
        if q.eta_days <= d.max_eta_days:
            fee = round(q.base_fee + d.weight_kg * q.per_kg_fee, 2)
            key = (fee, -q.reliability)               # phí nhỏ nhất; hòa -> reliability cao
            if best is None or key < best[0]:
                best = (key, q, fee)
    _, q, fee = best
    return pb2.ShippingQuoteAnswer(carrier=q.carrier, total_fee=fee, eta_days=q.eta_days)

def h_enrollment(d):   # Q2133 — điều kiện đăng ký học phần
    completed = set(d.completed_courses)
    missing = sorted(c for c in d.required_courses if c not in completed)
    gap = round(max(0.0, d.min_gpa - d.gpa), 2)
    return pb2.EnrollmentAnswer(
        eligible=(not missing and gap == 0),
        missing_courses=missing,
        gpa_gap=gap)

# oneof "data" field  ->  (oneof "answer" field, handler)
TYPED = {
    "transaction_risk_batch": ("transaction_risk_answer", h_transaction),
    "sensor_telemetry":       ("sensor_telemetry_answer", h_sensor),
    "text_batch":             ("text_batch_answer",       h_text),
    "shipping_quote":         ("shipping_quote_answer",   h_shipping),
    "enrollment":             ("enrollment_answer",       h_enrollment),
}

def run_typed():
    stub = pb2_grpc.TypedJudgeServiceStub(grpc.insecure_channel(SERVER))
    r = stub.RequestTyped(pb2.TypedJudgeRequest(
        student_code=SV, question_alias=QUESTION_ALIAS))
    field = r.WhichOneof("data")                  # tự nhận diện loại bài
    sub_field, handler = TYPED[field]
    print("request_id:", r.request_id, "| type:", field)
    ans = handler(getattr(r, field))
    print("answer:", ans)
    res = stub.SubmitTyped(pb2.TypedSubmitRequest(
        student_code=SV, question_alias=QUESTION_ALIAS,
        request_id=r.request_id, **{sub_field: ans}))
    print(res.status, res.message)

if __name__ == "__main__":
    (run_typed if MODE == "B" else run_string)()
