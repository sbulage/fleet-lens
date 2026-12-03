"""Client code for the builder page. `generate` is pure so it can be unit-tested in Node."""

BUILDER_JS = r"""
(function(root){
'use strict';
function wrap(text,width){var words=String(text).split(/\s+/).filter(Boolean),lines=[],cur='';
words.forEach(function(w){if((cur+' '+w).trim().length>width&&cur){lines.push(cur);cur=w;}else cur=(cur+' '+w).trim();});
if(cur)lines.push(cur);return lines;}
function pad(n){return new Array(n+1).join(' ');}
// selection: [{path, value, type, doc, cite, line}] ; opts: {header:[...], comments:bool}
function generate(selection,opts){
  var out=(opts.header||[]).slice(),warn=[],emitted={},count=0,
  sel=selection.slice().sort(function(a,b){return a.line-b.line;});
  sel.forEach(function(f){
    var segs=f.path.split('.'),depth=segs.length-1,i;
    var val=String(f.value==null?'':f.value).replace(/\s+$/,'');
    if(!val.trim()){warn.push(f.path+' has no value and was skipped');return;}
    for(i=0;i<depth;i++){var pre=segs.slice(0,i+1).join('.');
      if(!emitted[pre]){emitted[pre]=1;out.push(pad(2*i)+segs[i]+':');}}
    var mode=opts.comments===true?'full':(opts.comments||'none');
    if(mode==='full'){wrap(f.doc||'',88).forEach(function(l){out.push(pad(2*depth)+'# '+l);});
      out.push(pad(2*depth)+'# source: '+f.cite);}
    else if(mode==='compact'&&f.doc){var first=String(f.doc).split(/(?<=[.!?])\s/)[0];
      out.push(pad(2*depth)+'# '+(first.length>100?first.slice(0,97).trimEnd()+'...':first));}
    count++;
    if(f.type==='block'){
      val.split('\n').forEach(function(l){out.push(l.trim()?pad(2*depth)+l:'');});
    }else out.push(pad(2*depth)+segs[depth]+': '+val.trim());
  });
  return {text:out.join('\n')+(out.length?'\n':''),warnings:warn,count:count};
}
function validate(key,selection){
  var w=[],has=function(p){return selection.some(function(f){return f.path===p&&String(f.value).trim();});};
  if(key==='gitrepo'){
    if(!has('metadata.name'))w.push('metadata.name is required');
    if(!has('spec.repo'))w.push('spec.repo is required (the docs call it the only required field)');
    var n=selection.filter(function(f){return f.path==='metadata.name';})[0];
    if(n&&!/^[a-z0-9]([-a-z0-9.]*[a-z0-9])?$/.test(String(n.value).trim()))w.push('metadata.name must be a lowercase DNS name');
  }
  return w;}
root.FleetBuilder={generate:generate,validate:validate};
if(typeof document==='undefined')return;

var data=JSON.parse(document.getElementById('builder-data').textContent),
    byPath={};data.fields.forEach(function(f){byPath[f.path]=f;});
var chosen={};            // path -> {value}
var $=function(id){return document.getElementById(id);};
function el(tag,cls,text){var e=document.createElement(tag);if(cls)e.className=cls;if(text!=null)e.textContent=text;return e;}

function add(path){if(chosen[path]||!byPath[path])return;chosen[path]={value:byPath[path].value};render();}
function remove(path){delete chosen[path];render();}

var openState={};   // group name -> open? remembered across re-renders so a drop does not collapse your place
function renderPalette(){
  var q=$('pal-search').value.toLowerCase(),box=$('palette'),keep=box.scrollTop;box.textContent='';
  var groups={},order=[];
  data.fields.forEach(function(f){
    if(chosen[f.path])return;
    if(q&&(f.path+' '+f.doc).toLowerCase().indexOf(q)<0)return;
    var segs=f.path.split('.'),g=segs.length>1?segs.slice(0,-1).join('.'):'(root)';
    if(!groups[g]){groups[g]=[];order.push(g);} groups[g].push(f);});
  if(!order.length)box.appendChild(el('p','hint','No more fields match.'));
  order.forEach(function(g){
    var d=el('details');d.open=q?true:(g in openState?openState[g]:(order.length<4||g==='spec'));d.dataset.group=g;
    d.addEventListener('toggle',function(){if(!$('pal-search').value)openState[g]=d.open;});
    d.appendChild(el('summary',null,g+'  ('+groups[g].length+')'));
    groups[g].forEach(function(f){
      var row=el('div','chipf'+(f.optional?' opt':''));row.draggable=true;row.tabIndex=0;row.dataset.path=f.path;
      row.title=(f.doc||'no doc comment')+'\n'+f.cite;
      row.appendChild(el('span','fn',f.path.split('.').pop()));
      if(f.crd===false)row.appendChild(el('span','crdbad','not in CRD'));
      var b=el('button',null,'+');b.type='button';b.setAttribute('aria-label','Add '+f.path);
      b.addEventListener('click',function(){add(f.path);});row.appendChild(b);
      row.addEventListener('dragstart',function(e){e.dataTransfer.setData('text/plain',f.path);e.dataTransfer.effectAllowed='copy';});
      row.addEventListener('keydown',function(e){if(e.key==='Enter'){add(f.path);}});
      d.appendChild(row);});
    box.appendChild(d);});
  box.scrollTop=keep;
}
function renderCanvas(){
  var box=$('canvas');box.textContent='';
  var paths=Object.keys(chosen).sort(function(a,b){return byPath[a].line-byPath[b].line;});
  $('canvas-empty').hidden=paths.length>0;
  paths.forEach(function(p){
    var f=byPath[p],card=el('div','item');card.dataset.path=p;
    var head=el('div','ih');head.appendChild(el('code',null,p));head.appendChild(el('span','cite',f.cite));
    var rm=el('button',null,'×');rm.type='button';rm.setAttribute('aria-label','Remove '+p);
    rm.addEventListener('click',function(){remove(p);});head.appendChild(rm);card.appendChild(head);
    if(f.hint)card.appendChild(el('p','hintb',f.hint));
    else if(f.doc)card.appendChild(el('p','idoc',f.doc.length>200?f.doc.slice(0,200)+'…':f.doc));
    if(f.crd===false)card.appendChild(el('p','crdbad','This field is in the docs but not in the Fleet CRD ('+data.crd+'). Fleet would reject it.'));
    var inp=f.type==='block'?el('textarea'):el('input');if(f.type!=='block')inp.type='text';else inp.rows=Math.min(10,(chosen[p].value.match(/\n/g)||[]).length+3);
    inp.value=chosen[p].value;inp.spellcheck=false;inp.setAttribute('aria-label','Value for '+p);
    if(f.type==='block'&&!f.value)inp.placeholder='YAML for '+p.split('.').pop()+' (see the docs reference)';
    inp.addEventListener('input',function(){chosen[p].value=inp.value;});card.appendChild(inp);
    box.appendChild(card);});
}
function render(){renderPalette();renderCanvas();}

var canvas=$('dropzone');
canvas.addEventListener('dragover',function(e){e.preventDefault();canvas.classList.add('over');});
canvas.addEventListener('dragleave',function(){canvas.classList.remove('over');});
canvas.addEventListener('drop',function(e){e.preventDefault();canvas.classList.remove('over');
  var p=e.dataTransfer.getData('text/plain');add(p);});
$('pal-search').addEventListener('input',renderPalette);

function selection(){return Object.keys(chosen).map(function(p){var f=byPath[p];
  return {path:p,value:chosen[p].value,type:f.type,doc:f.doc,cite:f.cite,line:f.line};});}
$('generate').addEventListener('click',function(){
  var sel=selection(),res=generate(sel,{header:data.header,comments:$('opt-comments').value}),
      warns=validate(data.key,sel).concat(res.warnings);
  var has=res.count>0&&res.text.trim().length>0;if(has)FleetHL.fill($('out-text'),res.text,1);else $('out-text').textContent='';$('out-text').dataset.raw=has?res.text:'';
  var w=$('warns');w.textContent='';warns.forEach(function(t){w.appendChild(el('li',null,t));});
  setOut(has);if(has)setFile();
  $('out').scrollIntoView({behavior:'smooth',block:'nearest'});
  checkCrd(res.text);});
function setOut(has){['out-copy','out-dl','out-file'].forEach(function(i){$(i).disabled=!has;});}
function resetOut(){var t=$('out-text');t.textContent='';t.dataset.raw='';$('warns').textContent='';$('validation').textContent='';$('validation').className='vbox';
  var st=$('vstate');st.className='vstate idle';st.removeAttribute('title');st.textContent='Generate a file to check it against the Fleet CRD.';setOut(false);}
var FILE_RE=/^[A-Za-z0-9][A-Za-z0-9._-]{0,58}\.(yaml|yml)$/;
function setFile(){var f=$('out-file');if(data.key==='fleetyaml'){f.value='fleet.yaml';f.readOnly=true;}
  else if(!f.value||!FILE_RE.test(f.value)){f.value='gitrepo.yaml';f.readOnly=false;}}
function fileName(){var f=$('out-file');if(data.key==='fleetyaml')return 'fleet.yaml';
  if(!FILE_RE.test(f.value)){f.value='gitrepo.yaml';var w=$('warns');w.appendChild(el('li',null,'File name must be letters, digits, . _ - and end in .yaml or .yml: using gitrepo.yaml'));}
  return f.value;}
function checkCrd(text){
  var box=$('validation'),st=$('vstate');box.textContent='';box.className='vbox';st.className='vstate';st.textContent='Checking against the Fleet CRD…';
  if(!text.trim()){st.className='vstate idle';st.textContent='Nothing to check yet: add fields with a value.';return;}
  var body=new URLSearchParams({csrf:document.querySelector('meta[name=csrf]').content,kind:data.key,yaml:text});
  fetch('/validate',{method:'POST',body:body,headers:{'Content-Type':'application/x-www-form-urlencoded'}})
  .then(function(r){return r.json();}).then(function(v){renderCheck(box,st,v);})
  .catch(function(){st.className='vstate bad';st.textContent='Could not reach the validator.';});}
function renderCheck(box,st,v){
  var tip=v.crd+(v.covers?' · checked: '+v.covers:'');
  st.textContent='';st.className='vstate '+(v.ok?'ok':'bad');st.title=tip;
  var mark=el('span','vmark',v.ok?'\u2713':'\u2717');mark.setAttribute('role','img');mark.setAttribute('aria-label',v.ok?'Valid. '+tip:'Not valid. '+tip);
  st.appendChild(mark);st.appendChild(el('span',null,v.ok?'Valid against the Fleet CRD':'Does not match the Fleet CRD'+(v.errors.length?' ('+v.errors.length+')':'')));
  box.textContent='';box.className='vbox'+(v.ok?' ok':' bad');
  var items=v.errors.concat(v.warnings).concat(v.info);
  if(items.length){var ul=el('ul');items.forEach(function(i){var li=el('li',i.level==='warning'?'w':i.level==='info'?'i':null);
    li.appendChild(el('code',null,i.path));li.appendChild(document.createTextNode(' '+i.message));
    if(i.doc)li.appendChild(el('small',null,'  — CRD: '+i.doc));ul.appendChild(li);});box.appendChild(ul);}else{box.className='vbox';}}
$('out-copy').addEventListener('click',function(){navigator.clipboard.writeText($('out-text').dataset.raw||'').then(function(){
  var b=$('out-copy'),o=b.textContent;b.textContent='Copied';setTimeout(function(){b.textContent=o;},1200);});});
$('out-dl').addEventListener('click',function(){var blob=new Blob([$('out-text').dataset.raw||''],{type:'text/yaml'}),
  a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download=fileName();a.click();
  setTimeout(function(){URL.revokeObjectURL(a.href);},1000);});
$('clear').addEventListener('click',function(){chosen={};render();resetOut();});

resetOut();
(data.prefill||data.start||[]).forEach(function(p){if(byPath[p])chosen[p]={value:byPath[p].value};});
(data.start||[]).forEach(function(p){if(byPath[p]&&!chosen[p])chosen[p]={value:byPath[p].value};});
render();
})(typeof window!=='undefined'?window:globalThis);
"""
