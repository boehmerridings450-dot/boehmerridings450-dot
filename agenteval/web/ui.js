Vue.createApp({
 data:()=>({reports:window.reports,tab:'模型实测',d:window.reports.模型实测,filter:'全部',search:'',page:0,focus:0,cfg:{models:[]},history:[],open:false,busy:false,error:'',q:{kind:'rules',n:546,a:'',b:'',va:'v2',vb:'v3',judge:''}}),
 computed:{
  live(){return this.tab=='模型实测'},
  l(){return this.d.left},r(){return this.d.right},
  delta(){return +((this.r.hit-this.l.hit)*100/this.l.count).toFixed(1)},
  filtered(){return this.l.rows.map((a,i)=>({a,b:this.r.rows[i]})).filter(({a,b})=>(this.filter=='全部'||this.filter==(a.ok?(b.ok?'均对':'退化'):(b.ok?'修复':'均错')))&&(a.id+a.group).toLowerCase().includes(this.search.toLowerCase()))},
  visible(){return this.filtered.slice(this.page*8,this.page*8+8)},sel(){return this.visible[this.focus]}
 },
 methods:{
  pct(s){return (s.hit/s.count*100).toFixed(1)+'%'},
  fmt(x){return JSON.stringify(x,null,2).replaceAll('\u200b','\\u200b').replaceAll('"   "','"<三个空格>"').replaceAll('　','\\u3000')},
  reason(x){return x.original?'标签越界「'+x.original+'」':x.error|| (x.ok?'命中':x.predicted+'（误判）')},
  pick(k,d=this.reports[k]){this.d=d;this.tab=k;this.page=this.focus=0;this.search='';this.filter=k=='新样本验证'?'全部':d.changes.修复?'修复':'全部'},
  save(){let a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(this.d,null,2)],{type:'application/json'}));a.download='AgentEval-'+this.l.hash+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)},
  async api(path,opts){let r=await fetch('/api/'+path,opts);if(!r.ok)throw Error('请求失败 '+r.status);return r.json()},
  async restore(id){if(id)try{this.pick('历史',await this.api('history/'+id))}catch(e){this.error=e.message}},
  async run(){this.busy=true;this.error='';try{let d=await this.api('run',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(this.q)});this.pick('运行',d);this.history=await this.api('history');this.open=false}catch(e){this.error=e.message}finally{this.busy=false}}
 },
 async mounted(){if(location.protocol!='file:'&&['localhost','127.0.0.1'].includes(location.hostname))try{this.cfg=await this.api('config');this.q.a=this.cfg.models[0]||'';this.q.b=this.cfg.models[1]||this.q.a;this.history=await this.api('history')}catch{}}
}).mount('#app')
