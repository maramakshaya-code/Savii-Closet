function getWish(){try{return JSON.parse(localStorage.getItem("savii-wishlist")||"[]")}catch(e){return []}}
document.querySelectorAll("[data-wish]").forEach(btn=>{const id=Number(btn.dataset.wish);btn.addEventListener("click",()=>{let list=getWish();list=list.includes(id)?list.filter(x=>x!==id):[...list,id];localStorage.setItem("savii-wishlist",JSON.stringify(list));btn.textContent=list.includes(id)?"♥":"♡"})});
document.querySelectorAll("[data-share]").forEach(btn=>btn.addEventListener("click",async()=>{try{if(navigator.share)await navigator.share({title:"Savii Closet",url:btn.dataset.share});else{await navigator.clipboard.writeText(btn.dataset.share);alert("Dress link copied.")}}catch(e){}}));


// Savii Telugu/English text and voice assistant
;(() => {
 const panel=document.getElementById("saviiAssistantPanel"); if(!panel)return;
 const $=id=>document.getElementById(id), input=$("saviiAssistantInput"), lang=$("saviiAssistantLanguage"), messages=$("saviiAssistantMessages"), status=$("saviiAssistantVoiceStatus"), send=$("saviiAssistantSend");
 const add=(text,who)=>{const p=document.createElement("p");p.className=who==="user"?"savii-assistant-user":"savii-assistant-bot";p.textContent=text;messages.appendChild(p);messages.scrollTop=messages.scrollHeight;};
 const speak=text=>{if(!$("saviiAssistantSpeak").checked||!window.speechSynthesis)return;window.speechSynthesis.cancel();const u=new SpeechSynthesisUtterance(text);u.lang=lang.value==="te"?"te-IN":"en-IN";window.speechSynthesis.speak(u);};
 const ask=async()=>{const q=input.value.trim();if(!q)return;add(q,"user");input.value="";send.disabled=true;status.textContent=lang.value==="te"?"సమాధానం సిద్ధం చేస్తున్నాను...":"Thinking...";
  try{const r=await fetch("/api/assistant",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({message:q,language:lang.value})});const d=await r.json();if(!r.ok)throw Error(d.reply||"Unavailable");add(d.reply,"bot");speak(d.reply);status.textContent=d.ai_enabled?"AI connected":"Basic catalogue mode — add OPENAI_API_KEY to .env for AI";}
  catch(e){add(lang.value==="te"?"క్షమించండి, ఇప్పుడు assistant అందుబాటులో లేదు. మళ్లీ ప్రయత్నించండి.":"Sorry, the assistant is temporarily unavailable. Please try again.","bot");status.textContent="Connection issue";}
  finally{send.disabled=false;input.focus();}};
 $("saviiAssistantToggle").addEventListener("click",()=>{panel.hidden=!panel.hidden;if(!panel.hidden)input.focus();});
 $("saviiAssistantClose").addEventListener("click",()=>{panel.hidden=true;if(window.speechSynthesis)window.speechSynthesis.cancel();});
 send.addEventListener("click",ask);input.addEventListener("keydown",e=>{if(e.key==="Enter")ask();});
 const SR=window.SpeechRecognition||window.webkitSpeechRecognition, mic=$("saviiAssistantMic");
 if(!SR){mic.disabled=true;status.textContent="Voice input not supported here. Try Chrome; text chat works.";}
 else mic.addEventListener("click",()=>{const rec=new SR();rec.lang=lang.value==="te"?"te-IN":"en-IN";rec.interimResults=false;rec.maxAlternatives=1;status.textContent=lang.value==="te"?"వింటున్నాను...":"Listening...";
  rec.onresult=e=>{input.value=e.results[0][0].transcript;ask();};rec.onerror=()=>status.textContent="Microphone permission or availability issue.";try{rec.start();}catch(e){status.textContent="Microphone is busy. Try again.";}});
})();
