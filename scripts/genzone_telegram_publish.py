"""Telegram channel publisher. Disabled until explicit activation. Never share drafts."""
import argparse
import json
import os
import re
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request
from genzone_facebook_publish import MissingCover, OPENER, public_articles, prepare_photo, normalize_url
from genzone_social_preview import ROME

BRANCH="social-telegram-state"

class TelegramError(RuntimeError):
    pass

def api(token, method, data=None):
    if not re.fullmatch(r"\d+:[A-Za-z0-9_-]{20,}",token):
        raise TelegramError("Invalid bot token format")
    if method not in {"getMe","getChat","getChatMember","sendPhoto","sendMessage"}:
        raise TelegramError("Unsupported API method")
    try:
        req=Request("https://api.telegram.org/bot"+token+"/"+method,
                    data=urlencode(data or {}).encode(),
                    headers={"Accept":"application/json","User-Agent":"GENZONE channel distribution"})
        with OPENER.open(req,timeout=35) as res:
            payload=json.loads(res.read(2_000_000))
        if not isinstance(payload,dict) or payload.get("ok") is not True:
            raise TelegramError("Telegram API rejected request")
        return payload["result"]
    except Exception:
        # Never expose the request URL, bot token or response body in logs.
        raise TelegramError("Telegram API request failed: "+method) from None

def verify_channel(token, chat):
    if not re.fullmatch(r"(?:@[A-Za-z][A-Za-z0-9_]{4,31}|-100\d{5,16})",chat):
        raise TelegramError("Use a channel username or numeric channel ID")
    me=api(token,"getMe")
    target=api(token,"getChat",{"chat_id":chat})
    if me.get("is_bot") is not True or target.get("type")!="channel" or not isinstance(target.get("id"),int):
        raise TelegramError("Bot or broadcast channel identity not verified")
    expected=os.environ.get("TELEGRAM_EXPECTED_USERNAME","").strip().lstrip("@").casefold()
    if expected and str(target.get("username","")).casefold()!=expected:
        raise TelegramError("Configured channel does not match the official GENZONE username")
    member=api(token,"getChatMember",{"chat_id":target["id"],"user_id":me["id"]})
    if member.get("status") not in ("administrator","creator") or (member.get("status")!="creator" and member.get("can_post_messages") is not True):
        raise TelegramError("Bot cannot publish to the channel")
    return target["id"]

def candidates(rows,state,now,limit=5):
    if any(e.get("status") not in ("sent","pending","uncertain") for e in state["entries"].values()):
        raise TelegramError("Unknown delivery state")
    since=max(datetime.fromisoformat(state["activated_at"]),now-timedelta(hours=24))
    seen={e["url"] for e in state["entries"].values()}
    out=[]
    for row in rows:
        url=normalize_url(row["url"])
        if not url or url in seen or row["id"] in state["entries"]:continue
        if not since<=datetime.fromisoformat(row["date"])<=now:continue
        out.append(row);seen.add(url)
    return out[:max(1,min(15,int(limit)))]

class Ledger:
    filename = "telegram-distribution-state.json"
    branch = BRANCH
    service = "Telegram"

    def __init__(self,directory,channel,now):
        self.dir=Path(directory)
        self.file=self.dir/self.filename
        if self.file.exists():
            self.data=json.loads(self.file.read_text(encoding="utf-8"))
            if self.data.get("version")!=1 or self.data.get("channel_id")!=channel or not isinstance(self.data.get("entries"),dict):
                raise TelegramError("Ledger invalid or bound to another channel")
            datetime.fromisoformat(self.data["activated_at"])
        else:
            self.data={"version":1,"channel_id":channel,"activated_at":now.isoformat(),"entries":{}}
            self.save()
    def git(self,*args):
        subprocess.run(["git","-C",str(self.dir),*args],check=True)
    def save(self):
        self.file.write_text(json.dumps(self.data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        self.git("add",self.file.name)
        self.git("-c","user.name=GenZone Automation","-c","user.email=41898282+github-actions[bot]@users.noreply.github.com","commit","-m",f"Record {self.service} delivery [skip ci]")
        self.git("push","origin","HEAD:refs/heads/"+self.branch)
    def set(self,row,status,**extra):
        self.data["entries"][row["id"]]={"url":normalize_url(row["url"]),"status":status,"updated":datetime.now(timezone.utc).isoformat(),**extra}
        self.save()

def run(token,chat,mode,directory):
    if mode=="disabled":
        print("TELEGRAM DISABLED: no calls, no posts")
        return
    if not token or not chat:
        raise TelegramError("Configure TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID in GitHub Secrets")
    channel=verify_channel(token,chat)
    print("TELEGRAM CHANNEL VERIFIED: posting rights confirmed",flush=True)
    if mode=="check":
        print("READ ONLY CHECK: no message sent")
        return
    now=datetime.now(ROME)
    ledger=Ledger(directory,channel,now)
    rows=public_articles(max(datetime.fromisoformat(ledger.data["activated_at"]),now-timedelta(hours=24)),now)
    limit=max(1,min(15,int(os.environ.get("GENZONE_SOCIAL_BATCH_LIMIT","5"))))
    todo=candidates(rows,ledger.data,now,limit)
    print("TELEGRAM VERIFIED PUBLIC CANDIDATES:",len(todo),flush=True)
    blocked=[]
    for row in todo:
        try:
            photo=prepare_photo(row)
        except MissingCover:
            photo=None
        except (RuntimeError,ValueError,TypeError):
            blocked.append(row["id"])
            continue
        tracked=row["url"]+"?utm_source=telegram&utm_medium=social&utm_campaign=genzone"
        caption=photo["caption"].replace(row["url"],tracked) if photo else ""
        use_photo=bool(photo and len(caption.encode("utf-16-le"))//2<=1024)
        if use_photo:
            method="sendPhoto"
            payload={"chat_id":channel,"photo":photo["url"],"caption":caption}
        else:
            method="sendMessage"
            payload={"chat_id":channel,"text":row["message"].replace(row["url"],tracked)}
        ledger.set(row,"pending")
        try:
            result=api(token,method,payload)
            if result.get("chat",{}).get("id")!=channel or not isinstance(result.get("message_id"),int) or (use_photo and not result.get("photo")):
                raise TelegramError("Message confirmation incomplete")
        except Exception:
            ledger.set(row,"uncertain")
            raise TelegramError("Delivery uncertain; manual reconciliation required") from None
        ledger.set(row,"sent",message_id=result["message_id"])
        print("TELEGRAM CONFIRMED:",method,"article",row["id"],"message",result["message_id"],flush=True)
    if blocked:
        raise TelegramError("Media not verified for articles: "+",".join(blocked))

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--mode",choices=("disabled","check","publish"),required=True)
    p.add_argument("--state-dir",default="")
    args=p.parse_args()
    run(os.environ.get("TELEGRAM_BOT_TOKEN","").strip(),os.environ.get("TELEGRAM_CHAT_ID","").strip(),args.mode,args.state_dir)
