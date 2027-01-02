{
const $=i=>document.getElementById(i),esc=s=>String(s??'').replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';');
const LV={0:'현금',1:'1배',1.5:'1.5배',2:'2배',2.25:'2.25배',3:'3배'},FILL={0:'#33363b',1:'#5b4640',1.5:'#7d4436',2:'#a53d29',2.25:'#a53d29',3:'#c8371e'};
const MIX={0:'현금 100%',1:'QQQ 100%',1.5:'QQQ 50% + QLD 50%',2.25:'QLD 75% + TQQQ 25%',3:'TQQQ 100%'},IMIX={0:'현금 100%',1:'나스닥100 1배 상품 100%',1.5:'1배 50% + 2배 50%',2:'나스닥100 2배 상품 100%'};
const md=d=>+d.slice(5,7)+'월 '+ +d.slice(8,10)+'일',pc=(x,n=1)=>(x>0?'+':x<0?'−':'')+Math.abs(x).toFixed(n)+'%',nf=(x,n=0)=>x.toLocaleString('ko-KR',{minimumFractionDigits:n,maximumFractionDigits:n});
const kst=iso=>new Intl.DateTimeFormat('ko-KR',{timeZone:'Asia/Seoul',month:'long',day:'numeric',weekday:'short',hour:'numeric',minute:'2-digit'}).format(new Date(iso)).replace(' 오',', 오').replace(':00','시');
const ymd=d=>Date.UTC(+d.slice(0,4),d.slice(5,7)-1,+(d.slice(8,10)||15));
let D,asset='NDX',fit='all',ldR='all',vsR='all',isa=false;const charts=[];
// 선 그래프: 로그/일반 눈금, 띠, 십자선과 값 표시
function chart(id,o){const el=$(id);el.onpointermove=el.onpointerleave=el.onpointerdown=null;const W=el.clientWidth;if(!W)return;
 const H=o.h||(W<520?270:340),L=48,R=o.right??14,T=10,B=26,x=o.x.map(ymd),x0=x[0],x1=x.at(-1),all=[];
 for(const s of o.s)for(const v of s.v)if(v!=null)all.push(v);for(const b of o.bands||[])for(const k of['lo','hi'])for(const v of b[k])all.push(v);
 const f=o.log?Math.log:v=>v,g=o.log?Math.exp:v=>v;let lo=Math.min(...all),hi=Math.max(...all);if(o.zero){lo=Math.min(lo,0);hi=Math.max(hi,0)}let a=f(lo),b=f(hi);const pad=(b-a)*.05;a-=pad;b+=pad;
 const X=t=>L+(t-x0)/(x1-x0)*(W-L-R),Y=v=>T+(b-f(v))/(b-a)*(H-T-B),tick=[];
 if(o.log){const sp=(b-a)/Math.LN10,ms=sp>2.2?[1]:sp>1?[1,3]:sp>.45?[1,2,5]:[1,1.5,2,3,4,5,6,7,8];for(let e=-3;e<8;e++)for(const m of ms){const v=m*10**e;if(f(v)>=a&&f(v)<=b)tick.push(v)}}
 else{const r=(b-a)/5,p=10**Math.floor(Math.log10(r)),st=[1,2,5,10].find(k=>k*p>=r)*p;for(let v=Math.ceil(a/st)*st;v<=b;v+=st)tick.push(Math.abs(v)<1e-9?0:v)}
 let h='';for(const v of tick)h+=`<line x1="${L}" x2="${W-R}" y1="${Y(v)}" y2="${Y(v)}" stroke="var(${v===0?'--sub':'--line'})"/><text x="${L-7}" y="${Y(v)+4}" text-anchor="end">${o.ax(v)}</text>`;
 const Y0=new Date(x0).getUTCFullYear(),Y1=new Date(x1).getUTCFullYear(),yr=Y1-Y0,stp=Math.max(1,Math.ceil(yr/(W<520?5:9)));
 if(yr>=2){for(let y=Y0+1;y<=Y1;y++)if((Y1-y)%stp===0){const q=X(Date.UTC(y,0,1));if(q<W-R-8)h+=`<text x="${q}" y="${H-7}" text-anchor="middle">${y}</text>`}}
 else for(let i=0;i<5;i++){const t=new Date(x0+(x1-x0)*i/4);h+=`<text x="${X(+t)}" y="${H-7}" text-anchor="${i?i==4?'end':'middle':'start'}">${String(t.getUTCFullYear()).slice(2)}.${t.getUTCMonth()+1}</text>`}
 const line=v=>{let p='',on=0;const k=Math.max(1,Math.floor(v.length/(W*1.5)));v.forEach((q,i)=>{if(q==null){on=0;return}if(i%k&&i!==v.length-1)return;p+=(on?'L':'M')+X(x[i]).toFixed(1)+' '+Y(q).toFixed(1);on=1});return p};
 for(const s of o.shade||[])h+=`<rect x="${X(ymd(s.a))}" width="${Math.max(1,X(ymd(s.b))-X(ymd(s.a)))}" y="${T}" height="${H-T-B}" fill="${s.c}" opacity="${s.o}"/>`;
 for(const q of o.bands||[])h+=`<path d="${area(q)}" fill="${q.c}" opacity="${q.o}"/>`;
 function area(q){let p='';q.hi.forEach((v,i)=>p+=(i?'L':'M')+X(x[i]).toFixed(1)+' '+Y(v).toFixed(1));for(let i=x.length-1;i>=0;i--)p+='L'+X(x[i]).toFixed(1)+' '+Y(q.lo[i]).toFixed(1);return p+'Z'}
 for(const s of o.s)h+=`<path d="${line(s.v)}" fill="none" stroke="${s.c}" stroke-width="${s.w||2}" stroke-linejoin="round" ${s.d?`stroke-dasharray="${s.d}"`:''}/>`;
 for(const s of o.s)if(s.dot){let i=s.v.length-1;while(s.v[i]==null)i--;h+=`<circle cx="${X(x[i])}" cy="${Y(s.v[i])}" r="5" fill="${s.c}" stroke="var(--card)" stroke-width="2"/>`}
 el.innerHTML=`<svg height="${H}" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(o.alt)}">${h}<line class="x" y1="${T}" y2="${H-B}" stroke="var(--ink)" opacity="0"/></svg><div class="tip"></div>`+(o.lg===false?'':`<div class="lg">${o.s.filter(s=>!s.hide).map(s=>`<span><b class="k" style="background:${s.c}"></b>${esc(s.n)}</span>`).join('')}${o.more||''}</div>`);
 const tip=el.querySelector('.tip'),cr=el.querySelector('.x');
 const mv=e=>{const r=el.getBoundingClientRect(),t=x0+(e.clientX-r.left-L)/(W-L-R)*(x1-x0);let i=0,j=x.length-1;while(i<j){const m=i+j>>1;x[m]<t?i=m+1:j=m}if(i&&t-x[i-1]<x[i]-t)i--;cr.setAttribute('x1',X(x[i]));cr.setAttribute('x2',X(x[i]));cr.setAttribute('opacity',.5);
  tip.innerHTML=`<b>${esc(o.x[i].replaceAll('-','.'))}</b>`+o.s.filter(s=>!s.hide&&s.v[i]!=null).map(s=>`<br><b class="k" style="background:${s.c}"></b>${esc(s.n)} ${o.fm(s.v[i],s)}`).join('')+(o.extra?o.extra(i):'');tip.style.display='block';const w=tip.offsetWidth,q=X(x[i]);tip.style.left=Math.max(0,Math.min(W-w,q+(q>W/2?-w-12:12)))+'px';tip.style.top='8px'};
 el.onpointermove=el.onpointerdown=mv;el.onpointerleave=()=>{tip.style.display='none';cr.setAttribute('opacity',0)}}
