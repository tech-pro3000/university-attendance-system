import { Card, Eyebrow, PrimaryButton, TextInput } from "./ui";

function minutesLeft(endTime) {
  if (!endTime) return "0 min left";
  const diff = new Date(endTime).getTime() - Date.now();
  return `${Math.max(0, Math.ceil(diff / 60000))} min left`;
}

export default function StudentLiveSession({ session, code, setCode, onSignIn }) {
  return (
    <Card className="text-center">
      <div className="mx-auto mb-4 h-40 w-40 rounded-lg qr-placeholder" />
      <div className="mb-1 font-bold">{session.course_code} · Live Session</div>
      <div className="mb-4 text-[13px] text-ink/55 dark:text-cream/55">
        Paste the posted QR value below to sign in.
      </div>
      <Eyebrow live>{`Session live · ${minutesLeft(session.end_time)}`}</Eyebrow>
      <form onSubmit={onSignIn} className="mt-4 space-y-3 text-left">
        <TextInput
          value={code}
          onChange={(e) => setCode(e.target.value)}
          placeholder="QR code value"
          required
          className="font-mono-code"
        />
        <PrimaryButton>Sign in</PrimaryButton>
      </form>
    </Card>
  );
}
