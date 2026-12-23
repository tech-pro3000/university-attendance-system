import { useState } from "react";
import { useNavigate } from "react-router-dom";
import AppShell from "../components/AppShell";
import { SessionCard, StatCard } from "../components/DashboardCards";
import { Card, Field, Message, PrimaryButton, SectionLabel, TextInput } from "../components/ui";
import api from "../api/client";
import { useAuth } from "../context/AuthContext";

// Helpers to get current date and time for default values
function localDateStr() {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}
function localTimeStr() {
  const d = new Date();
  return `${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`;
}

const sampleSessions = [
  { id: "sample-live", course: "CSC 301 · Data Structures", meta: "Today, 10:00 AM · 34 signed in", status: "active" },
  { id: "sample-ended", course: "CSC 305 · Database Design", meta: "Yesterday, 2:00 PM · 41 attended", status: "ended" },
];

export default function LecturerDashboard() {
  const [courseId, setCourseId] = useState("");
  const [duration, setDuration] = useState(60);
  const [cutoff, setCutoff] = useState(20);
  
  // NEW: State for date and start time
  const [date, setDate] = useState(localDateStr());
  const [startTime, setStartTime] = useState(localTimeStr());

  const [rosterCourseId, setRosterCourseId] = useState("");
  const [rosterFile, setRosterFile] = useState(null);
  const [message, setMessage] = useState(null);
  const navigate = useNavigate();
  const { logout, user } = useAuth();

  async function handleCreateSession(e) {
    e.preventDefault();
    setMessage(null);
    try {
      // FIXED: Sending the exact payload Django expects
      const { data } = await api.post("/sessions/create/", {
        course: Number(courseId),
        date: date,
        start_time: new Date(`${date}T${startTime}`).toISOString(),
        total_duration_minutes: Number(duration),
        ontime_cutoff_minutes: Number(cutoff),
      });
      navigate(`/lecturer/session/${data.id}`);
    } catch (err) {
      // FIXED: Extracts the REAL error from Django instead of showing the fake message
      const payload = err.response?.data;
      let text = "Could not create session.";
      if (typeof payload === "string") {
        text = payload;
      } else if (payload?.detail) {
        text = payload.detail;
      } else if (payload && typeof payload === "object") {
        const parts = Object.entries(payload).map(([key, val]) =>
          `${key}: ${Array.isArray(val) ? val.join(" ") : val}`
        );
        if (parts.length) text = parts.join(" | ");
      }
      setMessage({ type: "error", text });
    }
  }

  async function handleRosterImport(e) {
    e.preventDefault();
    setMessage(null);
    if (!rosterFile) {
      setMessage({ type: "error", text: "Choose a CSV file first." });
      return;
    }

    const formData = new FormData();
    formData.append("file", rosterFile);

    try {
      const { data } = await api.post(`/courses/${rosterCourseId}/roster-import/`, formData);
      setMessage({
        type: "success",
        text: `Roster imported: ${data.created} created, ${data.enrolled_existing} existing enrolled, ${data.errors?.length || 0} errors.`,
      });
      setRosterFile(null);
    } catch (err) {
      setMessage({ type: "error", text: err.response?.data?.detail || "Roster import failed." });
    }
  }

  return (
    <AppShell maxWidth="max-w-4xl">
      <header className="mb-8 flex items-start justify-between">
        <div>
          <SectionLabel>Lecturer Dashboard</SectionLabel>
          <h1 className="font-display text-[34px] font-bold leading-tight">Session Control</h1>
          <p className="mt-1 text-sm text-ink/55 dark:text-cream/55">{user?.first_name} {user?.last_name}</p>
        </div>
        <button type="button" onClick={logout} className="text-sm font-semibold text-forest-600 transition active:scale-95 dark:text-green-400">
          Log out
        </button>
      </header>

      <div className="grid gap-4 sm:grid-cols-2">
        <StatCard value="47" label="Enrolled students" />
        <StatCard value="89%" label="Avg. attendance" />
      </div>

      <div className="mt-5 grid gap-5 lg:grid-cols-[1fr_1fr]">
        <Card>
          <div className="mb-4 text-sm font-bold">Start a new session</div>
          {message && <div className="mb-4"><Message type={message.type}>{message.text}</Message></div>}
          <form onSubmit={handleCreateSession} className="space-y-4">
            <Field label="Course ID">
              <TextInput type="number" value={courseId} onChange={(e) => setCourseId(e.target.value)} placeholder="3" required />
            </Field>
            
            {/* NEW: Date and Time inputs */}
            <div className="grid grid-cols-2 gap-3">
              <Field label="Date">
                <TextInput type="date" value={date} onChange={(e) => setDate(e.target.value)} required />
              </Field>
              <Field label="Start time">
                <TextInput type="time" value={startTime} onChange={(e) => setStartTime(e.target.value)} required />
              </Field>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <Field label="Duration (mins)">
                <TextInput type="number" value={duration} onChange={(e) => setDuration(e.target.value)} required />
              </Field>
              <Field label="On-time Cutoff (mins)">
                <TextInput type="number" value={cutoff} onChange={(e) => setCutoff(e.target.value)} required />
              </Field>
            </div>
            <PrimaryButton>Create session and QR</PrimaryButton>
          </form>
        </Card>

        <Card>
          <div className="mb-4 text-sm font-bold">Roster import</div>
          <form onSubmit={handleRosterImport} className="space-y-4">
            <Field label="Course ID">
              <TextInput type="number" value={rosterCourseId} onChange={(e) => setRosterCourseId(e.target.value)} placeholder="3" required />
            </Field>
            <Field label="CSV File">
              <input
                type="file"
                accept=".csv"
                onChange={(e) => setRosterFile(e.target.files?.[0] || null)}
                className="w-full rounded-[10px] border-[1.5px] border-black/10 bg-cream px-3.5 py-3 text-sm file:mr-3 file:rounded-lg file:border-0 file:bg-forest-700 file:px-3 file:py-2 file:text-sm file:font-bold file:text-white dark:border-white/10 dark:bg-forest-950 dark:file:bg-green-400 dark:file:text-forest-950"
              />
            </Field>
            <PrimaryButton>Import roster</PrimaryButton>
          </form>
        </Card>
      </div>

      <div className="mt-6 space-y-3">
        {sampleSessions.map((session) => (
          <SessionCard
            key={session.id}
            course={session.course}
            meta={session.meta}
            status={session.status}
          />
        ))}
      </div>
    </AppShell>
  );
}