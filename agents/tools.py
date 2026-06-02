"""Tool definitions for agents."""

import os
from pathlib import Path
from langchain_core.tools import tool

ALLOWED_DOC_DIR = Path(os.getenv("DOC_DIR", "./data/docs")).resolve()


def _get_tavily_config():
    """Get Tavily configuration from environment variables or database."""
    try:
        import db
        topic = db.get_config("tavily_topic", os.getenv("TAVILY_TOPIC", "news"))
        max_results = int(db.get_config("tavily_max_results", os.getenv("TAVILY_MAX_RESULTS", "5")))
        search_depth = db.get_config("tavily_search_depth", os.getenv("TAVILY_SEARCH_DEPTH", "advanced"))
    except Exception:
        topic = os.getenv("TAVILY_TOPIC", "news")
        max_results = int(os.getenv("TAVILY_MAX_RESULTS", "5"))
        search_depth = os.getenv("TAVILY_SEARCH_DEPTH", "advanced")
    return topic, max_results, search_depth


@tool
def web_search(query: str) -> str:
    """Search the web for information. Returns top results with titles, URLs, and content snippets."""
    api_key = os.getenv("TAVILY_API_KEY")
    if not api_key:
        return (
            f"[搜索不可用] 模拟搜索: {query}\n\n"
            "提示: 请在 .env 中配置 TAVILY_API_KEY 以启用真实网络搜索。\n"
            "获取方式: https://tavily.com → 注册 → 获取 API Key"
        )

    try:
        from tavily import TavilyClient
        client = TavilyClient(api_key=api_key)

        topic, max_results, search_depth = _get_tavily_config()

        results = client.search(
            query=query,
            max_results=max_results,
            search_depth=search_depth,
            topic=topic,
            include_answer=True,
        )

        lines = []

        answer = results.get("answer")
        if answer:
            lines.append(f"【综合回答】{answer}")

        for r in results.get("results", []):
            title = r.get("title", "")
            url = r.get("url", "")
            content = r.get("content", "")[:500]
            published = r.get("published_date", "")
            date_prefix = f"[{published}] " if published else ""
            lines.append(f"- {date_prefix}{title}\n  {url}\n  {content}")

        return "\n\n".join(lines) if lines else "未找到相关结果。"
    except Exception as e:
        return f"搜索出错: {e}"


@tool
def read_document(file_path: str) -> str:
    """Read a local document file (txt, md)."""
    try:
        resolved = Path(file_path).resolve()
        if not str(resolved).startswith(str(ALLOWED_DOC_DIR)):
            return "拒绝访问：文件路径不在允许的目录范围内"
        with open(resolved, "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return f"文件不存在: {file_path}"
    except Exception as e:
        return f"读取文件出错: {e}"


def get_all_tools():
    """Return all available tools."""
    return [web_search, read_document]
