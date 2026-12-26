"""Os textos do programa são escritos em português e traduzidos daqui."""

from PySide6.QtCore import QLibraryInfo, QLocale, QTranslator
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QAbstractButton, QApplication, QLabel, QWidget

from editor.settings import settings

SETTING_NAME = "idioma"
PORTUGUESE = "pt"
ENGLISH = "en"
LANGUAGES = {PORTUGUESE: "Português", ENGLISH: "English"}
ENGLISH_TEXTS = {
    # Menus e botões
    "Arquivo": "File",
    "Abrir...": "Open...",
    "Exportar...": "Export...",
    "Sair": "Exit",
    "Editar": "Edit",
    "Desfazer": "Undo",
    "Dividir aqui": "Split here",
    "Apagar": "Delete",
    "Apagar trecho": "Delete clip",
    "Apagar texto": "Delete text",
    "Mover para antes": "Move earlier",
    "Mover para depois": "Move later",
    "< Mover": "< Move",
    "Mover >": "Move >",
    "Inserir": "Insert",
    "Imagem...": "Image...",
    "Texto": "Text",
    "Adicionar texto": "Add text",
    "Áudio...": "Audio...",
    "Adicionar áudio": "Add audio",
    "Apagar áudio": "Delete audio",
    "Reproduzir": "Playback",
    "Tocar ou pausar": "Play or pause",
    "Quadro anterior": "Previous frame",
    "Próximo quadro": "Next frame",
    "Configurações": "Settings",
    "Duração das imagens novas": "New image duration",
    "Procurar atualizações ao abrir": "Check for updates on startup",
    "Tema": "Theme",
    "Preto": "Black",
    "Tinta no papel": "Ink on paper",
    "Idioma": "Language",
    "Cancelar": "Cancel",
    # Teclas mostradas nos menus
    "Espaço": "Space",
    "Seta esquerda": "Left arrow",
    "Seta direita": "Right arrow",
    # Janela principal
    "Nenhum vídeo aberto.": "No video open.",
    "Arraste vídeos ou imagens para cá ou clique em Abrir.": (
        "Drag videos or images here or click Open."
    ),
    "Zoom da linha do tempo": "Timeline zoom",
    "Linha do tempo vazia": "Empty timeline",
    "imagem": "image",
    "sem áudio": "no audio",
    "mudo": "muted",
    "som": "sound",
    # Painel de som
    "Som do trecho": "Clip sound",
    "Mudo": "Mute",
    "Começar suave": "Fade in",
    "Terminar suave": "Fade out",
    "Usar em todos": "Apply to all",
    "Volume do trecho": "Clip volume",
    "Acima de 100%: só no exportado": "Above 100%: only when exported",
    "Escolha um trecho": "Choose a clip",
    "Este trecho não tem áudio": "This clip has no audio",
    # Painel de áudio
    "Áudio": "Audio",
    "Volume do áudio": "Audio volume",
    "Começo do áudio": "Audio start",
    "Duração do áudio": "Audio duration",
    "O áudio toca a partir do ponto em que o vídeo está parado": (
        "The audio plays from the point where the video is stopped"
    ),
    "Abra um vídeo ou uma imagem antes de adicionar o áudio.": (
        "Open a video or an image before adding the audio."
    ),
    # Painel de imagem
    "Imagem": "Image",
    "Duração": "Duration",
    "Duração da imagem": "Image duration",
    "Usar em todas as imagens": "Apply to all images",
    # Painel de texto
    "Seu texto": "Your text",
    "Fonte": "Font",
    "Tamanho do texto": "Text size",
    "Estilo do texto": "Text style",
    "Negrito, itálico e sublinhado": "Bold, italic and underline",
    "Estilo": "Style",
    "Tudo": "All",
    "Negrito": "Bold",
    "Itálico": "Italic",
    "Sublinhado": "Underline",
    "Cor": "Color",
    "Cor do texto": "Text color",
    "Começa em": "Starts at",
    "Começo do texto": "Text start",
    "Duração do texto": "Text duration",
    "Começar na linha vermelha": "Start at the red line",
    "O texto aparece a partir do ponto em que o vídeo está parado": (
        "The text appears from the point where the video is stopped"
    ),
    # Arquivos e exportação
    "Vídeos, imagens e áudios": "Videos, images and audio",
    "Áudios": "Audio files",
    "Imagens": "Images",
    "Todos os arquivos": "All files",
    "Vídeo MP4": "MP4 video",
    "Abrir vídeos, imagens ou áudios": "Open videos, images or audio",
    "Adicionar imagens": "Add images",
    "editado": "edited",
    "Exportar": "Export",
    "Exportando": "Exporting",
    "Pronto": "Done",
    "Vídeo salvo em:": "Video saved to:",
    "Fechar": "Close",
    "Fechar agora? O que não foi exportado será perdido.": (
        "Close now? Anything not exported will be lost."
    ),
    # Atualização
    "Atualização": "Update",
    "Tem uma versão nova do Playcut:": "There is a new version of Playcut:",
    "A sua é a": "Yours is",
    "Atualizar": "Update now",
    "Depois": "Later",
    "Baixando a atualização...": "Downloading the update...",
    "Não consegui atualizar agora. Tente de novo mais tarde.": (
        "Could not update now. Try again later."
    ),
    # Erros
    "Não deu para abrir": "Could not open",
    "Não deu para tocar": "Could not play",
    "A exportação falhou": "Export failed",
    "Escolha outro nome, para não apagar o vídeo original.": (
        "Choose another name, so the original video is not erased."
    ),
    "Não consegui gravar os arquivos temporários.": (
        "Could not write the temporary files."
    ),
    "O ffmpeg não abriu.": "ffmpeg did not start.",
    "Não consegui abrir a imagem:": "Could not open the image:",
    "Não consegui salvar o arquivo:": "Could not save the file:",
    "Não consegui ler a duração deste arquivo.": (
        "Could not read the duration of this file."
    ),
    "Não consegui ler o tamanho da imagem deste arquivo.": (
        "Could not read the picture size of this file."
    ),
    "Não consegui abrir esta imagem.": "Could not open this image.",
    "Este arquivo não tem áudio.": "This file has no audio.",
    "Este arquivo não tem imagem de vídeo.": "This file has no video picture.",
}
PORTUGUESE_TEXTS = {english: text for text, english in ENGLISH_TEXTS.items()}

