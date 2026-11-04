import { useState, useEffect, useRef } from "react";
import axios from "axios";
import "./App.css";

const API = "http://localhost:8000";
const CITIES = ["","Casablanca","Rabat","Marrakech","Tanger","Fès","Agadir","Meknès","Oujda","Kénitra"];
const CONTRACTS = ["","CDI","CDD","Stage","Freelance","Temps plein","Temps partiel"];
const EXPERIENCES = ["","Débutant","Junior","Intermédiaire","Senior","Expert"];
const EMPTY_FORM = {job_title:"",skills:"",experience:"",education:"",city:"",contract:"",keywords:"",top_n:10};

const api = (token) => axios.create({
  baseURL: API,
  headers: token ? { Authorization: `Bearer ${token}` } : {}
});

const favKey   = (id) => `ji_fav_${id}`;
const photoKey = (id) => `ji_photo_${id}`;

/* ── SVG Icons ── */
const Ic = {
  building: <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><rect x="3" y="3" width="18" height="18" rx="2"/><path d="M9 3v18M15 3v18M3 9h18M3 15h18"/></svg>,
  pin:      <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/></svg>,
  contract: <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/></svg>,
  heart:    (f) => <svg width="18" height="18" viewBox="0 0 24 24" fill={f?"currentColor":"none"} stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"/></svg>,
  search:   <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>,
  bookmark: <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M19 21l-7-5-7 5V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"/></svg>,
  profile:  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><circle cx="12" cy="8" r="4"/><path d="M4 20c0-4 3.6-7 8-7s8 3 8 7"/></svg>,
  logout:   <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><polyline points="16 17 21 12 16 7"/><line x1="21" y1="12" x2="9" y2="12"/></svg>,
  arrow:    <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/></svg>,
  chevDown: <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><polyline points="6 9 12 15 18 9"/></svg>,
  chevUp:   <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><polyline points="18 15 12 9 6 15"/></svg>,
  camera:   <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z"/><circle cx="12" cy="13" r="4"/></svg>,
  save:     <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M19 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11l5 5v11a2 2 0 0 1-2 2z"/><polyline points="17 21 17 13 7 13 7 21"/><polyline points="7 3 7 8 15 8"/></svg>,
  check:    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><polyline points="20 6 9 17 4 12"/></svg>,
  clock:    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>,
  spark:    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>,
};

function LogoJi({ size = 44 }) {
  const fs = Math.round(size * 0.43);
  return (
    <div className="logo-ji-box" style={{width:size,height:size,borderRadius:Math.round(size*0.22)}}>
      <span className="lj" style={{fontSize:fs}}>J</span>
      <span className="li" style={{fontSize:fs}}>i</span>
      <svg className="logo-arrow-svg" width="10" height="10" viewBox="0 0 10 10">
        <line x1="2" y1="8" x2="8" y2="2" stroke="#f5c518" strokeWidth="1.5" strokeLinecap="round"/>
        <polyline points="4,2 8,2 8,6" fill="none" stroke="#f5c518" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"/>
      </svg>
    </div>
  );
}

function Avatar({ photo, name, size = 36 }) {
  const initials = name ? name.split(" ").map(w=>w[0]).join("").slice(0,2).toUpperCase() : "?";
  return photo
    ? <img src={photo} alt={name} className="avatar-img" style={{width:size,height:size,borderRadius:"50%",objectFit:"cover",border:"2px solid var(--gold)"}}/>
    : <div className="avatar-initials" style={{width:size,height:size,fontSize:Math.round(size*0.35)}}>{initials}</div>;
}

