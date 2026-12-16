"""Route structured inquiries while keeping the first complete offer per domain."""
import re
import unicodedata
from urllib.parse import urlsplit


def classify(row: dict[str, str], seen: dict) -> str:
    name = unicodedata.normalize("NFKC", row["company"]).casefold()
    name = re.sub(r"[\s.,，。-]", "", name)
    try:
        source = urlsplit(row["source"])
        host = source.hostname
    except ValueError:
        return "复核"
    if not name or not host or source.scheme != "https" or host != row["domain"].strip().lower():
        return "复核"
    if host in seen and seen[host][0] != name:
        return "复核"
    if host not in seen and any(old[0] == name for old in seen.values()):
        return "复核"

    product, qty = row["product"].strip().casefold(), row["qty"].strip()
    if not product or not re.fullmatch("[1-9][0-9]*", qty):
        return "补问"
    current = (name, product, qty)
    if host in seen:
        return "重复" if seen[host] == current else "复核"
    seen[host] = current
    return "跟进"
