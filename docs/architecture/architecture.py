"""README のアーキテクチャ図を生成する。

AWS 公式アイコン（Architecture Icons）を同梱した `diagrams` ライブラリを使う。
graphviz が必要（macOS: `brew install graphviz`）。

    python3 -m venv .venv && .venv/bin/pip install diagrams
    .venv/bin/python docs/architecture/architecture.py

出力: docs/architecture/architecture.png
"""

from pathlib import Path

from diagrams import Cluster, Diagram, Edge
from diagrams.aws.compute import LambdaFunction
from diagrams.aws.database import DynamodbTable
from diagrams.aws.integration import EventbridgeScheduler
from diagrams.aws.ml import Bedrock
from diagrams.aws.mobile import APIGateway
from diagrams.aws.network import CloudFront, Route53
from diagrams.aws.security import Cognito
from diagrams.aws.storage import S3
from diagrams.aws.general import TraditionalServer, Users
from diagrams.custom import Custom
from diagrams.programming.framework import Nextjs

FONT = "Hiragino Sans"
OUT = Path(__file__).with_name("architecture")
# diagrams に無いロゴ。simple-icons (CC0) の SVG を PNG にしたもの
EXPO_ICON = str(Path(__file__).with_name("icons") / "expo.png")

graph_attr = {
    "fontname": FONT,
    "fontsize": "22",
    "pad": "0.4",
    "nodesep": "0.7",
    "ranksep": "1.1",
    "splines": "spline",
    "bgcolor": "white",
}
node_attr = {"fontname": FONT, "fontsize": "13"}
edge_attr = {"fontname": FONT, "fontsize": "11"}
cluster_attr = {"fontname": FONT, "fontsize": "15", "margin": "18"}

# 色覚に頼らないよう、線は色を変えずラベルと線種（画像配信は太線、週次バッチは点線）で区別する
batch = {"style": "dashed"}

with Diagram(
    "ご当地ちいかわコレクション",
    filename=str(OUT),
    outformat="png",
    show=False,
    direction="LR",
    graph_attr=graph_attr,
    node_attr=node_attr,
    edge_attr=edge_attr,
):
    family = Users("家族")

    with Cluster("クライアント", graph_attr=cluster_attr):
        web = Nextjs("Web\nNext.js 15\n(静的エクスポート)")
        mobile = Custom("モバイル\nExpo / React Native", EXPO_ICON)

    site = TraditionalServer("外部の販売サイト\n(ご当地ちいかわ)")

    with Cluster("AWS (ap-northeast-1)", graph_attr=cluster_attr):
        dns = Route53("Route 53")
        auth = Cognito("Cognito\nユーザープール")

        with Cluster("配信 (Terraform)", graph_attr=cluster_attr):
            cdn = CloudFront("CloudFront\n/ と /images/*")
            static = S3("S3\n静的サイト")
            images = S3("S3\n商品画像")

        with Cluster("自動収集 (SAM)", graph_attr=cluster_attr):
            schedule = EventbridgeScheduler("EventBridge\nScheduler\n毎週月 9:00 JST")
            scraper_fn = LambdaFunction("chiikawa-scraper\nPython 3.12")

        with Cluster("API (SAM)", graph_attr=cluster_attr):
            api = APIGateway("API Gateway\nHTTP API\nCognito JWT")
            api_fn = LambdaFunction("chiikawa-api\nJava 21 SnapStart\n/items 系")
            scan_fn = LambdaFunction("chiikawa-scanner\nPython 3.12\nPOST /scan")

        with Cluster("データ (Terraform)", graph_attr=cluster_attr):
            master = DynamodbTable("ChiikawaMaster\n商品マスタ")
            collection = DynamodbTable("UserCollection\n所持状況")

        with Cluster("Amazon Bedrock", graph_attr=cluster_attr):
            haiku = Bedrock("Claude Haiku 4.5\nキャラ・地域判定")
            sonnet = Bedrock("Claude Sonnet 4.5\n写真スキャン")


    # 利用者のリクエスト
    family >> [web, mobile]
    family >> Edge(style="invis") >> site  # 販売サイトをクライアントと同じ列に置く
    web >> Edge(label="ログイン") >> auth
    mobile >> auth
    web >> Edge(label="HTTPS") >> dns >> cdn
    cdn >> static
    cdn >> Edge(style="bold", label="画像") >> images
    [web, mobile] >> Edge(label="REST + JWT") >> api
    api >> api_fn >> [master, collection]
    api >> scan_fn
    scan_fn >> sonnet
    scan_fn >> Edge(label="Scan") >> master

    # 週次の自動収集
    schedule >> Edge(**batch) >> scraper_fn
    site >> Edge(label="巡回・画像DL", dir="back", constraint="false", **batch) >> scraper_fn
    scraper_fn >> Edge(**batch) >> haiku
    scraper_fn >> Edge(label="切り出し画像", **batch) >> images
    scraper_fn >> Edge(label="PutItem", **batch) >> master
