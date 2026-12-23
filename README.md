# Playcut

Editor de vídeo simples para Windows. Corta vídeos, junta vários em um só e ajusta o som. Exporta em MP4.

## Como usar

Abra o **Playcut** pelo Menu Iniciar e arraste os vídeos para a janela.

- **Cortar:** leve a linha vermelha até o começo da parte ruim e clique em **Dividir aqui**. Repita no fim dela, clique na parte ruim e em **Apagar trecho**.
- **Juntar:** adicione os vídeos e use **Mover** para mudar a ordem.
- **Som:** clique no trecho e ajuste volume, mudo e começo ou fim suave no painel ao lado.

O vídeo original nunca é alterado. O exportado usa o tamanho do primeiro trecho.

| Tecla | Ação |
| --- | --- |
| Espaço | Tocar ou pausar |
| S | Dividir |
| Delete | Apagar trecho |
| Ctrl+Z | Desfazer |
| Setas | Um quadro (com Shift, um segundo) |

## Instalar

Rode o `Playcut-Setup.exe`. Não precisa de administrador nem de Python.

## Mexer no código

Precisa do Python 3.13 e, para o instalador, do Inno Setup 6.

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt pyinstaller pillow
.venv\Scripts\python tests\test_editor.py
.venv\Scripts\python instalador\gerar.py
```

O instalador sai em `dist/`.

Feito com Python, PySide6 e ffmpeg.
