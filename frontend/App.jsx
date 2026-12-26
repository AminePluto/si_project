import { useEffect, useMemo, useRef, useState } from "react";
import "./App.css";
import {
  apiRequest,
  clearTokens,
  downloadFile,
  readSessionUser,
  readTokens,
  writeSessionUser,
  writeTokens,
} from "./api";

const STAFF_ROLES = [
  "ACCOMMODATION_OFFICER",
  "RESIDENCE_MANAGER",
  "FINANCE_OFFICER",
  "RECEPTION_STAFF",
  "MAINTENANCE_STAFF",
];

const DOCUMENT_TYPES = [
  ["ENROLMENT_PROOF", "Proof of enrolment"],
  ["ADMISSION_LETTER", "Admission letter"],
  ["IDENTITY_DOCUMENT", "Identity document"],
  ["OTHER", "Other supporting document"],
];

const FEATURE_OPTIONS = [
  ["DASHBOARD", "Dashboard"],
  ["PROFILE", "My profile"],
  ["DOCUMENTS", "My documents"],
];

const NAV_ITEMS = [
  { id: "overview", label: "Overview", icon: "home" },
  { id: "profile", label: "My details", icon: "user" },
  { id: "documents", label: "Documents", icon: "file" },
  { id: "notifications", label: "Messages", icon: "bell" },
  { id: "favourites", label: "Quick links", icon: "star" },
  { id: "security", label: "Account security", icon: "shield" },
];

function Icon({ name, size = 18 }) {
  const common = { fill: "none", stroke: "currentColor", strokeWidth: 1.8, strokeLinecap: "round", strokeLinejoin: "round" };
  const paths = {
    home: <><path d="m3 10 9-7 9 7"/><path d="M5 9v11h14V9M9 20v-6h6v6"/></>,
    user: <><circle cx="12" cy="8" r="3.5"/><path d="M4.5 21a7.5 7.5 0 0 1 15 0"/></>,
    file: <><path d="M7 3h7l5 5v13H7a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2Z"/><path d="M14 3v6h5M9 13h6M9 17h6"/></>,
    bell: <><path d="M18 9a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9"/><path d="M10 21h4"/></>,
    star: <path d="m12 3 2.8 5.7 6.2.9-4.5 4.4 1.1 6.2-5.6-3-5.6 3 1.1-6.2L3 9.6l6.2-.9L12 3Z"/>,
    shield: <><path d="M12 3 20 6v5c0 5-3.4 8.3-8 10-4.6-1.7-8-5-8-10V6l8-3Z"/><path d="m9 12 2 2 4-4"/></>,
    users: <><circle cx="9" cy="8" r="3"/><path d="M3 20a6 6 0 0 1 12 0M16 5a3 3 0 0 1 0 6M18 14a5 5 0 0 1 3 5"/></>,
    logout: <><path d="M10 17l5-5-5-5M15 12H3"/><path d="M12 3h6a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-6"/></>,
    arrow: <><path d="M5 12h14M13 6l6 6-6 6"/></>,
    plus: <><path d="M12 5v14M5 12h14"/></>,
    download: <><path d="M12 3v12m-5-5 5 5 5-5"/><path d="M5 17v4h14v-4"/></>,
    check: <path d="m5 12 4 4L19 6"/>,
    menu: <><path d="M4 6h16M4 12h16M4 18h16"/></>,
    close: <><path d="m6 6 12 12M18 6 6 18"/></>,
    chevron: <path d="m9 18 6-6-6-6"/>,
    clock: <><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></>,
    upload: <><path d="M12 16V4m-5 5 5-5 5 5"/><path d="M4 16v4h16v-4"/></>,
    lock: <><rect x="4" y="10" width="16" height="11" rx="2"/><path d="M8 10V7a4 4 0 0 1 8 0v3"/></>,
    spark: <><path d="m12 3 1.5 5.5L19 10l-5.5 1.5L12 17l-1.5-5.5L5 10l5.5-1.5L12 3Z"/><path d="m19 16 .7 2.3L22 19l-2.3.7L19 22l-.7-2.3L16 19l2.3-.7L19 16Z"/></>,
  };
  return <svg width={size} height={size} viewBox="0 0 24 24" aria-hidden="true" {...common}>{paths[name] || paths.file}</svg>;
}

function Field({ label, name, type = "text", required = false, defaultValue, placeholder, hint, ...props }) {
  return (
    <label className="field">
      <span className="field-label">{label}{required && <b className="required-mark">*</b>}</span>
      <input name={name} type={type} required={required} defaultValue={defaultValue ?? ""} placeholder={placeholder} {...props} />
      {hint && <small className="field-hint">{hint}</small>}
    </label>
  );
}

function SelectField({ label, name, options, required = false, defaultValue = "", placeholder = "Choose an option" }) {
  return (
    <label className="field">
      <span className="field-label">{label}{required && <b className="required-mark">*</b>}</span>
      <select name={name} defaultValue={defaultValue ?? ""} required={required}>
        <option value="">{placeholder}</option>
        {options.map((option) => {
          const [value, text] = Array.isArray(option) ? option : [option.value, option.label];
          return <option key={value} value={value}>{text}</option>;
        })}
      </select>
    </label>
  );
}

function Button({ children, variant = "primary", size = "normal", type = "button", disabled = false, onClick, className = "" }) {
  return <button type={type} className={`button button-${variant} button-${size} ${className}`} disabled={disabled} onClick={onClick}>{children}</button>;
}

function StatusPill({ children, tone = "neutral" }) {
  return <span className={`status-pill status-${tone}`}>{children}</span>;
}

function Avatar({ user, size = "normal" }) {
  const initials = `${user?.first_name?.[0] || "L"}${user?.last_name?.[0] || "S"}`.toUpperCase();
  return <span className={`avatar avatar-${size}`}>{initials}</span>;
}

function PageHeading({ eyebrow, title, description, action }) {
  return (
    <div className="page-heading">
      <div><p className="eyebrow">{eyebrow}</p><h1>{title}</h1>{description && <p className="page-description">{description}</p>}</div>
      {action && <div className="page-heading-action">{action}</div>}
    </div>
  );
}

