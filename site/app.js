/* De aanmeldpagina: zoeken, filteren, kiezen en aanmelden.
   API en RACES staan in index.html (gevuld door loopjespost.site). */
(function(){
  "use strict";
  var MNDL=["januari","februari","maart","april","mei","juni","juli","augustus","september","oktober","november","december"];
  var MKORT=["jan","feb","mrt","apr","mei","jun","jul","aug","sep","okt","nov","dec"];
  var DAG=["zondag","maandag","dinsdag","woensdag","donderdag","vrijdag","zaterdag"];
  var KORT=6;      // zoveel loopjes per groep laten we eerst zien
  var KM={vijf:function(k){return k<=7.5;},tien:function(k){return k>7.5&&k<13;},vijftien:function(k){return k>=13&&k<20.5;},
          halve:function(k){return k>=20.5&&k<22.5;},hele:function(k){return k>=22.5;}};
  var SEIZOEN={winter:[12,1,2],voorjaar:[3,4,5],zomer:[6,7,8],najaar:[9,10,11]};

  function dt(s){var p=s.split("-");return new Date(+p[0],+p[1]-1,+p[2]);}
  function today(){var n=new Date();return new Date(n.getFullYear(),n.getMonth(),n.getDate());}
  function daysTo(s){return Math.round((dt(s)-today())/864e5);}
  function lang(s){var x=dt(s);return DAG[x.getDay()]+" "+x.getDate()+" "+MNDL[x.getMonth()]+(x.getFullYear()!==today().getFullYear()?" "+x.getFullYear():"");}
  function over(n){return n===0?"Dat is vandaag.":n===1?"Dat is morgen.":"Dat is over "+n+" dagen.";}
  function esc(s){return String(s).replace(/[&<>"']/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c];});}
  function $(i){return document.getElementById(i);}
  function byId(i){for(var k=0;k<RACES.length;k++)if(RACES[k].id===i)return RACES[k];return null;}
  function kmList(r){return r.km.map(function(k){return String(k).replace(".",",");}).join(", ")+" km";}
  function maand(r){if(!r.ym)return "";var p=r.ym.split("-");return MKORT[+p[1]-1]+(+p[0]!==today().getFullYear()?" "+p[0]:"");}
  // Zoeken: hoofdletters, accenten, streepjes en spaties tellen niet; "zeven" en "7" zijn hetzelfde.
  function norm(s){
    return String(s).toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g,"")
      .replace(/honderd/g,"100").replace(/zeven/g,"7").replace(/tien/g,"10").replace(/[^a-z0-9]/g,"");
  }
  RACES.forEach(function(r){r.zoek=norm([r.name,r.where].concat(r.alias||[]).join(" "));});
  function afstand(a,b){ // km tussen twee punten [lat, lon]
    var R=6371,t=Math.PI/180,dLa=(b[0]-a[0])*t,dLo=(b[1]-a[1])*t;
    var h=Math.sin(dLa/2)*Math.sin(dLa/2)+Math.cos(a[0]*t)*Math.cos(b[0]*t)*Math.sin(dLo/2)*Math.sin(dLo/2);
    return 2*R*Math.asin(Math.sqrt(h));
  }
  // Is de openingsdatum voorbij, dan is de loop vanzelf 'open'.
  function st(r){return (r.state==="datum"&&daysTo(r.date)<0)?"open":r.state;}
  var RANK={datum:0,onbekend:1,vol:2,open:3};
  function cmp(a,b){
    if(P){var x=a.km_af==null?1e9:a.km_af,y=b.km_af==null?1e9:b.km_af;if(x!==y)return x-y;}
    var sa=st(a),sb=st(b);
    return RANK[sa]-RANK[sb]||(sa==="datum"?dt(a.date)-dt(b.date):0)||a.name.localeCompare(b.name,"nl");
  }

  // Keuzes bewaren in deze browser; werkt ook als dat niet kan.
  var KEY="loopseintje-keuzes",set={},done=false,warn="",doneMsg="",doneList=[],busy=false;
  var F={q:"",km:[],seizoen:[],straal:0},P=null,KANDIDATEN=[],OPEN={},WP=null;
  try{var raw=localStorage.getItem(KEY);if(raw){JSON.parse(raw).forEach(function(i){if(byId(i)&&st(byId(i))!=="open")set[i]=true;});}}catch(e){}
  function save(){try{localStorage.setItem(KEY,JSON.stringify(Object.keys(set)));}catch(e){}}
  function ids(){return Object.keys(set).filter(function(i){return byId(i);});}

  // De woonplaatsenlijst pas laden als iemand gaat zoeken.
  function laadWoonplaatsen(){
    if(WP)return;WP=[];
    fetch("woonplaatsen.json").then(function(r){return r.json();}).then(function(l){
      WP=l.map(function(w){return {naam:w[0],prov:w[1],ll:[w[2],w[3]],n:norm(w[0])};});
      herken();renderAll();
    }).catch(function(){});
  }
  function herken(){
    var q=norm(F.q);
    KANDIDATEN=q.length>=2&&WP?WP.filter(function(w){return w.n===q;}):[];
    if(!KANDIDATEN.length){P=null;F.straal=0;}
    else if(!P||KANDIDATEN.indexOf(P)<0)P=KANDIDATEN[0];
    RACES.forEach(function(r){r.km_af=P&&r.ll?afstand(P.ll,r.ll):null;});
  }

  // Wat weten we niet van een loop, voor de filters die aan staan? Die loop verdwijnt niet,
  // maar komt onderaan in een eigen groep.
  var kmGekozen=function(){return F.km.filter(function(k){return k!=="trail";});};
  function past(r){ // "ja", "nee" of "onbekend"
    var onbekend=false;
    if(F.q&&!P&&r.zoek.indexOf(norm(F.q))<0)return "nee";
    if(F.km.length){
      var d=kmGekozen(),trail=F.km.indexOf("trail")>=0;
      var ok=(trail&&r.trail)||r.km.some(function(k){return d.some(function(b){return KM[b](k);});});
      if(!ok){if(d.length&&!r.km.length)onbekend=true;else return "nee";}
    }
    if(F.seizoen.length){
      if(!r.ym)onbekend=true;
      else{var m=+r.ym.split("-")[1];if(!F.seizoen.some(function(s){return SEIZOEN[s].indexOf(m)>=0;}))return "nee";}
    }
    if(P&&F.straal){
      if(r.km_af==null)onbekend=true;
      else if(r.km_af>F.straal)return "nee";
    }
    return onbekend?"onbekend":"ja";
  }
  function filtert(){return !!(F.q||F.km.length||F.seizoen.length||F.straal);}

  function statusKort(r,s){
    if(s==="datum")return "Inschrijving opent "+lang(r.date)+(r.tijd?" om "+r.tijd:"");
    if(s==="open")return "Inschrijving is nu open";
    if(s==="vol")return "Vol voor dit jaar";
    return "Openingsdatum nog niet bekend";
  }
  function regel(r){
    var s=st(r),on=!!set[r.id],open=!!OPEN[r.id];
    var meta=[r.where,maand(r)||"datum volgt",r.km.length?kmList(r):"afstand volgt"];
    if(r.km_af!=null)meta.push(Math.round(r.km_af)+" km van "+P.naam);
    var h='<li class="race'+(on?" on":"")+(s==="open"?" isopen":"")+'">';
    if(s==="open")h+='<span class="vink vrij" aria-hidden="true"></span>';
    else h+='<label class="vink"><input type="checkbox" data-pick="'+esc(r.id)+'"'+(on?" checked":"")+
      ' aria-label="Mail mij over '+esc(r.name)+'"></label>';
    h+='<button type="button" class="rkop" data-open="'+esc(r.id)+'" aria-expanded="'+open+'">'+
      '<span class="rnaam">'+esc(r.name)+(r.hot?' <span class="vollabel">raakt snel vol</span>':"")+(r.trail?' <span class="mini">trail</span>':"")+"</span>"+
      '<span class="rmeta">'+esc(meta.join(" · "))+"</span>"+
      '<span class="rstat s-'+s+'">'+esc(statusKort(r,s))+"</span></button>";
    if(open){
      h+='<div class="ruit">';
      if(s==="datum")h+="<p>De inschrijving opent op <mark>"+esc(lang(r.date))+(r.tijd?" om "+esc(r.tijd):"")+"</mark>. "+over(daysTo(r.date))+"</p>";
      else if(s==="onbekend")h+="<p>Ik weet nog niet wanneer de inschrijving opent. Vink hem aan, dan krijg je je mail zodra de organisatie de datum noemt.</p>";
      else if(s==="vol")h+="<p>Vol voor dit jaar. Vink hem aan, dan krijg je een mail als de inschrijving voor de volgende editie opent.</p>";
      else h+="<p>Je kunt je nu inschrijven. Een mail is dus niet meer nodig.</p>";
      if(r.hot)h+="<p>Deze loop raakt vaak vol. Wees er op tijd bij.</p>";
      if(r.note)h+='<p class="note">'+esc(r.note)+"</p>";
      if(r.url)h+='<p><a '+(s==="open"?'class="enroll" ':"")+'target="_blank" rel="noopener" href="'+esc(r.url)+'">'+(s==="open"?"Schrijf je in op ":"Naar ")+esc(r.site)+"</a></p>";
      h+="</div>";
    }
    return h+"</li>";
  }

  var TOON={};  // groepen die helemaal open staan
  function renderGroups(){
    var ja=[],onb=[];
    RACES.forEach(function(r){var p=past(r);if(p==="ja")ja.push(r);else if(p==="onbekend")onb.push(r);});
    var G=[
      {k:"hot",hot:true,t:"Deze lopen raken snel vol",p:"Hier wil je op tijd zijn. Bovenaan wat het eerst opent.",list:ja.filter(function(r){return r.hot;})},
      {k:"rust",t:"Hier is meestal plek genoeg",p:"Ook hier kun je een mail krijgen, maar haast is er meestal niet.",list:ja.filter(function(r){return !r.hot;})},
      {k:"onb",t:"Afstand, datum of plek nog onbekend",p:"Deze lopen passen misschien bij je filters. Dat weet ik pas als de organisatie meer vertelt.",list:onb}
    ],h="",n=0,kort=!filtert();
    G.forEach(function(g){
      if(!g.list.length)return;
      g.list.sort(cmp);n+=g.list.length;
      var alles=!kort||TOON[g.k]||g.list.length<=KORT+2,lijst=alles?g.list:g.list.slice(0,KORT);
      h+='<div class="group'+(g.hot?" hot":"")+'"><h3>'+g.t+' <span class="aantal">'+g.list.length+"</span></h3><p>"+g.p+'</p><ul class="races">';
      lijst.forEach(function(r){h+=regel(r);});
      h+="</ul>";
      if(!alles)h+='<button class="toon" type="button" data-toon="'+g.k+'">Toon alle '+g.list.length+" lopen</button>";
      else if(TOON[g.k]&&kort)h+='<button class="toon" type="button" data-toon="'+g.k+'">Toon minder</button>';
      h+="</div>";
    });
    if(!n){
      h='<div class="empty"><p><strong>Geen loop gevonden.</strong></p>';
      if(F.q&&!P)h+='<p>Mis je deze loop? Laat het me weten, dan zet ik hem erbij.</p><a class="btn" href="mailto:'+esc(CONTACT)+"?subject="+encodeURIComponent("Loop toevoegen: "+F.q)+'">Mail welke loop je mist</a>';
      else h+="<p>Probeer een ander seizoen of een andere afstand.</p>";
      h+="</div>";
    }
    $("groups").innerHTML=h;
    $("count").textContent=filtert()?n+(n===1?" loop gevonden":" lopen gevonden"):"Alle "+RACES.length+" lopen";
  }

  function renderFilters(){
    [].forEach.call($("fKm").children,function(b){b.setAttribute("aria-pressed",String(F.km.indexOf(b.getAttribute("data-km"))>=0));});
    [].forEach.call($("fSeizoen").children,function(b){b.setAttribute("aria-pressed",String(F.seizoen.indexOf(b.getAttribute("data-seizoen"))>=0));});
    $("rWaar").hidden=!P;
    if(P){
      $("lWaar").textContent="Loopjes bij "+P.naam+(KANDIDATEN.length>1?" ("+P.prov+")":"");
      [].forEach.call($("fStraal").children,function(b){b.setAttribute("aria-pressed",String(+b.getAttribute("data-straal")===F.straal));});
      $("fKies").hidden=KANDIDATEN.length<2;
      $("fKies").innerHTML=KANDIDATEN.length<2?"":KANDIDATEN.map(function(w,i){
        return '<button class="chip" type="button" data-kies="'+i+'" aria-pressed="'+(w===P)+'">'+esc(w.naam+" ("+w.prov+")")+"</button>";}).join("");
    }
    $("fReset").hidden=!filtert();
  }

  function renderJoin(){
    var list=ids(),box=$("aanmelden"),h="";
    if(done){
      h+="<h3>Bijna klaar. Kijk in je mail.</h3><p>"+esc(doneMsg)+"</p><p>Daarna krijg je een mail zodra de inschrijving opent van:</p><ul class=\"chosen\">";
      doneList.forEach(function(i){h+="<li><span>"+esc(byId(i).name)+"</span></li>";});
      h+='</ul><p class="fine">Geen mail gezien? Kijk ook even in je spam.</p><button class="textbtn" type="button" id="back">Nog meer loopjes kiezen</button>';
    }else if(!list.length){
      h+="<h3>Waar mag de mail naartoe?</h3><p>Je hebt nog geen loop aangevinkt. Kies er hierboven minstens één, dan kun je hier je e-mailadres invullen.</p>";
    }else{
      h+="<h3>Waar mag de mail naartoe?</h3><p>Je krijgt een mail zodra de inschrijving opent van:</p><ul class=\"chosen\">";
      list.forEach(function(i){h+="<li><span>"+esc(byId(i).name)+'</span><button type="button" data-rm="'+esc(i)+'">Haal weg</button></li>';});
      h+='</ul><label for="mail">Je e-mailadres</label><div class="joinrow">'+
        '<input id="mail" type="email" autocomplete="email" placeholder="jij@voorbeeld.nl">'+
        '<input id="website" type="text" class="verstopt" tabindex="-1" autocomplete="off" aria-hidden="true">'+
        '<button type="button" id="send"'+(busy?" disabled":"")+'>Mail mij als '+(list.length===1?"hij opengaat":"ze opengaan")+"</button></div>"+
        '<p class="warn" id="warn">'+esc(warn)+"</p>"+
        '<p class="fine">Je krijgt eerst een mail om je aanmelding te bevestigen. Daarna twee mails per loop: één de dag ervoor en één zodra het open is. Stoppen kan onder elke mail. Lees de <a href="privacy.html">privacyverklaring</a>.</p>';
    }
    box.innerHTML=h;
  }

  var joinVisible=false;
  function renderBar(){
    var n=ids().length,show=n>0&&!joinVisible&&!done;
    $("bar").hidden=!show;
    document.body.classList.toggle("hasbar",show);
    $("barTxt").textContent=n+(n===1?" loop gekozen":" loopjes gekozen");
  }
  function renderAll(){renderFilters();renderGroups();renderJoin();renderBar();}
  function refilter(){renderFilters();renderGroups();}
  function go(el){el.scrollIntoView({behavior:window.matchMedia("(prefers-reduced-motion:reduce)").matches?"auto":"smooth",block:"start"});}

  function send(){
    var list=ids(),v=$("mail").value.trim();
    if(!v||v.indexOf("@")<1){warn="Vul eerst je e-mailadres in.";$("warn").textContent=warn;$("mail").focus();return;}
    warn="";busy=true;$("send").disabled=true;$("warn").textContent="";
    fetch(API+"/aanmelden",{method:"POST",headers:{"Content-Type":"application/json"},
      body:JSON.stringify({email:v,loopjes:list,website:$("website").value})})
      .then(function(r){return r.json();})
      .then(function(data){
        busy=false;
        if(!data.ok){warn=data.bericht||"Dat lukte niet. Probeer het nog eens.";renderJoin();$("mail").value=v;return;}
        if(window.plausible)window.plausible("Aanmelding",{props:{loopjes:String(list.length)}});
        done=true;doneMsg=data.bericht;doneList=list;set={};save();
        renderGroups();renderJoin();renderBar();go($("aanmelden"));
      })
      .catch(function(){busy=false;warn="Dat lukte niet. Controleer je internet en probeer het nog eens.";renderJoin();$("mail").value=v;});
  }

  var CONTACT=(document.querySelector('a[href^="mailto:"]')||{href:"mailto:"}).href.replace(/^mailto:/,"").split("?")[0];

  $("fZoek").addEventListener("input",function(){F.q=this.value.trim();laadWoonplaatsen();herken();refilter();});
  $("fZoek").addEventListener("keydown",function(e){if(e.key==="Enter")this.blur();});
  $("fKm").addEventListener("click",function(e){
    var b=e.target.closest("[data-km]");if(!b)return;
    var k=b.getAttribute("data-km"),i=F.km.indexOf(k);if(i>=0)F.km.splice(i,1);else F.km.push(k);refilter();
  });
  $("fSeizoen").addEventListener("click",function(e){
    var b=e.target.closest("[data-seizoen]");if(!b)return;
    var k=b.getAttribute("data-seizoen"),i=F.seizoen.indexOf(k);if(i>=0)F.seizoen.splice(i,1);else F.seizoen.push(k);refilter();
  });
  $("fStraal").addEventListener("click",function(e){var b=e.target.closest("[data-straal]");if(!b)return;F.straal=+b.getAttribute("data-straal");refilter();});
  $("fKies").addEventListener("click",function(e){
    var b=e.target.closest("[data-kies]");if(!b)return;P=KANDIDATEN[+b.getAttribute("data-kies")];
    RACES.forEach(function(r){r.km_af=r.ll?afstand(P.ll,r.ll):null;});refilter();
  });
  $("fReset").addEventListener("click",function(){F={q:"",km:[],seizoen:[],straal:0};$("fZoek").value="";herken();refilter();});

  $("groups").addEventListener("click",function(e){
    var t=e.target.closest("[data-toon]");
    if(t){var k=t.getAttribute("data-toon");TOON[k]=!TOON[k];renderGroups();return;}
    var o=e.target.closest("[data-open]");
    if(o){var id=o.getAttribute("data-open");OPEN[id]=!OPEN[id];renderGroups();
      var nb=document.querySelector('[data-open="'+id+'"]');if(nb)nb.focus();}
  });
  $("groups").addEventListener("change",function(e){
    var c=e.target.closest("[data-pick]");if(!c)return;
    var id=c.getAttribute("data-pick");
    if(c.checked)set[id]=true;else delete set[id];
    done=false;warn="";save();
    c.closest(".race").classList.toggle("on",c.checked);
    renderJoin();renderBar();
  });
  $("aanmelden").addEventListener("click",function(e){
    var rm=e.target.closest("[data-rm]");
    if(rm){delete set[rm.getAttribute("data-rm")];save();renderAll();return;}
    if(e.target.id==="send"){send();return;}
    if(e.target.id==="back"){done=false;renderJoin();renderBar();go($("loopjes"));}
  });
  $("aanmelden").addEventListener("keydown",function(e){if(e.target.id==="mail"&&e.key==="Enter"){e.preventDefault();send();}});
  $("go").addEventListener("click",function(){go($("loopjes"));});
  $("barBtn").addEventListener("click",function(){go($("aanmelden"));var m=$("mail");if(m)setTimeout(function(){m.focus({preventScroll:true});},500);});

  if("IntersectionObserver" in window){
    new IntersectionObserver(function(en){joinVisible=en[0].isIntersecting;renderBar();},{threshold:.15}).observe($("aanmelden"));
  }
  renderAll();
})();
