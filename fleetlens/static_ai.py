"""Client code for the Create with AI dialog."""

AI_JS = r"""
(function(){
'use strict';
var btn=document.getElementById('ai-btn');if(!btn)return;
var dlg=document.getElementById('ai-dialog'),$=function(id){return document.getElementById(id);};
var csrf=document.querySelector('meta[name=csrf]').content,state={consent:null};
function el(tag,cls,text){var e=document.createElement(tag);if(cls)e.className=cls;if(text!=null)e.textContent=text;return e;}
function show(step){['ai-step-grant','ai-step-review','ai-step-run','ai-step-out'].forEach(function(s){$(s).hidden=(s!==step);});}
function post(url,data){return fetch(url,{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded'},
  body:new URLSearchParams(Object.assign({csrf:csrf},data))}).then(function(r){return r.json().then(function(j){j._status=r.status;return j;});});}
function err(msg){var e=$('ai-error');e.textContent=msg||'';e.hidden=!msg;}

btn.addEventListener('click',function(){err('');show('ai-step-grant');dlg.showModal();$('ai-folder').focus();});
$('ai-cancel').addEventListener('click',function(){dlg.close();});
document.querySelectorAll('[data-preset]').forEach(function(b){b.addEventListener('click',function(){$('ai-folder').value=b.dataset.preset;});});

$('ai-review').addEventListener('click',function(){
  err('');$('ai-review').disabled=true;
  post('/ai/prepare',{ref:btn.dataset.ref,folder:$('ai-folder').value,
    mode:document.querySelector('input[name=ai-mode]:checked').value,model:$('ai-model').value})
  .then(function(j){$('ai-review').disabled=false;
    if(j.error){err(j.error);return;}
    state.consent=j.consent;state.prompt=j.prompt;
    $('ai-sum-folder').textContent=j.folder;
    $('ai-sum-mode').textContent=j.mode==='rw'?'READ and WRITE inside that folder only':'READ-ONLY inside that folder only';
    $('ai-sum-mode').className=j.mode==='rw'?'warnb':'';
    $('ai-sum-limits').textContent='up to '+j.timeout+' s, spend cap $'+j.budget+', model: '+j.model;
    $('ai-cmd').textContent=j.command+'\n# the prompt below is sent on stdin';
    $('ai-prompt').textContent=j.prompt;$('ai-chars').textContent=j.chars+' characters';
    show('ai-step-review');})
  .catch(function(){$('ai-review').disabled=false;err('Could not reach the server.');});});
$('ai-back').addEventListener('click',function(){show('ai-step-grant');});
$('ai-copy-prompt').addEventListener('click',function(){navigator.clipboard.writeText(state.prompt||'');
  var b=$('ai-copy-prompt'),o=b.textContent;b.textContent='Copied';setTimeout(function(){b.textContent=o;},1200);});

$('ai-run').addEventListener('click',function(){
  show('ai-step-run');var t0=Date.now(),timer=setInterval(function(){$('ai-elapsed').textContent=Math.round((Date.now()-t0)/1000)+' s';},500);
  post('/ai/run',{consent:state.consent}).then(function(j){clearInterval(timer);state.consent=null;
    if(j.error){show('ai-step-review');err(j.error);return;}
    $('ai-out-meta').textContent=(j.ok?'Done':'Failed')+' in '+j.seconds+' s';
    $('ai-out').textContent=j.output;$('ai-out').dataset.raw=j.output;show('ai-step-out');})
  .catch(function(){clearInterval(timer);show('ai-step-review');err('The run was interrupted.');});});
$('ai-out-copy').addEventListener('click',function(){navigator.clipboard.writeText($('ai-out').dataset.raw||'');
  var b=$('ai-out-copy'),o=b.textContent;b.textContent='Copied';setTimeout(function(){b.textContent=o;},1200);});
$('ai-out-dl').addEventListener('click',function(){var a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob([$('ai-out').dataset.raw||''],{type:'text/markdown'}));a.download='fleet-lens-analysis.md';a.click();
  setTimeout(function(){URL.revokeObjectURL(a.href);},1000);});
$('ai-close').addEventListener('click',function(){dlg.close();});
})();
"""