function EmptyState({ icon = "file", title, description, action }) {
  return <div className="empty-state"><span className="empty-icon"><Icon name={icon} size={23}/></span><strong>{title}</strong><p>{description}</p>{action}</div>;
}

function App() {
  const [tokens, setTokens] = useState(() => readTokens());
  const [user, setUser] = useState(() => readSessionUser());
  const [studentProfile, setStudentProfile] = useState(null);
  const [roles, setRoles] = useState(() => readSessionUser()?.roles || []);
  const [view, setView] = useState("overview");
  const [authMode, setAuthMode] = useState("login");
  const [universities, setUniversities] = useState([]);
  const [periods, setPeriods] = useState([]);
  const [documents, setDocuments] = useState([]);
  const [notifications, setNotifications] = useState([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [favourites, setFavourites] = useState([]);
  const [staff, setStaff] = useState([]);
  const [busy, setBusy] = useState(false);
  const [toast, setToast] = useState(null);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [uploadName, setUploadName] = useState("");
  const toastTimer = useRef(null);

  const isAuthenticated = Boolean(tokens.access);
  const isStudent = Boolean(user?.student_profile || studentProfile || roles.includes("STUDENT"));
  const isAdmin = roles.includes("ADMIN") || Boolean(user?.is_superuser);
  const visibleNavItems = NAV_ITEMS.filter((item) => item.id !== "documents" || isStudent);
  const availableFeatureOptions = FEATURE_OPTIONS.filter(([value]) => value !== "DOCUMENTS" || isStudent);
  const isStaff = isAdmin || roles.some((role) => STAFF_ROLES.includes(role));
  const displayName = user?.first_name || user?.last_name ? `${user?.first_name || ""} ${user?.last_name || ""}`.trim() : "there";
  const avatarUser = user || { first_name: "London", last_name: "Student" };

  const call = (path, options = {}) => apiRequest(path, options);

  const notify = (type, message) => {
    setToast({ type, message });
    window.clearTimeout(toastTimer.current);
    toastTimer.current = window.setTimeout(() => setToast(null), 5200);
  };

  const perform = async (operation, successMessage) => {
    setBusy(true);
    try {
      const result = await operation();
      if (successMessage) notify("success", successMessage);
      return result;
    } catch (error) {
      notify("error", error?.message || "Something went wrong. Please try again.");
      return null;
    } finally {
      setBusy(false);
    }
  };

  const normalizeList = (data) => Array.isArray(data) ? data : data?.results || [];

  const loadReferences = async () => {
    const [universityData, periodData] = await Promise.all([
      call("/universities/", { auth: false }),
      call("/academic-periods/", { auth: false }),
    ]);
    setUniversities(normalizeList(universityData));
    setPeriods(normalizeList(periodData));
  };

  const loadProfile = async (roleOverride = roles) => {
    const data = await call("/me/");
    const merged = { ...data, roles: roleOverride };
    setUser(merged);
    writeSessionUser(merged);
    if (data?.student_profile) {
      try {
        const profile = await call("/me/student-profile/");
        setStudentProfile(profile);
      } catch {
        setStudentProfile(null);
      }
    } else {
      setStudentProfile(null);
    }
    return merged;
  };

  const loadDocuments = async () => {
    const data = await call("/me/documents/");
    const list = normalizeList(data);
    setDocuments(list);
    return list;
  };

  const loadNotifications = async () => {
    const data = await call("/me/notifications/");
    setNotifications(data?.notifications || normalizeList(data));
    setUnreadCount(data?.unread_count ?? (data?.notifications || []).filter((item) => !item.is_read).length);
    return data;
  };

  const loadFavourites = async () => {
    const data = await call("/me/favourites/");
    const list = normalizeList(data);
    setFavourites(list);
    return list;
  };

  const loadStaff = async () => {
    const data = await call("/staff/");
    const list = normalizeList(data);
    setStaff(list);
    return list;
  };

  const establishSession = async (tokenData) => {
    const saved = writeTokens(tokenData);
    setTokens(saved);
    const nextRoles = tokenData?.roles || [];
    setRoles(nextRoles);
    if (tokenData?.user) {
      const snapshot = { ...tokenData.user, roles: nextRoles };
      setUser(snapshot);
      writeSessionUser(snapshot);
    }
    await loadProfile(nextRoles);
    await Promise.allSettled([loadNotifications(), loadFavourites()]);
    setView("overview");
  };

  useEffect(() => {
    loadReferences().catch(() => {});
    if (readTokens().access) {
      loadProfile().catch((error) => {
        if (/401|session has expired/i.test(error.message)) {
          clearTokens();
          setTokens({ access: "", refresh: "" });
          setUser(null);
          setRoles([]);
        }
      });
      loadNotifications().catch(() => {});
      loadFavourites().catch(() => {});
    }
    // Initial session bootstrap only.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    setSidebarOpen(false);
    if (!isAuthenticated) return;
    if (view === "documents" && isStudent) loadDocuments().catch((error) => notify("error", error.message));
    if (view === "notifications") loadNotifications().catch((error) => notify("error", error.message));
    if (view === "favourites") loadFavourites().catch((error) => notify("error", error.message));
    if (view === "team" && isAdmin) loadStaff().catch((error) => notify("error", error.message));
    if (view === "profile") {
      loadReferences().catch(() => {});
      loadProfile().catch((error) => notify("error", error.message));
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [view, isAuthenticated]);

  const profileCompletion = useMemo(() => {
    const fields = [
      user?.first_name,
      user?.last_name,
      user?.phone,
      studentProfile?.university,
      studentProfile?.course,
      studentProfile?.study_level,
      studentProfile?.intended_arrival_date,
      studentProfile?.current_address,
      studentProfile?.emergency_contact_name,
      studentProfile?.emergency_contact_phone,
    ];
    const filled = fields.filter((value) => value !== null && value !== undefined && String(value).trim() !== "").length;
    return Math.round((filled / fields.length) * 100);
  }, [user, studentProfile]);

  const handleLogin = async (event) => {
    event.preventDefault();
    const form = Object.fromEntries(new FormData(event.currentTarget).entries());
    await perform(async () => {
      const data = await call("/token/", { method: "POST", auth: false, data: { email: form.email, password: form.password } });
      await establishSession(data);
      return data;
    }, "Welcome back. You are signed in.");
  };

  const handleRegister = async (event) => {
    event.preventDefault();
    const form = Object.fromEntries(new FormData(event.currentTarget).entries());
    if (form.password !== form.password_confirm) {
      notify("error", "Your passwords do not match.");
      return;
    }
    const payload = {
      email: form.email,
      password: form.password,
      password_confirm: form.password_confirm,
      first_name: form.first_name,
      last_name: form.last_name,
      phone: form.phone || "",
      student_number: form.student_number || "",
      course: form.course || "",
      study_level: form.study_level || "",
      current_address: form.current_address || "",
      intended_arrival_date: form.intended_arrival_date || null,
      emergency_contact_name: form.emergency_contact_name || "",
      emergency_contact_phone: form.emergency_contact_phone || "",
    };
    if (form.university) payload.university = form.university;
    if (form.academic_period) payload.academic_period = form.academic_period;
    await perform(async () => {
      await call("/register/", { method: "POST", auth: false, data: payload });
      const tokenData = await call("/token/", {
        method: "POST",
        auth: false,
        data: { email: form.email, password: form.password },
      });
      await establishSession(tokenData);
      return tokenData;
    }, "Your account is ready. Welcome to London Student Living.");
  };

  const handleLogout = async () => {
    await perform(async () => {
      const refresh = readTokens().refresh;
      if (refresh) {
        try { await call("/logout/", { method: "POST", data: { refresh } }); } catch { /* Clear the local session even if the refresh token expired. */ }
      }
      clearTokens();
      setTokens({ access: "", refresh: "" });
      setUser(null);
      setStudentProfile(null);
      setRoles([]);
      setDocuments([]);
      setNotifications([]);
      setFavourites([]);
      setStaff([]);
      setView("overview");
      return true;
    }, "You have been signed out.");
  };

  const savePersonalDetails = async (event) => {
    event.preventDefault();
    const form = Object.fromEntries(new FormData(event.currentTarget).entries());
    await perform(async () => {
      await call("/me/", { method: "PATCH", data: { first_name: form.first_name, last_name: form.last_name, phone: form.phone } });
      await loadProfile();
    }, "Your personal details have been updated.");
  };

  const saveStudentProfile = async (event) => {
    event.preventDefault();
    const form = Object.fromEntries(new FormData(event.currentTarget).entries());
    const payload = {
      university: form.university || null,
      academic_period: form.academic_period || null,
      student_number: form.student_number || "",
      course: form.course || "",
      study_level: form.study_level || "",
      current_address: form.current_address || "",
      intended_arrival_date: form.intended_arrival_date || null,
      emergency_contact_name: form.emergency_contact_name || "",
      emergency_contact_phone: form.emergency_contact_phone || "",
    };
    await perform(async () => {
      await call("/me/student-profile/", { method: "PATCH", data: payload });
      await loadProfile();
    }, "Your student profile has been saved.");
  };

  const uploadDocument = async (event) => {
    event.preventDefault();
    const formElement = event.currentTarget;
    const form = new FormData(formElement);
    await perform(async () => {
      await call("/me/documents/", { method: "POST", data: form });
      await loadDocuments();
      formElement.reset();
      setUploadName("");
    }, "Your document has been uploaded.");
  };

  const markNotificationRead = async (id) => {
    await perform(async () => {
      await call(`/me/notifications/${id}/read/`, { method: "PATCH", data: {} });
      await loadNotifications();
    }, "Message marked as read.");
  };

  const markAllNotificationsRead = async () => {
    await perform(async () => {
      await call("/me/notifications/read-all/", { method: "POST", data: {} });
      await loadNotifications();
    }, "All messages marked as read.");
  };

  const addFavourite = async (event) => {
    event.preventDefault();
    const formElement = event.currentTarget;
    const form = Object.fromEntries(new FormData(formElement).entries());
    await perform(async () => {
      await call("/me/favourites/", { method: "POST", data: { feature_key: form.feature_key, display_order: favourites.length } });
      await loadFavourites();
      formElement.reset();
    }, "Quick link saved.");
  };

  const removeFavourite = async (id) => {
    await perform(async () => {
      await call(`/me/favourites/${id}/`, { method: "DELETE" });
      await loadFavourites();
    }, "Quick link removed.");
  };

  const createStaff = async (event) => {
    event.preventDefault();
    const formElement = event.currentTarget;
    const form = Object.fromEntries(new FormData(formElement).entries());
    await perform(async () => {
      await call("/staff/", { method: "POST", data: form });
      await loadStaff();
      formElement.reset();
    }, "Staff account created.");
  };

  const updateStaffRole = async (staffId, role) => {
    await perform(async () => {
      await call(`/staff/${staffId}/role/`, { method: "PATCH", data: { role } });
      await loadStaff();
    }, "Staff role updated.");
  };

  const updateStaffStatus = async (staffId, status) => {
    await perform(async () => {
      await call(`/staff/${staffId}/status/`, { method: "PATCH", data: { status } });
      await loadStaff();
    }, "Staff account status updated.");
  };

  const changePassword = async (event) => {
    event.preventDefault();
    const formElement = event.currentTarget;
    const form = Object.fromEntries(new FormData(formElement).entries());
    await perform(async () => {
      await call("/password/change/", { method: "POST", data: form });
      formElement.reset();
      clearTokens();
      setTokens({ access: "", refresh: "" });
      setUser(null);
      setRoles([]);
      setView("overview");
      return true;
    }, "Password changed. Please sign in again.");
  };

  const requestPasswordReset = async (event) => {
    event.preventDefault();
    const form = Object.fromEntries(new FormData(event.currentTarget).entries());
    await perform(async () => call("/password/reset/", { method: "POST", auth: false, data: form }), "If an account exists, a password reset link has been sent.");
  };

  const confirmPasswordReset = async (event) => {
    event.preventDefault();
    const form = Object.fromEntries(new FormData(event.currentTarget).entries());
    await perform(async () => {
      await call("/password/reset/confirm/", { method: "POST", auth: false, data: form });
      window.history.replaceState({}, "", window.location.pathname);
      setAuthMode("login");
      return true;
    }, "Your password has been reset. You can now sign in.");
  };

  const renderAuth = () => {
    const search = new URLSearchParams(window.location.search);
    const resetFromLink = search.get("uid") && search.get("token");
    const mode = resetFromLink ? "reset" : authMode;
    return (
      <main className="auth-page">
        <section className="auth-brand-panel">
          <div className="brand brand-light"><span className="brand-mark">L</span><span>london<span className="brand-weight">student</span>living</span></div>
          <div className="auth-brand-copy">
            <span className="kicker kicker-light">A better student stay starts here</span>
            <h1>Find your place.<br/><em>Make it home.</em></h1>
            <p>Your accommodation journey, organised in one calm, simple place.</p>
          </div>
          <div className="auth-brand-bottom"><span className="brand-orbit orbit-one"/><span className="brand-orbit orbit-two"/><div className="auth-building"><div/><div/><div/><div/><div/><div/><div/><div/><div/></div><span>STUDENT LIVING · LONDON</span></div>
        </section>
        <section className="auth-form-panel">
          <div className="mobile-brand brand"><span className="brand-mark">L</span><span>london<span className="brand-weight">student</span>living</span></div>
          {mode === "login" && <>
            <div className="auth-heading"><span className="kicker">WELCOME BACK</span><h2>Sign in to your account</h2><p>Continue to your student living space.</p></div>
            <form className="form-stack" onSubmit={handleLogin}>
              <Field label="Email address" name="email" type="email" required placeholder="you@example.com" autoComplete="email" />
              <Field label="Password" name="password" type="password" required placeholder="Enter your password" autoComplete="current-password" />
              <div className="form-between"><span className="form-subtle">Your account is protected.</span><button className="text-button" type="button" onClick={() => setAuthMode("forgot")}>Forgot password?</button></div>
              <Button type="submit" disabled={busy}>Sign in <Icon name="arrow" size={16}/></Button>
            </form>
            <div className="auth-switch">New to London Student Living? <button type="button" onClick={() => setAuthMode("register")}>Create an account</button></div>
          </>}
          {mode === "register" && <>
            <div className="auth-heading"><span className="kicker">GET STARTED</span><h2>Create your student account</h2><p>Set up your profile to get ready for your stay in London.</p></div>
            <form className="form-stack register-form" onSubmit={handleRegister}>
              <div className="form-row"><Field label="First name" name="first_name" required autoComplete="given-name"/><Field label="Last name" name="last_name" required autoComplete="family-name"/></div>
              <Field label="Email address" name="email" type="email" required placeholder="you@example.com" autoComplete="email"/>
              <Field label="Phone number" name="phone" placeholder="Your contact number" autoComplete="tel"/>
              <div className="form-row"><Field label="Password" name="password" type="password" required autoComplete="new-password"/><Field label="Confirm password" name="password_confirm" type="password" required autoComplete="new-password"/></div>
              <div className="form-divider"><span>STUDY DETAILS</span></div>
              <SelectField label="University" name="university" options={universities.map((item) => [item.id, item.name])} placeholder="Select your university (optional)"/>
              <div className="form-row"><Field label="Course" name="course" placeholder="e.g. Computer Science"/><SelectField label="Study level" name="study_level" options={[["Foundation", "Foundation"], ["Undergraduate", "Undergraduate"], ["Postgraduate", "Postgraduate"], ["PhD", "PhD"]]} placeholder="Select level"/></div>
              <Button type="submit" disabled={busy}>Create account <Icon name="arrow" size={16}/></Button>
              <p className="legal-note">By creating an account, you confirm that the details you provide are accurate.</p>
            </form>
            <div className="auth-switch">Already have an account? <button type="button" onClick={() => setAuthMode("login")}>Sign in</button></div>
          </>}
          {mode === "forgot" && <>
            <div className="auth-heading"><span className="kicker">ACCOUNT RECOVERY</span><h2>Reset your password</h2><p>Enter your account email and we will send a password reset link if the account is eligible.</p></div>
            <form className="form-stack" onSubmit={requestPasswordReset}><Field label="Email address" name="email" type="email" required placeholder="you@example.com"/><Button type="submit" disabled={busy}>Send reset link <Icon name="arrow" size={16}/></Button></form>
            <div className="auth-switch"><button type="button" onClick={() => setAuthMode("login")}>Back to sign in</button></div>
          </>}
          {mode === "reset" && <>
            <div className="auth-heading"><span className="kicker">ACCOUNT RECOVERY</span><h2>Choose a new password</h2><p>Your new password will replace the old one.</p></div>
            <form className="form-stack" onSubmit={confirmPasswordReset}>
              <input type="hidden" name="uid" value={search.get("uid") || ""} readOnly/>
              <input type="hidden" name="token" value={search.get("token") || ""} readOnly/>
              <Field label="New password" name="new_password" type="password" required autoComplete="new-password"/>
              <Field label="Confirm new password" name="new_password_confirm" type="password" required autoComplete="new-password"/>
              <Button type="submit" disabled={busy}>Reset password <Icon name="arrow" size={16}/></Button>
            </form>
          </>}
          <div className="auth-footnote">London Student Living · Private student accommodation</div>
        </section>
      </main>
    );
  };

  const renderOverview = () => {
    const firstName = user?.first_name || "there";
    const latestNotifications = notifications.slice(0, 3);
    return (
      <>
        <PageHeading eyebrow="YOUR HOME BASE" title={`Good ${new Date().getHours() < 12 ? "morning" : new Date().getHours() < 18 ? "afternoon" : "evening"}, ${firstName}`} description="A clear view of your student living journey." action={<Button variant="outline" onClick={() => setView("profile")}>View my profile <Icon name="arrow" size={15}/></Button>}/>
        <section className="welcome-card">
          <div className="welcome-copy"><span className="kicker kicker-light">WELCOME TO YOUR SPACE</span><h2>Your next chapter<br/>starts with a place.</h2><p>Keep your details up to date and your supporting documents in one place. We'll keep your important information close at hand.</p><Button variant="light" onClick={() => setView("profile")}>Complete your profile <Icon name="arrow" size={15}/></Button></div>
          <div className="welcome-art" aria-hidden="true"><div className="sun-disc"/><div className="art-building building-back"><i/><i/><i/><i/></div><div className="art-building building-front"><i/><i/><i/><i/><i/><i/></div><div className="art-ground"/></div>
        </section>
        <div className="metric-grid">
          <article className="metric-card"><div className="metric-top"><span className="metric-icon icon-lilac"><Icon name="user" size={18}/></span><span className="metric-label">Profile completion</span></div><div className="metric-value">{isStudent ? `${profileCompletion}%` : "—"}</div><div className="progress-track"><span style={{ width: `${isStudent ? profileCompletion : 0}%` }}/></div><small>{isStudent ? "Keep your details current" : "Staff account"}</small></article>
          <article className="metric-card"><div className="metric-top"><span className="metric-icon icon-sand"><Icon name="file" size={18}/></span><span className="metric-label">My documents</span></div><div className="metric-value">{isStudent ? documents.length : "—"}</div><small>{isStudent ? "Supporting files on your account" : "Not applicable to staff accounts"}</small></article>
          <article className="metric-card"><div className="metric-top"><span className="metric-icon icon-mint"><Icon name="bell" size={18}/></span><span className="metric-label">Unread messages</span></div><div className="metric-value">{unreadCount}</div><small>{unreadCount ? "You have updates to review" : "You're all caught up"}</small></article>
        </div>
        <div className="dashboard-grid">
          <section className="content-card journey-card">
            <div className="section-title-row"><div><span className="kicker">YOUR ACCOUNT</span><h3>Get ready for your stay</h3></div><StatusPill tone={isStudent ? "success" : "neutral"}>{isStudent ? "Student profile" : "Staff account"}</StatusPill></div>
            {isStudent ? <>
              <div className="journey-step"><span className="journey-marker done"><Icon name="check" size={13}/></span><div><strong>Account created</strong><p>Your login details are ready.</p></div><StatusPill tone="success">Complete</StatusPill></div>
              <div className="journey-step"><span className={`journey-marker ${profileCompletion === 100 ? "done" : "current"}`}>{profileCompletion === 100 ? <Icon name="check" size={13}/> : "2"}</span><div><strong>Complete your student profile</strong><p>Add your university, course and emergency contact.</p></div><button className="inline-link" onClick={() => setView("profile")}>Update <Icon name="chevron" size={13}/></button></div>
              <div className="journey-step"><span className={`journey-marker ${documents.length ? "done" : "pending"}`}>{documents.length ? <Icon name="check" size={13}/> : "3"}</span><div><strong>Add your supporting documents</strong><p>Keep your enrolment proof and admission letter ready.</p></div><button className="inline-link" onClick={() => setView("documents")}>Open documents <Icon name="chevron" size={13}/></button></div>
              <div className="journey-step journey-step-last"><span className="journey-marker pending">4</span><div><strong>Accommodation applications</strong><p>Application and residence search features will appear here when they are available.</p></div><StatusPill>Coming soon</StatusPill></div>
            </> : <div className="staff-welcome"><span className="staff-welcome-icon"><Icon name="users" size={22}/></span><div><strong>Welcome to the staff workspace</strong><p>Your access is based on the role assigned to your account. Use your account details and security settings to keep your information current.</p></div></div>}
          </section>
          <section className="content-card updates-card">
            <div className="section-title-row"><div><span className="kicker">RECENT ACTIVITY</span><h3>Latest messages</h3></div><button className="inline-link" onClick={() => setView("notifications")}>View all <Icon name="chevron" size={13}/></button></div>
            {latestNotifications.length ? <div className="activity-list">{latestNotifications.map((item) => <button className={`activity-item ${!item.is_read ? "activity-unread" : ""}`} key={item.id} onClick={() => setView("notifications")}><span className="activity-dot"/><span className="activity-copy"><strong>{item.title}</strong><small>{item.message}</small></span><Icon name="chevron" size={15}/></button>)}</div> : <EmptyState icon="bell" title="No messages yet" description="Important updates about your account will appear here."/>}
          </section>
        </div>
        <section className="quick-actions-section"><div className="section-title-row"><div><span className="kicker">SHORTCUTS</span><h3>Quick actions</h3></div><button className="inline-link" onClick={() => setView("favourites")}>Customise <Icon name="chevron" size={13}/></button></div><div className="quick-action-grid">
          <button className="quick-action" onClick={() => setView("profile")}><span className="quick-icon icon-lilac"><Icon name="user"/></span><span><strong>Update details</strong><small>Keep your profile current</small></span><Icon name="chevron" size={15}/></button>
          {isStudent && <button className="quick-action" onClick={() => setView("documents")}><span className="quick-icon icon-sand"><Icon name="upload"/></span><span><strong>Upload a document</strong><small>Add supporting evidence</small></span><Icon name="chevron" size={15}/></button>}
          <button className="quick-action" onClick={() => setView("security")}><span className="quick-icon icon-mint"><Icon name="shield"/></span><span><strong>Security settings</strong><small>Manage your password</small></span><Icon name="chevron" size={15}/></button>
        </div></section>
      </>
    );
  };

  const renderProfile = () => (
    <>
      <PageHeading eyebrow="PERSONAL INFORMATION" title="My details" description="Keep your contact and study information up to date."/>
      <div className="profile-layout">
        <aside className="profile-summary-card content-card"><Avatar user={avatarUser} size="large"/><h3>{displayName}</h3><p>{user?.email}</p><StatusPill tone={user?.status === "ACTIVE" ? "success" : "warning"}>{user?.status || "Account"}</StatusPill><div className="profile-summary-divider"/><div className="profile-completion-label"><span>Profile completion</span><strong>{isStudent ? `${profileCompletion}%` : "—"}</strong></div><div className="progress-track"><span style={{ width: `${isStudent ? profileCompletion : 0}%` }}/></div><small className="muted">A complete profile helps staff support your accommodation journey.</small></aside>
        <div className="profile-forms">
          <section className="content-card"><div className="card-heading"><div><span className="kicker">ACCOUNT</span><h3>Personal details</h3><p>Your basic contact information.</p></div></div><form className="form-grid" onSubmit={savePersonalDetails} key={`personal-${user?.id}-${user?.first_name}-${user?.phone}`}><div className="form-row"><Field label="First name" name="first_name" required defaultValue={user?.first_name}/><Field label="Last name" name="last_name" required defaultValue={user?.last_name}/></div><Field label="Email address" name="email" type="email" defaultValue={user?.email} disabled hint="Your email is your sign-in ID. Contact support if it needs to be changed."/><Field label="Phone number" name="phone" defaultValue={user?.phone} autoComplete="tel"/><div className="form-actions"><Button type="submit" disabled={busy}>Save changes</Button></div></form></section>
          {isStudent && <section className="content-card"><div className="card-heading"><div><span className="kicker">EDUCATION & STAY</span><h3>Student information</h3><p>Your university, course and emergency contact.</p></div></div><form className="form-grid" onSubmit={saveStudentProfile} key={`student-${JSON.stringify(studentProfile || {})}`}><div className="form-row"><SelectField label="University" name="university" options={universities.map((item) => [item.id, item.name])} defaultValue={studentProfile?.university || ""} placeholder="Select your university"/><SelectField label="Academic period" name="academic_period" options={periods.map((item) => [item.id, item.name])} defaultValue={studentProfile?.academic_period || ""} placeholder="Select academic period"/></div><div className="form-row"><Field label="Student number" name="student_number" defaultValue={studentProfile?.student_number}/><Field label="Course / programme" name="course" defaultValue={studentProfile?.course}/></div><div className="form-row"><SelectField label="Study level" name="study_level" options={[["Foundation", "Foundation"], ["Undergraduate", "Undergraduate"], ["Postgraduate", "Postgraduate"], ["PhD", "PhD"]]} defaultValue={studentProfile?.study_level || ""} placeholder="Select study level"/><Field label="Expected arrival in London" name="intended_arrival_date" type="date" defaultValue={studentProfile?.intended_arrival_date}/></div><Field label="Current address" name="current_address" defaultValue={studentProfile?.current_address}/><div className="form-divider"><span>EMERGENCY CONTACT</span></div><div className="form-row"><Field label="Contact name" name="emergency_contact_name" defaultValue={studentProfile?.emergency_contact_name}/><Field label="Contact phone" name="emergency_contact_phone" defaultValue={studentProfile?.emergency_contact_phone}/></div><div className="form-actions"><Button type="submit" disabled={busy}>Save student details</Button></div></form></section>}
          {!isStudent && <section className="content-card info-callout"><span className="info-icon"><Icon name="shield"/></span><div><strong>Staff account</strong><p>Your employment details and assigned role are managed by an administrator. Contact your administrator if they need to be changed.</p></div></section>}
        </div>
      </div>
    </>
  );

  const renderDocuments = () => (
    <>
      <PageHeading eyebrow="YOUR FILES" title="My documents" description="Upload and keep track of the supporting documents on your account."/>
      {!isStudent ? <section className="content-card"><EmptyState icon="lock" title="Student profile required" description="Document uploads are available to student accounts. Sign in with a student account to manage your supporting documents."/></section> : <div className="documents-layout">
        <section className="content-card upload-card"><div className="card-heading"><div><span className="kicker">ADD A FILE</span><h3>Upload a document</h3><p>PDF, JPG or PNG · Maximum file size 5 MB.</p></div></div><form className="form-grid" onSubmit={uploadDocument}><SelectField label="Document type" name="document_type" required options={DOCUMENT_TYPES} placeholder="Choose document type"/><label className="upload-dropzone"><input type="file" name="file" accept=".pdf,.jpg,.jpeg,.png,application/pdf,image/jpeg,image/png" required onChange={(event) => setUploadName(event.target.files?.[0]?.name || "")}/><span className="upload-symbol"><Icon name="upload" size={22}/></span><strong>{uploadName || "Choose a file to upload"}</strong><small>{uploadName ? "Ready to upload" : "Browse your device or drop a file here"}</small></label><Button type="submit" disabled={busy}><Icon name="upload" size={16}/> Upload document</Button></form><div className="privacy-note"><Icon name="lock" size={15}/><span>Your documents are private and only available to authorised users.</span></div></section>
        <section className="content-card"><div className="section-title-row"><div><span className="kicker">DOCUMENT LIBRARY</span><h3>Uploaded files <span className="count-bubble">{documents.length}</span></h3></div><Button variant="ghost" size="small" onClick={() => perform(loadDocuments, "Documents refreshed.")}>Refresh</Button></div>{documents.length ? <div className="document-list">{documents.map((doc) => <article className="document-row" key={doc.id}><span className="document-type-icon"><Icon name="file" size={20}/></span><div className="document-meta"><strong>{DOCUMENT_TYPES.find(([value]) => value === doc.document_type)?.[1] || doc.document_type?.replaceAll("_", " ")}</strong><small>{doc.file_name || doc.file?.split("/").pop() || "Uploaded document"} · {doc.uploaded_at ? new Date(doc.uploaded_at).toLocaleDateString() : "Date unavailable"}</small>{doc.rejection_reason && <small className="rejection-note">Reason: {doc.rejection_reason}</small>}</div><StatusPill tone={doc.verification_status === "APPROVED" ? "success" : doc.verification_status === "REJECTED" ? "danger" : "warning"}>{doc.verification_status || "PENDING"}</StatusPill><Button variant="icon" size="small" onClick={() => perform(() => downloadFile(`/documents/${doc.id}/download/`, doc.file_name || "document"), "Download started.")}><Icon name="download" size={17}/></Button></article>)}</div> : <EmptyState icon="file" title="No documents yet" description="Your uploaded files will appear here. Start by adding proof of enrolment or an admission letter."/>}</section>
      </div>}
    </>
  );

  const renderNotifications = () => (
    <>
      <PageHeading eyebrow="STAY INFORMED" title="Messages" description="Important updates about your account and accommodation journey." action={unreadCount > 0 && <Button variant="outline" onClick={markAllNotificationsRead} disabled={busy}>Mark all as read</Button>}/>
      <section className="content-card"><div className="section-title-row"><div><h3>All messages</h3><p className="card-subtitle">{unreadCount} unread {unreadCount === 1 ? "message" : "messages"}</p></div><Button variant="ghost" size="small" onClick={() => perform(loadNotifications, "Messages refreshed.")}>Refresh</Button></div>{notifications.length ? <div className="notification-list">{notifications.map((item) => <article className={`notification-row ${item.is_read ? "" : "notification-new"}`} key={item.id}><span className="notification-icon"><Icon name="bell" size={18}/></span><div className="notification-copy"><div className="notification-heading"><strong>{item.title}</strong>{!item.is_read && <StatusPill tone="info">New</StatusPill>}</div><p>{item.message}</p><small>{item.created_at ? new Date(item.created_at).toLocaleString() : "Recently"}</small></div>{!item.is_read && <Button variant="outline" size="small" onClick={() => markNotificationRead(item.id)} disabled={busy}>Mark read</Button>}</article>)}</div> : <EmptyState icon="bell" title="You're all caught up" description="When there is an update on your account, it will appear here."/>}</section>
    </>
  );

  const renderFavourites = () => (
    <>
      <PageHeading eyebrow="MAKE IT YOURS" title="Quick links" description="Keep the parts of your account you use most within easy reach."/>
      <div className="favourites-layout"><section className="content-card"><div className="card-heading"><div><span className="kicker">YOUR SHORTCUTS</span><h3>Saved links</h3><p>These shortcuts are saved to your account.</p></div></div>{favourites.length ? <div className="favourite-list">{favourites.map((item) => { const option = FEATURE_OPTIONS.find(([value]) => value === item.feature_key); return <div className="favourite-row" key={item.id}><span className="favourite-icon"><Icon name={item.feature_key === "DOCUMENTS" ? "file" : item.feature_key === "PROFILE" ? "user" : "home"}/></span><div><strong>{option?.[1] || item.feature_key}</strong><small>Shortcut · Position {item.display_order + 1}</small></div><Button variant="icon" size="small" onClick={() => removeFavourite(item.id)} disabled={busy} aria-label="Remove shortcut"><Icon name="close" size={16}/></Button></div>;})}</div> : <EmptyState icon="star" title="No quick links saved" description="Add a shortcut to make your most-used account pages easier to reach."/>}</section><section className="content-card"><div className="card-heading"><div><span className="kicker">ADD A SHORTCUT</span><h3>Personalise your space</h3><p>Choose a section to keep close.</p></div></div><form className="form-grid" onSubmit={addFavourite}><SelectField label="Page" name="feature_key" required options={availableFeatureOptions.filter(([value]) => !favourites.some((item) => item.feature_key === value))} placeholder="Choose a page"/><Button type="submit" disabled={busy || favourites.length >= availableFeatureOptions.length}><Icon name="plus" size={16}/> Add quick link</Button></form></section></div>
    </>
  );

  const renderSecurity = () => (
    <>
      <PageHeading eyebrow="PROTECT YOUR ACCOUNT" title="Account security" description="Manage your password and keep your account secure."/>
      <div className="security-layout"><section className="content-card"><div className="card-heading"><span className="security-large-icon"><Icon name="lock" size={22}/></span><div><h3>Change your password</h3><p>Choose a strong password that you do not use elsewhere.</p></div></div><form className="form-grid" onSubmit={changePassword}><Field label="Current password" name="old_password" type="password" required autoComplete="current-password"/><Field label="New password" name="new_password" type="password" required autoComplete="new-password"/><Field label="Confirm new password" name="new_password_confirm" type="password" required autoComplete="new-password"/><Button type="submit" disabled={busy}>Update password</Button></form></section><section className="content-card"><div className="card-heading"><span className="security-large-icon"><Icon name="shield" size={22}/></span><div><h3>Forgot your password?</h3><p>We can email you a secure password reset link.</p></div></div><form className="form-grid" onSubmit={requestPasswordReset}><Field label="Account email" name="email" type="email" required defaultValue={user?.email}/><Button type="submit" variant="outline" disabled={busy}>Send password reset link</Button></form><div className="security-info"><Icon name="check" size={15}/><span>We never send your password by email.</span></div></section></div>
      <section className="signout-card"><div><strong>Signing out?</strong><p>You can safely sign out of this device at any time.</p></div><Button variant="danger" onClick={handleLogout} disabled={busy}><Icon name="logout" size={16}/> Sign out</Button></section>
    </>
  );

  const renderTeam = () => (
    <>
      <PageHeading eyebrow="ADMINISTRATION" title="Team management" description="Create staff accounts and manage their access to the platform." action={<Button variant="outline" onClick={() => perform(loadStaff, "Team list refreshed.")}>Refresh list</Button>}/>
      {!isAdmin ? <section className="content-card"><EmptyState icon="lock" title="Administrator access required" description="You need the ADMIN role to manage staff accounts."/></section> : <div className="team-layout"><section className="content-card"><div className="card-heading"><div><span className="kicker">NEW TEAM MEMBER</span><h3>Create a staff account</h3><p>Staff accounts are created by an administrator.</p></div></div><form className="form-grid" onSubmit={createStaff}><div className="form-row"><Field label="First name" name="first_name" required/><Field label="Last name" name="last_name" required/></div><Field label="Work email" name="email" type="email" required/><div className="form-row"><Field label="Temporary password" name="password" type="password" required/><Field label="Confirm password" name="password_confirm" type="password" required/></div><div className="form-row"><Field label="Employee number" name="employee_number"/><Field label="Job title" name="job_title"/></div><SelectField label="Role" name="role" options={STAFF_ROLES.map((role) => [role, role.replaceAll("_", " ").toLowerCase().replace(/\b\w/g, (letter) => letter.toUpperCase())])} required/><Button type="submit" disabled={busy}>Create staff account</Button></form></section><section className="content-card"><div className="section-title-row"><div><span className="kicker">YOUR TEAM</span><h3>Staff members <span className="count-bubble">{staff.length}</span></h3></div></div>{staff.length ? <div className="staff-list">{staff.map((person) => <article className="staff-row" key={person.id}><Avatar user={person}/><div className="staff-main"><strong>{person.first_name} {person.last_name}</strong><small>{person.email} · {person.employee_number || "No employee number"}</small><small>{person.job_title || "Staff member"}</small><div className="staff-tags">{(person.roles || []).map((role) => <StatusPill key={role}>{role.replaceAll("_", " ").toLowerCase()}</StatusPill>)}</div></div><div className="staff-actions"><select aria-label="Change staff role" defaultValue={(person.roles || []).find((role) => STAFF_ROLES.includes(role)) || STAFF_ROLES[0]} onChange={(event) => updateStaffRole(person.id, event.target.value)}>{STAFF_ROLES.map((role) => <option key={role} value={role}>{role.replaceAll("_", " ")}</option>)}</select><select aria-label="Change account status" defaultValue={person.status || "ACTIVE"} onChange={(event) => updateStaffStatus(person.id, event.target.value)}><option value="ACTIVE">Active</option><option value="LOCKED">Locked</option><option value="DISABLED">Disabled</option></select></div></article>)}</div> : <EmptyState icon="users" title="No staff members yet" description="Staff accounts you create will appear here."/>}</section></div>}
    </>
  );

  const pageInfo = {
    overview: ["Overview", "Your personal home base"],
    profile: ["My details", "Personal and study information"],
    documents: ["Documents", "Your supporting files"],
    notifications: ["Messages", "Updates and notifications"],
    favourites: ["Quick links", "Your saved shortcuts"],
    security: ["Account security", "Password and sign-in settings"],
    team: ["Team management", "Staff accounts and roles"],
  };
  const renderPage = () => {
    switch (view) {
      case "profile": return renderProfile();
      case "documents": return renderDocuments();
      case "notifications": return renderNotifications();
      case "favourites": return renderFavourites();
      case "security": return renderSecurity();
      case "team": return renderTeam();
      default: return renderOverview();
    }
  };

  if (!isAuthenticated) return <>{renderAuth()}{toast && <Toast toast={toast} onClose={() => setToast(null)}/>}</>;

  return (
    <div className="app-layout">
      {sidebarOpen && <button className="sidebar-scrim" aria-label="Close menu" onClick={() => setSidebarOpen(false)}/>}
      <aside className={`sidebar ${sidebarOpen ? "sidebar-open" : ""}`}>
        <div className="brand"><span className="brand-mark">L</span><span>london<span className="brand-weight">student</span>living</span></div>
        <div className="sidebar-label">WORKSPACE</div>
        <nav className="side-nav" aria-label="Main navigation">
          {visibleNavItems.map((item) => <button key={item.id} className={`nav-item ${view === item.id ? "nav-active" : ""}`} onClick={() => setView(item.id)}><Icon name={item.icon}/><span>{item.label}</span>{item.id === "notifications" && unreadCount > 0 && <b className="nav-count">{unreadCount > 9 ? "9+" : unreadCount}</b>}</button>)}
          {isAdmin && <><div className="sidebar-label sidebar-label-spaced">MANAGEMENT</div><button className={`nav-item ${view === "team" ? "nav-active" : ""}`} onClick={() => setView("team")}><Icon name="users"/><span>Team management</span></button></>}
        </nav>
        <div className="sidebar-bottom"><div className="help-card"><span className="help-mark"><Icon name="spark" size={16}/></span><strong>Need a hand?</strong><p>Your account information is always available here.</p><button onClick={() => setView("profile")}>Go to my details <Icon name="arrow" size={13}/></button></div><button className="sidebar-user" onClick={() => setView("profile")}><Avatar user={avatarUser}/><span><strong>{displayName}</strong><small>{isAdmin ? "Administrator" : isStudent ? "Student account" : "Staff account"}</small></span><Icon name="chevron" size={15}/></button></div>
      </aside>
      <main className="main-area">
        <header className="top-header"><div className="header-left"><button className="mobile-menu-button" onClick={() => setSidebarOpen(true)} aria-label="Open menu"><Icon name="menu"/></button><div><span className="header-crumb">LONDON STUDENT LIVING <Icon name="chevron" size={12}/> {pageInfo[view]?.[0]?.toUpperCase()}</span><span className="header-subtitle">{pageInfo[view]?.[1]}</span></div></div><div className="header-right"><button className="header-icon-button" aria-label="Messages" onClick={() => setView("notifications")}><Icon name="bell"/>{unreadCount > 0 && <i/>}</button><button className="header-icon-button header-logout" aria-label="Sign out" title="Sign out" onClick={handleLogout}><Icon name="logout"/></button><div className="header-account"><Avatar user={avatarUser}/><div><strong>{displayName}</strong><small>{roles[0]?.replaceAll("_", " ") || (isStudent ? "STUDENT" : "ACCOUNT")}</small></div></div></div></header>
        <div className="page-content">{renderPage()}</div>
        <footer className="app-footer"><span>© {new Date().getFullYear()} London Student Living</span><span>Student accommodation, made simpler.</span></footer>
      </main>
      {toast && <Toast toast={toast} onClose={() => setToast(null)}/>}
    </div>
  );
}

function Toast({ toast, onClose }) {
  return <div className={`toast toast-${toast.type}`} role="status"><span className="toast-symbol">{toast.type === "success" ? <Icon name="check" size={17}/> : <Icon name="close" size={17}/>}</span><span>{toast.message}</span><button onClick={onClose} aria-label="Dismiss message"><Icon name="close" size={15}/></button></div>;
}

export default App;
