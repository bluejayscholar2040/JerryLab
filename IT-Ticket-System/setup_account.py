import json
import os
import secrets
from getpass import getpass
from pathlib import Path
from werkzeug.security import generate_password_hash


def main():
    path = Path(__file__).resolve().parent / "instance" / "credentials.json"
    path.parent.mkdir(mode=0o700, exist_ok=True)

    if path.exists():
        print("Technician account already configured.")
        return

    while True:
        password = getpass("Create password (12+ characters): ")
        confirm = getpass("Confirm password: ")

        if len(password) >= 12 and password == confirm:
            break

        print("Passwords must match and contain at least 12 characters.")

    credentials = {
        "username": "jerry",
        "password_hash": generate_password_hash(
            password, method="pbkdf2:sha256:600000"
        ),
        "secret_key": secrets.token_hex(32)
    }

    with os.fdopen(
        os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600),
        "w"
    ) as file:
        json.dump(credentials, file)

    print("Technician account created successfully.")


if __name__ == "__main__":
    main()
