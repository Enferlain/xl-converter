from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest

import core.metadata as metadata
import data.constants as constants
from core.exceptions import FileException
import struct
import zlib

def test_runExifTool():
    with (
        patch("core.metadata._runExifTool") as mock_run,
    ):
        metadata.runExifTool(
            "/path/to/src.jpg",
            "/path/to/dst.jpg",
            ["-tagsFromFile", "$src", "$dst", "-overwrite_original"],
        )
        mock_run.assert_called_once_with(
            "-tagsFromFile",
            "/path/to/src.jpg",
            "/path/to/dst.jpg",
            "-overwrite_original"
        )

@pytest.mark.parametrize("system", [ "Linux", "Darwin" ])
def test__runExifTool_posix(system):
    with (
        patch("platform.system", return_value=system),
        patch("core.metadata.runProcess") as mock_runProcess,
    ):
        et_args = "-arg1", "-arg2"
        metadata._runExifTool(et_args)
        mock_runProcess.assert_called_once_with("exiftool", et_args)

# def test__runExifTool_linux():
#     with (
#         patch("platform.system", return_value="Linux"),
#         patch("core.metadata.runProcess") as mock_runProcess,
#     ):
#         et_args = "-arg1", "-arg2"
#         metadata._runExifTool(et_args)
#         mock_runProcess.assert_called_once_with("exiftool", et_args)

# def test__runExifTool_darwin():
#     with (
#         patch("platform.system", return_value="Darwin"),
#         patch("core.metadata.runProcess") as mock_runProcess,
#         patch("core.metadata.EXIFTOOL_PATH", "/tmp/exiftool") as var_EXIFTOOL_PATH,
#     ):
#         et_args = "-arg1", "-arg2"
#         metadata._runExifTool(et_args)
#         mock_runProcess.assert_called_once_with(var_EXIFTOOL_PATH, et_args)

def test__runExifTool_windows():
    with (
        patch("platform.system", return_value="Windows"),
        patch("core.metadata.runProcess") as mock_run,
        patch("os.unlink") as mock_unlink,
        patch("tempfile.NamedTemporaryFile") as mock_tempfile,
        patch("os.path.basename", return_value="tmp_file_name"),
        patch("os.path.dirname", return_value="tmp_dir_name"),
    ):
        # Arrange
        mock_file = MagicMock()
        mock_file.name = "/tmp/xl-converter/test.txt"
        mock_tempfile.return_value.__enter__.return_value = mock_file
        
        # Run
        metadata._runExifTool("-arg1", "-arg2")

        # Assert
        mock_file.write.assert_called_once_with("-arg1\n-arg2")
        mock_unlink.assert_called_once_with("/tmp/xl-converter/test.txt")
        mock_run.assert_called_once_with(
            constants.EXIFTOOL_PATH,
            "-charset",
            "filename=UTF8",
            "-@",
            "tmp_file_name",
            cwd="tmp_dir_name",
        )

def test__runExifTool_windows_with_config():
    with (
        patch("platform.system", return_value="Windows"),
        patch("core.metadata.runProcess") as mock_run,
        patch("tempfile.NamedTemporaryFile") as mock_tmp,
    ):
        mock_context = mock_tmp.return_value.__enter__.return_value
        mock_context.name = "/tmp/tmp_dir_name/tmp_file_name.txt"

        metadata._runExifTool("-config", "/tmp/custom.config", "-arg1", "-arg2")

        mock_run.assert_called_once_with(
            constants.EXIFTOOL_PATH,
            "-config",
            "/tmp/custom.config",
            "-charset",
            "filename=UTF8",
            "-@",
            "tmp_file_name.txt",
            cwd="/tmp/tmp_dir_name",
        )
        mock_context.write.assert_called_once_with("-arg1\n-arg2")

def test__runExifTool_windows_cleanup_exc():
    with (
        patch("platform.system", return_value="Windows"),
        patch("core.metadata.runProcess"),
        patch("os.unlink"),
        patch("tempfile.NamedTemporaryFile") as mock_tempfile,
    ):
        mock_tempfile.side_effect = OSError("error")

        with pytest.raises(FileException) as exc:
            metadata._runExifTool("-arg1", "-arg2")
        assert "error" in str(exc.value)

def test__runExifTool_windows_file_exc():
    with (
        patch("platform.system", return_value="Windows"),
        patch("core.metadata.runProcess"),
        patch("os.unlink", side_effect=OSError("error")),
        patch("tempfile.NamedTemporaryFile") as mock_tempfile,
    ):
        mock_tempfile.return_value.__enter__.return_value = MagicMock()

        with pytest.raises(FileException) as exc:
            metadata._runExifTool("-arg1", "-arg2")
        assert "error" in str(exc.value)

@pytest.fixture
def reset_data():
    metadata.Data.exiftool_available = None
    metadata.Data.exiftool_err_msg = ""
    yield
    metadata.Data.exiftool_available = None
    metadata.Data.exiftool_err_msg = ""

