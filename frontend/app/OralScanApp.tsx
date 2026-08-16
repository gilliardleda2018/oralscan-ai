"use client";

import Image from "next/image";
import { FormEvent, useEffect, useState } from "react";

const API_BASE = (process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000").replace(/\/$/, "");
const steps = ["Consentimento", "Dados clínicos", "Fotografia", "Revisão"];

type Role = "collector" | "specialist" | "researcher" | "administrator";
type Category = "avaliacao_prioritaria" | "baixa_suspeicao" | "inconclusivo";
type FormDataState = {
  age: string; sex: string; immunosuppression: boolean; previousCancer: boolean;
  location: string; duration: string; pain: boolean; bleeding: boolean;
  induration: boolean; growth: boolean; speechChange: boolean;
  swallowingDifficulty: boolean; neckNodule: boolean; smoking: string;
  packYears: string; alcohol: string; sunExposure: boolean;
};
type TriageResult = {
  case_id: string; category: Category; scores: { clinical: number | null; visual: number | null; combined: number | null };
  image_quality: { is_acceptable: boolean; reasons: string[]; recapture_instruction?: string };
  contributing_factors: string[]; limitations: string[]; recommended_action: string;
};
type QueueItem = {
  case_id: string; created_at: string; status: string; category: Category;
  score: number | null; contributing_factors: string[]; image_quality_acceptable: boolean;
};
type QueueResponse = { items: QueueItem[]; total: number };
type CaseDetail = {
  id: string; created_at: string; status: string; consent_version: string;
  images: { id: string; quality: { is_acceptable: boolean; recapture_instruction?: string } }[];
  predictions: { category: Category; scores: { clinical: number | null; visual: number | null; combined: number | null }; contributing_factors: string[]; decision_basis: string }[];
};

const initialForm: FormDataState = {
  age: "", sex: "nao_informado", immunosuppression: false, previousCancer: false,
  location: "nao_informada", duration: "", pain: false, bleeding: false,
  induration: false, growth: false, speechChange: false, swallowingDifficulty: false,
  neckNodule: false, smoking: "nao_informado", packYears: "",
  alcohol: "nao_informado", sunExposure: false,
};

const categoryCopy: Record<Category, { label: string; short: string }> = {
  avaliacao_prioritaria: { label: "Avaliação profissional prioritária", short: "Prioritário" },
  baixa_suspeicao: { label: "Avaliação conforme fluxo do serviço", short: "Fluxo regular" },
  inconclusivo: { label: "Coleta inconclusiva — revisar dados", short: "Inconclusivo" },
};

async function api(path: string, init: RequestInit = {}) {
  const response = await fetch(`${API_BASE}${path}`, init);
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(body?.detail ?? `Falha na comunicação (${response.status}).`);
  }
  return response;
}

export function OralScanApp() {
  const [token, setToken] = useState("");
  const [role, setRole] = useState<Role | null>(null);
  const [authError, setAuthError] = useState("");
  const [authBusy, setAuthBusy] = useState(false);

  async function login(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setAuthBusy(true); setAuthError("");
    const values = new FormData(event.currentTarget);
    const body = new URLSearchParams({
      username: String(values.get("username") ?? ""),
      password: String(values.get("password") ?? ""),
    });
    try {
      const response = await api("/api/v1/auth/token", {
        method: "POST", headers: { "Content-Type": "application/x-www-form-urlencoded" }, body,
      });
      const data = await response.json();
      setToken(data.access_token); setRole(data.role);
    } catch (error) { setAuthError(error instanceof Error ? error.message : "Acesso negado."); }
    finally { setAuthBusy(false); }
  }

  if (!token || !role) return <Login onSubmit={login} error={authError} busy={authBusy} />;
  const logout = () => { setToken(""); setRole(null); };
  if (role === "collector") return <Collector token={token} onLogout={logout} />;
  if (role === "specialist" || role === "administrator") {
    return <SpecialistQueue token={token} role={role} onLogout={logout} />;
  }
  return (
    <Shell role="Pesquisador" onLogout={logout}>
      <section className="empty-state"><span className="eyebrow">Acesso de pesquisa</span>
        <h1>Consulta protegida</h1><p>A fila assistencial é reservada ao especialista. Use a API auditada para análises autorizadas.</p>
      </section>
    </Shell>
  );
}