const chips=(id,list,cur,fn)=>{$(id).innerHTML=list.map(([k,n])=>`<button data-k="${k}" aria-pressed="${k===cur}">${n}</button>`).join('');$(id).onclick=e=>{const b=e.target.closest('button');if(b)fn(b.dataset.k)}};
const li=(n,v,t,on)=>`<li><b>${n}</b><em class="${on===false?'off':''}">${v}</em><small>${t}</small></li>`;

let om='day',ov='move',ox=-3;const ACC=[['직투','var(--hot)',1],['ISA','var(--vio)',2],['연금저축','var(--blue)',3]];
// QQQ 움직임에 따른 세 계좌의 예상 수익률. 곡선, 배율 띠, 막대 조절기가 같은 가로축을 쓴다.
function outlook(){const A=D.outlook[om+'_'+ov],lim=A.at(-1)[0];ox=Math.max(-lim,Math.min(lim,ox));const r=A.reduce((a,b)=>Math.abs(b[0]-ox)<Math.abs(a[0]-ox)?b:a),el=$('ol'),W=el.clientWidth;if(!W)return;
 $('olp').innerHTML=[['day','다음 거래일 하루'],['month','한 달 동안']].map(([k,n])=>`<button data-m="${k}" aria-pressed="${k===om}">${n}</button>`).join('')+'<span style="flex-basis:100%;height:0"></span>'+[['move','VIX도 함께 변화'],['hold','VIX는 그대로']].map(([k,n])=>`<button data-v="${k}" aria-pressed="${k===ov}">${n}</button>`).join('');
 $('olp').onclick=e=>{const b=e.target.closest('button');if(!b)return;if(b.dataset.m)om=b.dataset.m;else ov=b.dataset.v;outlook()};
 $('olq').textContent=`QQQ ${r[0]?pc(r[0]):'0%'}`;$('olt').textContent=`약 ${nf(D.prices.QQQ.close*(1+r[0]/100))}달러, VIX는 ${r[6]}로 가정${r[7].length>1?`. 직투 배율 ${r[7].map(v=>LV[v]).join(' → ')}`:''}`;
 const won=v=>{const m=Math.round(Math.abs(v)*10);return m?`1,000만 원당 ${v>0?'+':'−'}${nf(m)}만 원`:'1,000만 원당 변화 없음'};
 $('acc').innerHTML=ACC.map(([n,c,i])=>`<div style="--c:${c}"><span>${n}</span><b>${r[i]?pc(r[i]):'0%'}</b><span>${won(r[i])}</span><span>그 뒤 <em>${i===3?'1배':LV[r[3+i]]}</em></span></div>`).join('');
 const H=W<520?230:280,L=46,R=12,T=14,B=72,all=A.flatMap(q=>[q[1],q[2],q[3]]),m=Math.max(...all.map(Math.abs))*1.04,X=v=>L+(v+lim)/(2*lim)*(W-L-R),Y=v=>T+(m-v)/(2*m)*(H-T-B),st=m>45?25:m>25?15:10;let h='';
 for(let v=-Math.floor(m/st)*st;v<=m;v+=st)h+=`<line x1="${L}" x2="${W-R}" y1="${Y(v)}" y2="${Y(v)}" stroke="var(${v?'--line':'--sub'})"/><text x="${L-7}" y="${Y(v)+4}" text-anchor="end">${v?pc(v,0):'0%'}</text>`;
 for(let v=-lim;v<=lim;v+=5)if(W>=520||(lim===15?Math.abs(v)!==10:v%10===0))h+=`<text x="${X(v)}" y="${H-4}" text-anchor="${v===-lim?'start':v===lim?'end':'middle'}">${v?pc(v,0):'지금'}</text>`;
 h+=`<line x1="${X(0)}" x2="${X(0)}" y1="${T}" y2="${H-B}" stroke="var(--sub)" stroke-dasharray="2 4"/>`;
 [...ACC].reverse().forEach(([n,c,i])=>h+=`<path d="${A.map((q,j)=>(j?'L':'M')+X(q[0]).toFixed(1)+' '+Y(q[i]).toFixed(1)).join('')}" fill="none" stroke="${c}" stroke-width="${i===1?3:2}"/>`);
 [[4,'직투',H-B+12],[5,'ISA',H-B+32]].forEach(([i,n,y])=>{h+=`<text x="${L-7}" y="${y+13}" text-anchor="end">${n}</text>`;let a=0;A.forEach((q,j)=>{if(j===A.length-1||A[j+1][i]!==q[i]){const x0=a?X((A[a][0]+A[a-1][0])/2):X(-lim),x1=j===A.length-1?X(lim):X((q[0]+A[j+1][0])/2);h+=`<rect x="${x0}" width="${Math.max(1,x1-x0-1)}" y="${y}" height="18" fill="${FILL[q[i]]}"/>`+(x1-x0>46?`<text x="${(x0+x1)/2}" y="${y+13}" text-anchor="middle" style="fill:#fff;font-weight:650">${LV[q[i]]}</text>`:'');a=j+1}})});
 h+=`<line x1="${X(r[0])}" x2="${X(r[0])}" y1="${T}" y2="${H-B+52}" stroke="var(--ink)" stroke-width="2"/>`+ACC.map(([n,c,i])=>`<circle cx="${X(r[0])}" cy="${Y(r[i])}" r="6" fill="${c}" stroke="var(--card)" stroke-width="2"/>`).join('');
 el.innerHTML=`<svg height="${H}" viewBox="0 0 ${W} ${H}" role="img" aria-label="QQQ 움직임별 계좌 예상 수익률과 배율">${h}</svg>`;
 const sl=$('sl');sl.min=-lim;sl.max=lim;sl.step=.5;sl.value=r[0];sl.setAttribute('aria-valuetext',`QQQ ${pc(r[0])}, 직투 ${pc(r[1])}`);sl.oninput=()=>{ox=+sl.value;outlook()};
 const mv=e=>{if(e.type==='pointermove'&&e.pointerType==='mouse'&&!e.buttons)return;ox=-lim+(e.clientX-el.getBoundingClientRect().left-L)/(W-L-R)*2*lim;outlook()};el.onpointerdown=el.onpointermove=mv;
 $('oln').innerHTML=(om==='day'?'다음 종가 하루의 예상입니다.':'21거래일 동안 매일 같은 비율로 움직이고, 배율이 바뀌면 룰대로 갈아탄다고 가정했습니다. 실제로는 오르내림이 섞여 레버리지 수익이 이보다 낮아질 수 있습니다.')+(ov==='move'?` VIX는 최근 10년 평균처럼 QQQ가 1% 내릴 때 약 ${Math.abs(D.outlook.beta).toFixed(0)}% 오른다고 봤습니다.`:'')+' 지금 룰대로 보유 중인 비중 기준이며, 세금과 환율, 거래비용은 뺐습니다.'}
