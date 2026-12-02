"""Create an admin account from the command line.

    python -m scripts.create_admin --name "Jane Admin" --email jane@gym.com

The password is asked for interactively (or taken from --password).
"""

import argparse
import getpass
import sys

from sqlmodel import Session

from bootstrap import build_user_service
from database import database
from exceptions import AppError
from models.enums import UserRole


def main() -> int:
    parser = argparse.ArgumentParser(description="Create an admin account")
    parser.add_argument("--name", required=True)
    parser.add_argument("--email", required=True)
    parser.add_argument("--password")
    args = parser.parse_args()

    password = args.password or getpass.getpass("Password: ")

    database.create_tables()

    with Session(database.engine) as session:
        service = build_user_service(session)

        try:
            user = service.create_account(
                args.name,
                args.email,
                password,
                UserRole.ADMIN
            )
        except AppError as error:
            print(f"Error: {error.detail}", file=sys.stderr)
            return 1

    print(f"Admin created: {user.email} (id {user.id})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
