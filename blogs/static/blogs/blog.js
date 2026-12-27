// 导航和阅读进度
const one = selector => document.querySelector(selector);
const all = selector => [...document.querySelectorAll(selector)];
const home = one('#home'), archive = one('#archive'), search = one('#search');
const nav = one('nav'), menu = one('.menu'), about = one('#about');
function toggleMenu(show) {
  nav.classList.toggle('open',show);
  menu.setAttribute('aria-expanded',show);
  menu.setAttribute('aria-label',show?'收起导航':'展开导航');
}
menu.onclick = () => toggleMenu(!nav.classList.contains('open'));
document.addEventListener('click',e => {
  if (!menu.contains(e.target)) toggleMenu(false);
});
one('[data-about]').onclick = () => about.showModal();
one('.close').onclick = () => about.close();
about.onclick = e => { if (e.target === about) {
  const rect=about.getBoundingClientRect();
  if(e.clientX<rect.left||e.clientX>rect.right||e.clientY<rect.top||e.clientY>rect.bottom) about.close();
}};
function markPage(){
  const onHome = home && !home.hidden;
  const inArchive = onHome && archive.getBoundingClientRect().top < innerHeight*.5;
  one('.bar').classList.toggle('solid',scrollY>24);
  one('[data-link="top"]').classList.toggle('active',onHome && !inArchive);
  one('[data-link="archive"]').classList.toggle('active',!!inArchive);
  const distance = document.documentElement.scrollHeight - innerHeight;
  const ratio = one('.reading:not([hidden])') && distance>0 ? Math.min(1,scrollY/distance) : 0;
  one('.progress').style.transform='scaleX('+ratio+')';
}
addEventListener('scroll',markPage,{passive:true});
addEventListener('resize',markPage);
addEventListener('pageshow',markPage);
markPage();
document.addEventListener('keydown',e=>{
  if(e.key==='Escape') toggleMenu(false);
  if (about.open || e.ctrlKey || e.metaKey || e.altKey || e.target.matches('input,textarea')) return;
  if(e.key==='/'){e.preventDefault();one('.actions .icon-button').click()}
});
if(home){
  const stars=one('.sparkles');
  for(let i=0;i<22;i++){
    const star=document.createElement('i');
    star.style.cssText='left:'+((i*63.4+12)%99)+'%;top:'+((i*37.38+5)%45)+'%;animation-delay:-'+(i*.84)+'s;animation-duration:'+(5+i%7)+'s';
    stars.append(star);
  }
  // 近期文章只由读者控制，按方向键、点击或横向轻扫均可切换。
  const slides=all('.slide'), recent=one('.recent');
  let index=0, startX=0;
  function turn(step){
    if(slides.length<2) return;
    const keepFocus = document.activeElement===slides[index];
    index=(index+step+slides.length)%slides.length;
    slides.forEach((a,i)=>a.hidden=i!==index);
    one('#index').textContent=String(index+1).padStart(2,'0');
    one('.track i').style.width=(index+1)*100/slides.length+'%';
    if(keepFocus)slides[index].focus({preventScroll:true});
  }
  turn(0);
  all('[data-step]').forEach(b=>b.onclick=()=>turn(Number(b.dataset.step)));
  document.addEventListener('keydown',e=>{
    if(home.hidden||about.open||e.altKey||e.ctrlKey||e.metaKey||e.target.matches('input,textarea')||recent.getBoundingClientRect().bottom<100)return;
    if(e.key==='ArrowLeft')turn(-1);
    if(e.key==='ArrowRight')turn(1);
  });
  recent.addEventListener('touchstart',e=>startX=e.touches[0].clientX,{passive:true});
  recent.addEventListener('touchend',e=>{
    const dx=e.changedTouches[0].clientX-startX;
    if(Math.abs(dx)>45){if(e.cancelable)e.preventDefault();turn(dx<0?1:-1)}
  },{passive:false});
  // 归档搜索
  const rows=all('.row'), filters=all('[data-filter]');
  let category='all';
  function filterRows(){
    const q=search.value.toLowerCase().trim();
    rows.forEach(a=>{
      const matchesCategory = category==='all'||a.dataset.category===category;
      const matchesSearch = a.textContent.toLowerCase().includes(q);
      a.hidden=!(matchesCategory&&matchesSearch);
    });
    const visible=rows.filter(a=>!a.hidden).length;
    one('#archive-count').textContent=visible;
    one('#no-results').hidden=!rows.length||visible>0;
  }
  function chooseCategory(value){
    category=value;
    filters.forEach(button=>button.setAttribute('aria-pressed',String(button.dataset.filter===value)));
    filterRows();
  }
  filters.forEach(button=>button.onclick=()=>chooseCategory(button.dataset.filter));
  search.addEventListener('input',filterRows);
  one('#no-results button').onclick=()=>{search.value='';chooseCategory('all');search.focus()};
  function focusSearch(){
    archive.scrollIntoView();
    search.focus({preventScroll:true});
  }
  one('.actions .icon-button').addEventListener('click',e=>{
    if(home.hidden)return;
    e.preventDefault();focusSearch();
  });
  if(location.hash==='#search')focusSearch();
  filterRows();
}
