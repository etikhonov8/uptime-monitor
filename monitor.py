
import time
import requests

from app import db
from app.models import Site, CheckResult


def check_site(site):
    start_time = time.time()

    try:
        response = requests.get(site.url, timeout=10)
        response_time = time.time() - start_time

        result = CheckResult(
            site_id=site.id,
            status_code=response.status_code,
            response_time=response_time,
            is_up=response.status_code < 400,
        )

    except requests.RequestException:
        response_time = time.time() - start_time

        result = CheckResult(
            site_id=site.id,
            status_code=None,
            response_time=response_time,
            is_up=False,
        )

    db.session.add(result)
    db.session.commit()

    return result


def check_all_sites():
    sites = Site.query.filter_by(is_active=True).all()

    results = []

    for site in sites:
        result = check_site(site)

        results.append({
            "site": site.url,
            "is_up": result.is_up,
            "status_code": result.status_code,
            "response_time": result.response_time,
        })

    return results