function ScoreRing({ score }) {
  const pct = Math.round(score * 100);
  const color = pct >= 60 ? "#f5c518" : pct >= 30 ? "#d4a800" : "#6c757d";
  return (
    <div className="score-badge">
      <svg viewBox="0 0 36 36" width="54" height="54">
        <circle cx="18" cy="18" r="15.9" fill="none" stroke="#2d3452" strokeWidth="3"/>
        <circle cx="18" cy="18" r="15.9" fill="none" stroke={color} strokeWidth="3"
          strokeDasharray={`${pct} 100`} strokeLinecap="round"
          transform="rotate(-90 18 18)" style={{transition:"stroke-dasharray 0.6s"}}/>
      </svg>
      <span className="score-num" style={{color}}>{pct}%</span>
    </div>
  );
}

function JobCard({ job, index, favorites, toggleFavorite }) {
  const [open, setOpen] = useState(false);
  const isFav = favorites.some(f => f.job_id === job.job_id);
  return (
    <div className="job-card" style={{animationDelay:`${index*40}ms`}}>
      <div className="jc-header">
        <div className="jc-info">
          <h3 className="jc-title">{job.job_title || "Poste non défini"}</h3>
          <div className="jc-meta">
            {job.company  && <span className="meta-item">{Ic.building}{job.company}</span>}
            {job.city     && <span className="meta-item">{Ic.pin}{job.city}</span>}
            {job.contract && <span className="meta-item">{Ic.contract}{job.contract}</span>}
            {job.source   && <span className="source-pill">{job.source}</span>}
          </div>
        </div>
        <div className="jc-actions">
          <button className={`btn-fav ${isFav?"active":""}`} onClick={()=>toggleFavorite(job)}>
            {Ic.heart(isFav)}
          </button>
          {job.score !== undefined && <ScoreRing score={job.score}/>}
        </div>
      </div>
      {job.skills && (
        <div className="skills-row">
          {job.skills.split(",").slice(0,6).map((s,i)=>(
            <span key={i} className="skill-tag">{s.trim()}</span>
          ))}
        </div>
      )}
      <div className="jc-footer">
        <button className="btn-ghost" onClick={()=>setOpen(!open)}>
          {open ? Ic.chevUp : Ic.chevDown} {open?"Réduire":"Détails"}
        </button>
        {job.url && <a href={job.url} target="_blank" rel="noreferrer" className="btn-apply">Postuler {Ic.arrow}</a>}
      </div>
      {open && (
        <div className="jc-details">
          {job.experience  && <p><strong>Expérience :</strong> {job.experience}</p>}
          {job.education   && <p><strong>Formation :</strong> {job.education}</p>}
          {job.posted_date && <p><strong>Publié :</strong> {job.posted_date}</p>}
          {job.summary     && <p className="summary">{job.summary}</p>}
        </div>
      )}
    </div>
  );
}

// ── Remplace la fonction AuthPage dans App.js ──
// (remplace tout le bloc function AuthPage jusqu'au dernier })

