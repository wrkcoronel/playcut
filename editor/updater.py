import hashlib
import json
import os
import re
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QObject, QProcess, QUrl, Signal
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest

from editor import VERSION

LATEST_RELEASE_URL = (
    "https://api.github.com/repos/wrkcoronel/playcut/releases/latest"
)
INSTALLER_NAME = "Playcut-Setup.exe"
INSTALLER_OPTIONS = ["/SILENT", "/NORESTART", "/CLOSEAPPLICATIONS", "/ABRIR=1"]
DOWNLOAD_FOLDER_PREFIX = "playcut_atualizacao_"
CHECK_TIMEOUT_MILLISECONDS = 10_000
DOWNLOAD_TIMEOUT_MILLISECONDS = 30_000


@dataclass(frozen=True)
class Release:
    version: str
    url: str
    sha256: str


class Updater(QObject):
    """Procura uma versão nova nas Releases do GitHub e baixa o instalador."""

    found = Signal(object)
    progressed = Signal(int)
    downloaded = Signal(str)
    failed = Signal()

    def __init__(self, parent: QObject, release_url: str = LATEST_RELEASE_URL) -> None:
        super().__init__(parent)
        self._release_url = release_url
        self._network = QNetworkAccessManager(self)
        self._download: QNetworkReply | None = None

    def check(self) -> None:
        _remove_old_downloads()
        reply = self._get(self._release_url, CHECK_TIMEOUT_MILLISECONDS)
        reply.finished.connect(lambda: self._on_checked(reply))

    def download(self, release: Release) -> None:
        reply = self._get(release.url, DOWNLOAD_TIMEOUT_MILLISECONDS)
        self._download = reply
        reply.downloadProgress.connect(self._on_progress)
        reply.finished.connect(lambda: self._on_downloaded(reply, release))

    def cancel(self) -> None:
        if self._download is not None:
            self._download.abort()

    def _get(self, url: str, timeout: int) -> QNetworkReply:
        request = QNetworkRequest(QUrl(url))
        request.setHeader(
            QNetworkRequest.KnownHeaders.UserAgentHeader, f"Playcut/{VERSION}"
        )
        request.setTransferTimeout(timeout)
        return self._network.get(request)

    def _on_checked(self, reply: QNetworkReply) -> None:
        reply.deleteLater()
        if reply.error() != QNetworkReply.NetworkError.NoError:
            return
        release = parse_release(bytes(reply.readAll()))
        if release is not None and is_newer(release.version, VERSION):
            self.found.emit(release)

    def _on_progress(self, received: int, total: int) -> None:
        if total > 0:
            self.progressed.emit(int(100 * received / total))

    def _on_downloaded(self, reply: QNetworkReply, release: Release) -> None:
        self._download = None
        reply.deleteLater()
        error = reply.error()
        if error == QNetworkReply.NetworkError.OperationCanceledError:
            return
        data = bytes(reply.readAll())
        is_intact = hashlib.sha256(data).hexdigest() == release.sha256
        if error != QNetworkReply.NetworkError.NoError or not is_intact:
            self.failed.emit()
            return
        try:
            folder = tempfile.mkdtemp(prefix=DOWNLOAD_FOLDER_PREFIX)
            path = os.path.join(folder, INSTALLER_NAME)
            with open(path, "wb") as file:
                file.write(data)
        except OSError:
            self.failed.emit()
            return
        self.downloaded.emit(path)


def parse_release(data: bytes) -> Release | None:
    try:
        report = json.loads(data)
        version = report["tag_name"].removeprefix("v")
        installer = next(
            asset for asset in report["assets"] if asset["name"] == INSTALLER_NAME
        )
        method, _, sha256 = installer["digest"].partition(":")
        url = installer["browser_download_url"]
    except (ValueError, KeyError, TypeError, AttributeError, StopIteration):
        return None
    if method != "sha256" or not re.fullmatch(r"\d+(\.\d+)*", version):
        return None
    return Release(version, url, sha256)


def is_newer(version: str, current: str) -> bool:
    return _numbers(version) > _numbers(current)


def run_installer(path: str) -> bool:
    started, _process_id = QProcess.startDetached(path, INSTALLER_OPTIONS)
    return started


def _remove_old_downloads() -> None:
    for folder in Path(tempfile.gettempdir()).glob(f"{DOWNLOAD_FOLDER_PREFIX}*"):
        shutil.rmtree(folder, ignore_errors=True)


def _numbers(version: str) -> tuple[int, ...]:
    return tuple(int(part) for part in version.split("."))
