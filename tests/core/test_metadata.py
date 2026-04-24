from unittest.mock import patch, MagicMock
import zlib

import pytest

import core.metadata as metadata
import data.constants as constants
from core.exceptions import FileException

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


@pytest.mark.parametrize("src_ext,dst_ext,mode,expected", [
    ("png", "jpg", "Encoder - Preserve", True),
    ("jpg", "png", "Encoder - Preserve", True),
    ("png", "png", "Encoder - Preserve", True),
    ("jpg", "jxl", "Encoder - Preserve", False),
    ("png", "jpg", "ExifTool - Preserve", False),
])
def test_shouldAutoPreserveWithExifTool(src_ext, dst_ext, mode, expected):
    assert metadata.shouldAutoPreserveWithExifTool(src_ext, dst_ext, mode) is expected


@pytest.mark.parametrize("src_ext,dst_ext,mode,expected", [
    ("png", "jpg", "Encoder - Preserve", "ExifTool - Preserve"),
    ("jpg", "png", "Encoder - Preserve", "ExifTool - Preserve"),
    ("jpg", "jxl", "Encoder - Preserve", "Encoder - Preserve"),
    ("png", "jpg", "ExifTool - Preserve", "ExifTool - Preserve"),
])
def test_resolveMetadataMode(src_ext, dst_ext, mode, expected):
    assert metadata.resolveMetadataMode(src_ext, dst_ext, mode) == expected


@pytest.mark.parametrize("src_ext,dst_ext,mode,enabled,expected", [
    ("png", "jxl", "Encoder - Preserve", True, True),
    ("png", "jxl", "ExifTool - Preserve", True, True),
    ("png", "jxl", "Encoder - Wipe", True, False),
    ("png", "jpg", "Encoder - Preserve", True, False),
    ("png", "jxl", "Encoder - Preserve", False, False),
])
def test_shouldEmbedPngTextInJxlXmp(src_ext, dst_ext, mode, enabled, expected):
    assert metadata.shouldEmbedPngTextInJxlXmp(src_ext, dst_ext, mode, enabled=enabled) is expected


def test_getPngTextToXmpArgs():
    assert metadata.getPngTextToXmpArgs("/path/to/src.png", "/path/to/dst.jxl") == [
        "-m",
        "-tagsFromFile",
        "/path/to/src.png",
        "-XMP-dc:Description<PNG:Parameters",
        "/path/to/dst.jxl",
        "-overwrite_original",
    ]


def test_getPngTextToXmpMappings():
    assert metadata.getPngTextToXmpMappings("/path/to/src.png", "/path/to/dst.jxl") == [
        [
            "-m",
            "-tagsFromFile",
            "/path/to/src.png",
            "-XMP-dc:Description<PNG:Parameters",
            "/path/to/dst.jxl",
            "-overwrite_original",
        ],
        [
            "-m",
            "-tagsFromFile",
            "/path/to/src.png",
            "-XMP-dc:Description<PNG:Prompt",
            "/path/to/dst.jxl",
            "-overwrite_original",
        ],
        [
            "-m",
            "-tagsFromFile",
            "/path/to/src.png",
            "-XMP-xmp:Instructions<PNG:Workflow",
            "/path/to/dst.jxl",
            "-overwrite_original",
        ],
        [
            "-m",
            "-tagsFromFile",
            "/path/to/src.png",
            "-XMP-dc:Description<PNG:Comment",
            "/path/to/dst.jxl",
            "-overwrite_original",
        ],
        [
            "-m",
            "-tagsFromFile",
            "/path/to/src.png",
            "-XMP-dc:Description<PNG:Description",
            "/path/to/dst.jxl",
            "-overwrite_original",
        ],
    ]


@pytest.mark.parametrize("src_ext,dst_ext,mode,enabled,expected", [
    ("png", "jxl", "Encoder - Preserve", True, True),
    ("png", "jxl", "ExifTool - Preserve", True, True),
    ("png", "jxl", "Encoder - Wipe", True, False),
    ("png", "jpg", "Encoder - Preserve", True, False),
    ("png", "jxl", "Encoder - Preserve", False, False),
])
def test_shouldEmbedPngTextInJxlXlc(src_ext, dst_ext, mode, enabled, expected):
    assert metadata.shouldEmbedPngTextInJxlXlc(src_ext, dst_ext, mode, enabled=enabled) is expected


def _png_chunk(chunk_type: bytes, payload: bytes) -> bytes:
    return len(payload).to_bytes(4, "big") + chunk_type + payload + b"\x00\x00\x00\x00"


def _sample_png_bytes() -> bytes:
    return b"".join([
        metadata.PNG_SIG,
        _png_chunk(b"IHDR", b"\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00"),
        _png_chunk(b"tEXt", b"Parameters\x00prompt line"),
        _png_chunk(b"zTXt", b"Workflow\x00\x00" + zlib.compress(b'{\"nodes\":[]}')),
        _png_chunk(b"iTXt", b"Prompt\x00\x00\x00\x00\x00hello world"),
        _png_chunk(b"IEND", b""),
    ])


def test_readPngTextEntries(tmp_path):
    png_path = tmp_path / "sample.png"
    png_path.write_bytes(_sample_png_bytes())

    assert metadata.readPngTextEntries(str(png_path)) == {
        "Parameters": "prompt line",
        "Workflow": '{"nodes":[]}',
        "Prompt": "hello world",
    }


@pytest.mark.parametrize("name,expected", [
    ("Parameters", "Parameters"),
    ("Workflow-JSON", "Workflow-JSON"),
    ("123abc", "_23abc"),
    ("Prompt Value", "Prompt_Value"),
    ("xmlData", "Field_xmlData"),
    ("", "Field"),
])
def test_sanitizeXmpFieldName(name, expected):
    assert metadata.sanitizeXmpFieldName(name) == expected


def test_buildXlcXmpPacket():
    packet = metadata.buildXlcXmpPacket({
        "Parameters": "a < b",
        "Workflow-JSON": '{"foo":1}',
    })

    assert 'xmlns:xlc="' + metadata.XLC_NAMESPACE_URI + '"' in packet
    assert "<xlc:Parameters>a &lt; b</xlc:Parameters>" in packet
    assert '<xlc:Workflow-JSON>{"foo":1}</xlc:Workflow-JSON>' in packet


def test_embedPngTextInJxlXlc(tmp_path):
    png_path = tmp_path / "sample.png"
    png_path.write_bytes(_sample_png_bytes())

    with patch("core.metadata._runExifTool") as mock_run:
        metadata.embedPngTextInJxlXlc(str(png_path), "/path/to/out.jxl")

    args = mock_run.call_args.args
    assert args[0] == "-tagsFromFile"
    assert args[2] == "-XMP"
    assert args[3] == "/path/to/out.jxl"
    assert args[4] == "-overwrite_original"
