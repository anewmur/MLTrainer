"use strict";

let liveCleanup = () => {};

async function livePage(){
  const day=currentDay(), query="?day_id="+encodeURIComponent(day.id);
  const levels={easy:"Easy / Базовый",medium:"Medium"};
  const interview=input("","checkbox");
  interview.checked=localStorage.liveInterview==="true";
  let data=await api("livecoding"+query);
  function visible(){return active==="lesson"&&currentDay().id===day.id&&getSection()?.part==="live"}
  async function update(path,body){
    data=await api("livecoding/"+path,body);
    dashboard();
  }
  function dashboard(){
    if(!visible())return;
    liveCleanup();practiceContext=null;drawAssistant();
    sessionPlan=data.started ? data.plan : null;toc();page.replaceChildren();routeBar(day,getSection());
    if(!data.started){
      const n=input(data.custom?data.settings.daily_target:(day.livecoding_default??5),"number");
      n.min=1;n.max=20;
      const mix=mixSelect(data.settings.difficulty_mix);
      page.append(box("Начало занятия",row(field("Задач Livecoding на это занятие",n),field("Сложность",mix)),
        btn("Начать занятие",()=>update("start",{day_id:day.id,daily_target:+n.value,difficulty_mix:mix.value}),"primary")));
    }else{
      const ids=data.plan.problem_ids;
      page.append(row(bar(100*data.plan.solved/(ids.length||1)),el("strong",data.plan.solved+" из "+ids.length)));
      for(const id of ids){
        const p=data.problems.find(x=>x.id===id);
        if(!p)continue;
        const label=p.status==="solved"?(p.used_help?"✅ С подсказкой":"✅ Самостоятельно"):p.attempts?"🟡 В процессе":"⬜ Не решено";
        page.append(box("",row(btn(p.title,()=>solve(p),"primary"),el("small",levels[p.difficulty]+" · "+label+" · Попыток "+p.attempts))));
      }
      page.append(btn("+ Ещё задача",()=>update("add"+query,{})));
    }
    nextSection();
  }
  function solve(p) {
    const prefix = "livecoding/" + p.id + "/";
    const note = el("textarea");
    note.value = p.notes;
    note.placeholder = "Моя заметка по паттерну";
    let code = p.last_code ?? p.starter;
    let elapsed = 0, started = null, timer, autosave, dirty = false;
    const clock = el("strong","00:00"), out = el("div"), saved = el("small");
    const seconds = () => Math.floor((elapsed + (started===null ? 0 : performance.now()-started))/1000);
    function display() {
      const n = seconds();
      clock.textContent = [Math.floor(n/60),n%60].map(v=>String(v).padStart(2,"0")).join(":");
    }
    function pause() {
      if (started!==null) elapsed += performance.now()-started;
      started = null;
      clearInterval(timer);
      display();
    }
    const controls = row(clock,btn("Старт", () => {
      if (started===null) { started=performance.now(); timer=setInterval(display,250); }
    }),btn("Пауза",pause),btn("Сброс",()=> { pause(); elapsed=0; display(); }));
    const body = () => ({code,notes:note.value,seconds:seconds()});
    async function flush(keepalive=false) {
      clearTimeout(autosave);
      if (!dirty) return;
      dirty = false;
      const draft = body();
      try {
        await api(prefix+"draft",draft,keepalive);
        p.last_code = draft.code;
        p.notes = draft.notes;
        if (!dirty) saved.textContent = "Черновик сохранён";
      } catch(e) {
        dirty = true;
        saved.textContent = e.message;
        throw e;
      }
    }
    function changed() {
      dirty = true;
      saved.textContent = "Сохраняю…";
      clearTimeout(autosave);
      autosave = setTimeout(()=>flush().catch(e=>toast(e.message)),400);
    }
    note.oninput = changed;
    const host = el("div");
    const panel = box(null);
    const pattern = el("small",p.category);
    const hint=btn("Подсказка",async()=>{
      await api(prefix+"help",{});p.used_help=true;popup("Подсказка",el("p",p.hints.join("\n")));
    });
    interview.onchange = () => {
      localStorage.liveInterview = interview.checked;
      pattern.hidden = note.hidden = interview.checked;
      hint.hidden = interview.checked || !p.hints?.length;
    };
    interview.onchange();
    const trial = btn("Запустить",()=>execute(false));
    trial.title = "Ctrl+Enter";
    const check = btn("Проверить",()=>execute(true),"primary");
    async function execute(graded) {
      trial.disabled = check.disabled = true;
      out.replaceChildren(el("p","Выполняется в Docker…"));
      try {
        await flush();
        const result=await api(prefix+(graded?"check"+query:"trial"),body());
        if (!graded) {
          out.replaceChildren(el("pre",result.log || result.error || "Нет вывода. Добавьте print с вызовом функции."));
          return;
        }
        data = result.progress;
        p = data.problems.find(q=>q.id===p.id);
        const v = result.verdict;
        if (v.result==="passed") pause();
        sessionPlan=data.started ? data.plan : null;toc();out.replaceChildren(...caseOutput(v));
      } catch(e) {
        out.replaceChildren(el("p",e.message,"warn"));
      } finally {
        trial.disabled = check.disabled = false;
      }
    }
    const expand = btn("Развернуть редактор",()=>{
      expand.textContent = panel.classList.toggle("whole-editor")?"Свернуть редактор":"Развернуть редактор";
      editor.requestMeasure();
    });
    const solution = btn("Показать решение",async()=>{
      await api(prefix+"help",{});p.used_help=true;
      const answer = await api(prefix+"solution",{});
      popup("Разбор",el("pre",answer.solution),el("p","Время "+answer.time_complexity+
        " · Память "+answer.space_complexity));
    });
    const original = btn("Исходный код",()=>{
      if (code!==p.starter && confirm("Вернуть заготовку вместо текущего кода?"))
        editor.dispatch({changes:{from:0,to:editor.state.doc.length,insert:p.starter}});
    });
    practiceContext={id:"livecoding:"+p.id,prompt:p.prompt,text:()=>code+"\n"+out.innerText};
    drawAssistant();
    panel.append(row(expand,trial,check,hint,solution,original),host,saved,out,note);
    const back = btn("← К задачам",async()=>{ await flush(); dashboard(); });
    const reset = btn("Сбросить задачу",async()=>{
      if (!confirm("Сбросить результат, попытки и код? Заметка сохранится.")) return;
      await flush();
      await update(p.id+"/reset"+query,{});
    });
    const grid=el("div",null,"workSplit");
    grid.append(box(p.title,row(el("strong",levels[p.difficulty]),pattern),el("pre",p.prompt,"prompt"),controls),panel);
    page.replaceChildren(row(back,field("Режим интервью ",interview),reset),grid);
    main.scrollTop = 0;
    const editor = codeEditor(host,code,value=>{code=value;changed();},root.classList.contains("dark"));
    host.addEventListener("keydown", e=>{
      if (e.ctrlKey && e.key==="Enter") {
        e.preventDefault();
        e.stopPropagation();
        (e.shiftKey?check:trial).click();
      }
    },true);
    function onLeave() {
      if (dirty) flush(true).catch(e=>toast(e.message));
    }
    window.addEventListener("pagehide",onLeave);
    liveCleanup = () => {
      window.removeEventListener("pagehide",onLeave);
      pause();
      flush().catch(e=>toast(e.message));
      editor.destroy();
      liveCleanup = () => {};
    };
  }
  dashboard();
}
