import base64
from pathlib import Path

from mutagen.easyid3 import EasyID3
from mutagen.flac import FLAC, Picture, error
from mutagen.id3 import APIC, ID3
from mutagen.mp3 import MP3, HeaderNotFoundError
from mutagen.oggopus import OggOpus, OggOpusHeaderError
from mutagen.oggvorbis import OggVorbis, OggVorbisHeaderError
from rich import box
from rich.markup import escape
from rich.table import Table

from musalb.commands.info import get_metadata, print_metadata
from musalb.data.constants import (
    COMM,
    COMM_INIT,
    EXT_AUDIO,
    EXT_AUDIO_ID3,
    EXT_AUDIO_VORBIS_COMMENTS,
    EXT_IMG,
)
from musalb.data.utils import check_already_init
from musalb.style.themes import console


def apply_metadata(album_directory: Path, metadata: dict) -> dict[str, str | None]:
    """
    returns
    """
    result_messages: dict[str, str | None] = dict()
    for f in album_directory.iterdir():
        if f.is_file():
            file_ext: str = f.suffix.lower()
            if file_ext in EXT_AUDIO_VORBIS_COMMENTS:
                result_messages[f.name] = apply_vorbis_comments(f, metadata)
            elif file_ext in EXT_AUDIO_ID3:
                result_messages[f.name] = apply_id3(f, metadata)
            elif file_ext in EXT_IMG:
                continue
            else:
                result_messages[f.name] = (
                    f"File ext '{file_ext}' not supported (use {' '.join(EXT_AUDIO)})"
                )
                # console.print(f"Supported Extensions: {EXT_AUDIO}")
    return result_messages


def apply_vorbis_comments(file: Path, metadata: dict) -> str | None:
    """
    Returns None if everything is ok, otherwise an error message to display
    """
    ext = file.suffix.lower()

    if ext == ".flac":
        try:
            audio = FLAC(file)
        # mutagen.flac.error
        except error:
            return "File not readable"
    elif ext == ".opus":
        try:
            audio = OggOpus(file)
        except OggOpusHeaderError:
            return "File not readable"
    elif ext == ".ogg":
        try:
            audio = OggVorbis(file)
        except OggVorbisHeaderError:
            return "File not readable"
    else:
        return f"File ext '{ext}' not supported (use {' '.join(EXT_AUDIO)})"

    # apply metadata
    if "artist" in metadata:
        audio["ARTIST"] = [metadata["artist"]]
    if "album" in metadata:
        audio["ALBUM"] = [metadata["album"]]
    if "year" in metadata:
        audio["DATE"] = [str(metadata["year"])]
        audio["year"] = [str(metadata["year"])]

    if "tracktotal" in metadata and metadata["tracktotal"]:
        audio["TRACKTOTAL"] = [str(metadata["tracktotal"])]

    if "genre" in metadata and isinstance(metadata["genre"], str):
        genres = [g.strip() for g in metadata["genre"].split(",")]
        audio["GENRE"] = genres

    # cover
    cover_filename = metadata.get("cover")
    if cover_filename:
        cover_path = file.parent / cover_filename
        if cover_path.exists():
            image = Picture()
            image.type = 3
            image.mime = (
                "image/png" if cover_path.suffix.lower() == ".png" else "image/jpeg"
            )
            image.desc = cover_filename
            with open(cover_path, "rb") as img:
                image.data = img.read()

            if isinstance(audio, FLAC):
                audio.clear_pictures()
                audio.add_picture(image)
            else:
                if "METADATA_BLOCK_PICTURE" in audio:
                    del audio["METADATA_BLOCK_PICTURE"]
                picture_data = image.write()
                encoded_data = base64.b64encode(picture_data)
                audio["METADATA_BLOCK_PICTURE"] = [encoded_data.decode("ascii")]
        else:
            return f"Cover file '{cover_filename}' not found in '{file.parent}"
    # if empty cover field, then remove the covers
    else:
        if isinstance(audio, FLAC):
            audio.clear_pictures()
        else:
            if "METADATA_BLOCK_PICTURE" in audio:
                del audio["METADATA_BLOCK_PICTURE"]
    audio.save()
    # console.print(f"done ({file.name})")


