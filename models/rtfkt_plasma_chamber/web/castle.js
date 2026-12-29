// PERPETUUS — 城としての振る舞い。
// 来訪者の居合わせ (room)、来訪記録 (db)、名前 (user)、縁の描画 (ui)。
// どれも無くても建物は建つ。使えたぶんだけ灯る。

const nothing={peers:[],book:[],me:null,sign:null,hail:null,ready:false};

export async function initCastle(ctx){
  const st={peers:[],book:[],me:null,sign:null,hail:null,ready:false};
  const C=(typeof claude!=='undefined'&&claude&&typeof claude.use==='function')?claude:null;
  if(!C){ ctx.onBook&&ctx.onBook([],'この置き場では使えない'); return st; }

  // --- 縁を自分で描く (claims:"all" を宣言済み) ---
  C.use('ui').then(ui=>{ if(ui) document.body.classList.add('own-chrome'); }).catch(()=>{});

  // --- 誰が見ているか ---
  let uid=null;
  try{
    const user=await C.use('user');
    if(user){
      const me=await user.me?.() ?? null;
      uid=await user.id?.() ?? (me&&me.id) ?? null;
      st.me={id:uid, name:(me&&(me.name||me.initials))||null};
    }
  }catch(e){}

  // --- 居合わせた人 ---
  try{
    const room=await C.use('room');
    if(room){
      room.onPeers(ps=>{ st.peers=Array.isArray(ps)?ps:[]; ctx.onPeers&&ctx.onPeers(st.peers); });
      let last='';
      setInterval(()=>{
        const p=ctx.pose(); if(!p) return;
        const key=[p.m,p.s,p.x.toFixed(2),p.y.toFixed(2),p.z.toFixed(2),p.yaw.toFixed(2)].join(',');
        if(key===last) return; last=key;
        try{ room.presence({...p, n:(st.me&&st.me.name)||null}); }catch(e){}
      },130);
      st.hail=()=>{ try{ room.emit('hail',{t:Date.now(),n:(st.me&&st.me.name)||null}); }catch(e){} };
      room.on('hail',d=>ctx.onHail&&ctx.onHail(d));
      st.ready=true;
    }
  }catch(e){}

  // --- 来訪記録 ---
  try{
    const db=await C.use('db');
    if(!db){ ctx.onBook&&ctx.onBook([],'まだ開いていない'); }
    if(db){
      const col=db.collection('guests');
      let settled=false;
      const t=setTimeout(()=>{ if(!settled) ctx.onBook&&ctx.onBook(st.book,'遅い'); },10000);
      col.orderBy('at','desc').limit(120).onSnapshot(
        snap=>{ settled=true; clearTimeout(t);
          st.book=snap.docs.map(d=>{ const v=d.data()||{};
            return {id:d.id,name:String(v.name||''),line:String(v.line||''),at:Number(v.at)||0}; });
          ctx.onBook&&ctx.onBook(st.book,null); },
        err=>{ settled=true; clearTimeout(t); ctx.onBook&&ctx.onBook(st.book,'読めない'); });
      if(uid) st.sign=async(name,line)=>{
        await db.doc('guests/'+uid).set({name:String(name).slice(0,24),line:String(line).slice(0,120),at:Date.now()});
      };
    }
  }catch(e){}

  return st;
}
export {nothing};
