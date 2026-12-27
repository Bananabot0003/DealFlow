from flask import Flask, jsonify


def create_app():
    app = Flask(__name__)

    @app.get("/api/health")
    def health():
        return jsonify(status="ok", app="DealFlow")

    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=5555, debug=True)