def apply_id3(file: Path, metadata: dict) -> str | None:
    """
    Returns None if everything is ok, otherwise an error message to display
    """
    try:
        audio_text = MP3(file, ID3=EasyID3)
    except HeaderNotFoundError:
        return "File not readable"
    if audio_text.tags is None:
        audio_text.add_tags(ID3=EasyID3)

    if "artist" in metadata:
        audio_text["artist"] = [metadata["artist"]]
    if "album" in metadata:
        audio_text["album"] = [metadata["album"]]
    if "year" in metadata:
        audio_text["date"] = [str(metadata["year"])]

    # tracktotal for ID3
    if "tracktotal" in metadata and metadata["tracktotal"]:
        trk_tot_val: str = str(metadata["tracktotal"]).strip()
        trk_num: str = ""

        if "tracknumber" in audio_text and audio_text["tracknumber"]:
            tracknumber = str(audio_text["tracknumber"][0])
            trk_num = tracknumber.split("/")[0] if "/" in tracknumber else tracknumber

        if trk_num:
            audio_text["tracknumber"] = [f"{trk_num}/{trk_tot_val}"]
        else:
            audio_text["tracknumber"] = [f"/{trk_tot_val}"]

    if "genre" in metadata and isinstance(metadata["genre"], str):
        genres: list[str] = [g.strip() for g in metadata["genre"].split(",")]
        audio_text["genre"] = genres

    audio_text.save()

    # substitute standard ID3 cover
    cover_filename: str | None = metadata.get("cover")
    audio_img = MP3(file, ID3=ID3)
    if cover_filename:
        cover_path: Path = file.parent / cover_filename
        if cover_path.exists():
            if audio_img.tags is None:
                audio_img.add_tags()
            else:
                # remove all old covers (APIC) before adding the new one
                old_apics = [
                    key for key in audio_img.tags.keys() if key.startswith("APIC")
                ]
                for key in old_apics:
                    del audio_img.tags[key]

            mime_type: str = (
                "image/png" if cover_path.suffix.lower() == ".png" else "image/jpeg"
            )

            with open(cover_path, "rb") as img:
                audio_img.tags.add(  # type: ignore
                    APIC(
                        encoding=3,  # UTF-8
                        mime=mime_type,
                        type=3,  # 3 = Cover (front)
                        desc=cover_filename,
                        data=img.read(),
                    )
                )
            audio_img.save()
        else:
            return f"Cover file '{cover_filename}' not found in '{file.parent}"

    # if empty cover field, then remove the covers
    else:
        if audio_img.tags is not None:
            all_apics = [key for key in audio_img.tags.keys() if key.startswith("APIC")]
            if all_apics:
                for key in all_apics:
                    del audio_img.tags[key]
                audio_img.save()
    # console.print(f"done ({file.name})")


def comm_reformat(directory: Path) -> None:
    # directory: Path = Path(".").resolve()
    # json_metadata: Path = here / DIR_MUSALB / JSON_METADATA

    if not check_already_init():
        console.print(
            f"This folder '{directory.name}' is not initialized", style="warning"
        )
        console.print(f"First run '{COMM} {COMM_INIT}'")
        return

    metadata: dict = get_metadata(directory)
    print_metadata(metadata)

    try:
        confirm_choice: str = (
            input("\nApply metadata to all music files in the album?\n  [Y,n]: ")
            .strip()
            .lower()
        )
    except KeyboardInterrupt:
        return

    if confirm_choice in ["", "y"]:
        result_msg: dict[str, str | None] = apply_metadata(directory, metadata)
        ok: dict[str, None] = {f: e for f, e in result_msg.items() if e is None}
        failed: dict[str, str] = {f: e for f, e in result_msg.items() if e is not None}

        # table = Table()
        table = Table(show_header=True, box=box.HORIZONTALS)
        table.add_column("", justify="right")
        table.add_column("File", justify="left", overflow="fold", style="repr.str")
        table.add_column("Status", justify="left")

        idx = 0
        for filename in ok:
            idx += 1
            table.add_row(f"{idx}", f"{escape(filename)}", "[primary]ok[/primary]")
        for filename, msg in failed.items():
            idx += 1
            table.add_row(f"{idx}", f"{filename}", f"[error]error: {msg}[/error]")

        console.print("\nReformat results:", style="primary")
        console.print(table)