@pytest.mark.parametrize("system, output, expected", [
    ("Linux", ("", "exiftool is /usr/bin/exiftool"), (True, "")),
    ("Linux", ("", "bash: type: exiftool: not found"), (False, "ExifTool not found.")),
    ("Darwin", ("", "exiftool is /usr/bin/exiftool"), (True, "")),
    ("Darwin", ("", "bash: type: exiftool: not found"), (False, "ExifTool not found.")),
    ("Windows", ("12.40",""), (True, "")),
    ("Windows", ("",""), (False, "Please reinstall this program")),
    ("Windows", ("","assertion failed"), (False, "Please reinstall this program")),
])
def test_isExifToolAvailable(reset_data, system, output, expected):
    with (
        patch("platform.system", return_value=system),
        patch("core.metadata.runProcessOutput", return_value=output)
    ):
        is_available, err_msg = metadata.isExifToolAvailable()
        assert is_available == expected[0]
        assert type(expected[1]) is str
        assert expected[1] in err_msg

def test_cached_data(reset_data):
    metadata.Data.exiftool_available = False
    metadata.Data.exiftool_err_msg = "Cached error"
    assert metadata.isExifToolAvailable() == (False, "Cached error")
    
    metadata.Data.exiftool_available = True
    metadata.Data.exiftool_err_msg = "No error"
    assert metadata.isExifToolAvailable() == (True, "No error")

@pytest.mark.parametrize("src_ext, dst_ext, mode, expected", [
    ("png", "jxl", "Encoder - Preserve", True),
    ("jpg", "png", "Encoder - Preserve", True),
    ("jpg", "jxl", "Encoder - Preserve", False),
    ("png", "jxl", "ExifTool - Preserve", False),
])
def test_shouldAutoPreserveWithExifTool(src_ext, dst_ext, mode, expected):
    assert metadata.shouldAutoPreserveWithExifTool(src_ext, dst_ext, mode) is expected

def test_resolveMetadataMode():
    assert metadata.resolveMetadataMode("png", "jxl", "Encoder - Preserve") == "ExifTool - Preserve"
    assert metadata.resolveMetadataMode("jpg", "jxl", "Encoder - Preserve") == "Encoder - Preserve"

@pytest.mark.parametrize("enabled, mode, expected", [
    (True, "Encoder - Preserve", True),
    (True, "ExifTool - Preserve", True),
    (False, "ExifTool - Preserve", False),
    (True, "Encoder - Wipe", False),
])
def test_shouldEmbedPngTextInJxl(enabled, mode, expected):
    assert metadata.shouldEmbedPngTextInJxlXmp("png", "jxl", mode, enabled=enabled) is expected
    assert metadata.shouldEmbedPngTextInJxlXlc("png", "jxl", mode, enabled=enabled) is expected

@pytest.mark.parametrize("name, expected", [
    ("", "Field"),
    ("1 invalid name", "__invalid_name"),
    ("xmlField", "Field_xmlField"),
    ("Prompt.Text", "Prompt.Text"),
])
def test_sanitizeXmpFieldName(name, expected):
    assert metadata.sanitizeXmpFieldName(name) == expected

def test_buildXlcXmpPacket():
    packet = metadata.buildXlcXmpPacket({"Prompt Text": "<value>"})
    assert metadata.XLC_NAMESPACE_URI in packet
    assert "<xlc:Prompt_Text>&lt;value&gt;</xlc:Prompt_Text>" in packet

def test_calculateMd5(tmp_path):
    src = tmp_path / "sample.bin"
    src.write_bytes(b"xl-converter")

    assert metadata.calculateMd5(str(src)) == "43999544f1efb142955c0d6a9024f858"

def test_getExifToolSourceMd5Args(tmp_path):
    src = tmp_path / "sample.bin"
    src.write_bytes(b"xl-converter")

    assert metadata.getExifToolSourceMd5Args(str(src), "ExifTool - Wipe") == []
    assert metadata.getExifToolSourceMd5Args(str(src), "ExifTool - Preserve") == [
        "-XMP-xmp:SourceMD5=43999544f1efb142955c0d6a9024f858",
    ]
    assert metadata.getExifToolSourceMd5ConfigArgs("ExifTool - Wipe") == []
    assert metadata.getExifToolSourceMd5ConfigArgs("ExifTool - Preserve") == [
        "-config",
        constants.EXIFTOOL_XLC_CONFIG_PATH,
    ]

def test_writeSourceMd5(tmp_path):
    src = tmp_path / "sample.bin"
    src.write_bytes(b"xl-converter")

    with patch("core.metadata._runExifTool") as mock_run:
        metadata.writeSourceMd5(str(src), "/tmp/output.jxl", "ExifTool - Preserve")

    mock_run.assert_called_once_with(
        "-config",
        constants.EXIFTOOL_XLC_CONFIG_PATH,
        "-XMP-xmp:SourceMD5=43999544f1efb142955c0d6a9024f858",
        "/tmp/output.jxl",
        "-overwrite_original",
    )

