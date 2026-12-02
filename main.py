from pathlib import Path
import json, os, re
import logging
import httpx
from dotenv import dotenv_values, load_dotenv
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from bible import format_verses_only, retrieve_passages

ROOT=Path(__file__).resolve().parent
logger=logging.getLogger(__name__)
load_dotenv(ROOT / ".env")
app=FastAPI(title="Mercy AI Chatbot",version="1.0.0")
app.mount("/static",StaticFiles(directory=ROOT/"static"),name="static")
class ChatRequest(BaseModel):
    message:str=Field(min_length=1,max_length=2000)
    history:list[dict[str,str]]=Field(default_factory=list,max_length=12)
class ChatResponse(BaseModel):
    reply:str
    configured:bool
def knowledge():
    try:return json.loads((ROOT/"data"/"ministry_knowledge.json").read_text(encoding="utf-8"))
    except (OSError,json.JSONDecodeError):return {"ministry_name":"Love of Calvary Ministries","facts":[],"faqs":[]}
def relevant_knowledge(message,k):
    query=message.casefold()
    context={name:k[name] for name in ("ministry_name","common_name","official_website","contact","location","schedule","about","ministries","website_sections","sitemap_details","devotionals","bible_teaching","events","facts") if name in k}
    context["faqs"]=[
        item for item in k.get("faqs",[])
        if any(str(keyword).casefold() in query for keyword in item.get("keywords",[]) if keyword)
    ]
    articles=k.get("blog_articles",[])
    article_intent=any(term in query for term in ("article","blog","post","testimony","testimonies"))
    if article_intent:
        stop_words={"about","article","articles","blog","can","find","for","give","help","in","list","me","of","please","post","posts","read","show","tell","the","through","to","what","with"}
        query_words={word for word in re.findall(r"[a-z0-9]+",query) if len(word)>2 and word not in stop_words}
        if "all" in query or not query_words:
            context["blog_articles"]=articles
        else:
            ranked=[]
            for article in articles:
                text=(str(article.get("title",""))+" "+str(article.get("summary",""))).casefold()
                article_words={word for word in re.findall(r"[a-z0-9]+",text) if len(word)>2 and word not in stop_words}
                score=len(query_words & article_words)
                if score:
                    ranked.append((score,article))
            ranked.sort(key=lambda result:result[0],reverse=True)
            if ranked:
                context["blog_articles"]=[article for _,article in ranked[:3]]
    return context
def groq_error_message(status_code,response=None):
    if status_code == 400:
        return "Groq rejected this request (HTTP 400). Check the configured model name and request settings."
    if status_code == 401:
        return "Groq rejected the API key (HTTP 401). Add a valid, newly generated GROQ_API_KEY to .env and restart the chatbot."
    if status_code == 403:
        return "Groq denied access (HTTP 403). Check that the API key has permission to use the configured model."
    if status_code == 404:
        return "Groq could not find the configured model (HTTP 404). Update GROQ_MODEL in .env to a model available to your account."
    if status_code == 429:
        detail=""
        if response is not None:
            try:
                payload=response.json()
                error=payload.get("error",{}) if isinstance(payload,dict) else {}
                if isinstance(error,dict):
                    detail=(str(error.get("message",""))+" "+str(error.get("code",""))).casefold()
            except ValueError:
                pass
        if "token" in detail and ("minute" in detail or "tpm" in detail):
            return "Groq's token-per-minute limit was reached (HTTP 429). The chatbot now sends only relevant website details and less chat history. Wait briefly before retrying; if it continues, check Groq's rate limits."
        if "request" in detail and ("minute" in detail or "rpm" in detail):
            return "Groq's request-per-minute limit was reached (HTTP 429). Wait briefly before retrying. If it continues, check your Groq rate limits."
        if any(term in detail for term in ("quota","billing","credits","per day","daily limit","monthly limit")):
            return "The Groq account's usage quota or credits are exhausted (HTTP 429). Check the Groq dashboard for usage and billing; code changes cannot reset the account quota."
        return "Groq returned HTTP 429 for a rate or usage limit. Wait briefly and retry; if it persists, check the Groq dashboard for rate limits, usage, and credits."
    if status_code >= 500:
        return "Groq is temporarily unavailable (HTTP "+str(status_code)+"). Please try again later."
    return "Groq rejected the request (HTTP "+str(status_code)+"). Check your API key and model settings."
