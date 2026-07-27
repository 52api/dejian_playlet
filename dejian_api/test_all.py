import requests, json, time

for eid in ["3", "10", "30", "9999"]:
    try:
        r = requests.get(f"http://localhost:5002/?id=54013385&end_id={eid}", timeout=25)
        d = r.json()
        eps = len(d.get("episodes", []))
        name = d.get("name", "?")
        total = d.get("total", "?")
        print(f"end_id={eid:>4}: HTTP {r.status_code}, total={total}, eps={eps}, name={name[:25]}")
    except Exception as e:
        print(f"end_id={eid:>4}: ERROR {e}")

# Also test POST
print()
for method, kwargs in [("GET", {}), ("POST JSON", {"json": {"id": "54013385"}}), ("POST form", {"data": {"id": "54013385"}})]:
    try:
        r = requests.request("GET" if method == "GET" else "POST", "http://localhost:5002/", params={"id": "54013385"} if method == "GET" else None, timeout=25, **kwargs)
        eps = len(r.json().get("episodes", []))
        print(f"{method}: HTTP {r.status_code}, eps={eps}")
    except Exception as e:
        print(f"{method}: ERROR {e}")
