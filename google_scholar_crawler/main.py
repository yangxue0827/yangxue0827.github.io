from datetime import datetime, timezone
import json
import os
import sys

from scholarly import scholarly, ProxyGenerator
from scholarly._proxy_generator import MaxTriesExceededException


def main():
    scholar_id = os.environ.get("GOOGLE_SCHOLAR_ID")
    scraper_api_key = os.environ.get("SCRAPERAPI_KEY")

    if not scholar_id:
        print("错误：没有找到 GOOGLE_SCHOLAR_ID", file=sys.stderr)
        return 1

    if not scraper_api_key:
        print("错误：没有找到 SCRAPERAPI_KEY", file=sys.stderr)
        return 1

    print("正在配置 ScraperAPI...")

    pg = ProxyGenerator()

    try:
        # success = pg.ScraperAPI(scraper_api_key)
        success = pg.ScraperAPI(scraper_api_key, country_code="us", premium=True)

        if not success:
            raise RuntimeError("ScraperAPI 配置失败")

        # 两个位置都使用同一个代理，避免 scholarly 回退到不稳定的免费代理
        scholarly.use_proxy(pg, pg)

        print("正在查找作者信息...")
        author = scholarly.search_author_id(scholar_id)

        if not author:
            raise RuntimeError("没有获取到作者信息")

        print("正在填充作者详细信息...")
        scholarly.fill(
            author,
            sections=["basics", "indices", "counts", "publications"],
        )

    except MaxTriesExceededException as exc:
        print(f"Google Scholar 请求失败：{exc}", file=sys.stderr)
        return 1

    except Exception as exc:
        print(
            f"抓取过程发生异常：{type(exc).__name__}: {exc}",
            file=sys.stderr,
        )
        return 1

    if not author.get("name"):
        print("错误：作者信息不完整，没有作者姓名", file=sys.stderr)
        return 1

    publications = author.get("publications")

    if not isinstance(publications, list):
        print("错误：没有获取到论文列表", file=sys.stderr)
        return 1

    if len(publications) == 0:
        print("错误：论文列表为空，不写入结果文件", file=sys.stderr)
        return 1

    author["updated"] = datetime.now(timezone.utc).isoformat()

    # 将论文列表转换为原有网站使用的字典格式
    author["publications"] = {
        publication["author_pub_id"]: publication
        for publication in publications
        if publication.get("author_pub_id")
    }

    if len(author["publications"]) == 0:
        print("错误：没有有效的论文数据", file=sys.stderr)
        return 1

    print(f"成功获取 {len(author['publications'])} 篇论文")

    os.makedirs("results", exist_ok=True)

    print("正在保存作者数据...")
    with open("results/gs_data.json", "w", encoding="utf-8") as outfile:
        json.dump(
            author,
            outfile,
            ensure_ascii=False,
            indent=2,
        )

    shieldio_data = {
        "schemaVersion": 1,
        "label": "citations",
        "message": f"{author.get('citedby', 0)}",
    }

    print("正在保存 Shields.io 数据...")
    with open(
        "results/gs_data_shieldsio.json",
        "w",
        encoding="utf-8",
    ) as outfile:
        json.dump(
            shieldio_data,
            outfile,
            ensure_ascii=False,
            indent=2,
        )

    print("数据处理完成。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
