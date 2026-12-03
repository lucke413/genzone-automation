"""Commercial reuse licenses; validate against the actual Commons license URL."""
import re
from urllib.parse import urlsplit
LICENSES={"CC0":"https://creativecommons.org/publicdomain/zero/1.0/"}
for v in ("2.0","2.5","3.0","4.0"):
    LICENSES["CC BY "+v]="https://creativecommons.org/licenses/by/"+v+"/"
    LICENSES["CC BY-SA "+v]="https://creativecommons.org/licenses/by-sa/"+v+"/"
def license_name(value):
    return "CC0" if value in ("CC0","CC0 1.0","CC0 1.0 Universal") else value
def matches_license(label,url):
    label=license_name(label)
    try:
        p=urlsplit(url)
        path=re.sub(r"/deed(?:\.[a-zA-Z-]+)?/?$","/",p.path).rstrip("/")+"/"
        return bool(label in LICENSES and p.scheme in ("http","https") and p.netloc=="creativecommons.org" and not p.query and not p.fragment and path==urlsplit(LICENSES[label]).path)
    except (TypeError,ValueError,AttributeError):return False
