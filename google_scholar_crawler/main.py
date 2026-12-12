from datetime import datetime, timezone
import json
import os
import sys

from scholarly import scholarly


def main():
    scholar_id = os.environ.get("GOOGLE_SCHOLAR_ID")

    if not scholar_id:
        print("错误：没有找到 GOOGLE_SCHOLAR_ID", file=sys.stderr)
        return 1

    print("不使用 ScraperAPI，直接访问 Google Scholar...")
    print("正在查找作者信息...")

    try:
        author = scholarly.search_author_id(scholar_id)

        if not author:
            raise RuntimeError("没有获取到作者信息")

        print("正在填充作者详细信息...")

        scholarly.fill(
            author,
            sections=["basics", "indices", "counts", "publications"],
        )

    except Exception as exc:
        print(
            f"Google Scholar 请求失败：{type(exc).__name__}: {exc}",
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
