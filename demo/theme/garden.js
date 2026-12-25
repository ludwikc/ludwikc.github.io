(() => {
  if (!document.body.classList.contains('garden')) return;
  const $ = (selector) => document.querySelector(selector);
  const el = (name, text) => {
    const node = document.createElement(name);
    if (text !== undefined) node.textContent = text;
    return node;
  };
  // Three planes of a paper-cut landscape, drawn once at display resolution.
  const scene = $('.landscape');
  const planes = [...scene.querySelectorAll('canvas')];
  let seed = 127;
  const rand = () => (seed = seed * 16807 % 2147483647) / 2147483647;
  function paint() {
    seed = 127;
    const density = Math.min(1.6, Math.max(.85, scene.clientWidth * devicePixelRatio / 1600));
    const layers = planes.map(canvas => {
      canvas.width = 1600 * density;
      canvas.height = 730 * density;
      const ctx = canvas.getContext('2d');
      ctx.scale(density, density);
      return ctx;
    });
    let c = layers[0];
    const polygon = (points, color) => {
      c.fillStyle = color;
      c.beginPath();
      points.forEach(([x,y]) => c.lineTo(x,y));
      c.closePath();
      c.fill();
    };
    const gradient = (y1,y2,colors) => {
      const fill = c.createLinearGradient(0,y1,0,y2);
      colors.forEach((v,i) => fill.addColorStop(i/(colors.length-1),v));
      return fill;
    };
    const circle = (x,y,r,color) => {
      c.beginPath(); c.arc(x,y,r,0,Math.PI*2); c.fillStyle=color; c.fill();
    };
    c.fillStyle = gradient(0,565,['#17152f','#493879','#b06ab3','#ffad8b','#ffe2ab']);
    c.fillRect(0,0,1600,730);
    const glow = c.createRadialGradient(1170,372,5,1170,372,450);
    glow.addColorStop(0,'#ffecb6');glow.addColorStop(.39,'#ff8b646e');glow.addColorStop(1,'#ff968000');
    c.fillStyle = glow; c.fillRect(0,0,1600,730);
    for(let i=0;i<240;i++) circle(rand()*1600,rand()*300,rand()*1.25,'#feeeff95');
    circle(1170,364,118,'#ffd7af22');
    circle(1170,364,94,'#ffcf9e55');
    circle(1170,364,77,gradient(280,430,['#fff7d1','#ffbc78']));
    for(let i=0;i<34;i++){
      const x=rand()*1800-125, y=105+rand()*323, w=35+rand()*208;
      polygon([[x-w,y],[x-w*.25,y-3],[x,y-8],[x+w*.1,y-6],[x+w*.58,y-4],[x+w,y]],'#ffd4bd2a');
    }
    function peaks(profile, base, light, shade) {
      const line=[];
      for(let i=1;i<profile.length;i++) {
        const [x,y]=profile[i-1], [xx,yy]=profile[i];
        line.push([x,y]);
        for(let n=1;n<9;n++)line.push([x+(xx-x)*n/9,y+(yy-y)*n/9+rand()*14-7]);
      }
      line.push(profile.at(-1));
      polygon([...line,[1600,730],[0,730]],base);
      for(let i=1;i<profile.length-1;i++){
        const [x,y]=profile[i];
        if(profile[i-1][1]<y||profile[i+1][1]<y)continue;
        const sign=x<1170?1:-1;
        const slope=sign===1?line.slice(i*9,i*9+10):line.slice(i*9-9,i*9+1).reverse();
        polygon([...slope,[x+sign*64,y+133],[x+sign*49,y+94],[x+sign*18,y+92],[x+sign*28,y+62]],light);
        polygon([[x,y],[x+sign*18,y+56],[x-sign*16,y+104],[x-sign*5,y+47]],shade);
      }
    }
    peaks([[0,195],[230,268],[445,178],[530,263],[685,223],[793,346],[890,301],[1040,436],[1110,404],[1180,437],[1315,299],[1400,325],[1515,213],[1600,272]],gradient(180,515,['#694473','#e5858d']),'#ffd0a766','#50275630');
    peaks([[0,270],[230,203],[410,433],[540,278],[688,401],[782,348],[1020,493],[1120,451],[1190,463],[1326,400],[1480,334],[1540,378],[1600,326]],gradient(205,534,['#383369','#ac679a']),'#fe9a9470','#150f4638');
    // Distant terraces and lit windows.
    for(let i=0;i<166;i++){
      const x=rand()*1600, y=503-rand()*45-Math.abs(1160-x)*.075;
      const w=4+rand()*24;
      c.fillStyle=rand()<.5?'#794980':'#8d588d';
      c.fillRect(x,y,w,195);
      polygon([[x,y],[x+w*.45,y-6],[x+w,y]],'#c27998');
      for(let j=0;j<7;j++){
        c.fillStyle=rand()<.5?'#ffcd8d':'#fa9e99';
        c.fillRect(x+2+rand()*(w-4),y+5+rand()*80,2,3);
      }
    }
    c=layers[1];
    peaks([[0,204],[245,300],[300,268],[505,448],[600,406],[752,485],[921,462],[1155,590],[1354,486],[1477,489],[1600,354]],gradient(271,704,['#2d225c','#674382','#292247']),'#cf77ae66','#170e3744');
    function pine(x,y,h,tint){
      c.fillStyle=tint;c.fillRect(x-h*.018,y-h,h*.036,h);
      for(let j=0;j<6;j++){
        const w=h*(.063+j*.017), b=y-h*(.7-j*.119);
        polygon([[x-w,b],[x-w*.53,b-h*.1],[x-w*.64,b-h*.08],[x,b-h*.32],[x+w*.61,b-h*.08],[x+w*.5,b-h*.1],[x+w,b],[x,b-h*.024]],tint);
      }
    }
    for(let j=0;j<290;j++){
      const x=rand()*1600;
      pine(x,618-Math.abs(x-1140)*.24+rand()*38,24+rand()*68,'#352558');
    }
    function pillar(x,y,w){
      polygon([[x-w,y],[x,y+42],[x,y+320],[x-w*.91,y+308]],gradient(y,730,['#63518f','#241a42']));
      polygon([[x+w,y],[x,y+42],[x,y+320],[x+w*.88,y+308]],gradient(y,730,['#3d3269','#140f2a']));
      for(let i=0;i<18;i++){
        const dx=(rand()*1.91-.95)*w;
        c.fillStyle=rand()<.6?'#110e2a38':'#dc99ff21';c.fillRect(x+dx,y+44,rand()*12,300);
      }
      for(const lift of [14,7,0]){
        polygon([[x-w,y+lift],[x,y-41+lift],[x+w,y+lift],[x,y+41+lift]],lift===7?'#ffc9a9':lift?'#352450':'#9a77ba');
      }
      polygon([[x-w*.94,y],[x,y-38],[x+w*.94,y],[x,y+38]],'#382957');
      c.save(); c.translate(x,y); c.scale(1,.32);
      for(let i=0;i<3;i++){c.strokeStyle='#ffdec3bb';c.lineWidth=2;c.beginPath();c.arc(0,0,w*(.38+i*.12),0,Math.PI*2);c.stroke();}
      c.restore();
    }
    pillar(1170,496,174);
    c=layers[2];
    polygon([[0,430],[480,570],[760,590],[1030,720],[1175,683],[1372,645],[1530,550],[1600,525],[1600,730],[0,730]],'#151329');
    for(let j=0;j<250;j++){
      const x=rand()*1600, y=740-Math.abs(x-1100)*.315+rand()*70;
      pine(x,y,(23+rand()*104)*(1+Math.abs(x-1100)/880),'#151329');
    }
    for(let j=0;j<60;j++){
      const x=rand()*1600;pine(x,768,50+rand()*124,'#0e0e17');
    }
  }
  paint();
  let sizing;
  window.addEventListener('resize',()=>{clearTimeout(sizing);sizing=setTimeout(paint,130);});
  const bar=$('.bar');
  const topButton=$('.to-top');
  let scheduled=false;
  function syncScroll(){
    scheduled=false;
    const offset=Math.min(800, Math.max(0,scrollY));
    bar.classList.toggle('scrolled',offset>45);
    topButton.hidden=offset<540;
    const nav = [...bar.querySelectorAll('a[href^="#"]')];
    const active = nav.filter(link=>$(link.hash).getBoundingClientRect().top<=156).at(-1) || nav[0];
    for(const link of nav) link.classList.toggle('current',link===active);
  }
  syncScroll();
  addEventListener('scroll',()=>{if(!scheduled){scheduled=true;requestAnimationFrame(syncScroll);}}, {passive:true});
  function revealCost() {
    if (location.hash === '#cost') $('#cost').open = true;
  }
  revealCost();
  addEventListener('hashchange', revealCost);
  $('.license-line a').addEventListener('click', () => { $('#cost').open = true; });

  const panels = [
    ['AI agents','Agents','agents','M5 6l6 6-6 6M13 18h7'],
    ['WikiLinks','WikiLinks','evergreen','M10 13a5 5 0 0 0 7.5.5l3-3a5 5 0 0 0-7-7L12 5M14 11a5 5 0 0 0-7.5-.5l-3 3a5 5 0 0 0 7 7L12 19'],
    ['Callouts','Callouts','callouts','M5 4h14a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H9l-6 4V6a2 2 0 0 1 2-2zM12 8v3m0 3v.1'],
    ['Backlinks','Backlinks','backlinks','M4 10h10a6 6 0 0 1 0 12h-2M9 5l-5 5 5 5'],
    ['Attachments','Attachments','attachments','M20 11l-9 9a6 6 0 0 1-8-8l9-9a4 4 0 0 1 6 6l-9 9a2 2 0 0 1-3-3l8-8'],
    ['Privacy','Privacy','privacy','M5 10h14v11H5zM8 10V7a4 4 0 0 1 8 0v3M12 14v3'],
  ];
  const source = $('#code');
  const paper = $('.paper');
  const workbench = $('.workbench');
  const playback = $('#playback');
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const articles = new Map();
  let selected = 0;
  let request = 0;
  let finish = null;
  let observer;

  // Fetch public pages once. A slow response can fill the cache, never a newer tab.
  function articleFor(slug) {
    if (articles.has(slug)) return articles.get(slug);
    const url = new URL('./' + slug + '/', location.href);
    const pending = fetch(url, {credentials: 'include'}).then(async response => {
      if (!response.ok) throw new Error();
      const template = el('template');
      template.innerHTML = await response.text();
      const article = template.content.querySelector('article');
      if (!article) throw new Error();
      article.querySelectorAll('script,style,button,.headerlink,#__skip').forEach(node => node.remove());
      for (const node of article.querySelectorAll('[href],[src]')) {
        for (const key of ['href','src']) {
          if (node.hasAttribute(key)) node.setAttribute(key, new URL(node.getAttribute(key), url).href);
        }
      }
      article.querySelectorAll('[id]').forEach(node => node.removeAttribute('id'));
      return article;
    }).catch(() => {
      articles.delete(slug);
      return null;
    });
    articles.set(slug, pending);
    return pending;
  }

  // Tokenize once per selection. During playback only the active text node changes.
  function writer(raw) {
    const tokens = [];
    let offset = 0;
    for (const line of raw.split('\n')) {
      const row = el('div');
      if (/^(---|%%)/.test(line)) row.className = 'remark';
      const pattern = /(!?\[\[.*?\]\]|^#{1,6} .*|^(?:publish|slug):|^> \[!.*|`[^`]+`|\btrue\b)/g;
      for (const part of line.split(pattern)) {
        if (!part) continue;
        const tag = part === 'true' ? 'i' : /^(?:publish|slug):|^> \[!/.test(part)
          ? 'strong' : /^(?:!?\[\[|#|`)/.test(part) ? 'b' : 'span';
        tokens.push({row, node: el(tag), part, offset});
        offset += part.length;
      }
      tokens.push({row, node: el('span'), part: '', offset});
      offset++;
    }
    const cursor = el('span');
    cursor.className = 'caret';
    let index = 0;
    return count => {
      while (index < tokens.length && tokens[index].offset <= count) {
        const {row, node, part, offset} = tokens[index];
        if (!row.parentNode) source.append(row);
        if (!node.parentNode) row.append(node, cursor);
        node.textContent = part.slice(0, count - offset);
        if (count < offset + part.length) break;
        index++;
      }
      if (count >= raw.length) cursor.remove();
    };
  }

  // The six examples use blank-line-separated blocks. Match each to the actual
  // rendered element. Comments consume typing time but have no output element.
  function revealingBlocks(raw, article) {
    const header = raw.indexOf('\n---\n') + 5;
    const blocks = [...raw.slice(header).matchAll(/\S[\s\S]*?(?=\n{2,}|$)/g)]
      .filter(match => !match[0].startsWith('%%'));
    return [...article.children].map((node, i) => {
      const block = blocks[i];
      const start = block ? header + block.index : raw.length;
      const end = block ? start + block[0].length : raw.length;
      return {node, start: start + Math.min(12, Math.floor((end - start) / 3)), end};
    });
  }

  function reveal(node, duration) {
    // Animate the real DOM, preserving selectable text, images and working links.
    node.classList.add('forming');
    node.style.setProperty('--reveal', duration + 'ms');
    node.addEventListener('animationend', () => node.classList.remove('forming'), {once:true});
    paper.append(node);
    const bridge = $('.bridge');
    bridge.getAnimations().forEach(animation => animation.cancel());
    bridge.animate([
      {boxShadow:'0 0 0 0 #b583ff88, 0 0 18px #ffa34c88'},
      {boxShadow:'0 0 0 13px #dca2ff00, 0 0 25px #ffa34c00'}
    ], {duration:420, easing:'ease-out'});
  }

  function setPlaying(playing) {
    workbench.classList.toggle('playing', playing);
    workbench.setAttribute('aria-busy', String(playing));
    playback.title = playing ? 'Show complete note' : 'Replay animation';
    playback.setAttribute('aria-label', playback.title);
  }

  function play(raw, pending, id, animate) {
    const write = writer(raw);
    let blocks = [];
    let done = false;
    // Typing starts immediately even on a cold request. Catch up on a late page.
    pending.then(article => {
      if (id !== request) return;
      if (!article) {
        paper.textContent = 'Preview unavailable. Use Open page to read the full note.';
        return;
      }
      blocks = revealingBlocks(raw, article.cloneNode(true));
      if (done) paper.append(...blocks.map(block => block.node));
    });
    let frame = 0;
    let next = 0;
    let follow = true;
    const stopFollow = () => { follow = false; };
    function complete() {
      done = true;
      cancelAnimationFrame(frame);
      write(raw.length);
      for (const node of paper.querySelectorAll('.forming')) node.classList.remove('forming');
      while (next < blocks.length) paper.append(blocks[next++].node);
      setPlaying(false);
      source.removeEventListener('wheel', stopFollow);
      source.removeEventListener('touchstart', stopFollow);
      if (follow && !animate) source.scrollTop = 0;
      finish = null;
    }
    if (!animate) return complete();
    write(1);
    finish = complete;
    source.addEventListener('wheel', stopFollow, {passive:true});
    source.addEventListener('touchstart', stopFollow, {passive:true});
    // A single clock keeps the panes in sync even when frames are dropped.
    const ms = Math.min(12, 2850 / raw.length);
    const start = performance.now();
    function tick(now) {
      const count = Math.min(raw.length, Math.max(0, Math.floor((now - start) / ms)));
      write(count);
      if (follow && source.scrollHeight > source.clientHeight) source.scrollTop = source.scrollHeight;
      while (next < blocks.length && blocks[next].start <= count) {
        const block = blocks[next++];
        reveal(block.node, Math.max(180, Math.min(950, (block.end - block.start) * ms + 85)));
      }
      if (now - start > raw.length * ms + 240) complete();
      else frame = requestAnimationFrame(tick);
    }
    frame = requestAnimationFrame(tick);
  }

  function show(index, animate = !reduced.matches) {
    const id = ++request;
    observer?.disconnect();
    finish?.();
    selected = index;
    const [, filename, slug] = panels[index];
    [...$('.tabs').children].forEach((btn, i) => {
      btn.setAttribute('aria-selected', String(index === i));
      btn.tabIndex = index === i ? 0 : -1;
    });
    $('#filename').textContent = filename + '.md';
    $('#open').href = './' + slug + '/';
    const raw = window.opeExamples[filename].trimEnd();
    source.replaceChildren();
    paper.replaceChildren();
    paper.scrollTop = source.scrollTop = 0;
    setPlaying(animate);
    play(raw, articleFor(slug), id, animate);
  }
  playback.onclick = () => finish ? finish() : show(selected);
  reduced.addEventListener('change', () => { if (reduced.matches) finish?.(); });
  document.addEventListener('visibilitychange', () => { if (document.hidden) finish?.(); });
  panels.forEach(([label,,,path],index)=>{
    const tab=el('button');
    tab.setAttribute('role','tab');
    tab.innerHTML='<svg aria-hidden="true" viewBox="0 0 24 24"><path d="'+path+'"/></svg>';
    tab.append(document.createTextNode(label));
    tab.onclick=()=>show(index);
    tab.onkeydown=event=>{
      if(!['ArrowLeft','ArrowRight','Home','End'].includes(event.key))return;
      event.preventDefault();
      const last=panels.length-1;
      const next=event.key==='Home'?0:event.key==='End'?last:(index+(event.key==='ArrowRight'?1:-1)+panels.length)%panels.length;
      $('.tabs').children[next].focus();
      show(next);
    };
    $('.tabs').append(tab);
  });
  panels.forEach(([, , slug]) => articleFor(slug));
  $('.tabs').firstElementChild.setAttribute('aria-selected', 'true');
  workbench.id = 'comparison';
  [...$('.tabs').children].forEach((tab, i) => {
    tab.setAttribute('aria-controls', workbench.id);
    tab.tabIndex = i === 0 ? 0 : -1;
  });
  if (reduced.matches || !('IntersectionObserver' in window)) {
    show(0);
  } else {
    observer = new IntersectionObserver(entries => {
      if (!request && entries.some(entry => entry.isIntersecting && entry.intersectionRatio >= 0.26)) show(0);
    }, {threshold: 0.26});
    observer.observe(workbench);
  }
  $('.copy').onclick=async()=>{
    const btn=$('.copy');
    const markup=btn.innerHTML;
    btn.disabled=true;
    try {
      await navigator.clipboard.writeText('ope build');
      btn.textContent='Copied';
    } catch { btn.textContent='ope build'; window.getSelection().selectAllChildren(btn); }
    setTimeout(()=>{btn.innerHTML=markup;btn.disabled=false},1500);
  };
  const dialog=$('#search-dialog');
  const input=$('#query');
  let pages;
  function results(){
    const words=input.value.toLowerCase().trim().split(/\s+/);
    const hits=$('#hits');
    hits.replaceChildren();
    if(!pages)return;
    for(const entry of pages.filter(p=>words.every(w=>p.words.includes(w))).slice(0,12)){
      const a=el('a',entry.title);
      a.href='./'+entry.location;
      if(entry.level>1) a.append(el('small',entry.path.join(' / ')));
      hits.append(a);
    }
    if(!hits.children.length)hits.textContent='No matching public notes.';
  }
  async function search(){
    if(!dialog.open)dialog.showModal();
    input.value='';
    input.focus();
    if(!pages){
      try{
        const res=await fetch('./search.json');
        const data=await res.json();
        pages=data.items.map(p=>({...p,words:[p.title,...p.path,p.text.replace(/<[^>]*>/g,' ')].join(' ').toLowerCase()}));
      }catch{ $('#hits').textContent='Search unavailable. Try again later.';return; }
    }
    results();
  }
  input.oninput=results;
  input.onkeydown=e=>{if(e.key==='Enter')$('#hits a')?.click()};
  dialog.addEventListener('click',e=>{if(e.target===dialog||e.target.closest('a'))dialog.close()});
  $('.search').onclick=search;
  document.addEventListener('keydown',e=>{if(!document.querySelector('.solo-dialog[open]')&&(e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==='k'){e.preventDefault();search();}});
})();
