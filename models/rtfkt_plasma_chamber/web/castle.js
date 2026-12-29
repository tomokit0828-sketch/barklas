// PERPETUUS — 私室としての振る舞い。
// ここは見せる場所ではなく、自分の場所。
//   ・私記   いま立っている場所に書き付けを刺す。自分にしか読めない。
//   ・定位置 気に入った眺めを名前で覚える。
//   ・続き   最後にいた場所から入る。
// db の data/users/<自分の id>/ は、この置き場の決まりとして自分以外には出ない。
// どれが使えなくても建物は建つ。

export async function initCastle(ctx){
  const st={me:null,notes:[],views:[],last:null,put:null,drop:null,ready:false};
  const C=(typeof claude!=='undefined'&&claude&&typeof claude.use==='function')?claude:null;
  if(!C){ ctx.onDesk&&ctx.onDesk(st,'この置き場では覚えられない'); return st; }

  C.use('ui').then(ui=>{ if(ui) document.body.classList.add('own-chrome'); }).catch(()=>{});

  let uid=null;
  try{
    const user=await C.use('user');
    if(user){
      const me=await (user.me?user.me():Promise.resolve(null)).catch(()=>null);
      uid=await (user.id?user.id():Promise.resolve(null)).catch(()=>null);
      if(!uid&&me&&me.id) uid=me.id;
      st.me={id:uid,name:(me&&(me.name||me.initials))||null};
    }
  }catch(e){}

  if(!uid){ ctx.onDesk&&ctx.onDesk(st,'署名された持ち主として開いていない'); return st; }

  try{
    const db=await C.use('db');
    if(!db){ ctx.onDesk&&ctx.onDesk(st,'まだ開いていない'); return st; }
    const mine='data/users/'+uid;              // 3 区切り = 一つの棚
    const col=db.collection(mine);

    let settled=false;
    const t=setTimeout(()=>{ if(!settled) ctx.onDesk&&ctx.onDesk(st,'読み出しが遅い'); },10000);
    col.onSnapshot(snap=>{
      settled=true; clearTimeout(t);
      const notes=[],views=[]; let last=null;
      for(const d of snap.docs){
        const v=d.data()||{}; const o={id:d.id,...v};
        if(d.id==='last') last=o;
        else if(v.kind==='view') views.push(o);
        else if(v.kind==='note') notes.push(o);
      }
      notes.sort((a,b)=>(b.at||0)-(a.at||0)); views.sort((a,b)=>(a.at||0)-(b.at||0));
      st.notes=notes; st.views=views; st.last=last; st.ready=true;
      ctx.onDesk&&ctx.onDesk(st,null);
    },err=>{ settled=true; clearTimeout(t); ctx.onDesk&&ctx.onDesk(st,'読めない'); });

    st.put=(kind,body,p)=>db.doc(mine+'/'+kind+'_'+Date.now().toString(36)).set({
      kind,body:String(body||'').slice(0,160),
      m:p.m,s:p.s,x:p.x,y:p.y,z:p.z,yaw:p.yaw,pitch:p.pitch,at:Date.now()});
    st.drop=id=>db.doc(mine+'/'+id).delete();
    st.mark=p=>db.doc(mine+'/last').set({kind:'last',
      m:p.m,s:p.s,x:p.x,y:p.y,z:p.z,yaw:p.yaw,pitch:p.pitch,at:Date.now()});
  }catch(e){ ctx.onDesk&&ctx.onDesk(st,'開けなかった'); }

  return st;
}
