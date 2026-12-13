
(function(){
  var form=document.getElementById('search-form');
  if(!form) return;
  var input=document.getElementById('q');
  var clearBtn=document.getElementById('clear-btn');
  var box=document.getElementById('results');
  var onlyGu=form.getAttribute('data-gu')||'';
  var cache={}; var allLoaded=false; var lastResults=[]; var shown=0;
  var PAGE=50;
  function norm(s){return (s||'').toLowerCase().replace(/\s+/g,'');}
  function esc(s){return s.replace(/[&<>"']/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c];});}
  function fetchGu(slug){
    if(cache[slug]) return Promise.resolve(cache[slug]);
    return fetch('/data/'+slug+'.json').then(function(r){
      if(!r.ok) throw new Error(r.status);
      return r.json();
    }).then(function(d){cache[slug]=d;return d;});
  }
  function loadAll(onProgress){
    if(allLoaded) return Promise.resolve();
    var slugs=window.PAYDOEYO_GU.map(function(g){return g.slug;});
    if(onlyGu) slugs=[onlyGu];
    var done=0;
    return Promise.all(slugs.map(function(s){
      return fetchGu(s).then(function(){done++;onProgress(done,slugs.length);});
    })).then(function(){allLoaded=true;});
  }
  function search(q){
    var nq=norm(q); var out=[];
    window.PAYDOEYO_GU.forEach(function(g){
      if(onlyGu&&g.slug!==onlyGu) return;
      var d=cache[g.slug]; if(!d) return;
      for(var i=0;i<d.r.length;i++){
        var row=d.r[i]; var nn=norm(row[0]);
        var idx=nn.indexOf(nq);
        if(idx>=0){
          out.push({name:row[0],cat:d.c[row[1]],addr:row[2],gu:g.name,score:(idx===0?0:1)*1000+row[0].length});
        }
      }
    });
    out.sort(function(a,b){return a.score-b.score;});
    return out;
  }
  function card(r){
    var full='서울특별시 '+r.gu+' '+r.addr;
    var map='https://map.naver.com/p/search/'+encodeURIComponent(r.name+' '+full);
    return '<article class="store"><h3>'+esc(r.name)+'</h3>'
      +'<p class="meta">'+esc(r.cat)+' · '+esc(full)+'</p>'
      +'<div class="badges"><span class="badge gu">✓ '+esc(r.gu)+' 사랑상품권 가능</span>'
      +'<span class="badge wide">✓ 광역 서울사랑상품권 가능</span></div>'
      +'<a class="map-btn" href="'+map+'" target="_blank" rel="noopener">지도에서 보기</a></article>';
  }
  function render(q){
    shown=Math.min(PAGE,lastResults.length);
    if(!lastResults.length){
      box.innerHTML='<div class="empty"><strong>“'+esc(q)+'” 검색 결과가 없어요.</strong><br>'
        +'공공데이터 목록에서 확인되지 않은 가게예요. 가게 이름 일부만 입력해 다시 검색해 보세요.<br>'
        +'목록에 없다고 해서 꼭 못 쓰는 것은 아니니, 결제 전 서울페이플러스 앱에서 최종 확인하세요.</div>';
      return;
    }
    var html='<p class="result-count">검색 결과 '+lastResults.length.toLocaleString()+'곳</p>'
      +lastResults.slice(0,shown).map(card).join('');
    if(shown<lastResults.length) html+='<button class="more-btn" id="more-btn" type="button">더 보기 ('+shown.toLocaleString()+' / '+lastResults.length.toLocaleString()+')</button>';
    box.innerHTML=html;
    var more=document.getElementById('more-btn');
    if(more) more.addEventListener('click',function(){
      shown=Math.min(shown+PAGE,lastResults.length);
      var html2='<p class="result-count">검색 결과 '+lastResults.length.toLocaleString()+'곳</p>'
        +lastResults.slice(0,shown).map(card).join('');
      if(shown<lastResults.length) html2+='<button class="more-btn" id="more-btn" type="button">더 보기 ('+shown.toLocaleString()+' / '+lastResults.length.toLocaleString()+')</button>';
      box.innerHTML=html2;
      var m2=document.getElementById('more-btn');
      if(m2) m2.addEventListener('click',arguments.callee);
    });
  }
  function run(q){
    q=(q||'').trim();
    if(!q){box.innerHTML='';return;}
    if(!allLoaded){
      box.innerHTML='<div class="loading">가맹점 목록을 불러오는 중이에요. 처음 검색할 때만 잠시 걸려요.'
        +'<div class="progress"><i id="prog"></i></div><span id="prog-text"></span></div>';
    }
    loadAll(function(done,total){
      var bar=document.getElementById('prog'),txt=document.getElementById('prog-text');
      if(bar) bar.style.width=Math.round(done/total*100)+'%';
      if(txt) txt.textContent=done+' / '+total;
    }).then(function(){
      lastResults=search(q); render(q);
    }).catch(function(){
      box.innerHTML='<div class="empty">목록을 불러오지 못했어요. 인터넷 연결을 확인하고 다시 검색해 주세요.</div>';
    });
  }
  form.addEventListener('submit',function(e){e.preventDefault();run(input.value);});
  input.addEventListener('input',function(){clearBtn.classList.toggle('show',!!input.value);});
  clearBtn.addEventListener('click',function(){
    input.value='';clearBtn.classList.remove('show');box.innerHTML='';input.focus();
  });
  var params=new URLSearchParams(location.search);
  var initial=params.get('q');
  if(initial){input.value=initial;clearBtn.classList.add('show');run(initial);}
})();
