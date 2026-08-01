"""
The second tab of the TUI
"""

import logging
from pathlib import Path
from typing import TYPE_CHECKING

from mutagen import MutagenError
from mutagen.easyid3 import EasyID3
from mutagen.flac import FLAC
from mutagen.mp3 import MP3
from mutagen.oggopus import OggOpus
from mutagen.oggvorbis import OggVorbis
from PIL import Image
from rich.markup import escape
from rich_pixels import Pixels
from textual import on, work
from textual.app import ComposeResult
from textual.containers import Center, Horizontal, Vertical
from textual.css.query import NoMatches, WrongType
from textual.widget import Widget
from textual.widgets import (
    Button,
    DataTable,
    Input,
    Label,
    Static,
    TabbedContent,
    TabPane,
    TextArea,
)
from textual.widgets._data_table import ColumnKey, RowKey

from musalb.data.constants import (
    EXT_AUDIO,
    EXT_AUDIO_ID3,
    EXT_AUDIO_VORBIS_COMMENTS,
    STANDARD_KEYS,
    TRACK_FORM_FIELDS,
)
from musalb.data.utils import extract_embedded_pictures
from musalb.tui.widgets.cover_preview import CoverPreview

if TYPE_CHECKING:
    from musalb.tui.app import MusalbApp

logger: logging.Logger = logging.getLogger(__name__)