function Login({ onSubmit, error, busy }: { onSubmit: (e: FormEvent<HTMLFormElement>) => void; error: string; busy: boolean }) {
  return <main className="login-page">
    <section className="login-brand"><div className="brand-mark">OS</div><p className="eyebrow">Ambiente de pesquisa</p>
      <h1>Coleta cuidadosa.<br />Decisões mais organizadas.</h1>
      <p className="login-lead">Um fluxo protegido para registrar achados orais e apoiar a priorização de avaliação profissional.</p>
      <div className="safety-note"><strong>Importante</strong><span>O OralScan AI não diagnostica câncer e não recomenda tratamento.</span></div>
    </section>
    <section className="login-panel"><form className="login-card" onSubmit={onSubmit}>
      <p className="eyebrow">Acesso autorizado</p><h2>Entrar no OralScan</h2><p>Use a conta fornecida pela coordenação da pesquisa.</p>
      <label>Usuário<input name="username" autoComplete="username" required /></label>
      <label>Senha<input name="password" type="password" autoComplete="current-password" required /></label>
      {error && <p className="form-error" role="alert">{error}</p>}
      <button className="button primary wide" disabled={busy}>{busy ? "Verificando…" : "Entrar com segurança"}</button>
      <small>Credenciais e dados clínicos não são mantidos neste navegador.</small>
    </form></section>
  </main>;
}

function Shell({ children, role, onLogout }: { children: React.ReactNode; role: string; onLogout: () => void }) {
  return <main className="app-shell"><header className="topbar"><div className="brand"><span className="brand-mark small">OS</span><span>OralScan <b>AI</b></span></div>
    <div className="account"><span className="role-pill">{role}</span><button className="text-button" onClick={onLogout}>Sair</button></div>
  </header>{children}<footer><strong>OralScan AI</strong><span>Sistema experimental de apoio à pesquisa · Não diagnóstico</span></footer></main>;
}

function Collector({ token, onLogout }: { token: string; onLogout: () => void }) {
  const [step, setStep] = useState(0); const [consented, setConsented] = useState(false);
  const [form, setForm] = useState(initialForm); const [image, setImage] = useState<File | null>(null);
  const [preview, setPreview] = useState(""); const [result, setResult] = useState<TriageResult | null>(null);
  const [busy, setBusy] = useState(false); const [error, setError] = useState("");
  const update = (key: keyof FormDataState, value: string | boolean) => setForm(current => ({ ...current, [key]: value }));
  function chooseImage(file: File | null) { setImage(file); setPreview(""); if (file) { const reader = new FileReader(); reader.onload = () => setPreview(String(reader.result)); reader.readAsDataURL(file); } }
  function next() { setError(""); if (step === 0 && !consented) return setError("Confirme o consentimento para continuar."); if (step === 1 && (!form.age || form.location === "nao_informada")) return setError("Informe idade e localização da lesão."); if (step === 2 && !image) return setError("Capture ou selecione uma fotografia."); setStep(value => Math.min(3, value + 1)); }
  async function submit() {
    if (!image) return; setBusy(true); setError("");
    const payload = { patient: { age: Number(form.age), sex: form.sex, immunosuppression: form.immunosuppression, previous_head_neck_cancer: form.previousCancer }, lesion: { location: form.location, duration_days: form.duration ? Number(form.duration) : null, pain: form.pain, bleeding: form.bleeding, induration: form.induration, growth: form.growth, speech_change: form.speechChange, swallowing_difficulty: form.swallowingDifficulty, neck_nodule: form.neckNodule }, risk_factors: { smoking_status: form.smoking, pack_years: form.packYears ? Number(form.packYears) : null, alcohol_use: form.alcohol, occupational_sun_exposure: form.sunExposure } };
    const body = new FormData(); body.set("payload", JSON.stringify(payload)); body.set("consent_version", "research-ui-1"); body.set("image", image);
    try { const response = await api("/api/v1/triage", { method: "POST", headers: { Authorization: `Bearer ${token}` }, body }); setResult(await response.json()); }
    catch (reason) { setError(reason instanceof Error ? reason.message : "Não foi possível enviar."); }
    finally { setBusy(false); }
  }
  function restart() { setStep(0); setConsented(false); setForm(initialForm); setImage(null); setPreview(""); setResult(null); }
  if (result) return <Shell role="Coletor" onLogout={onLogout}><Result result={result} onRestart={restart} /></Shell>;
  return <Shell role="Coletor" onLogout={onLogout}><div className="workspace"><aside className="wizard-aside"><p className="eyebrow">Nova coleta</p><h1>Registro de lesão oral</h1><p>Preencha uma etapa por vez. Você poderá revisar tudo antes do envio.</p><ol>{steps.map((label, index) => <li key={label} className={index === step ? "active" : index < step ? "done" : ""}><span>{index < step ? "✓" : index + 1}</span>{label}</li>)}</ol></aside>
    <section className="wizard-card"><div className="mobile-progress"><span>Etapa {step + 1} de 4</span><b>{steps[step]}</b><div><i style={{ width: `${(step + 1) * 25}%` }} /></div></div>
      {step === 0 && <Consent checked={consented} onChange={setConsented} />}
      {step === 1 && <Clinical form={form} update={update} />}
      {step === 2 && <Capture image={image} preview={preview} onChange={chooseImage} />}
      {step === 3 && <Review form={form} image={image} preview={preview} onEdit={setStep} />}
      {error && <p className="form-error" role="alert">{error}</p>}
      <div className="wizard-actions">{step > 0 && <button className="button secondary" onClick={() => setStep(step - 1)}>Voltar</button>}<span />
        {step < 3 ? <button className="button primary" onClick={next}>Continuar</button> : <button className="button primary" onClick={submit} disabled={busy}>{busy ? "Enviando…" : "Confirmar e enviar"}</button>}
      </div></section></div></Shell>;
}