def groq_api_key():
    file_key=dotenv_values(ROOT / ".env").get("GROQ_API_KEY")
    return str(file_key or os.getenv("GROQ_API_KEY","")).strip()
@app.get("/")
async def home():return FileResponse(ROOT/"static"/"index.html")
@app.get("/api/health")
async def health():return {"status":"ok","configured":bool(groq_api_key())}
@app.post("/api/chat",response_model=ChatResponse)
async def chat(req:ChatRequest):
    bible_passages=retrieve_passages(req.message)
    if bible_passages:
        return ChatResponse(
            reply=format_verses_only(bible_passages),
            configured=bool(groq_api_key()),
        )
    key=groq_api_key(); k=knowledge()
    if not key:return ChatResponse(reply="Groq AI is not configured. Add a newly generated Groq API key to GROQ_API_KEY in the project's .env file, then restart the chatbot. Do not share the key in chat.",configured=False)
    model=dotenv_values(ROOT / ".env").get("GROQ_MODEL") or os.getenv("GROQ_MODEL","openai/gpt-oss-20b")
    system=("You are Mercy AI, a warm, respectful AI website assistant for Compassionate Love of Calvary Ministries. Answer ministry questions using the supplied MINISTRY KNOWLEDGE as the authoritative source. Never guess or invent addresses, phone numbers, emails, schedules, staff, events, policies, Bible study availability, or donation details. For exact contact details, use the email and phone in the knowledge. For current or unconfirmed details, say they should confirm directly with the ministry through the official website or contact details. Do not claim to be a pastor or that a prayer request was submitted. For emergencies advise local emergency services or a trusted nearby person. Keep answers concise and compassionate. If the user asks for a page or article, provide the exact official URL from the knowledge. For Bible questions, use the supplied Tamil Bible passages when relevant, preserve their wording, cite the book/chapter/verse, and answer in the user's language. Do not invent a quotation or claim that this translation is the BSI O.V. text. If no Bible passages are supplied, do not claim to have searched this translation or provide its exact Tamil wording.\nRELEVANT MINISTRY KNOWLEDGE:\n"+json.dumps(relevant_knowledge(req.message,k),ensure_ascii=False))
    msgs=[{"role":"system","content":system}]
    for m in req.history[-8:]:
        if m.get("role") in ("user","assistant") and isinstance(m.get("content"),str):msgs.append({"role":m["role"],"content":m["content"][:1000]})
    msgs.append({"role":"user","content":req.message})
    try:
        async with httpx.AsyncClient(timeout=35) as client:r=await client.post("https://api.groq.com/openai/v1/chat/completions",headers={"Authorization":f"Bearer {key}","Content-Type":"application/json"},json={"model":model,"messages":msgs,"temperature":0.45,"max_completion_tokens":400})
        if r.status_code>=400:
            logger.warning("Groq API returned HTTP %s",r.status_code)
            return ChatResponse(reply=groq_error_message(r.status_code,r),configured=True)
        answer=r.json()["choices"][0]["message"]["content"].strip()
        return ChatResponse(reply=answer or "Please try asking another way.",configured=True)
    except httpx.HTTPError:
        logger.exception("Could not reach the Groq API")
        return ChatResponse(reply="Could not reach Groq. Check your internet connection and try again.",configured=True)
    except (KeyError,IndexError,TypeError,ValueError):
        logger.exception("Groq returned an invalid response")
        return ChatResponse(reply="Groq returned an unexpected response. Check the server log for details.",configured=True)
