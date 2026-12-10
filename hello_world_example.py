
from __future__ import annotations
from contextlib import contextmanager
import os
from typing import Iterator

from dotenv import find_dotenv, load_dotenv
from phenoworks_sdk import PhenoWorksClient

load_dotenv(find_dotenv())

DELEGATED_SCOPES = [
    "projects:read",
    "experiments:read",
    "datasets:read",
    "files:upload",
]

@contextmanager
def phenoworks_user(user_email: str) -> Iterator[PhenoWorksClient]:
    base_url = os.environ["PHENOWORKS_URL"]
    application_key = os.environ["PHENOWORKS_APPLICATION_SECRET"]

    with PhenoWorksClient(
        base_url=base_url,
        integration_key=application_key,
    ) as application:
        delegation = application.integrations.delegate(
            user_email,
            scopes=DELEGATED_SCOPES,
        )

    with PhenoWorksClient(
        base_url=base_url,
        auth_token=delegation["access_token"],
    ) as user:
        yield user


if __name__ == '__main__':
    user_email = "phenoworks.tamu@gmail.com" # Replace with the email of the user you want to act as
    with phenoworks_user(user_email) as user:
        projects = user.projects.list()
        print(f"Found {len(projects)} project(s).")
        for project in projects:
            print(f"- {project['name']} (ID: {project['id']})")