class AlbumTracks(Static):
    if TYPE_CHECKING:
        app: MusalbApp

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self.current_track_path: Path | None = None
        self.current_row_key: RowKey | None = None
        self.col_keys: list[ColumnKey] | None = None
        self.current_custom_keys: list[str] = []
        self._track_cache: dict[Path, dict] = {}

        # cover tab info foreach track
        self.cur_covers_data: list[dict] = []
        self.cur_cover_idx: int = 0

    def compose(self) -> ComposeResult:
        with Horizontal(id="tracks-container"):
            # box left track table container
            box_dir_tracks = Vertical(id="track-table-container")
            box_dir_tracks.border_title = "Directory Track Files"
            with box_dir_tracks:
                yield DataTable(id="track-table")

            # box right track details
            box_track_info = Vertical(id="track-details-container")
            box_track_info.border_title = "Track Metadata"
            with box_track_info:
                with TabbedContent(id="track-tabs"):
                    # ==================================================
                    # tab: standard tags
                    # ==================================================
                    with TabPane("Standard Tags", id="tab-standard-tags"):
                        with Horizontal(classes="form-row", id="filename-row"):
                            yield Label("File", classes="form-label")
                            yield Input(id="trk_filename")

                        with Vertical(id="track-edit-form"):
                            for field in TRACK_FORM_FIELDS:
                                # handled later
                                if field == "tracktotal":
                                    continue

                                if field == "track":
                                    with Horizontal(classes="form-row trk-numbers-row"):
                                        yield Label(
                                            "Track / Total",
                                            classes="form-label",
                                        )
                                        yield Input(
                                            id="trk_track",
                                            classes="track-input",
                                        )
                                        yield Label("/", classes="track-separator")
                                        yield Input(
                                            id="trk_tracktotal",
                                            classes="track-input",
                                        )
                                else:
                                    with Horizontal(classes="form-row"):
                                        yield Label(
                                            f"{field.capitalize()}",
                                            classes="form-label",
                                        )
                                        yield Input(id=f"trk_{field}")

                            yield Button("Save Track", id="btn-save-track")

                        with Vertical(id="track-info-view"):
                            yield Label("Track info", classes="primary-title")
                            with Horizontal(classes="form-row"):
                                yield Label("Size:", classes="form-label")
                                yield Label("", id="lbl_size")
                            with Horizontal(classes="form-row"):
                                yield Label("Bitrate:", classes="form-label")
                                yield Label("", id="lbl_bitrate")
                            with Horizontal(classes="form-row"):
                                yield Label("Duration:", classes="form-label")
                                yield Label("", id="lbl_duration")

                        yield Static("", id="track-encoding-view")

                    # ==================================================
                    # tab: extra tabs
                    # ==================================================
                    with TabPane("Extra Tags", id="tab-extra-tags"):
                        with Horizontal(classes="form-row", id="track-custom-header"):
                            yield Label("File", classes="form-label")
                            yield Label("", id="lbl_custom_filename")

                        with Vertical(id="extra-fields-container"):
                            pass
                        yield Button("Save Extra Tags", id="btn-save-extra-tags")

                    # ==================================================
                    # tab: embedded cover
                    # ==================================================
                    with TabPane("Embedded Cover", id="tab-embedded-artwork"):
                        yield CoverPreview(
                            "No cover available", id="track-cover-preview"
                        )

                        with Vertical(id="cover-details-container"):
                            yield Label("", id="lbl_cover_type")
                            yield Label("", id="lbl_cover_desc")
                            yield Label("", id="lbl_cover_info")

                        with Center():
                            with Horizontal(id="cover-nav-container"):
                                yield Button(
                                    "<",
                                    id="btn-prev-cover",
                                    classes="nav-btn",
                                    disabled=True,
                                )
                                yield Label(
                                    "0 of 0",
                                    id="lbl_cover_counter",
                                    classes="nav-label",
                                )
                                yield Button(
                                    ">",
                                    id="btn-next-cover",
                                    classes="nav-btn",
                                    disabled=True,
                                )

    def refresh_table(self, target_key: RowKey | None = None) -> None:
        table = self.query_one("#track-table", DataTable)

        # init datatable columns if empty table
        if not table.columns:
            table.cursor_type = "row"
            self.col_keys = table.add_columns("#", "Filename", "Title")

        # if manually passed into target_key after renaming, or the one
        # already saved in self.current_row_key
        key_to_find: RowKey | None = target_key or self.current_row_key

        table.clear()
        self._populate_table(table)

        # reposition the cursor
        if table.rows and key_to_find:
            try:
                new_row_idx: int = table.get_row_index(key_to_find)
                table.move_cursor(row=new_row_idx)
            except KeyError:
                # if the key does not exist anymore e.g., deleted file
                table.move_cursor(row=0)

    def _populate_table(self, table: DataTable) -> None:
        music_files = [
            f
            for f in self.app.directory.iterdir()
            if f.is_file() and f.suffix.lower() in EXT_AUDIO
        ]

        rows_data = []
        for f in music_files:
            try:
                current_mtime = f.stat().st_mtime
            except OSError:
                continue

            cached = self._track_cache.get(f)
            if not cached or cached.get("mtime") != current_mtime:
                meta = self._get_audio_metadata(f)
                self._track_cache[f] = {"meta": meta, "mtime": current_mtime}
            else:
                meta = cached["meta"]

            tags = meta["tags"]
            title = tags.get("title") or f.name
            track_num = self._format_track_number(
                tags.get("tracknumber") or tags.get("track")
            )
            rows_data.append((track_num, str(f.name), str(title), f))

        rows_data.sort(key=lambda x: (x[0], x[1]))

        for track_num, fname, title, f in rows_data:
            table.add_row(f"[dim]{track_num}[/dim]", escape(fname), title, key=fname)

    def _get_audio_metadata(self, filepath: Path) -> dict:
        result = {
            "tags": {},
            "info": {
                "duration": 0,
                "bitrate": 0,
                "size_mb": filepath.stat().st_size / (1024 * 1024),
            },
        }
        ext = filepath.suffix.lower()
        audio = None
        try:
            if ext in EXT_AUDIO_VORBIS_COMMENTS:
                if ext == ".flac":
                    audio = FLAC(filepath)
                elif ext == ".opus":
                    audio = OggOpus(filepath)
                else:
                    audio = OggVorbis(filepath)
            elif ext in EXT_AUDIO_ID3:
                audio = MP3(filepath, ID3=EasyID3)

            if audio and audio.tags is not None:
                for key, val in audio.tags.items():  # type: ignore
                    if isinstance(val, list):
                        str_val = ", ".join(str(v) for v in val)
                    else:
                        str_val = str(val)
                    result["tags"][key.lower()] = str_val

            if audio and hasattr(audio, "info") and audio.info:
                result["info"]["duration"] = getattr(audio.info, "length", 0)
                result["info"]["bitrate"] = getattr(audio.info, "bitrate", 0)
        except (MutagenError, OSError):
            logger.exception("Failed to read audio metadata from %s", filepath)
        return result

    def _format_track_number(self, track_str) -> str:
        if not track_str:
            return ""
        trk: str = str(track_str).split("/")[0]
        try:
            return f"{int(trk):02d}"
        except ValueError:
            return ""

    @on(Button.Pressed, "#btn-save-track")
    def _btn_save_track(self) -> None:
        if not self.current_track_path or not self.current_track_path.exists():
            return

        new_data: dict[str, str] = {
            field: self.query_one(f"#trk_{field}", Input).value
            for field in TRACK_FORM_FIELDS
        }
        new_filename = self.query_one("#trk_filename", Input).value.strip()

        self._track_cache.pop(self.current_track_path, None)
        self._save_single_track(self.current_track_path, new_data)

        if new_filename and new_filename != self.current_track_path.name:
            target_path: Path = self.current_track_path.parent / new_filename
            if target_path.exists():
                self.notify("File already exists", severity="error")
                return
            self.current_track_path.rename(target_path)
            self.current_track_path = target_path

        table = self.query_one("#track-table", DataTable)
        current_row: int = table.cursor_coordinate.row

        table.clear()
        self._populate_table(table)

        if current_row < len(table.rows):
            table.move_cursor(row=current_row)
        else:
            table.move_cursor(row=len(table.rows) - 1)

        self.notify("Track correctly saved", severity="information")
        # refresh table and update cursor position
        self.refresh_table(target_key=RowKey(self.current_track_path.name))

    def _save_single_track(
        self, filepath: Path, track_data: dict, is_extra: bool = False
    ) -> None:
        ext: str = filepath.suffix.lower()
        try:
            if ext in EXT_AUDIO_VORBIS_COMMENTS:
                if ext == ".flac":
                    audio = FLAC(filepath)
                elif ext == ".opus":
                    audio = OggOpus(filepath)
                else:
                    audio = OggVorbis(filepath)

                for k, v in track_data.items():
                    if is_extra:
                        if not v:
                            audio.pop(k.upper(), None)
                        else:
                            audio[k.upper()] = [v]
                    else:
                        if not v:
                            continue
                        if k == "track":
                            audio["TRACKNUMBER"] = [v]
                        elif k == "tracktotal":
                            audio["TRACKTOTAL"] = [v]
                        elif k == "date":
                            audio["DATE"] = [v]
                        else:
                            audio[k.upper()] = [v]
                audio.save()

            elif ext in EXT_AUDIO_ID3:
                audio = MP3(filepath, ID3=EasyID3)
                if audio.tags is None:
                    audio.add_tags(ID3=EasyID3)

                # Gestione salvataggio track/tracktotal unificato per MP3
                if not is_extra:
                    t_val: str = track_data.get("track", "")
                    tt_val: str = track_data.get("tracktotal", "")

                    if t_val or tt_val:
                        if t_val and tt_val:
                            audio["tracknumber"] = [f"{t_val}/{tt_val}"]
                        elif t_val:
                            audio["tracknumber"] = [t_val]
                        elif tt_val:
                            # Se esiste un numero traccia precedente, lo mantengo unendolo al nuovo tracktotal
                            existing_track = ""
                            if "tracknumber" in audio:
                                existing = audio["tracknumber"][0]
                                existing_track = (
                                    existing.split("/")[0]
                                    if "/" in existing
                                    else existing
                                )
                            audio["tracknumber"] = (
                                [f"{existing_track}/{tt_val}"]
                                if existing_track
                                else [f"/{tt_val}"]
                            )

                for k, v in track_data.items():
                    if is_extra:
                        if not v:
                            audio.tags.pop(k, None)  # type: ignore
                        else:
                            audio[k] = [v]
                    else:
                        if k in ("track", "tracktotal"):
                            continue  # Già gestiti sopra
                        if not v:
                            continue
                        audio[k] = [v]
                audio.save()
        except (MutagenError, OSError) as e:
            logger.exception("Failed to save track: %s", filepath)
            self.notify(f"Errore salvataggio: {e!r}", severity="error")

    @on(Button.Pressed, "#btn-save-extra-tags")
    def _btn_save_extra_tags(self) -> None:
        if not self.current_track_path or not self.current_track_path.exists():
            return

        extra_data: dict = {}
        for key in self.current_custom_keys:
            try:
                widget: Widget = self.query_one(f"#cust_{key}")

                if isinstance(widget, TextArea):
                    extra_data[key] = widget.text
                elif isinstance(widget, Input):
                    extra_data[key] = widget.value

            except (NoMatches, WrongType):
                logger.warning("Custom tag input widget not found for key: %s", key)

        self._save_single_track(self.current_track_path, extra_data, is_extra=True)

        self._track_cache.pop(self.current_track_path, None)
        self._load_track_details_worker(self.current_track_path)
        self.notify("Track correctly saved", severity="information")

    @on(DataTable.RowHighlighted, "#track-table")
    async def load_selected_track_metadata(
        self, event: DataTable.RowHighlighted
    ) -> None:
        filename = event.row_key.value
        if not filename:
            return
        filepath: Path = self.app.directory / filename
        self.current_track_path = filepath
        self.current_row_key = event.row_key

        try:
            current_mtime = filepath.stat().st_mtime
        except OSError:
            self.notify(f"File '{filepath}' not found", severity="error")
            return

        cached = self._track_cache.get(filepath)
        if cached and cached.get("mtime") == current_mtime and "covers" in cached:
            await self._update_right_panel(filepath, cached["meta"], cached["covers"])
        else:
            if cached and cached.get("mtime") != current_mtime:
                self._track_cache.pop(filepath, None)
            self._load_track_details_worker(filepath)

    @work(exclusive=True, thread=True)
    def _load_track_details_worker(self, filepath: Path) -> None:
        try:
            current_mtime = filepath.stat().st_mtime
        except OSError:
            return

        cached = self._track_cache.get(filepath)
        if cached and cached.get("mtime") == current_mtime and "meta" in cached:
            meta = cached["meta"]
        else:
            meta = self._get_audio_metadata(filepath)

        # embedded cover
        covers_data: list[dict] = extract_embedded_pictures(filepath)
        processed_covers = []

        if covers_data:
            for cover_dict in covers_data:
                img: Image.Image | None = cover_dict.get("image")
                orig_image: Image.Image | None = None
                pixels: Pixels | None = None
                dimensions: str = ""
                if img:
                    orig_image = img.copy()
                    try:
                        w, h = img.size
                        dimensions = f"{w}x{h}"

                        img.thumbnail((60, 30))

                        pixels = Pixels.from_image(img)
                    except (OSError, ValueError) as e:
                        logger.warning(
                            "Failed to generate thumbnail for cover in %s: %r",
                            filepath,
                            e,
                        )
                    finally:
                        img.close()

                processed_covers.append(
                    {
                        "pixels": pixels,
                        "mime": cover_dict.get("mime", "N/A"),
                        "type": str(cover_dict.get("type", "")),
                        "type_desc": cover_dict.get("type_desc", "Unknown"),
                        "description": cover_dict.get("description", ""),
                        "size_bytes": cover_dict.get("size_bytes", 0),
                        "dimensions": dimensions,
                        "image": orig_image,  # to update dynamic theme
                    }
                )

        self._track_cache[filepath] = {
            "meta": meta,
            "covers": processed_covers,
            "mtime": current_mtime,
        }

        self.app.call_from_thread(
            self._update_right_panel, filepath, meta, processed_covers
        )

    async def _update_right_panel(
        self, filepath: Path, meta: dict, covers: list[dict]
    ) -> None:
        tags = meta["tags"]
        info = meta["info"]

        duration = int(info["duration"])
        mins, secs = divmod(duration, 60)
        bitrate_kbps: str = (
            f"{int(info['bitrate']) // 1000}" if info["bitrate"] else "N/A"
        )

        self.query_one("#trk_filename", Input).value = filepath.name
        self.query_one("#lbl_size", Label).update(f"{info['size_mb']:.2f} MB")
        self.query_one("#lbl_bitrate", Label).update(f"{bitrate_kbps} kbps")
        self.query_one("#lbl_duration", Label).update(f"{mins}:{secs:02d}")

        # standard tags
        for field in TRACK_FORM_FIELDS:
            val = tags.get(field)

            # track number
            if field == "track":
                if not val:
                    val = tags.get("tracknumber")
                if val and "/" in str(val):
                    val = str(val).split("/")[0]

            # track total
            elif field == "tracktotal":
                if not val:
                    val = tags.get("totaltracks")  # try alt name (for compatibility)
                if not val:
                    tn = tags.get("tracknumber") or tags.get("track")
                    if tn and "/" in str(tn):
                        val = str(tn).split("/")[1]

            elif field == "date" and not val:
                val = tags.get("year")

            self.query_one(f"#trk_{field}", Input).value = str(val) if val else ""

        self.query_one("#lbl_custom_filename", Label).update(filepath.name)

        # extra tags
        container: Vertical = self.query_one("#extra-fields-container", Vertical)
        await container.remove_children()

        custom_tags = {k: v for k, v in tags.items() if k not in STANDARD_KEYS}
        self.current_custom_keys = sorted(custom_tags.keys())

        if self.current_custom_keys:
            for key in self.current_custom_keys:
                val = str(custom_tags[key])

                is_multiline: bool = "\n" in val
                row_classes: str = (
                    "form-row multiline-row" if is_multiline else "form-row"
                )

                input_widget: TextArea | Input = (
                    TextArea(text=val, id=f"cust_{key}", classes="multiline-input")
                    if is_multiline
                    else Input(value=val, id=f"cust_{key}")
                )

                row = Horizontal(
                    Label(f"{key.capitalize()}", classes="form-label"),
                    input_widget,
                    classes=row_classes,
                )
                await container.mount(row)
        else:
            await container.mount(Static("(No extra tags found)"))

        # embedded covers
        self.cur_covers_data = covers
        self.cur_cover_idx = 0
        self._render_current_cover()

    def _render_current_cover(self) -> None:
        """
        Update embedded cover tab ui
        """
        preview_widget: CoverPreview = self.query_one(
            "#track-cover-preview", CoverPreview
        )
        lbl_counter: Label = self.query_one("#lbl_cover_counter", Label)
        btn_prev: Button = self.query_one("#btn-prev-cover", Button)
        btn_next: Button = self.query_one("#btn-next-cover", Button)

        # metadata labels
        lbl_type: Label = self.query_one("#lbl_cover_type", Label)
        lbl_desc: Label = self.query_one("#lbl_cover_desc", Label)
        lbl_info: Label = self.query_one("#lbl_cover_info", Label)

        total_covers: int = len(self.cur_covers_data)

        if total_covers == 0:
            preview_widget.show_empty("(No cover embedded in the track)")
            lbl_counter.update("0 of 0")
            btn_prev.disabled = True
            btn_next.disabled = True

            lbl_type.update("")
            lbl_desc.update("")
            lbl_info.update("")
            return

        # get current data
        current_data = self.cur_covers_data[self.cur_cover_idx]
        pixels = current_data.get("pixels")

        # update widgets
        preview_widget.show_from_pixels(
            pixels, fallback_text="[error]Error loading cover[/error]"
        )
        lbl_counter.update(f"Cover {self.cur_cover_idx + 1} of {total_covers}")

        type_num: str = current_data.get("type", "")
        type_desc: str = current_data.get("type_desc", "Unknown")
        lbl_type.update(f"{'Type':<14}{type_num}: [bold]{type_desc}[/bold]")

        desc: str | None = current_data.get("description")
        lbl_desc.update(f"{'Description':<14}{desc}" if desc else "")

        dimensions: str = current_data.get("dimensions", "")
        size_kb: str = f"{(current_data.get('size_bytes', 0) / 1024):.2f} KB"
        mime: str = current_data.get("mime", "")
        if not mime:
            mime = ""
        else:
            mime = f"({mime})"
        info: str = f"{'Info':<14}" + f"{dimensions}, {size_kb}, {mime}"
        lbl_info.update(info)

        # button state
        btn_prev.disabled = total_covers <= 1
        btn_next.disabled = total_covers <= 1

        # update app dynamic theme if embedded cover tab is active
        track_tabs: TabbedContent = self.query_one("#track-tabs", TabbedContent)
        if track_tabs.active == "tab-embedded-artwork":
            self._apply_cur_cover_dynamic_theme()

    @on(TabbedContent.TabActivated, "#track-tabs")
    def _on_embedded_cover_displayed(self, event: TabbedContent.TabActivated) -> None:
        if event.pane.id == "tab-embedded-artwork":
            self._apply_cur_cover_dynamic_theme()

    def _apply_cur_cover_dynamic_theme(self) -> None:
        """
        get current cover and apply the corresponding color theme
        """
        if self.cur_covers_data:
            cur_cover_image: Image.Image | str = self.cur_covers_data[
                self.cur_cover_idx
            ].get("image", "")
            # update app dynamic theme
            self.app.update_dynamic_theme(cur_cover_image)

    @on(Button.Pressed, "#btn-prev-cover")
    def _prev_cover(self) -> None:
        if not self.cur_covers_data:
            return
        self.cur_cover_idx = (self.cur_cover_idx - 1) % len(self.cur_covers_data)
        self._render_current_cover()

    @on(Button.Pressed, "#btn-next-cover")
    def _next_cover(self) -> None:
        if not self.cur_covers_data:
            return
        self.cur_cover_idx = (self.cur_cover_idx + 1) % len(self.cur_covers_data)
        self._render_current_cover()

    @on(Input.Changed, ".track-input")
    def _resize_track_inputs(self, event: Input.Changed) -> None:
        """
        dynamically resize input width depending on content text length
        """
        # FIXME: on edit track numbers disappear on the left
        text_length: int = len(event.value)
        min_width: int = 1
        event.control.styles.width = max(min_width, text_length)
