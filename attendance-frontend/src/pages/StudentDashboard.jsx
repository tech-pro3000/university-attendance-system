import { useEffect, useState } from "react";
import AppShell from "../components/AppShell";
import StudentLiveSession from "../components/StudentLiveSession";
import { Card, Field, Message, PrimaryButton, SectionLabel, TextInput } from "../components/ui";
import api from "../api/client";
import { useAuth } from "../context/AuthContext";

export default function StudentDashboard() {
  const [sessions, setSessions] = useState([]);
  const [history, setHistory] = useState([]);
  const [signInCode, setSignInCode] = useState("");
  const [signOutCode, setSignOutCode] = useState("");
  const [message, setMessage] = useState(null);
  const { user, logout } = useAuth();

  async function loadData() {
    const [sessionsRes, historyRes] = await Promise.all([
      api.get("/students/active-sessions/"),
      api.get(`/students/${user.id}/history/`),
    ]);
    setSessions(sessionsRes.data);
    setHistory(historyRes.data);
  }

  useEffect(() => {
    loadData();
  }, []);

  async function handleSignIn(e) {
    e.preventDefault();
    setMessage(null);
    try {
      const { data } = await api.post("/attendance/sign-in/", { code_value: signInCode });
      setMessage({ type: "success", text: `Signed in and marked ${data.final_status}.` });
      setSignInCode("");
      loadData();
    } catch (err) {
      setMessage({ type: "error", text: err.response?.data?.detail || "Sign-in failed." });
    }
  }

  async function handleSignOut(e) {
    e.preventDefault();
    setMessage(null);
    try {
      await api.post("/attendance/sign-out/", { code_value: signOutCode });
      setMessage({ type: "success", text: "Signed out successfully." });
      setSignOutCode("");
      loadData();
    } catch (err) {
      setMessage({ type: "error", text: err.response?.data?.detail || "Sign-out failed." });
    }
  }

  const activeSession = sessions[0];

  return (
    <AppShell maxWidth="max-w-2xl">
      <header className="mb-8 flex items-start justify-between">
        <div>
          <SectionLabel>Student View</SectionLabel>
          <h1 className="font-display text-[34px] font-bold leading-tight">My Attendance</h1>
          <p className="mt-1 text-sm text-ink/55 dark:text-cream/55">{user?.matric_number || user?.username}</p>
        </div>
        <button type="button" onClick={logout} className="text-sm font-semibold text-forest-600 transition active:scale-95 dark:text-green-400">
          Log out
        </button>
      </header>

      <div className="space-y-5">
        {message && <Message type={message.type}>{message.text}</Message>}

        {activeSession ? (
          <StudentLiveSession session={activeSession} code={signInCode} setCode={setSignInCode} onSignIn={handleSignIn} />
        ) : (
          <Card>
            <div className="font-bold">No active session right now.</div>
            <p className="mt-1 text-sm text-ink/55 dark:text-cream/55">Active sessions for your enrolled courses will appear here.</p>
          </Card>
        )}

        <Card>
          <form onSubmit={handleSignOut} className="space-y-4">
            <Field label="Sign-out Code">
              <TextInput
                value={signOutCode}
                onChange={(e) => setSignOutCode(e.target.value.toUpperCase())}
                placeholder="e.g. 7F3KQ9"
                required
                className="font-mono-code"
              />
            </Field>
            <PrimaryButton>Sign out</PrimaryButton>
          </form>
        </Card>

        <Card>
          <div className="mb-3 text-sm font-bold">Attendance history</div>
          <div className="space-y-3">
            {history.length === 0 ? (
              <p className="text-sm text-ink/55 dark:text-cream/55">No recorded attendance yet.</p>
            ) : (
              history.map((item) => (
                <div key={item.course_code} className="flex items-center justify-between border-b border-black/5 pb-3 text-sm last:border-b-0 last:pb-0 dark:border-white/10">
                  <div>
                    <div className="font-semibold">{item.course_code}</div>
                    <div className="text-xs text-ink/50 dark:text-cream/50">{item.course_title}</div>
                  </div>
                  <div className="font-display text-lg font-bold">{item.attendance_percentage}%</div>
                </div>
              ))
            )}
          </div>
        </Card>
      </div>
    </AppShell>
  );
}
