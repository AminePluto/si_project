import { useEffect, useState } from "react";
import "./App.css";
import {
  apiRequest,
  downloadFile,
  readTokens,
  writeTokens,
  clearTokens,
  AUTH_PREFIX,
} from "./api";

const STAFF_ROLES = [
  "ACCOMMODATION_OFFICER",
  "RESIDENCE_MANAGER",
  "FINANCE_OFFICER",
  "RECEPTION_STAFF",
  "MAINTENANCE_STAFF",
];

const DOCUMENT_TYPES = [
  "ENROLMENT_PROOF",
  "ADMISSION_LETTER",
  "IDENTITY_DOCUMENT",
  "OTHER",
];

const FAVOURITE_FEATURES = [
  "DASHBOARD",
  "APPLICATIONS",
  "RESIDENCES",
  "BOOKINGS",
  "PAYMENTS",
  "MAINTENANCE",
  "COMPLAINTS",
  "PROFILE",
  "DOCUMENTS",
];

function valuesFromForm(event) {
  return Object.fromEntries(new FormData(event.currentTarget).entries());
}

function Field({ label, name, type = "text", required = false, defaultValue, placeholder, ...props }) {
  return (
    <label className="field">
      <span>{label}</span>
      <input
        name={name}
        type={type}
        required={required}
        defaultValue={defaultValue}
        placeholder={placeholder}
        {...props}
      />
    </label>
  );
}

function SelectField({ label, name, options, required = false, defaultValue = "" }) {
  return (
    <label className="field">
      <span>{label}</span>
      <select name={name} defaultValue={defaultValue} required={required}>
        <option value="">Select...</option>
        {options.map((option) => (
          <option key={option.value} value={option.value}>{option.label}</option>
        ))}
      </select>
    </label>
  );
}

function Panel({ title, description, children }) {
  return (
    <section className="panel">
      <div className="panel-heading">
        <h2>{title}</h2>
        {description && <p>{description}</p>}
      </div>
      {children}
    </section>
  );
}

