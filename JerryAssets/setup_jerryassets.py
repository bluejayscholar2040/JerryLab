import json
import os
import secrets
import getpass
from pathlib import Path
from werkzeug.security import generate_password_hash

import init_db
from maintenance import initialize as initialize_maintenance
from ticket_links import initialize as initialize_ticket_links

database = Path(__file__).with_name("assets.db")

initialize_maintenance(database)
initialize_ticket_links(database)

folder = Path.home() / ".config" / "jerryassets"
folder.mkdir(parents=True, exist_ok=True, mode=0o700)
path = folder / "auth.json"

if path.exists():
    print("Existing authentication configuration preserved.")
else:
    username = input("Username [admin]: ").strip() or "admin"
    password = getpass.getpass("Create password: ")
    confirm = getpass.getpass("Confirm password: ")

    if password != confirm or len(password) < 12:
        raise SystemExit("Passwords must match and contain at least 12 characters.")

    config = {
        "username": username,
        "password_hash": generate_password_hash(
            password, method="pbkdf2:sha256:600000"
        ),
        "secret": secrets.token_hex(32)
    }

    fd = os.open(
        str(path),
        os.O_WRONLY | os.O_CREAT | os.O_EXCL,
        0o600
    )

    with os.fdopen(fd, "w") as file:
        json.dump(config, file)

print("JerryAssets setup complete.")
