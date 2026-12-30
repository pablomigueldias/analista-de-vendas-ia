from io import BytesIO
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

URL = "https://www.kaggle.com/api/v1/datasets/download/olistbr/brazilian-ecommerce"
PASTA = Path("data")
PEDACO = 256 * 1024
LARGURA = 30


def mostrar_barra(baixado, total):
    parte = baixado / total
    cheios = int(parte * LARGURA)
    barra = "█" * cheios + "░" * (LARGURA - cheios)
    print(
        f"\r{barra} {parte:4.0%}  {baixado / 1e6:.1f} de {total / 1e6:.1f} MB",
        end="",
        flush=True,
    )


print("Baixando os dados...")
conteudo = BytesIO()
with urlopen(URL) as resposta:
    total = int(resposta.headers["Content-Length"])
    while pedaco := resposta.read(PEDACO):
        conteudo.write(pedaco)
        mostrar_barra(conteudo.tell(), total)

print("\nExtraindo os arquivos...")
PASTA.mkdir(exist_ok=True)
with ZipFile(conteudo) as arquivo_zip:
    arquivo_zip.extractall(PASTA)

print(f"Pronto: {len(list(PASTA.glob('*.csv')))} arquivos em {PASTA}/")