function App() {
  const [tokens, setTokens] = useState(() => readTokens());
  const [activeTab, setActiveTab] = useState("auth");
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState(null);
  const [user, setUser] = useState(null);
  const [studentProfile, setStudentProfile] = useState(null);
  const [universities, setUniversities] = useState([]);
  const [periods, setPeriods] = useState([]);
  const [documents, setDocuments] = useState([]);
  const [notifications, setNotifications] = useState([]);
  const [favourites, setFavourites] = useState([]);
  const [staff, setStaff] = useState([]);
  const [unreadCount, setUnreadCount] = useState(0);

  const isLoggedIn = Boolean(tokens.access);

  const call = (path, options = {}) => apiRequest(`${AUTH_PREFIX}${path}`, {
    ...options,
    accessToken: tokens.access,
  });

  const run = async (label, operation) => {
    setBusy(true);
    try {
      const data = await operation();
      setResult({ label, success: true, data: data ?? { message: "Request completed." } });
      return data;
    } catch (error) {
      setResult({ label, success: false, error: error.message || "Request failed." });
      return null;
    } finally {
      setBusy(false);
    }
  };

  const loadReferences = async () => {
    const [universityData, periodData] = await Promise.all([
      call("/universities/", { auth: false }),
      call("/academic-periods/", { auth: false }),
    ]);
    setUniversities(Array.isArray(universityData) ? universityData : universityData?.results || []);
    setPeriods(Array.isArray(periodData) ? periodData : periodData?.results || []);
    return { universities: universityData, academic_periods: periodData };
  };

  const loadProfile = async () => {
    const data = await call("/me/");
    setUser(data);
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
    return data;
  };

  const loadDocuments = async () => {
    const data = await call("/me/documents/");
    setDocuments(Array.isArray(data) ? data : data?.results || []);
    return data;
  };

  const loadNotifications = async () => {
    const data = await call("/me/notifications/");
    setNotifications(data?.notifications || []);
    setUnreadCount(data?.unread_count || 0);
    return data;
  };

  const loadFavourites = async () => {
    const data = await call("/me/favourites/");
    setFavourites(Array.isArray(data) ? data : data?.results || []);
    return data;
  };

  const loadStaff = async () => {
    const data = await call("/staff/");
    setStaff(Array.isArray(data) ? data : data?.results || []);
    return data;
  };

  useEffect(() => {
    // Public reference data is useful in the registration form.
    Promise.all([
      apiRequest(`${AUTH_PREFIX}/universities/`, { auth: false }),
      apiRequest(`${AUTH_PREFIX}/academic-periods/`, { auth: false }),
    ]).then(([universityData, periodData]) => {
      setUniversities(Array.isArray(universityData) ? universityData : universityData?.results || []);
      setPeriods(Array.isArray(periodData) ? periodData : periodData?.results || []);
    }).catch(() => {
      // The user can load reference data manually from the References tab.
    });
  }, []);

  const handleLogin = (event) => {
    event.preventDefault();
    const form = valuesFromForm(event);
    run("Login", async () => {
      const data = await apiRequest(`${AUTH_PREFIX}/token/`, {
        method: "POST",
        auth: false,
        data: { email: form.email, password: form.password },
      });
      const saved = writeTokens(data);
      setTokens(saved);
      setUser(data.user || null);
      setActiveTab("profile");
      return data;
    });
  };

  const handleRegister = (event) => {
    event.preventDefault();
    const form = valuesFromForm(event);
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
    run("Student registration", () => call("/register/", { method: "POST", auth: false, data: payload }));
  };

  const handleRefresh = () => run("Refresh access token", async () => {
    if (!tokens.refresh) throw new Error("No refresh token is saved. Log in first.");
    const data = await apiRequest(`${AUTH_PREFIX}/token/refresh/`, {
      method: "POST",
      auth: false,
      data: { refresh: tokens.refresh },
    });
    const saved = writeTokens(data);
    setTokens(saved);
    return data;
  });

  const handleLogout = () => run("Logout", async () => {
    let data = { message: "Local tokens cleared." };
    if (tokens.refresh) {
      data = await call("/logout/", {
        method: "POST",
        data: { refresh: tokens.refresh },
      });
    }
    clearTokens();
    setTokens({ access: "", refresh: "" });
    setUser(null);
    setDocuments([]);
    setNotifications([]);
    setFavourites([]);
    setStaff([]);
    setActiveTab("auth");
    return data;
  });

  const handleUserProfileUpdate = (event) => {
    event.preventDefault();
    const form = valuesFromForm(event);
    run("Update personal profile", async () => {
      const data = await call("/me/", {
        method: "PATCH",
        data: {
          first_name: form.first_name,
          last_name: form.last_name,
          phone: form.phone,
        },
      });
      setUser(data);
      return data;
    });
  };

  const handleStudentProfileUpdate = (event) => {
    event.preventDefault();
    const form = valuesFromForm(event);
    const payload = {
      student_number: form.student_number || "",
      course: form.course || "",
      study_level: form.study_level || "",
      current_address: form.current_address || "",
      intended_arrival_date: form.intended_arrival_date || null,
      emergency_contact_name: form.emergency_contact_name || "",
      emergency_contact_phone: form.emergency_contact_phone || "",
      university: form.university || null,
      academic_period: form.academic_period || null,
    };
    run("Update student profile", async () => {
      const data = await call("/me/student-profile/", { method: "PATCH", data: payload });
      await loadProfile();
      return data;
    });
  };

  const handleUpload = (event) => {
    event.preventDefault();
    const formElement = event.currentTarget;
    const form = new FormData(formElement);
    run("Upload student document", async () => {
      const data = await call("/me/documents/", { method: "POST", data: form });
      await loadDocuments();
      formElement.reset();
      return data;
    });
  };

  const handleVerifyDocument = (event) => {
    event.preventDefault();
    const form = valuesFromForm(event);
    const payload = { verification_status: form.verification_status };
    if (form.verification_status === "REJECTED") payload.rejection_reason = form.rejection_reason;
    run("Verify student document", () => call(`/documents/${form.document_id}/verify/`, { method: "PATCH", data: payload }));
  };

  const handleCreateStaff = (event) => {
    event.preventDefault();
    const formElement = event.currentTarget;
    const form = valuesFromForm(event);
    run("Create staff account", async () => {
      const data = await call("/staff/", { method: "POST", data: form });
      await loadStaff();
      formElement.reset();
      return data;
    });
  };

  const handleStaffAction = (event, staffId, action) => {
    event.preventDefault();
    const form = valuesFromForm(event);
    if (action === "role") {
      run("Change staff role", async () => {
        const data = await call(`/staff/${staffId}/role/`, { method: "PATCH", data: { role: form.role } });
        await loadStaff();
        return data;
      });
    } else {
      run("Change staff status", async () => {
        const data = await call(`/staff/${staffId}/status/`, { method: "PATCH", data: { status: form.status } });
        await loadStaff();
        return data;
      });
    }
  };

  const handleChangePassword = (event) => {
    event.preventDefault();
    const form = valuesFromForm(event);
    run("Change password", () => call("/password/change/", { method: "POST", data: form }));
  };

  const handleResetRequest = (event) => {
    event.preventDefault();
    const form = valuesFromForm(event);
    run("Request password reset", () => call("/password/reset/", { method: "POST", auth: false, data: form }));
  };

  const handleResetConfirm = (event) => {
    event.preventDefault();
    const form = valuesFromForm(event);
    run("Confirm password reset", () => call("/password/reset/confirm/", { method: "POST", auth: false, data: form }));
  };

  const handleAddFavourite = (event) => {
    event.preventDefault();
    const form = valuesFromForm(event);
    run("Add favourite", async () => {
      const data = await call("/me/favourites/", { method: "POST", data: { feature_key: form.feature_key, display_order: Number(form.display_order || 0) } });
      await loadFavourites();
      return data;
    });
  };

  const handleFavouriteOrder = (event, favouriteId) => {
    event.preventDefault();
    const form = valuesFromForm(event);
    run("Update favourite order", async () => {
      const data = await call(`/me/favourites/${favouriteId}/`, { method: "PATCH", data: { display_order: Number(form.display_order) } });
      await loadFavourites();
      return data;
    });
  };

  const markNotificationRead = (id) => run("Mark notification read", async () => {
    const data = await call(`/me/notifications/${id}/read/`, { method: "PATCH", data: {} });
    await loadNotifications();
    return data;
  });

  const markAllRead = () => run("Mark all notifications read", async () => {
    const data = await call("/me/notifications/read-all/", { method: "POST", data: {} });
    await loadNotifications();
    return data;
  });

  const navItems = [
    ["auth", "Login / Register"],
    ["profile", "My profile"],
    ["documents", "Documents"],
    ["notifications", `Notifications${unreadCount ? ` (${unreadCount})` : ""}`],
    ["favourites", "Favourites"],
    ["staff", "Staff admin"],
    ["references", "Reference data"],
    ["password", "Password"],
  ];

  const renderAuth = () => (
    <div className="two-columns">
      <Panel title="Login" description="Get an access and refresh token.">
        <form className="form-grid" onSubmit={handleLogin}>
          <Field label="Email" name="email" type="email" required />
          <Field label="Password" name="password" type="password" required />
          <button className="button primary" disabled={busy}>Login</button>
        </form>
        <div className="button-row top-gap">
          <button className="button secondary" onClick={handleRefresh} disabled={!tokens.refresh || busy}>Refresh token</button>
          <button className="button secondary" onClick={handleLogout} disabled={!isLoggedIn || busy}>Logout</button>
        </div>
      </Panel>

      <Panel title="Student registration" description="Creates a User, Student profile and STUDENT group membership.">
        <form className="form-grid" onSubmit={handleRegister}>
          <Field label="Email" name="email" type="email" required />
          <div className="two-fields">
            <Field label="First name" name="first_name" required />
            <Field label="Last name" name="last_name" required />
          </div>
          <Field label="Phone" name="phone" />
          <div className="two-fields">
            <Field label="Password" name="password" type="password" required />
            <Field label="Confirm password" name="password_confirm" type="password" required />
          </div>
          <SelectField label="University (optional)" name="university" options={universities.map((u) => ({ value: u.id, label: u.name }))} />
          <SelectField label="Academic period (optional)" name="academic_period" options={periods.map((p) => ({ value: p.id, label: p.name }))} />
          <div className="two-fields">
            <Field label="Student number" name="student_number" />
            <Field label="Course" name="course" />
          </div>
          <div className="two-fields">
            <Field label="Study level" name="study_level" placeholder="Bachelor / Master" />
            <Field label="Intended arrival" name="intended_arrival_date" type="date" />
          </div>
          <Field label="Current address" name="current_address" />
          <div className="two-fields">
            <Field label="Emergency contact name" name="emergency_contact_name" />
            <Field label="Emergency contact phone" name="emergency_contact_phone" />
          </div>
          <button className="button primary" disabled={busy}>Create student account</button>
        </form>
      </Panel>
    </div>
  );

  const renderProfile = () => (
    <div className="stack">
      <Panel title="Current account" description="Load your authenticated profile from GET /me/.">
        <div className="button-row">
          <button className="button primary" onClick={() => run("Load profile", loadProfile)} disabled={!isLoggedIn || busy}>Load my profile</button>
          <span className={`status-pill ${isLoggedIn ? "online" : "offline"}`}>{isLoggedIn ? "Token saved" : "Not logged in"}</span>
        </div>
        {user && <div className="profile-summary">
          <strong>{user.first_name} {user.last_name}</strong>
          <span>{user.email}</span>
          <span>Status: {user.status}</span>
          {user.student_profile && <span>Student profile linked</span>}
          {user.staff_profile && <span>Staff profile linked</span>}
        </div>}
      </Panel>

      <div className="two-columns">
        <Panel title="Update personal details" description="PATCH /me/ — only name and phone are editable here.">
          <form className="form-grid" onSubmit={handleUserProfileUpdate}>
            <Field label="First name" name="first_name" defaultValue={user?.first_name || ""} required />
            <Field label="Last name" name="last_name" defaultValue={user?.last_name || ""} required />
            <Field label="Phone" name="phone" defaultValue={user?.phone || ""} />
            <button className="button primary" disabled={!isLoggedIn || busy}>Save personal details</button>
          </form>
        </Panel>

        <Panel title="Update student profile" description="PATCH /me/student-profile/ — requires a Student profile.">
          <form key={JSON.stringify(studentProfile || {})} className="form-grid" onSubmit={handleStudentProfileUpdate}>
            <SelectField label="University" name="university" options={universities.map((u) => ({ value: u.id, label: u.name }))} defaultValue={studentProfile?.university || ""} />
            <SelectField label="Academic period" name="academic_period" options={periods.map((p) => ({ value: p.id, label: p.name }))} defaultValue={studentProfile?.academic_period || ""} />
            <div className="two-fields">
              <Field label="Student number" name="student_number" defaultValue={studentProfile?.student_number || ""} />
              <Field label="Course" name="course" defaultValue={studentProfile?.course || ""} />
            </div>
            <div className="two-fields">
              <Field label="Study level" name="study_level" defaultValue={studentProfile?.study_level || ""} />
              <Field label="Arrival date" name="intended_arrival_date" type="date" defaultValue={studentProfile?.intended_arrival_date || ""} />
            </div>
            <Field label="Current address" name="current_address" defaultValue={studentProfile?.current_address || ""} />
            <div className="two-fields">
              <Field label="Emergency contact" name="emergency_contact_name" defaultValue={studentProfile?.emergency_contact_name || ""} />
              <Field label="Emergency phone" name="emergency_contact_phone" defaultValue={studentProfile?.emergency_contact_phone || ""} />
            </div>
            <button className="button primary" disabled={!isLoggedIn || busy}>Save student profile</button>
          </form>
        </Panel>
      </div>
    </div>
  );

  const renderDocuments = () => (
    <div className="two-columns">
      <Panel title="Upload a document" description="POST /me/documents/ — multipart form upload.">
        <form className="form-grid" onSubmit={handleUpload}>
          <SelectField label="Document type" name="document_type" required options={DOCUMENT_TYPES.map((x) => ({ value: x, label: x.replaceAll("_", " ") }))} />
          <Field label="File (PDF, JPG, PNG; max 5 MB)" name="file" type="file" required accept=".pdf,.jpg,.jpeg,.png" />
          <button className="button primary" disabled={!isLoggedIn || busy}>Upload document</button>
        </form>
      </Panel>

      <Panel title="My documents" description="Load documents belonging to the logged-in student.">
        <button className="button secondary" onClick={() => run("Load my documents", loadDocuments)} disabled={!isLoggedIn || busy}>Load documents</button>
        <div className="item-list">
          {documents.map((doc) => (
            <div className="list-item" key={doc.id}>
              <div><strong>{doc.document_type}</strong><small>{doc.file_name || doc.id}</small><small>Status: {doc.verification_status}</small></div>
              <button className="button small" onClick={() => run("Download document", () => downloadFile(`/documents/${doc.id}/download/`, tokens.access, doc.file_name || "document"))}>Download</button>
            </div>
          ))}
          {!documents.length && <p className="muted">No documents loaded.</p>}
        </div>
      </Panel>

      <Panel title="Verify a document" description="Staff with accounts.verify_student_documents can approve or reject a document UUID.">
        <form className="form-grid" onSubmit={handleVerifyDocument}>
          <Field label="Document UUID" name="document_id" required />
          <SelectField label="Decision" name="verification_status" required options={[{ value: "APPROVED", label: "Approve" }, { value: "REJECTED", label: "Reject" }]} />
          <Field label="Rejection reason (required for rejection)" name="rejection_reason" />
          <button className="button primary" disabled={!isLoggedIn || busy}>Submit verification</button>
        </form>
      </Panel>
    </div>
  );

  const renderNotifications = () => (
    <Panel title="Notifications" description="GET /me/notifications/ and mark notifications as read.">
      <div className="button-row">
        <button className="button primary" onClick={() => run("Load notifications", loadNotifications)} disabled={!isLoggedIn || busy}>Load notifications</button>
        <button className="button secondary" onClick={markAllRead} disabled={!isLoggedIn || busy}>Mark all read</button>
        <span className="status-pill">Unread: {unreadCount}</span>
      </div>
      <div className="item-list">
        {notifications.map((item) => (
          <div className="list-item" key={item.id}>
            <div><strong>{item.title}</strong><small>{item.message}</small><small>{item.created_at ? new Date(item.created_at).toLocaleString() : ""} · {item.is_read ? "Read" : "Unread"}</small></div>
            {!item.is_read && <button className="button small" onClick={() => markNotificationRead(item.id)} disabled={busy}>Mark read</button>}
          </div>
        ))}
        {!notifications.length && <p className="muted">No notifications loaded.</p>}
      </div>
    </Panel>
  );

  const renderFavourites = () => (
    <div className="two-columns">
      <Panel title="Add a shortcut" description="POST /me/favourites/.">
        <form className="form-grid" onSubmit={handleAddFavourite}>
          <SelectField label="Feature" name="feature_key" required options={FAVOURITE_FEATURES.map((x) => ({ value: x, label: x }))} />
          <Field label="Display order" name="display_order" type="number" defaultValue="0" />
          <button className="button primary" disabled={!isLoggedIn || busy}>Add favourite</button>
        </form>
      </Panel>
      <Panel title="My shortcuts" description="Load, reorder or remove your shortcuts.">
        <button className="button secondary" onClick={() => run("Load favourites", loadFavourites)} disabled={!isLoggedIn || busy}>Load favourites</button>
        <div className="item-list">
          {favourites.map((item) => (
            <div className="list-item" key={item.id}>
              <div><strong>{item.feature_key}</strong><small>Order: {item.display_order}</small></div>
              <div className="item-actions">
                <form className="inline-form" onSubmit={(event) => handleFavouriteOrder(event, item.id)}>
                  <input aria-label="Display order" name="display_order" type="number" defaultValue={item.display_order} />
                  <button className="button small">Save</button>
                </form>
                <button className="button danger small" onClick={() => run("Delete favourite", async () => { const data = await call(`/me/favourites/${item.id}/`, { method: "DELETE" }); await loadFavourites(); return data || { message: "Deleted" }; })}>Delete</button>
              </div>
            </div>
          ))}
          {!favourites.length && <p className="muted">No favourites loaded.</p>}
        </div>
      </Panel>
    </div>
  );

  const renderStaff = () => (
    <div className="stack">
      <Panel title="Create staff account" description="Requires accounts.manage_staff. Public registration cannot create staff accounts.">
        <form className="form-grid" onSubmit={handleCreateStaff}>
          <div className="three-fields">
            <Field label="Email" name="email" type="email" required />
            <Field label="First name" name="first_name" required />
            <Field label="Last name" name="last_name" required />
          </div>
          <div className="three-fields">
            <Field label="Temporary password" name="password" type="password" required />
            <Field label="Confirm password" name="password_confirm" type="password" required />
            <Field label="Phone" name="phone" />
          </div>
          <div className="three-fields">
            <Field label="Employee number" name="employee_number" />
            <Field label="Job title" name="job_title" />
            <SelectField label="Role" name="role" required options={STAFF_ROLES.map((x) => ({ value: x, label: x }))} />
          </div>
          <button className="button primary" disabled={!isLoggedIn || busy}>Create staff account</button>
        </form>
      </Panel>
      <Panel title="Staff members" description="GET /staff/ — load staff, then change a role or account status.">
        <button className="button secondary" onClick={() => run("Load staff", loadStaff)} disabled={!isLoggedIn || busy}>Load staff</button>
        <div className="item-list">
          {staff.map((person) => (
            <div className="staff-card" key={person.id}>
              <div className="staff-heading">
                <div><strong>{person.first_name} {person.last_name}</strong><small>{person.email} · {person.employee_number || "No employee number"}</small><small>{person.job_title || "No job title"} · {person.status}</small></div>
                <span className="role-tag">{(person.roles || []).join(", ") || "No role"}</span>
              </div>
              <div className="two-columns compact-columns">
                <form className="inline-form" onSubmit={(event) => handleStaffAction(event, person.id, "role")}>
                  <select name="role" defaultValue={(person.roles || []).find((role) => STAFF_ROLES.includes(role)) || STAFF_ROLES[0]}>
                    {STAFF_ROLES.map((role) => <option key={role} value={role}>{role}</option>)}
                  </select>
                  <button className="button small">Change role</button>
                </form>
                <form className="inline-form" onSubmit={(event) => handleStaffAction(event, person.id, "status")}>
                  <select name="status" defaultValue={person.status}>
                    <option value="ACTIVE">ACTIVE</option>
                    <option value="LOCKED">LOCKED</option>
                    <option value="DISABLED">DISABLED</option>
                  </select>
                  <button className="button small">Save status</button>
                </form>
              </div>
            </div>
          ))}
          {!staff.length && <p className="muted">No staff loaded.</p>}
        </div>
      </Panel>
    </div>
  );

  const renderReferences = () => (
    <div className="two-columns">
      <Panel title="Universities" description="GET /universities/.">
        <button className="button secondary" onClick={() => run("Load universities", async () => {
          const data = await call("/universities/", { auth: false });
          setUniversities(Array.isArray(data) ? data : data?.results || []);
          return data;
        })} disabled={busy}>Load universities</button>
        <ul className="plain-list">{universities.map((item) => <li key={item.id}>{item.name}</li>)}</ul>
      </Panel>
      <Panel title="Academic periods" description="GET /academic-periods/.">
        <button className="button secondary" onClick={() => run("Load academic periods", async () => {
          const data = await call("/academic-periods/", { auth: false });
          setPeriods(Array.isArray(data) ? data : data?.results || []);
          return data;
        })} disabled={busy}>Load academic periods</button>
        <ul className="plain-list">{periods.map((item) => <li key={item.id}>{item.name} ({item.start_date} – {item.end_date})</li>)}</ul>
      </Panel>
      <Panel title="Reload all reference data" description="Refresh both public lookup lists used by the registration form.">
        <button className="button primary" onClick={() => run("Load reference data", loadReferences)} disabled={busy}>Load universities and periods</button>
      </Panel>
    </div>
  );

  const renderPassword = () => (
    <div className="two-columns">
      <Panel title="Change password" description="For a logged-in user: POST /password/change/.">
        <form className="form-grid" onSubmit={handleChangePassword}>
          <Field label="Current password" name="old_password" type="password" required />
          <Field label="New password" name="new_password" type="password" required />
          <Field label="Confirm new password" name="new_password_confirm" type="password" required />
          <button className="button primary" disabled={!isLoggedIn || busy}>Change password</button>
        </form>
      </Panel>
      <Panel title="Request password reset" description="POST /password/reset/. In development, the email appears in Docker logs.">
        <form className="form-grid" onSubmit={handleResetRequest}>
          <Field label="Account email" name="email" type="email" required />
          <button className="button primary" disabled={busy}>Send reset email</button>
        </form>
      </Panel>
      <Panel title="Confirm password reset" description="Copy uid and token from the reset link printed in the Django email output.">
        <form className="form-grid" onSubmit={handleResetConfirm}>
          <Field label="UID" name="uid" required defaultValue={new URLSearchParams(window.location.search).get("uid") || ""} />
          <Field label="Reset token" name="token" required defaultValue={new URLSearchParams(window.location.search).get("token") || ""} />
          <Field label="New password" name="new_password" type="password" required />
          <Field label="Confirm new password" name="new_password_confirm" type="password" required />
          <button className="button primary" disabled={busy}>Reset password</button>
        </form>
      </Panel>
    </div>
  );

  const renderActiveTab = () => {
    switch (activeTab) {
      case "auth": return renderAuth();
      case "profile": return renderProfile();
      case "documents": return renderDocuments();
      case "notifications": return renderNotifications();
      case "favourites": return renderFavourites();
      case "staff": return renderStaff();
      case "references": return renderReferences();
      case "password": return renderPassword();
      default: return renderAuth();
    }
  };

  return (
    <main className="app-shell">
      <header className="topbar">
        <div>
          <p className="eyebrow">LONDON STUDENT LIVING</p>
          <h1>API Test Panel</h1>
          <p className="subtitle">Simple React interface for testing your Django accounts API.</p>
        </div>
        <div className="connection-box">
          <span className={`connection-dot ${isLoggedIn ? "connected" : ""}`} />
          <div><strong>{isLoggedIn ? "Authenticated" : "Not authenticated"}</strong><small>API: {import.meta.env.VITE_API_BASE_URL || "http://localhost:8000"}</small></div>
        </div>
      </header>

      <nav className="tabs" aria-label="API test sections">
        {navItems.map(([key, label]) => (
          <button key={key} className={activeTab === key ? "tab active" : "tab"} onClick={() => setActiveTab(key)}>{label}</button>
        ))}
      </nav>

      {activeTab !== "auth" && !isLoggedIn && (
        <div className="notice">Log in first to test protected endpoints. Public registration and password-reset requests are available in Login / Register.</div>
      )}

      <section className="content-area">
        {renderActiveTab()}
      </section>

      <section className="response-panel">
        <div className="response-heading">
          <div><p className="eyebrow">LAST API RESPONSE</p><strong>{result?.label || "No request yet"}</strong></div>
          {result && <span className={`status-pill ${result.success ? "online" : "error"}`}>{result.success ? "Success" : "Error"}</span>}
        </div>
        {result?.error ? <pre className="response-error">{result.error}</pre> : <pre>{result ? JSON.stringify(result.data, null, 2) : "Responses and API errors will appear here."}</pre>}
      </section>

      <footer className="footer">
        <span>Development tool only · Do not use browser localStorage token storage as a production security design.</span>
        {busy && <span className="working">Request in progress...</span>}
      </footer>
    </main>
  );
}

export default App;
