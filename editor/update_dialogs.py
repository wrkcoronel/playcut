from PySide6.QtCore import QObject, Qt
from PySide6.QtWidgets import QMessageBox, QProgressDialog, QWidget

from editor import VERSION
from editor.language import translate
from editor.updater import Release, Updater, run_installer


class UpdateDialogs(QObject):
    def __init__(self, window: QWidget, updater: Updater) -> None:
        super().__init__(window)
        self._window = window
        self._updater = updater
        self._progress: QProgressDialog | None = None
        updater.found.connect(self._offer)
        updater.progressed.connect(self._show_progress)
        updater.downloaded.connect(self._install)
        updater.failed.connect(self._on_failed)

    def _offer(self, release: Release) -> None:
        box = QMessageBox(self._window)
        box.setIcon(QMessageBox.Icon.Information)
        box.setWindowTitle(translate("Atualização"))
        box.setText(
            f"{translate('Tem uma versão nova do Playcut:')} {release.version}\n"
            f"{translate('A sua é a')} {VERSION}."
        )
        role = QMessageBox.ButtonRole
        update_button = box.addButton(translate("Atualizar"), role.AcceptRole)
        box.addButton(translate("Depois"), role.RejectRole)
        box.exec()
        if box.clickedButton() is update_button:
            self._start_download(release)

    def _start_download(self, release: Release) -> None:
        self._progress = QProgressDialog(
            translate("Baixando a atualização..."),
            translate("Cancelar"),
            0,
            100,
            self._window,
        )
        self._progress.setWindowTitle(translate("Atualização"))
        self._progress.setWindowModality(Qt.WindowModality.WindowModal)
        self._progress.setMinimumDuration(0)
        self._progress.setAutoClose(False)
        self._progress.setAutoReset(False)
        self._progress.canceled.connect(self._cancel)
        self._progress.setValue(0)
        self._updater.download(release)

    def _show_progress(self, percent: int) -> None:
        if self._progress is not None:
            self._progress.setValue(percent)

    def _cancel(self) -> None:
        self._close_progress()
        self._updater.cancel()

    def _install(self, path: str) -> None:
        self._close_progress()
        if self._window.close() and not run_installer(path):
            self._window.show()
            self._on_failed()

    def _on_failed(self) -> None:
        self._close_progress()
        message = "Não consegui atualizar agora. Tente de novo mais tarde."
        QMessageBox.warning(
            self._window, translate("Atualização"), translate(message)
        )

    def _close_progress(self) -> None:
        if self._progress is not None:
            self._progress.blockSignals(True)
            self._progress.close()
            self._progress.deleteLater()
            self._progress = None
