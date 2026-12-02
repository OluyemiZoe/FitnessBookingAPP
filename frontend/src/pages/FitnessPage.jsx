import { useState } from "react";

import ActivityChart from "../components/fitness/ActivityChart";
import ActivityHistory from "../components/fitness/ActivityHistory";
import ConnectDeviceModal from "../components/fitness/ConnectDeviceModal";
import DevicesCard from "../components/fitness/DevicesCard";
import LogActivityModal from "../components/fitness/LogActivityModal";
import StatCard from "../components/dashboard/StatCard";
import PageHeader from "../components/layout/PageHeader";
import Button from "../components/ui/Button";
import QueryState from "../components/ui/QueryState";
import Select from "../components/ui/Select";
import { useActivity } from "../hooks/useActivity";
import { useAuth } from "../hooks/useAuth";
import { useBookings } from "../hooks/useBookings";
import { useDevices } from "../hooks/useDevices";
import { ROLES } from "../utils/constants";

function sum(records, key) {
  return records.reduce((total, record) => total + (record[key] || 0), 0);
}

function average(values) {
  return values.length ? Math.round(values.reduce((a, b) => a + b, 0) / values.length) : 0;
}

export default function FitnessPage() {
  const { user } = useAuth();

  const [days, setDays] = useState(14);
  const [logging, setLogging] = useState(false);
  const [connecting, setConnecting] = useState(false);

  const activity = useActivity(days);
  const devices = useDevices();

  const isStudent = user.role === ROLES.STUDENT;
  const completed = useBookings({ status: "completed" }, { enabled: isStudent });

  const { records } = activity;

  const avgSteps = average(records.filter((r) => r.steps > 0).map((r) => r.steps));
  const avgHeart = average(records.filter((r) => r.avg_heart_rate).map((r) => r.avg_heart_rate));

  return (
    <>
      <PageHeader
        title="My fitness"
        description="Your activity history, and the devices that keep it up to date."
        actions={
          <>
            <Select aria-label="Time range" value={days} onChange={(e) => setDays(Number(e.target.value))}>
              <option value={7}>Last 7 days</option>
              <option value={14}>Last 14 days</option>
              <option value={30}>Last 30 days</option>
            </Select>
            <Button onClick={() => setLogging(true)}>Log activity</Button>
          </>
        }
      />

      <div className="space-y-6">
        <QueryState loading={activity.loading} error={activity.error} onRetry={activity.reload}>
          <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
            <StatCard icon="pulse" label="Avg steps / day" value={avgSteps.toLocaleString()} tone="gradient" />
            <StatCard icon="clock" label="Active minutes" value={sum(records, "active_minutes").toLocaleString()} hint={`Last ${days} days`} />
            <StatCard icon="dumbbell" label="Calories burned" value={sum(records, "calories").toLocaleString()} hint={`Last ${days} days`} />
            {isStudent ? (
              <StatCard icon="check" label="Classes completed" value={completed.bookings.length} hint="All time" />
            ) : (
              <StatCard icon="pulse" label="Avg heart rate" value={avgHeart ? `${avgHeart} bpm` : "—"} />
            )}
          </div>

          <ActivityChart records={records} days={days} />
        </QueryState>

        <QueryState loading={devices.loading} error={devices.error} onRetry={devices.reload}>
          <DevicesCard
            devices={devices.devices}
            onConnect={() => setConnecting(true)}
            onChanged={devices.reload}
          />
        </QueryState>

        {!activity.loading && !activity.error && records.length > 0 && (
          <section>
            <h2 className="mb-3 text-base font-semibold text-slate-900">History</h2>
            <ActivityHistory records={records} onChanged={activity.reload} />
          </section>
        )}
      </div>

      {logging && (
        <LogActivityModal
          onClose={() => setLogging(false)}
          onSaved={() => {
            setLogging(false);
            activity.reload();
          }}
        />
      )}

      {connecting && (
        <ConnectDeviceModal
          onClose={() => setConnecting(false)}
          onConnected={() => {
            setConnecting(false);
            devices.reload();
          }}
        />
      )}
    </>
  );
}
