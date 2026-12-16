import io
import os
import pathlib
import shutil
import tempfile
import uuid
import zipfile

import pytest

TMP = tempfile.mkdtemp(prefix="transitiq_test_")
os.environ["DATABASE_URL"] = f"sqlite:///{pathlib.Path(TMP, 'test.db').as_posix()}"
os.environ["GEOCODING_ONLINE"] = "false"
os.environ["UPLOAD_DIR"] = str(pathlib.Path(TMP, "uploads"))
os.environ["JWT_SECRET"] = "test-secret-key"
os.environ["LLM_API_KEY"] = ""
os.environ["SEED_DEMO_DATA"] = "true"

from fastapi.testclient import TestClient  # noqa: E402

from app.config import settings  # noqa: E402
from app.database import engine  # noqa: E402
from app.main import app  # noqa: E402

ADMIN_EMAIL = settings.ADMIN_EMAIL
ADMIN_PASSWORD = settings.ADMIN_PASSWORD


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c
    engine.dispose()
    shutil.rmtree(TMP, ignore_errors=True)


def auth_header(token):
    return {"Authorization": f"Bearer {token}"}


def admin_token(client):
    r = client.post("/api/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD})
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


def new_user(client, name="Test User"):
    email = f"user-{uuid.uuid4().hex[:8]}@example.com"
    r = client.post("/api/auth/register", json={"name": name, "email": email, "password": "Passw0rd!23"})
    assert r.status_code == 201, r.text
    data = r.json()
    return {**data, "email": email}


PLACES = {
    "bengaluru": {"name": "Bengaluru", "lat": 12.9716, "lon": 77.5946},
    "mysuru": {"name": "Mysuru", "lat": 12.2958, "lon": 76.6394},
    "majestic": {"name": "Majestic", "lat": 12.9775, "lon": 77.5720},
    "whitefield": {"name": "Whitefield", "lat": 12.9900, "lon": 77.7580},
    "palace": {"name": "Mysuru Palace", "lat": 12.3052, "lon": 76.6551},
    "chamundi": {"name": "Chamundi Hills", "lat": 12.2720, "lon": 76.6700},
    "mangaluru": {"name": "Mangaluru", "lat": 12.9141, "lon": 74.8560},
}


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["database"] == "ok"
    assert client.get("/").status_code == 200
    assert client.get("/docs").status_code == 200


def test_register_login_me(client):
    email = f"reg-{uuid.uuid4().hex[:8]}@example.com"
    r = client.post("/api/auth/register", json={"name": "Asha Rao", "email": email, "password": "Passw0rd!23"})
    assert r.status_code == 201
    body = r.json()
    assert body["access_token"]
    assert body["user"]["role"] == "user"
    assert body["user"]["preferences"]["language"] == "en"

    dup = client.post("/api/auth/register", json={"name": "Asha Rao", "email": email, "password": "Passw0rd!23"})
    assert dup.status_code == 409

    weak = client.post("/api/auth/register", json={"name": "Weak", "email": "weak@example.com", "password": "short"})
    assert weak.status_code == 422

    bad_email = client.post("/api/auth/register", json={"name": "Bad", "email": "not-an-email", "password": "Passw0rd!23"})
    assert bad_email.status_code == 422

    wrong = client.post("/api/auth/login", json={"email": email, "password": "WrongPass!1"})
    assert wrong.status_code == 401

    ok = client.post("/api/auth/login", json={"email": email, "password": "Passw0rd!23"})
    assert ok.status_code == 200
    token = ok.json()["access_token"]

    me = client.get("/api/auth/me", headers=auth_header(token))
    assert me.status_code == 200
    assert me.json()["user"]["email"] == email

    upd = client.put("/api/auth/me", headers=auth_header(token), json={"name": "Asha R."})
    assert upd.status_code == 200 and upd.json()["user"]["name"] == "Asha R."

    assert client.get("/api/auth/me").status_code == 401


def test_location_search_local_and_native(client):
    r = client.get("/api/locations/search", params={"q": "Bengaluru"})
    assert r.status_code == 200
    results = r.json()["results"]
    assert any("Bengaluru" in x["name"] for x in results)
    assert all("lat" in x and "lon" in x for x in results)
    assert r.json()["online"] is False  # disabled for tests

    kn = client.get("/api/locations/search", params={"q": "ಮೈಸೂರು"})
    assert kn.status_code == 200
    assert any("Mysuru" in x["name"] or "Mysuru" in x["city"] for x in kn.json()["results"])

    short = client.get("/api/locations/search", params={"q": "Mang"})
    assert any("Mangaluru" in x["name"] for x in short.json()["results"])

    rev = client.get("/api/locations/reverse", params={"lat": 12.30, "lon": 76.64})
    assert rev.status_code == 200 and rev.json()["name"]

    pop = client.get("/api/locations/popular")
    assert pop.status_code == 200 and len(pop.json()["items"]) >= 4

    bad = client.get("/api/locations/search", params={"q": ""})
    assert bad.status_code == 422


def test_plan_journey_basic(client):
    r = client.post("/api/journeys/plan", json={
        "source": PLACES["bengaluru"], "destination": PLACES["mysuru"],
        "depart_at": "2026-12-16T09:00",
        "preferences": {"modes": ["bus", "city_bus", "metro", "train"], "max_walking_m": 3000, "max_transfers": 3},
    })
    assert r.status_code == 200, r.text
    body = r.json()
    routes = body["routes"]
    assert len(routes) >= 1
    assert body["search_id"]
    for route in routes:
        m = route["metrics"]
        assert m["duration_min"] > 0
        assert m["fare"] > 0
        assert m["transfers"] >= 0
        assert route["legs"] and route["steps"]
        assert route["data_source"]
        assert "Demo" in route["data_source"]
        assert route["last_updated"]
        assert route["accessibility"]["status"] in {"verified_accessible", "verified_inaccessible", "user_reported", "unknown"}
        assert route["estimate"]["data_type"] == "estimated"
        assert route["badges"], "each route should explain why it is recommended"
        assert m["arrive"] > m["depart"]
        ride_legs = [leg for leg in route["legs"] if leg["type"] == "ride"]
        assert m["transfers"] == max(0, len(ride_legs) - 1)
        expected_fare = sum(leg["fare"] for leg in ride_legs)
        assert m["fare"] == expected_fare
        for leg in route["legs"]:
            assert leg["depart"] and leg["arrive"]
    # first route carries the best overall badge
    assert "best_overall" in routes[0]["badges"]


def test_plan_same_place_and_no_data(client):
    same = client.post("/api/journeys/plan", json={"source": PLACES["bengaluru"], "destination": PLACES["bengaluru"]})
    assert same.status_code == 200
    assert same.json()["routes"] == [] and same.json()["message_code"] == "same_place"

    remote = client.post("/api/journeys/plan", json={
        "source": {"name": "Remote village", "lat": 14.5, "lon": 77.5},
        "destination": PLACES["mysuru"],
    })
    assert remote.status_code == 200
    data = remote.json()
    assert data["routes"] == []
    assert data["message_code"] == "no_nearby_stop"
    assert "nearest stop" in data["message"].lower()

    invalid = client.post("/api/journeys/plan", json={"source": {"name": "X", "lat": 0, "lon": 0}, "destination": PLACES["mysuru"]})
    assert invalid.status_code == 422


def test_plan_constraints(client):
    # Step-free: verified inaccessible stop (Chamundi Hills) must never appear
    r = client.post("/api/journeys/plan", json={
        "source": PLACES["palace"], "destination": PLACES["chamundi"],
        "preferences": {"step_free": True, "wheelchair": True, "max_walking_m": 3000},
    })
    data = r.json()
    for route in data["routes"]:
        assert route["accessibility"]["status"] != "verified_inaccessible"
        for leg in route["legs"]:
            if leg["type"] == "ride":
                assert leg["accessibility"] != "verified_inaccessible"
    # Normal journey shows the inaccessible status honestly
    normal = client.post("/api/journeys/plan", json={"source": PLACES["palace"], "destination": PLACES["chamundi"]}).json()
    assert normal["routes"]
    assert normal["routes"][0]["accessibility"]["status"] == "verified_inaccessible"

    # Strict verified access: only verified_accessible vehicle legs allowed
    strict = client.post("/api/journeys/plan", json={
        "source": PLACES["majestic"], "destination": PLACES["whitefield"],
        "preferences": {"require_verified_accessible": True, "step_free": True, "modes": ["metro", "city_bus"]},
    }).json()
    assert strict["routes"], strict.get("message")
    for route in strict["routes"]:
        assert route["accessibility"]["status"] == "verified_accessible"
        for leg in route["legs"]:
            if leg["type"] == "ride":
                assert leg["accessibility"] == "verified_accessible"
    assert any(leg.get("mode") == "metro" for route in strict["routes"] for leg in route["legs"])

    # Budget constraint
    budget = client.post("/api/journeys/plan", json={
        "source": PLACES["bengaluru"], "destination": PLACES["mysuru"],
        "preferences": {"budget": 100},
    }).json()
    assert budget["routes"] == [] or all(rt["metrics"]["fare"] <= 100 for rt in budget["routes"])

    # Max transfers 0
    no_transfer = client.post("/api/journeys/plan", json={
        "source": PLACES["bengaluru"], "destination": PLACES["mangaluru"],
        "preferences": {"max_transfers": 0},
    }).json()
    assert no_transfer["routes"]
    for route in no_transfer["routes"]:
        assert route["metrics"]["transfers"] == 0

    # Mode restriction: train only between Majestic and Whitefield is impossible
    trains = client.post("/api/journeys/plan", json={
        "source": PLACES["majestic"], "destination": PLACES["whitefield"],
        "preferences": {"modes": ["train"]},
    }).json()
    assert trains["routes"] == [] or all(rt["modes"] == ["train"] or rt["modes"] == ["walking"] for rt in trains["routes"])
    for route in trains["routes"]:
        for leg in route["legs"]:
            if leg["type"] == "ride":
                assert leg["mode"] == "train"


def test_preferences_favourites(client):
    user = new_user(client)
    token = user["access_token"]
    assert client.get("/api/preferences").status_code == 401
    r = client.get("/api/preferences", headers=auth_header(token))
    assert r.status_code == 200 and r.json()["language"] == "en"

    upd = client.put("/api/preferences", headers=auth_header(token), json={
        "language": "kn", "theme": "dark", "step_free": True, "max_walking_m": 1500,
        "max_transfers": 1, "preferred_modes": ["metro", "bus"], "text_scale": 1.2,
    })
    assert upd.status_code == 200
    prefs = client.get("/api/preferences", headers=auth_header(token)).json()
    assert prefs["language"] == "kn" and prefs["theme"] == "dark"
    assert prefs["step_free"] is True and prefs["max_walking_m"] == 1500
    assert prefs["preferred_modes"] == ["metro", "bus"]

    bad = client.put("/api/preferences", headers=auth_header(token), json={"language": "xx"})
    assert bad.status_code == 422
    bad2 = client.put("/api/preferences", headers=auth_header(token), json={"max_transfers": 99})
    assert bad2.status_code == 422

    fav = client.post("/api/favourites", headers=auth_header(token), json={"name": "Mysuru Palace", "lat": 12.3052, "lon": 76.6551})
    assert fav.status_code == 201
    fav_id = fav.json()["id"]
    fav_dup = client.post("/api/favourites", headers=auth_header(token), json={"name": "Mysuru Palace", "lat": 12.3052, "lon": 76.6551})
    assert fav_dup.json()["id"] == fav_id
    assert len(client.get("/api/favourites", headers=auth_header(token)).json()["items"]) == 1
    other = new_user(client)
    assert client.delete(f"/api/favourites/{fav_id}", headers=auth_header(other["access_token"])).status_code == 404
    assert client.delete(f"/api/favourites/{fav_id}", headers=auth_header(token)).status_code == 200


def test_saved_journeys_history_notifications(client):
    user = new_user(client)
    token = user["access_token"]
    assert client.get("/api/saved-journeys").status_code == 401
    plan = client.post("/api/journeys/plan", headers=auth_header(token), json={
        "source": PLACES["bengaluru"], "destination": PLACES["mysuru"], "depart_at": "2026-12-16T09:00",
    }).json()
    route = plan["routes"][0]

    saved = client.post("/api/saved-journeys", headers=auth_header(token), json={
        "source": PLACES["bengaluru"], "destination": PLACES["mysuru"], "route": route,
    })
    assert saved.status_code == 201
    saved_id = saved.json()["id"]
    listing = client.get("/api/saved-journeys", headers=auth_header(token)).json()["items"]
    assert len(listing) == 1 and listing[0]["route"]["metrics"]["duration_min"] == route["metrics"]["duration_min"]

    history = client.get("/api/history", headers=auth_header(token)).json()["items"]
    assert history and history[0]["destination"]["name"] == "Mysuru"

    notes = client.get("/api/notifications", headers=auth_header(token)).json()
    assert notes["unread_count"] >= 2  # welcome + journey saved
    first = notes["items"][0]["id"]
    assert client.post(f"/api/notifications/{first}/read", headers=auth_header(token)).status_code == 200
    assert client.post("/api/notifications/read-all", headers=auth_header(token)).status_code == 200
    assert client.get("/api/notifications", headers=auth_header(token)).json()["unread_count"] == 0
    other = new_user(client)
    assert client.post(f"/api/notifications/{first}/read", headers=auth_header(other["access_token"])).status_code == 404
    assert client.delete(f"/api/saved-journeys/{saved_id}", headers=auth_header(other["access_token"])).status_code == 404
    assert client.delete(f"/api/saved-journeys/{saved_id}", headers=auth_header(token)).status_code == 200
    assert client.delete("/api/notifications", headers=auth_header(token)).status_code == 200
    assert client.get("/api/notifications", headers=auth_header(token)).json()["items"] == []
    assert client.delete("/api/history", headers=auth_header(token)).status_code == 200
    assert client.get("/api/history", headers=auth_header(token)).json()["items"] == []


def test_community_reports_flow(client):
    reporter = new_user(client, "Reporter")
    voter = new_user(client, "Voter")
    admin = admin_token(client)

    bad = client.post("/api/reports", data={"category": "alien_invasion", "description": "Something happened here", "location_name": "Majestic"})
    assert bad.status_code == 400
    bad2 = client.post("/api/reports", data={"category": "broken_lift", "description": "x", "location_name": "Majestic"})
    assert bad2.status_code == 400

    created = client.post("/api/reports", headers=auth_header(reporter["access_token"]), data={
        "category": "broken_lift", "description": "Lift near platform 1 is not working.",
        "location_name": "Majestic Metro Station", "lat": "12.9775", "lon": "77.5715",
    })
    assert created.status_code == 201, created.text
    rep = created.json()
    assert rep["status"] == "pending"
    assert rep["verified"] is False
    assert "not verified" in rep["verification_label"].lower()
    rid = rep["id"]

    # image upload
    png = b"\x89PNG\r\n\x1a\n" + b"0" * 64
    with_img = client.post("/api/reports", headers=auth_header(reporter["access_token"]), data={
        "category": "obstacles", "description": "Scooter parked across the ramp.",
        "location_name": "Mysuru Palace",
    }, files={"image": ("photo.png", png, "image/png")})
    assert with_img.status_code == 201 and with_img.json()["image_url"].startswith("/uploads/")
    bad_img = client.post("/api/reports", data={
        "category": "obstacles", "description": "Bad file upload test.",
        "location_name": "Mysuru Palace",
    }, files={"image": ("evil.exe", b"MZ", "application/octet-stream")})
    assert bad_img.status_code == 400

    # vote: unauthenticated rejected, owner rejected, other user works
    assert client.post(f"/api/reports/{rid}/vote", json={"vote": "confirm"}).status_code == 401
    own = client.post(f"/api/reports/{rid}/vote", headers=auth_header(reporter["access_token"]), json={"vote": "confirm"})
    assert own.status_code == 400
    v1 = client.post(f"/api/reports/{rid}/vote", headers=auth_header(voter["access_token"]), json={"vote": "confirm"})
    assert v1.status_code == 200 and v1.json()["confirm_count"] == 1 and v1.json()["my_vote"] == "confirm"
    v2 = client.post(f"/api/reports/{rid}/vote", headers=auth_header(voter["access_token"]), json={"vote": "disagree"})
    assert v2.json()["confirm_count"] == 0 and v2.json()["disagree_count"] == 1
    v3 = client.post(f"/api/reports/{rid}/vote", headers=auth_header(voter["access_token"]), json={"vote": "disagree"})
    assert v3.json()["disagree_count"] == 0 and v3.json()["my_vote"] is None

    flag = client.post(f"/api/reports/{rid}/flag", headers=auth_header(voter["access_token"]))
    assert flag.status_code == 200 and flag.json()["flag_count"] == 1
    client.post(f"/api/reports/{rid}/flag", headers=auth_header(voter["access_token"]))
    assert client.get("/api/reports", params={"category": "broken_lift"}).json()["items"][0]["flag_count"] == 1

    # admin-only moderation
    assert client.patch(f"/api/admin/reports/{rid}/status", headers=auth_header(voter["access_token"]), json={"status": "verified"}).status_code == 403
    assert client.get("/api/admin/reports").status_code == 401
    verified = client.patch(f"/api/admin/reports/{rid}/status", headers=auth_header(admin), json={"status": "verified"})
    assert verified.status_code == 200
    body = verified.json()
    assert body["status"] == "verified" and body["verified"] is True
    assert body["alert_created"] is not None
    alerts = client.get("/api/alerts").json()["items"]
    assert any(a["source_type"] == "community_verified" and a["stop_id"] == "metro-majestic" for a in alerts)
    # reporter got a notification
    notes = client.get("/api/notifications", headers=auth_header(reporter["access_token"])).json()["items"]
    assert any("report" in n["title"].lower() for n in notes)

    listed = client.get("/api/reports").json()
    assert listed["total"] >= 4
    mine = [x for x in listed["items"] if x["id"] == rid][0]
    assert mine["verified"] is True


def test_admin_stats_and_errors(client):
    admin = admin_token(client)
    assert client.get("/api/admin/stats").status_code == 401
    normal = new_user(client)
    assert client.get("/api/admin/stats", headers=auth_header(normal["access_token"])).status_code == 403

    r = client.get("/api/admin/stats", headers=auth_header(admin))
    assert r.status_code == 200
    stats = r.json()
    assert stats["users"]["total"] >= 3
    assert stats["journeys"]["searches_total"] >= 1
    assert stats["reports"]["total"] >= 3
    assert stats["reports"]["verified"] >= 1
    assert stats["accessibility_quality"]["stops_total"] >= 200
    assert stats["transport_feeds"]["realtime_connected"] is False
    assert stats["transport_feeds"]["network"]["stops"] >= 200
    assert stats["system_health"]["status"] == "ok"
    assert stats["system_health"]["assistant_provider"] == "rule_based_fallback"
    assert "DEMO SAMPLE" in stats["demo_data_notice"].upper()

    users = client.get("/api/admin/users", headers=auth_header(admin)).json()
    assert users["total"] >= 3 and all("password" not in u for u in users["items"])

    client.get("/api/does-not-exist")
    errors = client.get("/api/admin/errors", headers=auth_header(admin)).json()
    assert errors["total"] >= 1


def test_assistant_rule_based(client):
    r = client.post("/api/assistant/chat", json={"message": "Find a route from Bengaluru to Mysuru with minimum walking", "language": "en"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["intent"] == "plan"
    assert body["provider"] == "rule_based"
    assert body["context"]["source"]["name"] == "Bengaluru"
    assert body["context"]["destination"]["name"] == "Mysuru"
    assert len(body["routes"]) >= 1
    assert "Mysuru" in body["reply"]
    assert body["plan"]["routes"]

    kn = client.post("/api/assistant/chat", json={
        "message": "ಬೆಂಗಳೂರು ಮೆಜೆಸ್ಟಿಕ್‌ನಿಂದ ಮೈಸೂರು ಅರಮನೆಗೆ ಹೋಗುವ ಮಾರ್ಗ ತೋರಿಸಿ.",
        "language": "kn",
    }).json()
    assert kn["language"] == "kn"
    assert kn["context"]["source"]["name"] == "Majestic (Kempegowda Bus Station)"
    assert kn["context"]["destination"]["name"] == "Mysuru Palace"
    assert kn["intent"] == "plan"
    assert "ಮಾರ್ಗ" in kn["reply"] or "ಡೆಮೊ" in kn["reply"]

    hi = client.post("/api/assistant/chat", json={"message": "मुझे बेंगलुरु से मैसूर जाने का रास्ता बताइए।", "language": "hi"}).json()
    assert hi["context"]["destination"]["name"] == "Mysuru"
    assert hi["intent"] == "plan"

    wheelchair = client.post("/api/assistant/chat", json={
        "message": "Wheelchair accessible route from Mysuru Palace to Chamundi Hills", "language": "en",
    }).json()
    assert wheelchair["intent"] == "plan"
    for route in wheelchair["routes"]:
        assert route["accessibility"]["status"] != "verified_inaccessible"

    # Multi-turn context
    first = client.post("/api/assistant/chat", json={"message": "Mysuru", "language": "en"}).json()
    assert first["intent"] == "ask_dest"
    second = client.post("/api/assistant/chat", json={
        "message": "Mangaluru", "language": "en", "context": first["context"],
    }).json()
    assert second["intent"] == "plan"
    assert second["context"]["destination"]["name"] == "Mangaluru"

    delay = client.post("/api/assistant/chat", json={"message": "Is there a delay?", "language": "en"}).json()
    assert delay["intent"] == "delay"
    assert "cannot verify live delays" in delay["reply"].lower()

    greet = client.post("/api/assistant/chat", json={"message": "Hello", "language": "en"}).json()
    assert greet["intent"] == "greet"


def test_disruption_recovery(client):
    plan = client.post("/api/journeys/plan", json={
        "source": PLACES["bengaluru"], "destination": PLACES["mysuru"], "depart_at": "2026-12-16T09:00",
    }).json()
    route = plan["routes"][0]
    r = client.post("/api/journeys/recover", json={"route": route, "depart_at": "2026-12-16T09:00", "preferences": {}})
    assert r.status_code == 200
    body = r.json()
    assert body["verified_live"] is False
    assert "demo" in body["note"].lower()
    assert body["alternatives"]
    assert client.post("/api/journeys/recover", json={"route": {"source": {}}}).status_code == 400


def _make_gtfs_zip() -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("stops.txt", "stop_id,stop_name,stop_lat,stop_lon\nA,GTFS Test Stop Alpha,12.9716,77.5946\nB,GTFS Test Stop Beta,12.9500,77.5900\nC,GTFS Test Stop Gamma,12.9250,77.5850\n")
        zf.writestr("routes.txt", "route_id,route_short_name,route_long_name,route_type\nR1,101,Test City Route,bus\nR2,202,Test Rail,train\n")
        zf.writestr("trips.txt", "route_id,service_id,trip_id\nR1,S1,T1\nR2,S1,T2\n")
        zf.writestr("stop_times.txt", "trip_id,arrival_time,departure_time,stop_id,stop_sequence\nT1,09:00:00,09:00:00,A,1\nT1,09:10:00,09:10:00,B,2\nT1,09:20:00,09:20:00,C,3\nT2,10:00:00,10:00:00,A,1\nT2,10:20:00,10:20:00,C,2\n")
        zf.writestr("calendar.txt", "service_id,monday,tuesday,wednesday,thursday,friday,saturday,sunday,start_date,end_date\nS1,1,1,1,1,1,1,1,20260101,20261231\n")
        zf.writestr("calendar_dates.txt", "service_id,date,exception_type\nS1,20261225,2\n")
    return buf.getvalue()


def test_gtfs_import_admin_only(client):
    data = _make_gtfs_zip()
    normal = new_user(client)
    files = {"file": ("feed.zip", data, "application/zip")}
    assert client.post("/api/admin/gtfs/import", files=files).status_code == 401
    assert client.post("/api/admin/gtfs/import", headers=auth_header(normal["access_token"]), files=files).status_code == 403

    admin = admin_token(client)
    r = client.post("/api/admin/gtfs/import", headers=auth_header(admin), files={"file": ("feed.zip", data, "application/zip")})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["stops_imported"] == 3
    assert body["routes_imported"] == 2
    assert body["calendar_rows"] == 1 and body["calendar_dates_rows"] == 1
    assert "Realtime" in body["message"] or "Realtime" in body["message"].replace("-", "")

    imports = client.get("/api/admin/gtfs/imports", headers=auth_header(admin)).json()["items"]
    assert imports and imports[0]["filename"] == "feed.zip"

    # Imported stops are searchable and marked unverified
    found = client.get("/api/locations/search", params={"q": "GTFS Test Stop"}).json()["results"]
    assert any("GTFS Test Stop Alpha" in x["name"] for x in found)
    assert client.post("/api/admin/gtfs/import", headers=auth_header(admin), files={"file": ("bad.zip", b"not a zip", "application/zip")}).status_code == 400
    bad_zip = io.BytesIO()
    with zipfile.ZipFile(bad_zip, "w") as zf:
        zf.writestr("stops.txt", "stop_id,stop_name,stop_lat,stop_lon\n")
    assert client.post("/api/admin/gtfs/import", headers=auth_header(admin), files={"file": ("empty.zip", bad_zip.getvalue(), "application/zip")}).status_code == 400
