
from datetime import datetime

from app import db


class Site(db.Model):
    __tablename__ = "sites"

    id = db.Column(db.Integer, primary_key=True)
    url = db.Column(db.String(255), nullable=False)
    is_active = db.Column(db.Boolean, default=True)

    checks = db.relationship(
        "CheckResult",
        backref="site",
        lazy=True,
        cascade="all, delete-orphan",
    )


class CheckResult(db.Model):
    __tablename__ = "check_results"

    id = db.Column(db.Integer, primary_key=True)
    site_id = db.Column(
        db.Integer,
        db.ForeignKey("sites.id"),
        nullable=False,
    )
    status_code = db.Column(db.Integer, nullable=True)
    response_time = db.Column(db.Float, nullable=True)
    is_up = db.Column(db.Boolean, nullable=False)
    checked_at = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow,
    )
