import platform
import tempfile
import os
import logging
import re
import struct
import zlib
from hashlib import md5
from xml.sax.saxutils import escape

from data.constants import (
    EXIFTOOL_PATH,
    EXIFTOOL_XLC_CONFIG_PATH,
    IMAGE_MAGICK_PATH,
    CJXL_PATH,
    AVIFENC_PATH,
    OXIPNG_PATH
)
from core.process import runProcess, runProcessOutput
from core.exceptions import GenericException, FileException

PNG_SIG = b"\x89PNG\r\n\x1a\n"
XLC_NAMESPACE_URI = "https://codepoems.eu/ns/xl-converter/png-text/1.0/"

class Data:
    exiftool_available: None | bool = None   # None - unchecked; False - not available; True - available;
    exiftool_err_msg: str = ""


def shouldAutoPreserveWithExifTool(src_ext: str, dst_ext: str | None, mode: str) -> bool:
    """Return whether Encoder Preserve should transparently fall back to ExifTool."""
    if mode != "Encoder - Preserve":
        return False

    normalized = {str(src_ext).lower(), str(dst_ext or "").lower()}
    return "png" in normalized


def resolveMetadataMode(src_ext: str, dst_ext: str | None, mode: str) -> str:
    if shouldAutoPreserveWithExifTool(src_ext, dst_ext, mode):
        return "ExifTool - Preserve"
    return mode


def shouldEmbedPngTextInJxlXmp(src_ext: str, dst_ext: str | None, mode: str, enabled: bool = True) -> bool:
    if not enabled:
        return False
    return str(src_ext).lower() == "png" and str(dst_ext or "").lower() == "jxl" and mode in {"Encoder - Preserve", "ExifTool - Preserve"}


def shouldEmbedPngTextInJxlXlc(src_ext: str, dst_ext: str | None, mode: str, enabled: bool = True) -> bool:
    if not enabled:
        return False
    return str(src_ext).lower() == "png" and str(dst_ext or "").lower() == "jxl" and mode in {"Encoder - Preserve", "ExifTool - Preserve"}