function Consent({ checked, onChange }: { checked: boolean; onChange: (v: boolean) => void }) {
  return <div className="step-content"><span className="eyebrow">Consentimento informado</span><h2>Antes de começar</h2><p className="section-lead">Explique ao participante como os dados serão usados e confirme a autorização.</p>
    <div className="consent-box"><h3>Participação na pesquisa</h3><p>Dados clínicos pseudonimizados e fotografias da cavidade oral serão usados exclusivamente para pesquisa, conforme protocolo aprovado. A participação é voluntária e pode ser interrompida conforme as regras do estudo.</p><ul><li>O sistema produz apenas uma estimativa experimental de prioridade.</li><li>Não há diagnóstico nem indicação de tratamento.</li><li>A avaliação por profissional de saúde continua necessária.</li></ul></div>
    <label className="confirm-card"><input type="checkbox" checked={checked} onChange={e => onChange(e.target.checked)} /><span><strong>Confirmo que o consentimento foi apresentado e aceito.</strong><small>Versão do consentimento: research-ui-1</small></span></label></div>;
}

function Clinical({ form, update }: { form: FormDataState; update: (k: keyof FormDataState, v: string | boolean) => void }) {
  const checks: [keyof FormDataState, string][] = [["pain","Dor"],["bleeding","Sangramento"],["induration","Endurecimento"],["growth","Crescimento percebido"],["speechChange","Alteração da fala"],["swallowingDifficulty","Dificuldade para engolir"],["neckNodule","Nódulo no pescoço"]];
  return <div className="step-content"><span className="eyebrow">Dados clínicos</span><h2>Características do participante e da lesão</h2><p className="section-lead">Registre somente informações previstas no protocolo. Não inclua nome, CPF ou contato.</p>
    <fieldset><legend>Participante</legend><div className="form-grid"><label>Idade<input type="number" min="0" max="120" value={form.age} onChange={e => update("age", e.target.value)} required /></label><label>Sexo<select value={form.sex} onChange={e => update("sex", e.target.value)}><option value="nao_informado">Não informado</option><option value="feminino">Feminino</option><option value="masculino">Masculino</option><option value="outro">Outro</option></select></label></div><div className="check-grid"><Check label="Imunossupressão" checked={form.immunosuppression} onChange={v => update("immunosuppression", v)} /><Check label="Câncer prévio de cabeça/pescoço" checked={form.previousCancer} onChange={v => update("previousCancer", v)} /></div></fieldset>
    <fieldset><legend>Lesão</legend><div className="form-grid"><label>Localização<select value={form.location} onChange={e => update("location", e.target.value)}><option value="nao_informada">Selecione</option><option value="borda_lateral_lingua">Borda lateral da língua</option><option value="ventre_lingua">Ventre da língua</option><option value="dorso_lingua">Dorso da língua</option><option value="assoalho_boca">Assoalho da boca</option><option value="mucosa_jugal">Mucosa jugal</option><option value="gengiva">Gengiva</option><option value="palato">Palato</option><option value="labio">Lábio</option><option value="outra">Outra</option></select></label><label>Duração aproximada (dias)<input type="number" min="0" max="3650" value={form.duration} onChange={e => update("duration", e.target.value)} /></label></div><div className="check-grid">{checks.map(([key,label]) => <Check key={key} label={label} checked={Boolean(form[key])} onChange={v => update(key,v)} />)}</div></fieldset>
    <fieldset><legend>Fatores de risco</legend><div className="form-grid three"><label>Tabagismo<select value={form.smoking} onChange={e => update("smoking",e.target.value)}><option value="nao_informado">Não informado</option><option value="nunca">Nunca</option><option value="anterior">Anterior</option><option value="atual">Atual</option></select></label><label>Carga tabágica (maços/ano)<input type="number" min="0" max="300" value={form.packYears} onChange={e => update("packYears",e.target.value)} /></label><label>Uso de álcool<select value={form.alcohol} onChange={e => update("alcohol",e.target.value)}><option value="nao_informado">Não informado</option><option value="nenhum">Nenhum</option><option value="ocasional">Ocasional</option><option value="frequente">Frequente</option></select></label></div><Check label="Exposição solar ocupacional" checked={form.sunExposure} onChange={v => update("sunExposure",v)} /></fieldset></div>;
}