function today(){const s=D.signal,b=D.bar,q=D.state,c=D.closes[0],ch=s.direct!==s.prev||s.isa!==s.prev_isa;
 $('hd').style.setProperty('--f',FILL[s.direct]);document.querySelector('meta[name=theme-color]').content=FILL[s.direct];
 const done=Date.now()>new Date(c.at);
 $('act').textContent=ch?`${done?'':'바꿀 것 있음: '}${md(s.exec)} 미국 종가에 ${s.direct!==s.prev?'직투 '+LV[s.prev]+' → '+LV[s.direct]:''}${s.isa!==s.prev_isa?' ISA '+LV[s.prev_isa]+' → '+LV[s.isa]:''}`:'오늘 바꿀 것 없음';
 $('lv').innerHTML=s.direct?`${s.direct}<small>배</small>`:'현금';$('mix').textContent='직투 · '+MIX[s.direct];
 $('side').innerHTML=`<div><dt>ISA</dt><dd>${LV[s.isa]}<span>${IMIX[s.isa]}</span></dd></div><div><dt>연금저축</dt><dd>1배 유지<span>계속 보유하고 적립</span></dd></div><div class="wide"><dt>다음 미국 종가 (한국시간)</dt><dd>${kst(c.at)}<span>${md(s.date)} 종가로 판정, ${md(s.since)}${Date.parse(s.since)>Date.now()?' 종가부터 적용':'부터 이 배율'}</span></dd></div>`;
 $('rail').innerHTML='<i></i>'+[0,1,1.5,2.25,3].map(v=>`<span class="${v===s.direct?'on':''}" style="left:${v/3*100}%">${LV[v]}</span>`).join('');
 const n=D.next,sg=n.segments,cur=sg.find(x=>x.lo<=0&&x.hi>=0),k=sg.indexOf(cur);
 $('nxs').textContent=`${md(n.date)} 종가 기준이고, 나머지는 오늘 그대로라고 봅니다.`;
 const row=(t,v,sub='')=>`<li><b>${t}</b><em>${v}</em>${sub?`<small>${sub}</small>`:''}</li>`,lim=(x,i)=>i>k?(x.hi>=15?`나스닥100 ${pc(x.lo)} 이상`:`나스닥100 ${pc(x.lo)}에서 ${pc(x.hi)}`):(x.lo<=-15?`나스닥100 ${pc(x.hi)} 이하`:`나스닥100 ${pc(x.hi)}에서 ${pc(x.lo)}`);
 const calm=b.vix10<18,vc=n.vix_calm;
 $('cond').innerHTML=sg.map((x,i)=>i===k?'':row(lim(x,i),LV[x.level],i>k?nf(b.ndx*(1+x.lo/100))+' 이상':nf(b.ndx*(1+x.hi/100))+' 이하')).reverse().join('')+n.flips.filter(f=>f.level===s.direct).map(f=>row(`나스닥100 ${pc(f.at)} ${f.at<0?'이하':'이상'}`,`${LV[f.level]} 유지`,`${f.line}일선 판정이 ${f.up?'상승':'하락'}으로 바뀝니다.${!f.up&&n.flips.length&&q.brake&&f.level===2.25?' 두 선이 모두 하락이면 룰은 3배가 되지만, 낙폭 제한이 켜져 있어 새 3배 진입은 막습니다.':''}`)).join('')+(vc>9?row(calm?`VIX 종가 ${vc.toFixed(1)} 이상`:`VIX 종가 ${vc.toFixed(1)} 미만`,'다시 계산',`10일 평균이 18을 ${calm?'넘어':'밑돌아'} 아래쪽 평균선의 표가 바뀝니다.`):'')+row('경보가 하나라도 켜지면','다시 계산','거품, 금리 역전, 단기금리, 폭락 경보입니다.')+(n.month_end?row('월말 거시 경보','새로 판정','이날은 월말이라 경보도 다시 정해집니다.'):'');
 const t=D.votes,vt=(d,ma,v)=>{const up=q['up'+d],g=(b.ndx/ma-1)*100;return`<div><h3>${d}일선: ${up?'상승':'하락'}</h3><p>${nf(ma)}보다 ${pc(g)}. ${up?nf(ma*.97)+' 아래로 내려가면 하락':nf(ma*1.01)+'를 넘으면 상승'}으로 바뀝니다.<br>${up?(b.vix10>=28?'VIX 10일 평균이 28 이상이라 1.5배':q.brake?`1년 고점보다 ${pc(D.drawdown)}라 낙폭 제한이 켜져 1.5배`:'불안 신호가 없어 3배'):(t.alarm?'경보가 켜져 있어 ':'경보가 없고 ')+`VIX 10일 평균이 ${b.vix10.toFixed(1)}로 ${calm?'18 아래라':'18 이상이라'} ${LV[v]}`}</p><output style="background:${FILL[v]}">${LV[v]}</output></div>`};
 $('whh').textContent=`왜 ${LV[s.direct]}인가`;$('vote').innerHTML=vt('200',b.ma200,t.v200)+vt('250',b.ma250,t.v250);
 const cap=s.direct<Math.max(t.base,q.stop!=null?1.5:0)?'과열 또는 월말 경보로 1배까지 제한':q.stop!=null?'공포 진정으로 1.5배 조기 재진입':t.guard?'두 선이 모두 하락이라 새 3배 진입은 막음':t.mean!==t.base?`평균 ${t.mean}배를 아래 단계로 맞춤`:`평균 ${t.mean}배, 추가 제한 없음`;
 $('sum').style.background=FILL[s.direct];$('sum').innerHTML=`<span>${cap}</span><b>직투 ${LV[s.direct]}</b>`;
 const al=(n,v,t)=>li(n,v?'켜짐':'꺼짐',t+(v>1?` 남은 거래일 ${v}일.`:''),!!v);
 $('guard').innerHTML=li('낙폭 제한',q.brake?'켜짐':'꺼짐',`1년 최고 종가보다 ${pc(D.drawdown)}. 15% 떨어지면 켜지고 8% 안으로 회복하면 꺼집니다.`,q.brake)+al('거품 경보',q.bubble,`지수가 1,000일 평균의 2배(${nf(b.ma1000*2)})에 닿으면 켜집니다.`)+al('금리 역전 경보',q.inversion,`10년물과 2년물 금리 차가 지금 ${b.curve.toFixed(2)}%p. 음수가 되면 켜집니다.`)+al('단기금리 경보',q.short,`3개월물이 1년간 ${b.rise.toFixed(2)}%p 변했습니다. 1%p 이상 오르면 켜집니다.`)+al('폭락 경보',+q.crash,'1년 최고점보다 25% 떨어지면 켜집니다.')+al('주봉 과열',+q.hot,'QQQ가 200일선보다 15% 높으면 1배로 제한합니다.')+al('월말 거시 경보',+q.macro,'유동성 감소와 금리 상승이 겹치면 1배로 제한합니다.');
 const r=D.recent,g=r.close.at(-1)/r.ma200.at(-1)-1,g2=r.close.at(-1)/r.ma250.at(-1)-1;$('ndh').textContent=`나스닥100은 200일선 ${g<0?'아래':'위'} ${Math.abs(g*100).toFixed(1)}%, 250일선 ${g2<0?'아래':'위'} ${Math.abs(g2*100).toFixed(1)}%`;
 chart('c-ndx',{x:r.dates,log:true,alt:'최근 2년 나스닥100과 200일선, 250일선',ax:v=>nf(v),fm:v=>nf(v),s:[{n:'나스닥100',v:r.close,c:'var(--ink)',dot:1},{n:'200일선',v:r.ma200,c:'var(--hot)'},{n:'250일선',v:r.ma250,c:'var(--blue)'}],extra:i=>`<br>그날 판정 ${LV[r.level[i]]}`});
 const f=D.fear;$('fs').textContent=f.score;$('fb').style.width=f.score+'%';$('ft').textContent=`100에 가까울수록 공포가 큽니다. 2011년 이후 이보다 높거나 같았던 날은 ${f.higher}%입니다.`}