function AuthPage({ onLogin }) {
  const [mode, setMode] = useState("login");
  const [form, setForm] = useState({email:"",password:"",full_name:""});
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const handle = (e) => setForm({...form,[e.target.name]:e.target.value});

  const submit = async () => {
    setLoading(true); setError("");
    try {
      const res = await axios.post(`${API}${mode==="login"?"/auth/login":"/auth/register"}`, form);
      localStorage.setItem("ji_token", res.data.token);
      localStorage.setItem("ji_user", JSON.stringify(res.data.user));
      onLogin(res.data.token, res.data.user);
    } catch(e) { setError(e.response?.data?.detail||"Erreur de connexion"); }
    setLoading(false);
  };

  const COMPANIES = [
    "OCP Group","Maroc Telecom","Attijariwafa Bank","CIH Bank","BMCE Bank",
    "Capgemini","Accenture","CGI","Deloitte","PwC",
    "Smile Group","Beelix Maroc","Neoptim","Scalian","Sopra Steria",
    "HPS","UM6P","OCP SA","Inwi","Orange Maroc",
    // doublé pour le scroll infini
    "OCP Group","Maroc Telecom","Attijariwafa Bank","CIH Bank","BMCE Bank",
    "Capgemini","Accenture","CGI","Deloitte","PwC",
    "Smile Group","Beelix Maroc","Neoptim","Scalian","Sopra Steria",
    "HPS","UM6P","OCP SA","Inwi","Orange Maroc",
  ];

  return (
    <div className="auth-page">
      {/* ── LEFT ── */}
      <div className="auth-left">
        <div className="auth-left-bg"/>

        <div className="auth-left-top">
          {/* Brand */}
          <div className="auth-brand-block">
            <LogoJi size={48}/>
            <div>
              <div className="auth-brand-name">Job Intelligent</div>
              <div className="auth-brand-sub">Maroc</div>
            </div>
          </div>

          {/* Headline */}
          <h1 className="auth-headline">
            Trouve l'offre<br/>
            <span>data</span> qui te<br/>
            correspond.
          </h1>
          <p className="auth-tagline">
            La plateforme qui centralise les opportunités data au Maroc
            et te propose les offres les plus adaptées à ton profil et tes ambitions.
          </p>

          {/* Stats */}
          <div className="auth-stats">
            <div className="stat-item">
              <span className="stat-num">350+</span>
              <span className="stat-lbl">Offres disponibles</span>
            </div>
            <div className="stat-item">
              <span className="stat-num">4</span>
              <span className="stat-lbl">Plateformes</span>
            </div>
            <div className="stat-item">
              <span className="stat-num">100%</span>
              <span className="stat-lbl">Personnalisé</span>
            </div>
          </div>
        </div>

        {/* Logos scroll */}
        <div className="auth-logos-section">
          <p className="logos-label">Entreprises qui recrutent</p>
          <div className="logos-track-wrapper">
            <div className="logos-track">
              {COMPANIES.map((name, i) => (
                <div key={i} className="logo-chip">
                  <span className="logo-chip-dot"/>
                  {name}
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* ── RIGHT ── */}
      <div className="auth-right">
        <div className="auth-card">
          <h2 className="auth-card-title">
            {mode==="login" ? "Bon retour." : "Créer un compte."}
          </h2>
          <p className="auth-card-sub">
            {mode==="login"
              ? "Connectez-vous pour accéder à vos recommandations personnalisées."
              : "Rejoignez la plateforme et trouvez votre prochain poste data."}
          </p>

          <div className="auth-tabs">
            <button className={`tab ${mode==="login"?"active":""}`} onClick={()=>setMode("login")}>Connexion</button>
            <button className={`tab ${mode==="register"?"active":""}`} onClick={()=>setMode("register")}>Inscription</button>
          </div>

          <div className="auth-form">
            {mode==="register" && (
              <div className="input-group">
                <label className="input-label">Nom complet</label>
                <input className="auth-input" name="full_name" placeholder="Hafsa El Amrani" value={form.full_name} onChange={handle}/>
              </div>
            )}
            <div className="input-group">
              <label className="input-label">Adresse email</label>
              <input className="auth-input" name="email" type="email" placeholder="vous@exemple.com" value={form.email} onChange={handle}/>
            </div>
            <div className="input-group">
              <label className="input-label">Mot de passe</label>
              <input className="auth-input" name="password" type="password" placeholder="••••••••" value={form.password} onChange={handle} onKeyDown={e=>e.key==="Enter"&&submit()}/>
            </div>
            {error && <p className="auth-error">{error}</p>}
            <button className="btn-auth" onClick={submit} disabled={loading}>
              {loading
                ? <span className="loader"/>
                : mode==="login" ? "Se connecter" : "Créer mon compte"
              }
            </button>
          </div>

          <p className="auth-footer">
            {mode==="login"
              ? <>Pas encore de compte ? <span onClick={()=>setMode("register")}>S'inscrire</span></>
              : <>Déjà un compte ? <span onClick={()=>setMode("login")}>Se connecter</span></>
            }
          </p>
        </div>
      </div>
    </div>
  );
}

/* ── Profile Page ── */
function ProfilePage({ user, token, savedProfile, onSaved, onSearch, photo, setPhoto }) {
  const [form, setForm] = useState({...EMPTY_FORM, ...savedProfile});
  const [saved, setSaved] = useState(false);
  const [saving, setSaving] = useState(false);
  const fileRef = useRef();

  // Sync when savedProfile changes (ex: after login)
  useEffect(() => { setForm({...EMPTY_FORM, ...savedProfile}); }, [savedProfile]);

  const handleChange = (e) => setForm(f=>({...f,[e.target.name]:e.target.value}));

  const handlePhoto = (e) => {
    const file = e.target.files[0]; if(!file) return;
    const reader = new FileReader();
    reader.onload = (ev) => { const d=ev.target.result; localStorage.setItem(photoKey(user.id),d); setPhoto(d); };
    reader.readAsDataURL(file);
  };

  const saveProfile = async () => {
    setSaving(true);
    try {
      await api(token).post("/profile", form);
      onSaved(form);           // met à jour le profil global
      setSaved(true);
      setTimeout(()=>setSaved(false), 2500);
    } catch(e) {}
    setSaving(false);
  };

  return (
    <div className="profile-page">
      <div className="profile-sidebar">
        <div className="profile-avatar-area">
          <div className="avatar-wrapper" onClick={()=>fileRef.current.click()}>
            <Avatar photo={photo} name={user?.full_name} size={90}/>
            <div className="avatar-overlay">{Ic.camera}</div>
          </div>
          <input ref={fileRef} type="file" accept="image/*" style={{display:"none"}} onChange={handlePhoto}/>
          <button className="btn-change-photo" onClick={()=>fileRef.current.click()}>Changer la photo</button>
        </div>
        <div className="profile-info-card">
          <h3 className="pic-name">{user?.full_name}</h3>
          <p className="pic-email">{user?.email}</p>
          <div className="pic-divider"/>
          {form.job_title  && <div className="pic-item">{Ic.profile}<span>{form.job_title}</span></div>}
          {form.city       && <div className="pic-item">{Ic.pin}<span>{form.city}</span></div>}
          {form.contract   && <div className="pic-item">{Ic.contract}<span>{form.contract}</span></div>}
          {form.experience && <div className="pic-item">{Ic.bookmark}<span>{form.experience}</span></div>}
          {form.skills && (
            <div className="pic-skills">
              {form.skills.split(",").slice(0,5).map((s,i)=>(
                <span key={i} className="skill-tag">{s.trim()}</span>
              ))}
            </div>
          )}
        </div>
      </div>
      <div className="profile-form-area">
        <h2 className="section-title">Modifier mon profil</h2>
        <p className="profile-desc">Ces informations guident vos recommandations d'offres.</p>
        <div className="form-card">
          <div className="form-grid">
            <div className="form-group full"><label>Poste cible</label>
              <input name="job_title" value={form.job_title||""} onChange={handleChange} placeholder="Data Engineer, Data Scientist..."/>
            </div>
            <div className="form-group full"><label>Compétences techniques</label>
              <input name="skills" value={form.skills||""} onChange={handleChange} placeholder="Python, SQL, Power BI, Spark..."/>
            </div>
            <div className="form-group"><label>Niveau d'expérience</label>
              <select name="experience" value={form.experience||""} onChange={handleChange}>
                <option value="">Non précisé</option>
                {EXPERIENCES.slice(1).map(e=><option key={e} value={e}>{e}</option>)}
              </select>
            </div>
            <div className="form-group"><label>Formation</label>
              <input name="education" value={form.education||""} onChange={handleChange} placeholder="Bac+5, Master, Ingénieur..."/>
            </div>
            <div className="form-group"><label>Ville préférée</label>
              <select name="city" value={form.city||""} onChange={handleChange}>
                <option value="">Toutes les villes</option>
                {CITIES.slice(1).map(c=><option key={c} value={c}>{c}</option>)}
              </select>
            </div>
            <div className="form-group"><label>Type de contrat</label>
              <select name="contract" value={form.contract||""} onChange={handleChange}>
                <option value="">Tous</option>
                {CONTRACTS.slice(1).map(c=><option key={c} value={c}>{c}</option>)}
              </select>
            </div>
            <div className="form-group full"><label>Mots-clés supplémentaires</label>
              <input name="keywords" value={form.keywords||""} onChange={handleChange} placeholder="remote, startup, fintech..."/>
            </div>
          </div>
          <div className="form-actions">
            <button className="btn-search" onClick={saveProfile}>
              {saving?<span className="loader"/>:saved?<>{Ic.check} Sauvegardé</>:<>{Ic.save} Enregistrer</>}
            </button>
            <button className="btn-gold-outline" onClick={onSearch}>
              {Ic.search} Lancer une recherche
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

/* ── Main App ── */
export default function App() {
  const [token, setToken]           = useState(localStorage.getItem("ji_token"));
  const [user, setUser]             = useState(JSON.parse(localStorage.getItem("ji_user")||"null"));
  const [savedProfile, setSavedProfile] = useState({});   // profil Supabase
  const [searchForm, setSearchForm] = useState({...EMPTY_FORM}); // formulaire recherche TOUJOURS vide au début
  const [results, setResults]       = useState([]);
  const [loading, setLoading]       = useState(false);
  const [defaultLoading, setDefaultLoading] = useState(false);
  const [error, setError]           = useState("");
  const [searched, setSearched]     = useState(false);
  const [defaultMode, setDefaultMode] = useState(null); // "nlp" | "recent" | null
  const [stats, setStats]           = useState(null);
  const [page, setPage]             = useState("recommend");
  const [photo, setPhoto]           = useState(null);
  const [favorites, setFavorites]   = useState([]);

  // Charger profil + favoris + photo après login
  useEffect(() => {
    if (!token || !user?.id) return;
    // Favoris
    setFavorites(JSON.parse(localStorage.getItem(favKey(user.id))||"[]"));
    // Photo
    const p = localStorage.getItem(photoKey(user.id));
    if (p) setPhoto(p);
    // Profil depuis Supabase
    api(token).get("/profile").then(res => {
      const p = res.data.profile;
      if (p && Object.keys(p).length > 0) {
        setSavedProfile(p);
        // Offres par défaut avec NLP
        loadDefaultResults(p, true);
      } else {
        // Pas de profil → dernières offres par date
        loadDefaultResults({}, false);
      }
    }).catch(()=>{ loadDefaultResults({}, false); });
  }, [token, user?.id]);

  useEffect(() => {
    if (user?.id) localStorage.setItem(favKey(user.id), JSON.stringify(favorites));
  }, [favorites, user?.id]);

  const loadDefaultResults = async (profile, hasProfile) => {
    setDefaultLoading(true);
    try {
      if (hasProfile && (profile.job_title || profile.skills)) {
        // NLP sur le profil sauvegardé
        const res = await api(token).post("/recommend", {...profile, top_n: 10});
        setResults(res.data.recommendations || []);
        setStats({total: res.data.total_jobs_analyzed});
        setDefaultMode("nlp");
      } else {
        // Dernières offres par date
        const res = await api(token).get("/jobs/recent?limit=10");
        setResults(res.data.jobs || []);
        setDefaultMode("recent");
      }
      setSearched(true);
    } catch(e) {
      // Silencieux
    }
    setDefaultLoading(false);
  };

  const toggleFavorite = (job) => setFavorites(prev =>
    prev.some(f=>f.job_id===job.job_id) ? prev.filter(f=>f.job_id!==job.job_id) : [...prev,job]
  );

  const handleLogin = (t, u) => {
    setToken(t); setUser(u);
    setSearchForm({...EMPTY_FORM});
    setResults([]); setSearched(false);
  };

  const logout = () => {
    localStorage.removeItem("ji_token"); localStorage.removeItem("ji_user");
    setToken(null); setUser(null); setResults([]); setSearched(false);
    setFavorites([]); setPhoto(null); setSavedProfile({});
    setSearchForm({...EMPTY_FORM}); setDefaultMode(null);
  };

  const handleSearchChange = (e) => setSearchForm({...searchForm,[e.target.name]:e.target.value});

  const search = async (customForm) => {
    const f = customForm || searchForm;
    if(!f.job_title&&!f.skills&&!f.keywords){setError("Remplis au moins un champ");return;}
    setLoading(true); setError(""); setSearched(true); setPage("recommend"); setDefaultMode(null);
    try {
      const res = await api(token).post("/recommend", f);
      setResults(res.data.recommendations||[]);
      setStats({total:res.data.total_jobs_analyzed});
    } catch(e) { setError(e.response?.data?.detail||"Erreur de connexion à l'API"); }
    setLoading(false);
  };

  const reset = () => { setSearchForm({...EMPTY_FORM}); setResults([]); setSearched(false); setError(""); setDefaultMode(null); };

  const onProfileSaved = (newProfile) => {
    setSavedProfile(newProfile);
    // Recharger les offres par défaut avec le nouveau profil
    loadDefaultResults(newProfile, true);
  };

  if (!token) return <AuthPage onLogin={handleLogin}/>;

  const isLoading = loading || defaultLoading;

  return (
    <div className="app">
      <header className="header">
        <div className="header-inner">
          <div className="logo-area">
            <LogoJi size={40}/>
            <div><div className="logo-main">Job Intelligent</div><div className="logo-sub">Maroc</div></div>
          </div>
          <nav className="nav">
            <button className={`nav-item ${page==="recommend"?"active":""}`} onClick={()=>setPage("recommend")}>{Ic.search} Recommandations</button>
            <button className={`nav-item ${page==="favorites"?"active":""}`} onClick={()=>setPage("favorites")}>
              {Ic.bookmark} Favoris {favorites.length>0&&<span className="fav-count">{favorites.length}</span>}
            </button>
            <button className={`nav-item ${page==="profile"?"active":""}`} onClick={()=>setPage("profile")}>{Ic.profile} Mon Profil</button>
          </nav>
          <div className="user-area">
            <button className="user-pill" onClick={()=>setPage("profile")}>
              <Avatar photo={photo} name={user?.full_name} size={28}/>
              <span>{user?.full_name?.split(" ")[0]}</span>
            </button>
            <button className="btn-logout" onClick={logout} title="Déconnexion">{Ic.logout}</button>
          </div>
        </div>
      </header>

      <main className="main">
        {page==="recommend" && (
          <>
            <section className="hero">
              <h1 className="hero-title">Bonjour, <span className="accent">{user?.full_name?.split(" ")[0]}</span></h1>
              <p className="hero-sub">Trouve l'offre data idéale grâce à l'analyse sémantique</p>
            </section>

            {/* Formulaire TOUJOURS vide au départ */}
            <div className="form-card">
              <div className="form-grid">
                <div className="form-group full">
                  <label>Titre du poste</label>
                  <input name="job_title" value={searchForm.job_title} onChange={handleSearchChange} placeholder="Data Engineer, Data Scientist, ML Engineer..."/>
                </div>
                <div className="form-group full">
                  <label>Compétences techniques</label>
                  <input name="skills" value={searchForm.skills} onChange={handleSearchChange} placeholder="Python, SQL, Power BI, Spark, Machine Learning..."/>
                </div>
                <div className="form-group">
                  <label>Niveau d'expérience</label>
                  <select name="experience" value={searchForm.experience} onChange={handleSearchChange}>
                    <option value="">Tous niveaux</option>
                    {EXPERIENCES.slice(1).map(e=><option key={e} value={e}>{e}</option>)}
                  </select>
                </div>
                <div className="form-group">
                  <label>Ville</label>
                  <select name="city" value={searchForm.city} onChange={handleSearchChange}>
                    <option value="">Toutes les villes</option>
                    {CITIES.slice(1).map(c=><option key={c} value={c}>{c}</option>)}
                  </select>
                </div>
                <div className="form-group">
                  <label>Type de contrat</label>
                  <select name="contract" value={searchForm.contract} onChange={handleSearchChange}>
                    <option value="">Tous les contrats</option>
                    {CONTRACTS.slice(1).map(c=><option key={c} value={c}>{c}</option>)}
                  </select>
                </div>
                <div className="form-group">
                  <label>Nombre de résultats</label>
                  <select name="top_n" value={searchForm.top_n} onChange={handleSearchChange}>
                    {[5,10,15,20].map(n=><option key={n} value={n}>{n} offres</option>)}
                  </select>
                </div>
                <div className="form-group full">
                  <label>Mots-clés supplémentaires</label>
                  <input name="keywords" value={searchForm.keywords} onChange={handleSearchChange} placeholder="remote, startup, analytique, finance..."/>
                </div>
              </div>
              {error && <p className="error-msg">{error}</p>}
              <div className="form-actions">
                <button className="btn-reset" onClick={reset}>Réinitialiser</button>
                <button className="btn-search" onClick={()=>search()} disabled={isLoading}>
                  {loading?<span className="loader"/>:<>{Ic.search} Trouver mes offres</>}
                </button>
              </div>
            </div>

            {/* Résultats */}
            {searched && (
              <section className="results-section">
                <div className="results-header">
                  {defaultLoading ? (
                    <h2>Chargement des offres...</h2>
                  ) : (
                    <>
                      <div className="results-title-group">
                        <h2>
                          {results.length>0 ? <><span className="accent">{results.length}</span> offres recommandées</> : "Aucun résultat"}
                        </h2>
                        {defaultMode==="nlp" && (
                          <span className="default-badge">{Ic.spark} Basé sur votre profil</span>
                        )}
                        {defaultMode==="recent" && (
                          <span className="default-badge recent">{Ic.clock} Dernières offres</span>
                        )}
                      </div>
                      {stats&&<span className="stats-pill">{stats.total} offres analysées</span>}
                    </>
                  )}
                </div>
                {!defaultLoading && results.length===0 && (
                  <div className="empty-state"><p>Essaie avec des mots-clés différents.</p></div>
                )}
                <div className="results-grid">
                  {results.map((job,i)=><JobCard key={job.job_id||i} job={job} index={i} favorites={favorites} toggleFavorite={toggleFavorite}/>)}
                </div>
              </section>
            )}
          </>
        )}

        {page==="favorites" && (
          <section className="results-section">
            <div className="results-header">
              <h2>Mes <span className="accent">Favoris</span></h2>
              <span className="stats-pill">{favorites.length} offre{favorites.length!==1?"s":""} sauvegardée{favorites.length!==1?"s":""}</span>
            </div>
            {favorites.length===0 ? (
              <div className="empty-state">
                <p>Aucun favori enregistré.</p>
                <p style={{marginTop:"0.5rem",fontSize:"13px"}}>Cliquez sur l'icône favoris d'une offre pour la sauvegarder ici.</p>
              </div>
            ) : (
              <div className="results-grid">
                {favorites.map((job,i)=><JobCard key={job.job_id||i} job={job} index={i} favorites={favorites} toggleFavorite={toggleFavorite}/>)}
              </div>
            )}
          </section>
        )}

        {page==="profile" && (
          <ProfilePage
            user={user} token={token}
            savedProfile={savedProfile}
            onSaved={onProfileSaved}
            onSearch={()=>{ setPage("recommend"); search(savedProfile); }}
            photo={photo} setPhoto={setPhoto}
          />
        )}
      </main>

      <footer className="footer">
        <p>Job Intelligent Maroc &nbsp;·&nbsp; Système de recommandation NLP &nbsp;·&nbsp; 2024</p>
      </footer>
    </div>
  );
}