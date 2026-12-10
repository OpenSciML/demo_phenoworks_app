"""Small Gradio client for uploading an image to a PhenoWorks dataset."""

from __future__ import annotations

import mimetypes
import os
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import gradio as gr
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
def phenoworks_user() -> Iterator[PhenoWorksClient]:
    """Yield a client acting for the configured PhenoWorks user."""
    base_url = os.environ["PHENOWORKS_URL"]
    application_key = os.environ["PHENOWORKS_APPLICATION_SECRET"]
    user_email = os.environ["PHENOWORKS_USER_EMAIL"]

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


def _choices(records: list[dict[str, Any]]) -> list[tuple[str, int]]:
    """Convert PhenoWorks records into labeled Gradio dropdown choices."""
    return [(str(record["name"]), int(record["id"])) for record in records]


def load_projects() -> tuple[gr.Dropdown, gr.Dropdown, gr.Dropdown, str]:
    """Populate the first dropdown when the app opens."""
    try:
        with phenoworks_user() as user:
            choices = _choices(user.projects.list())
        message = f"Found {len(choices)} project(s)." if choices else "No projects are available."
        return (
            gr.Dropdown(choices=choices, value=None, interactive=bool(choices)),
            gr.Dropdown(choices=[], value=None, interactive=False),
            gr.Dropdown(choices=[], value=None, interactive=False),
            message,
        )
    except Exception as exc:
        return (
            gr.Dropdown(choices=[], value=None, interactive=False),
            gr.Dropdown(choices=[], value=None, interactive=False),
            gr.Dropdown(choices=[], value=None, interactive=False),
            f"Could not load projects: {exc}",
        )


def load_studies(project_id: int | None) -> tuple[gr.Dropdown, gr.Dropdown, str]:
    """Populate studies belonging to the selected project."""
    if project_id is None:
        return (
            gr.Dropdown(choices=[], value=None, interactive=False),
            gr.Dropdown(choices=[], value=None, interactive=False),
            "Select a project.",
        )

    try:
        with phenoworks_user() as user:
            choices = _choices(user.studies.list(project_id=int(project_id)))
        message = f"Found {len(choices)} study/studies." if choices else "No studies are available."
        return (
            gr.Dropdown(choices=choices, value=None, interactive=bool(choices)),
            gr.Dropdown(choices=[], value=None, interactive=False),
            message,
        )
    except Exception as exc:
        return (
            gr.Dropdown(choices=[], value=None, interactive=False),
            gr.Dropdown(choices=[], value=None, interactive=False),
            f"Could not load studies: {exc}",
        )


def load_datasets(study_id: int | None) -> tuple[gr.Dropdown, str]:
    """Populate datasets belonging to the selected study."""
    if study_id is None:
        return gr.Dropdown(choices=[], value=None, interactive=False), "Select a study."

    try:
        with phenoworks_user() as user:
            choices = _choices(user.datasets.list(study_id=int(study_id)))
        message = f"Found {len(choices)} dataset(s)." if choices else "No datasets are available."
        return gr.Dropdown(choices=choices, value=None, interactive=bool(choices)), message
    except Exception as exc:
        return (
            gr.Dropdown(choices=[], value=None, interactive=False),
            f"Could not load datasets: {exc}",
        )


def upload_image(
    dataset_id: int | None,
    image_path: str | None,
    progress: gr.Progress = gr.Progress(),
) -> str:
    """Upload one RGB image and report server-committed transfer progress.

    Args:
        dataset_id: Destination PhenoWorks dataset identifier.
        image_path: Local path supplied by the Gradio file input.
        progress: Gradio progress reporter injected for the active request.

    Returns:
        Human-readable upload result for the status panel.
    """
    if dataset_id is None:
        return "Select a dataset before uploading."
    if not image_path:
        return "Choose an image to upload."

    source = Path(image_path)
    content_type = mimetypes.guess_type(source.name)[0] or ""
    if not content_type.startswith("image/"):
        return "The selected file does not appear to be an image."

    try:
        progress(0, desc="Preparing upload…")

        def report_progress(transferred: int, total: int) -> None:
            """Publish the latest server-committed byte offset to Gradio.

            Args:
                transferred: Bytes committed by the resumable upload server.
                total: Total bytes expected for this file.
            """
            progress((transferred, total), desc=f"Uploading {source.name}", unit="bytes")

        with phenoworks_user() as user:
            result = user.upload_dataset_file(
                int(dataset_id),
                source,
                data_product="image",
                modality="rgb",
                progress=report_progress,
            )
        progress(1, desc="Upload complete")
        uploaded = result.get("file", result) if isinstance(result, dict) else {}
        name = uploaded.get("name", source.name) if isinstance(uploaded, dict) else source.name
        return f"Uploaded {name} successfully."
    except Exception as exc:
        return f"Upload failed: {exc}"


def build_app() -> gr.Blocks:
    """Build the PhenoWorks image-upload interface."""
    with gr.Blocks(title="PhenoWorks Image Upload") as app:
        gr.Markdown("# Upload an image to PhenoWorks")
        gr.Markdown("Choose a project, study, and dataset, then select an RGB image.")

        project = gr.Dropdown(label="Project", choices=[], interactive=False)
        study = gr.Dropdown(label="Study", choices=[], interactive=False)
        dataset = gr.Dropdown(label="Dataset", choices=[], interactive=False)
        image = gr.File(label="Image", file_types=["image"], type="filepath")
        upload = gr.Button("Upload image", variant="primary")
        status = gr.Markdown("Connecting to PhenoWorks…")

        app.load(
            load_projects,
            outputs=[project, study, dataset, status],
        )
        project.change(
            load_studies,
            inputs=project,
            outputs=[study, dataset, status],
        )
        study.change(
            load_datasets,
            inputs=study,
            outputs=[dataset, status],
        )
        upload.click(
            upload_image,
            inputs=[dataset, image],
            outputs=status,
        )

    return app


def main() -> None:
    """Launch the Gradio application."""
    build_app().queue().launch()


if __name__ == "__main__":
    main()
