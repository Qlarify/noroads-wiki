(function(){
var base=document.body.getAttribute('data-base')||'';
// lightbox
document.addEventListener('click',function(e){var a=e.target.closest&&e.target.closest('a[data-lb]');if(!a)return;e.preventDefault();
var d=document.createElement('div');d.className='lb';d.innerHTML='<img src="'+a.href+'" alt="">';d.onclick=function(){d.remove()};document.body.appendChild(d);});
// search page
var q=document.getElementById('q'),res=document.getElementById('res'),msg=document.getElementById('msg');
if(q&&res){
  var idx=null;
  function esc(s){return s.replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
  function run(){
    if(!idx)return;var t=q.value.toLowerCase().split(/\s+/).filter(Boolean);res.innerHTML='';
    if(!t.length){msg.textContent='';return;}
    var out=[];idx.forEach(function(e){var h=(e.t+' '+e.x).toLowerCase(),sc=0;
      for(var i=0;i<t.length;i++){var k=h.indexOf(t[i]);if(k<0){sc=-1;break}sc+=1+(e.t.toLowerCase().indexOf(t[i])>=0?5:0);}
      if(sc>0)out.push([sc,e]);});
    out.sort(function(a,b){return b[0]-a[0]});
    msg.textContent=out.length+' result'+(out.length==1?'':'s');
    out.slice(0,40).forEach(function(r){var e=r[1],li=document.createElement('li');
      li.innerHTML='<a href="'+e.u+'"><strong>'+esc(e.t)+'</strong><span>'+esc(e.s)+' - '+esc(e.x.slice(0,140))+'</span></a>';res.appendChild(li);});
  }
  fetch('index.json').then(function(r){return r.json()}).then(function(j){idx=j;
    var p=new URLSearchParams(location.search).get('q');if(p){q.value=p}run();}).catch(function(){msg.textContent='Search needs the site to be served over http (it does not work from a file).'});
  q.addEventListener('input',run);
}
})();
