/* Catálogos filtrados: montados na hora a partir da loja (stock.json),
   das edições do admin (/api/cards/) e das legendas dos leilões. */
async function liveLots(filter){
  const max=filter.max??Infinity,min=filter.min??0;
  const num=p=>+String(p||'').replace(/\D/g,'')||0;
  const get=u=>fetch(u,{cache:'no-store'}).then(r=>r.ok?r.json():null).catch(()=>null);
  const [stock,api]=await Promise.all([get('/stock.json'),get('/api/cards/')]);
  const edits=(api&&api.cards)||{};
  const srcs={};
  await Promise.all([...new Set((stock||[]).map(c=>(c.id.match(/^(leilao-\d+)-\d+$/)||[])[1]).filter(Boolean))]
    .map(async s=>{srcs[s]={};((await get('/admin/'+s+'/lots.json'))||[]).forEach(l=>srcs[s][l.n]=l)}));
  const out=[];
  for(const c of stock||[]){
    const e=edits[c.id]||{};
    if(e.sold)continue;
    const it={...c};
    for(const k of ['name','set','cond','price'])if(e[k])it[k]=e[k];
    const v=num(it.price);
    if(!(v>=min&&v<max))continue;
    const m=c.id.match(/^(leilao-\d+)-(\d+)$/),src=m&&srcs[m[1]]?srcs[m[1]][m[2]]:null;
    const tags=(it.tags||[]).length?' ('+it.tags.join(', ')+')':'';
    const title=`${it.name}${tags} · ${it.set}`;
    out.push({
      key:c.id,v,title,flag:it.flag,cond:it.cond,price:it.price,
      liga:src&&src.liga||'',
      f:(it.media||[]).map(p=>'/'+p),
      thumb:it.thumb?'/'+it.thumb:'',
      caption:`*${it.flag} ${title}*\n🏷️ Condição: ${it.cond}\n💰 Preço: ${it.price}`
    });
  }
  out.sort((a,b)=>b.v-a.v||a.title.localeCompare(b.title));
  out.forEach((l,i)=>l.n=i+1);
  return out;
}
