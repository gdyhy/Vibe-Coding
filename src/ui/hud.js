import {CHAPTERS,PART1_NPCS} from '../story/part1Dialogues.js';
const $ = s => document.querySelector(s);
export function createHUD({onEnter,onInkChange,onTimeChange,onChapterSelect,onDialogueChoice,onDialogueClose,onDebugChange}){
  const lock='<svg viewBox="0 0 16 18" width="13" height="15" fill="none" stroke="currentColor" stroke-width="1.5"><rect x="2" y="8" width="12" height="9" rx="1"/><path d="M4 8V5a4 4 0 018 0v3M8 11v3"/></svg>';
  $('nav').innerHTML=CHAPTERS.map((title,i)=>`<button><small>第${'一二三四五'[i]}卷</small><b>${title}</b>${i?lock:'<span>◆</span>'}</button>`).join('');
  $('nav').onclick=e=>{const button=e.target.closest('button');if(button)onChapterSelect([...$('nav').children].indexOf(button))};
  $('#enter').onclick=onEnter;
  $('#back').onclick=()=>onChapterSelect(-1);
  const ink=$('.controls input[type="range"]');
  ink.oninput=e=>onInkChange(+e.target.value/100);
  $('.controls').insertAdjacentHTML('beforeend','<button id="debug-btn" title="实时调参 (F2)">调参</button>');
  $('#hud').insertAdjacentHTML('beforeend',`
    <aside id="debug-panel" class="paper" hidden aria-label="实时调参面板">
      <div class="dbg-head"><strong>实时调参 (Debug)</strong><button id="dbg-reset">重置</button></div>
      <label>晨雾 <input id="dbg-fog" type="range" min="0" max="60" value="28"><output id="dbg-fog-v">0.028</output></label>
      <label>日光 <input id="dbg-sun" type="range" min="8" max="110" value="29"><output id="dbg-sun-v">0.29</output></label>
      <label>视野 <input id="dbg-fov" type="range" min="45" max="85" value="64"><output id="dbg-fov-v">64°</output></label>
      <label>移速 <input id="dbg-spd" type="range" min="15" max="80" value="35"><output id="dbg-spd-v">3.5</output></label>
    </aside>`);
  const dbgPanel=$('#debug-panel');
  const toggleDebug=(force)=>{
    const next=typeof force==='boolean'?force:dbgPanel.hidden;
    dbgPanel.hidden=!next;
    $('#debug-btn').classList.toggle('active',next);
  };
  $('#debug-btn').onclick=()=>toggleDebug();
  const emitDebug=()=>onDebugChange?.({
    fogDensity:+$('#dbg-fog').value/1000,
    sunElevation:+$('#dbg-sun').value/100,
    fov:+$('#dbg-fov').value,
    moveSpeed:+$('#dbg-spd').value/10,
  });
  for(const [id,fmt] of [['dbg-fog',v=>(v/1000).toFixed(3)],['dbg-sun',v=>(v/100).toFixed(2)],['dbg-fov',v=>v+'°'],['dbg-spd',v=>(v/10).toFixed(1)]]){
    $('#'+id).oninput=e=>{$('#'+id+'-v').textContent=fmt(+e.target.value);emitDebug();};
  }
  $('#dbg-reset').onclick=()=>{
    $('#dbg-fog').value=28;$('#dbg-fog-v').textContent='0.028';
    $('#dbg-sun').value=29;$('#dbg-sun-v').textContent='0.29';
    $('#dbg-fov').value=64;$('#dbg-fov-v').textContent='64°';
    $('#dbg-spd').value=35;$('#dbg-spd-v').textContent='3.5';
    emitDebug();
  };
  $('#times').onclick=e=>{
    if(!e.target.dataset.time)return;
    $('#times .active').classList.remove('active');
    e.target.classList.add('active');
    onTimeChange(e.target.dataset.time);
  };
  $('#choice').onclick=onDialogueChoice;
  $('#close').onclick=onDialogueClose;
  $('#marks').innerHTML=PART1_NPCS.map(n=>`<circle cx="${(n.x-80)*2}" cy="${38+n.z}" r="3" fill="#404b40"/>`).join('');
  let timer;
  const stage=$('#scroll-stage'), wrap=$('.scroll-wrap');
  function previewScroll(progress){
    const p=Math.max(0,Math.min(1,progress));
    stage.hidden=false;
    stage.classList.remove('fading');
    wrap.style.setProperty('--open',String(0.02+p*0.98));
    if(p>=1)stage.classList.add('fading');
  }
  function playScrollUnroll(durationMs=1350){
    return new Promise(resolve=>{
      previewScroll(0);
      const t0=performance.now();
      function step(now){
        const t=Math.min(1,(now-t0)/durationMs);
        const eased=1-Math.pow(1-t,3);
        wrap.style.setProperty('--open',String(0.02+eased*0.98));
        if(t<1){
          requestAnimationFrame(step);
        }else{
          setTimeout(()=>{
            stage.classList.add('fading');
            setTimeout(()=>{stage.hidden=true;stage.classList.remove('fading');resolve();},420);
          },260);
        }
      }
      requestAnimationFrame(step);
    });
  }
  return {
    previewScroll,
    playScrollUnroll,
    toggleDebug,
    cover(show){$('#cover').hidden=!show;$('#hud').hidden=show},
    setInk(amount){ink.value=Math.round(amount*100);$('output').value=ink.value+'%'},
    setLoading(message){$('#loading').textContent=message},
    setZone(zone){$('#zone').textContent=zone.id+' · '+zone.name},
    showInteractPrompt(name){
      $('#prompt').hidden=!name;
      if(name)$('#prompt').innerHTML='<kbd>E</kbd> 与'+name+'交谈';
    },
    openDialogue(name,line){
      $('article').hidden=false;
      $('article').scrollTop=0;
      $('h2').textContent=name;
      $('p').textContent=line.text;
      $('#choice').textContent=line.choice+'　›';
    },
    closeDialogue(){$('article').hidden=true},
    showToast(message,ms=2600){
      clearTimeout(timer);$('#toast').hidden=false;$('#toast').textContent=message;
      timer=setTimeout(()=>$('#toast').hidden=true,ms);
    },
    updateMinimap({x,z},yaw){
      $('#dot').setAttribute('transform',`translate(${2*x-160} ${38+z}) rotate(${-yaw*180/Math.PI})`);
    }
  };
}
