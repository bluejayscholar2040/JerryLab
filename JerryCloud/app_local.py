import os
from pathlib import Path
import app as cloud

cloud.MOUNT = Path(__file__).resolve().parent
cloud.FOLDER = "JerryCloud-Local-Test"
cloud.CONFIG = cloud.MOUNT / "storage-local.json"

def local_identity():
    return f"local-test:{os.stat(cloud.MOUNT).st_dev}"

cloud.volume_uuid = local_identity

cloud.app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

cloud.PAGE = cloud.PAGE.replace(
    "Personal Cloud Storage v1.0",
    "Personal Cloud Storage v1.0 - Local Testing Mode"
).replace("50 MB", "5 MB")

if __name__ == "__main__":
    if not cloud.CONFIG.exists():
        cloud.setup_storage()

    response = cloud.app.test_client().get("/")
    print("Dashboard status:", response.status_code)
    assert response.status_code == 200

    cloud.app.run(host="127.0.0.1", port=8004)
