from pathlib import Path
from typing import ClassVar

from PIL import Image
from textual import on
from textual.app import App, ComposeResult
from textual.binding import BindingType
from textual.containers import Horizontal
from textual.theme import Theme
from textual.types import CSSPathType
from textual.widgets import (
    DataTable,
    Footer,
    Input,
    Label,
    TabbedContent,
    TabPane,
)

from musalb.core.project import get_musalb_data, merge_musalb_data
from musalb.data.constants import (
    CSS_ALBUM,
    EXT_IMG,
    KEY_COVER_INFO,
)
from musalb.data.utils import get_cover_info
from musalb.style.themes import (
    MUSALB_THEME,
    generate_theme_from_cover,
    get_safe_dynamic_theme_name,
)
from musalb.tui.widgets.album_metadata import AlbumMetadata
from musalb.tui.widgets.album_tracks import AlbumTracks
from musalb.tui.widgets.cover_preview import CoverPreview


class MusalbApp(App):
    CSS_PATH: ClassVar[CSSPathType | None] = CSS_ALBUM
    BINDINGS: ClassVar[list[BindingType]] = [
        ("ctrl+q", "quit", "quit"),
        ("ctrl+r", "refresh_tracks", "refresh tracks"),
        # TODO
        # ("ctrl+s", "save_all", "Save All"),
        # ("ctrl+s", "save_init_metadata", "save metadata"),
        # ("ctrl+r", "apply_metadata", "apply metadata"),
    ]

    def __init__(
        self, directory: Path | None = None, init_data: dict | None = None, **kwargs
    ) -> None:
        super().__init__(**kwargs)

        # current directory by default (if class called elsewhere)
        self.directory: Path = (
            directory if directory is not None else Path.cwd().resolve()
        )
        self.musalb_data: dict = get_musalb_data(self.directory)

        self.available_covers: list[str] = [
            file.name
            for file in self.directory.iterdir()
            if file.is_file() and file.suffix.lower() in EXT_IMG
        ]
        self.available_covers.sort()

        self.initial_cover = self.musalb_data.get("cover", "")

        if self.available_covers:
            if self.initial_cover in self.available_covers:
                self.current_cover_idx = self.available_covers.index(self.initial_cover)
            else:
                # case wrong or changed filename: take the first
                self.musalb_data["cover"] = self.available_covers[0]
                self.initial_cover: str = self.available_covers[0]
                self.current_cover_idx = 0
        else:
            self.current_cover_idx = -1

    def on_mount(self) -> None:
        self.register_theme(MUSALB_THEME)
        # self.theme = MUSALB_THEME.name

        # load directly the current cover theme without theme flickering
        self.update_dynamic_theme(self.initial_cover)

        cover_preview: CoverPreview = self.query_one(
            "#album-cover-preview", CoverPreview
        )
        cover_preview.show_from_file(self.directory / self.initial_cover)

    def compose(self) -> ComposeResult:
        with TabbedContent(id="main-tabs"):
            # ==========================================================
            # tab 1: album metadata
            # ==========================================================
            with TabPane("Edit Album Metadata", id="tab-album"):
                yield AlbumMetadata()

            # ==========================================================
            # tab 2: album tracks
            # ==========================================================
            with TabPane("Album Tracks", id="tab-tracks"):
                yield AlbumTracks()

        yield Footer()

    # @on(TabbedContent.TabActivated, "#main-tabs")
    # def on_main_tabs_activated(self, event: TabbedContent.TabActivated) -> None:
    #     if event.pane.id == "tab-tracks":
    #         table = self.query_one("#track-table", DataTable)
    #         # empty row to have spacing between header and table content
    #         if not table.columns:
    #             table.cursor_type = "row"
    #             self.col_keys = table.add_columns("#", "Filename", "Title")
    #             # table.add_row("", "", "", key="")
    #             self._populate_table(table)
    #         table.focus()

    @on(TabbedContent.TabActivated, "#main-tabs")
    def on_main_tabs_activated(self, event: TabbedContent.TabActivated) -> None:
        if event.pane.id == "tab-tracks":
            # Diciamo al widget delle tracce di aggiornare se stesso
            tracks_widget = self.query_one(AlbumTracks)
            tracks_widget.refresh_table()

            # Diamogli il focus
            table = tracks_widget.query_one("#track-table", DataTable)
            table.focus()

    # @on(Input.Changed, ".track-input")
    # def _resize_track_inputs(self, event: Input.Changed) -> None:
    #     """Ridimensiona dinamicamente la larghezza dell'input in base alla lunghezza del testo."""
    #     text_length: int = len(event.value)
    #     min_width: int = 1
    #     event.control.styles.width = max(min_width, text_length)

    @on(Input.Changed, "#inp-init-cover")
    def update_cover_preview(self, event: Input.Changed) -> None:
        cover_filename: str = event.value
        cover_preview: CoverPreview = self.query_one(
            "#album-cover-preview", CoverPreview
        )

        if cover_filename:
            filepath: Path = self.directory / cover_filename
            cover_preview.show_from_file(filepath)
        else:
            cover_preview.show_empty()

        # update cover info
        filepath: Path = self.directory / cover_filename
        cover_info: dict[str, str] = get_cover_info(filepath)

        for key in KEY_COVER_INFO:
            row: Horizontal = self.query_one(
                f"#row-cover-info-{key.lower()}", Horizontal
            )
            val_label = self.query_one(f"#val-cover-info-{key.lower()}", Label)

            if key in cover_info:
                row.display = True
                val_label.update(str(cover_info[key]))
            else:
                row.display = False  # hide row

        # update dynamic app theme!
        self.update_dynamic_theme(cover_filename)

    def update_dynamic_theme(self, cover: str | Image.Image) -> None:
        """
        Changes the theme depending on the cover_filename:
        - if cover filename is an image extracts the theme from it
        - else if not selected (""), or other cases, applies the default
          `MUSALB_THEME`
        """
        if isinstance(cover, Image.Image):
            new_theme_name: str = get_safe_dynamic_theme_name(cover)

            if new_theme_name in self.available_themes:
                self.theme = new_theme_name
            else:
                new_theme: Theme = generate_theme_from_cover(cover, new_theme_name)
                self.register_theme(new_theme)
                self.theme = new_theme_name

        elif isinstance(cover, str):
            cover_path: Path = self.directory / cover
            if not cover:
                self.theme = MUSALB_THEME.name
            elif cover_path.is_file() and cover_path.suffix in EXT_IMG:
                new_theme_name: str = get_safe_dynamic_theme_name(cover_path)

                if new_theme_name in self.available_themes:
                    self.theme = new_theme_name
                else:
                    new_theme: Theme = generate_theme_from_cover(
                        cover_path, new_theme_name
                    )
                    self.register_theme(new_theme)
                    self.theme = new_theme_name
            else:
                self.theme = MUSALB_THEME.name

    def action_refresh_tracks(self) -> None:
        """
        Refresh datatable tracks
        """
        self.query_one(AlbumTracks).refresh_table()
        self.notify("Refreshed Tracks!", severity="information")

    @on(AlbumMetadata.SaveMsg)
    def _btn_save_musalb_metadata(self, msg: AlbumMetadata.SaveMsg) -> None:
        # save metadata on disk
        merge_musalb_data(self.directory, msg.metadata)
        # also update app state
        self.musalb_data.update(msg.metadata)
        if not msg.silent:
            self.notify("Metadata saved!")

    @on(AlbumMetadata.ReformattedMsg)
    def _on_album_reformatted(self) -> None:
        self.notify("Reformat completed!", severity="information")
        self.action_refresh_tracks()


def main() -> None:
    MusalbApp().run()


if __name__ == "__main__":
    main()