function Check({ label, checked, onChange }: { label: string; checked: boolean; onChange: (v:boolean) => void }) { return <label className="check"><input type="checkbox" checked={checked} onChange={e => onChange(e.target.checked)} /><span>{label}</span></label>; }

function Capture({ image, preview, onChange }: { image: File | null; preview: string; onChange: (file: File | null) => void }) {
  return <div className="step-content"><span className="eyebrow">Fotografia guiada</span><h2>Centralize a lesão com boa iluminação</h2><p className="section-lead">Use a câmera traseira. Evite zoom digital, sombras e reflexos intensos.</p><div className="capture-layout"><div className={`capture-frame ${preview ? "has-image" : ""}`}>{preview ? <Image src={preview} alt="Prévia da fotografia selecionada" fill sizes="(max-width: 900px) 100vw, 55vw" unoptimized /> : <div className="capture-placeholder"><span>+</span><strong>Fotografia da lesão</strong><small>JPG ou PNG · até 8 MB</small></div>}<i className="corner a"/><i className="corner b"/><i className="corner c"/><i className="corner d"/></div><div className="capture-guide"><h3>Antes de capturar</h3><ol><li><span>1</span>Limpe a lente e ilumine a cavidade oral.</li><li><span>2</span>Aproxime sem perder o foco.</li><li><span>3</span>Mantenha a lesão inteira no quadro.</li></ol><label className="button primary file-button">{image ? "Trocar fotografia" : "Abrir câmera"}<input type="file" accept="image/jpeg,image/png" capture="environment" onChange={e => onChange(e.target.files?.[0] ?? null)} /></label>{image && <p className="file-name">✓ {image.name}</p>}</div></div></div>;
}

