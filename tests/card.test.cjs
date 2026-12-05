// Behavioral card tests with a minimal DOM double; not a browser/HA frontend test.
const {readFileSync} = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
class Element {
  constructor(tag) { this.tag=tag; this.children=[]; this.events={}; this.attrs={}; this.style={}; }
  append(child) { this.children.push(child); child.parent=this; }
  querySelectorAll(selector) { return this.children.flatMap(child=>[...(selector.split(",").includes(child.tag)?[child]:[]),...child.querySelectorAll(selector)]); }
  querySelector(selector) { return this.querySelectorAll(selector)[0]; }
  replaceWith(node) { const i=this.parent.children.indexOf(this); this.parent.children[i]=node; node.parent=this.parent; }
  replaceChildren() { this.children=[]; }
  addEventListener(name,callback) { this.events[name]=callback; }
  setAttribute(name,value) { this.attrs[name]=value; }
  attachShadow() { return this.shadowRoot=new Element('shadow'); }
}
let Card;
const context={HTMLElement:Element,document:{createElement:tag=>new Element(tag)},
  customElements:{get:()=>undefined,define:(_,value)=>{Card=value;}},window:{},
  setInterval:()=>1,clearInterval:()=>{},setTimeout:()=>{},URL,Date,console};
vm.runInNewContext(readFileSync('custom_components/energy_cost_monitor/frontend/energy-cost-monitor-card.js','utf8'),context);
const nodes=(root,tag)=>[...(root.tag===tag?[root]:[]),...root.children.flatMap(n=>nodes(n,tag))];
const control=(card,tag,id)=>nodes(card.shadowRoot,tag).find(node=>node.id===id);
const edit=(card,id,value)=>{const input=control(card,"input",id);input.value=value;input.events.input();};
const data={start:0,end:900,sessions:[],comparison:null,latest_sample:null};
const profiles={active:null,versions:[]};
(async()=>{
  const rates2027 = context.regionalNetworkRates2027();
  assert.equal(rates2027.map(period=>period.power["1"]).join(), "2.26759,3.23942,2.91547");
  assert.equal(rates2027[0].from, "2027-01-01");
  assert.equal(rates2027[0].until, rates2027[1].from);
  assert.equal(rates2027[1].until, rates2027[2].from);
  assert.equal(rates2027[2].until, "2028-01-01");
  assert(rates2027.every(period=>period.calendar==="si_2027" && period.vat===null &&
    !period.confirmed && Object.values(period.agreed_kw).every(value=>value===null)));

  const card=new Card();card.setConfig({});card._connected=true;
  let calls=0;
  card._hass={callApi:async(method,action)=>{calls++;return action.includes('/view')?data:action.endsWith('/profiles')?profiles:[];}};
  await card._refresh();assert.equal(calls,4);assert.equal(card._data,data);

  const overview = new Card();
  overview._data = {
    ...data,
    intervals: [
      {energy_kwh:{import:2,export:0},complete:{import:true,export:true}},
      {energy_kwh:{import:0.5,export:null},complete:{import:false,export:false}},
    ],
    profile: {offer_names:{"legacy-2":"Named offer"}},
    comparison: {
      common_intervals:1,common_coverage:0.5,common_totals:{"legacy-1":'-2.00',"legacy-2":'3.00'},
      results:[
        {scenario:{identifier:'legacy-1'},total:null,known_net_subtotal:'10.00',coverage:0.5,
          intervals:[{reasons:['missing_contract','missing_import_price','missing_subscription','incomplete_export_energy']}]},
        {scenario:{identifier:'legacy-2'},total:'1.00',known_net_subtotal:'1.00',coverage:1,confirmed:true},
      ],
    },
    regional_bills:{"legacy-1":{total_gross:null,known_reference_gross:'7.00',components:{excise_net:null},missing:['excise_partial_period','regional_validity']}},
  };
  overview._render();
  const withClass = (tag, cls) => nodes(overview.shadowRoot,tag).filter(node=>node.className===cls);
  const values = () => withClass('strong','metric-value').map(node=>node.textContent);
  assert.deepEqual(values(),[overview._money('-2'),overview._number(2.5,'kWh'),overview._number(50,'%')]);
  assert.deepEqual(withClass('span','offer-value').map(node=>node.textContent),[overview._money('-2'),overview._money('3')]);
  const summaries = nodes(overview.shadowRoot,"summary");
  assert(nodes(summaries.find(node=>node.id==="ecm-supply-legacy-1-summary"),"strong").some(node=>node.textContent==="Offer 1"));
  assert(nodes(summaries.find(node=>node.id==="ecm-supply-legacy-2-summary"),"strong").some(node=>node.textContent==="Named offer"));
  assert(nodes(overview.shadowRoot,'small').some(node=>node.textContent==='+' + overview._money('5')));
  assert(nodes(overview.shadowRoot,'small').some(node=>node.textContent==='Partial meter readings'));
  assert(nodes(overview.shadowRoot,'small').some(node=>node.textContent==='Comparable intervals: 1 of 2'));
  assert(nodes(overview.shadowRoot,'small').some(node=>node.textContent==='Known subtotal including VAT'));
  const supplyGap = withClass('div', 'overview-gap')[0];
  assert.equal(nodes(supplyGap, 'small')[0].textContent, 'No valid contract for part of the period · Missing export readings');
  assert.equal(nodes(supplyGap, 'a')[0].href, '/config/integrations/integration/energy_cost_monitor');
  assert(nodes(overview.shadowRoot,'small').some(node=>node.textContent.includes('No regional rates for part of the period')));
  const regional = () => nodes(overview.shadowRoot,'details').find(node=>node.id==='ecm-regional-legacy-1');
  regional().open = true;
  overview._render();
  assert.equal(regional().open,true,'refresh preserves expanded estimate details');
  assert.equal(nodes(regional(),'dd')[0].textContent,'unknown');
  overview._data.comparison.common_totals = {"legacy-1":null,"legacy-2":null};
  overview._data.intervals = [{energy_kwh:{import:null},complete:{import:false}}];
  overview.hass = {language:'sl'};
  assert.deepEqual(values().slice(0,2),['neznano','neznano']);
  assert.deepEqual(withClass('span','offer-value').map(node=>node.textContent),["neznano","neznano"]);
  assert(nodes(overview.shadowRoot,'p').some(node=>node.textContent==='Ni skupnih intervalov z znano ceno'));

  const period = new Card();
  period._connected = true;
  let finishFirstView;
  const requestedDays = [];
  period._hass = {callApi:async (_,path)=>{
    if (!path.startsWith('energy_cost_monitor/view?')) return [];
    const url = new URL(path,'http://example.test/');
    const days = (Number(url.searchParams.get('end'))-Number(url.searchParams.get('start')))/86400;
    requestedDays.push(days);
    return days === 1 ? new Promise(resolve=>{finishFirstView=resolve;}) : {...data,start:days};
  }};
  const firstRefresh = period._refresh();
  period._render();
  await nodes(period.shadowRoot,'button').find(node=>node.id==='ecm-days-7').events.click();
  await nodes(period.shadowRoot,'button').find(node=>node.id==='ecm-days-30').events.click();
  finishFirstView({...data,start:1});
  await firstRefresh;
  assert.deepEqual(requestedDays,[1,30],'an in-flight response must refresh the latest selection');
  assert.equal(period._data.start,30);
  assert.equal(nodes(period.shadowRoot,'button').find(node=>node.id==='ecm-days-30').attrs['aria-pressed'],'true');

  const march = context.periodWindow("previous-month", "Europe/Ljubljana", Date.parse("2026-04-04T12:00Z"));
  assert.equal(march.start, Date.parse("2026-02-28T23:00Z") / 1000);
  assert.equal(march.end, Date.parse("2026-03-31T22:00Z") / 1000);
  const autumn = context.periodWindow({from:"2026-10-25",through:"2026-10-25"}, "Europe/Ljubljana", Date.parse("2026-11-02T12:00Z"));
  assert.equal(autumn.end - autumn.start, 25 * 3600);
  const early = context.periodWindow("month", "Europe/Ljubljana", Date.parse("2026-10-31T23:02Z"));
  assert.equal(early, null);

  const dates = new Card();
  dates._connected = true;
  let dateRequest, failView = false;
  dates._hass = {config:{time_zone:"Europe/Ljubljana"},callApi:async (_,path)=>{
    if (path.endsWith("/reports")) throw Error("unavailable");
    if (!path.includes("/view?")) return [];
    if (failView) throw Error("unavailable");
    const url = new URL(path, "http://example.test");
    dateRequest = {...data,start:Number(url.searchParams.get("start")),end:Number(url.searchParams.get("end"))};
    return dateRequest;
  }};
  dates._render();
  control(dates,"button","ecm-choose-dates").events.click();
  edit(dates,"ecm-period-from","2026-10-25");
  edit(dates,"ecm-period-through","2026-10-24");
  await control(dates,"button","ecm-show-period").events.click();
  assert.equal(dateRequest, undefined);
  edit(dates,"ecm-period-through","2026-10-25");
  await control(dates,"button","ecm-show-period").events.click();
  assert.equal(dateRequest.end - dateRequest.start, 25 * 3600);
  assert.equal(dates._data, dateRequest);
  assert.equal(dates._failedSections.join(), "Saved reports");
  const lastRefresh = dates._refreshedAt;
  failView = true;
  await control(dates,"button","ecm-days-7").events.click();
  assert.equal(dates._refreshedAt,lastRefresh);
  assert.equal(dates._data,dateRequest);
  dates._navigate("reports");
  assert.equal(control(dates,"button","ecm-freeze-report").disabled,true);

  for(const tab of ['pricing','settings','history','study']) {
    card._tab=tab;await card._poll();assert.equal(calls,4,'timer must preserve open forms');
  }
  card._tab='profiles';card._render();
  let editor=nodes(card.shadowRoot,'textarea')[0];editor.value='unfinished profile';editor.events.input();
  await card._refresh();assert.equal(calls,4,'refresh must not discard edits');
  card._render();assert.equal(nodes(card.shadowRoot,'textarea')[0].value,'unfinished profile');
  const discard=nodes(card.shadowRoot,'button').find(n=>n.textContent==='Discard draft');discard.events.click();assert.equal(card._draft,null);
  card._config.title='<img src=x onerror=alert(1)>';card._render();assert.equal(nodes(card.shadowRoot,'h2')[0].textContent,card._config.title);assert.equal(nodes(card.shadowRoot,'img').length,0);
  card._tab='overview';let release;
  card._hass.callApi=()=>new Promise(resolve=>{release=resolve;});
  // Use one deferred promise for all three API requests.
  const pending=new Promise(resolve=>{release=resolve;});card._hass.callApi=()=>pending;
  const refresh=card._refresh();card.disconnectedCallback();release([]);await refresh;
  assert.equal(card._data,data,'disconnected request must not replace state');
  const formCard=new Card();formCard._data=data;formCard._profiles=profiles;formCard._tab='pricing';formCard._render();
  formCard._hass={config:{time_zone:"Europe/Ljubljana"}};
  control(formCard,"button","ecm-add-offer").events.click();
  const advance=()=>control(formCard,"button","ecm-offer-next").events.click();
  await advance();
  assert.equal(formCard._offerDraft.step,0);
  edit(formCard,"ecm-offer-name","Example");
  edit(formCard,"ecm-offer-price","0,20");
  edit(formCard,"ecm-offer-fee","0");
  await advance();
  edit(formCard,"ecm-offer-from","2026-10-25");
  edit(formCard,"ecm-offer-last","2026-10-24");
  await advance();
  assert.equal(formCard._offerDraft.step,1);
  edit(formCard,"ecm-offer-last","2026-10-25");
  await advance();
  assert(nodes(formCard.shadowRoot,"dd").some(node=>node.textContent==="unknown"));
  let saved;
  const savedProfiles={active:'saved',versions:[]};
  formCard._hass={callApi:async(method,action,payload)=>{saved=payload.offer;return savedProfiles;}};
  await advance();
  assert.equal(saved.name,'Example');assert.equal(formCard._offerDraft,null);
  assert.equal(formCard._profiles,savedProfiles,'save response must update visible profile even when refresh is blocked');
  const version=saved.terms.scenario.versions[0];
  assert.equal(version.from,"2026-10-24T22:00:00.000Z");
  assert.equal(version.until,"2026-10-25T23:00:00.000Z");
  assert.equal(version.import[0].value,"0.20");
  assert.equal(version.export.length,0);
  assert.equal(version.subscription.value,"0");
  const profile={name:"Example profile",scenarios:[saved.terms.scenario],indexed_import:{},offer_names:{"offer-1":"Example"}};
  savedProfiles.versions.push({id:"saved",profile});
  formCard._render();
  control(formCard,"button","ecm-edit-offer-1").events.click();
  edit(formCard,"ecm-offer-name","Retained");
  await advance();
  await advance();
  formCard._hass.callApi=async()=>{throw Error('offline');};
  await advance();
  assert.equal(formCard._offerDraft.name,'Retained');
  assert.equal(profile.offer_names["offer-1"],"Example");
  formCard._hass.callApi=async(method,action,payload)=>{saved=payload.offer;return savedProfiles;};
  await advance();
  assert.equal(saved.base,"saved");
  assert.equal(saved.name,"Retained");
  assert(!Object.hasOwn(saved,"terms"),"rename does not resend pricing data");
  formCard._tab='study';formCard._study={state:'not_configured'};formCard._render();
  formCard._hass.callApi=async()=>({state:'warmup'});
  await nodes(formCard.shadowRoot,'button').find(n=>n.textContent==='Start study warm-up').events.click();
  assert.equal(formCard._study.state,'warmup');
  assert(nodes(formCard.shadowRoot,'p').some(n=>n.textContent==='Study state: Warm-up'));
  formCard._tab='sessions';formCard._data={...data,sessions:[{legacy:true,start:0,end:900,body:{kwh:1,charging_seconds:60,pause_seconds:10,partial:true}}]};formCard._render();
  assert(nodes(formCard.shadowRoot,'small').some(n=>n.textContent.includes('Archived legacy session')));
  formCard._tab='reports';formCard._reports=[{legacy:true,id:'invented',start:0,end:900}];formCard._render();
  assert(nodes(formCard.shadowRoot,'small').some(n=>n.textContent.includes('Archived report')));
  // Language selection, fallback, live drafts and safe interpolation.
  const localized=new Card();localized._data=data;localized._profiles={active:'example',versions:[{id:'example',profile}]};
  for(const [language,expected] of [[undefined,'Overview'],['en','Overview'],['de','Overview'],['sl','Pregled'],['sl-SI','Pregled']]) {
    localized.hass={locale:{language},callApi:async()=>{throw Error('unexpected request');}};
    localized._tab='overview';localized._render();
    assert(nodes(localized.shadowRoot,'button').some(n=>n.textContent===expected));
  }
  localized.hass={language:'sl'};assert.equal(localized._number(null),'neznano');
  assert.equal(localized._t('Missing translation'), 'Missing translation');
  assert.equal(localized._t`Version ${7}`,'Različica 7');
  for(const tab of ['overview','sessions','reports','profiles','pricing','settings','study','history']) {
    localized._tab=tab;localized.hass={language:'en'};localized._render();
    const english=nodes(localized.shadowRoot,'button').map(n=>n.textContent);
    localized.hass={language:'sl'};
    assert.notDeepEqual(nodes(localized.shadowRoot,'button').map(n=>n.textContent),english);
  }
  localized._tab='pricing';localized.hass={language:'en'};localized._render();
  control(localized,"button","ecm-edit-offer-1").events.click();
  edit(localized,"ecm-offer-name","Untranslated private name");
  localized._error='Invalid study settings.';
  localized.hass={language:'sl'};
  assert.equal(nodes(localized.shadowRoot,'input')[0].value,'Untranslated private name');
  assert.equal(localized._offerDraft.name,'Untranslated private name');
  assert(nodes(localized.shadowRoot,'p').some(n=>n.textContent==='Nastavitve študije niso veljavne.'));
  localized._tab='profiles';localized._render();
  const jsonEditor=nodes(localized.shadowRoot,'textarea')[0];jsonEditor.value='Unsaved JSON profile';jsonEditor.events.input();
  localized.hass={language:'en'};
  assert.equal(nodes(localized.shadowRoot,'textarea')[0].value,'Unsaved JSON profile');
  localized._tab='history';localized._render();
  const selected=nodes(localized.shadowRoot,'input').find(n=>n.type==='file');selected.files=[{name:'synthetic.sqlite3'}];
  localized.hass={language:'sl'};
  assert.equal(nodes(localized.shadowRoot,'input').find(n=>n.type==='file'),selected);
  localized._importResult={converted_role_intervals:2,profiles:1,reports:1,backup:'<img src=x>'};localized._render();
  assert(nodes(localized.shadowRoot,'p').some(n=>n.textContent.includes('2 merilnih zapisov, 1 profilov, 1 poročil')));
  assert.equal(nodes(localized.shadowRoot,'img').length,0);
  localized.hass={locale:{language:'en'},language:'sl'};
  assert.equal(localized._number(null),'unknown');
  assert.equal(localized._number(1234.5,'kWh'),'1,234.5 kWh');
  // Old regional profiles show the existing basis. Changing it saves the new basis.
  const billing = new Card();
  billing._data = data;
  billing._profiles = {active:'billing',versions:[{id:'billing',profile:{...profile,regional:[{
    energy:{},power:{},agreed_kw:{},excess_mode:'informative',
  }]}}]};
  billing.hass = {language:'en',callApi:async(method,action,payload)=>{
    saved = payload;
    return billing._profiles;
  }};
  billing._tab = 'settings';
  billing._render();
  const excise = nodes(billing.shadowRoot,'label').find(n=>n.textContent==='Excise basis');
  const basis = nodes(excise,'select')[0];
  assert.equal(nodes(basis,'option').find(n=>n.selected).value,'import');
  basis.value = 'net_import';
  basis.events.change();
  billing.hass = {language:'sl',callApi:billing._hass.callApi};
  const translatedExcise = nodes(billing.shadowRoot,'label').find(n=>n.textContent==='Osnova za trošarino');
  assert.equal(nodes(translatedExcise,'option').find(n=>n.selected).value,'net_import');
  await nodes(billing.shadowRoot,'button').find(n=>n.textContent==='Shrani EV in obračun').events.click();
  assert.equal(saved.regional[0].excise_basis,'net_import');
  const history = new Card();
  history._data = data;
  history._tab = 'history';
  history._importDraft = {id:'invented',sha256:'fixture',counts:{intervals:1,sessions:0},
    roles:['import'],metrics:['meter'],profiles:['fixture'],mapping:{import:'meter'},
    profile:'fixture',horizon:'2027-01-01',cutover:900,study_available:true,confirm:true};
  history._hass = {language:'en',callApi:async(method,action,payload)=>{
    saved = payload;
    return {study_resumed:true};
  }};
  const historyCheckbox = label => nodes(nodes(history.shadowRoot,'label').find(n=>n.textContent===label),'input')[0];
  const submitHistory = () => nodes(history.shadowRoot,'button').find(n=>n.textContent==='Import reviewed history');
  history._render();
  const resumeStudy = historyCheckbox('Continue the legacy study with its original report dates');
  assert.equal(resumeStudy.checked,false);
  resumeStudy.checked = true;
  resumeStudy.events.input();
  saved = undefined;
  await submitHistory().events.click();
  assert.equal(saved,undefined);
  const activateProfile = historyCheckbox('Activate converted supply profile after import');
  activateProfile.checked = true;
  activateProfile.events.input();
  await submitHistory().events.click();
  assert.equal(saved.resume_study,true);

  const invoice = new Card();
  const invoiceProfile = "e".repeat(64), invoiceId = "9".repeat(64);
  const invoiceReport = {month:"2026-11", offer_name:"Synthetic offer", profile_id:invoiceProfile, rows:[
    {key:"import_kwh", unit:"kWh", status:"complete", coverage:1, reasons:[], estimate:"100", invoice:"102", difference:"2"},
    {key:"supply_net", unit:"EUR", status:"partial", coverage:0.75, reasons:["missing_import_price"], estimate:"12", invoice:"16", difference:null},
  ]};
  const invoiceRequests = [];
  let storedInvoices = [];
  let invoiceCalls = 0;
  const invoiceApi = async (method, action, payload) => {
    invoiceCalls++;
    if (action.endsWith("/profiles")) return {active:invoiceProfile, versions:[
      {id:invoiceProfile, created:900, profile:{name:"Synthetic profile", scenarios:[{id:"example"}]}},
    ]};
    if (action.includes("/report?id=")) return invoiceReport;
    if (method === "GET") return storedInvoices;
    invoiceRequests.push(payload);
    if (payload.expected) storedInvoices = [{id:invoiceId, month:invoiceReport.month, offer_name:invoiceReport.offer_name}];
    return {id:invoiceId, report:invoiceReport};
  };
  invoice._hass = {language:"en",callApi:invoiceApi};
  invoice._tab = "reports";
  invoice._render();
  await control(invoice,"button","ecm-section-invoices").events.click();
  edit(invoice,"ecm-invoice-month","2026-11");
  edit(invoice,"ecm-invoice-import_kwh","102,000");
  await control(invoice,"button","ecm-invoice-preview").events.click();
  assert.equal(invoiceRequests[0].profile_id,invoiceProfile);
  assert.equal(invoiceRequests[0].offer_id,"example");
  assert.equal(invoiceRequests[0].amounts.import_kwh,"102,000");
  assert.equal(nodes(invoice.shadowRoot,"td").at(-2).textContent,"—");
  assert(nodes(invoice.shadowRoot,"small").some(node=>node.textContent==="Missing import prices"));
  const beforeInvoicePoll = invoiceCalls;
  await invoice._poll();
  assert.equal(invoiceCalls,beforeInvoicePoll);
  invoice.hass = {language:"sl",callApi:invoiceApi};
  assert.equal(control(invoice,"input","ecm-invoice-import_kwh").value,"102,000");
  assert.equal(control(invoice,"button","ecm-invoice-save").textContent,"Shrani primerjavo");
  edit(invoice,"ecm-invoice-supply_net","16,00");
  assert.equal(control(invoice,"button","ecm-invoice-save"),undefined);
  await control(invoice,"button","ecm-invoice-preview").events.click();
  await control(invoice,"button","ecm-invoice-save").events.click();
  assert.equal(invoiceRequests.at(-1).expected,invoiceId);
  assert.equal(invoiceRequests.at(-1).amounts.supply_net,"16,00");
  assert.equal(nodes(invoice.shadowRoot,"table").length,1);
  await control(invoice,"button","ecm-invoice-open-"+invoiceId).events.click();
  assert.equal(nodes(invoice.shadowRoot,"table").length,0);
  await control(invoice,"button","ecm-invoice-open-"+invoiceId).events.click();
  assert.equal(nodes(invoice.shadowRoot,"table").length,1);

  // Native config forms already use English source strings with matching translations.
  const base=JSON.parse(readFileSync('custom_components/energy_cost_monitor/strings.json','utf8'));
  const en=JSON.parse(readFileSync('custom_components/energy_cost_monitor/translations/en.json','utf8'));
  const sl=JSON.parse(readFileSync('custom_components/energy_cost_monitor/translations/sl.json','utf8'));
  const paths=(value,prefix='')=>Object.entries(value).flatMap(([key,item])=>typeof item==='object'?paths(item,prefix+key+'.'):[prefix+key]).sort();
  assert.deepEqual(base,en);assert.deepEqual(paths(en),paths(sl));
  console.log('Card behavior: PASS (overview, period selection, invoice comparison, English/Slovenian, draft/file retention)');
})().catch(error=>{console.error(error);process.exitCode=1;});
