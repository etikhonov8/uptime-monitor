import time

from app import create_app
from monitor import check_all_sites

app = create_app()

while True:
    with app.app_context():
        try:
            results = check_all_sites()
            print(f"Worker: completed {len(results)} checks", flush=True)
        except Exception as error:
            print(f"Worker error: {error}", flush=True)

    time.sleep(60)