const zn=z=>z>=2?'장기 추세보다 매우 높은 곳':z>=1?'장기 추세보다 높은 편':z>-1?'장기 추세선 근처':z>-2?'장기 추세보다 낮은 편':'장기 추세보다 매우 낮은 곳';
function channel(){const c=D.channels[asset],F=c.fits;if(!F[fit])fit='all';const keys=[...(F.max?[['max',F.max.start.slice(0,4)+'년부터']]:[]),['all',F.all.start.slice(0,4)+'년부터'],['10y','10년'],['5y','5년']],f=F[fit],sg=z=>(z>0?'+':z<0?'−':'')+Math.abs(z).toFixed(1)+'σ';
 $('chh').textContent=`${c.label}: ${zn(f.z)}`;$('chs').textContent=`추세선보다 ${pc(f.gap)}, 채널 위치 ${sg(f.z)}. 추세선은 해마다 ${f.growth}%씩 오르는 기울기입니다.`;$('chn').textContent=`시작 연도를 바꾸면 추세선도 바뀝니다. ${c.label} 위치: ${keys.map(([k,n])=>`${n} ${sg(F[k].z)}`).join(', ')}. 자산끼리 비교할 때는 같은 기간을 고르세요.`;
 $('chp').innerHTML=Object.entries(D.channels).map(([k,v])=>`<button data-a="${k}" aria-pressed="${k===asset}">${v.label}</button>`).join('')+'<span style="flex-basis:100%;height:0"></span>'+keys.map(([k,n])=>`<button data-f="${k}" aria-pressed="${k===fit}">${n}</button>`).join('');
 $('chp').onclick=e=>{const b=e.target.closest('button');if(!b)return;if(b.dataset.a)asset=b.dataset.a;else fit=b.dataset.f;channel()};
 const i0=c.dates.length-f.n-1,ds=c.dates.slice(i0),pr=c.close.slice(i0),t0=ymd(ds[0]),last=ymd(ds.at(-1)),fx=[];for(let k=4;k<=52;k+=4)fx.push(new Date(last+k*7*864e5).toISOString().slice(0,10));
 const dd=[...ds,...fx],wk=d=>Math.round((ymd(d)-t0)/6048e5),ln=k=>dd.map(d=>Math.exp(f.a+f.k*wk(d)+k*f.s)),p=[...pr,...fx.map(()=>null)],d=v=>c.unit+(v<100?nf(v,1):nf(v));
 chart('c-ch',{x:dd,log:true,h:innerWidth<560?340:460,alt:`${c.label} 주봉 로그채널`,ax:v=>c.unit+nf(v,v<1?1:0),fm:d,bands:[{lo:ln(-2),hi:ln(2),c:'var(--blue)',o:.1},{lo:ln(-1),hi:ln(1),c:'var(--blue)',o:.13}],s:[{n:'+2σ',v:ln(2),c:'var(--blue)',w:1,d:'4 4'},{n:'추세선',v:ln(0),c:'var(--blue)',w:2},{n:'−2σ',v:ln(-2),c:'var(--blue)',w:1,d:'4 4'},{n:c.label,v:p,c:'var(--hot)',w:2,dot:1}],more:'<span>진한 띠 ±1σ, 옅은 띠 ±2σ, 마지막 1년은 추세선을 그대로 늘린 것</span>'});
 $('sigs').innerHTML=Object.entries(D.channels).map(([k,v])=>{const z=(v.fits[fit]||v.fits.all).z;return`<button class="sig" data-k="${k}" aria-pressed="${k===asset}"><b>${v.label}</b><i style="--p:${Math.max(3,Math.min(97,50+z*20))}%"></i><span>${sg(z)}</span></button>`}).join('');$('sigs').onclick=e=>{const b=e.target.closest('button');if(b){asset=b.dataset.k;channel();$('chh').scrollIntoView({block:'start'})}}}