def _png_chunk(chunk_type: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + chunk_type + data + struct.pack(">I", zlib.crc32(chunk_type + data) & 0xFFFFFFFF)

def _write_png(path: Path) -> None:
    itxt_data = b"Workflow\x00\x00\x00\x00\x00node graph"
    png = b"".join([
        metadata.PNG_SIG,
        _png_chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)),
        _png_chunk(b"tEXt", b"Parameters\x00a prompt"),
        _png_chunk(b"zTXt", b"Comment\x00\x00" + zlib.compress(b"compressed comment")),
        _png_chunk(b"iTXt", itxt_data),
        _png_chunk(b"IDAT", zlib.compress(b"\x00\x00\x00")),
        _png_chunk(b"IEND", b""),
    ])
    path.write_bytes(png)

def test_readPngTextEntries(tmp_path):
    png_path = tmp_path / "sample.png"
    _write_png(png_path)

    assert metadata.readPngTextEntries(str(png_path)) == {
        "Parameters": "a prompt",
        "Comment": "compressed comment",
        "Workflow": "node graph",
    }

def test_readPngTextEntries_invalid_file(tmp_path):
    invalid_path = tmp_path / "not-png.bin"
    invalid_path.write_bytes(b"not a png")

    with pytest.raises(FileException) as exc:
        metadata.readPngTextEntries(str(invalid_path))
    assert exc.value.id == "M2"

def test_getPngTextToXmpMappings():
    mappings = metadata.getPngTextToXmpMappings("/tmp/src.png", "/tmp/dst.jxl")
    assert mappings[0] == [
        "-m",
        "-tagsFromFile",
        "/tmp/src.png",
        "-XMP-dc:Description<PNG:Parameters",
        "/tmp/dst.jxl",
        "-overwrite_original",
    ]
    assert mappings[2][3] == "-XMP-xmp:Instructions<PNG:Workflow"

def test_getPngTextToXmpMappingsForEntries():
    mappings = metadata.getPngTextToXmpMappingsForEntries(
        {"Prompt": "prompt", "Workflow": "workflow", "Description": "description"},
        "/tmp/src.png",
        "/tmp/dst.jxl",
    )
    assert mappings == [
        [
            "-m",
            "-tagsFromFile",
            "/tmp/src.png",
            "-XMP-dc:Description<PNG:Prompt",
            "/tmp/dst.jxl",
            "-overwrite_original",
        ],
        [
            "-m",
            "-tagsFromFile",
            "/tmp/src.png",
            "-XMP-xmp:Instructions<PNG:Workflow",
            "/tmp/dst.jxl",
            "-overwrite_original",
        ],
    ]

def test_embedPngTextInJxlXlc(tmp_path):
    png_path = tmp_path / "sample.png"
    _write_png(png_path)
    xmp_path = tmp_path / "sidecar.xmp"

    with (
        patch("core.metadata._runExifTool") as mock_run,
        patch("core.metadata.tempfile.NamedTemporaryFile") as mock_tempfile,
        patch("core.metadata.os.unlink") as mock_unlink,
    ):
        handle = MagicMock()
        handle.name = str(xmp_path)
        mock_tempfile.return_value.__enter__.return_value = handle

        metadata.embedPngTextInJxlXlc(str(png_path), "/tmp/output.jxl")

    handle.write.assert_called_once()
    mock_run.assert_called_once_with("-tagsFromFile", str(xmp_path), "-XMP", "/tmp/output.jxl", "-overwrite_original")
    mock_unlink.assert_called_once_with(str(xmp_path))

def test_embedPngTextEntriesInJxlXlc(tmp_path):
    xmp_path = tmp_path / "sidecar.xmp"

    with (
        patch("core.metadata._runExifTool") as mock_run,
        patch("core.metadata.tempfile.NamedTemporaryFile") as mock_tempfile,
        patch("core.metadata.os.unlink") as mock_unlink,
    ):
        handle = MagicMock()
        handle.name = str(xmp_path)
        mock_tempfile.return_value.__enter__.return_value = handle

        metadata.embedPngTextEntriesInJxlXlc({"Prompt": "hello"}, "/tmp/output.jxl")

    handle.write.assert_called_once()
    mock_run.assert_called_once_with("-tagsFromFile", str(xmp_path), "-XMP", "/tmp/output.jxl", "-overwrite_original")
    mock_unlink.assert_called_once_with(str(xmp_path))

@pytest.mark.parametrize("encoder, mode, jpg_to_jxl_lossless, expected", [
    ("any", "any", False, []),
    ("any", "Encoder - Preserve", False, []),
    ("any", "Encoder - Wipe", False, []),
    (constants.CJXL_PATH, "Encoder - Wipe", False, ["-x strip=exif", "-x strip=xmp", "-x strip=jumbf"]),
    (constants.CJXL_PATH, "Encoder - Wipe", True, []),
    (constants.IMAGE_MAGICK_PATH, "Encoder - Wipe", False, ["-strip"]),
    (constants.AVIFENC_PATH, "Encoder - Wipe", False, ["--ignore-exif", "--ignore-xmp"]),
    (constants.OXIPNG_PATH, "Encoder - Wipe", False, ["--strip safe"]),
])
def test_getArgs(encoder, mode, jpg_to_jxl_lossless, expected):
    assert metadata.getArgs(
        encoder, mode, jpg_to_jxl_lossless
    ) == expected
