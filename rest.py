import requests
import hmac
import hashlib

URL = "http://36.50.135.242:2230/api/rest/header"
SV, Q = "B22DCCN693", "e108wdCw"

res = requests.get(URL, params={
    "studentCode":SV,
    "qCode":Q
}).json()

data = res["data"]
rid = res["requestId"]

tmp = data["nonce"] + ":"
for e in data["events"]:
    tmp += e
    tmp += "|"

tmp = str(tmp)
tmp = tmp[:-1]
tmp += ":" + SV

h_key = hmac.new(
    data["signingKey"].encode("utf-8"),
    tmp.encode("utf-8"),
    hashlib.sha256
).hexdigest()

final_res = requests.post(URL + "/submit", json={
    "studentCode":SV,
    "qCode":Q,
    "requestId":rid
}, headers={
    "X-Signature": h_key
})

print(final_res)
