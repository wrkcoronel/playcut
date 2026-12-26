# Playcut

Editor de vídeo simples para Windows. Corta vídeos, junta vários em um só, põe imagens, textos e áudios e ajusta o som. Exporta em MP4.

## Como usar

Abra o **Playcut** pelo Menu Iniciar e arraste os vídeos para a janela.

- **Cortar:** leve a linha vermelha até o começo da parte ruim e clique em **Dividir aqui**. Repita no fim dela, clique na parte ruim e em **Apagar trecho**.
- **Juntar:** adicione os vídeos e use **Mover** para mudar a ordem.
- **Imagem:** adicione como um vídeo e escolha a **Duração** no painel ao lado.
- **Texto:** leve a linha vermelha até o momento e clique em **Adicionar texto**. Arraste o texto no vídeo para mudar o lugar e a barra dele na linha do tempo para mudar o tempo.
- **Configurações:** escolha o tema, o idioma (português ou inglês) e a duração das imagens novas.
- **Áudio:** clique em **Adicionar áudio** para pôr música ou narração por cima do vídeo. Vários áudios podem tocar juntos.
- **Som:** clique no trecho e ajuste volume, mudo e começo ou fim suave no painel ao lado.

O vídeo original nunca é alterado. O exportado usa o tamanho do primeiro vídeo.

| Tecla | Ação |
| --- | --- |
| Espaço | Tocar ou pausar |
| S | Dividir |
| T | Adicionar texto |
| A | Adicionar áudio |
| Delete | Apagar trecho, texto ou áudio |
| Ctrl+Z | Desfazer |
| Setas | Um quadro (com Shift, um segundo) |

## Instalar

Rode o `Playcut-Setup.exe`. Não precisa de administrador nem de Python.

Ao abrir, o Playcut avisa quando há uma versão nova e se atualiza se você aceitar.

## Mexer no código

Precisa do Python 3.13 e, para o instalador, do Inno Setup 6.

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt pyinstaller pillow
.venv\Scripts\python tests\test_editor.py
.venv\Scripts\python instalador\gerar.py
```

O instalador sai em `dist/`. Para lançar uma versão, mude o número em `editor/__init__.py` e publique o `Playcut-Setup.exe` em uma Release com a tag `v` mais o número.

Feito com Python, PySide6 e ffmpeg.
