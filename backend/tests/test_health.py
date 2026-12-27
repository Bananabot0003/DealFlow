from app import create_app


def test_health():
    app = create_app()
    app.config["TESTING"] = True
    response = app.test_client().get("/api/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok", "app": "DealFlow"}


def test_missing_route():
    app = create_app()
    assert app.test_client().get("/api/missing").status_code == 404