function liquidity(){const q=D.liq,l=q.lead,z=l.at(-1),S=q.stats;const[y,m]=z[0].split('-');
 $('ldh').textContent=`유동성으로 본 ${y}년 ${+m}월까지의 QQQ: ${pc(z[1],0)}`;$('lds').textContent=`${q.month.replace('-','년 ')}월 말까지의 자료로 계산했고, 80% 범위는 ${pc(z[1]-z[2],0)}에서 ${pc(z[1]+z[2],0)}입니다. 매달 말에 새 점이 하나씩 늘어납니다.`;
 chips('ldp',[['all','전체'],['120','10년'],['60','5년']],ldR,k=>{ldR=k;liquidity()});const u=ldR==='all'?l:l.slice(-ldR);
 chart('c-ld',{x:u.map(r=>r[0]),zero:1,alt:'6개월 전에 계산한 예상 수익률과 실제 수익률',ax:v=>pc(v,0),fm:v=>pc(v),bands:[{lo:u.map(r=>r[1]-r[2]),hi:u.map(r=>r[1]+r[2]),c:'var(--hot)',o:.15}],s:[{n:'실제 6개월 수익률',v:u.map(r=>r[3]),c:'var(--blue)'},{n:'6개월 전에 계산한 예상',v:u.map(r=>r[1]),c:'var(--hot)',d:'8 4',dot:1}],more:'<span>띠는 80% 범위, 가로축은 6개월이 끝나는 달</span>'});
 $('ldt').textContent=`지금까지 ${S.n}번 중 하락을 예상한 것은 ${S.down}번이고 그중 ${S.hit}번 실제로 내렸습니다. 대신 실제 하락 ${S.falls}번 중 ${S.falls-S.hit}번은 놓쳤습니다. 평균 오차는 ${S.mae.toFixed(1)}%p로 과거 평균만 쓴 예측의 ${S.mae0.toFixed(1)}%p보다 작습니다. 지표는 과거를 본 뒤 골랐으므로 배율에는 쓰지 않습니다.`;
 const g=q.gauge;$('pth').textContent=`유동성 점수 ${Math.round(g)}점, ${g<40?'빡빡한 편':g>60?'넉넉한 편':'보통'}`;const mx=Math.max(1,...q.parts.map(p=>Math.abs(p.push)));
 $('parts').innerHTML=q.parts.map(p=>{const w=Math.abs(p.push)/mx*50;return`<div class="push"><div>${esc(p.name)}</div><span>${p.unit==='%p'?(p.value>0?'+':p.value<0?'−':'')+Math.abs(p.value).toFixed(2)+'%p':pc(p.value)}</span><i style="--c:var(${p.push<0?'--gold':'--blue'});--l:${p.push<0?50-w:50}%;--z:${Math.max(.8,w)}%"></i></div>`}).join('');
 const k=D.macro;$('mac').innerHTML=(k?li('순유동성, 13주 변화',(k.net>0?'+':'−')+nf(Math.abs(k.net*1e4))+'억 달러',`${md(k.fed)} 기준. 줄어들면 해당합니다.`,k.net<0)+li('미국 2년물, 13주 변화',(k.bp>0?'+':k.bp<0?'−':'')+Math.abs(k.bp)+'bp',`${md(k.rate)} 기준. 오르면 해당합니다.`,k.bp>0)+li('오늘 기준 판정',k.flag?'해당':'해당 없음',`현재 적용 중인 월말 경보는 ${D.state.macro?'켜짐':'꺼짐'}입니다.`,!!k.flag):li('자료 대기','–','다음 갱신에서 다시 확인합니다.'))+li('하이일드 스프레드',D.hy.value.toFixed(2)+'%',`${md(D.hy.date)} 기준, 13주 전 ${D.hy.before?.toFixed(2)??'–'}%. 참고용이며 높을수록 기업 신용이 불안합니다.`);
 const t=D.net,a=t.at(-1)[1],b=t.at(-53)[1];$('nth').textContent=`미국 순유동성 ${a.toFixed(2)}조 달러, 1년 전보다 ${pc((a/b-1)*100)}`;chart('c-nt',{x:t.map(r=>r[0]),h:240,lg:false,alt:'미국 순유동성',ax:v=>v.toFixed(0)+'조',fm:v=>v.toFixed(2)+'조 달러',s:[{n:'순유동성',v:t.map(r=>r[1]),c:'var(--blue)',dot:1}]});
 const w=D.yoy;chart('c-yy',{x:w.map(r=>r[0]),zero:1,alt:'달러, 금, S&P 500의 12개월 변화율',ax:v=>pc(v,0),fm:v=>pc(v),s:[{n:'달러지수',v:w.map(r=>r[1]),c:'var(--aqua)',dot:1},{n:'금',v:w.map(r=>r[2]),c:'var(--gold)',dot:1},{n:'S&P 500',v:w.map(r=>r[3]),c:'var(--blue)',dot:1}]})}

