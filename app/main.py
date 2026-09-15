"""
three.js アセット確認システム
================================
glTF/GLB形式の3Dアセットをブラウザ上で確認できるビューアです。
アセットがアートチーム(または自分自身)からTAに渡されたときに、
サイズ感・ポリゴン数・マテリアル構成をその場でチェックする用途を想定しています。

このファイル自体は静的ファイルを配信するだけのシンプルなFastAPIサーバーで、
ビューア本体のロジックはすべて static/index.html 内のthree.jsコードにあります。

起動方法:
    uv run uvicorn app.main:app --reload
"""

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_INDEX = BASE_DIR / "static" / "index.html"

app = FastAPI(title="three.js アセット確認システム")
app.mount("/samples", StaticFiles(directory=BASE_DIR / "samples"), name="samples")


@app.get("/")
def index():
    return FileResponse(STATIC_INDEX)
