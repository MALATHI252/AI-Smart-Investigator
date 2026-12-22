from ddgs import DDGS
def search_web(query, max_results=5):
    if not query or not query.strip():
        raise ValueError("Search query cannot be empty.")
    if len(query) > 300:
        raise ValueError("Search query is too long.")
    try:
        with DDGS() as ddgs:
            results = list(
                ddgs.text(
                    query,
                    max_results=max_results
                )
            )
        formatted_results = []
        for result in results:
            formatted_results.append({
                "title": result.get("title", ""),
                "url": result.get("href", ""),
                "snippet": result.get("body", "")
            })
        return formatted_results
    except Exception as error:
        # No results is not a server error
        if "no results found" in str(error).lower():
            return []
        raise RuntimeError(
            f"Web search failed: {error}"
        )