const ST=[['pilot','파일럿 직투','var(--hot)'],['isa','파일럿 ISA','var(--vio)'],['qqq','QQQ 보유','var(--blue)'],['qld','QLD 보유','var(--aqua)'],['tqqq','TQQQ 보유','var(--gold)']];
function record(){const p=D.perf,n=p.dates.length,end=p.dates[n-1],back=y=>{const d=(+end.slice(0,4)-y)+end.slice(4);return Math.max(0,p.dates.findIndex(x=>x>=d))},i0=vsR==='all'?0:vsR==='ytd'?Math.max(0,p.dates.findIndex(x=>x.slice(0,4)===end.slice(0,4))-1):back(+vsR);
 chips('vsp',[['all','2010년부터'],['10','10년'],['5','5년'],['3','3년'],['1','1년'],['ytd',end.slice(0,4)+'년'],['isa',isa?'ISA 숨기기':'ISA도 보기']],vsR,k=>{if(k==='isa')isa=!isa;else vsR=k;record()});
 const ds=p.dates.slice(i0),yr=(ymd(ds.at(-1))-ymd(ds[0]))/315576e5,R=ST.filter(s=>s[0]!=='isa'||isa).map(([k,nm,c])=>{const v=p.nav[k].slice(i0),b=v[0],u=v.map(x=>x/b);let h=0,m=0;for(const x of u){h=Math.max(h,x);m=Math.min(m,x/h-1)}const t=u.at(-1);return{k,nm,c,u,t,c1:yr<1.01?(t-1)*100:(t**(1/yr)-1)*100,m:m*100}}),rk=[...R].sort((a,b)=>b.t-a.t),me=R[0],pos=rk.filter(r=>r.k!=='isa').findIndex(r=>r.k==='pilot')+1;
 $('vsh').textContent=pos===1?'파일럿 직투가 세 가지 단순 보유를 모두 앞섰습니다':`파일럿 직투는 이 기간 4개 중 ${pos}위입니다`;$('vss').textContent=`${ds[0].replaceAll('-','.')} ~ ${end.replaceAll('-','.')}, 1,000만 원을 넣었다면`;
 const won=x=>{const m=x*1000;return m>=1e4?nf(m/1e4,m>=1e5||m%1e4<1?0:1)+'억':nf(m)+'만'};
 chart('c-vs',{x:ds,log:true,h:innerWidth<560?320:420,alt:'파일럿과 단순 보유의 누적 성과',ax:won,fm:v=>won(v)+' 원',s:[...R].reverse().map(r=>({n:r.nm,v:r.u,c:r.c,w:r.k==='pilot'?3:2,dot:1}))});
 $('vst').innerHTML=`<tr><th></th><th>${yr<1.01?'수익률':'연평균 수익'}</th><th>최대 하락</th><th>1,000만 원이</th></tr>`+rk.map(r=>`<tr${r.k==='pilot'?' style="font-weight:700"':''}><td><b class="k" style="background:${r.c}"></b>${r.nm}</td><td>${pc(r.c1)}</td><td>${pc(r.m)}</td><td>${won(r.t)} 원</td></tr>`).join('');
 $('duel').innerHTML='<tr><th>보유 기간</th><th>QQQ에</th><th>QLD에</th><th>TQQQ에</th></tr>'+p.duel.map(d=>`<tr><td>${d.years}년 <span class="s">${d.n}번</span></td>${['qqq','qld','tqqq'].map(k=>`<td><b>${d[k]}%</b></td>`).join('')}</tr>`).join('');
 const Lg=D.ledger;$('lvs').textContent=`판정이 나온 그날 그대로 남기는 기록입니다. 지금까지 ${Lg.n}일, 늦은 판정 ${Lg.late}일, 나중에 달라진 판정 ${Lg.differ.length}일.`;$('lvt').innerHTML='<tr><th>판정일</th><th>적용일</th><th>직투</th><th>ISA</th></tr>'+Lg.rows.slice(0,7).map(r=>`<tr><td>${r.signal.slice(5).replace('-','.')}</td><td>${r.execution.slice(5).replace('-','.')}</td><td>${LV[+r.direct]}</td><td>${LV[+r.isa]}</td></tr>`).join('');
 const ys=[...p.years].reverse(),ks=ST;$('yrs').innerHTML='<tr><th>연도</th>'+ks.map(s=>`<th>${s[1].replace(' 보유','').replace('파일럿 ','')}</th>`).join('')+'</tr>'+ys.map(y=>{const mx=Math.max(...['pilot','qqq','qld','tqqq'].map(k=>y[k]));return`<tr><td>${y.year}</td>${ks.map(([k])=>`<td>${y[k]===mx&&k!=='isa'?'<b>':'<span>'}${pc(y[k],0)}${y[k]===mx&&k!=='isa'?'</b>':'</span>'}<br><span class="s">${pc(y[k+'_dd'],0)}</span></td>`).join('')}</tr>`}).join('');
 $('chg').innerHTML='<tr><th>적용일</th><th style="text-align:left">직투</th><th style="text-align:left">이유</th></tr>'+[...D.changes].reverse().slice(0,15).map(c=>`<tr><td style="white-space:nowrap">${c.exec.replaceAll('-','.')}</td><td style="text-align:left;white-space:nowrap">${LV[c.frm]} → <b>${LV[c.to]}</b></td><td style="text-align:left">${esc(c.why)}</td></tr>`).join('');
 const bad=D.sources.filter(r=>!r.ok);$('srs').textContent=`마지막 갱신 ${kst(D.built)} (한국시간). ${bad.length?bad.length+'개 항목을 확인하고 있습니다.':'모든 자료가 제때 들어왔습니다.'}`;$('src').innerHTML='<tr><th>자료</th><th>기준일</th><th>상태</th></tr>'+D.sources.map(r=>`<tr><td>${esc(r.name)}<br><span class="s">${esc(r.source)}${r.note?' · '+esc(r.note):''}</span></td><td>${esc(r.last.replaceAll('-','.'))}</td><td><b>${r.ok?'정상':'확인 중'}</b></td></tr>`).join('')}

