"use strict";
let openedDay, practiceContext, sessionPlan;
async function syncLivePlan(dayId) {
  const res = await api("livecoding?day_id=" + encodeURIComponent(dayId));
  if (openedDay !== dayId) return;
  sessionPlan = res.started ? res.plan : null;
  toc();
}
function currentDay(){
  return course.days.find(d=>d.sections.some(s=>s.id===sectionId)) || course.days[0];
}
function toc(){
  if(!course || controlNow)return;
  const day=currentDay(), picker=$("#days"), tree=$("#toc"), query=$("#search").value.toLowerCase();
  picker.replaceChildren(...course.days.map(d=>new Option("Занятие "+d.order+" · "+d.title,d.id)));
  picker.value=day.id;
  picker.onchange=()=>jump(course.days.find(d=>d.id===picker.value).sections[0].id);
  tree.replaceChildren();
  let group=false;
  for(const s of day.sections){
    if(query && !(s.searchText??=[s.title,...s.blocks.flatMap(b=>[b.html?.replace(/<[^>]*>/g," "),b.body,...(b.tasks||[]).map(t=>t.prompt)])].join(" ").toLowerCase()).includes(query))continue;
    if(s.part==="main"&&!group){
      tree.append(el("h3","Основной блок"));group=true;
    }
    const plan=s.part==="live" && sessionPlan?.day_id===day.id ? sessionPlan:null;
    const value=plan?100*plan.solved/(plan.problem_ids.length||1):s.progress;
    const mark=value===100?"✅":value?"🟡":"⬜";
    const label=mark+" "+s.title+(plan?" ("+plan.solved+"/"+plan.problem_ids.length+")":"");
    const link=btn(label,()=>jump(s.id),s.id===sectionId&&active==="lesson"?"active":"");
    if(s.part==="main")link.classList.add("topic");
    tree.append(link);
  }
}
function routeBar(day,s){
  const route=el("div",null,"route");
  for(const x of day.sections)route.append(btn(x.title,()=>jump(x.id),x===s?"active":""));
  page.append(route,el("h1",s.title));
}
function adjacent(direction){
  const sections=currentDay().sections;
  return sections[sections.indexOf(getSection())+direction];
}
function nextSection(){
  const s=adjacent(1);
  if(s)page.append(btn("Далее: "+s.title,()=>jump(s.id),"primary"));
}
addEventListener("keydown",e=>{
  if(!controlNow && active==="lesson" && e.altKey && ["ArrowRight","ArrowLeft"].includes(e.key)){
    e.preventDefault();
    const s=adjacent(e.key==="ArrowRight"?1:-1);
    if(s)jump(s.id);
  }
});
function caseOutput(v){
  return [row(...v.cases.map(c=>el("strong","Кейс "+c.case+(c.passed?" ✓":" ✗"),c.passed?"good":"warn"))),
    el("pre",[v.log,...v.cases.filter(c=>c.error).map(c=>c.case+" · "+c.error)].filter(Boolean).join("\n"))];
}
async function startExam(count){
  await flushNotes();
  tickFlush();
  await controlView({session:await api("exam/start",{count})});
}
function failedItems(){
  return new Set(state.history.filter(h=>!h.pending&&h.score<1).map(h=>h.item));
}
function reviewSection(){
  const failed=failedItems();
  const past=new Set(course.days.filter(d=>d.order<currentDay().order).flatMap(d=>d.sections.map(s=>s.id)));
  const items=taskNames().filter(({t,s})=>past.has(s.id)&&failed.has(key(t)));
  if(!items.length){
    page.append(el("p","Ошибок из прошлых занятий пока нет — можно переходить к теме."));
    return;
  }
  for(const {t} of items)
    page.append(details("Повторить · "+t.prompt.slice(0,70),card(t)));
}
function controlTab(){
  page.append(el("h1","Контроль"));
  if(course.due)page.append(box("Отложенный контроль · "+course.due+" задач",btn("Пройти контроль · "+course.due,()=>startExam(course.due),"primary")));
  else page.append(el("p","Отложенного контроля сейчас нет."));
  practicePanel();
}
function finalReviewBlock(){
  const sec=getSection(), failed=failedItems();
  const items=currentDay().sections.filter(s=>s!==sec)
    .flatMap(s=>s.blocks.flatMap(b=>b.tasks||[]))
    .filter(t=>failed.has(key(t)));
  const wrap=el("section");
  wrap.append(el("h3","Ошибки текущего занятия"));
  if(!items.length){wrap.append(el("p","Ошибок в текущем занятии нет — переходи к итоговому тесту и задаче."));page.append(wrap);return;}
  for(const t of items)wrap.append(details("Разобрать · "+t.prompt.slice(0,70),card(t)));
  page.append(wrap);
}
async function dayReport(){
  await tickFlush(); await flushNotes();
  const id=currentDay().id;
  const {text}=await api("day/"+id+"/report");
  popup("Отчёт за занятие",row(btn("Скопировать",async()=>{await navigator.clipboard.writeText(text);toast("Скопировано")}),
    btn("Скачать .md",()=>download(id+".md",text))),el("pre",text));
}
function askReason(){
  return new Promise(resolve=>{
    const d=el("dialog"), t=el("textarea");
    d.append(el("h3","Причина пересмотра"),t,row(btn("Отмена",()=>d.close()),btn("Отправить",()=>d.close("ok"),"primary")));
    document.body.append(d);
    d.onclose=()=>{resolve(d.returnValue==="ok"?t.value:"");d.remove()};
    d.showModal();
  });
}
function stats(){
  page.append(el("h1","Прогресс"),el("p","M — освоение · D — покрытие · C — подтверждение"));
  if(typeof competencyBlock==="function")competencyBlock();
  for(const [name,v] of Object.entries(state.domains)){
    const kPart=" · K "+(v.c>0&&v.k!=null?v.k+"%":"—");
    const group=details(name+" · M "+v.m+"% · D "+v.d+"% · C "+v.c+"%"+kPart);
    for(const s of state.stats.filter(s=>v.skills.includes(s.id))){
      group.append(details(s.title+" · "+s.m+"% / "+s.d+"% / "+s.c+"%",
        table(["Дата","Задание","Балл"],state.history.filter(h=>h.skill===s.id).map(h=>[h.at,h.prompt,h.pending?"Ожидает":h.score]))));
    }
    page.append(group);
  }
  const live=details("Алгоритмы (Livecoding)");
  page.append(live,btn("Письменные ответы",reviewQueue));
  api("livecoding").then(d=>{
    live.append(table(["Тип","Решено чисто","С подсказкой","В процессе","Не решено","Всего"],
      Object.entries(d.stats.by_category).map(([k,v])=>[k,v.clean,v.helped,v.errors,v.untouched,v.total])));
    for(const [name,v] of Object.entries(d.stats.by_category)){
      const tasks=d.problems.filter(p=>p.category===name).map(p=>[
        p.title,p.difficulty,p.status==="solved"?(p.used_help?"✅ С подсказкой":"✅ Самостоятельно"):p.status==="attempted"?"🟡 В процессе":"⬜ Не решено",p.attempts]);
      live.append(details(name+" · решено "+v.solved+"/"+v.total,table(["Задача","Сложность","Статус","Попытки"],tasks)));
    }
  }).catch(e=>toast(e.message));
  page.append(details("Методика расчёта M / D / C",
    el("p","M учитывает первую сдачу каждого семейства заданий."),
    el("p","Для вопросов с вариантами учитывается вероятность угадывания."),
    el("p","C показывает подтверждение навыка контролем, R отражает давность результата.")));
  const history=details("История контрольных работ");
  page.append(history);
  api("control").then(info=>{
    if(info.recent.length) info.recent.forEach(r=>history.append(btn((r.name || "Контрольная работа")+" · "+new Date(r.started).toLocaleString(),()=>popup("Работа №"+r.id,examResult(r)))));
    else history.append(el("p","Контрольных работ пока не было.","muted"));
  }).catch(e=>toast(e.message));
}
function mixSelect(value){
  return select([["mixed","Easy + Medium"],["easy","Easy"],["medium","Medium"]],value);
}
async function settingsPage(){
  const [cfg,{settings:s}]=await Promise.all([api("ai"),api("livecoding")]);
  if(active!=="settings")return;
  const enabled=aiFlag("Включить отправку",cfg.enabled), fields={}, keyField=input("","password");
  const assistant=box("Помощник · LLM API",enabled.label);
  for(const [k,title] of Object.entries({endpoint:"URL chat completions",model:"Модель",grader_model:"Модель проверки (по умолчанию основная)",max_tokens:"Лимит ответа",grade_tokens:"Лимит проверки",budget:"Бюджет в день, USD",input_price:"Ввод, USD за 1 млн токенов",output_price:"Вывод, USD за 1 млн токенов"})){
    fields[k]=input(cfg[k],typeof cfg[k]==="number"?"number":"text");
    assistant.append(field(title,fields[k]));
  }
  const effort=select([["high","high (по умолчанию)"],["low","low"],["medium","medium (→ high)"],["max","max"],["","по умолчанию провайдера"]],cfg.reasoning_effort??"high");
  assistant.append(field("Глубина рассуждений (DeepSeek)",effort));
  assistant.append(field("API-ключ",keyField),row(btn("Сохранить ключ",async()=>{
    await api("ai/key/write",{key:keyField.value,confirm:true});keyField.value="";toast("Ключ сохранён")
  }),btn("Удалить ключ",async()=>{await api("ai/key/delete",{confirm:true});toast("Ключ удалён")}),
  btn("Сохранить настройки",async()=>{
    const body={enabled:enabled.flag.checked};
    for(const [k,node] of Object.entries(fields))body[k]=node.type==="number"?Number(node.value):node.value.trim();
    body.reasoning_effort=effort.value;
    await api("ai/settings",body);drawAssistant();toast("Сохранено");
  },"primary")));
  const n=input(s.daily_target,"number"),mix=mixSelect(s.difficulty_mix),delay=input(s.control_delay_hours,"number");
  n.min=delay.min=1;n.max=20;delay.max=168;
  page.append(assistant,box("Занятие и интерфейс",row(field("Задач Livecoding",n),field("Сложность",mix),field("Пауза до контроля, ч",delay)),
    row(btn("Сохранить",async()=>{
      await api("livecoding/settings",{daily_target:+n.value,difficulty_mix:mix.value,control_delay_hours:+delay.value});
      course=await api("course");toc();toast("Сохранено");
    },"primary"),btn("Светлая / тёмная тема",switchTheme),btn("Шрифты и переносы",readingSettings))),
    box("Курс и среда",row(btn("Обновить главы",reloadCourse,"primary"),btn("Проверить Docker и образы",probeEnvironment),
      btn("Открыть папку курса",()=>api("folder",{})),btn("Проверить материал курса",()=>quality()))));
  files();
}
addEventListener("DOMContentLoaded",()=>{$("#report").onclick=dayReport});
