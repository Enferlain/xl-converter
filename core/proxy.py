import os

from data.constants import (
    ALLOWED_INPUT_AVIFENC,
    ALLOWED_INPUT_CJPEGLI,
    ALLOWED_INPUT_CJXL,
    ALLOWED_INPUT_IMAGE_MAGICK,
)
from core.convert import getDecoder, runBinary
from core.exceptions import FileException
from core.pathing import getUniqueTmpFilePath


class Proxy:
    def __init__(self):
        self.proxy_path = None

    def isProxyNeeded(self, _format: str, src_ext: str, jpegli: bool = False, downscaling_enabled: bool = False) -> bool:
        if _format == "Smallest Lossless":
            return True
        if _format == "PNG":
            return False

        if downscaling_enabled:
            return src_ext not in ALLOWED_INPUT_IMAGE_MAGICK

        match _format:
            case "JPEG XL":
                if src_ext in ALLOWED_INPUT_CJXL:
                    return False
            case "AVIF":
                if src_ext in ALLOWED_INPUT_AVIFENC:
                    return False
            case "WebP":
                if src_ext in ALLOWED_INPUT_IMAGE_MAGICK:
                    return False
            case "JPEG":
                if jpegli and src_ext in ALLOWED_INPUT_CJPEGLI:
                    return False
                if not jpegli and src_ext in ALLOWED_INPUT_IMAGE_MAGICK:
                    return False
            case "Lossless JPEG Transcoding":
                return False
            case "JPEG Reconstruction":
                return False
            case _:
                raise FileException("Proxy0", f"Unrecognized format ({src_ext})")

        return True

    def generate(self, src: str, src_ext: str, dst_dir: str, file_name: str, n: int, mutex) -> str:
        """Generate a proxy image. Can raise CancellationException and FileException."""
        with mutex:
            self.proxy_path = getUniqueTmpFilePath(dst_dir, "png")

        stdout, stderr = runBinary(
            getDecoder(src_ext),
            [],
            src,
            self.proxy_path,
            delete_if_canceled=[self.proxy_path],
        )

        if not os.path.isfile(self.proxy_path):
            raise FileException("Proxy1", f"Generating proxy failed. {stderr}")

        return self.proxy_path

    def getPath(self) -> str | None:
        return self.proxy_path

    def proxyExists(self) -> bool:
        return self.proxy_path is not None

    def cleanup(self) -> None:
        if self.proxy_path is not None:
            try:
                os.remove(self.proxy_path)
            except OSError as err:
                raise FileException("Proxy2", f"Failed to clean up proxy. {err}")
        self.proxy_path = None