// 자동 실행이 멈춰도 화면이 스스로 알아챈다
function health(){const now=Date.now(),miss=D.closes.filter(c=>c.date>D.signal.date&&now>+new Date(c.at)+5*36e5),sev=miss.length>=1&&now>+new Date(D.closes[0].at)+18*36e5;$('st').textContent=miss.length?'새 판정 대기':`${md(D.signal.date)} 종가까지 정상`;
 $('alert').style.display=miss.length?'block':'none';$('almsg').textContent=miss.length?`${md(miss.at(-1).date)} 종가 판정이 아직 없습니다. 아래는 ${md(D.signal.date)} 종가 기준입니다.${D.waiting?' 기다리는 자료: '+D.waiting+'.':''} ${sev?'하루 가까이 늦었으니 이 화면만 보고 매매하지 마세요.':'자동으로 다시 시도합니다.'}`:''}
function draw(){if(!D)return;for(const f of[today,outlook,record,channel,liquidity])f();health()}
const links=[...document.querySelectorAll('nav a')],spy=()=>{let c=null;for(const a of links)if($(a.hash.slice(1)).getBoundingClientRect().top<140)c=a;for(const a of links)a.classList.toggle('on',a===c)};addEventListener('scroll',spy,{passive:true});
let ow=0,tm;new ResizeObserver(()=>{if(innerWidth!==ow){ow=innerWidth;clearTimeout(tm);tm=setTimeout(draw,120)}}).observe(document.documentElement);
async function load(){try{let r=await fetch('data.json?'+Math.floor(Date.now()/3e5),{cache:'no-store'}).catch(()=>null);if(!r?.ok)r=await fetch('data.json');if(!r.ok)throw 0;const d=await r.json();if(!D||d.built!==D.built){const f=!D;D=d;draw();if(f&&location.hash)$(location.hash.slice(1))?.scrollIntoView();spy()}else health()}catch{if(!D)$('st').textContent='자료를 불러오지 못했습니다. 잠시 뒤 새로고침해 주세요.';else health()}}
load();setInterval(load,6e5);document.addEventListener('visibilitychange',()=>document.hidden||load());
}
