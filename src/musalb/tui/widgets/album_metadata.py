"""
The first tab of the TUI
"""

from pathlib import Path
from typing import TYPE_CHECKING

from textual import on, work
from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.message import Message
from textual.widgets import Button, Input, Label, Static

from musalb.commands.reformat import apply_metadata
from musalb.data.constants import INIT_METADATA_LABELS, KEY_COVER_INFO
from musalb.tui.widgets.cover_preview import CoverPreview

if TYPE_CHECKING:
    from musalb.tui.app import MusalbApp


class AlbumMetadata(Static):
    if TYPE_CHECKING:
        app: MusalbApp

    def compose(self) -> ComposeResult:
        with Horizontal(id="album-main-container"):
            with Vertical(id="tab1-content"):
                # box init metadata (upper left)
                box_metadata = Vertical(id="box-init-metadata")
                box_metadata.border_title = self.app.directory.name
                box_metadata.border_subtitle = "musalb init"
                with box_metadata:
                    for field in INIT_METADATA_LABELS:
                        with Horizontal(classes="form-row"):
                            yield Label(f"{field.capitalize()}", classes="form-label")
                            val = self.app.musalb_data.get(field, "")
                            yield Input(value=val, id=f"inp-init-{field}")

                    with Horizontal(id="action-buttons"):
                        yield Button("Save", id="btn-save-init")
                        # yield Button("Cancel", id="btn-cancel-init")

                # box reformat metadata (lower left)
                box_reformat = Vertical(id="reformat-container")
                box_reformat.border_title = "Reformat Album Metadata"
                box_reformat.border_subtitle = "musalb reformat"
                with box_reformat:
                    # yield Label(
                    #     "Apply metadata to all album tracks",
                    #     id="lbl_reformat_desc",
                    # )
                    yield Button(
                        "Apply Metadata to all Album Tracks", id="btn-reformat"
                    )

            # box cover files (right)
            box_cover = Vertical(id="album-cover-container")
            box_cover.border_title = "Album Cover Files"
            with box_cover:
                val: str = self.app.musalb_data.get("cover", "")

                yield CoverPreview("", id="album-cover-preview")

                yield Button("Change Cover", id="btn-cover")  # Cycle Cover File

                for key in (
                    KEY_COVER_INFO
                ):  # ["File,", "Dimensions", "Size", "Format", "Mode", "Error"]:
                    with Horizontal(id=f"row-cover-info-{key.lower()}"):
                        is_error: bool = key == "Error"
                        key_class: str = (
                            "lbl-cover-key error-key" if is_error else "lbl-cover-key"
                        )
                        val_class: str = (
                            "lbl-cover-val error-msg" if is_error else "lbl-cover-val"
                        )

                        yield Label(key, classes=key_class, disabled=is_error)
                        yield Label(
                            "",
                            id=f"val-cover-info-{key.lower()}",
                            classes=val_class,
                        )

    @on(Button.Pressed, "#btn-save-init")
    def btn_save(self) -> None:
        """
        Send message save button was pressed, along with data
        """
        result_data: dict = {
            field: self.query_one(f"#inp-init-{field}", Input).value
            for field in INIT_METADATA_LABELS
        }
        self.post_message(AlbumMetadata.SaveMsg(result_data))

    @on(Button.Pressed, "#btn-cover")
    def _btn_cycle_cover(self) -> None:
        available_covers: list[str] = self.app.available_covers
        if not available_covers:
            return
        self.app.current_cover_idx += 1
        if self.app.current_cover_idx >= len(available_covers):
            self.app.current_cover_idx = -1
            new_cover = ""
        else:
            new_cover = available_covers[self.app.current_cover_idx]

        # update (init) musalb metadata label field
        self.query_one("#inp-init-cover", Input).value = new_cover

        # update counter text on the button
        self.query_one(
            "#btn-cover", Button
        ).label = (
            f"Change Cover ({self.app.current_cover_idx + 1}/{len(available_covers)})"
        )

    @on(Button.Pressed, "#btn-reformat")
    def btn_reformat(self) -> None:
        """
        reformat all album tracks from the init metadata in background
        """
        # take updated metadata from ui
        metadata = {
            field: self.query_one(f"#inp-init-{field}", Input).value
            for field in INIT_METADATA_LABELS
        }

        # save init metadata
        self.post_message(AlbumMetadata.SaveMsg(metadata, silent=True))
        # save_musalb_data(self.app.directory, metadata)

        btn: Button = self.query_one("#btn-reformat", Button)
        btn.disabled = True
        btn.label = "Reformatting..."

        self._reformat_worker(self.app.directory, metadata)

    @work(exclusive=True, thread=True)
    def _reformat_worker(self, album_directory: Path, metadata: dict) -> None:
        """Esegue il reformat sui file usando la libreria esterna."""
        try:
            # TODO: display wrong result strings in the reformat box (from apply_metadata)
            res_msg: dict[str, str | None] = apply_metadata(album_directory, metadata)

            # success
            self.app.call_from_thread(
                self._reformat_completed, success=True, result_messages=res_msg
            )
        except Exception as e:
            # failure
            self.app.call_from_thread(
                self.notify, f"Error during reformat: \n{repr(e)}", severity="error"
            )
            self.app.call_from_thread(self._reformat_completed, success=False)

    def _reformat_completed(
        self, success: bool, result_messages: dict[str, str | None] | None = None
    ) -> None:
        """
        restore ui after reformat
        """
        btn: Button = self.query_one("#btn-reformat", Button)
        btn.disabled = False
        btn.label = "Apply Metadata to all Album Tracks"

        if success:
            self.post_message(AlbumMetadata.ReformattedMsg())
            # self.app.notify("Reformat completed!", severity="information")
            # self.app.action_refresh_tracks()
        # TODO
        if result_messages is not None:
            ...

    class SaveMsg(Message):
        def __init__(self, metadata: dict, silent: bool = False) -> None:
            super().__init__()
            self.metadata: dict = metadata
            self.silent: bool = silent

    class ReformattedMsg(Message):
        """
        Message to notify reformat was completed with success
        """

        pass
