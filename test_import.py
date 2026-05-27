"""
Kiểm tra môi trường: chạy `python test_import.py`.
Nếu in ra "ALL OK" nghĩa là requirements.txt đã cài đủ và judge.proto parse được.
"""
import importlib

print("Python:", __import__("sys").version.split()[0])

ok = True
for mod in ("requests", "grpc", "grpc_tools"):   # grpc_tools = gói grpcio-tools
    try:
        importlib.import_module(mod)
        print(f"[ OK ] import {mod}")
    except ImportError as e:
        ok = False
        print(f"[FAIL] import {mod} -> {e}  (chạy: pip install -r requirements.txt)")

# stdlib — luôn có sẵn, kiểm tra cho chắc
for mod in ("json", "math", "re"):
    importlib.import_module(mod)
    print(f"[ OK ] import {mod} (stdlib)")

# Thử parse judge.proto lúc runtime (cần grpcio-tools)
try:
    import grpc
    pb2, pb2_grpc = grpc.protos_and_services("judge.proto")
    assert pb2.TypedJudgeRequest and pb2_grpc.TypedJudgeServiceStub
    assert pb2.JudgeRequest and pb2_grpc.JudgeServiceStub
    print("[ OK ] grpc.protos_and_services('judge.proto')")
except Exception as e:
    ok = False
    print(f"[FAIL] parse judge.proto -> {e!r}")

print("ALL OK" if ok else "CO LOI -> xem cac dong [FAIL] o tren")
