from dataclasses import dataclass

import requests

from data.constants import UPDATE_CHECKER_VER_FILE_URL, VERSION
from data.utils import parseVersion


SIMULATE_SERVER = False
SIMULATE_SERVER_JSON = {
    "latest_version": VERSION,
    "download_url": "https://codepoems.eu/xl-converter",
    "message": "",
    "message_url": "",
}


@dataclass
class UpdateInfo:
    latest_version: str
    download_url: str = ""
    message: str = ""
    message_url: str = ""

    @classmethod
    def fromJson(cls, json_data: dict) -> "UpdateInfo":
        if "latest_version" not in json_data:
            raise ValueError('Key "latest_version" not found in JSON response.')

        def getField(key: str) -> str:
            return str(json_data.get(key, ""))

        return cls(
            latest_version=getField("latest_version"),
            download_url=getField("download_url"),
            message=getField("message"),
            message_url=getField("message_url"),
        )


def fetchUpdateInfo() -> UpdateInfo:
    if SIMULATE_SERVER:
        return UpdateInfo.fromJson(SIMULATE_SERVER_JSON)

    response = requests.get(UPDATE_CHECKER_VER_FILE_URL, timeout=5)
    response.raise_for_status()
    return UpdateInfo.fromJson(response.json())


def isNewerVersionAvailable(remote_ver: str) -> bool:
    cur_ver = parseVersion(VERSION)
    remote_parsed = parseVersion(remote_ver)

    if cur_ver is None:
        raise ValueError("Failed to parse current version.")
    if remote_parsed is None:
        return True

    return remote_parsed > cur_ver
