package org.genzone.control;

import android.app.*;
import android.os.*;
import android.content.*;
import android.content.res.ColorStateList;
import android.graphics.*;
import android.graphics.drawable.*;
import android.net.Uri;
import android.text.InputType;
import android.view.*;
import android.widget.*;
import org.json.JSONObject;
import java.time.*;
import java.time.format.DateTimeFormatter;
import java.util.*;
import java.util.concurrent.*;

public final class MainActivity extends Activity {
    private static final int BG=0xff121018,PANEL=0xff21172c,LINE=0xff3f2a55,LIME=0xffdfff35,
        PINK=0xffff279b,CYAN=0xff25b8e3,WHITE=0xfffbf8ff,MUTED=0xffc8b7d8,RED=0xffff858d;
    private final Handler ui=new Handler(Looper.getMainLooper());
    private final ExecutorService io=Executors.newSingleThreadExecutor();
    private TokenVault vault;
    private LinearLayout shell,content,runRows;
    private TextView authChip,headline,subline,scheduled,missing,photos,liveCount,notice,refresh,recover;
    private Ring ring;
    private final Map<String,TextView> runLabels=new LinkedHashMap<>();
    private boolean busy,foreground,closed;
    private ControlApi.Snapshot lastSnapshot=new ControlApi.Snapshot();
    private Map<String,JSONObject> lastRuns=new LinkedHashMap<>();
    private final Runnable ticker=new Runnable(){public void run(){if(foreground&&!closed){if(!busy)load(false);ui.postDelayed(this,45000);}}};