function Review({ form, image, preview, onEdit }: { form: FormDataState; image: File | null; preview: string; onEdit: (step:number)=>void }) {
  return <div className="step-content"><span className="eyebrow">Revisão final</span><h2>Confira antes de enviar</h2><p className="section-lead">Após o envio, o caso entra na fila protegida de avaliação.</p><div className="review-grid"><article><div><h3>Consentimento</h3><button onClick={()=>onEdit(0)}>Editar</button></div><p>Confirmado · research-ui-1</p></article><article><div><h3>Dados clínicos</h3><button onClick={()=>onEdit(1)}>Editar</button></div><dl><dt>Idade</dt><dd>{form.age} anos</dd><dt>Localização</dt><dd>{form.location.replaceAll("_"," ")}</dd><dt>Duração</dt><dd>{form.duration || "Não informada"} dias</dd></dl></article><article className="photo-review"><div><h3>Fotografia</h3><button onClick={()=>onEdit(2)}>Editar</button></div>{preview && <Image src={preview} width={640} height={480} unoptimized alt="Fotografia pronta para envio" />}<p>{image?.name}</p></article></div><div className="safety-banner"><strong>Ao enviar</strong><span>Você confirma que não inseriu identificadores diretos e que a saída será usada apenas como apoio experimental à priorização.</span></div></div>;
}

function Result({ result, onRestart }: { result: TriageResult; onRestart: () => void }) {
  const copy = categoryCopy[result.category]; const score = result.scores.combined ?? result.scores.clinical;
  return <section className="result-page"><div className={`result-hero ${result.category}`}><span className="eyebrow">Coleta registrada</span><div className="result-check">✓</div><h1>{copy.label}</h1><p>{result.recommended_action}</p><span className="case-code">Caso {result.case_id.slice(0,8).toUpperCase()}</span></div><div className="result-content"><div className="result-main"><div className="non-diagnostic"><strong>Esta saída não é um diagnóstico.</strong><p>Ela organiza a prioridade de avaliação. A decisão clínica pertence ao profissional responsável.</p></div><h2>Resumo da análise experimental</h2>{score !== null && <div className="score-row"><span>Estimativa do modelo</span><b>{Math.round(score*100)}%</b><div><i style={{width:`${score*100}%`}}/></div></div>}<h3>Fatores considerados</h3><ul className="factor-list">{result.contributing_factors.length ? result.contributing_factors.map(item=><li key={item}>{item.replaceAll("_"," ")}</li>) : <li>Nenhum fator adicional sinalizado.</li>}</ul>{!result.image_quality.is_acceptable && <div className="recapture"><strong>Fotografia precisa ser revista</strong><p>{result.image_quality.recapture_instruction}</p></div>}</div><aside className="next-step"><p className="eyebrow">Próximo passo</p><h3>Encaminhe conforme o protocolo</h3><p>Registre o caso no fluxo assistencial definido pela instituição. Não comunique o percentual como risco individual de doença.</p><button className="button primary wide" onClick={onRestart}>Iniciar nova coleta</button></aside></div></section>;
}

