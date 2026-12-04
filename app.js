const $=id=>document.getElementById(id); let student=localStorage.formsaathiStudent;if(!student){student=crypto.randomUUID().replaceAll('-','');localStorage.formsaathiStudent=student} let current=null, programs={};
const applicationRoutes = {
  "hec": {
    "description": "Complete the form and take it with supporting documents to your university financial aid office.",
    "links": [
      [
        "Open HEC application form (PDF)",
        "https://www.hec.gov.pk/english/scholarshipsgrants/NBS/Documents/Application-Form.pdf"
      ],
      [
        "HEC downloads and guidelines",
        "https://www.hec.gov.pk/english/scholarshipsgrants/NBS/Pages/Downloads.aspx"
      ]
    ]
  },
  "mext-ug": {
    "description": "The 2027 undergraduate call in Pakistan is closed. This form is available for practice.",
    "links": [
      [
        "Open undergraduate form (2027 PDF)",
        "https://www.studyinjapan.go.jp/en/_mt/2026/04/2027_Application_Undergraduate.pdf"
      ]
    ]
  },
  "mext-research": {
    "description": "The 2027 research call in Pakistan is closed. The embassy also lists the required research plan.",
    "links": [
      [
        "Open research form (2027 PDF)",
        "https://www.studyinjapan.go.jp/en/_mt/2026/04/03-2027_Research_Application.pdf"
      ]
    ]
  },
  "erasmus": {
    "description": "Choose a specific joint master’s programme. Its consortium provides the application.",
    "links": [
      [
        "Find your programme",
        "https://erasmus-plus.ec.europa.eu/opportunities/individuals/students/erasmus-mundus-joint-masters"
      ]
    ]
  },
  "hungary": {
    "description": "The published 2026–27 Pakistan route used both portals. Check the call for your intake.",
    "links": [
      [
        "HEC application portal",
        "https://scholarship.hec.gov.pk/"
      ],
      [
        "Hungarian application portal",
        "https://apply.stipendiumhungaricum.hu/"
      ]
    ]
  },
  "daad": {
    "description": "Choose an EPOS course and follow its submission instructions.",
    "links": [
      [
        "Open EPOS form (Word)",
        "https://static.daad.de/media/daad_de/word-excel-nicht-barrierefrei/in-deutschland-studieren-forschen-lehren/daad_epos_application_form.docx"
      ]
    ]
  },
  "mitacs": {
    "description": "Select Pakistan and check the cohort details for this research internship.",
    "links": [
      [
        "Student application guide",
        "https://www.mitacs.ca/our-programs/globalink-research-internship-students/"
      ]
    ]
  }
};
function renderApplication(target, key) {
  const route = applicationRoutes[key];
  const program = programs[key];
  const links = route.links.map(([label,url]) => '<p><a href="' + esc(url) + '" target="_blank" rel="noopener noreferrer">' + esc(label) + ' ↗</a></p>').join('');
  const pdf = route.links.find(([,url]) => url.endsWith('.pdf'));
  const preview = pdf ? '<details><summary>Preview the blank form</summary><iframe loading="lazy" style="width:100%;height:60vh;border:0" title="Official application PDF" src="' + esc(pdf[1]) + '"></iframe></details>' : '';
  $(target).innerHTML = '<h3>' + esc(program.title) + ' · Official application</h3><p>' + esc(route.description) + '</p>' + links + '<p><a target="_blank" rel="noopener noreferrer" href="' + esc(program.url) + '">Provider instructions ↗</a></p>' + preview;
}
async function api(path,data){let r=await fetch('/api/'+path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({student,...data})});let j=await r.json();if(!r.ok)throw Error(j.error);return j}
function esc(x){return String(x||'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))}
function profile(){return Object.fromEntries(['name','university','degree','documents'].map(k=>[k,$(k).value.trim()]))}
async function refresh(){let s=await api('state',{});for(let k of ['name','university','degree','documents']) $(k).value=s.profile[k]||'';$('drafts').innerHTML=s.drafts.map((d,i)=>`<button data-index="${i}">${esc(d.title)} · ${esc(d.intake)}</button>`).join('');document.querySelectorAll('#drafts button').forEach(b=>b.onclick=()=>show(s.drafts[+b.dataset.index]));}
function show(d){current=d;renderApplication('draftApplication',d.program);$('empty').hidden=true;$('draft').hidden=false;$('draftTitle').textContent=d.title;$('draftMeta').textContent='Intake '+d.intake+' · '+(d.program==='mext-ug'&&d.intake==='2027'?'Archived example · practice':'Confirm this intake with the provider');$('mode').textContent=d.mode;$('question').textContent=d.question||'Review your documents against the official instructions.';$('sourceUrl').value=d.source||'';$('instructions').value=d.instructions||'';$('items').innerHTML=d.items.map((x,i)=>`<div class="item"><div><h4>${esc(x.title)}</h4><p>${d.instructions?'Passage from supplied instructions':'Preparation note'}: “${esc(x.passage)}”</p><label>Your answer<input data-answer="${i}" value="${esc(x.answer)}" placeholder="Add or correct your answer"></label></div><label>Status<select data-status="${i}"><option value="missing" ${x.status==='missing'?'selected':''}>Missing / check</option><option value="reusable" ${x.status==='reusable'?'selected':''}>Ready to reuse</option></select></label></div>`).join('')||'<p>No verified requirements yet. Provide official instructions and review them.</p>';document.querySelectorAll('[data-answer],[data-status]').forEach(el=>el.onchange=async()=>{let i=+(el.dataset.answer??el.dataset.status);current.items[i][el.dataset.answer!==undefined?'answer':'status']=el.value;await persist();$('message').textContent='Correction saved.'});$('checklist').scrollIntoView({behavior:'smooth',block:'start'})}
async function persist(){current.source=$('sourceUrl').value.trim()||programs[current.program].url;current.instructions=$('instructions').value;await api('save',{draft:current})}
function error(e){$('message').textContent=e.message;alert(e.message)}
$('sample').onclick=()=>{Object.assign($('name'),{value:'Ayesha Khan'});$('university').value='Example University';$('degree').value='BS Computer Science';$('documents').value='Academic transcripts';$('profileStatus').textContent='Fictional details loaded. Save the profile to continue.'};
$('saveProfile').onclick=async()=>{try{if(!profile().name)throw Error('Enter a name first.');await api('profile',{profile:profile()});$('profileStatus').textContent='Profile saved locally.'}catch(e){error(e)}};
$('prepare').onclick=async()=>{try{let d=await api('draft',{program:$('program').value,intake:$('intake').value});await refresh();show(d)}catch(e){error(e)}};
$('saveSource').onclick=async()=>{try{await persist();$('message').textContent='Instructions saved to this draft.'}catch(e){error(e)}};
$('fetch').onclick=async()=>{try{$('message').textContent='Fetching public source…';let r=await api('fetch',{url:$('sourceUrl').value});$('instructions').value=r.text;$('message').textContent='Source text loaded. Check it, then save.'}catch(e){error(e)}};
$('pdf').onchange=async e=>{try{let file=e.target.files[0];if(!file)return;let b=new Uint8Array(await file.arrayBuffer());let chunks=[];for(let i=0;i<b.length;i+=8192)chunks.push(String.fromCharCode(...b.slice(i,i+8192)));let r=await api('pdf',{base64:btoa(chunks.join(''))});$('instructions').value=r.text;$('message').textContent=r.text?'PDF text extracted. Check it, then save.':'No extractable text found. Paste the instructions instead.'}catch(e){error(e)}};
$('review').onclick=async()=>{try{await persist();$('message').textContent='Contacting Vertex AI…';let d=await api('review',{program:current.program,intake:current.intake,language:$('language').value});await refresh();show(d);$('message').textContent='Live Gemini review saved.'}catch(e){error(e)}};
(async()=>{programs=await (await fetch('/api/programs')).json();$('program').innerHTML=Object.entries(programs).map(([k,v])=>`<option value="${esc(k)}">${esc(v.title)}</option>`).join('');$('program').onchange=()=>renderApplication('selectionApplication',$('program').value);$('program').onchange();await refresh()})().catch(error);

// Run the guided example in its own local profile so it cannot change a student's drafts.
$('guidedDemo').onclick = async () => {
  const button = $('guidedDemo');
  const result = $('demoResult');
  button.disabled = true;
  result.textContent = 'Checking the sample requirements with Gemini…';
  try {
    const demoStudent = localStorage.formsaathiDemoStudent ||= crypto.randomUUID().replaceAll('-', '');
    const demo = (action, data) => api(action, {...data, student: demoStudent});
    await demo('profile', {profile: {name: 'Ayesha Khan', university: 'Example University',
      degree: 'BS Computer Science', documents: 'Academic transcript'}});
    const selection = {program: 'hec', intake: 'Fictional demo'};
    const draft = await demo('draft', selection);
    draft.instructions = 'Fictional practice instructions. Applicants must provide an academic transcript. Applicants must also provide a signed recommendation letter.';
    await demo('save', {draft});
    const reviewed = await demo('review', {...selection, language: 'English'});
    if (!reviewed.items.length) throw Error('Gemini returned no supported checklist items. Please try again.');
    result.innerHTML = '<h3>Ayesha’s checklist</h3>' + reviewed.items.map(item =>
      '<p><strong>' + esc(item.title) + '</strong> · ' +
      (item.status === 'reusable' ? 'Already in profile' : 'Still needed') + '</p>'
    ).join('') + '<small>Live Gemini review · fictional scholarship instructions</small>';
  } catch (error) {
    result.textContent = 'The live review could not finish. ' + error.message;
  } finally {
    button.disabled = false;
  }
};