def _decodePngTextValue(raw: bytes) -> str:
    for encoding in ("utf-8", "latin1"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def readPngTextEntries(src: str) -> dict[str, str]:
    entries: dict[str, str] = {}

    with open(src, "rb") as file:
        if file.read(8) != PNG_SIG:
            raise FileException("M2", "Not a PNG file.")

        while True:
            header = file.read(8)
            if len(header) < 8:
                break

            length, chunk_type = struct.unpack(">I4s", header)
            data = file.read(length)
            file.read(4)

            chunk_name = chunk_type.decode("latin1")

            if chunk_name == "tEXt":
                key, _, value = data.partition(b"\x00")
                if key:
                    entries[_decodePngTextValue(key)] = _decodePngTextValue(value)
            elif chunk_name == "zTXt":
                key, _, rest = data.partition(b"\x00")
                if key and len(rest) >= 2:
                    entries[_decodePngTextValue(key)] = _decodePngTextValue(zlib.decompress(rest[1:]))
            elif chunk_name == "iTXt":
                key, _, rest = data.partition(b"\x00")
                if key and len(rest) >= 2:
                    compressed = rest[0]
                    text_rest = rest[2:]
                    _, _, text_rest = text_rest.partition(b"\x00")
                    _, _, text = text_rest.partition(b"\x00")
                    if compressed:
                        text = zlib.decompress(text)
                    entries[_decodePngTextValue(key)] = _decodePngTextValue(text)

            if chunk_name == "IEND":
                break

    return entries


def sanitizeXmpFieldName(name: str) -> str:
    raw_name = str(name).strip()
    if not raw_name:
        return "Field"

    first_char = re.sub(r"[^A-Za-z_]", "_", raw_name[0])
    rest = re.sub(r"[^A-Za-z0-9_.-]", "_", raw_name[1:])
    sanitized = f"{first_char}{rest}"
    if sanitized.lower().startswith("xml"):
        sanitized = f"Field_{sanitized}"
    return sanitized


def buildXlcXmpPacket(entries: dict[str, str]) -> str:
    fields = []
    for key, value in entries.items():
        field_name = sanitizeXmpFieldName(key)
        fields.append(f"<xlc:{field_name}>{escape(str(value))}</xlc:{field_name}>")

    joined = "".join(fields)
    return (
        '<?xpacket begin="" id="W5M0MpCehiHzreSzNTczkc9d"?>'
        '<x:xmpmeta xmlns:x="adobe:ns:meta/">'
        '<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
        f'<rdf:Description rdf:about="" xmlns:xlc="{XLC_NAMESPACE_URI}">'
        f"{joined}"
        "</rdf:Description>"
        "</rdf:RDF>"
        "</x:xmpmeta>"
        '<?xpacket end="w"?>'
    )


def calculateMd5(src: str, chunk_size: int = 8192) -> str:
    digest = md5()

    with open(src, "rb") as file:
        while chunk := file.read(chunk_size):
            digest.update(chunk)

    return digest.hexdigest()


def getExifToolSourceMd5Args(src: str, mode: str) -> list[str]:
    if mode != "ExifTool - Preserve":
        return []

    return [
        f"-XMP-xmp:SourceMD5={calculateMd5(src)}",
    ]


def getExifToolSourceMd5ConfigArgs(mode: str) -> list[str]:
    if mode != "ExifTool - Preserve":
        return []

    return [
        "-config",
        EXIFTOOL_XLC_CONFIG_PATH,
    ]


def writeSourceMd5(src: str, dst: str, mode: str) -> None:
    if mode != "ExifTool - Preserve":
        return

    _runExifTool(
        *getExifToolSourceMd5ConfigArgs(mode),
        *getExifToolSourceMd5Args(src, mode),
        dst,
        "-overwrite_original",
    )


def embedXmpEntries(entries: dict[str, str], dst: str) -> None:
    if not entries:
        return

    packet = buildXlcXmpPacket(entries)
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", delete=False, suffix=".xmp") as tmp_file:
            tmp_file.write(packet)
            tmp_path = tmp_file.name
    except Exception as err:
        raise FileException("M3", f"Failed to create temporary XMP sidecar. {err}")

    try:
        _runExifTool("-tagsFromFile", tmp_path, "-XMP", dst, "-overwrite_original")
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass


def embedPngTextEntriesInJxlXlc(entries: dict[str, str], dst: str) -> None:
    embedXmpEntries(entries, dst)


def embedPngTextInJxlXlc(src: str, dst: str) -> None:
    embedPngTextEntriesInJxlXlc(readPngTextEntries(src), dst)


def getPngTextToXmpArgs(src: str, dst: str, png_text_tag: str = "Parameters", xmp_tag: str = "XMP-dc:Description") -> list[str]:
    return [
        "-m",
        "-tagsFromFile",
        src,
        f"-{xmp_tag}<PNG:{png_text_tag}",
        dst,
        "-overwrite_original",
    ]


def getPngTextToXmpMappings(src: str, dst: str) -> list[list[str]]:
    """Return ordered PNG text -> XMP mappings for png->jxl preserve flows."""
    return [
        getPngTextToXmpArgs(src, dst, png_text_tag="Parameters", xmp_tag="XMP-dc:Description"),
        getPngTextToXmpArgs(src, dst, png_text_tag="Prompt", xmp_tag="XMP-dc:Description"),
        getPngTextToXmpArgs(src, dst, png_text_tag="Workflow", xmp_tag="XMP-xmp:Instructions"),
        getPngTextToXmpArgs(src, dst, png_text_tag="Comment", xmp_tag="XMP-dc:Description"),
        getPngTextToXmpArgs(src, dst, png_text_tag="Description", xmp_tag="XMP-dc:Description"),
    ]


def getPngTextToXmpMappingsForEntries(entries: dict[str, str], src: str, dst: str) -> list[list[str]]:
    mappings: list[list[str]] = []

    for png_text_tag in ("Parameters", "Prompt", "Comment", "Description"):
        if png_text_tag in entries:
            mappings.append(getPngTextToXmpArgs(src, dst, png_text_tag=png_text_tag, xmp_tag="XMP-dc:Description"))
            break

    if "Workflow" in entries:
        mappings.append(getPngTextToXmpArgs(src, dst, png_text_tag="Workflow", xmp_tag="XMP-xmp:Instructions"))

    return mappings

def runExifTool(src: str, dst: str, et_args: list[str]) -> None:
    """Runs ExifTool.

    Args:
        src: str - absolute path to source
        dst: str - absolute path to destination
        et_args: list[str] - ExifTool arguments

    Example:
        runExifTool(
            "/path/to/src.jpg",
            "/path/to/dst.jxl",
            ["-all=", "-overwrite_original", "$dst"],
        )
    """
    # Prepare args
    cmd = et_args
    for idx, val in enumerate(cmd):
        match val:
            case "$src":
                cmd[idx] = src
            case "$dst":
                cmd[idx] = dst
    
    # Run
    _runExifTool(*cmd)

def _runExifTool(*args):
    """For internal use only."""
    match platform.system():
        case "Windows":
            exiftool_args = list(args)
            config_args: list[str] = []
            if len(exiftool_args) >= 2 and exiftool_args[0] == "-config":
                config_args = exiftool_args[:2]
                exiftool_args = exiftool_args[2:]

            try:
                with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", delete=False, suffix=".txt") as tmp_file:
                    tmp_file_path = tmp_file.name
                    tmp_file_name = os.path.basename(tmp_file_path)
                    tmp_file_dir = os.path.dirname(tmp_file_path)

                    tmp_file.write("\n".join(exiftool_args))
            except Exception as e:
                raise FileException("M0", f"Failed to create an argfile. {e}")
            
            runProcess(EXIFTOOL_PATH, *config_args, "-charset", "filename=UTF8", "-@", tmp_file_name, cwd=tmp_file_dir)

            try:
                os.unlink(tmp_file_path)
            except Exception as e:
                raise FileException("M1", f"Failed to clean up an argfile. {e}")
            # ExifTool does not support UTF-8 paths on Windows, unless you put them in an argfile.
        case "Linux" | "Darwin":
            exiftool_args = list(args)
            config_args: list[str] = []
            if len(exiftool_args) >= 2 and exiftool_args[0] == "-config":
                config_args = exiftool_args[:2]
                exiftool_args = exiftool_args[2:]

            runProcess("exiftool", *config_args, *exiftool_args)
            # ExifTool is no longer included due to a bug in its handling of JPEG XL in the platform-independent Perl library.
            # If you try to process JPEG XL from Worker via an absolute path, you get:
            # (stderr): Warning: Install IO::Uncompress::Brotli to decode Brotli-compressed metadata
        # case "Darwin":
            # The problem described above is still an issue on macOS.
            # Do not enable unless it's fixed.
            # runProcess(EXIFTOOL_PATH, *args)
        case _:
            logging.error("[metadata - _runExifTool] Not implemented")

def isExifToolAvailable() -> tuple[bool, str]:
    """Checks if ExifTool is available and caches the result.

    Returns:
        tuple[bool, str]: (is_available, error_msg)
    """
    if Data.exiftool_available is not None:
        return (Data.exiftool_available, Data.exiftool_err_msg)

    match platform.system():
        case "Linux" | "Darwin":
            Data.exiftool_available = not "not found" in runProcessOutput("bash", "-c", "type exiftool")[1]
            if Data.exiftool_available == False:
                Data.exiftool_err_msg = "ExifTool not found. Please install ExifTool on your system and restart the program."
        case "Windows":
            proc_output = runProcessOutput(EXIFTOOL_PATH, "-ver")
            if proc_output[0].strip() == "" or "assertion failed" in proc_output[1]:
                Data.exiftool_available = False
                Data.exiftool_err_msg = "Please reinstall this program in a location without special characters to use ExifTool."
            else:
                Data.exiftool_available = True
        case _:     # Darwin
            Data.exiftool_available = True
   
    return (Data.exiftool_available, Data.exiftool_err_msg)
        
def getArgs(encoder, mode, jpg_to_jxl_lossless=False) -> list[str]:
    """Return metadata arguments for the specified encoder.

    Example Usage:
        args = []
        args.extend(getArgs(encoder, mode))
    """
    match mode:
        case "Encoder - Wipe":
            if encoder == CJXL_PATH:
                if not jpg_to_jxl_lossless:
                    return ["-x strip=exif", "-x strip=xmp", "-x strip=jumbf"]    
                else:
                    return []
            elif encoder == IMAGE_MAGICK_PATH:
                return ["-strip"]
            elif encoder == AVIFENC_PATH:
                return  ["--ignore-exif", "--ignore-xmp"]
            elif encoder == OXIPNG_PATH:
                return ["--strip safe"]
            else:
                return []   # DJXL, CJPEGLI, AVIFDEC - unavailable or undocumented
        case "Encoder - Preserve":
            return []   # Encoders preserve metadata by default
        case _:
            return []
