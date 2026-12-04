package org.genzone.control;

import org.json.*;
import java.io.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.time.*;
import java.time.format.DateTimeFormatter;
import java.util.*;

final class ControlApi {
    static final String REPO="lucke413/genzone-automation";
    static final String SITE="https://genzone.altervista.org";
    static final String GH="https://github.com/"+REPO;
    static final String API="https://api.github.com/repos/"+REPO;
    static final ZoneId ROME=ZoneId.of("Europe/Rome");
    static final String RECOVER="genzone-recover-now.yml", EDITOR="genzone-gemini-editorial.yml",
        PUBLISH="genzone-publish-now.yml", COVERS="genzone-real-cover-audit.yml",
        SOCIAL="genzone-social-batch.yml", RESERVE="genzone-next-edition-readiness.yml";
    static final String[] WORKFLOWS={RECOVER,EDITOR,PUBLISH,COVERS,SOCIAL,RESERVE};
    private final String token;
    private static final int LIMIT=6_000_000;
    ControlApi(String t){token=t==null?"":t;}
    static String today(){return LocalDate.now(ROME).toString();}
    static String workflowUrl(String name){return GH+"/actions/workflows/"+name;}
    static String hour(String utc){
        try{return Instant.parse(utc).atZone(ROME).format(DateTimeFormatter.ofPattern("dd/MM HH:mm"));}catch(Exception e){return "—";}
    }
    static boolean sameDay(String utc){
        try{return Instant.parse(utc).atZone(ROME).toLocalDate().equals(LocalDate.now(ROME));}catch(Exception e){return false;}
    }
    static boolean active(JSONObject r){
        return Arrays.asList("queued","in_progress","pending","waiting","requested").contains(r.optString("status"));
    }
    static final class ApiError extends IOException {
        final int code;
        ApiError(int code){super(code==401?"Accesso GitHub non valido":code==403?"Permesso mancante o limite GitHub":code==404?"Risorsa non accessibile":code==429?"Limite richieste raggiunto":"Risposta HTTP "+code);this.code=code;}
    }
    private String request(String address,String method,JSONObject body,boolean auth,boolean logs) throws Exception {
        URL u=new URL(address);
        if(!"https".equals(u.getProtocol()) || u.getUserInfo()!=null || (auth&&!"api.github.com".equals(u.getHost())))
            throw new IOException("Connessione non consentita");
        for(int hop=0;hop<3;hop++){
            HttpURLConnection c=(HttpURLConnection)u.openConnection();
            try{
                c.setConnectTimeout(10000);c.setReadTimeout(16000);c.setInstanceFollowRedirects(false);
                c.setRequestMethod(method);c.setRequestProperty("User-Agent","GENZONE-Control/1.0");
                c.setRequestProperty("Accept",auth?"application/vnd.github+json":"application/json");
                if(auth){
                    c.setRequestProperty("X-GitHub-Api-Version","2022-11-28");
                    if(!token.isEmpty())c.setRequestProperty("Authorization","Bearer "+token);
                }
                if(body!=null){
                    byte[] data=body.toString().getBytes(StandardCharsets.UTF_8);
                    c.setDoOutput(true);c.setRequestProperty("Content-Type","application/json");
                    c.setFixedLengthStreamingMode(data.length);
                    try(OutputStream s=c.getOutputStream()){s.write(data);}
                }
                int status=c.getResponseCode();
                if(logs&&method.equals("GET")&&status>=300&&status<400){
                    String location=c.getHeaderField("Location");
                    if(location==null)throw new IOException("Log non disponibile");
                    URL dest=new URL(u,location);
                    if(!"https".equals(dest.getProtocol())||dest.getUserInfo()!=null)throw new IOException("Redirect non sicuro");
                    u=dest;auth=false; // Never forward the token to signed artifact storage.
                    continue;
                }
                if(status<200||status>=300)throw new ApiError(status);
                if(status==204)return "";
                try(InputStream in=c.getInputStream();ByteArrayOutputStream out=new ByteArrayOutputStream()){
                    byte[] buf=new byte[8192];int n;
                    while((n=in.read(buf))!=-1){if(out.size()+n>LIMIT)throw new IOException("Risposta troppo grande");out.write(buf,0,n);}
                    return out.toString("UTF-8");
                }
            }finally{c.disconnect();}
        }
        throw new IOException("Troppi redirect");
    }
    JSONObject gh(String path) throws Exception {return new JSONObject(request(API+path,"GET",null,true,false));}
    void verify() throws Exception {
        JSONObject w=gh("/actions/workflows/"+RECOVER);
        if(!"active".equals(w.optString("state")))throw new IOException("Workflow non attivo");
        gh("/actions/runs?per_page=1");
    }
    static boolean allowed(String w){return Arrays.asList(WORKFLOWS).contains(w);}
    String dispatch(String workflow) throws Exception {
        if(token.isEmpty())throw new IOException("Collega GitHub prima di avviare");
        if(!allowed(workflow)||workflow.equals(EDITOR)||workflow.equals(PUBLISH))throw new IOException("Comando non consentito");
        JSONArray recent=gh("/actions/workflows/"+workflow+"/runs?branch=main&per_page=8").optJSONArray("workflow_runs");
        if(recent!=null)for(int i=0;i<recent.length();i++){
            JSONObject r=recent.getJSONObject(i);
            if(active(r))return "Esecuzione già attiva. Nessun duplicato.";
        }
        JSONObject payload=new JSONObject().put("ref","main");
        if(workflow.equals(COVERS))payload.put("inputs",new JSONObject().put("mode","apply"));
        request(API+"/actions/workflows/"+workflow+"/dispatches","POST",payload,true,false);
        return "Comando accettato da GitHub. Attendi l'esito nei controlli, non è ancora una pubblicazione.";
    }
    static class PublicData {
        int count,associated;
        boolean valid;
    }
    PublicData publicData() throws Exception {
        String day=today();
        JSONArray posts=new JSONArray(request(SITE+"/wp-json/wp/v2/posts?after="+day+"T00%3A00%3A00&per_page=100&_fields=id,date_gmt,featured_media,link","GET",null,false,false));
        PublicData p=new PublicData();
        for(int i=0;i<posts.length();i++){
            JSONObject o=posts.getJSONObject(i);
            String dt=o.optString("date_gmt");
            if(!sameDay(dt.endsWith("Z")?dt:dt+"Z"))continue;
            p.count++;if(o.optInt("featured_media")>0)p.associated++;
        }
        p.valid=true;return p;
    }
    Map<String,JSONObject> runs() throws Exception {
        JSONArray rs=gh("/actions/runs?branch=main&per_page=60").getJSONArray("workflow_runs");
        Map<String,JSONObject> rows=new LinkedHashMap<>();
        for(int i=0;i<rs.length();i++){
            JSONObject r=rs.getJSONObject(i);
            String path=r.optString("path");
            if(!"main".equals(r.optString("head_branch")))continue;
            for(String w:WORKFLOWS){
                if(path.equals(".github/workflows/"+w)||path.startsWith(".github/workflows/"+w+"@")){
                    if(!rows.containsKey(w))rows.put(w,r);
                    if(w.equals(PUBLISH)&&"completed".equals(r.optString("status"))&&!rows.containsKey("snapshot"))
                        rows.put("snapshot",r);
                }
            }
        }
        return rows;
    }
    static final class Snapshot {
        long run;
        int published=-1,scheduled=-1,missing=-1,target=10,covers=-1,graphics=-1,invalid=-1;
        String checked="";
    }
    Snapshot snapshot(JSONObject run) throws Exception {
        Snapshot s=new Snapshot();
        if(run==null||!sameDay(run.optString("updated_at")))return s;
        long id=run.optLong("id");if(id<=0)return s;
        JSONArray jobs=gh("/actions/runs/"+id+"/jobs?per_page=30").getJSONArray("jobs");
        for(int i=0;i<jobs.length();i++){
            JSONObject job=jobs.getJSONObject(i);
            if(!"verified-publication".equals(job.optString("name"))||!"completed".equals(job.optString("status")))continue;
            long jid=job.optLong("id");if(jid<=0)continue;
            String content=request(API+"/actions/jobs/"+jid+"/logs","GET",null,true,true);
            for(String line:content.split("\n")){
                JSONObject ord=marker(line,"ORDINARY EDITION CONFIRMED:");
                if(ord!=null){
                    int p=ord.optInt("published",-1),f=ord.optInt("scheduled",-1),m=ord.optInt("missing",-1),t=ord.optInt("target",-1);
                    if(p>=0&&f>=0&&t>0&&m==Math.max(0,t-p-f)){s.published=p;s.scheduled=f;s.missing=m;s.target=t;}
                }
                JSONObject cover=marker(line,"PUBLIC COVER AUDIT:");
                if(cover!=null){s.covers=cover.optInt("valid_rendered_cover",-1);s.graphics=cover.optInt("graphic_covers",-1);s.invalid=cover.optInt("missing_or_invalid",-1);}
            }
        }
        s.run=id;s.checked=hour(run.optString("updated_at"));return s;
    }
    static JSONObject marker(String line,String marker){
        int i=line.indexOf(marker);
        if(i<0)return null;
        int a=line.indexOf('{',i+marker.length()),b=line.lastIndexOf('}');
        if(a<0||b<a)return null;
        try{return new JSONObject(line.substring(a,b+1));}catch(Exception e){return null;}
    }
}
