"""Run the editorial command behind a job-local FreeLLMAPI gateway."""
import json
import os
import secrets
import subprocess
import sys
import time
from urllib.error import URLError
from urllib.request import ProxyHandler, build_opener, Request

IMAGE = "ghcr.io/tashfeenahmed/freellmapi@sha256:0228792f7ebe9be9e6d27ea5b51372f5a23b99e0d074e1be54eb163c24dc63bd"
TEXT_MODEL = "@cf/openai/gpt-oss-120b"
TEXT_FALLBACK_MODEL = "@cf/openai/gpt-oss-20b"
VISION_MODEL = "@cf/google/gemma-4-26b-a4b-it"
VISION_FALLBACK_MODEL = "@cf/meta/llama-4-scout-17b-16e-instruct"


def wait_for_gateway(opener, base, name):
    for attempt in range(60):
        try:
            with opener.open(base + "/api/ping", timeout=2):
                return
        except (URLError, TimeoutError, ConnectionError):
            # Docker can briefly accept the connection before the app binds the port.
            if attempt % 5 == 0:
                state = subprocess.check_output(
                    ["docker", "inspect", "--format", "{{.State.Status}} {{.State.ExitCode}}", name],
                    text=True, timeout=5,
                ).strip()
                if state.split()[0] in {"exited", "dead"}:
                    raise SystemExit(f"FreeLLMAPI container stopped during startup ({state})") from None
            if attempt < 59:
                time.sleep(1)
    raise SystemExit("FreeLLMAPI startup timed out")


def main(command):
    env = os.environ.copy()
    if env.get("FREELLMAPI_BASE_URL"):
        return subprocess.run(command, env=env).returncode

    account = env.get("CLOUDFLARE_ACCOUNT_ID", "").strip()
    token = env.get("CLOUDFLARE_API_TOKEN", "").strip()
    if not account or not token:
        raise SystemExit("FreeLLMAPI needs the configured Cloudflare credentials for text and vision")
    keys = [{"platform": "cloudflare", "key": f"{account}:{token}"}]
    groq_enabled=(env.get("GENZONE_MULTI_AI_FREE_CONFIRMED") == "true"
                  and env.get("GENZONE_GROQ_ENABLED") == "true" and bool(env.get("GROQ_API_KEY")))
    if groq_enabled:
        keys.append({"platform": "groq", "key": env["GROQ_API_KEY"]})
    print("INDEPENDENT FREE TEXT FALLBACK:", "configured (access not yet verified)" if groq_enabled else "disabled; free account/key confirmation required",flush=True)
    admin = {"email": "editorial@example.org", "password": secrets.token_urlsafe(40)}
    vision_model = env.get("FREELLMAPI_VISION_MODEL") or VISION_MODEL
    gateway_config = {"admin": admin, "keys": keys}
    text_model=env.get("FREELLMAPI_TEXT_MODEL") or TEXT_MODEL
    configured=[]
    if text_model==TEXT_MODEL:
        env["FREELLMAPI_TEXT_FALLBACK_MODEL"]=TEXT_FALLBACK_MODEL
        configured.extend((m,False) for m in (TEXT_MODEL,TEXT_FALLBACK_MODEL))
    if vision_model==VISION_MODEL:
        env["FREELLMAPI_VISION_FALLBACK_MODEL"]=VISION_FALLBACK_MODEL
        configured.extend((m,True) for m in (vision_model,VISION_FALLBACK_MODEL))
    if configured:
        # Count explicit failover in the same application reservation. Do not
        # permit the gateway to run its own fallback chain for these models.
        gateway_config["models"]=[{"platform":"cloudflare","modelId":m,"enabled":True,"fallbackEnabled":False,"supportsVision":v} for m,v in configured]
        if groq_enabled:
            gateway_config["models"].append({"platform":"groq","modelId":"openai/gpt-oss-120b","enabled":True,"fallbackEnabled":False,"supportsVision":False})
    container_env = dict(env, ENCRYPTION_KEY=secrets.token_hex(32),
                         FREEAPI_CONFIG_JSON=json.dumps(gateway_config))
    name = "genzone-editorial-" + secrets.token_hex(8)
    try:
        subprocess.run(["docker", "run", "--detach", "--name", name, "--publish",
                        "127.0.0.1::3001", "--env", "ENCRYPTION_KEY", "--env",
                        "FREEAPI_CONFIG_JSON", IMAGE], check=True, env=container_env)
        mapping = subprocess.check_output(["docker", "port", name, "3001/tcp"], text=True)
        host, port = mapping.strip().split(":")
        if host != "127.0.0.1" or not port.isdecimal():
            raise SystemExit("Unexpected gateway port mapping")
        base = f"http://127.0.0.1:{port}"
        opener = build_opener(ProxyHandler({}))
        wait_for_gateway(opener, base, name)
        login = Request(base + "/api/auth/login", data=json.dumps(admin).encode(),
                        headers={"Content-Type": "application/json"})
        with opener.open(login, timeout=10) as response:
            session = json.load(response)["token"]
        request = Request(base + "/api/settings/api-key", headers={"Authorization": "Bearer " + session})
        with opener.open(request, timeout=10) as response:
            key = json.load(response)["apiKey"]
        if not key or not isinstance(key, str):
            raise SystemExit("FreeLLMAPI did not issue a key")
        env.update(FREELLMAPI_BASE_URL=base + "/v1", FREELLMAPI_API_KEY=key)
        env["FREELLMAPI_TEXT_MODEL"] = text_model
        env["FREELLMAPI_VISION_MODEL"] = vision_model
        print("FreeLLMAPI ready on the editorial runner", flush=True)
        return subprocess.run(command, env=env).returncode
    finally:
        subprocess.run(["docker", "rm", "-fv", name], check=False)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
