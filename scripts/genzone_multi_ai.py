"""Opt-in free-plan text routing and bounded metadata discovery for GENZONE.
No paid tiers, tools, image forwarding, approval decisions, or automatic quota retries.
Account owner must confirm provider hard stops; local caps are not billing verification.
"""
import json,os,re
from urllib.request import Request,build_opener,HTTPRedirectHandler
from urllib.error import HTTPError,URLError
from genzone_gemini import Client,GeminiError

GROQ_MODEL="openai/gpt-oss-120b"
CF_MODEL="@cf/openai/gpt-oss-120b"
GROQ_CAP=12
CF_CAP=4
TAVILY_CAP=4

def enabled():
    return os.environ.get("GENZONE_MULTI_AI_FREE_CONFIRMED","").lower()=="true"

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None

def post_json(url,key,payload):
    # All callers use fixed HTTPS endpoints. Never follow redirects with credentials.
    req=Request(url,data=json.dumps(payload,ensure_ascii=False).encode(),headers={"Authorization":"Bearer "+key,"Content-Type":"application/json","Accept":"application/json"})
    try:
        with build_opener(NoRedirect()).open(req,timeout=25) as response:
            data=response.read(1_000_001)
        if len(data)>1_000_000:raise GeminiError(0,"oversize provider response")
        result=json.loads(data)
        if not isinstance(result,dict):raise GeminiError(0,"invalid provider response")
        return result
    except HTTPError as exc:
        raise GeminiError(exc.code,"provider request rejected") from None
    except (URLError,TimeoutError,ValueError,OSError):
        raise GeminiError(0,"provider response or network failure") from None

class MultiClient(Client):
    """Only generation of draft text uses alternates; review/vision inherit Gemini."""
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.external_unavailable=set()
        self.external=[]
        if enabled():
            key=os.environ.get("GROQ_API_KEY","").strip()
            # Groq rejected both catalog and chat with 403; quarantine until a successful access check.
            if key and os.environ.get("GENZONE_GROQ_ENABLED","").lower()=="true":
                self.external.append(("groq",GROQ_MODEL,"https://api.groq.com/openai/v1/chat/completions",key,GROQ_CAP))
            key=os.environ.get("CLOUDFLARE_API_TOKEN","").strip()
            account=os.environ.get("CLOUDFLARE_ACCOUNT_ID","").strip()
            if key and re.fullmatch(r"[a-fA-F0-9]{32}",account):
                self.external.append(("cloudflare",CF_MODEL,"https://api.cloudflare.com/client/v4/accounts/"+account+"/ai/v1/chat/completions",key,CF_CAP))

    def generate_draft(self,prompt,max_tokens=3600,system="",prefer_alternative=False):
        if len(prompt)>48000:raise GeminiError(0,"input budget exceeded")
        # A failed attempt consumes a reservation too. Keep two calls available for reviews.
        for provider,model,url,key,cap in self.external:
            name=provider+":"+model
            if name in self.external_unavailable or self.model_counts.get(name,0)>=cap:continue
            if self.max_requests-self.count<3:break
            self.count+=1
            self.model_counts[name]=self.model_counts.get(name,0)+1
            payload={"model":model,"messages":[{"role":"system","content":system},{"role":"user","content":prompt}],"temperature":0.2,"response_format":{"type":"json_object"}}
            payload["max_completion_tokens" if provider=="groq" else "max_tokens"]=min(max_tokens,3600)
            try:
                result=post_json(url,key,payload)
                choice=result["choices"][0]
                if choice.get("finish_reason")!="stop":raise ValueError("incomplete")
                doc=json.loads(choice["message"]["content"])
                if not isinstance(doc,dict):raise ValueError("not object")
                print("DRAFT PROVIDER:",provider,model,flush=True)
                return doc,name
            except (GeminiError,ValueError,TypeError,KeyError,IndexError) as exc:
                self.external_unavailable.add(name)
                print("DRAFT PROVIDER FALLBACK:",provider,getattr(exc,"status",0),flush=True)
        if self.max_requests-self.count<3:raise GeminiError(0,"reserved review budget exhausted")
        return super().generate(prompt,max_tokens=max_tokens,system=system,prefer_alternative=prefer_alternative)

class TavilyDiscovery:
    def __init__(self):
        self.key=os.environ.get("TAVILY_API_KEY","").strip() if enabled() else ""
        self.count=0
        self.blocked=False

    def search(self,title,domains):
        if not self.key or self.blocked or self.count>=TAVILY_CAP or not domains:return []
        self.count+=1
        try:
            result=post_json("https://api.tavily.com/search",self.key,{"query":title[:240],"search_depth":"basic","auto_parameters":False,"max_results":3,"topic":"news","time_range":"week","include_published_date":True,"filter_by_published_date":True,"max_age_hours":36,"include_domains":sorted(domains),"include_answer":False,"include_raw_content":False,"include_images":False})
            rows=result.get("results",[])
            return [{"url":x.get("url",""),"title":x.get("title",""),"published_date":x.get("published_date","")} for x in rows[:3] if isinstance(x,dict)] if isinstance(rows,list) else []
        except GeminiError as exc:
            self.blocked=True
            print("TAVILY STOP:",exc.status,flush=True)
            return []
