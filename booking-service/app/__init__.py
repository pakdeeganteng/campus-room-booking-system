from flask import Flask, jsonify

from app.routes.bookings import bookings_bp


def create_app():
    app = Flask(__name__)

    app.register_blueprint(bookings_bp, url_prefix="/api/bookings")

    @app.get("/health")
    def health():
        return jsonify({
            "success": True,
            "service": "booking-service",
            "message": "Booking Service is running"
        }), 200

    return app