_active = PORTUGUESE
_qt_translator: QTranslator | None = None


def active_language() -> str:
    return _active


def translate(text: str) -> str:
    texts = ENGLISH_TEXTS if _active == ENGLISH else PORTUGUESE_TEXTS
    return texts.get(text, text)


def format_decimal(value: float, digits: int = 1) -> str:
    return localize_number(f"{value:.{digits}f}")


def localize_number(text: str) -> str:
    return text if _active == ENGLISH else text.replace(".", ",")


def use_language(language: str) -> None:
    global _active, _qt_translator
    _active = language
    QLocale.setDefault(_locale())
    if _qt_translator is not None:
        QApplication.removeTranslator(_qt_translator)
        _qt_translator = None
    if language == PORTUGUESE:
        translator = QTranslator(QApplication.instance())
        folder = QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)
        if translator.load(_locale(), "qtbase", "_", folder):
            QApplication.installTranslator(translator)
            _qt_translator = translator


def load_language() -> None:
    saved = settings().value(SETTING_NAME, PORTUGUESE)
    use_language(saved if saved in LANGUAGES else PORTUGUESE)


def save_language() -> None:
    settings().setValue(SETTING_NAME, _active)


def translate_window(window: QWidget) -> None:
    window.setLocale(_locale())
    for widget in window.findChildren(QWidget):
        if isinstance(widget, QLabel | QAbstractButton):
            widget.setText(translate(widget.text()))
        widget.setToolTip(translate(widget.toolTip()))
        widget.setAccessibleName(translate(widget.accessibleName()))
    for action in window.findChildren(QAction):
        text = "\t".join(translate(part) for part in action.text().split("\t"))
        action.setText(text)


def _locale() -> QLocale:
    return QLocale("en_US" if _active == ENGLISH else "pt_BR")
