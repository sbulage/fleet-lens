"""Static CSS and JS, served from memory. No external fonts, scripts or CDNs (CSP 'self')."""

from .theme import code_theme_css

CSS = """
:root{--bg:#f6f7fb;--panel:#ffffff;--panel2:#eef0f7;--text:#161a2b;--muted:#5a6280;--line:#dfe3ef;--accent:#5b5bf0;--accent2:#14b8a6;--onaccent:#ffffff;--mark:#fff3bf;--markline:#f2b705;--code:#0f1424;--codetext:#e6e9f5;--codeline:#4b5578;--bug:#e5484d;--enh:#12a594;--shadow:0 8px 30px rgba(30,40,90,.10);--tk-key:#7aa2f7;--tk-str:#9ece6a;--tk-num:#ff9e64;--tk-kw:#bb9af7;--tk-cm:#7f89b0;--tk-dash:#f7768e;--tk-p:#9aa5ce;--tk-val:#e6e9f5}
[data-theme=dark]{--bg:#0c0f1a;--panel:#141828;--panel2:#1b2036;--text:#e8ebf7;--muted:#9aa3c4;--line:#262c47;--accent:#8b8bff;--accent2:#2dd4bf;--onaccent:#0c0f1a;--mark:#3a3306;--markline:#f5c518;--code:#0a0d18;--codetext:#e6e9f5;--codeline:#4b5578;--bug:#ff6b70;--enh:#2dd4bf;--shadow:0 8px 30px rgba(0,0,0,.45);--tk-key:#7aa2f7;--tk-str:#9ece6a;--tk-num:#ff9e64;--tk-kw:#bb9af7;--tk-cm:#7f89b0;--tk-dash:#f7768e;--tk-p:#9aa5ce;--tk-val:#e6e9f5}
[data-theme=midnight]{--bg:#04050d;--panel:#0a0d1f;--panel2:#11162e;--text:#e6ebff;--muted:#8f9bd0;--line:#1c2347;--accent:#22d3ee;--accent2:#a78bfa;--onaccent:#04050d;--mark:#3a3306;--markline:#f5c518;--code:#02030a;--codetext:#dbe4ff;--codeline:#3a4577;--bug:#ff6b8b;--enh:#22d3ee;--shadow:0 8px 30px rgba(0,0,0,.6);--tk-key:#22d3ee;--tk-str:#86efac;--tk-num:#fdba74;--tk-kw:#c4b5fd;--tk-cm:#6b78b0;--tk-dash:#fb7185;--tk-p:#8fa0d8;--tk-val:#dbe4ff}
[data-theme=nord]{--bg:#2e3440;--panel:#3b4252;--panel2:#434c5e;--text:#eceff4;--muted:#aeb8cc;--line:#4c566a;--accent:#88c0d0;--accent2:#a3be8c;--onaccent:#2e3440;--mark:#4c4a2b;--markline:#ebcb8b;--code:#2b303b;--codetext:#d8dee9;--codeline:#616e88;--bug:#bf616a;--enh:#a3be8c;--shadow:0 8px 30px rgba(0,0,0,.35);--tk-key:#81a1c1;--tk-str:#a3be8c;--tk-num:#d08770;--tk-kw:#b48ead;--tk-cm:#7b88a1;--tk-dash:#bf616a;--tk-p:#9aa5b8;--tk-val:#d8dee9}
[data-theme=solarized]{--bg:#fdf6e3;--panel:#fffbf0;--panel2:#eee8d5;--text:#073642;--muted:#586e75;--line:#e0d9c0;--accent:#268bd2;--accent2:#2aa198;--onaccent:#fdf6e3;--mark:#f5e6a8;--markline:#b58900;--code:#fdf6e3;--codetext:#586e75;--codeline:#b5b19e;--bug:#dc322f;--enh:#2aa198;--shadow:0 8px 30px rgba(88,110,117,.18);--tk-key:#268bd2;--tk-str:#2aa198;--tk-num:#cb4b16;--tk-kw:#6c71c4;--tk-cm:#93a1a1;--tk-dash:#dc322f;--tk-p:#93a1a1;--tk-val:#586e75}
[data-theme=contrast]{--bg:#000000;--panel:#0b0b0b;--panel2:#1a1a1a;--text:#ffffff;--muted:#e0e0e0;--line:#8a8a8a;--accent:#ffd400;--accent2:#00e5ff;--onaccent:#000000;--mark:#4d4000;--markline:#ffd400;--code:#000000;--codetext:#ffffff;--codeline:#9a9a9a;--bug:#ff6b6b;--enh:#00e5ff;--shadow:none;--tk-key:#6cb6ff;--tk-str:#7ee787;--tk-num:#ffa657;--tk-kw:#d2a8ff;--tk-cm:#b8b8b8;--tk-dash:#ff7b72;--tk-p:#e0e0e0;--tk-val:#ffffff}
@media (prefers-color-scheme:dark){:root:not([data-theme]){--bg:#0c0f1a;--panel:#141828;--panel2:#1b2036;--text:#e8ebf7;--muted:#9aa3c4;--line:#262c47;--accent:#8b8bff;--accent2:#2dd4bf;--onaccent:#0c0f1a;--mark:#3a3306;--markline:#f5c518;--code:#0a0d18;--codetext:#e6e9f5;--codeline:#4b5578;--bug:#ff6b70;--enh:#2dd4bf;--shadow:0 8px 30px rgba(0,0,0,.45);--tk-key:#7aa2f7;--tk-str:#9ece6a;--tk-num:#ff9e64;--tk-kw:#bb9af7;--tk-cm:#7f89b0;--tk-dash:#f7768e;--tk-p:#9aa5ce;--tk-val:#e6e9f5}}
"""+code_theme_css()+"""
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--text);
font:15px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,Ubuntu,sans-serif}
body:before{content:"";position:fixed;inset:0;z-index:-1;pointer-events:none;
background:radial-gradient(900px 400px at 15% -10%,color-mix(in srgb,var(--accent) 18%,transparent),transparent),
radial-gradient(700px 360px at 95% 0%,color-mix(in srgb,var(--accent2) 14%,transparent),transparent)}
a{color:var(--accent)}
:focus-visible{outline:3px solid var(--accent);outline-offset:2px;border-radius:8px}
header{position:sticky;top:0;z-index:5;backdrop-filter:blur(14px);background:color-mix(in srgb,var(--bg) 78%,transparent);
border-bottom:1px solid var(--line)}
.bar{max-width:1560px;margin:0 auto;padding:12px 20px;display:flex;gap:12px 18px;align-items:center;flex-wrap:wrap}
.brand{display:flex;align-items:center;gap:18px;flex:none}
.tools{display:flex;flex-wrap:wrap;align-items:center;gap:10px;flex:none}

.logo{font-weight:800;letter-spacing:-.03em;font-size:28px;line-height:1;white-space:nowrap;background:linear-gradient(90deg,var(--accent),var(--accent2));
-webkit-background-clip:text;background-clip:text;color:transparent;text-decoration:none}
form.search{flex:1 1 340px;display:flex;gap:8px;min-width:0}
input[type=text]{flex:1;padding:11px 14px;border-radius:12px;border:1px solid var(--line);background:var(--panel);
color:var(--text);font:inherit}
button,.btn{white-space:nowrap;cursor:pointer;border:1px solid var(--line);background:var(--panel);color:var(--text);border-radius:12px;
padding:10px 16px;font:inherit;font-weight:600;text-decoration:none;display:inline-flex;align-items:center;gap:8px}
button.primary,.btn.primary{background:linear-gradient(135deg,var(--accent),var(--accent2));color:var(--onaccent);border:0}
button[disabled]{opacity:.55;cursor:not-allowed}
.shell{max-width:1560px;margin:0 auto;display:flex;align-items:flex-start;gap:8px;padding:0 20px}
main{flex:1;min-width:0;padding:22px 0 60px}
aside#sidebar{width:250px;flex:none;position:sticky;top:78px;margin-top:22px;background:var(--panel);border:1px solid var(--line);
border-radius:18px;box-shadow:var(--shadow);padding:10px 12px;max-height:calc(100vh - 100px);overflow:auto}
aside#sidebar.collapsed{width:48px;padding:10px 6px;overflow:hidden}
aside#sidebar.collapsed #sbbody,aside#sidebar.collapsed .sbhead strong{display:none}
.sbhead{display:flex;justify-content:space-between;align-items:center;margin-bottom:6px}
.sbhead button{padding:2px 10px;border-radius:10px}
ul.recent{list-style:none;margin:0;padding:0}
ul.recent a{display:grid;grid-template-columns:10px 1fr;column-gap:8px;padding:8px 6px;border-radius:10px;text-decoration:none;color:var(--text)}
ul.recent a:hover{background:var(--panel2)}
ul.recent .rt{font-size:13px;line-height:1.3;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
ul.recent .rn{grid-column:2;font:11px ui-monospace,monospace;color:var(--muted)}
.dot{width:9px;height:9px;border-radius:50%;margin-top:5px;background:var(--muted)}
.dot.bug{background:var(--bug)}.dot.enhancement{background:var(--enh)}
.docs{flex:none;font-size:12px;line-height:1.35;color:var(--muted);white-space:nowrap}.docs #sync-ago{font-weight:700;color:var(--text)}
.themesel select{padding:9px 10px;border-radius:12px;border:1px solid var(--line);background:var(--panel);color:var(--text);font:inherit;font-weight:600}
.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
@media (max-width:900px){.shell{flex-direction:column}aside#sidebar{width:100%;position:static}}
.hero{padding:60px 0;text-align:center}.hero-art{width:220px;max-width:60%;height:auto;margin:0 auto 6px;display:block}.hero h1{font-size:40px;letter-spacing:-.03em;margin:0 0 10px}
.hero p{color:var(--muted);max-width:620px;margin:0 auto}
.title{display:flex;gap:12px;align-items:center;flex-wrap:wrap;margin-bottom:6px}
.title h1{font-size:22px;margin:0;letter-spacing:-.02em}
.meta{color:var(--muted);margin-bottom:18px}
.chip{display:inline-flex;align-items:center;gap:6px;border-radius:999px;padding:3px 12px;font-size:13px;font-weight:700;
border:1px solid var(--line);background:var(--panel)}
.chip.bug{color:var(--bug);border-color:var(--bug)}.chip.enhancement{color:var(--enh);border-color:var(--enh)}
.seg{display:inline-flex;background:var(--panel2);border-radius:12px;padding:4px;gap:2px;flex-wrap:wrap}
.seg a,.seg button{border:0;background:transparent;border-radius:9px;padding:7px 14px;font-weight:600;color:var(--muted);
text-decoration:none;font-size:14px}
.seg a[aria-current=true],.seg button[aria-selected=true]{background:var(--panel);color:var(--text);box-shadow:var(--shadow)}
.grid{display:grid;grid-template-columns:minmax(280px,380px) minmax(0,1fr);gap:20px}.grid>*{min-width:0}
@media (max-width:900px){.grid{grid-template-columns:1fr}}
.card{background:var(--panel);border:1px solid var(--line);border-radius:18px;padding:16px 18px;box-shadow:var(--shadow);margin-bottom:14px}
.card h3{margin:0 0 4px;font-size:16px}.card p{margin:6px 0;color:var(--muted);font-size:14px}
.card details summary{cursor:pointer;color:var(--accent);font-size:13px}
.cite{font:12px ui-monospace,SFMono-Regular,Menlo,monospace;color:var(--accent)}
.score{float:right;color:var(--muted);font-size:12px}
.panel{background:var(--panel);border:1px solid var(--line);border-radius:18px;box-shadow:var(--shadow);overflow:hidden}
.panelhead{display:flex;justify-content:space-between;align-items:center;gap:10px;padding:12px 14px;flex-wrap:wrap;border-bottom:1px solid var(--line)}
pre.yaml{margin:0;background:var(--code);color:var(--codetext);padding:14px 0;overflow:auto;max-height:70vh;
font:13px/1.6 ui-monospace,SFMono-Regular,Menlo,monospace;tab-size:2}
pre.yaml span.l{display:block;padding:0 16px;white-space:pre}
pre.yaml span.rel{background:color-mix(in srgb,var(--markline) 22%,transparent);box-shadow:inset 3px 0 var(--markline)}
pre.yaml span.cm{color:var(--tk-cm)}
pre.yaml span.l::before{content:attr(data-n);display:inline-block;min-width:3em;margin-right:14px;text-align:right;color:var(--codeline);user-select:none}
.t-key{color:var(--tk-key);font-weight:600}.t-str{color:var(--tk-str)}.t-num{color:var(--tk-num)}.t-kw{color:var(--tk-kw)}.t-cm{color:var(--tk-cm);font-style:italic}
.t-dash{color:var(--tk-dash)}.t-p{color:var(--tk-p)}.t-val{color:var(--tk-val)}
.fields{padding:12px 16px;border-top:1px solid var(--line)}
.fields h4{margin:0 0 8px}.fields li{margin:4px 0;font-size:14px}.fields code{background:var(--panel2);padding:1px 6px;border-radius:6px}
.hint{color:var(--muted);font-size:14px;padding:10px 16px}
.err{background:color-mix(in srgb,var(--bug) 12%,var(--panel));border:1px solid var(--bug);border-radius:14px;padding:14px 16px}
.row{display:flex;gap:10px;align-items:center;flex-wrap:wrap}
.spacer{flex:1}
.bgrid{display:grid;grid-template-columns:minmax(240px,300px) minmax(0,1fr);gap:18px}
@media (max-width:900px){.bgrid{grid-template-columns:1fr}}
#palette{max-height:62vh;overflow:auto;padding:6px 10px}#palette summary{cursor:pointer;font:12px ui-monospace,monospace;color:var(--muted);padding:6px 0}
.chipf{display:flex;justify-content:space-between;align-items:center;gap:6px;padding:5px 10px;margin:3px 0;border:1px solid var(--line);
border-radius:10px;background:var(--panel2);cursor:grab;font:13px ui-monospace,monospace}
.chipf.opt{border-style:dashed}.chipf button{padding:0 9px;border-radius:8px}
#dropzone{min-height:180px;border:2px dashed var(--line);border-radius:18px;padding:14px;transition:border-color .15s,background .15s}
#dropzone.over{border-color:var(--accent);background:color-mix(in srgb,var(--accent) 8%,transparent)}
.item{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:10px 12px;margin-bottom:10px}
.ih{display:flex;gap:10px;align-items:center}.ih code{font-weight:700}.ih .cite{flex:1}.ih button{padding:0 10px}
.idoc{color:var(--muted);font-size:13px;margin:4px 0 6px}
.item input,.item textarea{width:100%;padding:8px 10px;border-radius:10px;border:1px solid var(--line);background:var(--panel2);
color:var(--text);font:13px ui-monospace,monospace}
#warns{color:var(--bug);margin:8px 16px}
nav.top{display:flex;gap:2px}nav.top a{color:var(--muted);text-decoration:none;font-weight:600;padding:6px 8px}nav.top a:hover{color:var(--text)}
button.danger{background:#d92d20;border-color:#d92d20;color:#fff}button.danger:hover{background:#b42318}
.vbox{margin:0;padding:10px 16px;border-bottom:1px solid var(--line);font-size:14px}.vbox:empty{display:none}
.vbox.ok{background:color-mix(in srgb,var(--enh) 14%,var(--panel))}.vbox.bad{background:color-mix(in srgb,var(--bug) 12%,var(--panel))}
.vbox ul{margin:6px 0 0;padding-left:20px}.vbox code{background:var(--panel2);padding:1px 6px;border-radius:6px}
.vbox .w{color:#b45309}.vbox .i{color:var(--muted)}.vbox small{color:var(--muted)}
.crdbad{color:var(--bug);font:11px ui-monospace,monospace;margin-left:6px}.hintb{color:var(--accent);font-size:13px;margin:2px 0 6px}
dialog#ai-dialog{border:1px solid var(--line);border-radius:20px;background:var(--panel);color:var(--text);padding:0;
width:min(820px,94vw);box-shadow:var(--shadow)}dialog::backdrop{background:rgba(5,8,20,.55);backdrop-filter:blur(3px)}
.aibox{padding:20px 24px}.aibox h2{margin:0 0 8px}.aibox label{display:block;margin:10px 0;font-weight:600}
.aibox input[type=text],.aibox select{display:block;width:100%;margin-top:4px;padding:10px 12px;border-radius:10px;
border:1px solid var(--line);background:var(--panel2);color:var(--text);font:inherit}
.aibox fieldset{border:1px solid var(--line);border-radius:12px;margin:10px 0}.aibox fieldset label{font-weight:500;margin:6px 0}
.aibox input[type=radio]{display:inline;width:auto;margin-right:6px}.aibox pre.yaml{border-radius:12px;padding:10px 0}
.warnb{color:#b45309}.pb12{padding:0 0 12px!important}.mb16{margin-bottom:16px}.mb12{margin-bottom:12px}.h2m{font-size:15px;color:var(--muted)}
.pad10{padding:10px 10px 0}.my14{margin:14px 0}.my8{margin:8px 0}.mt14{margin-top:14px}.p0{padding:0!important}
pre.yaml.mh120{max-height:120px}pre.yaml.mh260{max-height:260px}pre.yaml.mh55w{max-height:55vh;white-space:pre-wrap}
.panelhead .tools2{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
select.mini{padding:6px 8px;border-radius:10px;border:1px solid var(--line);background:var(--panel);color:var(--text);font:inherit;font-size:13px}
input.fname{padding:6px 10px;border-radius:10px;border:1px solid var(--line);background:var(--panel2);color:var(--text);
font:13px ui-monospace,monospace;width:200px;flex:none}
input.fname[readonly]{opacity:.75}
pre.yaml[data-cm=compact] span.cmx{display:none}pre.yaml[data-cm=none] span.cmr,pre.yaml[data-cm=none] span.bl{display:none}
pre.yaml[data-cm=compact] span.cmh::after{content:"  \\2026 +" attr(data-more) " more";color:var(--tk-cm);opacity:.7}
details.fields{border-top:1px solid var(--line);padding:8px 16px}details.fields summary{cursor:pointer;color:var(--accent);font-size:13px}
details.fields ul{margin:8px 0 0}
.grow{flex:1 1 auto;min-width:0}
input.fname:disabled{opacity:.5;cursor:not-allowed}.vstate.idle{font-weight:500;color:var(--muted)}
pre.yaml#out-text:empty{min-height:64px}pre.yaml#out-text:empty:before{content:attr(data-empty);display:block;padding:18px 16px;color:var(--tk-cm);font-style:italic}
.vstate{display:inline-flex;align-items:center;font-size:14px;font-weight:700}
.vstate.ok .vmark{background:var(--enh)}.vstate.bad .vmark{background:var(--bug)}.vstate .vmark{margin-right:8px}
.vmark{display:inline-flex;width:22px;height:22px;border-radius:50%;align-items:center;justify-content:center;color:#fff;font-weight:800;
margin-right:8px;cursor:help;font-size:13px}.vbox.ok .vmark{background:var(--enh)}.vbox.bad .vmark{background:var(--bug)}
.score{cursor:help;border-bottom:1px dotted var(--muted)}
.typefix{display:inline-flex;align-items:center;gap:8px;color:var(--muted);font-size:13px}
/* glossary tiles */
.gbar{display:flex;gap:12px;align-items:center;flex-wrap:wrap;margin:6px 0 20px}.gbar input{max-width:340px}
.chips{display:flex;gap:6px;flex-wrap:wrap}.fchip{padding:6px 14px;border-radius:999px;font-size:13px}
.fchip.on{background:linear-gradient(135deg,var(--accent),var(--accent2));color:var(--onaccent);border-color:transparent}
.tiles{display:grid;grid-template-columns:repeat(auto-fill,minmax(270px,1fr));gap:16px}
.tile{position:relative;background:var(--panel);border:1px solid var(--line);border-radius:20px;padding:18px 18px 16px;box-shadow:var(--shadow);
overflow:hidden;transition:transform .18s ease,box-shadow .18s ease;--c:var(--accent)}
.tile:before{content:"";position:absolute;left:0;right:0;top:0;height:5px;background:linear-gradient(90deg,var(--c),transparent)}
.tile:hover{transform:translateY(-4px)}
@media (prefers-reduced-motion:reduce){.tile{transition:none}.tile:hover{transform:none}}
.gt-docs{--c:var(--accent2)}.gt-safe{--c:var(--bug)}.gt-fleet{--c:var(--enh)}
.tile-tag{font-size:11px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:var(--c)}
.tile h3{margin:6px 0 10px;font-size:18px;letter-spacing:-.01em}.tile p{margin:10px 0 0;color:var(--muted);font-size:14px}
.demo{display:flex;gap:8px;align-items:center;flex-wrap:wrap;min-height:34px;padding:10px 12px;border-radius:14px;
background:var(--panel2);font-size:13px}.demo code{background:var(--panel);padding:2px 8px;border-radius:8px;font-size:12px}
.demo .eq{color:var(--muted);font-size:12px}.demo .arrow{color:var(--muted)}
.pill{padding:3px 11px;border-radius:999px;border:1px solid var(--line);background:var(--panel);font-size:12px;font-weight:600}
.pill.ok{border-color:var(--enh);color:var(--enh)}.pill.warn{border-color:#b45309;color:#b45309}
.mini-line{font:12px ui-monospace,monospace;padding:3px 10px;border-radius:6px;background:var(--code);color:var(--tk-key);display:inline-block}
.mini-line.rel{box-shadow:inset 3px 0 var(--markline);background:color-mix(in srgb,var(--markline) 22%,var(--code))}
.sw{width:22px;height:22px;border-radius:7px;display:inline-block}.sw-key{background:var(--tk-key)}.sw-str{background:var(--tk-str)}
.sw-num{background:var(--tk-num)}.sw-kw{background:var(--tk-kw)}.sw-cm{background:var(--tk-cm)}
.vmark.okd{background:var(--enh);margin:0}.vmark.badd{background:var(--bug);margin:0}
.fakebtn{padding:7px 14px;border-radius:12px;font-weight:600;background:linear-gradient(135deg,var(--accent),var(--accent2));color:var(--onaccent)}
.logo+nav.top{margin-left:2px}
[hidden]{display:none!important}
"""

