import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { QRCodeSVG } from "qrcode.react";
import AppShell from "../components/AppShell";
import StatusPill, { LiveBadge } from "../components/StatusPill";
import { Card, Message, PrimaryButton, SecondaryButton, SectionLabel } from "../components/ui";
import api from "../api/client";

export default function SessionLive() {
  const { sessionId } = useParams();
  const [qrValue, setQrValue] = useState(null);
  const [live, setLive] = useState(null);
  const [signOutCode, setSignOutCode] = useState(null);
  const [countdown, setCountdown] = useState(0);
  const [message, setMessage] = useState(null);

  const fetchLive = useCallback(async () => {
    const { data } = await api.get(`/sessions/${sessionId}/live-attendance/`);
    setLive(data);
  }, [sessionId]);

  useEffect(() => {
    api.get(`/sessions/${sessionId}/qr/`).then(({ data }) => setQrValue(data.code_value));
    fetchLive();
    const interval = setInterval(fetchLive, 5000);
    return () => clearInterval(interval);
  }, [sessionId, fetchLive]);

  useEffect(() => {
    if (countdown <= 0) return;
    const timer = setInterval(() => setCountdown((value) => Math.max(0, value - 1)), 1000);
    return () => clearInterval(timer);
  }, [countdown]);

  async function handleGenerateSignOut() {
    const { data } = await api.post(`/sessions/${sessionId}/generate-signout-code/`, {
      expires_in_seconds: 45,
    });
    setSignOutCode(data.code_value);
    setCountdown(45);
    fetchLive();
  }

  async function handleEndSession() {
    await api.post(`/sessions/${sessionId}/end/`);
    setMessage({ type: "success", text: "Session ended." });
    fetchLive();
  }

  function handleExport() {
    window.open(`/api/sessions/${sessionId}/export/`, "_blank");
  }

  if (!live) {
    return (
      <AppShell maxWidth="max-w-3xl">
        <Card>Loading session...</Card>
      </AppShell>
    );
  }

  const { session, counts, records } = live;
  const recordedCount = counts.present + counts.late + counts.left_early + counts.absent;

  return (
    <AppShell maxWidth="max-w-5xl">
      <Link to="/lecturer" className="text-sm font-semibold text-forest-600 dark:text-green-400">
        Back to dashboard
      </Link>

      <div className="mt-6 flex flex-wrap items-end justify-between gap-4">
        <div>
          <SectionLabel>Live QR Sign-in</SectionLabel>
          <h1 className="font-display text-[34px] font-bold leading-tight">{session.course_code}</h1>
          <p className="mt-1 text-sm text-ink/55 dark:text-cream/55">
            On-time closes {new Date(session.ontime_deadline).toLocaleTimeString()} · Ends {new Date(session.end_time).toLocaleTimeString()}
          </p>
        </div>
        <LiveBadge status={session.status} />
      </div>

      <div className="mt-6 grid gap-5 lg:grid-cols-[360px_1fr]">
        <Card className="text-center">
          <div className="mx-auto mb-4 inline-block rounded-2xl border-2 border-dashed border-forest-700/20 bg-white p-6 dark:border-green-400/25 dark:bg-forest-950">
            {qrValue ? <QRCodeSVG value={qrValue} size={190} /> : <div className="h-[190px] w-[190px] qr-placeholder" />}
          </div>
          <div className="font-bold">{session.course_code} · Posted QR</div>
          <div className="mt-2 break-all font-mono-code text-[10px] text-ink/55 dark:text-cream/55">{qrValue}</div>
        </Card>

        <div className="space-y-5">
          {message && <Message type={message.type}>{message.text}</Message>}
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
            <MiniStat label="Present" value={counts.present} />
            <MiniStat label="Late" value={counts.late} tone="late" />
            <MiniStat label="Left early" value={counts.left_early} tone="absent" />
            <MiniStat label="Absent" value={counts.absent} tone="absent" />
          </div>
          <Card>
            <div className="mb-4 text-sm text-ink/55 dark:text-cream/55">
              {recordedCount} of {counts.total_enrolled} enrolled students recorded
            </div>
            <div className="grid gap-3 sm:grid-cols-3">
              <PrimaryButton onClick={handleGenerateSignOut}>Announce sign-out code</PrimaryButton>
              <SecondaryButton onClick={handleExport}>Export CSV</SecondaryButton>
              <SecondaryButton onClick={handleEndSession}>End session</SecondaryButton>
            </div>
            {signOutCode && (
              <div className="mt-4 rounded-xl border border-black/10 bg-cream-dim px-4 py-3 text-center dark:border-white/10 dark:bg-forest-950">
                <div className="font-mono-code text-2xl font-bold tracking-widest">{signOutCode}</div>
                <div className="mt-1 text-xs text-ink/55 dark:text-cream/55">
                  {countdown > 0 ? `Expires in ${countdown}s` : "Expired"}
                </div>
              </div>
            )}
          </Card>
        </div>
      </div>

      <Card className="mt-6">
        <div className="mb-4 text-sm font-bold">Roster / Live Attendance</div>
        <div>
          {records.length === 0 ? (
            <p className="text-sm text-ink/55 dark:text-cream/55">No attendance records yet.</p>
          ) : (
            records.map((record) => (
              <div key={record.id} className="flex items-center justify-between border-b border-black/5 py-3 last:border-b-0 dark:border-white/10">
                <div>
                  <div className="text-sm font-semibold">{record.student_name || "Unnamed student"}</div>
                  <div className="font-mono-code text-xs text-ink/50 dark:text-cream/50">{record.matric_number}</div>
                </div>
                <StatusPill status={record.final_status} />
              </div>
            ))
          )}
        </div>
      </Card>
    </AppShell>
  );
}

function MiniStat({ label, value, tone = "present" }) {
  const color = tone === "late" ? "text-amber" : tone === "absent" ? "text-coral" : "text-forest-700 dark:text-green-400";

  return (
    <Card className="rounded-[14px] p-4">
      <div className={`font-display text-[26px] font-bold leading-none ${color}`}>{value}</div>
      <div className="mt-1 text-xs text-ink/55 dark:text-cream/55">{label}</div>
    </Card>
  );
}
