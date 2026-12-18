"""Validate the public Studio snapshot, never execute a URL from a feed."""
import re

PRODUCTS = ("Launcher", "Packer", "Workmods", "Connect")


def rows(feed, language):
    products = feed.get("products") if isinstance(feed, dict) else None
    if not isinstance(products, dict):
        raise ValueError("Missing products")
    result = []
    for name in PRODUCTS:
        product = products.get(name.lower())
        repo = "Made-by-One/Devers-" + name
        if not isinstance(product, dict) or product.get("repo") != repo:
            raise ValueError("Unexpected product")
        version = product.get("version")
        if not isinstance(version, str) or not re.fullmatch(r"v?[0-9][0-9a-zA-Z.+_-]{0,40}", version):
            raise ValueError("Invalid version")
        summary = product.get("summary", {})
        if not isinstance(summary, dict):
            raise ValueError("Invalid summary")
        description = summary.get(language) or summary.get("en") or repo
        if not isinstance(description, str):
            raise ValueError("Invalid description")
        result.append((f"Devers {name}  ·  {version}", description[:140],
                       f"https://github.com/{repo}/releases/tag/{version}"))
    return result