JS = r"""
var FleetHL=(function(){
  function split(rest){ // value and trailing comment, ignoring # inside quotes
    var q=null,i;for(i=0;i<rest.length;i++){var c=rest[i];
      if(q){if(c==='\\'&&q==='"'){i++;}else if(c===q)q=null;}
      else if(c==='"'||c==="'")q=c;
      else if(c==='#'&&(i===0||/\s/.test(rest[i-1])))return [rest.slice(0,i),rest.slice(i)];}
    return [rest,''];}
  function value(v){var t=v.trim();
    if(!t)return 'p';
    if(/^("|').*\1$/.test(t))return 'str';
    if(/^(true|false|yes|no|null|~|True|False|Null)$/.test(t))return 'kw';
    if(/^[-+]?(\d+\.?\d*|\.\d+)([eE][-+]?\d+)?$/.test(t))return 'num';
    if(/^[|>][-+]?$/.test(t))return 'kw';
    if(/^[\[{]/.test(t))return 'p';
    return 'val';}
  // [[class, text], ...] for one line
  function tokens(line){
    var m=/^(\s*)(#.*)$/.exec(line);if(m)return [['p',m[1]],['cm',m[2]]];
    var out=[],ind=/^\s*/.exec(line)[0],rest=line.slice(ind.length);
    if(ind)out.push(['p',ind]);
    while(rest==='-'||rest.indexOf('- ')===0){out.push(['dash','-']);rest=rest.slice(1);
      var sp=/^\s*/.exec(rest)[0];if(sp){out.push(['p',sp]);rest=rest.slice(sp.length);}}
    var k=/^("[^"]*"|'[^']*'|[^\s#'"\[{][^:#]*?)(:)(?=\s|$)/.exec(rest);
    if(k){out.push(['key',k[1]]);out.push(['p',':']);rest=rest.slice(k[0].length);}
    var parts=split(rest),v=parts[0],c=parts[1];
    if(v){var lead=/^\s*/.exec(v)[0],body=v.slice(lead.length),trail=/\s*$/.exec(body)[0];
      if(lead)out.push(['p',lead]);body=body.slice(0,body.length-trail.length);
      if(body)out.push([k||/^[\[{]/.test(body)?value(body):'val',body]);
      if(trail)out.push(['p',trail]);}
    if(c)out.push(['cm',c]);
    return out;}
  function fill(pre,text,start,extra){ // one span.l per line; marks keep their own class
    pre.textContent='';
    text.replace(/\n$/,'').split('\n').forEach(function(line,i){
      var row=document.createElement('span');row.className='l'+((extra&&extra[i])||'');row.dataset.n=String((start||1)+i);
      var t=tokens(line);if(!line)row.textContent=' ';
      t.forEach(function(tok){var s=document.createElement('span');s.className='t-'+tok[0];s.textContent=tok[1];row.appendChild(s);});
      pre.appendChild(row);});}
  function enhance(pre){ // re-colour server-rendered lines in place, keeping their classes and titles
    pre.querySelectorAll('span.l').forEach(function(row){var line=row.textContent;row.textContent='';
      if(!line.trim()){row.textContent=' ';return;}
      tokens(line).forEach(function(tok){var s=document.createElement('span');s.className='t-'+tok[0];s.textContent=tok[1];row.appendChild(s);});});}
  function markComments(pre){var rows=[].slice.call(pre.querySelectorAll('span.l')),isC=rows.map(function(r){return /^\s*#/.test(r.textContent);});
  rows.forEach(function(r){r.classList.remove('cmx','cmh','cmr','bl');r.classList.toggle('bl',!r.textContent.trim());r.removeAttribute('data-more');});
  for(var i=0;i<rows.length;i++){if(!isC[i])continue;rows[i].classList.add('cmr');
    if(i>0&&isC[i-1]){rows[i].classList.add('cmx');}else{var n=1;while(isC[i+n])n++;if(n>1){rows[i].classList.add('cmh');rows[i].dataset.more=String(n-1);}}}}
  return {tokens:tokens,fill:fill,enhance:enhance,markComments:markComments};
})();
if(typeof window!=='undefined')window.FleetHL=FleetHL;

(function(){
var root=document.documentElement,sel=document.getElementById('theme-select');
if(sel){sel.value=root.getAttribute('data-theme')||'auto';
sel.addEventListener('change',function(){if(sel.value==='auto'){root.removeAttribute('data-theme');localStorage.removeItem('theme');}
else{root.setAttribute('data-theme',sel.value);localStorage.setItem('theme',sel.value);}});}
var gs=document.getElementById('gloss-search');
if(gs){var tiles=[].slice.call(document.querySelectorAll('.tile')),cat='all',cnt=document.getElementById('gloss-count'),none=document.getElementById('gloss-empty');
function filt(){var q=gs.value.trim().toLowerCase(),n=0;tiles.forEach(function(t){var ok=(cat==='all'||t.dataset.cat===cat)&&(!q||t.dataset.hay.indexOf(q)>=0);t.hidden=!ok;if(ok)n++;});
cnt.textContent=n+' of '+tiles.length;none.hidden=n>0;}
gs.addEventListener('input',filt);
document.querySelectorAll('.fchip').forEach(function(b){b.addEventListener('click',function(){cat=b.dataset.filter;
document.querySelectorAll('.fchip').forEach(function(x){x.classList.toggle('on',x===b);});filt();});});filt();}
var sync=document.getElementById('sync-ago');
function ago(iso){var t=Date.parse(iso);if(!t)return '';var m=Math.floor((Date.now()-t)/60000);
if(m<2)return 'just now';if(m<90)return m+' min ago';var h=Math.floor(m/60);return h<48?h+' h '+(m%60)+' min ago':Math.floor(h/24)+' days ago';}
if(sync&&sync.dataset.ts){var tick=function(){sync.textContent='synced '+ago(sync.dataset.ts);};tick();setInterval(tick,30000);}
document.querySelectorAll('form[data-confirm]').forEach(function(f){f.addEventListener('submit',function(e){
if(!confirm(f.dataset.confirm))e.preventDefault();});});
if(document.body.dataset.restarting){var tries=0;(function poll(){tries++;
fetch('/static/app.css',{cache:'no-store'}).then(function(r){if(r.ok&&tries>2)location.href='/';else setTimeout(poll,700);})
.catch(function(){setTimeout(poll,700);});})();}
var sb=document.getElementById('sidebar'),sbt=document.getElementById('sb-toggle');
function setSb(c){if(!sb)return;sb.classList.toggle('collapsed',c);sbt.setAttribute('aria-expanded',!c);
sbt.innerHTML=c?'&raquo;':'&laquo;';sbt.title=c?'Expand sidebar':'Collapse sidebar';}
if(sb){setSb(localStorage.getItem('sidebar')==='collapsed');
sbt.addEventListener('click',function(){var c=!sb.classList.contains('collapsed');setSb(c);localStorage.setItem('sidebar',c?'collapsed':'open');});}
document.querySelectorAll('pre.yaml[data-raw]').forEach(function(p){FleetHL.enhance(p);FleetHL.markComments(p);});
document.querySelectorAll('select.codetheme').forEach(function(sel){sel.value=localStorage.getItem('code-theme')||'follow';
sel.addEventListener('change',function(){var v=sel.value;if(v==='follow'){root.removeAttribute('data-code');localStorage.removeItem('code-theme');}
else{root.setAttribute('data-code',v);localStorage.setItem('code-theme',v);}
document.querySelectorAll('select.codetheme').forEach(function(o){o.value=v;});});});
var cmMode=localStorage.getItem('cm-mode')||'compact';
function applyCm(v){cmMode=v;localStorage.setItem('cm-mode',v);document.querySelectorAll('pre.yaml[data-cm]').forEach(function(p){p.dataset.cm=v;});
document.querySelectorAll('select.cmmode').forEach(function(o){o.value=v;});}
document.querySelectorAll('select.cmmode').forEach(function(sel){sel.addEventListener('change',function(){applyCm(sel.value);});});
applyCm(cmMode);
var tabs=document.querySelectorAll('[role=tab]');
function show(name){tabs.forEach(function(t){var on=t.dataset.tab===name;t.setAttribute('aria-selected',on);t.tabIndex=on?0:-1;});
document.querySelectorAll('[data-panel]').forEach(function(p){p.hidden=p.dataset.panel!==name;});}
tabs.forEach(function(t,i){t.addEventListener('click',function(){show(t.dataset.tab);});
t.addEventListener('keydown',function(e){var d=e.key==='ArrowRight'?1:e.key==='ArrowLeft'?-1:0;if(!d)return;
var n=tabs[(i+d+tabs.length)%tabs.length];n.focus();show(n.dataset.tab);});});
document.querySelectorAll('[data-copy]').forEach(function(b){b.addEventListener('click',function(){
var pre=document.getElementById(b.dataset.copy);navigator.clipboard.writeText(pre.dataset.raw).then(function(){
var old=b.textContent;b.textContent='Copied';setTimeout(function(){b.textContent=old;},1200);});});});
})();
"""