    @Override public void onCreate(Bundle b){
        super.onCreate(b);
        vault=new TokenVault(this);
        build();
    }
    @Override protected void onResume(){super.onResume();foreground=true;load(false);ui.removeCallbacks(ticker);ui.postDelayed(ticker,45000);}
    @Override protected void onPause(){foreground=false;ui.removeCallbacks(ticker);super.onPause();}
    @Override protected void onDestroy(){closed=true;ui.removeCallbacksAndMessages(null);io.shutdownNow();super.onDestroy();}
    int dp(float v){return Math.round(v*getResources().getDisplayMetrics().density);}
    GradientDrawable bg(int color,float radius){GradientDrawable d=new GradientDrawable();d.setColor(color);d.setCornerRadius(dp(radius));return d;}
    GradientDrawable stroke(int color,int border,float radius){GradientDrawable d=bg(color,radius);d.setStroke(dp(1),border);return d;}
    GradientDrawable gradient(int start,int end,float radius){GradientDrawable d=new GradientDrawable(GradientDrawable.Orientation.TL_BR,new int[]{start,end});d.setCornerRadius(dp(radius));return d;}
    LinearLayout vertical(){LinearLayout l=new LinearLayout(this);l.setOrientation(LinearLayout.VERTICAL);return l;}
    LinearLayout horizontal(){LinearLayout l=new LinearLayout(this);l.setOrientation(LinearLayout.HORIZONTAL);l.setGravity(Gravity.CENTER_VERTICAL);return l;}
    TextView text(String s,float size,int color,boolean bold){
        TextView t=new TextView(this);t.setText(s);t.setTextSize(size);t.setTextColor(color);t.setIncludeFontPadding(true);
        t.setTypeface(Typeface.create(bold?"sans-serif-medium":"sans-serif",bold?Typeface.BOLD:Typeface.NORMAL));return t;
    }
    void pad(View v,int n){v.setPadding(dp(n),dp(n),dp(n),dp(n));}
    void add(LinearLayout parent,View v,int h){parent.addView(v,new LinearLayout.LayoutParams(-1,h<0?h:dp(h)));}
    void space(LinearLayout parent,int h){add(parent,new View(this),h);}
    void weight(LinearLayout parent,View v,float w){parent.addView(v,new LinearLayout.LayoutParams(0,-2,w));}
    TextView action(String label,int color,int fill,Runnable r){
        TextView t=text(label,14,color,true);t.setGravity(Gravity.CENTER);t.setMinHeight(dp(52));t.setPadding(dp(12),dp(10),dp(12),dp(10));
        t.setBackground(new RippleDrawable(ColorStateList.valueOf(0x33ffffff),bg(fill,15),bg(WHITE,15)));
        t.setClickable(true);t.setFocusable(true);t.setContentDescription(label);t.setOnClickListener(v->r.run());return t;
    }
    LinearLayout card(){LinearLayout c=vertical();c.setBackground(stroke(PANEL,LINE,21));pad(c,15);return c;}
    void title(String a,String b){TextView t=text(a,12,LIME,true);t.setLetterSpacing(.15f);add(content,t,-2);space(content,4);add(content,text(b,21,WHITE,true),-2);space(content,10);}
    void build(){
        getWindow().setStatusBarColor(BG);getWindow().setNavigationBarColor(BG);
        shell=vertical();shell.setBackground(gradient(0xff29123c,BG,0));
        if(Build.VERSION.SDK_INT>=30){
            getWindow().setDecorFitsSystemWindows(false);getWindow().setStatusBarColor(Color.TRANSPARENT);getWindow().setNavigationBarColor(Color.TRANSPARENT);
            shell.setOnApplyWindowInsetsListener((v,insets)->{
                android.graphics.Insets a=insets.getInsets(WindowInsets.Type.systemBars()|WindowInsets.Type.displayCutout());
                v.setPadding(a.left,a.top,a.right,a.bottom);return insets;
            });
        }
        setContentView(shell);
        ScrollView scroll=new ScrollView(this);scroll.setFillViewport(true);scroll.setClipToPadding(false);scroll.setVerticalScrollBarEnabled(false);
        shell.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
        content=vertical();content.setPadding(dp(18),dp(15),dp(18),dp(22));scroll.addView(content,new ScrollView.LayoutParams(-1,-2));
        LinearLayout header=horizontal();
        ImageView mark=new ImageView(this);mark.setImageResource(R.drawable.gz_mark);mark.setScaleType(ImageView.ScaleType.FIT_CENTER);mark.setBackground(bg(0xff381359,16));mark.setPadding(dp(3),dp(3),dp(3),dp(3));header.addView(mark,new LinearLayout.LayoutParams(dp(54),dp(54)));
        LinearLayout brand=vertical();brand.setPadding(dp(11),0,dp(5),0);
        ImageView logo=new ImageView(this);logo.setImageResource(R.drawable.gz_wordmark);logo.setAdjustViewBounds(true);logo.setScaleType(ImageView.ScaleType.FIT_START);brand.addView(logo,new LinearLayout.LayoutParams(-1,dp(32)));
        TextView studio=text("C O N T R O L   /   S T U D I O",10,LIME,true);brand.addView(studio);
        weight(header,brand,1);
        TextView settings=action("⚙",WHITE,0xff3b2355,()->settings());settings.setTextSize(23);settings.setContentDescription("Impostazioni e accesso GitHub");header.addView(settings,new LinearLayout.LayoutParams(dp(50),dp(50)));
        add(content,header,-2);space(content,13);
        authChip=text("ACCESSO GITHUB",11,MUTED,true);authChip.setLetterSpacing(.08f);authChip.setPadding(dp(12),dp(8),dp(12),dp(8));authChip.setBackground(stroke(0xff251935,0xff513970,12));authChip.setOnClickListener(v->settings());authChip.setFocusable(true);add(content,authChip,-2);
        space(content,20);
        title("01 / REDAZIONE","L'edizione di oggi");
        LinearLayout hero=card();hero.setBackground(gradient(0xff392052,0xff1a1524,23));
        TextView date=text(LocalDate.now(ControlApi.ROME).format(DateTimeFormatter.ofPattern("EEEE d MMMM",Locale.ITALIAN)).toUpperCase(Locale.ITALIAN),11,MUTED,true);date.setLetterSpacing(.1f);add(hero,date,-2);space(hero,10);
        LinearLayout metrics=horizontal();ring=new Ring();metrics.addView(ring,new LinearLayout.LayoutParams(dp(118),dp(118)));
        LinearLayout info=vertical();info.setPadding(dp(15),0,0,0);
        headline=text("— / 10",30,WHITE,true);headline.setTypeface(Typeface.create("sans-serif-condensed",Typeface.BOLD));add(info,headline,-2);
        subline=text("In attesa di verifica",12,MUTED,false);add(info,subline,-2);space(info,8);
        liveCount=text("Sito pubblico: —",12,CYAN,true);add(info,liveCount,-2);weight(metrics,info,1);
        add(hero,metrics,-2);space(hero,13);
        LinearLayout mini=horizontal();
        scheduled=stat(mini,"PROGRAMMATI",CYAN);missing=stat(mini,"MANCANTI",PINK);photos=stat(mini,"FOTO / AUDIT",LIME);
        add(hero,mini,-2);space(hero,12);
        refresh=action("↻   Aggiorna stato",WHITE,0xff4a2864,()->load(true));add(hero,refresh,-2);
        add(content,hero,-2);space(content,18);
        recover=action("⚡   SBLOCCA PUBBLICAZIONI",BG,LIME,()->command(ControlApi.RECOVER));recover.setMinHeight(dp(64));recover.setTextSize(15);recover.setLetterSpacing(.025f);add(content,recover,-2);
        TextView explanation=text("Solo in emergenza. La redazione lavora in automatico, anche con l'app chiusa.",12,MUTED,false);explanation.setPadding(dp(4),dp(7),dp(4),0);add(content,explanation,-2);
        space(content,8);notice=text("Stato: pronto per la verifica",12,MUTED,false);notice.setPadding(dp(12),dp(10),dp(12),dp(10));notice.setBackground(stroke(0xff1e1629,LINE,12));add(content,notice,-2);space(content,23);
        title("02 / STRUMENTI","Controlli rapidi");
        LinearLayout tools=card();toolRow(tools,"▣","Ripara copertine","Foto reali autorizzate",PINK,()->command(ControlApi.COVERS));space(tools,6);
        toolRow(tools,"↗","Sincronizza social","Facebook + Telegram",CYAN,()->command(ControlApi.SOCIAL));space(tools,6);
        toolRow(tools,"▤","Controlla riserve","Prossima edizione · solo verifica",LIME,()->command(ControlApi.RESERVE));space(tools,6);
        toolRow(tools,"◎","Apri il magazine","genzone.altervista.org",MUTED,()->browser(ControlApi.SITE));
        add(content,tools,-2);space(content,23);
        title("03 / OPERAZIONI","Registro automazione");
        runRows=card();String[] labels={"Recupero","Redazione","Pubblicazione","Copertine","Social","Riserve"};
        for(int i=0;i<ControlApi.WORKFLOWS.length;i++){
            final String w=ControlApi.WORKFLOWS[i];
            LinearLayout row=horizontal();row.setPadding(dp(5),dp(10),dp(5),dp(10));
            TextView label=text(labels[i],14,WHITE,true);weight(row,label,1);
            TextView status=text("—",11,MUTED,true);status.setGravity(Gravity.END);row.addView(status);runLabels.put(w,status);
            TextView arrow=text("  ›",20,MUTED,true);row.addView(arrow);row.setFocusable(true);row.setOnClickListener(v->{JSONObject r=lastRuns.get(w);browser(r==null?ControlApi.workflowUrl(w):ControlApi.GH+"/actions/runs/"+r.optLong("id"));});add(runRows,row,-2);
            if(i<ControlApi.WORKFLOWS.length-1){View line=new View(this);line.setBackgroundColor(LINE);add(runRows,line,1);}
        }
        add(content,runRows,-2);space(content,12);
        TextView foot=text("GEN-ZONE STUDIO  •  CONTROL 1.0\nAggiornamento ogni 45 s quando l'app è aperta",11,MUTED,false);foot.setGravity(Gravity.CENTER);add(content,foot,-2);
        mark.setAlpha(.25f);mark.setScaleX(.88f);mark.setScaleY(.88f);mark.animate().alpha(1).scaleX(1).scaleY(1).setDuration(320).start();
        updateAuth();
    }
    TextView stat(LinearLayout parent,String name,int color){
        LinearLayout c=vertical();c.setBackground(bg(0xff191322,13));c.setPadding(dp(8),dp(11),dp(6),dp(10));
        TextView label=text(name,9,MUTED,true);label.setLetterSpacing(.015f);add(c,label,-2);
        TextView val=text("—",23,color,true);add(c,val,-2);
        LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(0,-2,1);p.setMargins(0,0,dp(5),0);parent.addView(c,p);return val;
    }
    void toolRow(LinearLayout parent,String symbol,String label,String detail,int color,Runnable run){
        LinearLayout row=horizontal();row.setBackground(new RippleDrawable(ColorStateList.valueOf(0x25ffffff),bg(0xff2a1e39,14),bg(WHITE,14)));
        row.setPadding(dp(10),dp(9),dp(10),dp(9));row.setMinimumHeight(dp(66));row.setFocusable(true);
        TextView ico=text(symbol,23,color,true);ico.setGravity(Gravity.CENTER);ico.setBackground(bg(0xff171021,11));row.addView(ico,new LinearLayout.LayoutParams(dp(42),dp(42)));
        LinearLayout t=vertical();t.setPadding(dp(11),0,0,0);add(t,text(label,14,WHITE,true),-2);add(t,text(detail,11,MUTED,false),-2);weight(row,t,1);row.addView(text("›",24,MUTED,true));row.setOnClickListener(v->run.run());add(parent,row,-2);
    }
    void updateAuth(){authChip.setText(vault.read().isEmpty()?"○  GITHUB NON COLLEGATO   •   TOCCA PER CONFIGURARE":"●  GITHUB COLLEGATO   •   ACCESSO LOCALE");authChip.setTextColor(vault.read().isEmpty()?MUTED:LIME);}
    void browser(String url){try{startActivity(new Intent(Intent.ACTION_VIEW,Uri.parse(url)));}catch(Exception e){notifyUser("Nessun browser disponibile.",true);}}
    void notifyUser(String msg,boolean error){notice.setText(msg);notice.setTextColor(error?RED:MUTED);}
    void setBusy(boolean b){busy=b;refresh.setEnabled(!b);recover.setEnabled(!b);refresh.setAlpha(b?.55f:1f);recover.setAlpha(b?.6f:1f);refresh.setText(b?"Verifica in corso…":"↻   Aggiorna stato");}
    void load(boolean manual){
        if(busy||closed)return;
        setBusy(true);
        if(manual)notifyUser("Controllo WordPress e GitHub…",false);
        final String token=vault.read();
        io.execute(()->{
            ControlApi api=new ControlApi(token);ControlApi.PublicData p=null;Map<String,JSONObject> rows=null;ControlApi.Snapshot snap=null;
            String problem="";
            try{p=api.publicData();}catch(Exception e){problem="WordPress non raggiungibile. ";}
            if(!token.isEmpty()){
                try{
                    rows=api.runs();JSONObject r=rows.get("snapshot");
                    if(r!=null&&ControlApi.sameDay(r.optString("updated_at"))){
                        long id=r.optLong("id");snap=(lastSnapshot.run==id)?lastSnapshot:api.snapshot(r);
                    }
                }catch(Exception e){problem+="GitHub: "+safe(e)+". ";}
            }
            final ControlApi.PublicData fp=p;final Map<String,JSONObject> fr=rows;final ControlApi.Snapshot fs=snap;final String err=problem;
            ui.post(()->{if(closed)return;render(fp,fr,fs,token,err);setBusy(false);});
        });
    }
    String safe(Exception e){return e instanceof ControlApi.ApiError?e.getMessage():"connessione o dati non disponibili";}
    void render(ControlApi.PublicData p,Map<String,JSONObject> rows,ControlApi.Snapshot s,String token,String err){
        if(rows!=null){lastRuns=rows;for(String w:ControlApi.WORKFLOWS){JSONObject r=rows.get(w);TextView t=runLabels.get(w);
            if(r==null){t.setText("Non trovato");t.setTextColor(MUTED);continue;}
            String state=r.optString("conclusion"),status=r.optString("status");boolean running=ControlApi.active(r);
            String word=running?"In corso":state.equals("success")?"Terminato":state.equals("failure")?"Errore":state.equals("skipped")?"Saltato":state.equals("cancelled")?"Annullato":status;
            t.setText(word+" · "+ControlApi.hour(r.optString("updated_at")));t.setTextColor(running?CYAN:state.equals("failure")?RED:state.equals("success")?LIME:MUTED);
        }}else{
            for(TextView t:runLabels.values()){t.setText(token.isEmpty()?"Collega GitHub":"Non verificato");t.setTextColor(MUTED);}
        }
        liveCount.setText("Sito pubblico: "+(p==null?"—":p.count)+(p==null?"":" post oggi"));
        if(s!=null&&s.published>=0){
            lastSnapshot=s;headline.setText(s.published+" / "+s.target);subline.setText("Articoli ordinari\nVerificati "+s.checked);scheduled.setText(""+s.scheduled);missing.setText(""+s.missing);
            photos.setText(s.covers<0?"—":s.invalid>0||s.graphics>0?s.covers+"*":""+s.covers);ring.set(s.published,s.scheduled,s.target);
            if(err.isEmpty())notifyUser(s.missing>0?"Edizione incompleta: "+s.missing+" mancanti nell'ultimo controllo.": "Obiettivo coperto nell'ultimo controllo."+(s.graphics>0?" Grafiche provvisorie presenti.":""),s.missing>0);
            if(s.invalid>0||s.graphics>0)notifyUser("Audit "+s.checked+": "+Math.max(0,s.invalid)+" copertine non valide, "+Math.max(0,s.graphics)+" grafiche.",true);
        }else{
            headline.setText(p==null?"—":" "+p.count);subline.setText("Post pubblici di oggi\n(compresi straordinari)");
            scheduled.setText("—");missing.setText("—");photos.setText(p==null?"—":p.associated+"*");ring.set(-1,0,10);
            if(err.isEmpty())notifyUser(token.isEmpty()?"Collega GitHub per vedere quota ordinaria e programmazione. *Foto associate, non audit visivo.":"Nessun inventario ordinario verificato oggi. *Foto associate, non audit visivo.",false);
        }
        if(!err.isEmpty())notifyUser(err.trim(),true);
    }
    void command(final String w){
        if(busy){notifyUser("Verifica già in corso. Riprova a controllo concluso.",false);return;}
        final String token=vault.read();
        if(token.isEmpty()){
            new AlertDialog.Builder(this).setTitle("Collega GitHub").setMessage("Per il comando diretto configura un token con accesso Actions in lettura e scrittura. Puoi anche usare la pagina GitHub già autenticata.")
                .setPositiveButton("Configura",(d,x)->settings()).setNeutralButton("Apri GitHub",(d,x)->browser(ControlApi.workflowUrl(w))).setNegativeButton("Annulla",null).show();return;
        }
        setBusy(true);notifyUser("Invio del comando a GitHub…",false);
        io.execute(()->{
            try{
                String result=new ControlApi(token).dispatch(w);
                ui.post(()->{if(closed)return;setBusy(false);notifyUser(result,false);Toast.makeText(this,"Richiesta elaborata",Toast.LENGTH_SHORT).show();ui.postDelayed(()->{if(foreground&&!closed)load(false);},5000);});
            }catch(Exception e){
                ui.post(()->{if(closed)return;setBusy(false);notifyUser("Comando non confermato: "+safe(e)+". Controlla il registro prima di riprovare.",true);});
            }
        });
    }
    void settings(){
        if(busy){notifyUser("Attendi la conclusione del controllo corrente.",false);return;}
        LinearLayout body=vertical();pad(body,20);
        add(body,text("ACCESSO SICURO",12,LIME,true),-2);space(body,6);
        add(body,text("Crea un token fine-grained limitato al solo repository genzone-automation. Imposta Actions: Read and write. Il token resta cifrato sul telefono.",14,WHITE,false),-2);
        space(body,9);add(body,action("Crea token su GitHub ↗",WHITE,0xff4a2864,()->browser("https://github.com/settings/personal-access-tokens/new")),-2);
        space(body,12);EditText input=new EditText(this);input.setSingleLine(true);input.setHint(vault.read().isEmpty()?"Incolla il token GitHub":"Nuovo token (quello attuale resta nascosto)");input.setInputType(InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_PASSWORD);input.setTextSize(14);input.setImportantForAutofill(View.IMPORTANT_FOR_AUTOFILL_NO);add(body,input,-2);
        AlertDialog dialog=new AlertDialog.Builder(this).setTitle("Impostazioni GENZONE").setView(body)
            .setPositiveButton("Verifica e salva",null).setNeutralButton("Scollega",(d,x)->{vault.clear();lastSnapshot=new ControlApi.Snapshot();lastRuns.clear();updateAuth();load(true);}).setNegativeButton("Chiudi",null).create();
        dialog.getWindow();dialog.show();
        dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener(v->{
            String tok=input.getText().toString().trim();
            if(tok.length()<20||tok.contains(" ")||tok.contains("\n")){input.setError("Inserisci un token valido");return;}
            dialog.dismiss();setBusy(true);notifyUser("Verifica accesso GitHub…",false);
            io.execute(()->{
                try{new ControlApi(tok).verify();vault.save(tok);ui.post(()->{if(closed)return;lastSnapshot=new ControlApi.Snapshot();updateAuth();setBusy(false);load(true);});}
                catch(Exception e){ui.post(()->{if(closed)return;setBusy(false);notifyUser("Accesso non salvato: "+safe(e),true);});}
            });
        });
    }
    final class Ring extends View {
        final Paint paint=new Paint(Paint.ANTI_ALIAS_FLAG);int p=-1,f=0,t=10;
        Ring(){super(MainActivity.this);setContentDescription("Avanzamento edizione");}
        void set(int p,int f,int t){this.p=p;this.f=f;this.t=t;setContentDescription(p<0?"Quota ordinaria non disponibile":p+" pubblicati, "+f+" programmati su "+t);invalidate();}
        @Override protected void onDraw(Canvas c){
            super.onDraw(c);float size=Math.min(getWidth(),getHeight()),center=size/2,sw=dp(10),margin=sw/2+dp(6);RectF b=new RectF(margin,margin,size-margin,size-margin);
            paint.setStyle(Paint.Style.STROKE);paint.setStrokeWidth(sw);paint.setStrokeCap(Paint.Cap.ROUND);paint.setColor(0xff523866);c.drawArc(b,-90,360,false,paint);
            if(p>=0&&t>0){
                float arc=360f*Math.min(t,p)/t, future=360f*Math.min(Math.max(0,t-p),f)/t;
                if(future>0){paint.setColor(CYAN);c.drawArc(b,-90+arc,future,false,paint);}
                if(arc>0){paint.setColor(LIME);c.drawArc(b,-90,arc,false,paint);}
            }
            paint.setStyle(Paint.Style.FILL);paint.setTextAlign(Paint.Align.CENTER);paint.setTypeface(Typeface.create("sans-serif-condensed",Typeface.BOLD));paint.setTextSize(dp(26));paint.setColor(WHITE);
            c.drawText(p<0?"—":Math.round(100f*Math.min(t,p)/t)+"%",center,center+dp(4),paint);paint.setTextSize(dp(9));paint.setColor(MUTED);c.drawText("PUBBLICATI",center,center+dp(19),paint);
        }
    }
}
