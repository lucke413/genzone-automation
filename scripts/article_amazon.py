"""Author-approved Amazon product cards for original Gen-Zone editorial articles.
No scraped prices, no fake discounts, no unsolicited product suggestions.
The WordPress shortcode renders only with a verified, directly relevant ASIN.
"""
import re
from html import escape

_ASIN=re.compile(r"^[A-Z0-9]{10}$")

def validate_amazon(items):
    if items is None:return []
    if not isinstance(items,list):return ["amazon must be a list"]
    if len(items)>3:return ["at most three relevant products per article"]
    issues=[]
    for i, item in enumerate(items):
        if not isinstance(item,dict):
            issues.append(f"amazon[{i}] is not an object");continue
        if not _ASIN.fullmatch(str(item.get("asin","")).upper()):
            issues.append(f"amazon[{i}] ASIN invalid")
        if not item.get("relevance_confirmed") or not item.get("affiliate_disclosure"):
            issues.append(f"amazon[{i}] relevance/disclosure not approved")
        if len(str(item.get("title","")).strip())<4 or len(str(item.get("context","")).strip())<12:
            issues.append(f"amazon[{i}] missing product name and contextual reason")
        if "price" in item or "discount" in item:
            issues.append(f"amazon[{i}] no unverified prices or discounts")
        if any('"' in str(item.get(k,"")) or '\n' in str(item.get(k,"")) or '[' in str(item.get(k,""))
               for k in ("title","context")):
            issues.append(f"amazon[{i}] unsupported shortcode characters")
    return issues

def amazon_blocks(items):
    issues=validate_amazon(items)
    if issues:raise ValueError("; ".join(issues))
    if not items:return ""
    return "\n".join(
        '[gz_amazon_pick asin="{asin}" title="{title}" context="{context}" approved="yes"]'.format(
           asin=str(item["asin"]).upper(),
           title=escape(item["title"].strip(),quote=True),
           context=escape(item["context"].strip(),quote=True),
        ) for item in items)
