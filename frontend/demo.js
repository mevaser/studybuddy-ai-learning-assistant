const $ = id => document.getElementById(id);
let he = location.search.includes('lang=he'), staff = false, busy = false;
const t = (en,iw)=>he?iw:en;
const node = (tag,text)=>{ const el=document.createElement(tag); el.textContent=text; return el; };
function options(id,values) {
  const prev=$(id).value;
  $(id).replaceChildren(...values.map(([key,label])=>new Option(label,key)));
  if (values.some(([key])=>key===prev)) $(id).value=prev;
}
async function api(action,data={}) {
  const res=await fetch('/'+action,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});
  if(!res.ok) throw Error();
  return res.json();
}
function labels(){
  document.documentElement.dir=he?'rtl':'ltr';
  document.documentElement.lang=he?'he':'en';
  const text={
    lang:t('עברית','English'), badge:t('OFFLINE LAB  /  SAMPLE DATA','מעבדה מקומית  /  נתוני דוגמה'),
    title:t('From a question to a class insight','משאלה אחת לתמונה כיתתית'),
    hint:t('Ask as Noa, then switch roles to see today’s activity. This simulation uses short sample notes. Use fictional questions only.',
      'שאלו בשם נועה ועברו לתצוגת המרצה כדי לראות את הפעילות היום. ההדמיה משתמשת בדפי תרגול קצרים. השתמשו בשאלות לדוגמה בלבד.'),
    switch:staff?t('Back to student','חזרה לסטודנטית'):t('View lecturer report','לדוח המרצה'),
    teacher:t('Today · Jerusalem time','היום לפי שעון ישראל'),student:t('Noa · Student','נועה · סטודנטית'),
    reset:t('Reset','איפוס'),send:t('Ask','שליחה'),breakdown:t('Questions by topic','שאלות לפי נושא'),
    privacy:t('Only activity counts are shown. Interests and chat content stay private.','רק נתוני פעילות מוצגים כאן. תוכן השיחות ותחומי העניין נשארים פרטיים.')
  };
  Object.entries(text).forEach(([id,label])=>$(id).textContent=label);
  $('question').placeholder=t('Ask about a course topic','שאלה על חומר הקורס');
  $('question').setAttribute('aria-label',$('question').placeholder);
  options('course',[['net',t('Networking','רשתות')],['cs',t('C# programming','תכנות בשפת C#')]]);
  options('interest',[['none',t('Choose an interest','בחירת תחום עניין')],['music',t('Music','מוזיקה')],['sports',t('Sports','ספורט')],['cooking',t('Cooking','בישול')]]);
}
async function render(){
  labels();
  $('learner').hidden=staff;
  $('staff').hidden=!staff;
  const course=$('course').value;
  if(staff){
    options('person',[['',t('Whole class','כל הכיתה')],...Object.entries(await api('roster',{course}))]);
    const r=await api('report',{course,student:$('person').value||null});
    const metrics=[
      ['questions','Questions','שאלות'],['enrolled','Enrolled','רשומים'],['active','Active','פעילים'],
      ['inactive','No questions','ללא שאלות'],['lowActivity','1–4 questions','בין שאלה לארבע'],
      ['pending','Pending','ממתינות לסיווג'],['perEnrolled','Avg. per enrolled','ממוצע לנרשם'],['perActive','Avg. per active','ממוצע לפעיל']
    ];
    $('metrics').replaceChildren(...metrics.map(([k,en,iw])=>{
      const box=node('div',t(en,iw));box.prepend(node('strong',r[k]));return box;
    }));
    $('topics').replaceChildren();
    if(!r.questions) $('topics').textContent=t('No questions yet.','עדיין אין שאלות.');
    for(const [name,n] of Object.entries(r.topics)){
      const bar=node('progress','');bar.max=r.questions;bar.value=n;bar.setAttribute('aria-label',name);
      $('topics').append(node('b',name.toUpperCase()+' · '+n),bar);
    }
  }else{
    const list=$('history');list.replaceChildren();
    for(const item of await api('history',{course})){
      const q=node('article',item.question);q.className='alone';
      const a=node('article',item.answer);
      for(const s of item.sources) a.append(node('small',t('Source · sample page ','מקור · דף תרגול ')+s.page+' · '+s.topic.toUpperCase()));
      list.append(q,a);
    }
    list.scrollTop=list.scrollHeight;
    const topics=course==='net'?['DNS','TCP']:['OOP','foreach'];
    $('suggestions').replaceChildren(...topics.map(name=>{
      const label=t('Explain ','הסבירו לי על ')+name;
      const b=node('button',label);
      b.onclick=()=>{$('question').value=label;$('question').focus()};return b;
    }));
  }
}
async function run(task){
  if(busy)return;
  busy=true;$('error').textContent='';
  const controls=document.querySelectorAll('button,select,input');
  controls.forEach(el=>el.disabled=true);
  try{if(task)await task();await render()}
  catch{$('error').textContent=t('Please reload the local demo.','יש לטעון מחדש את הדמו המקומי.')}
  finally{busy=false;controls.forEach(el=>el.disabled=false)}
}
$('lang').onclick=()=>run(()=>{he=!he});
$('switch').onclick=()=>run(()=>{staff=!staff;$('question').value=''});
$('reset').onclick=()=>run(async()=>{await api('reset');staff=false;$('interest').value='none';$('question').value=''});
$('course').onchange=()=>run(()=>{$('question').value=''});
$('person').onchange=()=>run();
$('interest').onchange=()=>run(()=>api('profile',{interest:$('interest').value}));
document.querySelector('form').onsubmit=e=>{
  e.preventDefault();
  run(async()=>{await api('ask',{course:$('course').value,question:$('question').value,lang:he?'he':'en'});$('question').value=''});
};
run();
