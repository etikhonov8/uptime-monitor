
import os
from datetime import datetime, timedelta

from flask import Flask, request
from flask_sqlalchemy import SQLAlchemy
from version import VERSION

db = SQLAlchemy()


def create_app():
    app = Flask(__name__)

    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        raise RuntimeError("DATABASE_URL is not configured")

    app.config["SQLALCHEMY_DATABASE_URI"] = database_url.replace(
        "postgresql://", "postgresql+psycopg2://", 1
    )
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    db.init_app(app)

    from app import models

    @app.route("/")
    def index():
        return {"message": "Uptime Monitor is running"}

    @app.route("/health")
    def health():
        try:
            db.session.execute(db.text("SELECT 1"))
            return {
                "status": "ok",
                "version": VERSION,
            }, 200
        except Exception:
            return {
                "status": "error",
                "version": VERSION,
            }, 503

    @app.route("/sites", methods=["GET"])
    def get_sites():
        sites = models.Site.query.all()
        return {
            "sites": [
                {
                    "id": site.id,
                    "url": site.url,
                    "is_active": site.is_active,
                }
                for site in sites
            ]
        }

    @app.route("/sites", methods=["POST"])
    def add_site():
        data = request.get_json()

        if not data or not data.get("url"):
            return {"error": "URL is required"}, 400

        site = models.Site(url=data["url"])
        db.session.add(site)
        db.session.commit()

        return {
            "id": site.id,
            "url": site.url,
            "is_active": site.is_active,
        }, 201

    @app.route("/check", methods=["POST"])
    def run_checks():
        from monitor import check_all_sites

        results = check_all_sites()
        return {"results": results}

    @app.route("/sites/<int:site_id>/checks", methods=["GET"])
    def get_site_checks(site_id):
        site = db.session.get(models.Site, site_id)

        if site is None:
            return {"error": "Site not found"}, 404

        checks = (
            models.CheckResult.query
            .filter_by(site_id=site_id)
            .order_by(models.CheckResult.id.desc())
            .limit(10)
            .all()
        )

        return {
            "site": site.url,
            "checks": [
                {
                    "status_code": check.status_code,
                    "response_time": check.response_time,
                    "is_up": check.is_up,
                }
                for check in checks
            ],
        }

    @app.route("/sites/<int:site_id>", methods=["DELETE"])
    def delete_site(site_id):
        site = db.session.get(models.Site, site_id)

        if site is None:
            return {"error": "Site not found"}, 404

        db.session.delete(site)
        db.session.commit()

        return {"message": "Site deleted"}

    @app.route("/stats", methods=["GET"])
    def stats():
        since = datetime.utcnow() - timedelta(hours=24)

        sites = models.Site.query.filter_by(is_active=True).all()
        site_stats = []

        for site in sites:
            checks = (
                models.CheckResult.query
                .filter(
                    models.CheckResult.site_id == site.id,
                    models.CheckResult.checked_at >= since,
                )
                .order_by(models.CheckResult.id.desc())
                .all()
            )

            total = len(checks)
            successful = sum(1 for check in checks if check.is_up)
            response_times = [
                check.response_time
                for check in checks
                if check.response_time is not None
            ]

            site_stats.append({
                "site": site.url,
                "available_percent": round(
                    successful / total * 100, 2
                ) if total else 0,
                "average_response_ms": round(
                    sum(response_times) / len(response_times) * 1000, 2
                ) if response_times else None,
                "is_up": checks[0].is_up if checks else False,
                "checks_count": total,
            })

        return {
            "period": "24 hours",
            "sites": site_stats,
            "down_sites": sum(
                1 for site in site_stats if not site["is_up"]
            ),
        }

    with app.app_context():
        db.create_all()

    return app