function SpecialistQueue({ token, role, onLogout }: { token: string; role: Role; onLogout: () => void }) {
  const [queue,setQueue]=useState<QueueResponse>({items:[],total:0}); const [filter,setFilter]=useState(""); const [busy,setBusy]=useState(true); const [error,setError]=useState("");
  const [detail,setDetail]=useState<CaseDetail|null>(null); const [detailBusy,setDetailBusy]=useState(false);
  useEffect(()=>{let active=true;const query=filter?`?category=${filter}`:"";api(`/api/v1/specialist/queue${query}`,{headers:{Authorization:`Bearer ${token}`}}).then(response=>response.json()).then(data=>{if(active){setQueue(data);setError("");}}).catch(reason=>{if(active)setError(reason instanceof Error?reason.message:"Falha ao carregar.");}).finally(()=>{if(active)setBusy(false);});return()=>{active=false;};},[filter,token]);
  const changeFilter=(value:string)=>{setBusy(true);setFilter(value);};
  async function openCase(caseId:string){setDetailBusy(true);setError("");try{const response=await api(`/api/v1/cases/${caseId}`,{headers:{Authorization:`Bearer ${token}`}});setDetail(await response.json());}catch(reason){setError(reason instanceof Error?reason.message:"Falha ao abrir o caso.");}finally{setDetailBusy(false);}}
  return <Shell role={role === "administrator" ? "Administrador" : "Especialista"} onLogout={onLogout}><section className="queue-page"><header className="queue-heading"><div><span className="eyebrow">Fila protegida</span><h1>Casos para avaliação</h1><p>Ordenados por prioridade experimental e escore disponível.</p></div><div className="queue-total"><b>{queue.total}</b><span>casos na visualização</span></div></header><nav className="filters" aria-label="Filtrar fila">{[["","Todos"],["avaliacao_prioritaria","Prioritários"],["inconclusivo","Inconclusivos"],["baixa_suspeicao","Fluxo regular"]].map(([value,label])=><button key={value} className={filter===value?"active":""} onClick={()=>changeFilter(value)}>{label}</button>)}</nav>{error&&<p className="form-error">{error}</p>}{busy?<div className="loading-list"><i/><i/><i/></div>:queue.items.length===0?<div className="empty-state"><h2>Nenhum caso nesta categoria</h2><p>A fila será atualizada quando novas coletas forem enviadas.</p></div>:<div className="queue-list">{queue.items.map((item,index)=><article className="queue-item" key={item.case_id}><div className="queue-index">{String(index+1).padStart(2,"0")}</div><div className="queue-core"><div><span className={`status ${item.category}`}>{categoryCopy[item.category].short}</span><time>{new Date(item.created_at).toLocaleString("pt-BR")}</time></div><h2>Caso {item.case_id.slice(0,8).toUpperCase()}</h2><p>{item.contributing_factors.slice(0,3).map(value=>value.replaceAll("_"," ")).join(" · ") || "Sem fatores adicionais sinalizados"}</p></div><div className="queue-quality"><span>Imagem</span><b>{item.image_quality_acceptable?"Adequada":"Revisar"}</b></div><div className="queue-score"><span>Escore</span><b>{item.score===null?"—":`${Math.round(item.score*100)}%`}</b></div><button className="queue-open" onClick={()=>void openCase(item.case_id)} disabled={detailBusy}>Abrir</button></article>)}</div>}</section>{detail&&<CaseDrawer detail={detail} token={token} onClose={()=>setDetail(null)}/>}</Shell>;
}

function CaseDrawer({detail,token,onClose}:{detail:CaseDetail;token:string;onClose:()=>void}){
  const [imageUrl,setImageUrl]=useState(""); const prediction=detail.predictions.at(-1);
  async function showImage(){const image=detail.images[0];if(!image)return;const response=await api(`/api/v1/cases/${detail.id}/images/${image.id}/access-url`,{method:"POST",headers:{Authorization:`Bearer ${token}`}});const data=await response.json();setImageUrl(`${API_BASE}${data.url}`);}
  return <div className="drawer-backdrop" role="presentation" onMouseDown={event=>{if(event.target===event.currentTarget)onClose();}}><aside className="case-drawer" role="dialog" aria-modal="true" aria-labelledby="case-title"><header><div><span className="eyebrow">Revisão protegida</span><h2 id="case-title">Caso {detail.id.slice(0,8).toUpperCase()}</h2></div><button className="drawer-close" onClick={onClose} aria-label="Fechar detalhes">×</button></header>{prediction&&<><span className={`status ${prediction.category}`}>{categoryCopy[prediction.category].label}</span><div className="drawer-scores"><div><span>Clínico</span><b>{prediction.scores.clinical===null?"—":`${Math.round(prediction.scores.clinical*100)}%`}</b></div><div><span>Visual</span><b>{prediction.scores.visual===null?"—":`${Math.round(prediction.scores.visual*100)}%`}</b></div><div><span>Combinado</span><b>{prediction.scores.combined===null?"—":`${Math.round(prediction.scores.combined*100)}%`}</b></div></div><h3>Fatores registrados</h3><ul className="factor-list">{prediction.contributing_factors.map(value=><li key={value}>{value.replaceAll("_"," ")}</li>)}</ul></>}{imageUrl?<Image src={imageUrl} width={900} height={675} unoptimized alt="Fotografia privada do caso" className="drawer-image"/>:<button className="button secondary wide" onClick={()=>void showImage()} disabled={!detail.images.length}>Visualizar fotografia temporariamente</button>}<div className="non-diagnostic"><strong>Apoio experimental</strong><p>Revise os dados e a imagem de forma independente. Esta priorização não confirma diagnóstico.</p></div></aside></div>;
}
